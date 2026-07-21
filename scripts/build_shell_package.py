from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ops.desktop_shell_packaging import create_shell_bundle, desktop_shell_status


def main() -> int:
    parser = argparse.ArgumentParser(description="Build SEO Audit Suite desktop shell portable ZIP")
    parser.add_argument("--status", action="store_true")
    parser.add_argument("--probe-webview", action="store_true")
    args = parser.parse_args()
    if args.status:
        print(json.dumps(desktop_shell_status(probe_webview=args.probe_webview), ensure_ascii=False, indent=2))
        return 0
    result = create_shell_bundle(probe_webview=args.probe_webview)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
