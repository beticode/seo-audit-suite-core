from __future__ import annotations

import json
import re
from typing import Any

from bs4 import BeautifulSoup

from core.audit_models import PageResult
from analyzers.technical_seo_analyzer import flatten_schema_nodes, parse_iso_age_days

SCHEMA_REQUIRED_FIELDS = {
    "article": ["headline", "author"],
    "newsarticle": ["headline", "author", "datePublished"],
    "blogposting": ["headline", "author"],
    "faqpage": ["mainEntity"],
    "howto": ["step"],
    "product": ["name"],
    "organization": ["name", "url"],
    "website": ["name", "url"],
    "webpage": ["name", "url"],
    "breadcrumblist": ["itemListElement"],
}


def _schema_types_from_node(node: Any) -> list[str]:
    types: list[str] = []
    if isinstance(node, dict):
        node_type = node.get("@type")
        if node_type:
            if isinstance(node_type, list):
                types.extend([str(x) for x in node_type])
            else:
                types.append(str(node_type))
        graph_nodes = node.get("@graph") or []
        if isinstance(graph_nodes, list):
            for sub_node in graph_nodes:
                types.extend(_schema_types_from_node(sub_node))
    elif isinstance(node, list):
        for item in node:
            types.extend(_schema_types_from_node(item))
    return types


def apply_structured_data_signals(page: PageResult, soup: BeautifulSoup) -> list[str]:
    """Populate JSON-LD/microdata/schema validity fields and return unique schema types."""
    schema_scripts = soup.find_all("script", attrs={"type": re.compile(r"application/ld\+json", re.I)})
    page.schema_jsonld_count = len(schema_scripts)
    page.schema_microdata_count = len(soup.find_all(attrs={"itemtype": True}))

    schema_types: list[str] = []
    all_nodes: list[dict[str, Any]] = []
    for script in schema_scripts:
        try:
            data = json.loads(script.get_text(strip=True) or "{}")
            schema_types.extend(_schema_types_from_node(data))
            all_nodes.extend(flatten_schema_nodes(data))
        except Exception:
            continue

    if not schema_types:
        for item in soup.find_all(attrs={"itemtype": True}):
            schema_types.append(str(item.get("itemtype", "")).split("/")[-1])

    unique_schema_types = sorted(dict.fromkeys(schema_types))
    page.schema_types = ", ".join(unique_schema_types[:10])

    schema_missing: list[str] = []
    # Stage 43: track datePublished and dateModified separately so iteration
    # order over @graph does not lose datePublished when dateModified comes
    # first. Final value is set after the loop with datePublished preferred.
    found_published: str = ""
    found_modified: str = ""
    for node in all_nodes:
        if not isinstance(node, dict):
            continue
        node_type = node.get("@type")
        node_type = node_type[0] if isinstance(node_type, list) and node_type else node_type
        node_type_key = str(node_type or "").lower()
        required = SCHEMA_REQUIRED_FIELDS.get(node_type_key, [])
        for field_name in required:
            if not node.get(field_name):
                schema_missing.append(f"{node_type}:{field_name}")
        if node_type_key == "faqpage":
            entities = node.get("mainEntity") or []
            valid_answer = False
            if isinstance(entities, list):
                for entity in entities:
                    if isinstance(entity, dict):
                        answer = entity.get("acceptedAnswer")
                        if isinstance(answer, dict) and answer.get("text"):
                            valid_answer = True
                            break
            if not entities or not valid_answer:
                page.faq_schema_invalid = True
        if node_type_key == "howto" and not node.get("step"):
            page.howto_schema_invalid = True
        # Track both dates independently from the whole graph.
        if not found_published and node.get("datePublished"):
            found_published = str(node.get("datePublished"))
        if not found_modified and node.get("dateModified"):
            found_modified = str(node.get("dateModified"))

    # Prefer datePublished; fall back to dateModified. Both stored on the page
    # so the report can show "Published / Modified" separately.
    if not page.publish_date:
        page.publish_date = found_published or found_modified
    if hasattr(page, "modified_date") and not getattr(page, "modified_date", ""):
        try:
            page.modified_date = found_modified
        except Exception:
            pass

    page.schema_required_missing_count = len(schema_missing)
    page.schema_required_missing_fields = " | ".join(schema_missing[:10])

    meta_author = soup.find("meta", attrs={"name": re.compile(r"author", re.I)})
    page.author_meta = (meta_author.get("content") or "").strip() if meta_author else ""
    page.author_meta_found = bool(page.author_meta)
    page.publish_meta_found = bool(page.publish_date) or bool(soup.find("meta", attrs={"property": re.compile(r"article:published_time|og:updated_time", re.I)})) or bool(soup.find("time"))
    page.publish_age_days = parse_iso_age_days(page.publish_date)
    page.video_embed_found = bool(soup.find("video")) or bool(soup.select_one('iframe[src*="youtube.com"], iframe[src*="youtu.be"], iframe[src*="vimeo.com"]'))
    page.video_schema_found = any(str(t).lower() == "videoobject" for t in unique_schema_types)
    return unique_schema_types
