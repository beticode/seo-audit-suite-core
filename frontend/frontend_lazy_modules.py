from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path
from typing import Any

MODULE_DEFINITIONS: list[dict[str, Any]] = [
    {"id": "core", "path": "static/assets/modules/route-core.js", "routes": ["dashboard", "audit", "seo", "pagespeed", "report", "settings"], "description": "Dashboard, audit, SEO, PageSpeed and report route activation metadata.", "budget_gzip_bytes": 16_000},
    {"id": "workflow", "path": "static/assets/modules/route-workflow.js", "routes": ["projects", "batch", "packs"], "description": "Project, batch queue and report-pack workflow route activation metadata.", "budget_gzip_bytes": 16_000},
    {"id": "admin", "path": "static/assets/modules/route-admin.js", "routes": ["desktop", "exe", "shell", "local", "production", "assets", "offline", "uibudget", "lazy", "recovery", "qa", "uistate", "tableviews", "tableexport", "tablepresets", "presetlibrary"], "description": "Local admin, packaging, QA, recovery, UI state and diagnostics route activation metadata.", "budget_gzip_bytes": 18_000},
    {"id": "charts", "path": "static/assets/modules/charts.js", "routes": ["charts"], "description": "Grafikler sayfası: inline SVG grafik bileşenleri; harici kütüphane ve ağ çağrısı yok.", "budget_gzip_bytes": 30_000},
    {"id": "charts-css", "path": "static/assets/modules/charts.css", "routes": ["charts"], "description": "Grafikler sayfası stilleri (CSP uyumlu, inline style yok).", "budget_gzip_bytes": 12_000},
    {"id": "control-registry", "path": "static/assets/modules/control-registry.js", "routes": ["audit", "seo", "pagespeed", "report", "settings"], "description": "Static fallback snapshot for /api/control-registry; backend is the canonical source.", "budget_gzip_bytes": 45_000},
]
MANIFEST_PATH = "static/assets/lazy-module-manifest.json"

def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def _asset_info(root: Path, rel_path: str) -> dict[str, Any]:
    path = root / rel_path
    if not path.exists():
        return {"path": rel_path, "exists": False, "size_bytes": 0, "gzip_bytes": 0, "sha256": ""}
    data = path.read_bytes()
    return {"path": rel_path, "exists": True, "size_bytes": len(data), "gzip_bytes": len(gzip.compress(data, compresslevel=9)), "sha256": _sha256(data)}

def build_lazy_module_manifest(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    modules: list[dict[str, Any]] = []
    for item in MODULE_DEFINITIONS:
        info = _asset_info(root, item["path"])
        budget = int(item.get("budget_gzip_bytes") or 0)
        info.update({"id": item["id"], "routes": item.get("routes", []), "description": item.get("description", ""), "budget_gzip_bytes": budget, "within_budget": bool(info["exists"] and (not budget or info["gzip_bytes"] <= budget))})
        modules.append(info)
    totals = {"module_count": len(modules), "existing_module_count": sum(1 for m in modules if m.get("exists")), "total_size_bytes": sum(int(m.get("size_bytes") or 0) for m in modules), "total_gzip_bytes": sum(int(m.get("gzip_bytes") or 0) for m in modules), "over_budget_count": sum(1 for m in modules if m.get("exists") and not m.get("within_budget")), "missing_count": sum(1 for m in modules if not m.get("exists"))}
    manifest = {"stage": "stage47-backend-control-registry", "strategy": "route-based dynamic import + backend-first control registry", "modules": modules, "totals": totals}
    out = root / MANIFEST_PATH
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest

def lazy_module_status(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    manifest = build_lazy_module_manifest(root)
    app_js = root / "static/assets/app.bundle.js"
    html = root / "templates/index.html"
    app_text = app_js.read_text(encoding="utf-8", errors="ignore") if app_js.exists() else ""
    html_text = html.read_text(encoding="utf-8", errors="ignore") if html.exists() else ""
    checks: list[dict[str, Any]] = []
    def add(code: str, ok: bool, detail: str, severity: str = "warning") -> None:
        checks.append({"code": code, "status": "pass" if ok else "warn", "severity": "notice" if ok else severity, "detail": detail})
    add("dynamic_import_present", "import(" in app_text, "app.bundle.js route modules için dynamic import kullanıyor.")
    add("control_registry_backend", "/api/control-registry" in app_text and "static-fallback" in app_text, "Control registry backend API üzerinden yükleniyor; static JS yalnız fallback.")
    add("lazy_tab_present", "data-page=\"lazy\"" in html_text and "JS Modules" in html_text, "JS Modules paneli template içinde mevcut.")
    add("all_modules_exist", manifest["totals"]["missing_count"] == 0, "Tüm lazy module dosyaları mevcut.", "error")
    add("chunks_within_budget", manifest["totals"]["over_budget_count"] == 0, "Lazy chunk gzip bütçeleri aşılıyor mu kontrol edildi.")
    add("manifest_written", (root / MANIFEST_PATH).exists(), "lazy-module-manifest.json üretildi.")
    fail_count = sum(1 for c in checks if c["status"] != "pass" and c.get("severity") == "error")
    warn_count = sum(1 for c in checks if c["status"] != "pass")
    score = max(0, 100 - fail_count * 30 - warn_count * 8)
    ok = fail_count == 0 and warn_count == 0
    return {"ok": ok, "score": score, "summary": "Route-based lazy loading hazır." if ok else "Lazy module katmanında uyarılar var.", "manifest": manifest, "modules": manifest["modules"], "totals": manifest["totals"], "checks": checks}

if __name__ == "__main__":
    print(json.dumps(lazy_module_status(Path(__file__).resolve().parents[1]), ensure_ascii=False, indent=2))
