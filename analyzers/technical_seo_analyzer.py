from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from urllib.parse import urlparse


def approximate_pixel_width(text: str) -> int:
    width = 0
    for ch in text or "":
        if ch in "ilI.,:;'|!":
            width += 4
        elif ch in "mwMW@#%&":
            width += 11
        elif ord(ch) > 127:
            width += 8
        else:
            width += 7
    return width


def trim_to_pixel(text: str, max_px: int) -> str:
    if approximate_pixel_width(text) <= max_px:
        return text
    result = ""
    for ch in text or "":
        if approximate_pixel_width(result + ch + "…") > max_px:
            break
        result += ch
    return result.rstrip() + "…"


def jaccard_similarity(a: str, b: str) -> float:
    wa = set(re.findall(r"\w+", (a or "").lower(), re.UNICODE))
    wb = set(re.findall(r"\w+", (b or "").lower(), re.UNICODE))
    if not wa or not wb:
        return 0.0
    return round(len(wa & wb) / len(wa | wb), 3)


def flatten_schema_nodes(node: Any) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    if isinstance(node, dict):
        found.append(node)
        graph = node.get("@graph")
        if isinstance(graph, list):
            for item in graph:
                found.extend(flatten_schema_nodes(item))
        for key in ("mainEntity", "itemListElement", "author", "publisher", "review", "acceptedAnswer"):
            value = node.get(key)
            if isinstance(value, list):
                for item in value:
                    found.extend(flatten_schema_nodes(item))
            elif isinstance(value, dict):
                found.extend(flatten_schema_nodes(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(flatten_schema_nodes(item))
    return found


def parse_iso_age_days(value: str) -> Optional[int]:
    if not value:
        return None
    raw = value.strip()
    if not raw:
        return None
    try:
        cleaned = raw.replace("Z", "+00:00")
        dt = datetime.fromisoformat(cleaned)
        if dt.tzinfo is not None:
            dt = dt.replace(tzinfo=None)
        return max(0, (datetime.now(timezone.utc).replace(tzinfo=None) - dt).days)
    except Exception:
        pass
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            dt = datetime.strptime(raw[:10], fmt)
            return max(0, (datetime.now(timezone.utc).replace(tzinfo=None) - dt).days)
        except Exception:
            continue
    return None


def is_valid_hreflang(code: str) -> bool:
    code = (code or "").strip().lower()
    if code == "x-default":
        return True
    # BCP-47 (subset): primary language (2-3 letters), optional 4-letter
    # script, optional region as 2 letters OR 3 digits (UN M.49, e.g. es-419).
    return bool(re.fullmatch(r"[a-z]{2,3}(?:-[a-z]{4})?(?:-(?:[a-z]{2}|[0-9]{3}))?", code))


def path_depth_for_url(url: str) -> int:
    path = urlparse(url).path or "/"
    parts = [p for p in path.split("/") if p]
    return len(parts)
