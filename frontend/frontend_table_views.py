from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

STAGE = "stage31-table-filtering-column-views"
MANIFEST_REL = "static/assets/table-views-manifest.json"

REQUIRED_MARKERS = {
    "table_view_state": "tableViews",
    "table_search_state": "tableSearch",
    "table_hidden_columns": "tableHiddenColumns",
    "table_saved_views": "tableSavedViews",
    "render_table_toolbar": "renderTableToolbar",
    "apply_table_view_state": "applyTableViewState",
    "save_table_view": "saveTableView",
    "column_toggle_action": "tv-col-toggle",
    "search_action": "tv-search",
    "saved_view_action": "tv-save-view",
}


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return ""


def _sha256(path: Path) -> str:
    if not path.exists():
        return ""
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _gzip_size(path: Path) -> int:
    if not path.exists():
        return 0
    return len(gzip.compress(path.read_bytes(), compresslevel=9))


def _asset(path: Path, rel: str) -> dict[str, Any]:
    full = path / rel
    return {
        "path": rel,
        "exists": full.exists(),
        "size_bytes": full.stat().st_size if full.exists() else 0,
        "gzip_bytes": _gzip_size(full),
        "sha256": _sha256(full),
    }


def build_table_views_manifest(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    js_path = root / "static/assets/app.bundle.js"
    css_path = root / "static/assets/app.bundle.css"
    html_path = root / "templates/index.html"
    js = _read(js_path)
    css = _read(css_path)
    html = _read(html_path)

    marker_results = []
    for code, marker in REQUIRED_MARKERS.items():
        found = marker in js or marker in html or marker in css
        marker_results.append({
            "code": code,
            "marker": marker,
            "status": "pass" if found else "fail",
            "found": found,
        })

    metrics = {
        "render_table_calls": len(re.findall(r"renderTable\(", js)),
        "table_toolbar_css": ".table-view-toolbar" in css,
        "saved_views_css": ".table-view-menu" in css,
        "table_views_page": "Table Views" in html,
        "status_endpoint_frontend": "/api/table-views/status" in js,
        "manifest_endpoint_frontend": "/api/table-views/manifest" in js,
        "local_storage_keys": sorted(set(re.findall(r"seoAuditTable[A-Za-z]+", js))),
        "input_delegation": "addEventListener('input'" in js and "tv-search" in js,
        "change_delegation": "addEventListener('change'" in js and "tv-col-toggle" in js,
    }

    checks = []
    for item in marker_results:
        checks.append({
            "code": item["code"],
            "title": item["marker"],
            "status": item["status"],
            "severity": "error" if item["status"] == "fail" else "notice",
            "detail": "Marker bulundu." if item["found"] else "Beklenen frontend marker bulunamadı.",
        })
    derived = [
        ("table_toolbar_css", metrics["table_toolbar_css"], "Tablo toolbar CSS sınıfları"),
        ("saved_views_css", metrics["saved_views_css"], "Kolon/görünüm menüsü CSS sınıfları"),
        ("table_views_page", metrics["table_views_page"], "Table Views ana ekranı"),
        ("input_delegation", metrics["input_delegation"], "Arama input event delegation"),
        ("change_delegation", metrics["change_delegation"], "Kolon checkbox change delegation"),
    ]
    for code, ok, title in derived:
        checks.append({
            "code": code,
            "title": title,
            "status": "pass" if ok else "fail",
            "severity": "error" if not ok else "notice",
            "detail": "Aktif." if ok else "Eksik.",
        })

    fail_count = sum(1 for c in checks if c["status"] == "fail")
    warn_count = sum(1 for c in checks if c["status"] == "warn")
    score = max(0, 100 - fail_count * 16 - warn_count * 6)
    return {
        "stage": STAGE,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "summary": {
            "score": score,
            "ok": fail_count == 0,
            "message": "Table filtering/column/saved views katmanı hazır." if fail_count == 0 else "Bazı table view markerları eksik.",
        },
        "metrics": metrics,
        "features": [
            {"id": "quick_search", "title": "Tablo içi hızlı arama", "scope": "Tüm renderTable() çıktıları"},
            {"id": "column_visibility", "title": "Kolon gizle/göster", "scope": "Tablo anahtarı bazlı"},
            {"id": "saved_views", "title": "Local saved views", "scope": "Tarayıcı localStorage"},
            {"id": "virtualization_aware", "title": "Virtual table uyumlu", "scope": "Stage 30 windowing ile birlikte"},
            {"id": "reset_controls", "title": "Arama/kolon/görünüm sıfırlama", "scope": "Tablo toolbar"},
        ],
        "checks": checks,
        "assets": [
            _asset(root, "static/assets/app.bundle.js"),
            _asset(root, "static/assets/app.bundle.css"),
            _asset(root, "templates/index.html"),
            _asset(root, MANIFEST_REL),
        ],
        "storage_keys": [
            "seoAuditTableViews",
            "seoAuditTableSearch",
            "seoAuditTableHiddenColumns",
        ],
    }


def write_table_views_manifest(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    payload = build_table_views_manifest(root)
    out = root / MANIFEST_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def table_views_status(root: str | Path) -> dict[str, Any]:
    payload = write_table_views_manifest(root)
    summary = payload.get("summary", {})
    checks = payload.get("checks", [])
    counts = {
        "pass": sum(1 for c in checks if c.get("status") == "pass"),
        "warn": sum(1 for c in checks if c.get("status") == "warn"),
        "fail": sum(1 for c in checks if c.get("status") == "fail"),
        "total": len(checks),
    }
    return {
        "ok": bool(summary.get("ok")),
        "score": summary.get("score", 0),
        "summary": summary.get("message", ""),
        "counts": counts,
        "metrics": payload.get("metrics", {}),
        "features": payload.get("features", []),
        "checks": checks,
        "assets": payload.get("assets", []),
        "manifest": payload,
    }


def table_views_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Stage 31 — Table Filtering / Column Visibility / Saved Views",
        "",
        f"Skor: **{payload.get('score', 0)}/100**",
        "",
        payload.get("summary", ""),
        "",
        "## Özellikler",
    ]
    for feat in payload.get("features") or payload.get("manifest", {}).get("features", []):
        lines.append(f"- **{feat.get('title','-')}** — {feat.get('scope','')}")
    lines.extend(["", "## Kontroller"])
    for c in payload.get("checks", []):
        lines.append(f"- `{c.get('status','-')}` **{c.get('code','-')}** — {c.get('detail','')}")
    return "\n".join(lines) + "\n"


def table_views_csv(payload: dict[str, Any]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=["status", "code", "title", "severity", "detail"])
    writer.writeheader()
    for c in payload.get("checks", []):
        writer.writerow({k: c.get(k, "") for k in writer.fieldnames})
    return out.getvalue()


if __name__ == "__main__":
    data = table_views_status(Path(__file__).resolve().parents[1])
    print(json.dumps(data, ensure_ascii=False, indent=2))
