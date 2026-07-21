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

STAGE = "stage34-team-preset-library-project-shared-views"
MANIFEST_REL = "static/assets/team-preset-library-manifest.json"

REQUIRED_MARKERS = {
    "library_state": "teamPresetLibrary",
    "library_loader": "loadTeamPresetLibraryState",
    "library_persist": "persistTeamPresetLibraryState",
    "library_save_action": "team-preset-library-save-current",
    "library_apply_action": "team-preset-library-apply",
    "library_delete_action": "team-preset-library-delete",
    "library_export_action": "team-preset-library-export-json",
    "library_import_action": "team-preset-library-import-json",
    "library_page": "Preset Library",
    "library_storage_key": "seoAuditTeamPresetLibrary",
    "project_scope": "project_key",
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


def build_team_preset_library_manifest(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    js_path = root / "static/assets/app.bundle.js"
    css_path = root / "static/assets/app.bundle.css"
    html_path = root / "templates/index.html"
    js = _read(js_path)
    css = _read(css_path)
    html = _read(html_path)
    combined = "\n".join([js, css, html])

    checks: list[dict[str, Any]] = []
    for code, marker in REQUIRED_MARKERS.items():
        found = marker in combined
        checks.append({
            "code": code,
            "title": marker,
            "status": "pass" if found else "fail",
            "severity": "error" if not found else "notice",
            "detail": "Marker bulundu." if found else "Beklenen team preset/project shared view markerı bulunamadı.",
        })

    library_actions = sorted(set(re.findall(r"team-preset-library-[a-z-]+", js)))
    metrics = {
        "library_action_count": len(library_actions),
        "library_actions": library_actions,
        "local_storage_key": "seoAuditTeamPresetLibrary" in js,
        "project_level_present": "project_key" in js and "currentProjectId" in js,
        "publish_current_present": "saveTeamPresetLibraryFromCurrent" in js,
        "apply_library_present": "applyTeamPresetLibrary" in js,
        "export_import_present": "exportTeamPresetLibrary" in js and "importTeamPresetLibrary" in js,
        "library_page_present": "Preset Library" in html,
        "status_endpoint_frontend": "/api/team-preset-library/status" in js,
        "manifest_endpoint_frontend": "/api/team-preset-library/manifest" in js,
        "preset_bridge_present": "state.tablePresets" in js and "teamPresetLibrary" in js,
        "library_css": ".preset-library" in css or ".table-preset" in css,
    }

    derived = [
        ("project_level_present", metrics["project_level_present"], "Project-level shared view scope hazır"),
        ("publish_current_present", metrics["publish_current_present"], "Mevcut presetlerden library bundle oluşturma"),
        ("apply_library_present", metrics["apply_library_present"], "Library bundle'ı tablo presetlerine uygulama"),
        ("export_import_present", metrics["export_import_present"], "Team library JSON export/import helperları"),
        ("library_page_present", metrics["library_page_present"], "Preset Library ana ekranı"),
        ("preset_bridge_present", metrics["preset_bridge_present"], "Stage 33 presetleriyle köprü"),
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
    score = max(0, 100 - fail_count * 10 - warn_count * 5)
    return {
        "stage": STAGE,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "summary": {
            "score": score,
            "ok": fail_count == 0,
            "message": "Team preset library ve project-level shared view katmanı hazır." if fail_count == 0 else "Bazı team preset library markerları eksik.",
        },
        "metrics": metrics,
        "features": [
            {"id": "project_shared_views", "title": "Project-level shared views", "scope": "Proje/site bazlı preset paketleri"},
            {"id": "team_library", "title": "Team preset library", "scope": "Ekipte paylaşılabilir JSON preset bundle"},
            {"id": "publish_current", "title": "Publish current presets", "scope": "Mevcut team/personal presetleri library bundle'a dönüştürür"},
            {"id": "apply_library", "title": "Apply library bundle", "scope": "Kütüphane paketini aktif tablo presetlerine ekler"},
            {"id": "safe_local_storage", "title": "Secret-free local storage", "scope": "API key/token saklamaz"},
        ],
        "checks": checks,
        "assets": [
            _asset(root, "static/assets/app.bundle.js"),
            _asset(root, "static/assets/app.bundle.css"),
            _asset(root, "templates/index.html"),
            _asset(root, MANIFEST_REL),
        ],
        "storage_keys": ["seoAuditTeamPresetLibrary", "seoAuditTablePresets"],
        "export_formats": ["json", "md", "csv"],
    }


def write_team_preset_library_manifest(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    payload = build_team_preset_library_manifest(root)
    out = root / MANIFEST_REL
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def team_preset_library_status(root: str | Path) -> dict[str, Any]:
    payload = write_team_preset_library_manifest(root)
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


def team_preset_library_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# Stage 34 — Team Preset Library / Project-level Shared Views",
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


def team_preset_library_csv(payload: dict[str, Any]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=["status", "code", "title", "severity", "detail"])
    writer.writeheader()
    for c in payload.get("checks", []):
        writer.writerow({k: c.get(k, "") for k in writer.fieldnames})
    return out.getvalue()


if __name__ == "__main__":
    data = team_preset_library_status(Path(__file__).resolve().parents[1])
    print(json.dumps(data, ensure_ascii=False, indent=2))
