from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any

STAGE = "stage33-saved-filter-presets-team-view-templates"
MANIFEST_REL = "static/assets/table-presets-manifest.json"

REQUIRED_MARKERS = {
    "preset_state": "tablePresets",
    "preset_loader": "loadTablePresetState",
    "preset_persist": "persistTablePresetState",
    "preset_save_action": "tv-save-preset",
    "preset_apply_action": "tv-apply-preset",
    "preset_delete_action": "tv-delete-preset",
    "preset_export_action": "table-presets-export-json",
    "preset_import_action": "table-presets-import-json",
    "preset_page": "Table Presets",
    "preset_storage_key": "seoAuditTablePresets",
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


def build_table_presets_manifest(root: str | Path) -> dict[str, Any]:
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

    preset_actions = sorted(set(re.findall(r"tv-(?:save|apply|delete)-preset|table-presets-[a-z-]+", js)))
    metrics = {
        "preset_action_count": len(preset_actions),
        "preset_actions": preset_actions,
        "local_storage_key": "seoAuditTablePresets" in js,
        "team_scope_present": "team" in js and "scope" in js,
        "export_import_present": "exportTablePresets" in js and "importTablePresets" in js,
        "toolbar_preset_buttons": all(x in js for x in ["tv-save-preset", "tv-apply-preset"]),
        "preset_page_present": "Table Presets" in html,
        "status_endpoint_frontend": "/api/table-presets/status" in js,
        "manifest_endpoint_frontend": "/api/table-presets/manifest" in js,
        "preset_css": ".table-preset" in css or ".preset" in css,
    }

    checks: list[dict[str, Any]] = []
    for item in marker_results:
        checks.append({
            "code": item["code"],
            "title": item["marker"],
            "status": item["status"],
            "severity": "error" if item["status"] == "fail" else "notice",
            "detail": "Marker bulundu." if item["found"] else "Beklenen preset/template markerı bulunamadı.",
        })
    derived = [
        ("team_scope_present", metrics["team_scope_present"], "Personal/team scope alanı hazır"),
        ("export_import_present", metrics["export_import_present"], "Preset JSON export/import helperları"),
        ("toolbar_preset_buttons", metrics["toolbar_preset_buttons"], "Tablo toolbar preset butonları"),
        ("preset_page_present", metrics["preset_page_present"], "Table Presets ana ekranı"),
        ("preset_css", metrics["preset_css"], "Preset UI CSS sınıfları"),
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
    score = max(0, 100 - fail_count * 12 - warn_count * 5)
    return {
        "stage": STAGE,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "summary": {
            "score": score,
            "ok": fail_count == 0,
            "message": "Saved filter preset ve team view template katmanı hazır." if fail_count == 0 else "Bazı table preset/template markerları eksik.",
        },
        "metrics": metrics,
        "features": [
            {"id": "named_presets", "title": "Named filter presets", "scope": "Tablo anahtarı bazlı arama/kolon/sıralama"},
            {"id": "team_templates", "title": "Team view templates", "scope": "JSON export/import ile ekip paylaşımı"},
            {"id": "preset_apply", "title": "Preset uygula", "scope": "Aktif tabloya tek tıkla uygulanır"},
            {"id": "preset_export", "title": "Preset JSON dışa aktar", "scope": "Secret içermez, localStorage temelli"},
            {"id": "preset_import", "title": "Preset JSON içe aktar", "scope": "Prompt üzerinden JSON paste"},
        ],
        "checks": checks,
        "assets": [
            _asset(root, "static/assets/app.bundle.js"),
            _asset(root, "static/assets/app.bundle.css"),
            _asset(root, "templates/index.html"),
            _asset(root, MANIFEST_REL),
        ],
        "storage_keys": ["seoAuditTablePresets"],
        "export_formats": ["json", "md", "csv"],
    }


def write_table_presets_manifest(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    payload = build_table_presets_manifest(root)
    out = root / MANIFEST_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def table_presets_status(root: str | Path) -> dict[str, Any]:
    payload = write_table_presets_manifest(root)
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
        "storage_keys": payload.get("storage_keys", []),
        "export_formats": payload.get("export_formats", []),
        "manifest": payload,
    }


def table_presets_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Stage 33 — Saved Filter Presets / Team View Templates",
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


def table_presets_csv(payload: dict[str, Any]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=["status", "code", "title", "severity", "detail"])
    writer.writeheader()
    for c in payload.get("checks", []):
        writer.writerow({k: c.get(k, "") for k in writer.fieldnames})
    return out.getvalue()


if __name__ == "__main__":
    data = table_presets_status(Path(__file__).resolve().parents[1])
    print(json.dumps(data, ensure_ascii=False, indent=2))
