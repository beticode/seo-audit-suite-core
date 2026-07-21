from __future__ import annotations

import csv
import hashlib
import importlib
import io
import json
import os
import platform
import shutil
import sys
import time
import traceback
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

SECRET_PATTERNS = ("key", "token", "secret", "password", "credential", "authorization", "cookie")
SAFE_MODE_DEFAULTS = {
    "enabled": False,
    "reason": "",
    "updated_at": "",
    "profile": {
        "max_pages": 10,
        "crawl_delay_ms": 750,
        "render_mode": "off",
        "psi_strategy": "off",
        "accessibility_mode": "static",
        "analytics_mode": "off",
        "security_privacy_mode": "headers",
        "authority_serp_mode": "off",
        "llm_provider": "off",
        "llm_mode": "off",
        "gsc_url_inspection_enabled": False,
        "pdf_export": False,
    },
    "notes": [
        "Safe mode ağır/harici entegrasyonları kapatarak çekirdek crawler testini kolaylaştırır.",
        "API anahtarları ve OAuth tokenları değiştirilmez; yalnızca çalışma payload'ı sadeleştirilir.",
    ],
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(tzinfo=None).isoformat(timespec="seconds") + "Z"


def data_dir(base_dir: str | Path) -> Path:
    return Path(base_dir).resolve() / "data"


def ensure_dirs(base_dir: str | Path) -> dict[str, Path]:
    root = data_dir(base_dir)
    paths = {
        "data": root,
        "logs": root / "logs",
        "crash_reports": root / "crash_reports",
        "support_bundles": root / "support_bundles",
        "diagnostics": root / "diagnostics",
        "safe_mode": root / "safe_mode",
    }
    for p in paths.values():
        p.mkdir(parents=True, exist_ok=True)
    return paths


def _is_secret_key(key: str) -> bool:
    low = str(key).lower()
    return any(p in low for p in SECRET_PATTERNS)


def redact(value: Any, key: str = "") -> Any:
    if _is_secret_key(key):
        if value in (None, "", False):
            return value
        return "***redacted***"
    if isinstance(value, dict):
        return {str(k): redact(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v, key) for v in value[:200]]
    if isinstance(value, tuple):
        return [redact(v, key) for v in value[:200]]
    if isinstance(value, str) and len(value) > 4000:
        return value[:4000] + "…[truncated]"
    return value


def safe_env_flags() -> dict[str, Any]:
    interesting = [
        "ANTHROPIC_API_KEY",
        "OPENAI_API_KEY",
        "GEMINI_API_KEY",
        "GOOGLE_PSI_API_KEY",
        "GOOGLE_CRUX_API_KEY",
        "GSC_ACCESS_TOKEN",
        "GOOGLE_REFRESH_TOKEN",
        "GA4_ACCESS_TOKEN",
        "AHREFS_API_KEY",
        "SEMRUSH_API_KEY",
        "MAJESTIC_API_KEY",
        "MOZ_API_KEY",
        "SERPAPI_API_KEY",
        "DATAFORSEO_LOGIN",
        "DATAFORSEO_PASSWORD",
        "FLASK_DEBUG",
        "SEO_AUDIT_LOG_LEVEL",
    ]
    return {k: bool(os.getenv(k)) if _is_secret_key(k) else os.getenv(k, "") for k in interesting}


def tail_file(path: str | Path, max_lines: int = 120, max_bytes: int = 256_000) -> list[str]:
    p = Path(path)
    if not p.exists() or not p.is_file():
        return []
    try:
        size = p.stat().st_size
        with p.open("rb") as fh:
            if size > max_bytes:
                fh.seek(max(0, size - max_bytes))
            raw = fh.read()
        text = raw.decode("utf-8", errors="replace")
        return text.splitlines()[-max_lines:]
    except Exception as exc:
        return [f"log okunamadı: {exc}"]


def _safe_mode_path(base_dir: str | Path) -> Path:
    return ensure_dirs(base_dir)["safe_mode"] / "safe_mode.json"


def get_safe_mode_status(base_dir: str | Path) -> dict[str, Any]:
    path = _safe_mode_path(base_dir)
    payload = json.loads(json.dumps(SAFE_MODE_DEFAULTS))
    if path.exists():
        try:
            existing = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(existing, dict):
                payload.update(existing)
                profile = json.loads(json.dumps(SAFE_MODE_DEFAULTS["profile"]))
                profile.update(existing.get("profile") or {})
                payload["profile"] = profile
        except Exception as exc:
            payload["read_error"] = str(exc)
    payload["path"] = str(path)
    return payload


def set_safe_mode(base_dir: str | Path, enabled: bool, reason: str = "", profile: dict[str, Any] | None = None) -> dict[str, Any]:
    status = get_safe_mode_status(base_dir)
    status["enabled"] = bool(enabled)
    status["reason"] = str(reason or ("Kullanıcı isteği" if enabled else "Kapatıldı"))
    status["updated_at"] = utc_now()
    if profile:
        merged = status.get("profile") or {}
        merged.update({k: v for k, v in profile.items() if v is not None})
        status["profile"] = merged
    path = _safe_mode_path(base_dir)
    path.write_text(json.dumps(status, ensure_ascii=False, indent=2), encoding="utf-8")
    return status


def reset_safe_mode(base_dir: str | Path) -> dict[str, Any]:
    path = _safe_mode_path(base_dir)
    if path.exists():
        path.unlink()
    return get_safe_mode_status(base_dir)


def parse_bool(value: Any, default: bool = False) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return default
    return str(value).strip().lower() in {"1", "true", "yes", "on", "evet", "açık"}


def apply_safe_mode_to_payload(base_dir: str | Path, payload: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    status = get_safe_mode_status(base_dir)
    if not status.get("enabled"):
        return payload, {"applied": False, "safe_mode": status}
    profile = status.get("profile") or {}
    data = dict(payload or {})
    changes: dict[str, Any] = {}

    def set_if_changed(key: str, value: Any) -> None:
        before = data.get(key)
        if before != value:
            data[key] = value
            changes[key] = {"before": before, "after": value}

    if "max_pages" in profile:
        try:
            current = int(data.get("max_pages") or data.get("maxPages") or profile["max_pages"])
        except Exception:
            current = int(profile["max_pages"])
        limited = min(current, int(profile["max_pages"]))
        set_if_changed("max_pages", limited)
        set_if_changed("maxPages", limited)
    mapping = {
        "crawl_delay_ms": ["crawl_delay_ms", "crawlDelayMs", "crawl_delay"],
        "render_mode": ["render_mode", "renderMode"],
        "psi_strategy": ["psi_strategy", "psiStrategy"],
        "accessibility_mode": ["accessibility_mode", "accessibilityMode"],
        "analytics_mode": ["analytics_mode", "analyticsMode"],
        "security_privacy_mode": ["security_privacy_mode", "securityPrivacyMode"],
        "authority_serp_mode": ["authority_serp_mode", "authoritySerpMode"],
        "llm_provider": ["llm_provider", "llmProvider"],
        "llm_mode": ["llm_mode", "llmMode"],
        "gsc_url_inspection_enabled": ["gsc_url_inspection_enabled", "gscInspectionEnabled"],
    }
    for pkey, keys in mapping.items():
        if pkey in profile:
            for k in keys:
                set_if_changed(k, profile[pkey])
    data["safe_mode_applied"] = True
    data["safe_mode_reason"] = status.get("reason", "")
    return data, {"applied": True, "safe_mode": status, "changes": changes}


def crash_report_path(base_dir: str | Path, crash_id: str) -> Path:
    safe_id = "".join(ch for ch in crash_id if ch.isalnum() or ch in "_-.")
    return ensure_dirs(base_dir)["crash_reports"] / f"{safe_id}.json"


def record_crash(base_dir: str | Path, error: Any, context: dict[str, Any] | None = None, tb: str | None = None) -> dict[str, Any]:
    paths = ensure_dirs(base_dir)
    err_text = str(error)
    digest = hashlib.sha1((err_text + (tb or "") + str(time.time())).encode("utf-8", errors="ignore")).hexdigest()[:12]
    crash_id = f"crash_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{digest}"
    log_path = paths["logs"] / "seo_audit.log"
    payload = {
        "crash_id": crash_id,
        "created_at": utc_now(),
        "error_type": getattr(error, "__class__", type(error)).__name__,
        "error": err_text,
        "traceback": tb or traceback.format_exc(),
        "context": redact(context or {}),
        "environment": system_fingerprint(base_dir),
        "env_flags": safe_env_flags(),
        "safe_mode": get_safe_mode_status(base_dir),
        "recent_log_tail": tail_file(log_path, 120),
    }
    out = paths["crash_reports"] / f"{crash_id}.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    payload["path"] = str(out)
    return payload


def list_crashes(base_dir: str | Path, limit: int = 50) -> list[dict[str, Any]]:
    folder = ensure_dirs(base_dir)["crash_reports"]
    rows = []
    for p in sorted(folder.glob("crash_*.json"), key=lambda x: x.stat().st_mtime, reverse=True)[: max(1, limit)]:
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            d = {"crash_id": p.stem, "created_at": "", "error": "okunamadı"}
        rows.append({
            "crash_id": d.get("crash_id", p.stem),
            "created_at": d.get("created_at", ""),
            "error_type": d.get("error_type", ""),
            "error": d.get("error", ""),
            "path": str(p),
            "size_bytes": p.stat().st_size,
        })
    return rows


def load_crash(base_dir: str | Path, crash_id: str) -> dict[str, Any] | None:
    p = crash_report_path(base_dir, crash_id)
    if not p.exists():
        # allow stem lookup without .json normalization mismatch
        matches = list(ensure_dirs(base_dir)["crash_reports"].glob(f"{crash_id}*.json"))
        if not matches:
            return None
        p = matches[0]
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"crash_id": crash_id, "error": f"crash raporu okunamadı: {exc}"}


def delete_crash(base_dir: str | Path, crash_id: str) -> dict[str, Any]:
    p = crash_report_path(base_dir, crash_id)
    if not p.exists():
        matches = list(ensure_dirs(base_dir)["crash_reports"].glob(f"{crash_id}*.json"))
        if matches:
            p = matches[0]
    if p.exists():
        p.unlink()
        return {"ok": True, "deleted": crash_id}
    return {"ok": False, "error": "Crash raporu bulunamadı."}


def crash_markdown(crash: dict[str, Any]) -> str:
    lines = [
        f"# Crash Report — {crash.get('crash_id','-')}",
        "",
        f"- Oluşturma: {crash.get('created_at','-')}",
        f"- Tür: {crash.get('error_type','-')}",
        f"- Hata: {crash.get('error','-')}",
        "",
        "## Context",
        "",
        "```json",
        json.dumps(crash.get("context", {}), ensure_ascii=False, indent=2),
        "```",
        "",
        "## Traceback",
        "",
        "```text",
        str(crash.get("traceback", ""))[:12000],
        "```",
        "",
        "## Recent Log Tail",
        "",
        "```text",
        "\n".join(crash.get("recent_log_tail") or [])[-12000:],
        "```",
    ]
    return "\n".join(lines)


def system_fingerprint(base_dir: str | Path) -> dict[str, Any]:
    root = Path(base_dir).resolve()
    return {
        "python": sys.version.split()[0],
        "python_executable": sys.executable,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "cwd": os.getcwd(),
        "base_dir": str(root),
        "frozen": bool(getattr(sys, "frozen", False)),
        "argv": sys.argv[:10],
    }


def probe_module(name: str) -> dict[str, Any]:
    try:
        mod = importlib.import_module(name)
        version = getattr(mod, "__version__", "")
        return {"name": name, "ok": True, "version": str(version or "")}
    except Exception as exc:
        return {"name": name, "ok": False, "error": str(exc)}


def check_writeable(path: Path) -> dict[str, Any]:
    try:
        path.mkdir(parents=True, exist_ok=True)
        probe = path / ".write_probe"
        probe.write_text("ok", encoding="utf-8")
        probe.unlink(missing_ok=True)
        return {"path": str(path), "ok": True}
    except Exception as exc:
        return {"path": str(path), "ok": False, "error": str(exc)}


def run_diagnostics(base_dir: str | Path, app: Any = None, jobs_snapshot: Callable[[], dict[str, Any]] | None = None) -> dict[str, Any]:
    paths = ensure_dirs(base_dir)
    modules = ["flask", "requests", "bs4", "chardet", "defusedxml", "playwright", "dotenv", "webview"]
    checks = []
    checks.extend(check_writeable(p) | {"name": f"writeable:{k}"} for k, p in paths.items())
    req = Path(base_dir) / "requirements.txt"
    checks.append({"name": "requirements.txt", "ok": req.exists(), "path": str(req)})
    checks.append({"name": ".env.example", "ok": (Path(base_dir) / ".env.example").exists()})
    gitignore = Path(base_dir) / ".gitignore"
    git_text = gitignore.read_text(encoding="utf-8", errors="ignore") if gitignore.exists() else ""
    checks.append({"name": ".gitignore secret hygiene", "ok": all(x in git_text for x in [".env", "token", "backup", "crash_reports"]), "path": str(gitignore)})
    try:
        total, used, free = shutil.disk_usage(Path(base_dir))
        disk = {"total_gb": round(total / (1024**3), 2), "used_gb": round(used / (1024**3), 2), "free_gb": round(free / (1024**3), 2)}
    except Exception as exc:
        disk = {"error": str(exc)}
    routes = []
    if app is not None:
        try:
            routes = sorted(str(r) for r in app.url_map.iter_rules())
        except Exception as exc:
            routes = [f"route registry okunamadı: {exc}"]
    jobs = {}
    if jobs_snapshot:
        try:
            jobs = jobs_snapshot()
        except Exception as exc:
            jobs = {"error": str(exc)}
    failed = [c for c in checks if not c.get("ok")]
    module_results = [probe_module(m) for m in modules]
    important_missing = [m for m in module_results if not m.get("ok") and m.get("name") in {"flask", "requests", "bs4"}]
    score = 100 - min(70, len(failed) * 8) - min(20, len(important_missing) * 10)
    verdict = "pass" if score >= 85 else ("warn" if score >= 60 else "fail")
    payload = {
        "run_id": f"diag_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{hashlib.sha1(str(time.time()).encode()).hexdigest()[:8]}",
        "created_at": utc_now(),
        "verdict": verdict,
        "score": score,
        "system": system_fingerprint(base_dir),
        "disk": disk,
        "safe_mode": get_safe_mode_status(base_dir),
        "env_flags": safe_env_flags(),
        "module_probes": module_results,
        "checks": checks,
        "routes_count": len(routes),
        "routes_sample": routes[:300],
        "jobs": jobs,
        "crash_reports": list_crashes(base_dir, 20),
        "recent_log_tail": tail_file(paths["logs"] / "seo_audit.log", 160),
    }
    out = paths["diagnostics"] / f"{payload['run_id']}.json"
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    payload["path"] = str(out)
    return payload


def diagnostics_markdown(payload: dict[str, Any]) -> str:
    lines = [
        f"# Diagnostics — {payload.get('run_id','-')}",
        "",
        f"- Oluşturma: {payload.get('created_at','-')}",
        f"- Karar: {payload.get('verdict','-')}",
        f"- Skor: {payload.get('score','-')}/100",
        f"- Safe mode: {'açık' if (payload.get('safe_mode') or {}).get('enabled') else 'kapalı'}",
        "",
        "## Module Probes",
        "",
    ]
    for m in payload.get("module_probes") or []:
        lines.append(f"- {m.get('name')}: {'OK' if m.get('ok') else 'FAIL'} {m.get('version') or m.get('error') or ''}")
    lines.extend(["", "## Failed / Warning Checks", ""])
    failed = [c for c in payload.get("checks") or [] if not c.get("ok")]
    if not failed:
        lines.append("- Kritik sorun görünmüyor.")
    else:
        for c in failed:
            lines.append(f"- {c.get('name')}: {c.get('error') or c.get('path') or 'başarısız'}")
    lines.extend(["", "## Recent Logs", "", "```text", "\n".join(payload.get("recent_log_tail") or [])[-12000:], "```"])
    return "\n".join(lines)


def diagnostics_csv(payload: dict[str, Any]) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=["type", "name", "ok", "detail"])
    writer.writeheader()
    for m in payload.get("module_probes") or []:
        writer.writerow({"type": "module", "name": m.get("name"), "ok": m.get("ok"), "detail": m.get("version") or m.get("error")})
    for c in payload.get("checks") or []:
        writer.writerow({"type": "check", "name": c.get("name"), "ok": c.get("ok"), "detail": c.get("error") or c.get("path")})
    return buf.getvalue()


def build_support_bundle(base_dir: str | Path, diagnostics: dict[str, Any] | None = None) -> Path:
    paths = ensure_dirs(base_dir)
    if diagnostics is None:
        diagnostics = run_diagnostics(base_dir)
    name = f"support_bundle_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"
    out = paths["support_bundles"] / name
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("README.md", "# SEO Audit Suite Support Bundle\n\nBu paket secret/API key içermez. .env ve OAuth token dosyaları özellikle dışarıda bırakılır.\n")
        zf.writestr("diagnostics.json", json.dumps(redact(diagnostics), ensure_ascii=False, indent=2))
        zf.writestr("diagnostics.md", diagnostics_markdown(diagnostics))
        zf.writestr("crashes/index.json", json.dumps(list_crashes(base_dir, 50), ensure_ascii=False, indent=2))
        for c in list_crashes(base_dir, 20):
            crash = load_crash(base_dir, c.get("crash_id", ""))
            if crash:
                zf.writestr(f"crashes/{c.get('crash_id')}.json", json.dumps(redact(crash), ensure_ascii=False, indent=2))
        log_path = paths["logs"] / "seo_audit.log"
        zf.writestr("logs/seo_audit_tail.txt", "\n".join(tail_file(log_path, 300)))
        for p in sorted(Path(base_dir).glob("CHANGELOG_STAGE_*.md")):
            zf.write(p, f"changelog/{p.name}")
        env_ex = Path(base_dir) / ".env.example"
        if env_ex.exists():
            zf.write(env_ex, ".env.example")
    return out
