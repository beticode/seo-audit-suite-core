from __future__ import annotations

import html
import io
import json
import re
import zipfile
from datetime import datetime
from typing import Any

from reports.report_pack_builder import build_markdown, csv_text, rows_for_kind
from reports.client_bundle_builder import CSV_KINDS

_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


def h(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def safe_int(value: Any, default: int = 0) -> int:
    try:
        if value in (None, ""):
            return default
        return int(float(value))
    except Exception:
        return default


def safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value in (None, ""):
            return default
        return float(value)
    except Exception:
        return default


def safe_slug(value: str, fallback: str = "white-label-report") -> str:
    value = (value or "").strip().lower()
    value = re.sub(r"[^a-z0-9\-_\.]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-. ")
    return value[:100] or fallback


def _clean_hex(value: Any, fallback: str) -> str:
    value = str(value or "").strip()
    return value if _HEX_RE.match(value) else fallback


def normalise_theme(raw: dict[str, Any] | None = None) -> dict[str, Any]:
    raw = raw or {}
    brand_name = str(raw.get("brand_name") or raw.get("brand") or "Veteriner Fakülte").strip()[:90]
    client_name = str(raw.get("client_name") or raw.get("client") or "").strip()[:120]
    prepared_by = str(raw.get("prepared_by") or raw.get("preparedBy") or brand_name).strip()[:120]
    cover_title = str(raw.get("cover_title") or raw.get("title") or "SEO Audit Yönetici Raporu").strip()[:140]
    cover_subtitle = str(raw.get("cover_subtitle") or raw.get("subtitle") or "Teknik SEO, içerik, performans ve önceliklendirilmiş görev paketi").strip()[:220]
    logo_url = str(raw.get("logo_url") or raw.get("logoUrl") or "").strip()[:500]
    confidentiality = str(raw.get("confidentiality") or "Dahili kullanım / müşteri teslim raporu").strip()[:180]
    footer_note = str(raw.get("footer_note") or raw.get("footerNote") or "Bu rapor SEO Audit Suite tarafından oluşturulmuştur.").strip()[:220]
    return {
        "brand_name": brand_name,
        "client_name": client_name,
        "prepared_by": prepared_by,
        "cover_title": cover_title,
        "cover_subtitle": cover_subtitle,
        "logo_url": logo_url,
        "accent_color": _clean_hex(raw.get("accent_color") or raw.get("accentColor"), "#1d4ed8"),
        "secondary_color": _clean_hex(raw.get("secondary_color") or raw.get("secondaryColor"), "#0f172a"),
        "confidentiality": confidentiality,
        "footer_note": footer_note,
        "show_toc": bool(raw.get("show_toc", True)),
        "show_watermark": bool(raw.get("show_watermark", False)),
        "include_signature": bool(raw.get("include_signature", True)),
        "generated_at": datetime.now().isoformat(timespec="seconds"),
    }


def _table(rows: list[dict[str, Any]], columns: list[tuple[str, str]], limit: int | None = None) -> str:
    if not rows:
        return '<p class="muted">Kayıt yok.</p>'
    shown = rows[:limit] if limit else rows
    thead = "".join(f"<th>{h(label)}</th>" for _key, label in columns)
    body = []
    for row in shown:
        body.append("<tr>" + "".join(f"<td>{h(row.get(key, ''))}</td>" for key, _label in columns) + "</tr>")
    more = ""
    if limit and len(rows) > limit:
        more = f'<p class="muted small">İlk {limit} kayıt gösterildi; tam liste CSV dosyalarında yer alır.</p>'
    return f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead><tbody>{"".join(body)}</tbody></table></div>{more}'


def _priority_class(bucket: str) -> str:
    bucket = (bucket or "").upper()
    if bucket == "P0":
        return "p0"
    if bucket == "P1":
        return "p1"
    if bucket == "P2":
        return "p2"
    return "p3"


def _toc(enabled: bool) -> str:
    if not enabled:
        return ""
    items = [
        ("executive", "Yönetici özeti"),
        ("kpi", "KPI özeti"),
        ("critical", "Kritik yol"),
        ("sites", "Site / job matrisi"),
        ("issues", "Issue matrix"),
        ("tasks", "Görev dağılımı"),
        ("weak", "En riskli URL'ler"),
    ]
    return '<section class="toc page-break-after"><h2>İçindekiler</h2><ol>' + "".join(
        f'<li><a href="#{h(anchor)}">{h(label)}</a></li>' for anchor, label in items
    ) + "</ol></section>"


def build_white_label_html_report(pack: dict[str, Any], theme: dict[str, Any] | None = None) -> str:
    theme = normalise_theme(theme)
    summary = pack.get("summary") or {}
    tasks = pack.get("task_packs") or {}
    sites = pack.get("site_summaries") or []
    issues = pack.get("issue_matrix") or []
    critical = tasks.get("critical_path") or []
    dev = tasks.get("developer_tasks") or []
    content = tasks.get("content_tasks") or []
    quick = tasks.get("quick_wins") or []
    weak = pack.get("weakest_pages") or []
    created = pack.get("created_at") or datetime.now().isoformat(timespec="seconds")
    pack_name = pack.get("name") or pack.get("id") or "SEO Audit Report Pack"
    avg = summary.get("avg_health_score")
    avg_class = "good" if safe_float(avg, 0) >= 80 else "warn" if safe_float(avg, 0) >= 60 else "bad"
    priority_counts = (pack.get("distribution") or {}).get("priority_counts") or {}
    owner_counts = (pack.get("distribution") or {}).get("owner_counts") or {}
    category_counts = (pack.get("distribution") or {}).get("category_counts") or {}
    priority_rows = [{"priority": k, "count": v} for k, v in sorted(priority_counts.items())]
    owner_rows = [{"owner": k, "count": v} for k, v in sorted(owner_counts.items(), key=lambda kv: kv[1], reverse=True)]
    category_rows = [{"category": k, "count": v} for k, v in sorted(category_counts.items(), key=lambda kv: kv[1], reverse=True)]
    logo = f'<img class="logo" src="{h(theme["logo_url"])}" alt="{h(theme["brand_name"])} logo">' if theme.get("logo_url") else f'<div class="logo-fallback">{h(theme["brand_name"][:2].upper())}</div>'
    watermark = f'<div class="watermark">{h(theme["brand_name"])} · SEO Audit</div>' if theme.get("show_watermark") else ""

    critical_cards = []
    for row in critical[:12]:
        bucket = row.get("priority_bucket") or "P3"
        critical_cards.append(
            f'<article class="task {_priority_class(bucket)}">'
            f'<div class="task-top"><span class="badge">{h(bucket)}</span><span>{h(row.get("owner") or "-")}</span></div>'
            f'<h3>{h(row.get("title") or row.get("code") or "Task")}</h3>'
            f'<p>{h(row.get("first_action") or row.get("how_to_fix") or "")}</p>'
            f'<p class="muted small">Siteler: {h(row.get("sites") or "-")} · Efor: {h(row.get("effort") or "-")} · Etki: {h(row.get("impact") or "-")}</p>'
            f'</article>'
        )

    executive_items = "".join(f'<li>{h(x)}</li>' for x in (pack.get("executive_summary") or [])) or "<li>Yönetici özeti bulunamadı.</li>"
    signature = ""
    if theme.get("include_signature"):
        signature = f"""
<section class="signature page-break-before">
  <h2>Onay / Notlar</h2>
  <div class="signature-grid">
    <div><strong>Hazırlayan</strong><span>{h(theme['prepared_by'])}</span></div>
    <div><strong>Müşteri / Site</strong><span>{h(theme['client_name'] or pack_name)}</span></div>
    <div><strong>Tarih</strong><span>{h(theme['generated_at'])}</span></div>
  </div>
</section>"""

    return f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(theme['cover_title'])} — {h(pack_name)}</title>
<style>
:root{{--accent:{h(theme['accent_color'])};--secondary:{h(theme['secondary_color'])};--bg:#f7f8fb;--card:#fff;--text:#111827;--muted:#667085;--line:#d8dee9;--good:#057a55;--warn:#b45309;--bad:#b42318}}
@page{{size:A4;margin:16mm 14mm}}
*{{box-sizing:border-box}} html{{scroll-behavior:smooth}} body{{margin:0;background:var(--bg);color:var(--text);font:14px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}
a{{color:var(--accent);text-decoration:none}} .small{{font-size:12px}} .muted{{color:var(--muted)}} .good{{color:var(--good)}} .warn{{color:var(--warn)}} .bad{{color:var(--bad)}}
.cover{{min-height:100vh;background:linear-gradient(135deg,var(--secondary),#172554 60%,var(--accent));color:#fff;padding:48px;display:flex;flex-direction:column;justify-content:space-between;position:relative;overflow:hidden}}
.cover::after{{content:"";position:absolute;right:-130px;bottom:-160px;width:430px;height:430px;border-radius:999px;border:52px solid rgba(255,255,255,.10)}}
.brand-row{{display:flex;align-items:center;justify-content:space-between;gap:24px;position:relative;z-index:1}} .logo{{max-height:74px;max-width:250px;object-fit:contain;background:#fff;border-radius:14px;padding:10px}} .logo-fallback{{width:74px;height:74px;border-radius:18px;background:rgba(255,255,255,.16);display:grid;place-items:center;font-size:28px;font-weight:900;letter-spacing:.03em}}
.cover h1{{position:relative;z-index:1;max-width:820px;margin:70px 0 16px;font-size:48px;line-height:1.05;letter-spacing:-.04em}} .cover .subtitle{{position:relative;z-index:1;max-width:760px;color:#dbeafe;font-size:18px}}
.cover-meta{{position:relative;z-index:1;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;max-width:760px}} .cover-meta div{{border:1px solid rgba(255,255,255,.22);border-radius:18px;padding:14px;background:rgba(255,255,255,.08)}} .cover-meta span{{display:block;color:#bfdbfe;font-size:12px;text-transform:uppercase;letter-spacing:.08em}}
main{{max-width:1180px;margin:0 auto;padding:30px 20px 60px}} section{{margin:0 0 30px}} h2{{margin:0 0 14px;font-size:24px;letter-spacing:-.02em}} h3{{margin:0 0 8px;font-size:16px}}
.section-title{{display:flex;align-items:center;gap:10px}} .section-title::before{{content:"";width:8px;height:26px;border-radius:999px;background:var(--accent)}}
.grid{{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(210px,1fr))}} .card,.task,.summary-list,.toc,.signature{{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:20px;box-shadow:0 1px 2px rgba(16,24,40,.04)}}
.metric{{font-size:30px;font-weight:850;margin-top:4px;letter-spacing:-.03em}} .summary-list li{{margin:7px 0}} .toc ol{{columns:2;gap:40px}} .toc li{{break-inside:avoid;margin:8px 0}}
.table-wrap{{overflow:auto;border:1px solid var(--line);border-radius:16px;background:#fff}} table{{width:100%;border-collapse:collapse;min-width:780px}} th,td{{padding:10px 12px;border-bottom:1px solid #eef1f5;text-align:left;vertical-align:top}} th{{background:#f2f4f7;font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:#475467}} tr:last-child td{{border-bottom:0}}
.task-top{{display:flex;justify-content:space-between;gap:10px;color:var(--muted);font-size:12px;margin-bottom:8px}} .badge{{display:inline-block;padding:3px 9px;border-radius:999px;background:color-mix(in srgb,var(--accent) 15%,white);color:var(--accent);font-weight:800}} .task.p0{{border-left:7px solid var(--bad)}} .task.p1{{border-left:7px solid var(--warn)}} .task.p2{{border-left:7px solid var(--accent)}} .task.p3{{border-left:7px solid #98a2b3}}
.footer{{font-size:12px;color:var(--muted);border-top:1px solid var(--line);padding-top:18px;margin-top:34px}} .signature-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:14px}} .signature-grid div{{border:1px dashed var(--line);border-radius:14px;padding:16px;min-height:84px}} .signature-grid span{{display:block;margin-top:10px;color:var(--muted)}}
.watermark{{position:fixed;z-index:-1;inset:auto 20mm 18mm auto;color:rgba(15,23,42,.08);font-size:36px;font-weight:900;transform:rotate(-18deg)}} .page-break-before{{break-before:page;page-break-before:always}} .page-break-after{{break-after:page;page-break-after:always}}
@media print{{body{{background:#fff}} .cover{{min-height:calc(100vh - 10mm);page-break-after:always}} main{{padding:0}} .card,.task,.summary-list,.toc,.signature,.table-wrap{{box-shadow:none}} .task,.card,table{{break-inside:avoid}} .footer{{position:running(footer)}}}}
</style>
</head>
<body>
{watermark}
<section class="cover">
  <div class="brand-row"><div>{logo}</div><div>{h(theme['confidentiality'])}</div></div>
  <div>
    <h1>{h(theme['cover_title'])}</h1>
    <p class="subtitle">{h(theme['cover_subtitle'])}</p>
  </div>
  <div class="cover-meta">
    <div><span>Report pack</span>{h(pack_name)}</div>
    <div><span>Müşteri / Site</span>{h(theme['client_name'] or pack_name)}</div>
    <div><span>Hazırlayan</span>{h(theme['prepared_by'])}</div>
    <div><span>Oluşturma</span>{h(created)} · Export: {h(theme['generated_at'])}</div>
  </div>
</section>
<main>
{_toc(theme.get('show_toc', True))}
<section id="executive"><h2 class="section-title">Yönetici Özeti</h2><ul class="summary-list">{executive_items}</ul></section>
<section id="kpi"><h2 class="section-title">KPI Özeti</h2><div class="grid">
  <div class="card"><h3>Audit Kaynağı</h3><div class="metric">{h(summary.get('snapshot_count', 0))}</div><div class="muted small">job / site sonucu</div></div>
  <div class="card"><h3>Ortalama Health</h3><div class="metric {avg_class}">{h(avg if avg is not None else '-')}</div><div class="muted small">tüm kaynakların ortalaması</div></div>
  <div class="card"><h3>Toplam URL</h3><div class="metric">{h(summary.get('total_crawl_urls', 0))}</div><div class="muted small">crawl edilen URL</div></div>
  <div class="card"><h3>Error / Warning / Notice</h3><div class="metric bad">{h(summary.get('total_errors', 0))}/{h(summary.get('total_warnings', 0))}/{h(summary.get('total_notices', 0))}</div><div class="muted small">birleşik risk dağılımı</div></div>
</div></section>
<section id="critical" class="page-break-before"><h2 class="section-title">Kritik Yol</h2><div class="grid">{''.join(critical_cards) if critical_cards else '<div class="card muted">Kritik yol kaydı yok.</div>'}</div></section>
<section id="sites"><h2 class="section-title">Site / Job Matrisi</h2>{_table(sites, [('label','Site'),('health_score','Health'),('risk_level','Risk'),('crawl_url_count','URL'),('html_page_count','HTML'),('errors','Error'),('warnings','Warning'),('notices','Notice')])}</section>
<section id="issues" class="page-break-before"><h2 class="section-title">Issue Matrix</h2>{_table(issues, [('priority_bucket','Priority'),('code','Code'),('title','Title'),('severity','Severity'),('site_count','Sites'),('total_count','Count'),('owner','Owner')], 40)}</section>
<section id="tasks"><h2 class="section-title">Görev Dağılımı</h2><div class="grid">
  <div class="card"><h3>Priority</h3>{_table(priority_rows, [('priority','Priority'),('count','Count')])}</div>
  <div class="card"><h3>Owner</h3>{_table(owner_rows, [('owner','Owner'),('count','Count')], 12)}</div>
  <div class="card"><h3>Category</h3>{_table(category_rows, [('category','Category'),('count','Count')], 12)}</div>
</div></section>
<section class="page-break-before"><h2 class="section-title">Geliştirici Görevleri</h2>{_table(dev, [('priority_bucket','Priority'),('title','Task'),('owner','Owner'),('effort','Effort'),('impact','Impact'),('sites','Sites')], 35)}</section>
<section><h2 class="section-title">İçerik Görevleri</h2>{_table(content, [('priority_bucket','Priority'),('title','Task'),('owner','Owner'),('effort','Effort'),('impact','Impact'),('sites','Sites')], 35)}</section>
<section><h2 class="section-title">Quick Wins</h2>{_table(quick, [('priority_bucket','Priority'),('title','Task'),('owner','Owner'),('effort','Effort'),('impact','Impact'),('sites','Sites')], 35)}</section>
<section id="weak" class="page-break-before"><h2 class="section-title">En Riskli URL'ler</h2>{_table(weak, [('site','Site'),('url','URL'),('status_code','Status'),('risk_score','Risk'),('errors','Errors'),('warnings','Warnings'),('title','Title')], 40)}</section>
{signature}
<div class="footer">{h(theme['footer_note'])} · Pack ID: {h(pack.get('id') or '')}</div>
</main>
</body>
</html>"""


def build_white_label_manifest(pack: dict[str, Any], theme: dict[str, Any]) -> dict[str, Any]:
    return {
        "bundle_type": "seo-audit-white-label-delivery-pack",
        "stage": "17",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "pack_id": pack.get("id"),
        "pack_name": pack.get("name"),
        "theme": theme,
        "files": [
            "README.md",
            "manifest.json",
            "reports/white-label-report.html",
            "reports/executive-report.md",
            "data/report-pack.json",
            *[f"csv/{filename}" for _kind, filename, _desc in CSV_KINDS],
        ],
    }


def build_white_label_readme(pack: dict[str, Any], theme: dict[str, Any]) -> str:
    summary = pack.get("summary") or {}
    return f"""# White Label SEO Audit Delivery Pack

Rapor: {theme.get('cover_title')}
Marka: {theme.get('brand_name')}
Müşteri / Site: {theme.get('client_name') or pack.get('name') or pack.get('id')}
Hazırlayan: {theme.get('prepared_by')}
Oluşturma: {theme.get('generated_at')}
Pack ID: {pack.get('id')}

## Dosyalar

- `reports/white-label-report.html`: Kapaklı, yazdırılabilir, markalı HTML rapor.
- `reports/executive-report.md`: Markdown yönetici raporu.
- `data/report-pack.json`: Tam yapılandırılmış veri.
- `csv/*.csv`: Site, issue ve görev listeleri.

## Özet

- Kaynak audit/job sayısı: {summary.get('snapshot_count', 0)}
- Ortalama health score: {summary.get('avg_health_score', '-')}
- Toplam URL: {summary.get('total_crawl_urls', 0)}
- Error / Warning / Notice: {summary.get('total_errors', 0)} / {summary.get('total_warnings', 0)} / {summary.get('total_notices', 0)}

## PDF alma

`reports/white-label-report.html` dosyasını tarayıcıda açıp Yazdır > PDF olarak kaydet seçeneğiyle PDF oluşturabilirsiniz.
""".strip() + "\n"


def build_white_label_bundle(pack: dict[str, Any], theme: dict[str, Any] | None = None) -> bytes:
    theme = normalise_theme(theme)
    buffer = io.BytesIO()
    markdown = pack.get("markdown") or build_markdown(pack)
    html_report = build_white_label_html_report(pack, theme)
    manifest = build_white_label_manifest(pack, theme)
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("README.md", build_white_label_readme(pack, theme))
        zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        zf.writestr("reports/white-label-report.html", html_report)
        zf.writestr("reports/executive-report.md", markdown)
        zf.writestr("data/report-pack.json", json.dumps(pack, ensure_ascii=False, indent=2))
        for kind, filename, _desc in CSV_KINDS:
            zf.writestr(f"csv/{filename}", csv_text(rows_for_kind(pack, kind)))
    return buffer.getvalue()
