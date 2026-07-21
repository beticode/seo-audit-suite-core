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

STAGE = "stage32-advanced-table-export-filtered-export"
MANIFEST_REL = "static/assets/table-export-manifest.json"

REQUIRED_MARKERS = {
    "export_registry": "tableExportRegistry",
    "export_helpers": "exportVisibleTable",
    "export_csv_action": "tv-export-csv",
    "export_json_action": "tv-export-json",
    "export_md_action": "tv-export-md",
    "filtered_export_note": "Filtered Export",
    "table_export_page": "Table Export",
    "download_blob": "downloadBlob",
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


def _asset(root: Path, rel: str) -> dict[str, Any]:
    full = root / rel
    return {
        "path": rel,
        "exists": full.exists(),
        "size_bytes": full.stat().st_size if full.exists() else 0,
        "gzip_bytes": _gzip_size(full),
        "sha256": _sha256(full),
    }


def build_table_export_manifest(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    js_path = root / "static/assets/app.bundle.js"
    css_path = root / "static/assets/app.bundle.css"
    html_path = root / "templates/index.html"
    js = _read(js_path)
    css = _read(css_path)
    html = _read(html_path)
    combined = "\n".join([js, css, html])

    marker_results = []
    for code, marker in REQUIRED_MARKERS.items():
        found = marker in combined
        marker_results.append({
            "code": code,
            "marker": marker,
            "status": "pass" if found else "fail",
            "found": found,
        })

    export_actions = sorted(set(re.findall(r"tv-export-[a-z]+", js)))
    metrics = {
        "client_export_actions": export_actions,
        "client_export_action_count": len(export_actions),
        "download_blob_present": "function downloadBlob" in js,
        "table_export_registry": "tableExportRegistry" in js,
        "filtered_rows_snapshot": "state.tableExportRegistry[view.key]" in js,
        "toolbar_export_buttons": all(x in js for x in ["tv-export-csv", "tv-export-json", "tv-export-md"]),
        "table_export_page": "Table Export" in html,
        "status_endpoint_frontend": "/api/table-export/status" in js,
        "manifest_endpoint_frontend": "/api/table-export/manifest" in js,
        "export_endpoint_frontend": "/api/table-export/export" in js,
        "csv_export_helper": "function tableRowsToCsv" in js,
        "json_export_helper": "function tableRowsToJson" in js,
        "markdown_export_helper": "function tableRowsToMarkdown" in js,
    }

    checks: list[dict[str, Any]] = []
    for item in marker_results:
        checks.append({
            "code": item["code"],
            "title": item["marker"],
            "status": item["status"],
            "severity": "error" if item["status"] == "fail" else "notice",
            "detail": "Marker bulundu." if item["found"] else "Beklenen export marker bulunamadı.",
        })
    derived = [
        ("download_blob_present", metrics["download_blob_present"], "downloadBlob helper mevcut"),
        ("registry_snapshot", metrics["table_export_registry"] and metrics["filtered_rows_snapshot"], "Aktif tablo görünümü snapshot olarak tutuluyor"),
        ("toolbar_export_buttons", metrics["toolbar_export_buttons"], "CSV/JSON/Markdown export butonları toolbar içinde"),
        ("table_export_page", metrics["table_export_page"], "Table Export ana ekranı"),
        ("client_export_helpers", metrics["csv_export_helper"] and metrics["json_export_helper"] and metrics["markdown_export_helper"], "Client-side CSV/JSON/Markdown helperları"),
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
    score = max(0, 100 - fail_count * 14 - warn_count * 5)
    return {
        "stage": STAGE,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "summary": {
            "score": score,
            "ok": fail_count == 0,
            "message": "Filtered table export katmanı hazır." if fail_count == 0 else "Bazı filtered table export markerları eksik.",
        },
        "metrics": metrics,
        "features": [
            {"id": "active_view_csv", "title": "Aktif görünümü CSV dışa aktar", "scope": "Arama + sıralama + görünen kolonlar"},
            {"id": "active_view_json", "title": "Aktif görünümü JSON dışa aktar", "scope": "Tablo metadata + satırlar"},
            {"id": "active_view_markdown", "title": "Aktif görünümü Markdown tablo olarak dışa aktar", "scope": "Hızlı paylaşım / dokümantasyon"},
            {"id": "registry", "title": "Render edilen tablolar için export registry", "scope": "Geçerli UI oturumu"},
            {"id": "virtualization_aware", "title": "Virtual table uyumlu export", "scope": "Ekranda görünen DOM değil, filtrelenmiş veri export edilir"},
        ],
        "checks": checks,
        "assets": [
            _asset(root, "static/assets/app.bundle.js"),
            _asset(root, "static/assets/app.bundle.css"),
            _asset(root, "templates/index.html"),
            _asset(root, MANIFEST_REL),
        ],
        "formats": ["csv", "json", "md"],
    }


def write_table_export_manifest(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    payload = build_table_export_manifest(root)
    out = root / MANIFEST_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def table_export_status(root: str | Path) -> dict[str, Any]:
    payload = write_table_export_manifest(root)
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
        "formats": payload.get("formats", []),
        "manifest": payload,
    }


def table_export_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Stage 32 — Advanced Table Export / Filtered Export Mode",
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


def table_export_csv(payload: dict[str, Any]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=["status", "code", "title", "severity", "detail"])
    writer.writeheader()
    for c in payload.get("checks", []):
        writer.writerow({k: c.get(k, "") for k in writer.fieldnames})
    return out.getvalue()


if __name__ == "__main__":
    data = table_export_status(Path(__file__).resolve().parents[1])
    print(json.dumps(data, ensure_ascii=False, indent=2))
