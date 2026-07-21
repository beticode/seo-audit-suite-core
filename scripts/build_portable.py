from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ops.desktop_packaging import create_portable_source_bundle

if __name__ == "__main__":
    print(json.dumps(create_portable_source_bundle(include_playwright_probe="--probe-playwright" in sys.argv), ensure_ascii=False, indent=2))
