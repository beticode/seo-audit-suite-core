"""Stage 52 regression tests: SQLite-backed job persistence."""
from __future__ import annotations

import json
import tempfile
import threading
import time
import unittest
from pathlib import Path


class Stage52JobStoreBasicTest(unittest.TestCase):
    def setUp(self):
        from core.job_store import JobStore
        self.tmpdir = tempfile.TemporaryDirectory()
        self.store = JobStore(Path(self.tmpdir.name) / "jobs.db")

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_upsert_then_load_round_trip(self):
        self.store.upsert(
            job_id="abc123",
            status="running",
            progress=42,
            domain="https://example.com/",
            project_id="proj-1",
        )
        row = self.store.load("abc123")
        self.assertIsNotNone(row)
        self.assertEqual(row["status"], "running")
        self.assertEqual(row["progress"], 42)
        self.assertEqual(row["domain"], "https://example.com/")
        self.assertEqual(row["project_id"], "proj-1")
        self.assertIsNone(row["snapshot"])

    def test_upsert_preserves_started_at_on_update(self):
        self.store.upsert(job_id="x", status="running", progress=10, started_at=1700000000.0)
        time.sleep(0.01)
        self.store.upsert(job_id="x", status="done", progress=100, finished_at=1700000060.0)
        row = self.store.load("x")
        self.assertEqual(row["status"], "done")
        self.assertEqual(row["progress"], 100)
        self.assertEqual(row["started_at"], 1700000000.0)
        self.assertEqual(row["finished_at"], 1700000060.0)

    def test_upsert_with_snapshot_json_round_trip(self):
        snapshot = {"domain": "example.com", "report": {"health_score": 87}, "pages": [{"url": "/", "status_code": 200}]}
        self.store.upsert(job_id="snap1", status="done", progress=100, snapshot=snapshot)
        row = self.store.load("snap1")
        self.assertEqual(row["snapshot"]["report"]["health_score"], 87)
        self.assertEqual(row["snapshot"]["pages"][0]["url"], "/")

    def test_mark_interrupted_jobs_flips_running_rows(self):
        self.store.upsert(job_id="r1", status="running", progress=30)
        self.store.upsert(job_id="r2", status="pending", progress=0)
        self.store.upsert(job_id="r3", status="done", progress=100)
        flipped = self.store.mark_interrupted_jobs()
        self.assertEqual(flipped, 2)
        self.assertEqual(self.store.load("r1")["status"], "interrupted")
        self.assertEqual(self.store.load("r2")["status"], "interrupted")
        # Done jobs untouched.
        self.assertEqual(self.store.load("r3")["status"], "done")

    def test_list_returns_newest_first(self):
        self.store.upsert(job_id="old", status="done", progress=100)
        time.sleep(0.02)
        self.store.upsert(job_id="new", status="done", progress=100)
        rows = self.store.list(limit=10)
        self.assertEqual(rows[0]["job_id"], "new")
        self.assertEqual(rows[1]["job_id"], "old")

    def test_list_respects_status_filter(self):
        self.store.upsert(job_id="a", status="done", progress=100)
        self.store.upsert(job_id="b", status="error", progress=20, error="boom")
        self.store.upsert(job_id="c", status="done", progress=100)
        done_rows = self.store.list(limit=10, status="done")
        self.assertEqual({r["job_id"] for r in done_rows}, {"a", "c"})

    def test_delete_removes_row(self):
        self.store.upsert(job_id="gone", status="done")
        self.assertTrue(self.store.delete("gone"))
        self.assertIsNone(self.store.load("gone"))
        self.assertFalse(self.store.delete("gone"))  # second delete is a no-op

    def test_cleanup_old_drops_stale_rows(self):
        self.store.upsert(job_id="old", status="done", progress=100)
        # Manually backdate updated_at.
        import sqlite3
        with sqlite3.connect(str(self.store.db_path)) as conn:
            conn.execute("UPDATE jobs SET updated_at = ? WHERE job_id = ?",
                         (time.time() - 60 * 86400, "old"))
            conn.commit()
        self.store.upsert(job_id="fresh", status="done", progress=100)
        removed = self.store.cleanup_old(keep_days=30)
        self.assertEqual(removed, 1)
        self.assertIsNone(self.store.load("old"))
        self.assertIsNotNone(self.store.load("fresh"))


class Stage52JobStoreConcurrencyTest(unittest.TestCase):
    def setUp(self):
        from core.job_store import JobStore
        self.tmpdir = tempfile.TemporaryDirectory()
        self.store = JobStore(Path(self.tmpdir.name) / "jobs.db")

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_concurrent_upserts_serialize_without_errors(self):
        # Many threads write to the same job_id and to different job_ids
        # at once. The shared write_lock + SQLite WAL should keep this
        # from raising "database is locked" or losing rows.
        errors: list[Exception] = []

        def worker(idx: int):
            try:
                for i in range(20):
                    self.store.upsert(job_id=f"job-{idx}", status="running", progress=i * 5)
                self.store.upsert(job_id=f"job-{idx}", status="done", progress=100)
            except Exception as exc:
                errors.append(exc)

        threads = [threading.Thread(target=worker, args=(i,)) for i in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(errors, [])
        rows = self.store.list(limit=50)
        self.assertEqual(len(rows), 8)
        for row in rows:
            self.assertEqual(row["status"], "done")
            self.assertEqual(row["progress"], 100)


class Stage52WebAppIntegrationTest(unittest.TestCase):
    """End-to-end check: register a job, persist it, load it back from
    the SQLite store after we wipe the in-memory dict."""

    def test_status_endpoint_falls_back_to_persisted_snapshot(self):
        from flask.testing import FlaskClient
        import importlib
        import web_app
        importlib.reload(web_app)  # fresh JOB_STORE bound to current DATA_DIR

        client: FlaskClient = web_app.app.test_client()
        # Persist a synthetic completed job directly to the store.
        synth_snapshot = {"domain": "https://example.com/", "report": {"health_score": 91}}
        web_app.JOB_STORE.upsert(
            job_id="persisted-test-1",
            status="done",
            progress=100,
            domain="https://example.com/",
            snapshot=synth_snapshot,
            logs_tail=["log A", "log B"],
        )
        # No matching worker in memory.
        with web_app.JOBS_LOCK:
            web_app.JOBS.pop("persisted-test-1", None)

        resp = client.get("/api/status/persisted-test-1")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        self.assertEqual(body.get("status"), "done")
        self.assertTrue(body.get("persisted"))
        self.assertEqual(body["data"]["report"]["health_score"], 91)
        # Cleanup
        web_app.JOB_STORE.delete("persisted-test-1")

    def test_jobs_listing_endpoint_returns_persisted_rows(self):
        import importlib
        import web_app
        importlib.reload(web_app)

        web_app.JOB_STORE.upsert(job_id="list-a", status="done", progress=100)
        web_app.JOB_STORE.upsert(job_id="list-b", status="error", progress=50, error="boom")

        client = web_app.app.test_client()
        resp = client.get("/api/jobs?limit=10")
        self.assertEqual(resp.status_code, 200)
        body = resp.get_json()
        ids = {row["job_id"] for row in body["jobs"]}
        self.assertIn("list-a", ids)
        self.assertIn("list-b", ids)

        resp = client.get("/api/jobs?status=done&limit=10")
        body = resp.get_json()
        ids = {row["job_id"] for row in body["jobs"]}
        self.assertIn("list-a", ids)
        self.assertNotIn("list-b", ids)
        # Cleanup
        web_app.JOB_STORE.delete("list-a")
        web_app.JOB_STORE.delete("list-b")


if __name__ == "__main__":
    unittest.main()
