"""Server-side PDF export helpers for SEO Audit Suite.

Stage 18 adds PDF generation from the existing HTML report builders by using
Playwright/Chromium. The rest of the application can keep exporting HTML/ZIP
without requiring Chromium to be installed; PDF endpoints raise a clear error
when the browser runtime is missing.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from reports.client_bundle_builder import build_client_html_report
from reports.white_label_report import build_white_label_html_report, normalise_theme


class PdfExportError(RuntimeError):
    """Raised when PDF export cannot be completed."""


@dataclass(frozen=True)
class PdfOptions:
    paper_format: str = "A4"
    landscape: bool = False
    print_background: bool = True
    prefer_css_page_size: bool = True
    margin_top: str = "12mm"
    margin_right: str = "10mm"
    margin_bottom: str = "14mm"
    margin_left: str = "10mm"
    timeout_ms: int = 60_000
    wait_until: str = "networkidle"
    title: str = "SEO Audit Report"


def _truthy(value: Any, default: bool = False) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"1", "true", "yes", "on", "evet", "açık", "acik"}:
        return True
    if text in {"0", "false", "no", "off", "hayır", "hayir", "kapalı", "kapali"}:
        return False
    return default


def normalise_pdf_options(raw: Mapping[str, Any] | None = None) -> PdfOptions:
    data = dict(raw or {})
    paper_format = str(data.get("paper_format") or data.get("format") or "A4").strip().upper()
    if paper_format not in {"A4", "A3", "LETTER", "LEGAL"}:
        paper_format = "A4"
    try:
        timeout_ms = int(data.get("timeout_ms") or data.get("timeout") or 60_000)
    except Exception:
        timeout_ms = 60_000
    timeout_ms = max(10_000, min(timeout_ms, 180_000))
    return PdfOptions(
        paper_format=paper_format,
        landscape=_truthy(data.get("landscape"), False),
        print_background=_truthy(data.get("print_background"), True),
        prefer_css_page_size=_truthy(data.get("prefer_css_page_size"), True),
        margin_top=str(data.get("margin_top") or "12mm"),
        margin_right=str(data.get("margin_right") or "10mm"),
        margin_bottom=str(data.get("margin_bottom") or "14mm"),
        margin_left=str(data.get("margin_left") or "10mm"),
        timeout_ms=timeout_ms,
        wait_until=str(data.get("wait_until") or "networkidle"),
        title=str(data.get("title") or "SEO Audit Report"),
    )


def _ensure_pdf_ready_message(exc: Exception) -> PdfExportError:
    message = str(exc)
    lower = message.lower()
    if "playwright" in lower and "install" in lower:
        hint = "Playwright Chromium kurulu değil. Komut: python -m playwright install chromium"
    elif "executable doesn't exist" in lower or "browser" in lower or "chromium" in lower:
        hint = "Chromium tarayıcı runtime eksik. Komut: python -m playwright install chromium"
    else:
        hint = "PDF export sırasında Playwright/Chromium hatası oluştu."
    return PdfExportError(f"{hint}\nAyrıntı: {message}")


def html_to_pdf_bytes(html: str, options: PdfOptions | Mapping[str, Any] | None = None) -> bytes:
    opts = options if isinstance(options, PdfOptions) else normalise_pdf_options(options)
    try:
        from playwright.sync_api import TimeoutError as PlaywrightTimeoutError  # type: ignore
        from playwright.sync_api import sync_playwright  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on optional runtime
        raise PdfExportError(
            "PDF export için Playwright gerekli. Kurulum: python -m pip install playwright && python -m playwright install chromium"
        ) from exc

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1240, "height": 1754})
            page.emulate_media(media="print")
            try:
                page.set_content(html, wait_until=opts.wait_until, timeout=opts.timeout_ms)
            except PlaywrightTimeoutError:
                # Some reports reference external logos/assets. If networkidle waits too
                # long, use a DOM-ready fallback instead of failing the export.
                page.set_content(html, wait_until="domcontentloaded", timeout=opts.timeout_ms)
            pdf = page.pdf(
                format=opts.paper_format,
                landscape=opts.landscape,
                print_background=opts.print_background,
                prefer_css_page_size=opts.prefer_css_page_size,
                margin={
                    "top": opts.margin_top,
                    "right": opts.margin_right,
                    "bottom": opts.margin_bottom,
                    "left": opts.margin_left,
                },
                display_header_footer=False,
            )
            browser.close()
            return pdf
    except PdfExportError:
        raise
    except Exception as exc:  # pragma: no cover - depends on optional runtime
        raise _ensure_pdf_ready_message(exc) from exc


def build_report_pack_pdf(pack: Mapping[str, Any], options: Mapping[str, Any] | PdfOptions | None = None) -> bytes:
    html = build_client_html_report(dict(pack))
    return html_to_pdf_bytes(html, options)


def build_white_label_pdf(pack: Mapping[str, Any], theme: Mapping[str, Any] | None = None, options: Mapping[str, Any] | PdfOptions | None = None) -> bytes:
    html = build_white_label_html_report(dict(pack), normalise_theme(theme or {}))
    return html_to_pdf_bytes(html, options)


def write_pdf(path: str | Path, pdf_bytes: bytes) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(pdf_bytes)
    return target
