from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from frontend.ui_performance_budget import build_ui_performance_manifest

if __name__ == "__main__":
    result = build_ui_performance_manifest(ROOT)
    print(json.dumps({"ok": result["ok"], "score": result["score"], "counts": result["check_counts"]}, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result.get("ok") else 1)
