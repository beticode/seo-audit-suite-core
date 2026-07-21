"""LLM provider adapter for SEO Audit Suite.

Purpose:
- Keeps API keys on the Flask/backend side.
- Lets the UI choose provider + model + analysis mode.
- Supports Claude, OpenAI and Gemini through REST with `requests`.

Environment variables:
  ANTHROPIC_API_KEY=...
  OPENAI_API_KEY=...
  GEMINI_API_KEY=...

Optional default model overrides:
  CLAUDE_MODEL_FAST=...
  CLAUDE_MODEL_BALANCED=...
  CLAUDE_MODEL_DEEP=...
  OPENAI_MODEL_FAST=...
  OPENAI_MODEL_BALANCED=...
  OPENAI_MODEL_DEEP=...
  GEMINI_MODEL_FAST=...
  GEMINI_MODEL_BALANCED=...
  GEMINI_MODEL_DEEP=...
"""
from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, asdict
from typing import Any, Optional

import requests


class LLMError(RuntimeError):
    """Raised when an LLM request fails."""


_RETRYABLE_STATUS = {429, 500, 502, 503, 504}


def _http_session() -> requests.Session:
    """Verified-egress session (Stage 56) so LLM API calls get the same
    DNS-rebinding re-check as crawl traffic. Falls back to a plain session
    if the adapter module can't be imported."""
    try:
        from services.pinned_ip_adapter import verified_egress_session

        return verified_egress_session()
    except Exception:  # pragma: no cover - adapter import should always succeed
        return requests.Session()


_HTTP = _http_session()


def _post_json(url: str, *, headers: dict, json_body: dict, timeout: int = 90, max_attempts: int = 3):
    """POST with small exponential backoff on transient failures (timeouts,
    connection errors, HTTP 429/5xx). Non-retryable responses are returned
    unchanged so callers keep their own status handling (e.g. the 400
    web_search fallback)."""
    last_exc: Optional[Exception] = None
    resp = None
    for attempt in range(max_attempts):
        try:
            resp = _HTTP.post(url, headers=headers, json=json_body, timeout=timeout)
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
            last_exc = exc
            if attempt >= max_attempts - 1:
                raise
        else:
            if not (resp.status_code in _RETRYABLE_STATUS and attempt < max_attempts - 1):
                return resp
            last_exc = None
        time.sleep(min(8.0, 0.5 * (2 ** attempt)))
    if last_exc is not None:
        raise last_exc
    return resp


LLM_DISABLED = {"", "off", "none", "kapali", "kapalı", "false", "0"}

# Keep defaults editable. Model IDs change faster than program code.
# UI may pass a raw model id; env vars below let you update IDs without editing code.
# Stage 43: Defaults updated to real, generally-available model aliases.
# Override per-provider via env vars below. Aliases are preferred over dated
# IDs so that minor model upgrades flow through without code changes.
PROVIDER_DEFAULT_MODELS = {
    "claude": {
        "fast": os.getenv("CLAUDE_MODEL_FAST", "claude-haiku-4-5"),
        "balanced": os.getenv("CLAUDE_MODEL_BALANCED", "claude-sonnet-4-6"),
        "deep": os.getenv("CLAUDE_MODEL_DEEP", "claude-opus-4-8"),
    },
    "openai": {
        "fast": os.getenv("OPENAI_MODEL_FAST", "gpt-4o-mini"),
        "balanced": os.getenv("OPENAI_MODEL_BALANCED", "gpt-4o"),
        "deep": os.getenv("OPENAI_MODEL_DEEP", "gpt-4o"),
    },
    "gemini": {
        "fast": os.getenv("GEMINI_MODEL_FAST", "gemini-2.5-flash"),
        "balanced": os.getenv("GEMINI_MODEL_BALANCED", "gemini-2.5-pro"),
        "deep": os.getenv("GEMINI_MODEL_DEEP", "gemini-2.5-pro"),
    },
}

MODE_ALIASES = {
    "quick": "quick",
    "fast": "quick",
    "hizli": "quick",
    "hızlı": "quick",
    "source_eeat": "source_eeat",
    "source": "source_eeat",
    "eeat": "source_eeat",
    "trust": "source_eeat",
    "kaynak": "source_eeat",
    "kaynak_eeat": "source_eeat",
    "source-eeat": "source_eeat",
    "claim_source": "claim_source",
    "iddia_kaynak": "claim_source",
    "claim-source": "claim_source",
    "deep_audit": "deep_audit",
    "deep": "deep_audit",
    "derin": "deep_audit",
}

MODE_PROFILE = {
    "quick": {"depth": "fast", "max_tokens": 1800, "label": "Hızlı AI yorum"},
    "source_eeat": {"depth": "balanced", "max_tokens": 3000, "label": "Kaynak + E-E-A-T"},
    "claim_source": {"depth": "balanced", "max_tokens": 3500, "label": "İddia-kaynak kontrolü"},
    "deep_audit": {"depth": "deep", "max_tokens": 5000, "label": "Derin teknik + içerik audit"},
}


@dataclass
class LLMOptions:
    provider: str = "off"
    model: str = ""
    mode: str = "quick"
    use_web_search: bool = False
    max_output_tokens: Optional[int] = None
    temperature: float = 0.15
    # UI üzerinden gelen geçici anahtar burada tutulur. Boş ise .env / ortam değişkeni kullanılır.
    api_key: str = ""


def _norm(value: Any) -> str:
    return str(value or "").strip().lower()


def normalize_provider(provider: Any) -> str:
    """Return the canonical provider name used by the unified LLM client."""
    value = _norm(provider)
    if value == "anthropic":
        value = "claude"
    if value in LLM_DISABLED:
        return "off"
    if value in {"claude", "openai", "gemini"}:
        return value
    return "off"


def default_model_for_provider(provider: Any, mode: Any = "source_eeat") -> str:
    """Return the configured default model for a provider/mode pair.

    This is the single source used by both the generic AI analysis and the
    page-level trust audit. Environment overrides still work through
    PROVIDER_DEFAULT_MODELS.
    """
    canonical = normalize_provider(provider)
    if canonical == "off":
        return ""
    # Unknown mode strings fall back to "quick", matching normalise_llm_options.
    mode_key = MODE_ALIASES.get(_norm(mode), "quick")
    profile = MODE_PROFILE.get(mode_key, MODE_PROFILE["source_eeat"])
    return PROVIDER_DEFAULT_MODELS[canonical][profile["depth"]]


def resolve_llm_api_key(provider: Any, api_key: str = "") -> str:
    """Resolve API key from temporary UI input or provider-specific env vars."""
    canonical = normalize_provider(provider)
    if canonical == "off":
        return ""
    if canonical == "claude":
        return _provider_api_key(LLMOptions(provider="claude", api_key=api_key), "ANTHROPIC_API_KEY", "CLAUDE_API_KEY")
    if canonical == "openai":
        return _provider_api_key(LLMOptions(provider="openai", api_key=api_key), "OPENAI_API_KEY")
    if canonical == "gemini":
        return _provider_api_key(LLMOptions(provider="gemini", api_key=api_key), "GEMINI_API_KEY", "GOOGLE_API_KEY")
    return ""


def normalise_llm_options(data: dict[str, Any]) -> LLMOptions:
    """Normalize UI payload into safe backend options."""
    provider = normalize_provider(data.get("llm_provider") or data.get("ai_provider") or "off")

    mode_raw = _norm(data.get("llm_mode") or data.get("ai_mode") or "off")
    if mode_raw in LLM_DISABLED:
        return LLMOptions(provider="off", model="", mode="off", use_web_search=False, max_output_tokens=None)
    mode = MODE_ALIASES.get(mode_raw, "quick")
    profile = MODE_PROFILE[mode]

    model = str(data.get("llm_model") or data.get("ai_model") or "").strip()
    if provider != "off" and not model:
        model = default_model_for_provider(provider, mode)

    max_tokens = data.get("llm_max_output_tokens") or data.get("ai_max_output_tokens")
    try:
        max_tokens_int = int(max_tokens) if max_tokens not in (None, "") else profile["max_tokens"]
    except Exception:
        max_tokens_int = profile["max_tokens"]
    max_tokens_int = max(512, min(max_tokens_int, 12000))

    use_web = data.get("llm_use_search")
    if isinstance(use_web, str):
        use_web_search = use_web.strip().lower() in {"1", "true", "yes", "on"}
    else:
        use_web_search = bool(use_web)

    api_key = str(
        data.get("llm_key")
        or data.get("llm_api_key")
        or data.get("ai_key")
        or data.get(f"{provider}_api_key")
        or ""
    ).strip()

    return LLMOptions(
        provider=provider,
        model=model,
        mode=mode,
        use_web_search=use_web_search,
        max_output_tokens=max_tokens_int,
        api_key=api_key,
    )


def system_prompt_for_mode(mode: str) -> str:
    common = (
        "Sen profesyonel bir teknik SEO, içerik kalitesi ve E-E-A-T denetim uzmanısın. "
        "Uydurma metrik üretme. Verilmeyen Lighthouse/CWV değerlerini tahmin etme. "
        "Yalnızca gönderilen audit verisine dayan. JSON dışında metin döndürme."
    )
    if mode == "quick":
        return common + " Kısa, maliyeti düşük bir yönetici özeti üret."
    if mode == "source_eeat":
        return common + " Kaynak güveni, E-E-A-T, yazar/kurum sinyali, kaynakça ve içerik güvenilirliği risklerine odaklan."
    if mode == "claim_source":
        return common + " Sayfadaki önemli iddialar kaynakla destekleniyor mu, doğrulanamayan iddia var mı, bunları ayrıştır."
    if mode == "deep_audit":
        return common + " Teknik SEO, içerik, erişilebilirlik, performans riski ve önceliklendirme birlikte derin analiz edilecek."
    return common


def build_ai_prompt(mode: str, audit_payload: dict[str, Any]) -> str:
    """Create compact JSON-only prompt from audit result."""
    expected_schema = {
        "summary": "string",
        "provider_note": "string",
        "scores": {
            "technical_seo": "0-10 or null",
            "content_quality": "0-10 or null",
            "eeat": "0-10 or null",
            "accessibility": "0-10 or null",
            "performance_risk": "0-10 or null",
            "overall": "0-10 or null",
        },
        "critical_findings": [
            {"severity": "error|warning|notice", "area": "string", "finding": "string", "evidence": "string", "fix": "string"}
        ],
        "priority_plan": [
            {"order": 1, "action": "string", "why": "string"}
        ],
        "uncertain_or_missing_data": ["string"],
    }
    if mode == "claim_source":
        expected_schema["claim_source_checks"] = [
            {"claim": "string", "status": "supported|unsupported|unclear", "evidence": "string", "risk": "string"}
        ]
    if mode == "source_eeat":
        expected_schema["eeat_checks"] = [
            {"criterion": "string", "status": "good|warning|error|unknown", "evidence": "string", "fix": "string"}
        ]

    compact_payload = _compact_audit_payload(audit_payload)
    return (
        "Aşağıdaki SEO Audit Suite JSON verisini analiz et. "
        "Yanıtı sadece geçerli JSON olarak döndür.\n\n"
        f"Analiz modu: {mode}\n\n"
        f"Beklenen JSON şeması örneği:\n{json.dumps(expected_schema, ensure_ascii=False, indent=2)}\n\n"
        f"Audit verisi:\n{json.dumps(compact_payload, ensure_ascii=False, indent=2)}"
    )


def _compact_audit_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Avoid sending the whole crawl. Keeps token usage under control."""
    pages = payload.get("pages") or []
    issues = payload.get("issue_groups") or []
    links = payload.get("links") or []
    images = payload.get("images") or []
    metrics = payload.get("pagespeed_metrics") or []
    opps = payload.get("pagespeed_opportunities") or []

    return {
        "domain": payload.get("domain"),
        "started_at": payload.get("started_at"),
        "finished_at": payload.get("finished_at"),
        "settings": payload.get("settings", {}),
        "general": payload.get("general", {}),
        "report": payload.get("report", {}),
        "top_pages": pages[:12],
        "top_issue_groups": sorted(issues, key=lambda g: (str(g.get("severity")) != "error", -int(g.get("count") or 0)))[:25],
        "sample_links": links[:20],
        "sample_images": images[:20],
        "pagespeed_metrics": metrics[:30],
        "pagespeed_opportunities": opps[:20],
    }


def call_llm(prompt: str, options: LLMOptions, *, system_prompt: Optional[str] = None) -> str:
    if options.provider in LLM_DISABLED or options.provider == "off":
        return ""
    system = system_prompt or system_prompt_for_mode(options.mode)
    if options.provider == "claude":
        return _call_claude(prompt, options, system)
    if options.provider == "openai":
        return _call_openai(prompt, options, system)
    if options.provider == "gemini":
        return _call_gemini(prompt, options, system)
    raise LLMError(f"Desteklenmeyen LLM provider: {options.provider}")


def _provider_api_key(options: LLMOptions, env_name: str, *fallback_env_names: str) -> str:
    """Return the UI-provided temporary key first; fall back to environment variables."""
    if options.api_key:
        return options.api_key.strip()
    for name in (env_name, *fallback_env_names):
        value = os.getenv(name, "").strip()
        if value:
            return value
    return ""


def _call_claude(prompt: str, options: LLMOptions, system: str) -> str:
    key = _provider_api_key(options, "ANTHROPIC_API_KEY", "CLAUDE_API_KEY")
    if not key:
        raise LLMError("Claude API anahtarı yok. UI'da llm_key gönderin veya ANTHROPIC_API_KEY tanımlayın.")
    body = {
        "model": options.model,
        "max_tokens": options.max_output_tokens or 4096,
        "temperature": options.temperature,
        "system": system,
        "messages": [{"role": "user", "content": prompt}],
    }
    if options.use_web_search:
        body["tools"] = [{"type": "web_search_20250305", "name": "web_search", "max_uses": 5}]
    headers = {
        "Content-Type": "application/json",
        "x-api-key": key,
        "anthropic-version": "2023-06-01",
    }
    url = "https://api.anthropic.com/v1/messages"
    r = _post_json(url, headers=headers, json_body=body)
    # Some Anthropic accounts/models may not have web_search. Retry without it.
    if r.status_code == 400 and options.use_web_search and "web_search" in r.text:
        body.pop("tools", None)
        r = _post_json(url, headers=headers, json_body=body)
    if not r.ok:
        raise LLMError(f"Claude API hatası {r.status_code}: {r.text[:700]}")
    data = r.json()
    return "\n".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text").strip()


def _call_openai(prompt: str, options: LLMOptions, system: str) -> str:
    key = _provider_api_key(options, "OPENAI_API_KEY")
    if not key:
        raise LLMError("OpenAI API anahtarı yok. UI'da llm_key gönderin veya OPENAI_API_KEY tanımlayın.")
    body: dict[str, Any] = {
        "model": options.model,
        "instructions": system,
        "input": prompt,
        "max_output_tokens": options.max_output_tokens or 4096,
        "text": {"format": {"type": "json_object"}},
    }
    if options.use_web_search:
        body["tools"] = [{"type": "web_search_preview"}]
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
    r = _post_json("https://api.openai.com/v1/responses", headers=headers, json_body=body)
    if not r.ok:
        # Retry without web search if the selected account/model rejects it.
        if options.use_web_search:
            body.pop("tools", None)
            r = _post_json("https://api.openai.com/v1/responses", headers=headers, json_body=body)
        if not r.ok:
            raise LLMError(f"OpenAI API hatası {r.status_code}: {r.text[:700]}")
    data = r.json()
    if data.get("output_text"):
        return str(data["output_text"]).strip()
    parts: list[str] = []
    for item in data.get("output", []) or []:
        for content in item.get("content", []) or []:
            if content.get("type") in {"output_text", "text"} and content.get("text"):
                parts.append(content["text"])
    return "\n".join(parts).strip()


def _call_gemini(prompt: str, options: LLMOptions, system: str) -> str:
    key = _provider_api_key(options, "GEMINI_API_KEY", "GOOGLE_API_KEY")
    if not key:
        raise LLMError("Gemini API anahtarı yok. UI'da llm_key gönderin veya GEMINI_API_KEY tanımlayın.")
    model = options.model.replace("models/", "")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}"
    body: dict[str, Any] = {
        "systemInstruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": options.temperature,
            "maxOutputTokens": options.max_output_tokens or 4096,
            "responseMimeType": "application/json",
        },
    }
    if options.use_web_search:
        # Tool name support varies by Gemini API version/model. Retry path below handles rejection.
        body["tools"] = [{"googleSearch": {}}]
    r = _post_json(url, headers={"Content-Type": "application/json"}, json_body=body)
    if not r.ok and options.use_web_search:
        body.pop("tools", None)
        r = _post_json(url, headers={"Content-Type": "application/json"}, json_body=body)
    if not r.ok:
        raise LLMError(f"Gemini API hatası {r.status_code}: {r.text[:700]}")
    data = r.json()
    parts: list[str] = []
    for cand in data.get("candidates", []) or []:
        content = cand.get("content", {})
        for part in content.get("parts", []) or []:
            if "text" in part:
                parts.append(part["text"])
    return "\n".join(parts).strip()


def parse_ai_json(text: str) -> Any:
    """Parse JSON from model response. Returns dict/list or raw wrapper."""
    if not text:
        return None
    candidates = [text.strip()]
    m = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, re.I)
    if m:
        candidates.insert(0, m.group(1).strip())
    s = text.find("{")
    e = text.rfind("}")
    if 0 <= s < e:
        candidates.append(text[s:e + 1])
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except Exception:
            continue
    return {"raw": text[:12000], "parse_error": True}


def attach_ai_analysis_to_snapshot(worker: Any, snapshot: Any) -> None:
    """Called from AuditWorker.run() after snapshot is created, before saving it."""
    provider = getattr(worker, "llm_provider", "off")
    if _norm(provider) in LLM_DISABLED:
        return

    options = LLMOptions(
        provider=_norm(provider),
        model=getattr(worker, "llm_model", "") or "",
        mode=MODE_ALIASES.get(_norm(getattr(worker, "llm_mode", "quick")), "quick"),
        use_web_search=bool(getattr(worker, "llm_use_search", False)),
        max_output_tokens=getattr(worker, "llm_max_output_tokens", None) or MODE_PROFILE[MODE_ALIASES.get(_norm(getattr(worker, "llm_mode", "quick")), "quick")]["max_tokens"],
        api_key=(getattr(worker, "llm_api_key", "") or "").strip(),
    )
    if not options.model and options.provider in PROVIDER_DEFAULT_MODELS:
        options.model = PROVIDER_DEFAULT_MODELS[options.provider][MODE_PROFILE[options.mode]["depth"]]

    # Add visible settings to exports/results.
    snapshot.settings = dict(snapshot.settings or {})
    snapshot.settings.update({
        "llm_provider": options.provider,
        "llm_model": options.model,
        "llm_mode": options.mode,
        "llm_use_search": options.use_web_search,
        "llm_api_key": "Bağlı" if _provider_api_key(options, "ANTHROPIC_API_KEY" if options.provider == "claude" else "OPENAI_API_KEY" if options.provider == "openai" else "GEMINI_API_KEY") else "Yok",
    })

    audit_payload = {
        "domain": getattr(snapshot, "domain", ""),
        "started_at": getattr(snapshot, "started_at", ""),
        "finished_at": getattr(snapshot, "finished_at", ""),
        "settings": getattr(snapshot, "settings", {}),
        "general": getattr(snapshot, "general", {}),
        "pages": getattr(snapshot, "pages", []),
        "links": getattr(snapshot, "links", []),
        "images": getattr(snapshot, "images", []),
        "pagespeed_metrics": getattr(snapshot, "pagespeed_metrics", []),
        "pagespeed_opportunities": getattr(snapshot, "pagespeed_opportunities", []),
        "issue_groups": getattr(snapshot, "issue_groups", []),
        "report": getattr(snapshot, "report", {}),
    }
    prompt = build_ai_prompt(options.mode, audit_payload)
    try:
        if hasattr(worker, "_log"):
            worker._log(f"AI analizi çalışıyor: {options.provider} / {options.model} / {options.mode}")
        raw = call_llm(prompt, options)
        ai_result = parse_ai_json(raw)
    except Exception as exc:
        ai_result = {"error": str(exc), "provider": options.provider, "model": options.model, "mode": options.mode}
        if hasattr(worker, "_log"):
            worker._log(f"AI analizi hata verdi: {exc}")

    snapshot.report = dict(snapshot.report or {})
    snapshot.report["ai_analysis"] = ai_result
