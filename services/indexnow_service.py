from __future__ import annotations

"""Optional IndexNow notification service for Core 1.3.

The service is deliberately opt-in. It never submits anything during a crawl;
network access occurs only after an explicit POST from the IndexNow screen.
A successful response means "received/submitted", not "indexed".
"""

import json
import re
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

INDEXNOW_ENDPOINT = "https://api.indexnow.org/indexnow"
MAX_URLS_PER_REQUEST = 10_000
KEY_RE = re.compile(r"^[A-Za-z0-9_-]{8,128}$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _paths(base_dir: Path) -> tuple[Path, Path, Path]:
    data_dir = Path(base_dir) / "data" / "indexnow"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir, data_dir / "indexnow-key.txt", data_dir / "history.jsonl"


def generate_key(base_dir: Path, *, replace: bool = False) -> dict[str, Any]:
    data_dir, key_path, _history = _paths(base_dir)
    if key_path.exists() and not replace:
        key = key_path.read_text(encoding="utf-8").strip()
    else:
        key = secrets.token_hex(16)
        key_path.write_text(key, encoding="utf-8")
    return {
        "enabled": True,
        "key": key,
        "key_filename": f"{key}.txt",
        "local_key_path": str(key_path.relative_to(Path(base_dir))),
        "data_dir": str(data_dir.relative_to(Path(base_dir))),
        "message": "Anahtar yerel olarak hazırlandı. Aynı anahtar değerini içeren .txt dosyasını sitenin doğrulanabilir bir konumunda yayınlayın.",
    }


def get_status(base_dir: Path, *, history_limit: int = 20) -> dict[str, Any]:
    _data_dir, key_path, history_path = _paths(base_dir)
    key = key_path.read_text(encoding="utf-8").strip() if key_path.exists() else ""
    history: list[dict[str, Any]] = []
    if history_path.exists():
        for line in history_path.read_text(encoding="utf-8", errors="replace").splitlines()[-max(1, history_limit):]:
            try:
                history.append(json.loads(line))
            except Exception:
                continue
    history.reverse()
    return {
        "optional_external_notification": True,
        "configured": bool(key and KEY_RE.fullmatch(key)),
        "key": key,
        "key_filename": f"{key}.txt" if key else "",
        "endpoint": INDEXNOW_ENDPOINT,
        "max_urls_per_request": MAX_URLS_PER_REQUEST,
        "history": history,
        "disclaimer": "Gönderim, URL'nin alındığını bildirir; tarama veya indeksleme garantisi vermez.",
    }


def _normalize_host(value: str) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    return (parsed.hostname or "").lower().rstrip(".")


def validate_submission(payload: dict[str, Any]) -> dict[str, Any]:
    host = _normalize_host(str(payload.get("host") or ""))
    key = str(payload.get("key") or "").strip()
    key_location = str(payload.get("keyLocation") or payload.get("key_location") or "").strip()
    raw_urls = payload.get("urlList") if isinstance(payload.get("urlList"), list) else payload.get("urls")
    if isinstance(raw_urls, str):
        raw_urls = raw_urls.splitlines()
    urls: list[str] = []
    for item in raw_urls or []:
        url = str(item or "").strip()
        if url and url not in urls:
            urls.append(url)

    errors: list[str] = []
    if not host:
        errors.append("Geçerli bir host gerekli.")
    if not KEY_RE.fullmatch(key):
        errors.append("IndexNow anahtarı 8–128 karakterlik harf/rakam/_/- biçiminde olmalı.")
    if not urls:
        errors.append("En az bir URL gerekli.")
    if len(urls) > MAX_URLS_PER_REQUEST:
        errors.append(f"Tek istekte en fazla {MAX_URLS_PER_REQUEST} URL gönderilebilir.")

    normalized: list[str] = []
    for url in urls:
        parsed = urlparse(url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            errors.append(f"Geçersiz URL: {url}")
            continue
        if (parsed.hostname or "").lower().rstrip(".") != host:
            errors.append(f"URL host ile eşleşmiyor: {url}")
            continue
        normalized.append(url)

    if key_location:
        parsed_key = urlparse(key_location)
        if parsed_key.scheme not in {"http", "https"} or (parsed_key.hostname or "").lower().rstrip(".") != host:
            errors.append("keyLocation aynı host altında geçerli bir HTTP/HTTPS URL olmalı.")

    return {
        "valid": not errors,
        "errors": errors,
        "host": host,
        "key": key,
        "keyLocation": key_location,
        "urlList": normalized,
    }


def _append_history(base_dir: Path, record: dict[str, Any]) -> None:
    _data_dir, _key_path, history_path = _paths(base_dir)
    with history_path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def submit_urls(base_dir: Path, payload: dict[str, Any], *, timeout: float = 15.0) -> dict[str, Any]:
    checked = validate_submission(payload)
    if not checked["valid"]:
        raise ValueError(" ".join(checked["errors"]))

    body: dict[str, Any] = {
        "host": checked["host"],
        "key": checked["key"],
        "urlList": checked["urlList"],
    }
    if checked["keyLocation"]:
        body["keyLocation"] = checked["keyLocation"]

    encoded = json.dumps(body, ensure_ascii=False).encode("utf-8")
    req = Request(
        INDEXNOW_ENDPOINT,
        data=encoded,
        headers={"Content-Type": "application/json; charset=utf-8", "User-Agent": "SEO-Audit-Core/1.3"},
        method="POST",
    )
    status_code = 0
    response_text = ""
    try:
        with urlopen(req, timeout=timeout) as response:  # noqa: S310 - fixed official endpoint
            status_code = int(getattr(response, "status", 200) or 200)
            response_text = response.read(2048).decode("utf-8", errors="replace")
    except HTTPError as exc:
        status_code = int(exc.code)
        response_text = exc.read(2048).decode("utf-8", errors="replace")
    except URLError as exc:
        record = {
            "submitted_at": _now(), "status": "network_error", "http_status": 0,
            "host": checked["host"], "url_count": len(checked["urlList"]), "message": str(exc.reason),
        }
        _append_history(base_dir, record)
        raise RuntimeError(f"IndexNow bağlantı hatası: {exc.reason}") from exc

    accepted = status_code in {200, 202}
    record = {
        "submitted_at": _now(),
        "status": "submitted" if accepted else "rejected",
        "http_status": status_code,
        "host": checked["host"],
        "url_count": len(checked["urlList"]),
        "sample_urls": checked["urlList"][:5],
        "response": response_text[:500],
        "message": (
            "URL bildirimi alındı. Bu sonuç tarama veya indeksleme garantisi değildir."
            if accepted else "IndexNow bildirimi kabul edilmedi; HTTP yanıtını ve anahtar doğrulamasını kontrol edin."
        ),
    }
    _append_history(base_dir, record)
    return record
