from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import os
import re
from pathlib import Path
from typing import Any

MANIFEST_PATH = "static/assets/ui-state-virtualization-manifest.json"
DEFAULT_VIRTUAL_THRESHOLD = 150
DEFAULT_VIRTUAL_PAGE_SIZE = 100


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _asset_info(root: Path, rel_path: str) -> dict[str, Any]:
    path = root / rel_path
    if not path.exists():
        return {"path": rel_path, "exists": False, "size_bytes": 0, "gzip_bytes": 0, "sha256": ""}
    data = path.read_bytes()
    return {
        "path": rel_path,
        "exists": True,
        "size_bytes": len(data),
        "gzip_bytes": len(gzip.compress(data, compresslevel=9)),
        "sha256": _sha256(data),
    }


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name, "")
    try:
        value = int(raw)
        return value if value > 0 else default
    except Exception:
        return default


def _feature_checks(root: Path) -> list[dict[str, Any]]:
    js = _read(root / "static/assets/app.bundle.js")
    html = _read(root / "templates/index.html")
    css = _read(root / "static/assets/app.bundle.css")

    checks: list[dict[str, Any]] = []

    def add(code: str, ok: bool, detail: str, severity: str = "warning", evidence: dict[str, Any] | None = None) -> None:
        checks.append({
            "code": code,
            "status": "pass" if ok else "warn",
            "severity": "notice" if ok else severity,
            "detail": detail,
            "evidence": evidence or {},
        })

    add("ui_store_present", "const UIStore" in js and "UIStore.set" in js, "Merkezi UIStore yardımcı katmanı app.bundle.js içinde mevcut.")
    add("virtual_table_present", "function renderVirtualTable" in js and "data-action=\"vt-more\"" in js, "Büyük tablolar için virtualized renderTable katmanı mevcut.")
    add("virtual_actions_present", "vt-more" in js and "vt-all" in js and "vt-reset" in js, "+100 / tümünü göster / sıfırla eylemleri bağlı.")
    add("ui_state_panel_present", "data-page=\"uistate\"" in html and "UI State" in html, "UI State paneli template içinde mevcut.")
    add("ui_state_endpoint_calls", "/api/ui-state/status" in js and "/api/ui-state/manifest" in js, "Frontend UI State endpointlerini çağırıyor.")
    add("virtual_css_present", ".virtual-table-meta" in css and ".virtual-progress" in css, "Virtual table yardımcı CSS sınıfları mevcut.")
    add("render_table_uses_virtual", ("return renderVirtualTable(tableKey, columns, data);" in js) or ("renderVirtualTable(tableKey, view.visibleColumns, view.rows" in js), "renderTable fonksiyonu büyük veri setlerinde virtual table katmanına yönlendiriliyor.", "error")
    add("no_document_write", "document.write" not in js, "document.write kullanımı yok; CSP ve UI performans açısından temiz.")
    return checks


def build_ui_state_virtualization_manifest(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    threshold = _env_int("SEO_AUDIT_UI_VIRTUAL_THRESHOLD", DEFAULT_VIRTUAL_THRESHOLD)
    page_size = _env_int("SEO_AUDIT_UI_VIRTUAL_PAGE_SIZE", DEFAULT_VIRTUAL_PAGE_SIZE)
    files = [
        _asset_info(root, "static/assets/app.bundle.js"),
        _asset_info(root, "static/assets/app.bundle.css"),
        _asset_info(root, "templates/index.html"),
    ]
    js = _read(root / "static/assets/app.bundle.js")
    table_calls = len(re.findall(r"renderTable\(", js))
    direct_tbody_loops = len(re.findall(r"<tbody>|html\.push\('<tr>'\)", js))
    checks = _feature_checks(root)
    warn_count = sum(1 for c in checks if c["status"] != "pass" and c.get("severity") != "error")
    fail_count = sum(1 for c in checks if c["status"] != "pass" and c.get("severity") == "error")
    score = max(0, 100 - fail_count * 30 - warn_count * 8)
    manifest = {
        "stage": "stage30-frontend-state-store-ui-virtualization",
        "strategy": "central UIStore + threshold-based virtual table rendering",
        "thresholds": {
            "virtual_threshold_rows": threshold,
            "virtual_page_size_rows": page_size,
            "estimated_dom_warning_rows": 250,
            "estimated_dom_error_rows": 1000,
        },
        "assets": files,
        "metrics": {
            "render_table_call_markers": table_calls,
            "direct_tbody_loop_markers": direct_tbody_loops,
            "virtualized_render_table": "function renderVirtualTable" in js,
            "central_ui_store": "const UIStore" in js,
        },
        "checks": checks,
        "summary": {
            "ok": fail_count == 0,
            "score": score,
            "warnings": warn_count,
            "failures": fail_count,
            "message": "UI state/virtualization katmanı hazır." if fail_count == 0 else "UI state/virtualization katmanında kritik eksik var.",
        },
    }
    out = root / MANIFEST_PATH
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def ui_state_virtualization_status(root: str | Path) -> dict[str, Any]:
    root = Path(root)
    manifest = build_ui_state_virtualization_manifest(root)
    checks = manifest.get("checks") or []
    return {
        "ok": bool(manifest.get("summary", {}).get("ok")),
        "score": manifest.get("summary", {}).get("score", 0),
        "summary": manifest.get("summary", {}).get("message", "-"),
        "manifest": manifest,
        "thresholds": manifest.get("thresholds", {}),
        "metrics": manifest.get("metrics", {}),
        "checks": checks,
        "assets": manifest.get("assets", []),
    }


def ui_state_virtualization_markdown(payload: dict[str, Any]) -> str:
    manifest = payload.get("manifest") or payload
    summary = manifest.get("summary") or {}
    thresholds = manifest.get("thresholds") or {}
    metrics = manifest.get("metrics") or {}
    lines = [
        "# Stage 30 — UI State Store / Virtualization",
        "",
        f"- Stage: {manifest.get('stage', '-')}",
        f"- Skor: {summary.get('score', '-')}/100",
        f"- Karar: {'PASS' if summary.get('ok') else 'KONTROL'}",
        f"- Strateji: {manifest.get('strategy', '-')}",
        "",
        "## Thresholds",
        "",
    ]
    for key, value in thresholds.items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## Metrics", ""])
    for key, value in metrics.items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## Checks", ""])
    for item in manifest.get("checks", []) or []:
        lines.append(f"- {item.get('status', '-').upper()} — `{item.get('code', '-')}`: {item.get('detail', '-')}")
    return "\n".join(lines)


def ui_state_virtualization_csv(payload: dict[str, Any]) -> str:
    manifest = payload.get("manifest") or payload
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["code", "status", "severity", "detail", "evidence"])
    writer.writeheader()
    for item in manifest.get("checks", []) or []:
        writer.writerow({
            "code": item.get("code"),
            "status": item.get("status"),
            "severity": item.get("severity"),
            "detail": item.get("detail"),
            "evidence": json.dumps(item.get("evidence") or {}, ensure_ascii=False),
        })
    return buf.getvalue()


if __name__ == "__main__":
    print(json.dumps(ui_state_virtualization_status(Path(__file__).resolve().parents[1]), ensure_ascii=False, indent=2))
