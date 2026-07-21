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
from datetime import datetime
from pathlib import Path
from typing import Any

APP_STAGE = "stage22-desktop-shell-launcher"
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
SHELL_PACKAGES_DIR = DATA_DIR / "shell_packages"

EXCLUDE_DIRS = {
    "__pycache__", ".git", ".venv", "venv", "env", ".pytest_cache",
    "desktop_packages", "exe_builds", "shell_packages", "qa_runs", "pdf_exports",
    "report_bundles", "white_label_bundles", "report_packs", "batches", "projects",
    "history", "exports", "logs", "llm_cache",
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
    "data/exe_builds",
    "data/shell_packages",
]


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _run(cmd: list[str], timeout: int = 12) -> dict[str, Any]:
    started = time.perf_counter()
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(ROOT),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
        )
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": (proc.stdout or "").strip()[-2500:],
            "stderr": (proc.stderr or "").strip()[-2500:],
            "duration_ms": int((time.perf_counter() - started) * 1000),
            "cmd": cmd,
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc), "duration_ms": int((time.perf_counter() - started) * 1000), "cmd": cmd}


def _module_probe(module_name: str, attr_name: str | None = None) -> dict[str, Any]:
    code = f"import {module_name} as m; print(getattr(m, '__version__', 'ok'))"
    if attr_name:
        code = f"import {module_name} as m; print(hasattr(m, '{attr_name}'))"
    return _run([sys.executable, "-c", code], timeout=10)


def desktop_shell_status(probe_webview: bool = False) -> dict[str, Any]:
    SHELL_PACKAGES_DIR.mkdir(parents=True, exist_ok=True)
    runtime_rows: list[dict[str, Any]] = []
    for rel in SAFE_RUNTIME_DIRS:
        path = ROOT / rel
        err = ""
        ok = False
        try:
            path.mkdir(parents=True, exist_ok=True)
            test_file = path / ".shell_write_test"
            test_file.write_text("ok", encoding="utf-8")
            test_file.unlink(missing_ok=True)
            ok = True
        except Exception as exc:
            err = str(exc)
        runtime_rows.append({"path": rel, "writable": ok, "error": err})

    launcher_syntax = _run([sys.executable, "-m", "py_compile", "desktop_shell_launcher.py"], timeout=12)
    flask_probe = _module_probe("flask")
    pywebview_probe = _module_probe("webview") if probe_webview else {"probe_skipped": True, "install_command": "python -m pip install pywebview"}
    launcher_import = _run([sys.executable, "-c", "import desktop_shell_launcher; print('ok')"], timeout=12)

    return {
        "stage": APP_STAGE,
        "generated_at": _now(),
        "platform": {"system": platform.system(), "release": platform.release(), "machine": platform.machine()},
        "python": {"executable": sys.executable, "version": platform.python_version(), "ok": sys.version_info >= (3, 10)},
        "flask_import": flask_probe,
        "pywebview": pywebview_probe,
        "launcher_syntax": launcher_syntax,
        "launcher_import": launcher_import,
        "runtime_dirs": runtime_rows,
        "commands": {
            "desktop_shell_bat": "START-DESKTOP-SHELL.bat",
            "desktop_shell_powershell": "powershell -ExecutionPolicy Bypass -File scripts/start_desktop_shell.ps1",
            "browser_fallback": "python desktop_shell_launcher.py --mode browser",
            "webview": "python desktop_shell_launcher.py --mode webview",
            "auto": "python desktop_shell_launcher.py --mode auto",
        },
    }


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


def _launcher_readme() -> str:
    return r"""# SEO Audit Suite — Desktop Shell Launcher

Bu paket Stage 22 masaüstü kabuk/launcher hazırlığıdır. Amaç Flask tabanlı uygulamayı tarayıcı sekmesi yerine tek komutla yerel masaüstü penceresi gibi açmaktır.

## Windows hızlı kullanım

```bat
INSTALL-WINDOWS.bat
START-DESKTOP-SHELL.bat
```

## PowerShell

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start_desktop_shell.ps1
```

## Modlar

```bash
python desktop_shell_launcher.py --mode auto
python desktop_shell_launcher.py --mode webview
python desktop_shell_launcher.py --mode browser
```

- `auto`: pywebview varsa pencere açar, yoksa varsayılan tarayıcıya düşer.
- `webview`: pywebview zorunlu kabul edilir.
- `browser`: yalnızca yerel sunucuyu başlatır ve tarayıcı açar.

## pywebview kurulumu

```bash
python -m pip install pywebview
```

Not: pywebview isteğe bağlıdır. Kurulu değilse normal tarayıcı modu çalışmaya devam eder.

## API anahtarları

`.env` dosyasını kendin oluştur. Bu paket `.env`, OAuth tokenları ve runtime verilerini içermez.
"""


def create_shell_bundle(output_dir: Path | None = None, include_empty_runtime_dirs: bool = True, probe_webview: bool = False) -> dict[str, Any]:
    output_dir = Path(output_dir or SHELL_PACKAGES_DIR)
    output_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    name = f"seo-audit-suite-desktop-shell-stage22-{stamp}"
    zip_path = output_dir / f"{name}.zip"
    manifest = {
        "name": name,
        "stage": APP_STAGE,
        "created_at": _now(),
        "source_root": str(ROOT),
        "environment": desktop_shell_status(probe_webview=probe_webview),
        "excluded": {"dirs": sorted(EXCLUDE_DIRS), "files": sorted(EXCLUDE_FILES), "suffixes": sorted(EXCLUDE_SUFFIXES)},
    }
    copied = 0
    with tempfile.TemporaryDirectory(prefix="seo_audit_shell_bundle_") as tmp_name:
        tmp_root = Path(tmp_name) / name
        tmp_root.mkdir(parents=True, exist_ok=True)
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
                (p / ".gitkeep").write_text("", encoding="utf-8")
        (tmp_root / "DESKTOP_SHELL_MANIFEST.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        (tmp_root / "README_DESKTOP_SHELL.md").write_text(_launcher_readme(), encoding="utf-8")
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for file_path in tmp_root.rglob("*"):
                if file_path.is_file():
                    zf.write(str(file_path), str(file_path.relative_to(Path(tmp_name))).replace(os.sep, "/"))
    return {"ok": True, "path": str(zip_path), "filename": zip_path.name, "size_bytes": zip_path.stat().st_size, "copied_files": copied, "manifest": manifest}


def latest_shell_packages(limit: int = 20) -> list[dict[str, Any]]:
    SHELL_PACKAGES_DIR.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    for path in sorted(SHELL_PACKAGES_DIR.glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]:
        rows.append({
            "filename": path.name,
            "path": str(path),
            "size_bytes": path.stat().st_size,
            "created_at": datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds"),
        })
    return rows


if __name__ == "__main__":
    print(json.dumps(desktop_shell_status(probe_webview=True), ensure_ascii=False, indent=2))
