from __future__ import annotations

import json
import os
import re
import time
from collections import defaultdict, deque
from dataclasses import dataclass, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable

SECURITY_DIRNAME = "security_events"
EVENTS_FILE = "events.jsonl"
DEFAULT_RATE_LIMIT_PER_MINUTE = 120
DEFAULT_MAX_CONTENT_LENGTH_MB = 16

SECRET_NAME_RE = re.compile(r"(token|secret|password|passwd|apikey|api_key|authorization|credential|oauth)", re.I)
TRAVERSAL_RE = re.compile(r"(?:^|[\\/])\.\.(?:[\\/]|$)|%2e%2e|\.\.%2f|\.\.%5c", re.I)


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def parse_bool(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "on", "y", "evet", "enabled"}:
        return True
    if text in {"0", "false", "no", "off", "n", "hayir", "hayır", "disabled"}:
        return False
    return default


def safe_int(value: Any, default: int, min_value: int | None = None, max_value: int | None = None) -> int:
    try:
        out = int(value)
    except Exception:
        out = default
    if min_value is not None:
        out = max(min_value, out)
    if max_value is not None:
        out = min(max_value, out)
    return out


def security_dir(base_dir: Path) -> Path:
    path = Path(base_dir) / "data" / SECURITY_DIRNAME
    path.mkdir(parents=True, exist_ok=True)
    return path


def mask_sensitive(value: Any, key: str = "") -> Any:
    if SECRET_NAME_RE.search(key or ""):
        if value in (None, "", [], {}):
            return value
        return "***masked***"
    if isinstance(value, dict):
        return {k: mask_sensitive(v, str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [mask_sensitive(v, key) for v in value[:100]]
    if isinstance(value, str) and len(value) > 80 and re.search(r"[A-Za-z0-9_\-]{32,}", value):
        return value[:6] + "…masked…" + value[-4:]
    return value


def record_security_event(base_dir: Path, event_type: str, detail: dict[str, Any] | None = None, severity: str = "notice") -> dict[str, Any]:
    payload = {
        "event_id": f"sec-{int(time.time()*1000)}",
        "created_at": now_iso(),
        "type": event_type,
        "severity": severity,
        "detail": mask_sensitive(detail or {}),
    }
    path = security_dir(base_dir) / EVENTS_FILE
    try:
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return payload


def list_security_events(base_dir: Path, limit: int = 100) -> list[dict[str, Any]]:
    path = security_dir(base_dir) / EVENTS_FILE
    if not path.exists():
        return []
    rows: deque[dict[str, Any]] = deque(maxlen=max(1, min(int(limit or 100), 1000)))
    try:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except Exception:
                continue
    except Exception:
        return []
    return list(reversed(rows))


@dataclass
class ProductionSecurityConfig:
    admin_token_configured: bool
    require_admin_token: bool
    public_mode: bool
    rate_limit_enabled: bool
    rate_limit_per_minute: int
    max_content_length_mb: int
    csp_mode: str
    allowed_hosts: list[str]
    sensitive_download_guard: bool
    csp_allow_inline: bool
    allow_remote_fonts: bool


def get_security_config() -> ProductionSecurityConfig:
    token = os.getenv("SEO_AUDIT_ADMIN_TOKEN", "").strip()
    public_mode = parse_bool(os.getenv("SEO_AUDIT_PUBLIC_MODE"), False)
    require_token = parse_bool(os.getenv("SEO_AUDIT_REQUIRE_ADMIN_TOKEN"), bool(token) and public_mode)
    allowed_hosts_raw = os.getenv("SEO_AUDIT_ALLOWED_HOSTS", "127.0.0.1,localhost")
    allowed_hosts = [x.strip().lower() for x in allowed_hosts_raw.split(",") if x.strip()]
    return ProductionSecurityConfig(
        admin_token_configured=bool(token),
        require_admin_token=bool(token) and require_token,
        public_mode=public_mode,
        rate_limit_enabled=parse_bool(os.getenv("SEO_AUDIT_RATE_LIMIT_ENABLED"), True),
        rate_limit_per_minute=safe_int(os.getenv("SEO_AUDIT_RATE_LIMIT_PER_MINUTE"), DEFAULT_RATE_LIMIT_PER_MINUTE, 10, 6000),
        max_content_length_mb=safe_int(os.getenv("SEO_AUDIT_MAX_CONTENT_LENGTH_MB"), DEFAULT_MAX_CONTENT_LENGTH_MB, 1, 512),
        csp_mode=(os.getenv("SEO_AUDIT_CSP_MODE", "report-only").strip().lower() or "report-only"),
        allowed_hosts=allowed_hosts,
        sensitive_download_guard=parse_bool(os.getenv("SEO_AUDIT_SENSITIVE_DOWNLOAD_GUARD"), True),
        csp_allow_inline=parse_bool(os.getenv("SEO_AUDIT_CSP_ALLOW_INLINE"), False),
        allow_remote_fonts=parse_bool(os.getenv("SEO_AUDIT_ALLOW_REMOTE_FONTS"), False),
    )


class SimpleRateLimiter:
    def __init__(self, per_minute: int = DEFAULT_RATE_LIMIT_PER_MINUTE):
        self.per_minute = max(10, int(per_minute or DEFAULT_RATE_LIMIT_PER_MINUTE))
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str, per_minute: int | None = None) -> tuple[bool, dict[str, Any]]:
        limit = max(10, int(per_minute or self.per_minute))
        now = time.time()
        bucket = self._hits[key]
        while bucket and now - bucket[0] > 60:
            bucket.popleft()
        allowed = len(bucket) < limit
        if allowed:
            bucket.append(now)
        remaining = max(0, limit - len(bucket))
        reset_seconds = int(max(0, 60 - (now - bucket[0]))) if bucket else 60
        return allowed, {"limit": limit, "remaining": remaining, "reset_seconds": reset_seconds}


def client_key_from_request(req: Any) -> str:
    forwarded = (req.headers.get("X-Forwarded-For") or "").split(",")[0].strip()
    return forwarded or req.remote_addr or "local"


def has_valid_admin_token(req: Any) -> bool:
    expected = os.getenv("SEO_AUDIT_ADMIN_TOKEN", "").strip()
    if not expected:
        return True
    candidates = [
        req.headers.get("X-Admin-Token", ""),
        req.headers.get("X-SEO-Audit-Token", ""),
        req.args.get("admin_token", ""),
    ]
    auth = req.headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        candidates.append(auth.split(" ", 1)[1].strip())
    return any(str(c).strip() == expected for c in candidates if c)


def endpoint_requires_admin(req: Any) -> bool:
    cfg = get_security_config()
    if not cfg.require_admin_token:
        return False
    if req.method in {"POST", "PUT", "PATCH", "DELETE"}:
        return True
    path = str(getattr(req, "path", "") or "")
    sensitive_prefixes = (
        "/api/export/",
        "/api/report-packs/",
        "/api/backups/",
        "/api/recovery/support-bundle",
        "/api/desktop/packages/",
        "/api/exe/builds/",
        "/api/shell/packages/",
    )
    return any(path.startswith(prefix) for prefix in sensitive_prefixes)


def request_has_traversal(req: Any) -> bool:
    raw = (getattr(req, "full_path", "") or "") + " " + (getattr(req, "path", "") or "")
    return bool(TRAVERSAL_RE.search(raw))


def resolve_safe_child(base_dir: Path, filename: str, allowed_suffixes: Iterable[str] | None = None) -> Path:
    base = Path(base_dir).resolve()
    safe_name = Path(str(filename or "")).name
    if not safe_name or safe_name in {".", ".."} or TRAVERSAL_RE.search(str(filename or "")):
        raise ValueError("Geçersiz dosya adı.")
    path = (base / safe_name).resolve()
    if base != path.parent and base not in path.parents:
        raise ValueError("Güvenli klasör dışına çıkış engellendi.")
    suffixes = {s.lower() for s in (allowed_suffixes or [])}
    if suffixes and path.suffix.lower() not in suffixes:
        raise ValueError("Bu dosya türü indirilemez.")
    return path


def apply_security_headers(response: Any) -> Any:
    cfg = get_security_config()
    headers = response.headers
    headers.setdefault("X-Content-Type-Options", "nosniff")
    headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=(), payment=(), usb=()")
    headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
    if cfg.public_mode:
        headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    inline_style = " 'unsafe-inline'" if cfg.csp_allow_inline else ""
    inline_script = " 'unsafe-inline'" if cfg.csp_allow_inline else ""
    remote_style = " https://fonts.googleapis.com" if cfg.allow_remote_fonts else ""
    remote_font = " https://fonts.gstatic.com" if cfg.allow_remote_fonts else " data:"
    csp = (
        "default-src 'self'; "
        "img-src 'self' data: blob:; "
        f"style-src 'self'{inline_style}{remote_style}; "
        f"font-src 'self'{remote_font}; "
        f"script-src 'self'{inline_script}; "
        "connect-src 'self'; "
        "frame-ancestors 'self'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )
    if cfg.csp_mode == "enforce":
        headers.setdefault("Content-Security-Policy", csp)
    elif cfg.csp_mode in {"report-only", "report"}:
        headers.setdefault("Content-Security-Policy-Report-Only", csp)
    return response


def production_security_status(base_dir: Path, app: Any | None = None, app_version: str = "") -> dict[str, Any]:
    cfg = get_security_config()
    checks = production_checklist(base_dir, app=app)
    counts = {"pass": 0, "warn": 0, "fail": 0, "info": 0}
    for item in checks:
        counts[item.get("status", "info")] = counts.get(item.get("status", "info"), 0) + 1
    # Stage 43: derive the stage label from the running app version rather
    # than a hardcoded literal that quickly goes stale.
    if app_version:
        stage_label = app_version
    elif app is not None and hasattr(app, "config"):
        stage_label = str(app.config.get("APP_VERSION") or "unknown")
    else:
        stage_label = "unknown"
    return {
        "ok": counts.get("fail", 0) == 0,
        "stage": stage_label,
        "config": asdict(cfg),
        "check_counts": counts,
        "events_recent": list_security_events(base_dir, 20),
    }


def production_checklist(base_dir: Path, app: Any | None = None) -> list[dict[str, Any]]:
    cfg = get_security_config()
    root = Path(base_dir)
    gitignore = (root / ".gitignore").read_text(encoding="utf-8", errors="replace") if (root / ".gitignore").exists() else ""
    env_example = (root / ".env.example").read_text(encoding="utf-8", errors="replace") if (root / ".env.example").exists() else ""
    checks: list[dict[str, Any]] = []

    def add(code: str, title: str, status: str, detail: str, severity: str = "notice", evidence: dict[str, Any] | None = None):
        checks.append({"code": code, "title": title, "status": status, "severity": severity, "detail": detail, "evidence": evidence or {}})

    add("prod_admin_token", "Admin token yapılandırması", "pass" if (not cfg.public_mode or cfg.admin_token_configured) else "warn", "Public mode açıksa SEO_AUDIT_ADMIN_TOKEN önerilir." if cfg.public_mode else "Yerel kullanımda token opsiyoneldir.", "warning" if cfg.public_mode and not cfg.admin_token_configured else "notice")
    add("prod_rate_limit", "Rate limit", "pass" if cfg.rate_limit_enabled else "warn", f"Dakika başı limit: {cfg.rate_limit_per_minute}" if cfg.rate_limit_enabled else "Rate limit kapalı.")
    add("prod_max_content_length", "Request body limiti", "pass" if cfg.max_content_length_mb <= 64 else "warn", f"Maksimum request boyutu: {cfg.max_content_length_mb} MB")
    add("prod_csp", "CSP modu", "pass" if cfg.csp_mode in {"report-only", "enforce"} else "warn", f"CSP modu: {cfg.csp_mode}; unsafe-inline: {cfg.csp_allow_inline}")
    add("prod_gitignore_env", ".env git dışı", "pass" if ".env" in gitignore else "fail", ".gitignore içinde .env bulunmalı.", "error")
    add("prod_gitignore_runtime", "Runtime klasörleri git dışı", "pass" if "data/" in gitignore or "data/*" in gitignore else "warn", "data runtime çıktıları Git'e gitmemeli.")
    add("prod_env_placeholders", ".env.example secret içermez", "pass" if not re.search(r"=(sk-|AIza|xox|ghp_|glpat-|ya29\.)", env_example) else "fail", ".env.example gerçek secret içermemeli.", "error")
    add("prod_safe_dirs", "Security event dizini yazılabilir", "pass" if os.access(security_dir(root), os.W_OK) else "fail", str(security_dir(root)), "error")
    if app is not None:
        routes = [str(rule.rule) for rule in app.url_map.iter_rules()]
        add("prod_routes", "Production endpointleri kayıtlı", "pass" if "/api/production/status" in routes else "fail", "Production hardening route registry kontrolü.", "error", {"route_count": len(routes)})
    return checks
