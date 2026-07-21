from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ops.qa_test_harness import qa_markdown_report, run_qa_suite

if __name__ == "__main__":
    result = run_qa_suite(app=None, root=ROOT)
    print(qa_markdown_report(result))
    verdict = result.get("summary", {}).get("verdict")
    raise SystemExit(0 if verdict in {"pass", "warn"} else 1)
