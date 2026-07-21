from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

ASSET_DIR = Path("static") / "assets"
CSS_BUNDLE = ASSET_DIR / "app.bundle.css"
JS_BUNDLE = ASSET_DIR / "app.bundle.js"
MANIFEST = ASSET_DIR / "asset-manifest.json"
TEMPLATE = Path("templates") / "index.html"

INLINE_SCRIPT_RE = re.compile(r"<script(?![^>]+\bsrc\s*=)", re.I)
INLINE_STYLE_RE = re.compile(r"<style\b", re.I)
STYLE_ATTR_RE = re.compile(r"\sstyle\s*=", re.I)

RECOMMENDED_CSP = (
    "default-src 'self'; "
    "img-src 'self' data: https:; "
    "style-src 'self'; "
    "font-src 'self' data:; "
    "script-src 'self'; "
    "connect-src 'self'; "
    "frame-ancestors 'self'; "
    "base-uri 'self'; "
    "form-action 'self'"
)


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


def build_frontend_asset_manifest(root: str | Path) -> dict[str, Any]:
    root_path = Path(root)
    assets = {
        "css": asdict(_asset_info(root_path, CSS_BUNDLE)),
        "js": asdict(_asset_info(root_path, JS_BUNDLE)),
    }
    manifest = {
        "stage": "stage27-local-fonts-offline-assets",
        "generated_at": int(time.time()),
        "assets": assets,
        "recommended_csp": RECOMMENDED_CSP,
    }
    out = root_path / MANIFEST
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def scan_inline_frontend_markers(root: str | Path) -> dict[str, Any]:
    root_path = Path(root)
    template_text = _read(root_path / TEMPLATE)
    js_text = _read(root_path / JS_BUNDLE)
    css_text = _read(root_path / CSS_BUNDLE)
    return {
        "style_tag_count": len(INLINE_STYLE_RE.findall(template_text)),
        "script_tag_count": len(INLINE_SCRIPT_RE.findall(template_text)),
        "template_style_attr_count": len(STYLE_ATTR_RE.findall(template_text)),
        "js_style_attr_count": len(STYLE_ATTR_RE.findall(js_text)),
        "css_import_count": css_text.count("@import"),
        "template_has_external_css": "assets/app.bundle.css" in template_text,
        "template_has_external_js": "assets/app.bundle.js" in template_text,
    }


def frontend_asset_status(root: str | Path) -> dict[str, Any]:
    root_path = Path(root)
    manifest = build_frontend_asset_manifest(root_path)
    inline = scan_inline_frontend_markers(root_path)
    assets = manifest.get("assets") or {}
    csp_ready = bool(
        assets.get("css", {}).get("exists")
        and assets.get("js", {}).get("exists")
        and inline.get("style_tag_count", 1) == 0
        and inline.get("script_tag_count", 1) == 0
        and inline.get("template_style_attr_count", 1) == 0
        and inline.get("js_style_attr_count", 1) == 0
        and inline.get("template_has_external_css")
        and inline.get("template_has_external_js")
    )
    if csp_ready:
        summary = "Inline style/script temiz; UI assetleri static dosyalara ayrıldı ve remote font izni olmadan CSP enforce için hazır görünüyor."
    else:
        summary = "CSP enforce öncesi kalan inline işaretleri veya eksik static assetler var; ayrıntılar tabloda."
    return {
        "stage": "stage27-local-fonts-offline-assets",
        "csp_ready": csp_ready,
        "summary": summary,
        "assets": assets,
        "inline_scan": inline,
        "recommended_csp": RECOMMENDED_CSP,
    }
