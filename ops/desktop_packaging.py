from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any

APP_STAGE = "stage20-desktop-packaging"
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DESKTOP_PACKAGES_DIR = DATA_DIR / "desktop_packages"

EXCLUDE_DIRS = {
    "__pycache__", ".git", ".venv", "venv", "env", ".pytest_cache",
    "desktop_packages", "qa_runs", "pdf_exports", "report_bundles", "white_label_bundles",
    "report_packs", "batches", "projects", "history", "exports", "logs", "llm_cache",
}
EXCLUDE_FILES = {".env", "google_oauth_token.json", "google_oauth_state.json"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo", ".log", ".tmp"}

SAFE_RUNTIME_DIRS = [
    "data/projects",
    "data/batches",
    "data/report_packs",
    "data/report_bundles",
    "data/white_label_bundles",
    "data/pdf_exports",
    "data/qa_runs",
    "data/desktop_packages",
]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 20) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd or ROOT),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
        )
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "").strip()[-4000:],
            "stderr": (proc.stderr or "").strip()[-4000:],
            "duration_ms": int((time.perf_counter() - started) * 1000),
            "cmd": cmd,
        }
    except Exception as exc:
        return {
            "ok": False,
            "error": str(exc),
            "duration_ms": int((time.perf_counter() - started) * 1000),
            "cmd": cmd,
        }


def _read_requirements() -> list[str]:
    path = ROOT / "requirements.txt"
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip() and not line.strip().startswith("#")]


def _playwright_status() -> dict[str, Any]:
    try:
        import playwright  # type: ignore
        imported = True
        version = getattr(playwright, "__version__", "unknown")
    except Exception as exc:
        return {"installed": False, "browser_ready": False, "version": None, "error": str(exc)}
    probe = _run([sys.executable, "-c", "from playwright.sync_api import sync_playwright;\nwith sync_playwright() as p:\n    b=p.chromium.launch(headless=True); b.close(); print('ok')"], timeout=20)
    return {
        "installed": imported,
        "browser_ready": bool(probe.get("ok")),
        "version": version,
        "probe": probe,
        "install_command": "python -m playwright install chromium",
    }


def desktop_environment_status(include_playwright_probe: bool = False) -> dict[str, Any]:
    for rel in SAFE_RUNTIME_DIRS:
        (ROOT / rel).mkdir(parents=True, exist_ok=True)
    pip = _run([sys.executable, "-m", "pip", "--version"], timeout=10)
    flask_probe = _run([sys.executable, "-c", "import flask; print(flask.__version__)"], timeout=10)
    reqs = _read_requirements()
    runtime_writable: list[dict[str, Any]] = []
    for rel in SAFE_RUNTIME_DIRS:
        path = ROOT / rel
        ok = False
        err = ""
        try:
            path.mkdir(parents=True, exist_ok=True)
            probe = path / ".desktop_write_test"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink(missing_ok=True)
            ok = True
        except Exception as exc:
            err = str(exc)
        runtime_writable.append({"path": rel, "writable": ok, "error": err})
    status = {
        "stage": APP_STAGE,
        "generated_at": _now(),
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
            "machine": platform.machine(),
        },
        "python": {
            "executable": sys.executable,
            "version": platform.python_version(),
            "ok": sys.version_info >= (3, 10),
            "recommended": "Python 3.11+",
        },
        "pip": pip,
        "flask_import": flask_probe,
        "requirements": reqs,
        "runtime_dirs": runtime_writable,
        "commands": {
            "install_windows_bat": "INSTALL-WINDOWS.bat",
            "start_windows_bat": "START-WINDOWS.bat",
            "install_powershell": "powershell -ExecutionPolicy Bypass -File scripts/install_windows.ps1",
            "start_powershell": "powershell -ExecutionPolicy Bypass -File scripts/start_windows.ps1",
            "install_chromium": "python -m playwright install chromium",
            "qa": "python scripts/run_qa.py",
        },
    }
    if include_playwright_probe:
        status["playwright"] = _playwright_status()
    else:
        status["playwright"] = {"probe_skipped": True, "install_command": "python -m playwright install chromium"}
    return status


def _should_exclude(path: Path, root: Path) -> bool:
    rel_parts = path.relative_to(root).parts
    if any(part in EXCLUDE_DIRS for part in rel_parts):
        return True
    if path.name in EXCLUDE_FILES:
        return True
    if path.suffix.lower() in EXCLUDE_SUFFIXES:
        return True
    if path.name.startswith("seo-audit-suite-llm-v2-stage") and path.suffix == ".zip":
        return True
    return False


def _write_zip(zf: zipfile.ZipFile, file_path: Path, arcname: str) -> None:
    zf.write(str(file_path), arcname)


def create_portable_source_bundle(
    output_dir: Path | None = None,
    include_empty_runtime_dirs: bool = True,
    include_playwright_probe: bool = False,
) -> dict[str, Any]:
    output_dir = Path(output_dir or DESKTOP_PACKAGES_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    name = f"seo-audit-suite-desktop-portable-stage20-{stamp}"
    zip_path = output_dir / f"{name}.zip"
    manifest = {
        "name": name,
        "stage": APP_STAGE,
        "created_at": _now(),
        "source_root": str(ROOT),
        "excluded": {
            "dirs": sorted(EXCLUDE_DIRS),
            "files": sorted(EXCLUDE_FILES),
            "suffixes": sorted(EXCLUDE_SUFFIXES),
        },
        "environment": desktop_environment_status(include_playwright_probe=include_playwright_probe),
    }
    with tempfile.TemporaryDirectory(prefix="seo_audit_desktop_bundle_") as tmp_name:
        tmp_root = Path(tmp_name) / name
        tmp_root.mkdir(parents=True, exist_ok=True)
        copied = 0
        for path in ROOT.rglob("*"):
            if path == zip_path or _should_exclude(path, ROOT):
                continue
            rel = path.relative_to(ROOT)
            target = tmp_root / rel
            if path.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, target)
                copied += 1
        if include_empty_runtime_dirs:
            for rel in SAFE_RUNTIME_DIRS:
                p = tmp_root / rel
                p.mkdir(parents=True, exist_ok=True)
                keep = p / ".gitkeep"
                if not keep.exists():
                    keep.write_text("", encoding="utf-8")
        (tmp_root / "DESKTOP_PACKAGE_MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        (tmp_root / "README_DESKTOP_PORTABLE.md").write_text(_portable_readme(), encoding="utf-8")
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for file_path in tmp_root.rglob("*"):
                if file_path.is_file():
                    _write_zip(zf, file_path, str(file_path.relative_to(Path(tmp_name))).replace(os.sep, "/"))
    size = zip_path.stat().st_size if zip_path.exists() else 0
    result = {"ok": True, "path": str(zip_path), "filename": zip_path.name, "size_bytes": size, "copied_files": copied, "manifest": manifest}
    return result


def _portable_readme() -> str:
    return r"""# SEO Audit Suite — Desktop Portable Package

Bu paket Stage 20 masaüstü/portable kullanım hazırlığıdır. İçinde gerçek API anahtarı, OAuth tokenı veya yerel çalışma verisi bulunmamalıdır.

## Windows hızlı kurulum

1. ZIP'i kısa bir klasöre açın. Örnek: `C:\SEOAuditSuite`
2. `INSTALL-WINDOWS.bat` dosyasını çalıştırın.
3. `START-WINDOWS.bat` dosyasını çalıştırın.
4. Tarayıcıdan `http://127.0.0.1:5000` adresini açın.

## PowerShell alternatifi

```powershell
powershell -ExecutionPolicy Bypass -File scripts/install_windows.ps1
powershell -ExecutionPolicy Bypass -File scripts/start_windows.ps1
```

## PDF / Render için Chromium

PDF export, rendered crawl ve rendered accessibility için:

```bash
python -m playwright install chromium
```

## QA testi

```bash
python scripts/run_qa.py
```

## API anahtarları

`.env.example` dosyasını `.env` olarak kopyalayın ve sadece kendi bilgisayarınızda doldurun. `.env` dosyasını Git'e veya müşteriye göndermeyin.
"""


def latest_desktop_packages(limit: int = 20) -> list[dict[str, Any]]:
    DESKTOP_PACKAGES_DIR.mkdir(parents=True, exist_ok=True)
    rows = []
    for path in sorted(DESKTOP_PACKAGES_DIR.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]:
        rows.append({
            "filename": path.name,
            "path": str(path),
            "size_bytes": path.stat().st_size,
            "created_at": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
        })
    return rows


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="SEO Audit Suite desktop packaging helper")
    parser.add_argument("--status", action="store_true", help="Print environment status JSON")
    parser.add_argument("--build", action="store_true", help="Create portable desktop source ZIP")
    parser.add_argument("--probe-playwright", action="store_true", help="Launch Chromium probe while checking status")
    args = parser.parse_args()
    if args.build:
        print(json.dumps(create_portable_source_bundle(include_playwright_probe=args.probe_playwright), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(desktop_environment_status(include_playwright_probe=args.probe_playwright), ensure_ascii=False, indent=2))
