"""Stage 52: SQLite-backed job persistence.

Previously ``web_app.JOBS`` was a plain in-memory ``OrderedDict``. When
the Flask process restarted, every audit result that hadn't been
exported was lost — even if the run had completed minutes earlier.

This module adds a small SQLite store that mirrors job state to disk.
The in-memory ``JOBS`` dict stays as the *runtime* registry (AuditWorker
threads can't be revived after a restart), but completed runs survive
across restarts and can be replayed via the status endpoint.

Design rules:

  * The store is **append-mostly**: every transition (registered →
    running → done/error/stopped) writes a row.
  * Snapshots are serialized as JSON BLOBs. For huge audits this is
    fine because we only persist the final snapshot, not progress.
  * Thread-safety: SQLite connections aren't shareable across threads,
    so each public method opens its own short-lived connection. Writes
    are serialized through a module-level lock so concurrent workers
    don't trip the "database is locked" error on slow filesystems.
  * Startup hook: ``mark_interrupted_jobs()`` flips any leftover
    ``running``/``pending`` rows to ``interrupted`` so the UI knows the
    crawl didn't actually finish.
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Optional


_SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    job_id TEXT PRIMARY KEY,
    status TEXT NOT NULL,
    progress INTEGER NOT NULL DEFAULT 0,
    started_at REAL,
    finished_at REAL,
    updated_at REAL NOT NULL,
    error TEXT,
    domain TEXT,
    project_id TEXT,
    snapshot_json TEXT,
    logs_tail_json TEXT
);

CREATE INDEX IF NOT EXISTS jobs_status_idx ON jobs(status);
CREATE INDEX IF NOT EXISTS jobs_updated_idx ON jobs(updated_at DESC);
"""


class JobStore:
    """SQLite job state cache.

    All methods are safe to call from any thread. The store will lazily
    create the database file and schema on first use.
    """

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._write_lock = threading.Lock()
        self._init_schema()

    def _init_schema(self) -> None:
        with self._connection() as conn:
            conn.executescript(_SCHEMA)
            conn.commit()

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        # New connection per call; SQLite connections aren't thread-safe
        # when shared. `isolation_level=None` would give autocommit but
        # we want explicit commits so transactional writes stay atomic.
        conn = sqlite3.connect(str(self.db_path), timeout=30)
        conn.row_factory = sqlite3.Row
        # WAL is friendlier to mixed read/write workloads with multiple
        # threads. It's a no-op if already set.
        try:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA synchronous=NORMAL")
        except Exception:
            pass
        try:
            yield conn
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Write paths
    # ------------------------------------------------------------------
    def upsert(
        self,
        *,
        job_id: str,
        status: str,
        progress: int = 0,
        started_at: Optional[float] = None,
        finished_at: Optional[float] = None,
        error: Optional[str] = None,
        domain: str = "",
        project_id: str = "",
        snapshot: Optional[dict[str, Any]] = None,
        logs_tail: Optional[list[str]] = None,
    ) -> None:
        """Insert or update a row by job_id. Pass only the fields you
        actually want to change; missing-but-meaningful values (snapshot,
        finished_at, error) are preserved on update."""
        if not job_id:
            raise ValueError("job_id is required")
        now = time.time()
        payload_snapshot = json.dumps(snapshot, ensure_ascii=False) if snapshot is not None else None
        payload_logs = json.dumps(list(logs_tail or []), ensure_ascii=False) if logs_tail is not None else None
        with self._write_lock, self._connection() as conn:
            existing = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
            if existing is None:
                conn.execute(
                    """
                    INSERT INTO jobs (job_id, status, progress, started_at, finished_at,
                                      updated_at, error, domain, project_id,
                                      snapshot_json, logs_tail_json)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (job_id, status, progress, started_at or now, finished_at,
                     now, error or "", domain or "", project_id or "",
                     payload_snapshot, payload_logs),
                )
            else:
                conn.execute(
                    """
                    UPDATE jobs SET
                        status = ?,
                        progress = ?,
                        started_at = COALESCE(?, started_at),
                        finished_at = COALESCE(?, finished_at),
                        updated_at = ?,
                        error = COALESCE(NULLIF(?, ''), error),
                        domain = COALESCE(NULLIF(?, ''), domain),
                        project_id = COALESCE(NULLIF(?, ''), project_id),
                        snapshot_json = COALESCE(?, snapshot_json),
                        logs_tail_json = COALESCE(?, logs_tail_json)
                    WHERE job_id = ?
                    """,
                    (status, progress, started_at, finished_at, now,
                     error or "", domain or "", project_id or "",
                     payload_snapshot, payload_logs, job_id),
                )
            conn.commit()

    def mark_interrupted_jobs(self) -> int:
        """Flip leftover running/pending rows to ``interrupted`` and
        return the number of rows changed. Call this once at process
        startup so the UI doesn't show stale "running" entries."""
        with self._write_lock, self._connection() as conn:
            cur = conn.execute(
                """
                UPDATE jobs SET status = 'interrupted', updated_at = ?, error = COALESCE(NULLIF(error, ''),
                    'Süreç yeniden başladığı için tarama yarıda kaldı.')
                WHERE status IN ('pending', 'running')
                """,
                (time.time(),),
            )
            conn.commit()
            return cur.rowcount or 0

    def delete(self, job_id: str) -> bool:
        with self._write_lock, self._connection() as conn:
            cur = conn.execute("DELETE FROM jobs WHERE job_id = ?", (job_id,))
            conn.commit()
            return cur.rowcount > 0

    def cleanup_old(self, *, keep_days: int = 30) -> int:
        cutoff = time.time() - max(1, int(keep_days)) * 86400
        with self._write_lock, self._connection() as conn:
            cur = conn.execute("DELETE FROM jobs WHERE updated_at < ?", (cutoff,))
            conn.commit()
            return cur.rowcount or 0

    # ------------------------------------------------------------------
    # Read paths
    # ------------------------------------------------------------------
    def load(self, job_id: str) -> Optional[dict[str, Any]]:
        if not job_id:
            return None
        with self._connection() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
        if row is None:
            return None
        return self._row_to_dict(row)

    def list(self, *, limit: int = 20, status: Optional[str] = None) -> list[dict[str, Any]]:
        limit = max(1, min(int(limit), 500))
        query = "SELECT * FROM jobs"
        params: list[Any] = []
        if status:
            query += " WHERE status = ?"
            params.append(status)
        query += " ORDER BY updated_at DESC LIMIT ?"
        params.append(limit)
        with self._connection() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._row_to_dict(r, include_snapshot=False) for r in rows]

    def count(self) -> int:
        with self._connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS c FROM jobs").fetchone()
        return int(row["c"] if row else 0)

    def _row_to_dict(self, row: sqlite3.Row, *, include_snapshot: bool = True) -> dict[str, Any]:
        d = {k: row[k] for k in row.keys()}
        if include_snapshot and d.get("snapshot_json"):
            try:
                d["snapshot"] = json.loads(d["snapshot_json"])
            except Exception:
                d["snapshot"] = None
        else:
            d["snapshot"] = None
        d.pop("snapshot_json", None)
        if d.get("logs_tail_json"):
            try:
                d["logs_tail"] = json.loads(d["logs_tail_json"])
            except Exception:
                d["logs_tail"] = []
        else:
            d["logs_tail"] = []
        d.pop("logs_tail_json", None)
        return d
