from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlencode, urlparse

import requests

try:  # Stage 56: integration egress shares the verified-egress (DNS-rebinding) session
    from services.pinned_ip_adapter import verified_egress_session

    _HTTP = verified_egress_session()
except Exception:  # pragma: no cover - adapter import should always succeed
    _HTTP = requests.Session()

DEFAULT_TIMEOUT = (8, 20)
BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
GOOGLE_TOKEN_FILE = DATA_DIR / "google_oauth_token.json"
GOOGLE_STATE_FILE = DATA_DIR / "google_oauth_state.json"
DEFAULT_GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/webmasters.readonly",
    "https://www.googleapis.com/auth/webmasters",
    "https://www.googleapis.com/auth/analytics.readonly",
]


@dataclass
class IntegrationTestResult:
    provider: str
    ok: bool
    status: str
    message: str
    details: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def mask_secret(value: str | None, visible: int = 4) -> str:
    if not value:
        return "Yok"
    value = str(value)
    if len(value) <= visible * 2:
        return "Bağlı"
    return f"{value[:visible]}…{value[-visible:]}"


def _load_json(path: Path) -> dict[str, Any]:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def _save_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def google_oauth_config() -> dict[str, Any]:
    scopes_env = os.getenv("GOOGLE_OAUTH_SCOPES", "").strip()
    scopes = [s.strip() for s in scopes_env.replace(",", " ").split() if s.strip()] or DEFAULT_GOOGLE_SCOPES
    return {
        "client_id": os.getenv("GOOGLE_OAUTH_CLIENT_ID", "").strip(),
        "client_secret_configured": bool(os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()),
        "redirect_uri": os.getenv("GOOGLE_OAUTH_REDIRECT_URI", "http://127.0.0.1:5000/api/google/oauth/callback").strip(),
        "scopes": scopes,
        "token_file_exists": GOOGLE_TOKEN_FILE.exists(),
    }


def build_google_oauth_url(redirect_uri: str | None = None, scopes: list[str] | None = None) -> dict[str, Any]:
    cfg = google_oauth_config()
    client_id = cfg["client_id"]
    if not client_id:
        return {"configured": False, "error": "GOOGLE_OAUTH_CLIENT_ID .env içinde yok."}
    redirect = redirect_uri or cfg["redirect_uri"]
    active_scopes = scopes or cfg["scopes"]
    state = uuid.uuid4().hex
    state_data = {"state": state, "created_at": int(time.time()), "redirect_uri": redirect}
    _save_json(GOOGLE_STATE_FILE, state_data)
    params = {
        "client_id": client_id,
        "redirect_uri": redirect,
        "response_type": "code",
        "scope": " ".join(active_scopes),
        "access_type": "offline",
        "prompt": "consent",
        "include_granted_scopes": "true",
        "state": state,
    }
    return {
        "configured": True,
        "auth_url": "https://accounts.google.com/o/oauth2/v2/auth?" + urlencode(params),
        "state": state,
        "redirect_uri": redirect,
        "scopes": active_scopes,
    }


def exchange_google_code(code: str, redirect_uri: str | None = None, state: str | None = None) -> IntegrationTestResult:
    cfg = google_oauth_config()
    client_id = cfg["client_id"]
    client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        return IntegrationTestResult("google_oauth", False, "not_configured", "GOOGLE_OAUTH_CLIENT_ID veya GOOGLE_OAUTH_CLIENT_SECRET eksik.")
    if not code:
        return IntegrationTestResult("google_oauth", False, "missing_code", "OAuth code boş.")
    saved_state = _load_json(GOOGLE_STATE_FILE)
    if state and saved_state.get("state") and state != saved_state.get("state"):
        return IntegrationTestResult("google_oauth", False, "state_mismatch", "OAuth state eşleşmedi.")
    redirect = redirect_uri or saved_state.get("redirect_uri") or cfg["redirect_uri"]
    data = {
        "code": code,
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": redirect,
        "grant_type": "authorization_code",
    }
    try:
        resp = _HTTP.post("https://oauth2.googleapis.com/token", data=data, timeout=DEFAULT_TIMEOUT)
        payload = resp.json() if resp.text else {}
        if resp.status_code >= 400:
            return IntegrationTestResult("google_oauth", False, "error", f"HTTP {resp.status_code}: {str(payload)[:300]}")
        payload["saved_at"] = int(time.time())
        payload["expires_at"] = int(time.time()) + int(payload.get("expires_in", 3600)) - 60
        payload["redirect_uri"] = redirect
        _save_json(GOOGLE_TOKEN_FILE, payload)
        return IntegrationTestResult("google_oauth", True, "ok", "Google OAuth token kaydedildi.", {"has_refresh_token": bool(payload.get("refresh_token")), "expires_at": payload.get("expires_at")})
    except Exception as exc:
        return IntegrationTestResult("google_oauth", False, "exception", str(exc)[:500])


def refresh_google_token() -> IntegrationTestResult:
    token = _load_json(GOOGLE_TOKEN_FILE)
    refresh_token = token.get("refresh_token") or os.getenv("GOOGLE_REFRESH_TOKEN", "").strip()
    client_id = os.getenv("GOOGLE_OAUTH_CLIENT_ID", "").strip()
    client_secret = os.getenv("GOOGLE_OAUTH_CLIENT_SECRET", "").strip()
    if not refresh_token:
        return IntegrationTestResult("google_oauth", False, "missing_refresh", "Kayıtlı refresh_token yok. OAuth akışını yeniden başlatın.")
    if not client_id or not client_secret:
        return IntegrationTestResult("google_oauth", False, "not_configured", "GOOGLE_OAUTH_CLIENT_ID veya GOOGLE_OAUTH_CLIENT_SECRET eksik.")
    data = {
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    }
    try:
        resp = _HTTP.post("https://oauth2.googleapis.com/token", data=data, timeout=DEFAULT_TIMEOUT)
        payload = resp.json() if resp.text else {}
        if resp.status_code >= 400:
            return IntegrationTestResult("google_oauth", False, "error", f"HTTP {resp.status_code}: {str(payload)[:300]}")
        token.update(payload)
        token["refresh_token"] = refresh_token
        token["saved_at"] = int(time.time())
        token["expires_at"] = int(time.time()) + int(payload.get("expires_in", 3600)) - 60
        _save_json(GOOGLE_TOKEN_FILE, token)
        return IntegrationTestResult("google_oauth", True, "ok", "Google access token yenilendi.", {"expires_at": token.get("expires_at")})
    except Exception as exc:
        return IntegrationTestResult("google_oauth", False, "exception", str(exc)[:500])


def get_google_access_token_from_store(refresh_if_needed: bool = True) -> str:
    token = _load_json(GOOGLE_TOKEN_FILE)
    access_token = token.get("access_token") or ""
    expires_at = int(token.get("expires_at") or 0)
    if refresh_if_needed and (not access_token or expires_at < int(time.time()) + 120):
        result = refresh_google_token()
        if result.ok:
            token = _load_json(GOOGLE_TOKEN_FILE)
            access_token = token.get("access_token") or ""
    return access_token


def google_token_status() -> dict[str, Any]:
    token = _load_json(GOOGLE_TOKEN_FILE)
    expires_at = int(token.get("expires_at") or 0)
    return {
        "exists": bool(token),
        "access_token": mask_secret(token.get("access_token")),
        "has_refresh_token": bool(token.get("refresh_token")),
        "expires_at": expires_at or None,
        "expires_in_seconds": max(0, expires_at - int(time.time())) if expires_at else None,
        "scope": token.get("scope", ""),
    }


def integration_status() -> dict[str, Any]:
    return {
        "google_oauth": google_oauth_config() | {"token": google_token_status()},
        "keys": {
            "psi": bool(os.getenv("GOOGLE_PSI_API_KEY")),
            "crux": bool(os.getenv("GOOGLE_CRUX_API_KEY")),
            "gsc_access_token_env": bool(os.getenv("GSC_ACCESS_TOKEN") or os.getenv("GOOGLE_SEARCH_CONSOLE_ACCESS_TOKEN")),
            "ga4_access_token_env": bool(os.getenv("GA4_ACCESS_TOKEN") or os.getenv("GOOGLE_ANALYTICS_ACCESS_TOKEN")),
            "ga4_property_id": bool(os.getenv("GA4_PROPERTY_ID")),
            "openai": bool(os.getenv("OPENAI_API_KEY")),
            "anthropic": bool(os.getenv("ANTHROPIC_API_KEY")),
            "gemini": bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")),
            "ahrefs": bool(os.getenv("AHREFS_API_KEY")),
            "semrush": bool(os.getenv("SEMRUSH_API_KEY")),
            "majestic": bool(os.getenv("MAJESTIC_API_KEY")),
            "moz": bool(os.getenv("MOZ_API_KEY")),
            "serpapi": bool(os.getenv("SERPAPI_API_KEY")),
            "dataforseo": bool(os.getenv("DATAFORSEO_LOGIN") and os.getenv("DATAFORSEO_PASSWORD")),
        },
    }


def _result_from_response(provider: str, resp: requests.Response, ok_codes: set[int] | None = None, details: dict[str, Any] | None = None) -> IntegrationTestResult:
    ok_codes = ok_codes or {200}
    text = resp.text[:500].replace("\n", " ") if resp.text else ""
    ok = resp.status_code in ok_codes
    status = "ok" if ok else "error"
    message = f"HTTP {resp.status_code}"
    if not ok and text:
        message += f": {text[:250]}"
    return IntegrationTestResult(provider, ok, status, message, details or {})


def _origin(url: str) -> str:
    p = urlparse(url or "")
    if not p.scheme or not p.netloc:
        return ""
    return f"{p.scheme}://{p.netloc}"


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "Accept": "application/json"}


def test_integration(provider: str, payload: dict[str, Any]) -> IntegrationTestResult:
    provider = (provider or payload.get("provider") or "").strip().lower()
    url = (payload.get("url") or payload.get("target_url") or "https://example.com/").strip()
    timeout = DEFAULT_TIMEOUT
    try:
        if provider == "psi":
            key = (payload.get("api_key") or os.getenv("GOOGLE_PSI_API_KEY") or "").strip()
            if not key:
                return IntegrationTestResult(provider, False, "missing_key", "Google PSI API key yok.")
            params = {"url": url, "strategy": payload.get("strategy") or "mobile", "category": payload.get("category") or "performance", "key": key}
            resp = _HTTP.get("https://www.googleapis.com/pagespeedonline/v5/runPagespeed", params=params, timeout=timeout)
            return _result_from_response(provider, resp, details={"url": url})

        if provider == "crux":
            key = (payload.get("api_key") or os.getenv("GOOGLE_CRUX_API_KEY") or "").strip()
            if not key:
                return IntegrationTestResult(provider, False, "missing_key", "CrUX API key yok.")
            body = {"url": url} if (payload.get("scope") or "url") == "url" else {"origin": _origin(url)}
            resp = _HTTP.post("https://chromeuxreport.googleapis.com/v1/records:queryRecord", params={"key": key}, json=body, timeout=timeout)
            return _result_from_response(provider, resp, ok_codes={200, 404}, details={"scope": payload.get("scope") or "url"})

        if provider == "gsc":
            token = (payload.get("access_token") or os.getenv("GSC_ACCESS_TOKEN") or os.getenv("GOOGLE_SEARCH_CONSOLE_ACCESS_TOKEN") or get_google_access_token_from_store() or "").strip()
            if not token:
                return IntegrationTestResult(provider, False, "missing_token", "GSC access token yok.")
            resp = _HTTP.get("https://www.googleapis.com/webmasters/v3/sites", headers=_bearer(token), timeout=timeout)
            return _result_from_response(provider, resp)

        if provider == "ga4":
            token = (payload.get("access_token") or os.getenv("GA4_ACCESS_TOKEN") or os.getenv("GOOGLE_ANALYTICS_ACCESS_TOKEN") or get_google_access_token_from_store() or "").strip()
            prop = str(payload.get("property_id") or os.getenv("GA4_PROPERTY_ID") or "").replace("properties/", "").strip()
            if not token:
                return IntegrationTestResult(provider, False, "missing_token", "GA4 access token yok.")
            if not prop:
                return IntegrationTestResult(provider, False, "missing_property", "GA4 property ID yok.")
            resp = _HTTP.get(f"https://analyticsdata.googleapis.com/v1beta/properties/{prop}/metadata", headers=_bearer(token), timeout=timeout)
            return _result_from_response(provider, resp, details={"property_id": prop})

        if provider == "openai":
            key = (payload.get("api_key") or os.getenv("OPENAI_API_KEY") or "").strip()
            if not key:
                return IntegrationTestResult(provider, False, "missing_key", "OpenAI API key yok.")
            resp = _HTTP.get("https://api.openai.com/v1/models", headers=_bearer(key), timeout=timeout)
            return _result_from_response(provider, resp)

        if provider in {"claude", "anthropic"}:
            key = (payload.get("api_key") or os.getenv("ANTHROPIC_API_KEY") or "").strip()
            if not key:
                return IntegrationTestResult("claude", False, "missing_key", "Anthropic/Claude API key yok.")
            resp = _HTTP.get("https://api.anthropic.com/v1/models", headers={"x-api-key": key, "anthropic-version": "2023-06-01", "Accept": "application/json"}, timeout=timeout)
            return _result_from_response("claude", resp)

        if provider == "gemini":
            key = (payload.get("api_key") or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
            if not key:
                return IntegrationTestResult(provider, False, "missing_key", "Gemini API key yok.")
            resp = _HTTP.get("https://generativelanguage.googleapis.com/v1beta/models", params={"key": key}, timeout=timeout)
            return _result_from_response(provider, resp)

        if provider == "ahrefs":
            key = (payload.get("api_key") or os.getenv("AHREFS_API_KEY") or "").strip()
            if not key:
                return IntegrationTestResult(provider, False, "missing_key", "Ahrefs API key yok.")
            resp = _HTTP.get("https://api.ahrefs.com/v3/subscription-info", headers=_bearer(key), timeout=timeout)
            return _result_from_response(provider, resp, ok_codes={200, 404})

        if provider == "semrush":
            key = (payload.get("api_key") or os.getenv("SEMRUSH_API_KEY") or "").strip()
            if not key:
                return IntegrationTestResult(provider, False, "missing_key", "Semrush API key yok.")
            resp = _HTTP.get("https://api.semrush.com/", params={"type": "api_units", "key": key}, timeout=timeout)
            return _result_from_response(provider, resp, ok_codes={200})

        if provider == "majestic":
            key = (payload.get("api_key") or os.getenv("MAJESTIC_API_KEY") or "").strip()
            if not key:
                return IntegrationTestResult(provider, False, "missing_key", "Majestic API key yok.")
            endpoint = os.getenv("MAJESTIC_API_ENDPOINT", "https://api.majestic.com/api/json")
            resp = _HTTP.get(endpoint, params={"app_api_key": key, "cmd": "GetSubscriptionInfo"}, timeout=timeout)
            return _result_from_response(provider, resp)

        if provider == "moz":
            key = (payload.get("api_key") or os.getenv("MOZ_API_KEY") or "").strip()
            if not key:
                return IntegrationTestResult(provider, False, "missing_key", "Moz API token yok.")
            endpoint = os.getenv("MOZ_API_ENDPOINT", "https://lsapi.seomoz.com/v2/links")
            resp = _HTTP.post(endpoint, json={"target": url, "limit": 1}, headers=_bearer(key), timeout=timeout)
            return _result_from_response(provider, resp)

        if provider == "serpapi":
            key = (payload.get("api_key") or os.getenv("SERPAPI_API_KEY") or "").strip()
            if not key:
                return IntegrationTestResult(provider, False, "missing_key", "SerpApi API key yok.")
            resp = _HTTP.get("https://serpapi.com/account", params={"api_key": key}, timeout=timeout)
            return _result_from_response(provider, resp)

        if provider == "dataforseo":
            pair = (payload.get("api_key") or "").strip()
            login = (payload.get("login") or os.getenv("DATAFORSEO_LOGIN") or "").strip()
            password = (payload.get("password") or os.getenv("DATAFORSEO_PASSWORD") or "").strip()
            if pair and ":" in pair and not login:
                login, password = pair.split(":", 1)
            if not login or not password:
                return IntegrationTestResult(provider, False, "missing_credentials", "DataForSEO login/password yok.")
            resp = _HTTP.get("https://api.dataforseo.com/v3/appendix/user_data", auth=(login, password), timeout=timeout)
            return _result_from_response(provider, resp)

        return IntegrationTestResult(provider or "unknown", False, "unknown_provider", "Bilinmeyen provider.")
    except Exception as exc:
        return IntegrationTestResult(provider or "unknown", False, "exception", str(exc)[:500])
