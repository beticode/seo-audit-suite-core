from __future__ import annotations

import csv
import io
import json
import re
import threading
import time
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Optional


BATCH_ALLOWED_ITEM_STATUS = {"queued", "running", "done", "error", "stopped", "skipped"}
BATCH_ALLOWED_RUN_STATUS = {"draft", "queued", "running", "done", "error", "stopped"}
SECRET_KEY_RE = re.compile(r"(api[_-]?key|token|secret|password|authorization|refresh)", re.I)


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def safe_slug(value: str, fallback: str = "batch") -> str:
    value = (value or "").strip().lower()
    value = re.sub(r"[^a-z0-9\-_]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-")
    return value[:80] or fallback


def strip_secret_settings(data: dict[str, Any]) -> dict[str, Any]:
    clean: dict[str, Any] = {}
    for key, value in (data or {}).items():
        if SECRET_KEY_RE.search(str(key)):
            continue
        if isinstance(value, dict):
            clean[key] = strip_secret_settings(value)
        elif isinstance(value, list):
            clean[key] = [strip_secret_settings(v) if isinstance(v, dict) else v for v in value]
        else:
            clean[key] = value
    return clean


@dataclass
class BatchItem:
    id: str
    url: str
    label: str = ""
    project_id: str = ""
    profile_id: str = ""
    settings: dict[str, Any] = field(default_factory=dict)
    status: str = "queued"
    job_id: str = ""
    progress: int = 0
    error: str = ""
    created_at: str = field(default_factory=now_iso)
    started_at: str = ""
    finished_at: str = ""
    result_summary: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        row = asdict(self)
        row["settings"] = strip_secret_settings(row.get("settings") or {})
        return row


@dataclass
class BatchRun:
    id: str
    name: str
    status: str = "queued"
    run_mode: str = "sequential"
    created_at: str = field(default_factory=now_iso)
    started_at: str = ""
    finished_at: str = ""
    current_item_id: str = ""
    base_settings: dict[str, Any] = field(default_factory=dict)
    items: list[BatchItem] = field(default_factory=list)
    logs: list[str] = field(default_factory=list)
    stop_requested: bool = False

    def counts(self) -> dict[str, int]:
        out = {"total": len(self.items), "queued": 0, "running": 0, "done": 0, "error": 0, "stopped": 0, "skipped": 0}
        for item in self.items:
            out[item.status] = out.get(item.status, 0) + 1
        return out

    def progress(self) -> int:
        counts = self.counts()
        total = max(1, counts.get("total", 0))
        complete_units = counts.get("done", 0) + counts.get("error", 0) + counts.get("stopped", 0) + counts.get("skipped", 0)
        current = next((item.progress for item in self.items if item.status == "running"), 0)
        return int(min(100, round(((complete_units + (current / 100.0)) / total) * 100)))

    def log(self, message: str) -> None:
        self.logs.append(f"[{now_iso()}] {message}")
        self.logs = self.logs[-300:]

    def to_dict(self, include_secret_settings: bool = False) -> dict[str, Any]:
        data = asdict(self)
        data["counts"] = self.counts()
        data["progress"] = self.progress()
        data["items"] = [item.to_dict() for item in self.items]
        if not include_secret_settings:
            data["base_settings"] = strip_secret_settings(data.get("base_settings") or {})
        data.pop("stop_requested", None)
        return data


class BatchManager:
    def __init__(self, data_dir: Path):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._runs: dict[str, BatchRun] = {}
        self._threads: dict[str, threading.Thread] = {}
        self._load_existing()

    def _path(self, batch_id: str) -> Path:
        return self.data_dir / f"{safe_slug(batch_id)}.json"

    def _load_existing(self) -> None:
        for path in sorted(self.data_dir.glob("*.json"))[-50:]:
            try:
                raw = json.loads(path.read_text(encoding="utf-8"))
                items = [BatchItem(**item) for item in raw.get("items", []) if isinstance(item, dict)]
                run = BatchRun(
                    id=raw.get("id") or path.stem,
                    name=raw.get("name") or path.stem,
                    status=raw.get("status") if raw.get("status") in BATCH_ALLOWED_RUN_STATUS else "stopped",
                    run_mode=raw.get("run_mode") or "sequential",
                    created_at=raw.get("created_at") or now_iso(),
                    started_at=raw.get("started_at") or "",
                    finished_at=raw.get("finished_at") or "",
                    current_item_id=raw.get("current_item_id") or "",
                    base_settings=raw.get("base_settings") or {},
                    items=items,
                    logs=raw.get("logs") or [],
                    stop_requested=False,
                )
                if run.status == "running":
                    run.status = "stopped"
                    run.log("Önceki oturum kapanırken batch running kaldı; güvenli şekilde stopped işaretlendi.")
                self._runs[run.id] = run
            except Exception:
                continue

    def save(self, run: BatchRun) -> None:
        self._path(run.id).write_text(json.dumps(run.to_dict(include_secret_settings=True), ensure_ascii=False, indent=2), encoding="utf-8")

    def list(self) -> list[dict[str, Any]]:
        with self._lock:
            rows = [run.to_dict() for run in self._runs.values()]
        rows.sort(key=lambda x: x.get("created_at", ""), reverse=True)
        return rows

    def get(self, batch_id: str) -> Optional[BatchRun]:
        with self._lock:
            return self._runs.get(batch_id)

    def create(self, name: str, items: list[dict[str, Any]], base_settings: dict[str, Any] | None = None, run_mode: str = "sequential") -> BatchRun:
        batch_id = f"batch-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6]}"
        clean_items: list[BatchItem] = []
        for raw in items:
            if not isinstance(raw, dict):
                continue
            url = (raw.get("url") or raw.get("start_url") or "").strip()
            project_id = (raw.get("project_id") or "").strip()
            if not url and not project_id:
                continue
            item_settings = strip_secret_settings(dict(raw.get("settings") or {}))
            for key in ["max_pages", "crawl_mode", "render_mode", "accessibility_mode", "security_privacy_mode", "analytics_mode", "authority_serp_mode"]:
                if raw.get(key) not in (None, ""):
                    item_settings[key] = raw.get(key)
            clean_items.append(BatchItem(
                id=f"item-{len(clean_items)+1:03d}-{uuid.uuid4().hex[:4]}",
                url=url,
                label=(raw.get("label") or raw.get("name") or url or project_id).strip(),
                project_id=project_id,
                profile_id=(raw.get("profile_id") or "").strip(),
                settings=item_settings,
            ))
        if not clean_items:
            raise ValueError("Batch için en az bir URL veya project_id gerekli.")
        run = BatchRun(
            id=batch_id,
            name=(name or "Manual Batch").strip()[:120] or "Manual Batch",
            run_mode=run_mode if run_mode in {"sequential"} else "sequential",
            base_settings=strip_secret_settings(dict(base_settings or {})),
            items=clean_items,
        )
        run.log(f"Batch oluşturuldu: {len(clean_items)} item.")
        with self._lock:
            self._runs[run.id] = run
            self.save(run)
        return run

    def stop(self, batch_id: str) -> bool:
        run = self.get(batch_id)
        if not run:
            return False
        with self._lock:
            run.stop_requested = True
            if run.status in {"queued", "running"}:
                run.status = "stopped"
                run.finished_at = run.finished_at or now_iso()
            run.log("Batch durdurma isteği alındı.")
            self.save(run)
        return True

    def delete(self, batch_id: str) -> bool:
        with self._lock:
            run = self._runs.get(batch_id)
            if not run:
                return False
            if run.status == "running":
                run.stop_requested = True
                run.status = "stopped"
            self._runs.pop(batch_id, None)
            try:
                self._path(batch_id).unlink(missing_ok=True)
            except Exception:
                pass
            return True

    def start(self, batch_id: str, runner: Callable[[dict[str, Any]], tuple[str, Any]], poller: Callable[[str], dict[str, Any]], stopper: Callable[[str], None] | None = None) -> BatchRun:
        run = self.get(batch_id)
        if not run:
            raise KeyError("Batch bulunamadı.")
        with self._lock:
            if run.status == "running":
                return run
            run.status = "running"
            run.started_at = run.started_at or now_iso()
            run.finished_at = ""
            run.stop_requested = False
            for item in run.items:
                if item.status in {"running", "stopped"}:
                    item.status = "queued"
                    item.progress = 0
                    item.error = ""
            run.log("Batch çalıştırıldı.")
            self.save(run)
        thread = threading.Thread(target=self._run_thread, args=(run.id, runner, poller, stopper), daemon=True)
        with self._lock:
            self._threads[run.id] = thread
        thread.start()
        return run

    def _run_thread(self, batch_id: str, runner, poller, stopper) -> None:
        run = self.get(batch_id)
        if not run:
            return
        try:
            for item in run.items:
                with self._lock:
                    if run.stop_requested or run.status == "stopped":
                        item.status = "skipped" if item.status == "queued" else item.status
                        continue
                    if item.status == "done":
                        continue
                    item.status = "running"
                    item.started_at = now_iso()
                    item.progress = 0
                    run.current_item_id = item.id
                    run.log(f"Item başladı: {item.label or item.url or item.project_id}")
                    self.save(run)
                payload = dict(run.base_settings or {})
                payload.update(item.settings or {})
                if item.url:
                    payload["url"] = item.url
                if item.project_id:
                    payload["project_id"] = item.project_id
                if item.profile_id:
                    payload["profile_id"] = item.profile_id
                try:
                    job_id, _worker = runner(payload)
                    with self._lock:
                        item.job_id = job_id
                        self.save(run)
                    while True:
                        if run.stop_requested or run.status == "stopped":
                            if stopper and item.job_id:
                                try:
                                    stopper(item.job_id)
                                except Exception:
                                    pass
                            with self._lock:
                                item.status = "stopped"
                                item.finished_at = now_iso()
                                item.error = "Batch durduruldu."
                                self.save(run)
                            break
                        status = poller(job_id)
                        with self._lock:
                            item.progress = int(status.get("progress") or item.progress or 0)
                            if status.get("error"):
                                item.error = str(status.get("error"))[:1000]
                            self.save(run)
                        if status.get("status") in {"done", "error", "stopped"}:
                            with self._lock:
                                item.status = status.get("status")
                                item.progress = 100 if item.status == "done" else item.progress
                                item.finished_at = now_iso()
                                if item.status == "done":
                                    data = status.get("data") or {}
                                    report = data.get("report") or {}
                                    general = data.get("general") or {}
                                    item.result_summary = {
                                        "health_score": report.get("health_score"),
                                        "risk_level": report.get("risk_level"),
                                        "publish_status": report.get("publish_status"),
                                        "crawl_url_count": general.get("crawl_url_count"),
                                        "html_page_count": general.get("html_page_count"),
                                        "final_url": general.get("final_url"),
                                    }
                                run.log(f"Item tamamlandı: {item.label or item.url or item.project_id} -> {item.status}")
                                self.save(run)
                            break
                        time.sleep(1.2)
                except Exception as exc:
                    with self._lock:
                        item.status = "error"
                        item.error = str(exc)[:1000]
                        item.finished_at = now_iso()
                        run.log(f"Item hata: {item.label or item.url or item.project_id} -> {exc}")
                        self.save(run)
            with self._lock:
                if run.status != "stopped":
                    counts = run.counts()
                    run.status = "error" if counts.get("error", 0) and not counts.get("done", 0) else "done"
                run.finished_at = now_iso()
                run.current_item_id = ""
                run.log(f"Batch bitti. Durum: {run.status}")
                self.save(run)
        finally:
            with self._lock:
                self._threads.pop(batch_id, None)

    def export_items_csv(self, batch_id: str) -> str:
        run = self.get(batch_id)
        if not run:
            raise KeyError("Batch bulunamadı.")
        buffer = io.StringIO()
        fieldnames = ["batch_id", "batch_name", "item_id", "label", "url", "project_id", "profile_id", "status", "job_id", "progress", "error", "health_score", "risk_level", "publish_status", "crawl_url_count", "html_page_count", "final_url", "started_at", "finished_at"]
        writer = csv.DictWriter(buffer, fieldnames=fieldnames)
        writer.writeheader()
        for item in run.items:
            row = {
                "batch_id": run.id,
                "batch_name": run.name,
                "item_id": item.id,
                "label": item.label,
                "url": item.url,
                "project_id": item.project_id,
                "profile_id": item.profile_id,
                "status": item.status,
                "job_id": item.job_id,
                "progress": item.progress,
                "error": item.error,
                "started_at": item.started_at,
                "finished_at": item.finished_at,
            }
            row.update(item.result_summary or {})
            writer.writerow(row)
        return buffer.getvalue()
