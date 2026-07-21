from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
import time
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
EXE_BUILD_DIR = DATA_DIR / "exe_builds"
SPEC_FILE = ROOT / "SEOAuditSuite.spec"
RUNNER_FILE = ROOT / "run_desktop_app.py"
APP_NAME_DEFAULT = "SEOAuditSuite"

RUNTIME_EXCLUDE_NAMES = {
    ".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache",
    "desktop_packages", "exe_builds", "shell_packages", "qa_runs", "pdf_exports", "report_bundles",
    "white_label_bundles", "report_packs", "batches", "projects", "history",
    "exports", "logs", "llm_cache", "build", "dist",
}
SECRET_NAMES = {".env", "google_oauth_token.json", "google_oauth_state.json"}

HIDDEN_IMPORTS = [
    "flask", "jinja2", "werkzeug", "requests", "bs4", "chardet",
    "defusedxml", "defusedxml.ElementTree", "playwright", "playwright.sync_api",
    "llm_client", "authority_providers", "integration_services", "segment_explorer",
    "project_profiles", "batch_manager", "report_pack_builder", "client_bundle_builder",
    "white_label_report", "server_pdf_exporter", "qa_test_harness", "desktop_packaging",
    "pyinstaller_builder", "desktop_shell_packaging", "desktop_shell_launcher",
    "local_settings_backup", "crash_diagnostics", "production_hardening", "frontend_assets",
]

DATA_DIRS = ["templates", "static"]
OPTIONAL_DATA_FILES = [".env.example", "README_WINDOWS_INSTALL.md", "README_DESKTOP_SHELL.md", "README_FRONTEND_ASSETS_CSP.md", "ASAMALI_GELISTIRME_YOL_HARITASI.md"]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _run(cmd: list[str], cwd: Path | None = None, timeout: int = 120) -> dict[str, Any]:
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
            "stdout": (proc.stdout or "").strip()[-8000:],
            "stderr": (proc.stderr or "").strip()[-8000:],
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


def _pyinstaller_version() -> dict[str, Any]:
    return _run([sys.executable, "-m", "PyInstaller", "--version"], timeout=20)


def _playwright_browser_hint() -> dict[str, Any]:
    probe = _run([
        sys.executable,
        "-c",
        "from playwright.sync_api import sync_playwright\nwith sync_playwright() as p:\n    b=p.chromium.launch(headless=True); b.close(); print('ok')",
    ], timeout=30)
    return {
        "browser_ready": bool(probe.get("ok")),
        "install_command": "python -m playwright install chromium",
        "probe": probe,
    }


def ensure_runner_file() -> Path:
    RUNNER_FILE.write_text(
        '''from __future__ import annotations\n\nimport os\nimport threading\nimport webbrowser\n\nfrom web_app import APP_TITLE, APP_VERSION, app\n\n\ndef _open_browser(host: str, port: int) -> None:\n    if os.getenv("SEO_AUDIT_AUTO_OPEN_BROWSER", "1").strip().lower() in {"0", "false", "no", "off"}:\n        return\n    try:\n        webbrowser.open(f"http://{host}:{port}")\n    except Exception:\n        pass\n\n\nif __name__ == "__main__":\n    host = os.getenv("SEO_AUDIT_HOST", "127.0.0.1")\n    port = int(os.getenv("SEO_AUDIT_PORT", "5000"))\n    threading.Timer(1.2, _open_browser, args=(host, port)).start()\n    print(f"{APP_TITLE} {APP_VERSION} -> http://{host}:{port}")\n    app.run(host=host, port=port, debug=False, threaded=True)\n''',
        encoding="utf-8",
    )
    return RUNNER_FILE


def _spec_datas() -> list[tuple[str, str]]:
    datas: list[tuple[str, str]] = []
    for rel in DATA_DIRS:
        if (ROOT / rel).exists():
            datas.append((rel, rel))
    for rel in OPTIONAL_DATA_FILES:
        if (ROOT / rel).exists():
            datas.append((rel, "."))
    return datas


def generate_spec(app_name: str = APP_NAME_DEFAULT, onefile: bool = False, console: bool = True) -> dict[str, Any]:
    ensure_runner_file()
    app_name = _safe_app_name(app_name or APP_NAME_DEFAULT)
    datas = _spec_datas()
    datas_repr = "[\n" + "\n".join(f"    ({src!r}, {dest!r})," for src, dest in datas) + "\n]"
    hidden_repr = "[\n" + "\n".join(f"    {h!r}," for h in HIDDEN_IMPORTS) + "\n]"
    if onefile:
        collect_block = f"""
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name={app_name!r},
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console={bool(console)!r},
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
"""
    else:
        collect_block = f"""
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name={app_name!r},
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console={bool(console)!r},
    disable_windowed_traceback=False,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name={app_name!r},
)
"""
    spec = f"""# -*- mode: python ; coding: utf-8 -*-\n# Auto-generated by Stage 21 PyInstaller builder.\n\nblock_cipher = None\n\na = Analysis(\n    ['run_desktop_app.py'],\n    pathex=[],\n    binaries=[],\n    datas={datas_repr},\n    hiddenimports={hidden_repr},\n    hookspath=[],\n    hooksconfig={{}},\n    runtime_hooks=[],\n    excludes=['tkinter', 'pytest'],\n    win_no_prefer_redirects=False,\n    win_private_assemblies=False,\n    cipher=block_cipher,\n    noarchive=False,\n)\npyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)\n{collect_block}\n"""
    SPEC_FILE.write_text(spec, encoding="utf-8")
    return {"ok": True, "spec_path": str(SPEC_FILE), "app_name": app_name, "onefile": onefile, "console": console, "datas": datas, "hiddenimports": HIDDEN_IMPORTS}


def _safe_app_name(name: str) -> str:
    clean = "".join(ch for ch in name.strip() if ch.isalnum() or ch in {"-", "_"})
    return clean or APP_NAME_DEFAULT


def pyinstaller_status(include_browser_probe: bool = False) -> dict[str, Any]:
    EXE_BUILD_DIR.mkdir(parents=True, exist_ok=True)
    version = _pyinstaller_version()
    status: dict[str, Any] = {
        "stage": "stage21-pyinstaller-exe-builder",
        "generated_at": _now(),
        "platform": platform.platform(),
        "python": {"version": sys.version.split()[0], "executable": sys.executable},
        "pyinstaller": {
            "installed": bool(version.get("ok")),
            "version": (version.get("stdout") or version.get("stderr") or "").strip(),
            "probe": version,
            "install_command": "python -m pip install pyinstaller",
        },
        "runner": {"exists": RUNNER_FILE.exists(), "path": str(RUNNER_FILE)},
        "spec": {"exists": SPEC_FILE.exists(), "path": str(SPEC_FILE)},
        "output_dir": str(EXE_BUILD_DIR),
        "dist_exists": (ROOT / "dist").exists(),
        "build_exists": (ROOT / "build").exists(),
        "packages": latest_exe_packages(10),
        "commands": {
            "prepare": "python scripts/build_exe.py --prepare-only",
            "build_onedir": "python scripts/build_exe.py --onedir",
            "build_onefile": "python scripts/build_exe.py --onefile",
            "clean": "python scripts/build_exe.py --clean",
        },
    }
    if include_browser_probe:
        status["playwright"] = _playwright_browser_hint()
    else:
        status["playwright"] = {"browser_ready": None, "install_command": "python -m playwright install chromium"}
    return status


def latest_exe_packages(limit: int = 20) -> list[dict[str, Any]]:
    EXE_BUILD_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    for path in sorted(EXE_BUILD_DIR.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)[: max(1, min(limit, 100))]:
        rows.append({
            "filename": path.name,
            "path": str(path),
            "size_bytes": path.stat().st_size,
            "created_at": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
        })
    return rows


def _zip_dir(src_dir: Path, target_zip: Path) -> None:
    with zipfile.ZipFile(target_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for path in src_dir.rglob("*"):
            if path.is_dir():
                continue
            rel = path.relative_to(src_dir)
            if any(part in RUNTIME_EXCLUDE_NAMES for part in rel.parts):
                continue
            if path.name in SECRET_NAMES:
                continue
            zf.write(path, rel.as_posix())


def build_pyinstaller_package(
    app_name: str = APP_NAME_DEFAULT,
    mode: str = "onedir",
    console: bool = True,
    clean: bool = False,
    run_build: bool = True,
    include_browser_probe: bool = False,
    timeout: int = 900,
) -> dict[str, Any]:
    EXE_BUILD_DIR.mkdir(parents=True, exist_ok=True)
    app_name = _safe_app_name(app_name or APP_NAME_DEFAULT)
    mode = (mode or "onedir").lower().strip()
    onefile = mode == "onefile"
    spec_info = generate_spec(app_name=app_name, onefile=onefile, console=console)
    if clean:
        for rel in ["build", "dist"]:
            shutil.rmtree(ROOT / rel, ignore_errors=True)
    result: dict[str, Any] = {
        "ok": True,
        "generated_at": _now(),
        "app_name": app_name,
        "mode": mode,
        "console": console,
        "spec": spec_info,
        "build_ran": False,
        "package": None,
    }
    if include_browser_probe:
        result["playwright"] = _playwright_browser_hint()
    if not run_build:
        result["message"] = "Spec ve runner hazırlandı; build çalıştırılmadı."
        return result
    py_installed = _pyinstaller_version()
    if not py_installed.get("ok"):
        result["ok"] = False
        result["error"] = "PyInstaller kurulu değil. Önce: python -m pip install pyinstaller"
        result["pyinstaller_probe"] = py_installed
        return result
    cmd = [sys.executable, "-m", "PyInstaller", str(SPEC_FILE), "--noconfirm"]
    build = _run(cmd, cwd=ROOT, timeout=max(60, int(timeout)))
    result["build_ran"] = True
    result["build"] = build
    if not build.get("ok"):
        result["ok"] = False
        result["error"] = "PyInstaller build hatası. stdout/stderr alanlarını kontrol edin."
        return result
    dist_item = ROOT / "dist" / (f"{app_name}.exe" if onefile else app_name)
    if not dist_item.exists():
        # On non-Windows onefile output has no .exe suffix.
        alt = ROOT / "dist" / app_name
        if alt.exists():
            dist_item = alt
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    zip_path = EXE_BUILD_DIR / f"{app_name}-{mode}-{timestamp}.zip"
    if dist_item.is_dir():
        _zip_dir(dist_item, zip_path)
    else:
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            zf.write(dist_item, dist_item.name)
    result["package"] = {
        "filename": zip_path.name,
        "path": str(zip_path),
        "size_bytes": zip_path.stat().st_size,
        "created_at": _now(),
    }
    return result


def clean_pyinstaller_artifacts() -> dict[str, Any]:
    removed = []
    for rel in ["build", "dist", "__pycache__"]:
        path = ROOT / rel
        if path.exists():
            shutil.rmtree(path, ignore_errors=True)
            removed.append(rel)
    return {"ok": True, "removed": removed, "generated_at": _now()}
