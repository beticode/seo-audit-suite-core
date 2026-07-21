from __future__ import annotations

import html
import io
import json
import re
import zipfile
from datetime import datetime
from typing import Any

from reports.report_pack_builder import build_markdown, csv_text, rows_for_kind


CSV_KINDS: list[tuple[str, str, str]] = [
    ("sites", "01-site-summaries.csv", "Site/job özet matrisi"),
    ("issues", "02-issue-matrix.csv", "Birleşik issue matrix"),
    ("critical_path", "03-critical-path.csv", "P0/P1 kritik yol"),
    ("developer_tasks", "04-developer-tasks.csv", "Geliştirici görevleri"),
    ("content_tasks", "05-content-tasks.csv", "İçerik görevleri"),
    ("quick_wins", "06-quick-wins.csv", "Hızlı kazanımlar"),
    ("weakest_pages", "07-weakest-pages.csv", "En riskli URL listesi"),
    ("tasks", "08-all-prioritized-tasks.csv", "Tüm öncelikli görevler"),
]


def safe_slug(value: str, fallback: str = "seo-audit-report-pack") -> str:
    value = (value or "").strip().lower()
    value = re.sub(r"[^a-z0-9\-_\.]+", "-", value)
    value = re.sub(r"-+", "-", value).strip("-. ")
    return value[:100] or fallback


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
        more = f'<p class="muted">İlk {limit} kayıt gösterildi; tam liste CSV dosyalarında yer alır.</p>'
    return f"<div class=\"table-wrap\"><table><thead><tr>{thead}</tr></thead><tbody>{''.join(body)}</tbody></table></div>{more}"


def _priority_class(bucket: str) -> str:
    bucket = (bucket or "").upper()
    if bucket == "P0":
        return "p0"
    if bucket == "P1":
        return "p1"
    if bucket == "P2":
        return "p2"
    return "p3"


def build_client_html_report(pack: dict[str, Any]) -> str:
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
    name = pack.get("name") or pack.get("id") or "SEO Audit Report Pack"
    avg = summary.get("avg_health_score")
    avg_class = "good" if safe_float(avg, 0) >= 80 else "warn" if safe_float(avg, 0) >= 60 else "bad"
    priority_counts = (pack.get("distribution") or {}).get("priority_counts") or {}
    owner_counts = (pack.get("distribution") or {}).get("owner_counts") or {}
    category_counts = (pack.get("distribution") or {}).get("category_counts") or {}

    priority_rows = [{"priority": k, "count": v} for k, v in sorted(priority_counts.items())]
    owner_rows = [{"owner": k, "count": v} for k, v in sorted(owner_counts.items(), key=lambda kv: kv[1], reverse=True)]
    category_rows = [{"category": k, "count": v} for k, v in sorted(category_counts.items(), key=lambda kv: kv[1], reverse=True)]

    critical_cards = []
    for row in critical[:10]:
        bucket = row.get("priority_bucket") or "P3"
        critical_cards.append(
            f"<article class=\"task {_priority_class(bucket)}\">"
            f"<div class=\"task-top\"><span class=\"badge\">{h(bucket)}</span><span>{h(row.get('owner') or '-')}</span></div>"
            f"<h3>{h(row.get('title') or row.get('code') or 'Task')}</h3>"
            f"<p>{h(row.get('first_action') or row.get('how_to_fix') or '')}</p>"
            f"<p class=\"muted\">Siteler: {h(row.get('sites') or '-')} · Efor: {h(row.get('effort') or '-')} · Etki: {h(row.get('impact') or '-')}</p>"
            f"</article>"
        )

    return f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{h(name)} — SEO Audit Report Pack</title>
<style>
:root{{--bg:#f6f7fb;--card:#fff;--text:#172033;--muted:#667085;--line:#d8dee9;--good:#057a55;--warn:#b45309;--bad:#b42318;--notice:#344054}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--text);font:14px/1.55 system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}}
header{{background:#101828;color:#fff;padding:32px 40px}} header h1{{margin:0 0 8px;font-size:30px;line-height:1.15}} header p{{margin:0;color:#d0d5dd}}
main{{max-width:1180px;margin:0 auto;padding:28px 20px 56px}} section{{margin:0 0 28px}} h2{{margin:0 0 12px;font-size:22px}} h3{{margin:0 0 8px;font-size:16px}} .grid{{display:grid;gap:16px;grid-template-columns:repeat(auto-fit,minmax(210px,1fr))}}
.card,.task{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;box-shadow:0 1px 2px rgba(16,24,40,.04)}}
.metric{{font-size:28px;font-weight:800;margin-top:4px}} .muted{{color:var(--muted)}} .good{{color:var(--good)}} .warn{{color:var(--warn)}} .bad{{color:var(--bad)}}
.summary-list{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px 22px}} .summary-list li{{margin:6px 0}}
.table-wrap{{overflow:auto;border:1px solid var(--line);border-radius:14px;background:#fff}} table{{width:100%;border-collapse:collapse;min-width:760px}} th,td{{padding:10px 12px;border-bottom:1px solid #eef1f5;text-align:left;vertical-align:top}} th{{background:#f2f4f7;font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:#475467}} tr:last-child td{{border-bottom:0}}
.task-top{{display:flex;justify-content:space-between;gap:10px;color:var(--muted);font-size:12px;margin-bottom:8px}} .badge{{display:inline-block;padding:2px 8px;border-radius:999px;background:#eef2ff;color:#3538cd;font-weight:700}} .task.p0{{border-left:6px solid var(--bad)}} .task.p1{{border-left:6px solid var(--warn)}} .task.p2{{border-left:6px solid #1570ef}} .task.p3{{border-left:6px solid #98a2b3}}
.footer{{font-size:12px;color:var(--muted);border-top:1px solid var(--line);padding-top:18px;margin-top:34px}}
@media print{{body{{background:#fff}} header{{background:#fff;color:#101828;border-bottom:2px solid #101828}} .card,.task,.table-wrap,.summary-list{{box-shadow:none}}}}
</style>
</head>
<body>
<header>
  <h1>{h(name)}</h1>
  <p>SEO Audit Report Pack · Oluşturma: {h(created)} · Pack ID: {h(pack.get('id') or '')}</p>
</header>
<main>
<section>
  <div class="grid">
    <div class="card"><h3>Audit Kaynağı</h3><div class="metric">{h(summary.get('snapshot_count', 0))}</div><div class="muted">job / site sonucu</div></div>
    <div class="card"><h3>Ortalama Health</h3><div class="metric {avg_class}">{h(avg if avg is not None else '-')}</div><div class="muted">tüm kaynakların ortalaması</div></div>
    <div class="card"><h3>Toplam URL</h3><div class="metric">{h(summary.get('total_crawl_urls', 0))}</div><div class="muted">crawl edilen URL</div></div>
    <div class="card"><h3>Error / Warning / Notice</h3><div class="metric bad">{h(summary.get('total_errors', 0))}/{h(summary.get('total_warnings', 0))}/{h(summary.get('total_notices', 0))}</div><div class="muted">birleşik risk dağılımı</div></div>
  </div>
</section>
<section>
  <h2>Yönetici Özeti</h2>
  <ul class="summary-list">{''.join(f'<li>{h(x)}</li>' for x in (pack.get('executive_summary') or []))}</ul>
</section>
<section>
  <h2>Kritik Yol</h2>
  <div class="grid">{''.join(critical_cards) if critical_cards else '<div class="card muted">Kritik yol kaydı yok.</div>'}</div>
</section>
<section>
  <h2>Site / Job Özeti</h2>
  {_table(sites, [('label','Site'),('health_score','Health'),('risk_level','Risk'),('crawl_url_count','URL'),('html_page_count','HTML'),('errors','Error'),('warnings','Warning'),('notices','Notice')])}
</section>
<section>
  <h2>En Etkili Issue Matrix</h2>
  {_table(issues, [('priority_bucket','Priority'),('code','Code'),('title','Title'),('severity','Severity'),('site_count','Sites'),('total_count','Count'),('owner','Owner')], 30)}
</section>
<section>
  <h2>Görev Dağılımı</h2>
  <div class="grid">
    <div class="card"><h3>Priority</h3>{_table(priority_rows, [('priority','Priority'),('count','Count')])}</div>
    <div class="card"><h3>Owner</h3>{_table(owner_rows, [('owner','Owner'),('count','Count')], 12)}</div>
    <div class="card"><h3>Category</h3>{_table(category_rows, [('category','Category'),('count','Count')], 12)}</div>
  </div>
</section>
<section>
  <h2>Geliştirici Görevleri</h2>
  {_table(dev, [('priority_bucket','Priority'),('title','Task'),('owner','Owner'),('effort','Effort'),('impact','Impact'),('sites','Sites')], 25)}
</section>
<section>
  <h2>İçerik Görevleri</h2>
  {_table(content, [('priority_bucket','Priority'),('title','Task'),('owner','Owner'),('effort','Effort'),('impact','Impact'),('sites','Sites')], 25)}
</section>
<section>
  <h2>Quick Wins</h2>
  {_table(quick, [('priority_bucket','Priority'),('title','Task'),('owner','Owner'),('effort','Effort'),('impact','Impact'),('sites','Sites')], 25)}
</section>
<section>
  <h2>En Riskli URL'ler</h2>
  {_table(weak, [('site','Site'),('url','URL'),('status_code','Status'),('risk_score','Risk'),('errors','Errors'),('warnings','Warnings'),('title','Title')], 30)}
</section>
<div class="footer">Bu HTML rapor Stage 16 Client Delivery Pack içinde statik çıktı olarak üretilmiştir. Tam veriler JSON ve CSV dosyalarında bulunur.</div>
</main>
</body>
</html>"""


def build_bundle_readme(pack: dict[str, Any]) -> str:
    summary = pack.get("summary") or {}
    return f"""# SEO Audit Client Delivery Pack

Paket adı: {pack.get('name') or pack.get('id')}
Oluşturma: {pack.get('created_at')}
Pack ID: {pack.get('id')}

## İçerik

- `reports/executive-report.html`: Tarayıcıda açılabilir yönetici raporu.
- `reports/executive-report.md`: Markdown yönetici raporu.
- `data/report-pack.json`: Tam yapılandırılmış paket verisi.
- `csv/*.csv`: Site özeti, issue matrix, görev listeleri ve riskli URL listeleri.
- `manifest.json`: Paket içeriği ve üretim bilgisi.

## Özet

- Kaynak audit/job sayısı: {summary.get('snapshot_count', 0)}
- Ortalama health score: {summary.get('avg_health_score', '-')}
- Toplam URL: {summary.get('total_crawl_urls', 0)}
- Error / Warning / Notice: {summary.get('total_errors', 0)} / {summary.get('total_warnings', 0)} / {summary.get('total_notices', 0)}

## Kullanım

1. Önce `reports/executive-report.html` dosyasını açın.
2. Teknik ekip için `csv/04-developer-tasks.csv` dosyasını kullanın.
3. İçerik ekibi için `csv/05-content-tasks.csv` dosyasını kullanın.
4. Sprint başlangıcı için `csv/03-critical-path.csv` ve `csv/06-quick-wins.csv` dosyalarını önceliklendirin.
""".strip() + "\n"


def bundle_manifest(pack: dict[str, Any]) -> dict[str, Any]:
    return {
        "bundle_type": "seo-audit-client-delivery-pack",
        "stage": "16",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "pack_id": pack.get("id"),
        "pack_name": pack.get("name"),
        "pack_created_at": pack.get("created_at"),
        "summary": pack.get("summary") or {},
        "files": [
            "README.md",
            "manifest.json",
            "reports/executive-report.html",
            "reports/executive-report.md",
            "data/report-pack.json",
            *[f"csv/{filename}" for _kind, filename, _desc in CSV_KINDS],
        ],
        "csv_kinds": [{"kind": kind, "filename": filename, "description": desc} for kind, filename, desc in CSV_KINDS],
    }


def build_client_delivery_bundle(pack: dict[str, Any]) -> bytes:
    buffer = io.BytesIO()
    markdown = pack.get("markdown") or build_markdown(pack)
    html_report = build_client_html_report(pack)
    manifest = bundle_manifest(pack)
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("README.md", build_bundle_readme(pack))
        zf.writestr("manifest.json", json.dumps(manifest, ensure_ascii=False, indent=2))
        zf.writestr("reports/executive-report.html", html_report)
        zf.writestr("reports/executive-report.md", markdown)
        zf.writestr("data/report-pack.json", json.dumps(pack, ensure_ascii=False, indent=2))
        for kind, filename, _desc in CSV_KINDS:
            zf.writestr(f"csv/{filename}", csv_text(rows_for_kind(pack, kind)))
    return buffer.getvalue()


if __name__ == "__main__":
    sample = {
        "id": "pack-demo",
        "name": "Demo Pack",
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "summary": {"snapshot_count": 1, "avg_health_score": 82, "total_crawl_urls": 12, "total_errors": 1, "total_warnings": 2, "total_notices": 3},
        "executive_summary": ["Demo executive summary."],
        "site_summaries": [],
        "issue_matrix": [],
        "weakest_pages": [],
        "task_packs": {"critical_path": [], "developer_tasks": [], "content_tasks": [], "quick_wins": [], "prioritized_tasks": []},
    }
    data = build_client_delivery_bundle(sample)
    assert data.startswith(b"PK")
    print(len(data))
