from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ops.pyinstaller_builder import build_pyinstaller_package, clean_pyinstaller_artifacts, pyinstaller_status


def main() -> int:
    parser = argparse.ArgumentParser(description="SEO Audit Suite PyInstaller builder")
    parser.add_argument("--app-name", default="SEOAuditSuite")
    parser.add_argument("--onedir", action="store_true", help="Build one-folder distribution")
    parser.add_argument("--onefile", action="store_true", help="Build single-file executable")
    parser.add_argument("--windowed", action="store_true", help="Hide console window")
    parser.add_argument("--prepare-only", action="store_true", help="Write runner/spec without running PyInstaller")
    parser.add_argument("--clean", action="store_true", help="Clean build/dist before build; with no build mode, only clean")
    parser.add_argument("--probe-playwright", action="store_true")
    parser.add_argument("--timeout", type=int, default=900)
    args = parser.parse_args()

    if args.clean and not (args.onedir or args.onefile or args.prepare_only):
        print(json.dumps(clean_pyinstaller_artifacts(), ensure_ascii=False, indent=2))
        return 0

    if args.prepare_only:
        res = build_pyinstaller_package(
            app_name=args.app_name,
            mode="onefile" if args.onefile else "onedir",
            console=not args.windowed,
            clean=args.clean,
            run_build=False,
            include_browser_probe=args.probe_playwright,
            timeout=args.timeout,
        )
    elif args.onedir or not args.onefile:
        res = build_pyinstaller_package(
            app_name=args.app_name,
            mode="onedir" if not args.onefile else "onefile",
            console=not args.windowed,
            clean=args.clean,
            run_build=True,
            include_browser_probe=args.probe_playwright,
            timeout=args.timeout,
        )
    else:
        res = pyinstaller_status(include_browser_probe=args.probe_playwright)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res.get("ok", True) else 1


if __name__ == "__main__":
    raise SystemExit(main())
