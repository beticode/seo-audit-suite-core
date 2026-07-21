from __future__ import annotations

import json
import re
import shutil
from copy import deepcopy
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"
PROJECTS_DIR = DATA_DIR / "projects"
PROJECTS_DIR.mkdir(parents=True, exist_ok=True)

SECRET_KEYS = {
    "psi_key", "psi_api_key", "crux_key", "crux_api_key", "gsc_access_token", "gsc_token",
    "ga4_access_token", "ga4_token", "llm_key", "llm_api_key", "ai_key", "backlink_api_key",
    "backlink_key", "serp_api_key", "serp_key", "api_key", "token", "access_token", "refresh_token",
}

DEFAULT_PROJECT_SETTINGS: dict[str, Any] = {
    "max_pages": 100,
    "keywords": "",
    "scope_mode": "all",
    "scope_value": "",
    "crawl_mode": "hybrid",
    "crawl_delay_ms": 350,
    "render_mode": "off",
    "render_max_pages": 10,
    "render_wait_ms": 800,
    "psi_strategy": "mobile",
    "psi_categories": "performance",
    "accessibility_mode": "static",
    "analytics_mode": "off",
    "security_privacy_mode": "full",
    "authority_serp_mode": "off",
    "backlink_provider": "off",
    "backlink_csv_path": "",
    "serp_provider": "off",
    "serp_csv_path": "",
    "serp_country": "tr",
    "serp_device": "desktop",
    "serp_engine": "google",
    "serp_max_keywords": 25,
    "access_log_path": "",
    "access_log_max_lines": 200000,
    "ga4_property_id": "",
    "ga4_days": 28,
    "crux_scope": "url",
    "crux_form_factor": "ALL",
    "gsc_site_url": "",
    "gsc_days": 28,
    "gsc_url_inspection_enabled": False,
    "gsc_inspection_max_pages": 5,
    "llm_mode": "off",
    "llm_provider": "claude",
    "llm_model": "",
    "llm_max_pages": 3,
    "llm_use_cache": True,
    "respect_robots": True,
    "include_subdomains": False,
}

DEFAULT_PROFILES = [
    {
        "id": "standard",
        "name": "Standart tarama",
        "description": "Güvenli başlangıç profili; render ve harici API'ler kapalıdır.",
        "settings": deepcopy(DEFAULT_PROJECT_SETTINGS),
    },
    {
        "id": "deep-render",
        "name": "Derin render taraması",
        "description": "Raw HTML + rendered DOM farkı ve rendered accessibility için.",
        "settings": {**deepcopy(DEFAULT_PROJECT_SETTINGS), "render_mode": "compare", "render_max_pages": 25, "accessibility_mode": "rendered"},
    },
    {
        "id": "content-trust",
        "name": "İçerik / E-E-A-T kontrolü",
        "description": "LLM tabanlı kaynak ve içerik kalite kontrolünü açar.",
        "settings": {**deepcopy(DEFAULT_PROJECT_SETTINGS), "llm_mode": "trust", "llm_provider": "claude", "llm_max_pages": 5},
    },
]


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def slugify(value: str, fallback: str = "project") -> str:
    value = (value or "").strip().lower()
    value = value.replace("ı", "i").replace("ğ", "g").replace("ü", "u").replace("ş", "s").replace("ö", "o").replace("ç", "c")
    value = re.sub(r"[^a-z0-9]+", "-", value).strip("-")
    return value[:80] or fallback


def project_path(project_id: str) -> Path:
    clean = slugify(project_id)
    return PROJECTS_DIR / clean / "project.json"


def project_folder(project_id: str) -> Path:
    return project_path(project_id).parent


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def domain_from_url(url: str) -> str:
    try:
        parsed = urlparse(url if "://" in url else "https://" + url)
        return (parsed.hostname or "").lower().removeprefix("www.")
    except Exception:
        return ""


def normalize_url_for_project(url: str) -> str:
    url = (url or "").strip()
    if not url:
        return ""
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    parsed = urlparse(url)
    path = parsed.path or "/"
    return f"{parsed.scheme}://{parsed.netloc}{path}"


def strip_secret_settings(settings: dict[str, Any]) -> dict[str, Any]:
    cleaned = {}
    for key, value in (settings or {}).items():
        lk = str(key).lower()
        if lk in SECRET_KEYS or lk.endswith("_key") or lk.endswith("_token") or "password" in lk or "secret" in lk:
            continue
        cleaned[key] = value
    return cleaned


def sanitize_profile(profile: dict[str, Any], fallback_id: str = "standard") -> dict[str, Any]:
    profile = profile or {}
    profile_id = slugify(str(profile.get("id") or profile.get("name") or fallback_id), fallback_id)
    settings = deepcopy(DEFAULT_PROJECT_SETTINGS)
    settings.update(strip_secret_settings(profile.get("settings") or {}))
    return {
        "id": profile_id,
        "name": str(profile.get("name") or profile_id).strip() or profile_id,
        "description": str(profile.get("description") or "").strip(),
        "settings": settings,
    }


def normalize_segments(raw: Any) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if isinstance(raw, str):
        for line in raw.splitlines():
            line = line.strip()
            if not line:
                continue
            rows.append({"name": line, "mode": "contains", "value": line, "note": ""})
    elif isinstance(raw, list):
        for idx, item in enumerate(raw):
            if isinstance(item, str):
                val = item.strip()
                if val:
                    rows.append({"name": val, "mode": "contains", "value": val, "note": ""})
            elif isinstance(item, dict):
                val = str(item.get("value") or item.get("pattern") or item.get("name") or "").strip()
                if val:
                    rows.append({
                        "id": slugify(str(item.get("id") or item.get("name") or f"segment-{idx+1}"), f"segment-{idx+1}"),
                        "name": str(item.get("name") or val).strip(),
                        "mode": str(item.get("mode") or "contains").strip().lower(),
                        "value": val,
                        "note": str(item.get("note") or "").strip(),
                    })
    return rows[:200]


def normalize_keywords(raw: Any) -> list[dict[str, Any]]:
    terms: list[dict[str, Any]] = []
    if isinstance(raw, str):
        parts = re.split(r"[,;\n]", raw)
        for idx, part in enumerate(parts):
            val = part.strip()
            if val:
                terms.append({"keyword": val, "intent": "", "priority": "medium", "note": ""})
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, str):
                val = item.strip()
                if val:
                    terms.append({"keyword": val, "intent": "", "priority": "medium", "note": ""})
            elif isinstance(item, dict):
                val = str(item.get("keyword") or item.get("term") or "").strip()
                if val:
                    terms.append({
                        "keyword": val,
                        "intent": str(item.get("intent") or "").strip(),
                        "priority": str(item.get("priority") or "medium").strip().lower(),
                        "note": str(item.get("note") or "").strip(),
                    })
    # dedupe preserving order
    seen = set()
    out = []
    for row in terms:
        key = row["keyword"].lower()
        if key not in seen:
            seen.add(key)
            out.append(row)
    return out[:1000]


def create_project_payload(payload: dict[str, Any], existing: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    existing = existing or {}
    root_url = normalize_url_for_project(payload.get("root_url") or payload.get("url") or existing.get("root_url") or "")
    name = str(payload.get("name") or existing.get("name") or domain_from_url(root_url) or "Yeni Proje").strip()
    project_id = slugify(str(payload.get("id") or existing.get("id") or name or domain_from_url(root_url)), "project")
    created_at = existing.get("created_at") or now_iso()

    default_settings = deepcopy(DEFAULT_PROJECT_SETTINGS)
    default_settings.update(strip_secret_settings(existing.get("default_settings") or {}))
    default_settings.update(strip_secret_settings(payload.get("default_settings") or payload.get("settings") or {}))

    profiles_raw = payload.get("profiles") if "profiles" in payload else existing.get("profiles")
    if not profiles_raw:
        profiles = deepcopy(DEFAULT_PROFILES)
        profiles[0]["settings"].update(default_settings)
    else:
        profiles = [sanitize_profile(p, f"profile-{i+1}") for i, p in enumerate(profiles_raw) if isinstance(p, dict)]
        if not profiles:
            profiles = deepcopy(DEFAULT_PROFILES)

    default_profile_id = str(payload.get("default_profile_id") or existing.get("default_profile_id") or profiles[0]["id"])
    if default_profile_id not in {p["id"] for p in profiles}:
        default_profile_id = profiles[0]["id"]

    return {
        "id": project_id,
        "name": name,
        "root_url": root_url,
        "domain": domain_from_url(root_url),
        "description": str(payload.get("description") if "description" in payload else existing.get("description", "")).strip(),
        "created_at": created_at,
        "updated_at": now_iso(),
        "default_profile_id": default_profile_id,
        "default_settings": default_settings,
        "profiles": profiles,
        "segments": normalize_segments(payload.get("segments") if "segments" in payload else existing.get("segments", [])),
        "keywords": normalize_keywords(payload.get("keywords") if "keywords" in payload else existing.get("keywords", [])),
        "notes": str(payload.get("notes") if "notes" in payload else existing.get("notes", "")).strip(),
        "last_run": existing.get("last_run") or None,
        "run_history": (existing.get("run_history") or [])[-50:],
    }


def list_projects() -> list[dict[str, Any]]:
    rows = []
    for path in sorted(PROJECTS_DIR.glob("*/project.json")):
        item = read_json(path, {})
        if not item:
            continue
        rows.append({
            "id": item.get("id"),
            "name": item.get("name"),
            "root_url": item.get("root_url"),
            "domain": item.get("domain"),
            "description": item.get("description", ""),
            "updated_at": item.get("updated_at"),
            "default_profile_id": item.get("default_profile_id"),
            "profile_count": len(item.get("profiles") or []),
            "segment_count": len(item.get("segments") or []),
            "keyword_count": len(item.get("keywords") or []),
            "last_run": item.get("last_run"),
        })
    return sorted(rows, key=lambda x: x.get("updated_at") or "", reverse=True)


def get_project(project_id: str) -> Optional[dict[str, Any]]:
    path = project_path(project_id)
    if not path.exists():
        return None
    return read_json(path, None)


def save_project(payload: dict[str, Any]) -> dict[str, Any]:
    requested_id = str(payload.get("id") or payload.get("name") or payload.get("root_url") or "project")
    existing = get_project(requested_id) or None
    project = create_project_payload(payload, existing)
    write_json(project_path(project["id"]), project)
    return project


def delete_project(project_id: str) -> bool:
    folder = project_folder(project_id)
    if not folder.exists() or not folder.is_dir():
        return False
    shutil.rmtree(folder)
    return True


def add_or_update_profile(project_id: str, profile: dict[str, Any]) -> dict[str, Any]:
    project = get_project(project_id)
    if not project:
        raise KeyError("Project not found")
    clean = sanitize_profile(profile)
    profiles = project.get("profiles") or []
    replaced = False
    for idx, current in enumerate(profiles):
        if current.get("id") == clean["id"]:
            profiles[idx] = clean
            replaced = True
            break
    if not replaced:
        profiles.append(clean)
    project["profiles"] = profiles
    project["updated_at"] = now_iso()
    write_json(project_path(project["id"]), project)
    return project


def delete_profile(project_id: str, profile_id: str) -> dict[str, Any]:
    project = get_project(project_id)
    if not project:
        raise KeyError("Project not found")
    profiles = [p for p in project.get("profiles") or [] if p.get("id") != profile_id]
    if not profiles:
        profiles = deepcopy(DEFAULT_PROFILES[:1])
    project["profiles"] = profiles
    if project.get("default_profile_id") == profile_id:
        project["default_profile_id"] = profiles[0]["id"]
    project["updated_at"] = now_iso()
    write_json(project_path(project["id"]), project)
    return project


def effective_settings(project_id: str, profile_id: str = "", overrides: Optional[dict[str, Any]] = None) -> dict[str, Any]:
    project = get_project(project_id)
    if not project:
        return strip_secret_settings(overrides or {})
    settings = deepcopy(DEFAULT_PROJECT_SETTINGS)
    settings.update(strip_secret_settings(project.get("default_settings") or {}))
    pid = profile_id or project.get("default_profile_id") or ""
    for profile in project.get("profiles") or []:
        if profile.get("id") == pid:
            settings.update(strip_secret_settings(profile.get("settings") or {}))
            break
    settings.update(strip_secret_settings(overrides or {}))
    # Project data can provide missing URL / keywords without overriding explicit UI values.
    settings.setdefault("url", project.get("root_url") or "")
    return settings


def record_project_run(project_id: str, job_id: str, snapshot: Any) -> None:
    project = get_project(project_id)
    if not project:
        return
    try:
        report = getattr(snapshot, "report", {}) or {}
        general = getattr(snapshot, "general", {}) or {}
        summary = {
            "job_id": job_id,
            "finished_at": getattr(snapshot, "finished_at", "") or now_iso(),
            "domain": getattr(snapshot, "domain", project.get("domain")),
            "health_score": report.get("health_score"),
            "errors": report.get("errors"),
            "warnings": report.get("warnings"),
            "notices": report.get("notices"),
            "crawl_url_count": general.get("crawl_url_count", 0),
            "html_page_count": general.get("html_page_count", 0),
        }
        history = project.get("run_history") or []
        history.append(summary)
        project["run_history"] = history[-50:]
        project["last_run"] = summary
        project["updated_at"] = now_iso()
        write_json(project_path(project["id"]), project)
    except Exception:
        return


def import_project(payload: dict[str, Any]) -> dict[str, Any]:
    return save_project(payload)

