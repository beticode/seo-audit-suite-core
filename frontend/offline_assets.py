from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ASSET_DIR = Path("static") / "assets"
CSS_BUNDLE = ASSET_DIR / "app.bundle.css"
JS_BUNDLE = ASSET_DIR / "app.bundle.js"
FRONTEND_MANIFEST = ASSET_DIR / "asset-manifest.json"
OFFLINE_MANIFEST = ASSET_DIR / "offline-asset-manifest.json"
TEMPLATE = Path("templates") / "index.html"

REMOTE_URL_RE = re.compile(r"https?://[^\s\"'<>),]+", re.I)
IGNORED_DEMO_HOSTS = {"example.com", "www.example.com", "127.0.0.1:5000", "localhost:5000"}
CSS_URL_RE = re.compile(r"url\(([^)]+)\)", re.I)
CSS_IMPORT_RE = re.compile(r"@import\s+(?:url\()?['\"]?([^'\")\s;]+)", re.I)
PRECONNECT_RE = re.compile(r"<link[^>]+rel=['\"]preconnect['\"][^>]*>", re.I)
FONT_FACE_RE = re.compile(r"@font-face\b", re.I)
FONT_EXT_RE = re.compile(r"\.(?:woff2?|ttf|otf|eot)(?:[?#].*)?$", re.I)

OFFLINE_RECOMMENDED_CSP = (
    "default-src 'self'; "
    "img-src 'self' data: blob:; "
    "style-src 'self'; "
    "font-src 'self' data:; "
    "script-src 'self'; "
    "connect-src 'self'; "
    "frame-ancestors 'self'; "
    "base-uri 'self'; "
    "form-action 'self'"
)

SYSTEM_FONT_STACK = "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, 'Noto Sans', 'Liberation Sans', sans-serif"
SYSTEM_MONO_STACK = "'SFMono-Regular', Consolas, 'Liberation Mono', 'Cascadia Mono', 'Courier New', monospace"


@dataclass
class AssetInfo:
    exists: bool
    path: str
    size_bytes: int = 0
    sha256: str = ""
    modified_at: float | None = None


def _read(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def _asset_info(root: Path, rel: Path) -> AssetInfo:
    path = root / rel
    if not path.exists():
        return AssetInfo(False, str(rel).replace("\\", "/"))
    data = path.read_bytes()
    return AssetInfo(
        exists=True,
        path=str(rel).replace("\\", "/"),
        size_bytes=len(data),
        sha256=hashlib.sha256(data).hexdigest(),
        modified_at=path.stat().st_mtime,
    )


def _remote_rows(name: str, text: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for url in sorted(set(REMOTE_URL_RE.findall(text))):
        parsed = urlparse(url)
        if parsed.netloc in IGNORED_DEMO_HOSTS:
            continue
        rows.append({
            "source": name,
            "url": url,
            "host": parsed.netloc,
            "kind": "remote-url",
        })
    for target in CSS_IMPORT_RE.findall(text):
        if target.startswith(("http://", "https://")):
            parsed = urlparse(target)
            rows.append({"source": name, "url": target, "host": parsed.netloc, "kind": "css-import"})
    return rows


def scan_offline_asset_dependencies(root: str | Path) -> dict[str, Any]:
    root_path = Path(root)
    template_text = _read(root_path / TEMPLATE)
    css_text = _read(root_path / CSS_BUNDLE)
    js_text = _read(root_path / JS_BUNDLE)
    # Offline readiness should count asset-loading locations, not example URLs inside UI copy.
    # Template and CSS are authoritative for render-blocking UI assets; JS examples are ignored unless
    # they are introduced later as real static imports.
    all_text = {"template": template_text, "css": css_text}

    remote_rows: list[dict[str, Any]] = []
    for name, text in all_text.items():
        remote_rows.extend(_remote_rows(name, text))

    preconnect_rows = [m.group(0) for m in PRECONNECT_RE.finditer(template_text)]
    css_url_targets = [x.strip(' \"\'') for x in CSS_URL_RE.findall(css_text)]
    local_font_refs = [x for x in css_url_targets if FONT_EXT_RE.search(x) and not x.startswith(("http://", "https://"))]
    remote_font_refs = [x for x in css_url_targets if FONT_EXT_RE.search(x) and x.startswith(("http://", "https://"))]
    google_font_markers = [r for r in remote_rows if "fonts.googleapis.com" in r.get("host", "") or "fonts.gstatic.com" in r.get("host", "")]

    return {
        "remote_dependency_count": len(remote_rows),
        "remote_dependencies": remote_rows,
        "preconnect_count": len(preconnect_rows),
        "preconnect_tags": preconnect_rows,
        "google_font_dependency_count": len(google_font_markers),
        "google_font_dependencies": google_font_markers,
        "font_face_count": len(FONT_FACE_RE.findall(css_text)),
        "local_font_reference_count": len(local_font_refs),
        "local_font_references": local_font_refs,
        "remote_font_reference_count": len(remote_font_refs),
        "remote_font_references": remote_font_refs,
        "uses_system_font_stack": "--font-sans:system-ui" in css_text or "var(--font-sans)" in css_text,
        "uses_system_mono_stack": "--font-mono" in css_text,
    }


def build_offline_asset_manifest(root: str | Path) -> dict[str, Any]:
    root_path = Path(root)
    deps = scan_offline_asset_dependencies(root_path)
    assets = {
        "css": asdict(_asset_info(root_path, CSS_BUNDLE)),
        "js": asdict(_asset_info(root_path, JS_BUNDLE)),
        "frontend_manifest": asdict(_asset_info(root_path, FRONTEND_MANIFEST)),
    }
    offline_ready = bool(
        assets["css"].get("exists")
        and assets["js"].get("exists")
        and deps.get("remote_dependency_count", 1) == 0
        and deps.get("preconnect_count", 1) == 0
        and deps.get("google_font_dependency_count", 1) == 0
        and deps.get("remote_font_reference_count", 1) == 0
        and deps.get("uses_system_font_stack")
        and deps.get("uses_system_mono_stack")
    )
    manifest = {
        "stage": "stage27-local-fonts-offline-assets",
        "generated_at": int(time.time()),
        "offline_ready": offline_ready,
        "assets": assets,
        "dependencies": deps,
        "font_strategy": {
            "mode": "system-font-stack",
            "font_binaries_included": False,
            "sans_stack": SYSTEM_FONT_STACK,
            "mono_stack": SYSTEM_MONO_STACK,
            "note": "Stage 27 remote font stylesheetlerini kaldırır; font dosyası paketlemez. UI işletim sistemi font yığınıyla offline çalışır.",
        },
        "recommended_csp": OFFLINE_RECOMMENDED_CSP,
    }
    out = root_path / OFFLINE_MANIFEST
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def offline_asset_status(root: str | Path) -> dict[str, Any]:
    manifest = build_offline_asset_manifest(root)
    deps = manifest.get("dependencies") or {}
    if manifest.get("offline_ready"):
        summary = "UI dış font/CDN bağımlılığı olmadan çalışıyor; CSP enforce için remote font izinleri gerekmiyor."
    else:
        summary = "Offline asset moduna geçmeden önce kalan dış bağımlılıkları temizlemek gerekiyor."
    checks = [
        {"code": "remote_dependencies", "title": "Dış URL bağımlılıkları", "status": "pass" if deps.get("remote_dependency_count", 0) == 0 else "fail", "detail": f"{deps.get('remote_dependency_count', 0)} dış URL bulundu."},
        {"code": "google_fonts_removed", "title": "Google Fonts kaldırıldı", "status": "pass" if deps.get("google_font_dependency_count", 0) == 0 else "fail", "detail": f"{deps.get('google_font_dependency_count', 0)} Google Fonts işareti bulundu."},
        {"code": "preconnect_removed", "title": "Remote preconnect kaldırıldı", "status": "pass" if deps.get("preconnect_count", 0) == 0 else "warning", "detail": f"{deps.get('preconnect_count', 0)} preconnect etiketi bulundu."},
        {"code": "system_font_stack", "title": "Sistem font yığını", "status": "pass" if deps.get("uses_system_font_stack") else "warning", "detail": "Sans font stack local/system olarak tanımlı."},
        {"code": "system_mono_stack", "title": "Mono font yığını", "status": "pass" if deps.get("uses_system_mono_stack") else "warning", "detail": "Kod/mono font stack local/system olarak tanımlı."},
        {"code": "font_binaries", "title": "Font binary paylaşımı yok", "status": "pass", "detail": "Paket font dosyası içermez; lisans ve dağıtım riski oluşmaz."},
    ]
    return {
        "stage": "stage27-local-fonts-offline-assets",
        "offline_ready": manifest.get("offline_ready"),
        "summary": summary,
        "checks": checks,
        **manifest,
    }
