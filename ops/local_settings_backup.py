from __future__ import annotations

import json
import os
import shutil
import time
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

APP_BACKUP_VERSION = "stage23-local-settings-backup"

DEFAULT_LOCAL_SETTINGS: Dict[str, Any] = {
    "ui": {
        "theme": "system",
        "density": "comfortable",
        "default_page": "dashboard",
        "language": "tr",
    },
    "audit_defaults": {
        "max_pages": 100,
        "crawl_mode": "hybrid",
        "crawl_delay_ms": 350,
        "render_mode": "off",
        "a11y_mode": "static",
        "security_privacy_mode": "full",
        "authority_serp_mode": "off",
    },
    "exports": {
        "default_report_format": "html",
        "include_markdown": True,
        "include_csv": True,
        "include_json": True,
    },
    "privacy": {
        "save_recent_urls": True,
        "save_job_history": True,
        "allow_secret_backup": False,
    },
    "backup": {
        "include_projects": True,
        "include_batches": True,
        "include_report_packs": True,
        "include_local_settings": True,
        "include_exports": False,
        "include_secret_tokens": False,
        "keep_latest": 25,
    },
}

SECRET_NAME_PARTS = (
    ".env",
    "token",
    "secret",
    "password",
    "apikey",
    "api_key",
    "oauth",
    "credentials",
)

RUNTIME_DIRS = {
    "projects": "data/projects",
    "batches": "data/batches",
    "report_packs": "data/report_packs",
    "report_bundles": "data/report_bundles",
    "white_label_bundles": "data/white_label_bundles",
    "pdf_exports": "data/pdf_exports",
    "exports": "data/exports",
    "history": "data/history",
    "local_settings": "data/local_settings",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(tzinfo=None).replace(microsecond=0).isoformat() + "Z"


def safe_slug(value: str) -> str:
    cleaned = []
    for ch in str(value or ""):
        if ch.isalnum() or ch in "-_.":
            cleaned.append(ch)
        elif ch.isspace():
            cleaned.append("-")
    slug = "".join(cleaned).strip("-_.")
    return slug[:80] or "backup"


def deep_merge(base: Dict[str, Any], incoming: Dict[str, Any]) -> Dict[str, Any]:
    out = json.loads(json.dumps(base, ensure_ascii=False))
    for key, value in (incoming or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = value
    return out


def settings_dir(base_dir: Path) -> Path:
    path = Path(base_dir) / "data" / "local_settings"
    path.mkdir(parents=True, exist_ok=True)
    return path


def backups_dir(base_dir: Path) -> Path:
    path = Path(base_dir) / "data" / "backups"
    path.mkdir(parents=True, exist_ok=True)
    return path


def settings_path(base_dir: Path) -> Path:
    return settings_dir(base_dir) / "settings.json"


def read_json(path: Path, default: Any) -> Any:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default
    return default


def write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def get_local_settings(base_dir: Path) -> Dict[str, Any]:
    raw = read_json(settings_path(base_dir), {})
    merged = deep_merge(DEFAULT_LOCAL_SETTINGS, raw if isinstance(raw, dict) else {})
    merged["_meta"] = {
        "path": str(settings_path(base_dir)),
        "exists": settings_path(base_dir).exists(),
        "updated_at": raw.get("_meta", {}).get("updated_at") if isinstance(raw, dict) else None,
        "version": APP_BACKUP_VERSION,
    }
    return merged


def save_local_settings(base_dir: Path, payload: Dict[str, Any]) -> Dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("Ayar payload'u JSON object olmalı.")
    clean = {k: v for k, v in payload.items() if not str(k).startswith("_")}
    merged = deep_merge(DEFAULT_LOCAL_SETTINGS, clean)
    merged["_meta"] = {"updated_at": utc_now(), "version": APP_BACKUP_VERSION}
    write_json(settings_path(base_dir), merged)
    return get_local_settings(base_dir)


def reset_local_settings(base_dir: Path) -> Dict[str, Any]:
    path = settings_path(base_dir)
    if path.exists():
        path.unlink()
    return save_local_settings(base_dir, DEFAULT_LOCAL_SETTINGS)


def _is_secret_path(path: Path) -> bool:
    lower = str(path).replace("\\", "/").lower()
    return any(part in lower for part in SECRET_NAME_PARTS)


def _iter_files(root: Path) -> Iterable[Path]:
    if root.is_file():
        yield root
        return
    if not root.exists():
        return
    for path in root.rglob("*"):
        if path.is_file():
            yield path


def backup_plan(base_dir: Path, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    opts = deep_merge(DEFAULT_LOCAL_SETTINGS["backup"], options or {})
    include_secret = bool(opts.get("include_secret_tokens"))
    include = []
    if opts.get("include_projects"):
        include.append("projects")
    if opts.get("include_batches"):
        include.append("batches")
    if opts.get("include_report_packs"):
        include += ["report_packs", "report_bundles", "white_label_bundles", "pdf_exports"]
    if opts.get("include_exports"):
        include += ["exports", "history"]
    if opts.get("include_local_settings"):
        include.append("local_settings")
    include = list(dict.fromkeys(include))
    files = []
    skipped_secret = 0
    for key in include:
        rel_dir = RUNTIME_DIRS.get(key)
        if not rel_dir:
            continue
        root = base_dir / rel_dir
        for path in _iter_files(root):
            rel = path.relative_to(base_dir)
            if _is_secret_path(rel) and not include_secret:
                skipped_secret += 1
                continue
            files.append(str(rel).replace("\\", "/"))
    return {
        "options": opts,
        "include_keys": include,
        "file_count": len(files),
        "skipped_secret_count": skipped_secret,
        "files_preview": files[:100],
    }


def _prune_backups(base_dir: Path, keep_latest: int = 25) -> None:
    if keep_latest <= 0:
        return
    backups = sorted(backups_dir(base_dir).glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)
    for old in backups[keep_latest:]:
        try:
            old.unlink()
        except Exception:
            pass


def create_backup(base_dir: Path, options: Optional[Dict[str, Any]] = None, label: str = "") -> Dict[str, Any]:
    base_dir = Path(base_dir)
    opts = deep_merge(DEFAULT_LOCAL_SETTINGS["backup"], options or {})
    plan = backup_plan(base_dir, opts)
    stamp = datetime.now(timezone.utc).replace(tzinfo=None).strftime("%Y%m%d-%H%M%S")
    filename = f"seo-audit-suite-backup-{stamp}-{safe_slug(label or 'local')}.zip"
    out_path = backups_dir(base_dir) / filename
    manifest = {
        "version": APP_BACKUP_VERSION,
        "created_at": utc_now(),
        "label": label or "Local backup",
        "options": opts,
        "include_keys": plan["include_keys"],
        "file_count": plan["file_count"],
        "skipped_secret_count": plan["skipped_secret_count"],
        "restore_root": "project-root",
    }
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("backup-manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        zf.writestr("README.md", backup_readme(manifest))
        for rel in plan["files_preview"]:
            # files_preview is preview only; iterate plan again fully below if >100
            pass
        for key in plan["include_keys"]:
            rel_dir = RUNTIME_DIRS.get(key)
            if not rel_dir:
                continue
            root = base_dir / rel_dir
            for path in _iter_files(root):
                rel = path.relative_to(base_dir)
                rel_str = str(rel).replace("\\", "/")
                if _is_secret_path(rel) and not opts.get("include_secret_tokens"):
                    continue
                zf.write(path, rel_str)
    _prune_backups(base_dir, int(opts.get("keep_latest") or 25))
    size = out_path.stat().st_size if out_path.exists() else 0
    return {"ok": True, "filename": filename, "path": str(out_path), "size_bytes": size, "manifest": manifest}


def backup_readme(manifest: Dict[str, Any]) -> str:
    return f"""# SEO Audit Suite Backup\n\nCreated: {manifest.get('created_at')}\nLabel: {manifest.get('label')}\nVersion: {manifest.get('version')}\n\nThis ZIP contains selected local runtime data such as project profiles, report packs, batch metadata and local UI settings.\n\nSecrets are excluded unless the backup was explicitly created with `include_secret_tokens=true`.\n\nRestore through the application UI: Local Settings > Backup & Restore.\n"""


def list_backups(base_dir: Path, limit: int = 50) -> List[Dict[str, Any]]:
    rows = []
    for path in sorted(backups_dir(base_dir).glob("*.zip"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]:
        manifest = inspect_backup(path).get("manifest", {})
        rows.append({
            "filename": path.name,
            "size_bytes": path.stat().st_size,
            "created_at": manifest.get("created_at") or datetime.utcfromtimestamp(path.stat().st_mtime).isoformat() + "Z",
            "label": manifest.get("label") or "-",
            "file_count": manifest.get("file_count"),
            "include_keys": manifest.get("include_keys", []),
        })
    return rows


def inspect_backup(path: Path) -> Dict[str, Any]:
    path = Path(path)
    if not path.exists() or path.suffix.lower() != ".zip":
        raise FileNotFoundError("Yedek dosyası bulunamadı.")
    with zipfile.ZipFile(path, "r") as zf:
        names = zf.namelist()
        manifest = {}
        if "backup-manifest.json" in names:
            manifest = json.loads(zf.read("backup-manifest.json").decode("utf-8"))
        secret_like = [n for n in names if _is_secret_path(Path(n))]
        return {
            "filename": path.name,
            "size_bytes": path.stat().st_size,
            "manifest": manifest,
            "entries_count": len(names),
            "entries_preview": names[:200],
            "secret_like_entries": secret_like[:50],
        }


def _safe_extract_member(zf: zipfile.ZipFile, member: str, target_root: Path) -> None:
    if member.endswith("/") or member in {"backup-manifest.json", "README.md"}:
        return
    norm = Path(member)
    if norm.is_absolute() or ".." in norm.parts:
        raise ValueError(f"Güvensiz ZIP yolu: {member}")
    dest = target_root / norm
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zf.open(member) as src, dest.open("wb") as dst:
        shutil.copyfileobj(src, dst)


def restore_backup(base_dir: Path, filename: str, options: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    base_dir = Path(base_dir)
    opts = options or {}
    safe_name = Path(filename).name
    path = backups_dir(base_dir) / safe_name
    if not path.exists() or path.suffix.lower() != ".zip":
        raise FileNotFoundError("Yedek dosyası bulunamadı.")
    allow_secret = bool(opts.get("allow_secret_restore"))
    dry_run = bool(opts.get("dry_run", False))
    allowed_prefixes = tuple(v + "/" for v in RUNTIME_DIRS.values())
    restored = []
    skipped = []
    with zipfile.ZipFile(path, "r") as zf:
        names = zf.namelist()
        manifest = {}
        if "backup-manifest.json" in names:
            manifest = json.loads(zf.read("backup-manifest.json").decode("utf-8"))
        for name in names:
            if name.endswith("/") or name in {"backup-manifest.json", "README.md"}:
                continue
            if not name.startswith(allowed_prefixes):
                skipped.append({"path": name, "reason": "not_allowed_prefix"})
                continue
            if _is_secret_path(Path(name)) and not allow_secret:
                skipped.append({"path": name, "reason": "secret_like"})
                continue
            if not dry_run:
                _safe_extract_member(zf, name, base_dir)
            restored.append(name)
    return {
        "ok": True,
        "dry_run": dry_run,
        "filename": safe_name,
        "manifest": manifest,
        "restored_count": len(restored),
        "skipped_count": len(skipped),
        "restored_preview": restored[:200],
        "skipped_preview": skipped[:200],
    }
