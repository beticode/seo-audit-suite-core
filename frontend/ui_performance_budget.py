from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import os
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

ASSET_DIR = Path("static") / "assets"
CSS_BUNDLE = ASSET_DIR / "app.bundle.css"
JS_BUNDLE = ASSET_DIR / "app.bundle.js"
FRONTEND_MANIFEST = ASSET_DIR / "asset-manifest.json"
OFFLINE_MANIFEST = ASSET_DIR / "offline-asset-manifest.json"
UI_PERF_MANIFEST = ASSET_DIR / "ui-performance-manifest.json"
TEMPLATE = Path("templates") / "index.html"

DEFAULT_BUDGETS = {
    "css_max_bytes": 160_000,
    "js_max_bytes": 900_000,
    "total_max_bytes": 1_100_000,
    "css_gzip_max_bytes": 45_000,
    "js_gzip_max_bytes": 260_000,
    "total_gzip_max_bytes": 300_000,
    "html_template_max_bytes": 80_000,
    "js_line_max": 4_500,
    "css_line_max": 2_000,
    "css_rule_max": 2_000,
}

BUDGET_ENV_MAP = {
    "css_max_bytes": "SEO_AUDIT_UI_BUDGET_CSS_BYTES",
    "js_max_bytes": "SEO_AUDIT_UI_BUDGET_JS_BYTES",
    "total_max_bytes": "SEO_AUDIT_UI_BUDGET_TOTAL_BYTES",
    "css_gzip_max_bytes": "SEO_AUDIT_UI_BUDGET_CSS_GZIP_BYTES",
    "js_gzip_max_bytes": "SEO_AUDIT_UI_BUDGET_JS_GZIP_BYTES",
    "total_gzip_max_bytes": "SEO_AUDIT_UI_BUDGET_TOTAL_GZIP_BYTES",
    "html_template_max_bytes": "SEO_AUDIT_UI_BUDGET_HTML_BYTES",
    "js_line_max": "SEO_AUDIT_UI_BUDGET_JS_LINES",
    "css_line_max": "SEO_AUDIT_UI_BUDGET_CSS_LINES",
    "css_rule_max": "SEO_AUDIT_UI_BUDGET_CSS_RULES",
}

JS_SMELL_PATTERNS = {
    "eval_usage": re.compile(r"\beval\s*\(", re.I),
    "document_write": re.compile(r"document\.write\s*\(", re.I),
    "sync_xhr_hint": re.compile(r"XMLHttpRequest\s*\([^)]*\).*?\.open\s*\([^,]+,[^,]+,[^,]+,\s*false", re.I | re.S),
    "inline_html_style_generation": re.compile(r"style\s*=", re.I),
    "console_log_count": re.compile(r"\bconsole\.(log|debug|info)\s*\(", re.I),
}

CSS_COMPLEXITY_PATTERNS = {
    "important_count": re.compile(r"!important", re.I),
    "universal_selector_count": re.compile(r"(^|[\s,{>+~])\*([\s,{>+~.#:\[]|$)"),
    "transition_all_count": re.compile(r"transition\s*:[^;]*\ball\b", re.I),
    "import_count": re.compile(r"@import\b", re.I),
}


@dataclass
class AssetPerfInfo:
    exists: bool
    path: str
    size_bytes: int = 0
    gzip_bytes: int = 0
    line_count: int = 0
    sha256: str = ""
    modified_at: float | None = None


def _read_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def _read_bytes(path: Path) -> bytes:
    if not path.exists():
        return b""
    return path.read_bytes()


def _gzip_size(data: bytes) -> int:
    if not data:
        return 0
    return len(gzip.compress(data, compresslevel=9))


def _asset_info(root: Path, rel: Path) -> AssetPerfInfo:
    path = root / rel
    if not path.exists():
        return AssetPerfInfo(False, str(rel).replace("\\", "/"))
    data = path.read_bytes()
    text = data.decode("utf-8", errors="replace")
    return AssetPerfInfo(
        exists=True,
        path=str(rel).replace("\\", "/"),
        size_bytes=len(data),
        gzip_bytes=_gzip_size(data),
        line_count=text.count("\n") + (1 if text else 0),
        sha256=hashlib.sha256(data).hexdigest(),
        modified_at=path.stat().st_mtime,
    )


def load_ui_budgets() -> dict[str, int]:
    budgets = dict(DEFAULT_BUDGETS)
    for key, env_name in BUDGET_ENV_MAP.items():
        raw = os.getenv(env_name)
        if not raw:
            continue
        try:
            value = int(str(raw).replace("_", "").strip())
            if value > 0:
                budgets[key] = value
        except Exception:
            continue
    return budgets


def _budget_check(code: str, title: str, value: int, limit: int, unit: str = "bytes", warn_ratio: float = 0.9) -> dict[str, Any]:
    if limit <= 0:
        status = "pass"
        percent = 0
    else:
        percent = round((value / limit) * 100, 1)
        if value > limit:
            status = "fail"
        elif value >= limit * warn_ratio:
            status = "warn"
        else:
            status = "pass"
    return {
        "code": code,
        "title": title,
        "status": status,
        "value": value,
        "limit": limit,
        "unit": unit,
        "percent": percent,
        "detail": f"{value} / {limit} {unit} ({percent}%)",
    }


def _count_css_rules(css_text: str) -> int:
    # Fast approximation: count selector blocks, excluding @media/@supports wrappers.
    cleaned = re.sub(r"/\*.*?\*/", "", css_text, flags=re.S)
    return len(re.findall(r"[^{}]+\{[^{}]*\}", cleaned))


def _top_css_selectors(css_text: str, limit: int = 12) -> list[dict[str, Any]]:
    cleaned = re.sub(r"/\*.*?\*/", "", css_text, flags=re.S)
    rows: list[dict[str, Any]] = []
    for selector, body in re.findall(r"([^{}]+)\{([^{}]*)\}", cleaned):
        selector = " ".join(selector.split())
        if not selector or selector.startswith("@"):
            continue
        rows.append({
            "selector": selector[:180],
            "declaration_count": body.count(":") or 0,
            "length": len(selector) + len(body),
        })
    rows.sort(key=lambda x: (x["length"], x["declaration_count"]), reverse=True)
    return rows[:limit]


def _function_count(js_text: str) -> int:
    return len(re.findall(r"\bfunction\b|=>", js_text))


def _event_listener_count(js_text: str) -> int:
    return len(re.findall(r"\.addEventListener\s*\(", js_text))


def analyze_ui_performance(root: str | Path) -> dict[str, Any]:
    root_path = Path(root)
    budgets = load_ui_budgets()
    css_info = _asset_info(root_path, CSS_BUNDLE)
    js_info = _asset_info(root_path, JS_BUNDLE)
    html_info = _asset_info(root_path, TEMPLATE)
    css_text = _read_text(root_path / CSS_BUNDLE)
    js_text = _read_text(root_path / JS_BUNDLE)

    totals = {
        "asset_bytes": css_info.size_bytes + js_info.size_bytes,
        "asset_gzip_bytes": css_info.gzip_bytes + js_info.gzip_bytes,
        "asset_line_count": css_info.line_count + js_info.line_count,
    }
    css_rule_count = _count_css_rules(css_text)
    js_smells = {name: len(pattern.findall(js_text)) for name, pattern in JS_SMELL_PATTERNS.items()}
    css_complexity = {name: len(pattern.findall(css_text)) for name, pattern in CSS_COMPLEXITY_PATTERNS.items()}
    js_complexity = {
        "function_count": _function_count(js_text),
        "event_listener_count": _event_listener_count(js_text),
    }

    checks = [
        _budget_check("ui_css_raw_budget", "CSS raw bundle budget", css_info.size_bytes, budgets["css_max_bytes"]),
        _budget_check("ui_js_raw_budget", "JS raw bundle budget", js_info.size_bytes, budgets["js_max_bytes"]),
        _budget_check("ui_total_raw_budget", "Toplam raw asset budget", totals["asset_bytes"], budgets["total_max_bytes"]),
        _budget_check("ui_css_gzip_budget", "CSS gzip budget", css_info.gzip_bytes, budgets["css_gzip_max_bytes"]),
        _budget_check("ui_js_gzip_budget", "JS gzip budget", js_info.gzip_bytes, budgets["js_gzip_max_bytes"]),
        _budget_check("ui_total_gzip_budget", "Toplam gzip asset budget", totals["asset_gzip_bytes"], budgets["total_gzip_max_bytes"]),
        _budget_check("ui_html_template_budget", "HTML template budget", html_info.size_bytes, budgets["html_template_max_bytes"]),
        _budget_check("ui_js_line_budget", "JS satır budget", js_info.line_count, budgets["js_line_max"], "lines"),
        _budget_check("ui_css_line_budget", "CSS satır budget", css_info.line_count, budgets["css_line_max"], "lines"),
        _budget_check("ui_css_rule_budget", "CSS selector/rule budget", css_rule_count, budgets["css_rule_max"], "rules"),
    ]

    smell_checks: list[dict[str, Any]] = []
    for key, value in js_smells.items():
        status = "pass"
        if key in {"eval_usage", "document_write", "sync_xhr_hint"} and value > 0:
            status = "fail"
        elif value > 0 and key in {"inline_html_style_generation"}:
            status = "warn"
        elif value > 20 and key == "console_log_count":
            status = "warn"
        smell_checks.append({
            "code": f"ui_js_{key}",
            "title": key.replace("_", " "),
            "status": status,
            "value": value,
            "limit": 0 if key != "console_log_count" else 20,
            "unit": "count",
            "percent": None,
            "detail": f"{value} eşleşme",
        })
    for key, value in css_complexity.items():
        status = "warn" if (key == "import_count" and value > 0) or (key != "import_count" and value > 25) else "pass"
        smell_checks.append({
            "code": f"ui_css_{key}",
            "title": key.replace("_", " "),
            "status": status,
            "value": value,
            "limit": 0,
            "unit": "count",
            "percent": None,
            "detail": f"{value} eşleşme",
        })

    all_checks = checks + smell_checks
    fail_count = sum(1 for c in all_checks if c["status"] == "fail")
    warn_count = sum(1 for c in all_checks if c["status"] == "warn")
    pass_count = sum(1 for c in all_checks if c["status"] == "pass")
    score = max(0, 100 - fail_count * 18 - warn_count * 6)
    ok = fail_count == 0 and warn_count <= 2
    if ok:
        summary = "UI asset bütçeleri genel olarak sağlıklı; bundle boyutları ve offline/CSP uyumlu yapı korunuyor."
    elif fail_count:
        summary = "Bazı UI asset budget kontrolleri sınırı aşıyor; büyük bundle veya riskli JS/CSS işaretleri var."
    else:
        summary = "Kritik aşım yok ancak uyarı seviyesinde asset/bundle iyileştirmeleri önerilir."

    recommendations = []
    if js_info.gzip_bytes > budgets["js_gzip_max_bytes"] * 0.9:
        recommendations.append("JS fonksiyonlarını sayfa/menü bazlı modüllere ayır; nadir kullanılan Report Pack/EXE/Recovery ekranlarını lazy-load adayı yap.")
    if css_info.gzip_bytes > budgets["css_gzip_max_bytes"] * 0.9:
        recommendations.append("CSS utility sınıflarını ve tekrar eden kart/tablo kurallarını grupla; kullanılmayan selectorları temizle.")
    if css_complexity.get("important_count", 0) > 25:
        recommendations.append("!important kullanımını azalt; cascade ve component scope ile çöz.")
    if js_smells.get("console_log_count", 0) > 20:
        recommendations.append("Production build öncesi console.log/debug çıktılarını temizle veya debug flag ile koşullu hale getir.")
    if not recommendations:
        recommendations.append("Mevcut asset split düzenini koru; her stage sonunda bu panelden raw/gzip budget farkını kontrol et.")

    payload = {
        "stage": "stage28-ui-performance-budget",
        "generated_at": int(time.time()),
        "ok": ok,
        "score": score,
        "summary": summary,
        "budgets": budgets,
        "assets": {
            "css": asdict(css_info),
            "js": asdict(js_info),
            "html_template": asdict(html_info),
        },
        "totals": totals,
        "css_rule_count": css_rule_count,
        "css_complexity": css_complexity,
        "js_complexity": js_complexity,
        "js_smells": js_smells,
        "checks": all_checks,
        "check_counts": {"pass": pass_count, "warn": warn_count, "fail": fail_count, "total": len(all_checks)},
        "largest_css_selectors": _top_css_selectors(css_text),
        "recommendations": recommendations,
    }
    return payload


def build_ui_performance_manifest(root: str | Path) -> dict[str, Any]:
    root_path = Path(root)
    manifest = analyze_ui_performance(root_path)
    out = root_path / UI_PERF_MANIFEST
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def ui_performance_markdown(payload: dict[str, Any]) -> str:
    counts = payload.get("check_counts") or {}
    assets = payload.get("assets") or {}
    lines = [
        "# UI Performance Budget Report",
        "",
        f"- Stage: {payload.get('stage', '-')}",
        f"- Score: {payload.get('score', '-')}/100",
        f"- Status: {'OK' if payload.get('ok') else 'Check'}",
        f"- Checks: pass {counts.get('pass', 0)} / warn {counts.get('warn', 0)} / fail {counts.get('fail', 0)}",
        "",
        "## Asset Summary",
        "",
        "| Asset | Raw bytes | Gzip bytes | Lines | Path |",
        "|---|---:|---:|---:|---|",
    ]
    for name, item in assets.items():
        lines.append(f"| {name} | {item.get('size_bytes', 0)} | {item.get('gzip_bytes', 0)} | {item.get('line_count', 0)} | {item.get('path', '-')} |")
    lines.extend(["", "## Checks", "", "| Status | Check | Value | Limit | Detail |", "|---|---|---:|---:|---|"])
    for c in payload.get("checks") or []:
        lines.append(f"| {c.get('status')} | {c.get('title')} | {c.get('value')} | {c.get('limit')} | {c.get('detail')} |")
    lines.extend(["", "## Recommendations", ""])
    for rec in payload.get("recommendations") or []:
        lines.append(f"- {rec}")
    return "\n".join(lines) + "\n"


def ui_performance_csv(payload: dict[str, Any]) -> str:
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["code", "title", "status", "value", "limit", "unit", "percent", "detail"])
    writer.writeheader()
    for row in payload.get("checks") or []:
        writer.writerow({k: row.get(k, "") for k in writer.fieldnames})
    return output.getvalue()


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    result = build_ui_performance_manifest(root)
    print(json.dumps({"ok": result["ok"], "score": result["score"], "counts": result["check_counts"]}, ensure_ascii=False, indent=2))
