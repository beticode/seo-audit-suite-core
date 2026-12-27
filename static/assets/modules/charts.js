// SEO Audit Suite 1.3.3 · Grafikler — lazy route module.
// Every chart is inline SVG or class-sized HTML: no external library, no network
// call, no inline style attribute (CSP: style-src 'self', script-src 'self').
export const moduleId = 'charts';
export const routes = ['charts'];
export const CHART_SUBTABS = [['overview','Genel bakış'],['findings','Bulgular'],['pages','Sayfalar'],['performance','Performans'],['trend','Trend'],['trust','Güven & Teknik']];

let cssPromise = null;
function ensureCss(){
  if(cssPromise) return cssPromise;
  cssPromise = new Promise(resolve => {
    if(document.getElementById('chartsModuleCss')){ resolve(true); return; }
    const link = document.createElement('link');
    link.id = 'chartsModuleCss';
    link.rel = 'stylesheet';
    link.href = '/static/assets/modules/charts.css';
    link.onload = () => resolve(true);
    link.onerror = () => resolve(false);
    document.head.appendChild(link);
    setTimeout(() => resolve(true), 1500);
  });
  return cssPromise;
}

export function activate(ctx = {}){
  const bag = window.__seoAuditLazyModules = window.__seoAuditLazyModules || {};
  bag.charts = {loaded:true, routes, activatedAt:new Date().toISOString(), lastPage:ctx.page || ''};
  ensureCss();
  return bag.charts;
}

/* ---------- small utilities ---------- */
const E = v => String(v ?? '').replace(/[&<>"']/g, s => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));
const num = v => { const n = Number(v); return Number.isFinite(n) ? n : null; };
const n0 = v => num(v) ?? 0;
const clamp = (v, a = 0, b = 100) => Math.max(a, Math.min(b, v));
const cw = p => `cw-${Math.round(clamp(p))}`;
const chh = p => `ch-${Math.round(clamp(p))}`;
const cl = p => `cl-${Math.round(clamp(p))}`;
const pct = (a, b) => b ? Math.round(a * 100 / b) : 0;
const fmt = v => { const n = num(v); return n === null ? '–' : n.toLocaleString('tr-TR'); };
const sum = arr => arr.reduce((a, b) => a + n0(b), 0);
const truthy = v => v === true || v === 1 || v === 'true' || v === 'True' || v === 'yes' || v === 'Yes';
const list = v => Array.isArray(v) ? v.map(x => String(x || '').trim()).filter(Boolean) : String(v || '').split(/[|,;\n]+/).map(x => x.trim()).filter(Boolean);
const tone = status => ({good:'good', pass:'good', warning:'warn', warn:'warn', manual_review:'info', error:'bad', critical:'bad', fail:'bad', notice:'muted', information:'muted', measurement:'brand', disabled:'muted', skipped:'muted', not_available:'warn', unknown:'muted'})[status] || 'muted';
const scoreTone = s => s === null ? 'muted' : s >= 80 ? 'good' : s >= 60 ? 'warn' : 'bad';
function quantile(sorted, q){ if(!sorted.length) return null; const pos = (sorted.length - 1) * q; const lo = Math.floor(pos), hi = Math.ceil(pos); return Math.round(sorted[lo] + (sorted[hi] - sorted[lo]) * (pos - lo)); }
function shortUrl(u){ try{ const x = new URL(String(u)); return (x.pathname + x.search) || '/'; }catch(_e){ return String(u || ''); } }
function dateLabel(v){ const s = String(v || ''); const m = s.match(/^(\d{4})-(\d{2})-(\d{2})T?(\d{2})?:?(\d{2})?/); return m ? `${m[3]}.${m[2]}${m[4] ? ' ' + m[4] + ':' + m[5] : ''}` : s.slice(0, 10); }

const SEC_TR = {"General": "Genel", "Links": "Linkler", "Status Codes": "Durum kodları", "Accessibility": "Erişilebilirlik", "Discovery": "Keşif", "Content": "İçerik", "Privacy / Trust": "Gizlilik / güven", "Privacy": "Gizlilik", "Trust": "Güven", "Architecture": "Mimari", "Semantic": "Semantik", "Security": "Güvenlik", "Caching": "Önbellek", "Server": "Sunucu", "International": "Uluslararası", "Image SEO": "Görsel SEO", "Indexing": "İndeksleme", "Freshness": "Güncellik", "Structured Data": "Yapılandırılmış veri", "Redirects": "Yönlendirmeler", "Crawler": "Tarayıcı", "Access": "Erişim", "Pagespeed": "Performans", "Performance": "Performans", "Metrics": "Metrikler", "Integrations": "Entegrasyonlar", "Analytics": "Analitik", "Rendered HTML": "Render edilmiş HTML", "Authority / SERP": "Otorite / SERP", "Backlinks": "Backlink", "Rank Tracking": "Sıralama takibi", "Security / Privacy": "Güvenlik / gizlilik", "AI Trust Audit": "Yapay zekâ güven denetimi", "Other": "Diğer", "Diğer": "Diğer"};
function secLabel(s){ const t=String(s??''); return SEC_TR[t] || t; }
function secPath(s){ const t=String(s??''); return SEC_TR[t] || t.split(' / ').map(x=>SEC_TR[x]||x).join(' / '); }

/* ---------- UI kit ---------- */
function badge(text, t = 'brand'){ return `<span class="chx-badge ${t === 'brand' ? '' : t}">${E(text)}</span>`; }
function card(title, sub, body, opts = {}){
  return `<section class="chx-card ${opts.span2 ? 'span2' : ''}"${opts.id ? ` id="${E(opts.id)}"` : ''}><div class="chx-head"><div><h3>${E(title)}</h3>${sub ? `<p>${E(sub)}</p>` : ''}</div>${opts.badge || ''}</div>${body}</section>`;
}
function grid(cls, items){ return `<div class="chx-grid ${cls}">${items.join('')}</div>`; }
function empty(title, text){ return `<div class="chx-empty"><b>${E(title)}</b>${E(text)}</div>`; }
function locked(text){ return `<div class="chx-empty"><span class="chx-lock">Professional · Enterprise</span><b>Bu sürümde ölçülmüyor</b>${E(text)}</div>`; }
function note(html){ return `<div class="chx-note">${html}</div>`; }
function callout(html, t = ''){ return `<div class="chx-callout ${t}"><span>${html}</span></div>`; }
function legend(items){ return `<div class="chx-legend">${items.map(([label, t]) => `<span><i class="b-${t}"></i>${E(label)}</span>`).join('')}</div>`; }

function ring(score, size = 84, caption = '', stroke = 9){
  const s = num(score); const r = (size - stroke) / 2; const c = 2 * Math.PI * r; const v = s === null ? 0 : clamp(s);
  const t = scoreTone(s);
  return `<svg class="chx-ring" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" role="img" aria-label="${E(caption || 'Skor')}: ${s === null ? 'yok' : s}"><title>${E(caption || 'Skor')}: ${s === null ? 'ölçülmedi' : s + '/100'}</title><circle class="trk" cx="${size / 2}" cy="${size / 2}" r="${r}" stroke-width="${stroke}"/>${s === null || v <= 0 ? '' : `<circle class="val s-${t}" cx="${size / 2}" cy="${size / 2}" r="${r}" stroke-width="${stroke}" stroke-dasharray="${(c * v / 100).toFixed(2)} ${c.toFixed(2)}"/>`}<text class="num" x="50%" y="${caption && size >= 80 ? '47%' : '50%'}" text-anchor="middle" dominant-baseline="central" font-size="${Math.round(size * .27)}">${s === null ? '–' : s}</text>${caption && size >= 80 ? `<text class="cap" x="50%" y="66%" text-anchor="middle">${E(caption)}</text>` : ''}</svg>`;
}
function kpi(label, value, sub = '', t = '', visual = ''){
  return `<div class="chx-kpi">${visual}<div><div class="l">${E(label)}</div><div class="v ${t}">${E(value)}</div>${sub ? `<div class="s">${E(sub)}</div>` : ''}</div></div>`;
}
function donut(segments, size = 128, center = '', centerSub = ''){
  const total = sum(segments.map(s => s.value)); const r = size / 2 - 12; const c = 2 * Math.PI * r; let off = 0;
  const arcs = total ? segments.filter(s => s.value > 0).map(s => { const len = c * s.value / total; const a = `<circle class="seg s-${s.tone}" cx="${size / 2}" cy="${size / 2}" r="${r}" stroke-width="18" stroke-dasharray="${len.toFixed(2)} ${(c - len).toFixed(2)}" stroke-dashoffset="${(-off).toFixed(2)}" fill="none"><title>${E(s.label)}: ${fmt(s.value)} (%${pct(s.value, total)})</title></circle>`; off += len; return a; }).join('') : '';
  const svg = `<svg class="chx-ring" width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" role="img" aria-label="Dağılım"><circle class="trk" cx="${size / 2}" cy="${size / 2}" r="${r}" stroke-width="18"/>${arcs}<text class="num" x="50%" y="${centerSub ? '45%' : '50%'}" text-anchor="middle" dominant-baseline="central" font-size="22">${E(center === '' ? fmt(total) : center)}</text>${centerSub ? `<text class="cap" x="50%" y="62%" text-anchor="middle">${E(centerSub)}</text>` : ''}</svg>`;
  const rows = segments.map(s => `<div><i class="b-${s.tone}"></i><span>${E(s.label)}</span><b>${fmt(s.value)}</b></div>`).join('');
  return `<div class="chx-donutwrap">${svg}<div class="chx-legrows">${rows}</div></div>`;
}
function hbars(rows, opts = {}){
  const max = opts.max || Math.max(1, ...rows.map(r => n0(r.value)));
  if(!rows.length) return empty(opts.emptyTitle || 'Veri yok', opts.emptyText || 'Bu tarama bu grafik için veri üretmedi.');
  return `<div class="chx-bars">${rows.map(r => {
    const attrs = r.issue ? ` data-chx-issue="${E(r.issue)}" role="button" tabindex="0"` : '';
    return `<div class="chx-bar ${opts.wide ? 'wide' : ''} ${r.issue ? 'click' : ''} ${r.active ? 'active' : ''}"${attrs} title="${E(r.tip || (r.label + ': ' + fmt(r.value)))}"><span class="lb">${E(r.label)}</span><span class="tr"><span class="fl b-${r.tone || 'brand'} ${cw(n0(r.value) * 100 / max)}"></span></span><span class="vl">${E(r.display ?? fmt(r.value))}</span></div>`;
  }).join('')}</div>`;
}
function stackRows(rows, keys){
  return rows.map(r => {
    const total = sum(keys.map(([k]) => r[k]));
    const segs = keys.map(([k, label, t]) => n0(r[k]) ? `<span class="b-${t} ${cw(n0(r[k]) * 100 / Math.max(1, total))}" title="${E(label)}: ${fmt(r[k])}"></span>` : '').join('');
    return `<div class="chx-stackrow"><span class="lb" title="${E(r.label)}">${E(r.label)}</span><span class="chx-stack">${segs}</span><span class="vl">${E(r.display ?? fmt(total))}</span></div>`;
  }).join('') + legend(keys.map(([, label, t]) => [label, t]));
}
function vbars(cols, opts = {}){
  const max = Math.max(1, ...cols.map(c => n0(c.value)));
  if(!cols.length || !sum(cols.map(c => c.value))) return empty(opts.emptyTitle || 'Veri yok', opts.emptyText || 'Bu tarama bu grafik için veri üretmedi.');
  return `<div class="chx-vbars">${cols.map(c => `<div class="chx-vcol ${c.band ? 'band' : ''}" title="${E(c.label)}: ${fmt(c.value)}"><span class="vv">${fmt(c.value)}</span><span class="vb b-${c.tone || 'brand'} ${chh(n0(c.value) * 88 / max)}"></span></div>`).join('')}</div><div class="chx-vlabels">${cols.map(c => `<span title="${E(c.label)}">${E(c.label)}</span>`).join('')}</div>`;
}
function vstack(cols, keys){
  const max = Math.max(1, ...cols.map(c => sum(keys.map(([k]) => c[k]))));
  return `<div class="chx-vbars">${cols.map(c => { const total = sum(keys.map(([k]) => c[k])); return `<div class="chx-vcol" title="${E(c.label)} · ${keys.map(([k, l]) => `${l}: ${fmt(c[k])}`).join(' · ')}"><span class="vv">${fmt(total)}</span>${keys.slice().reverse().map(([k, , t]) => n0(c[k]) ? `<span class="vb b-${t} ${chh(n0(c[k]) * 88 / max)}"></span>` : '').join('')}</div>`; }).join('')}</div><div class="chx-vlabels">${cols.map(c => `<span>${E(c.label)}</span>`).join('')}</div>${legend(keys.map(([, l, t]) => [l, t]))}`;
}
function lineChart(points, opts = {}){
  if(points.length < 2) return empty('Trend için en az iki tarama gerekiyor', 'Aynı siteyi yeniden taradığınızda bu grafik dolacak.');
  const W = 640, H = opts.h || 210, L = 34, R = 14, T = 18, B = 26, PAD = 22;
  const lo = opts.min ?? 0, hi = opts.max ?? 100;
  const x = i => L + PAD + (W - L - R - 2 * PAD) * (points.length === 1 ? .5 : i / (points.length - 1));
  const y = v => T + (H - T - B) * (1 - (clamp(v, lo, hi) - lo) / ((hi - lo) || 1));
  const grid = [0, .25, .5, .75, 1].map(f => { const v = Math.round(lo + (hi - lo) * f); return `<line class="gl" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/><text class="tx" x="${L - 6}" y="${y(v) + 3}" text-anchor="end">${v}</text>`; }).join('');
  const thr = (opts.thresholds || []).map(([v, t]) => `<line class="thr s-${t}" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/>`).join('');
  const d = points.map((p, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(p.value).toFixed(1)}`).join('');
  const area = `${d}L${x(points.length - 1).toFixed(1)},${y(lo)}L${x(0).toFixed(1)},${y(lo)}Z`;
  const dots = points.map((p, i) => `<circle class="dt" cx="${x(i).toFixed(1)}" cy="${y(p.value).toFixed(1)}" r="4"><title>${E(p.label)}: ${fmt(p.value)}</title></circle><text class="tx b" x="${x(i).toFixed(1)}" y="${(y(p.value) - 9).toFixed(1)}" text-anchor="middle">${fmt(p.value)}</text><text class="tx" x="${x(i).toFixed(1)}" y="${H - 8}" text-anchor="middle">${E(p.label)}</text>`).join('');
  return `<svg class="chx-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${E(opts.aria || 'Trend')}">${grid}${thr}<path class="ar" d="${area}"/><path class="ln" d="${d}"/>${dots}</svg>`;
}
function spark(values, t = 'brand'){
  if(values.length < 2) return '<svg class="chx-spark" viewBox="0 0 100 30"></svg>';
  const lo = Math.min(...values), hi = Math.max(...values), span = (hi - lo) || 1;
  const pts = values.map((v, i) => `${(i * 100 / (values.length - 1)).toFixed(1)},${(26 - (v - lo) * 22 / span).toFixed(1)}`).join(' ');
  return `<svg class="chx-spark" viewBox="0 0 100 30" preserveAspectRatio="none"><polyline class="ln s-${t}" fill="none" points="${pts}" vector-effect="non-scaling-stroke"/></svg>`;
}
function scatter(pts, opts){
  if(!pts.length) return empty('Veri yok', 'Ölçülen sayfa bulunamadı.');
  const W = 860, H = 300, L = 46, R = 14, T = 16, B = 32;
  const xmax = Math.max(1, ...pts.map(p => p.x)) * 1.08, ymax = Math.max(opts.yMin || 1, ...pts.map(p => p.y)) * 1.08;
  const X = v => L + (W - L - R) * v / xmax, Y = v => T + (H - T - B) * (1 - v / ymax);
  const ticks = f => [0, .25, .5, .75, 1].map(k => f * k);
  const g = ticks(ymax).map(v => `<line class="gl" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/><text class="tx" x="${L - 6}" y="${Y(v) + 3}" text-anchor="end">${Math.round(v)}</text>`).join('') + ticks(xmax).map(v => `<text class="tx" x="${X(v)}" y="${H - 12}" text-anchor="middle">${v < 10 ? v.toFixed(1) : Math.round(v)}</text>`).join('');
  const thr = (opts.thresholds || []).filter(([v]) => v < ymax).map(([v, t]) => `<line class="thr s-${t}" x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}"/>`).join('');
  const dots = pts.map(p => `<circle class="pt f-${p.tone}" cx="${X(p.x).toFixed(1)}" cy="${Y(p.y).toFixed(1)}" r="5"><title>${E(p.label)} · ${E(opts.xLabel)}: ${fmt(p.x)} · ${E(opts.yLabel)}: ${fmt(p.y)}</title></circle>`).join('');
  return `<svg class="chx-svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${E(opts.yLabel)} / ${E(opts.xLabel)}">${g}${thr}<line class="ax" x1="${L}" x2="${W - R}" y1="${Y(0)}" y2="${Y(0)}"/>${dots}<text class="tx" x="${W - R}" y="${H - 1}" text-anchor="end">${E(opts.xLabel)}</text><text class="tx" x="${L}" y="${T - 2}">${E(opts.yLabel)}</text></svg>`;
}
function diverging(rows){
  if(!rows.length) return empty('Değişim yok', 'Önceki taramayla karşılaştırılacak fark bulunamadı.');
  const max = Math.max(1, ...rows.map(r => Math.abs(r.delta)));
  return `<div class="chx-bars">${rows.map(r => { const w = Math.abs(r.delta) * 50 / max; const left = r.delta < 0; return `<div class="chx-bar wide" title="${E(r.label)}: ${fmt(r.previous)} → ${fmt(r.current)}"><span class="lb">${E(r.label)}</span><span class="tr"><svg class="chx-svg" viewBox="0 0 100 10" preserveAspectRatio="none"><line class="ax" x1="50" x2="50" y1="0" y2="10"/><rect class="${left ? 'f-good' : 'f-bad'}" x="${left ? 50 - w : 50}" y="1" width="${Math.max(.6, w)}" height="8"/></svg></span><span class="vl ${left ? 'chx-down' : 'chx-up'}">${r.delta > 0 ? '+' : ''}${fmt(r.delta)}</span></div>`; }).join('')}</div>${legend([['Azalan sorun (iyileşme)', 'good'], ['Artan sorun', 'bad']])}`;
}
function table(cols, rows, opts = {}){
  if(!rows.length) return empty(opts.emptyTitle || 'Kayıt yok', opts.emptyText || '');
  return `<div class="${opts.scroll === false ? '' : 'chx-scroll'}"><table class="chx-table"><thead><tr>${cols.map(c => `<th>${E(c)}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((v, i) => `<td${opts.num && opts.num.includes(i) ? ' class="n"' : ''}>${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}
function bucketize(values, edges, labels){
  const counts = labels.map(() => 0);
  for(const v of values){ let i = edges.findIndex(e => v < e); if(i === -1) i = labels.length - 1; counts[i] += 1; }
  return counts;
}

/* ---------- data model ---------- */
function model(ctx){
  const d = ctx.state.data || {}; const h = ctx.helpers || {};
  const pages = Array.isArray(d.pages) ? d.pages : [];
  const html = pages.filter(p => n0(p.status_code) >= 200 && n0(p.status_code) < 300);
  const groups = Array.isArray(d.issue_groups) ? d.issue_groups : [];
  const rtype = g => (h.groupResultType ? h.groupResultType(g) : (g.result_type || g.severity)) || 'information';
  const report = d.report || {}; const general = d.general || {};
  const registry = Array.isArray(ctx.registry) ? ctx.registry : [];
  const titleOf = code => (groups.find(g => g.code === code) || registry.find(r => r.code === code) || {}).title || code;
  return {d, h, pages, html, groups, rtype, report, general, registry, titleOf, edition:ctx.edition || document.body.dataset.edition || 'core', embedded:!!ctx.embedded};
}
const RT = [['critical','Kritik','bad'],['warning','Uyarı','warn'],['manual_review','Manuel inceleme','info'],['information','Bilgi','muted'],['measurement','Ölçüm','brand']];
const FAMILY_LABELS = {technical_seo:'SEO ve İndeksleme', content_quality:'İçerik Kalitesi', accessibility:'Erişilebilirlik', security_privacy:'Güvenlik ve Gizlilik', on_page_seo:'On-Page SEO'};

function rule(m, name, value, page){ const f = m.h[name]; try{ return f ? f(value, page) : {status:'unknown'}; }catch(_e){ return {status:'unknown'}; } }

function intro(m, title, text){
  if(m.embedded) return '';
  const g = m.general; const when = m.d.finished_at || '';
  return `<div class="chx-intro"><div>${title ? `<h2>${E(title)}</h2>` : ''}${text ? `<p>${E(text)}</p>` : ''}</div><div class="chx-meta"><span class="chx-chip"><i></i>${E(m.d.domain || g.final_url || 'Site')}</span><span class="chx-chip">${fmt(m.pages.length)} URL</span>${when ? `<span class="chx-chip">${E(dateLabel(when))}</span>` : ''}</div></div>`;
}

function runsOf(m){
  const runs = (Array.isArray(m.report.history_recent_runs) ? m.report.history_recent_runs : []).slice().reverse();
  const fin = String(m.d.finished_at || '');
  // history_recent_runs is read before the current snapshot is saved, so add the current run.
  if(fin && !runs.some(x => String(x.finished_at || '') === fin)) runs.push({finished_at:fin, health_score:m.report.health_score, errors:m.report.errors, warnings:m.report.warnings, notices:m.report.notices, crawl_url_count:m.general.crawl_url_count ?? m.pages.length, html_page_count:m.general.html_page_count, image_count:m.general.image_count});
  return runs;
}

function issueCounts(m){
  const out = {critical:0, warning:0, manual_review:0, information:0, measurement:0};
  for(const g of m.groups){ const t = m.rtype(g); out[t] = (out[t] || 0) + 1; }
  return out;
}
function indexableCount(m){ return m.pages.filter(p => rule(m, 'indexabilityMeta', p).status === 'good').length; }

function psiBlock(m, compact){
  const g = m.general; const metrics = Array.isArray(m.d.pagespeed_metrics) ? m.d.pagespeed_metrics : [];
  const scores = [['Performans', g.psi_performance_score], ['Erişilebilirlik', g.psi_accessibility_score], ['En iyi uygulamalar', g.psi_best_practices_score], ['SEO', g.psi_seo_score]].filter(([, v]) => num(v) !== null && n0(v) > 0);
  const remote = metrics.filter(x => String(x.source || '').toLowerCase() !== 'local');
  if(!scores.length && !remote.length){
    if(m.edition === 'core') return locked('PageSpeed Insights ve CrUX (LCP, INP, CLS) Core sürümünde kapalı. Yerel yanıt süresi ölçümleri Performans sekmesinde.');
    return empty('PageSpeed verisi yok', 'Ayarlar › Entegrasyonlar bölümünde PageSpeed anahtarı girip yeniden tarayın.');
  }
  const rings = scores.length ? `<div class="chx-ringcards">${scores.map(([l, v]) => `<div class="chx-ringcard">${ring(Math.round(n0(v) <= 1 ? n0(v) * 100 : n0(v)), 52)}<div><b>${E(l)}</b><small>${E(g.psi_strategy === 'desktop' ? 'Masaüstü' : 'Mobil')}</small></div></div>`).join('')}</div>` : '';
  if(compact) return rings || hbars(remote.slice(0, 6).map(x => ({label:x.name, value:1, display:x.value, tone:tone(x.status)})), {max:1});
  const rows = remote.map(x => [`<span title="${E(x.detail || '')}">${E(x.name)}</span>`, `<b>${E(x.value)}</b>`, badge(x.status === 'good' ? 'İyi' : x.status === 'warning' ? 'Geliştirilmeli' : x.status === 'error' ? 'Zayıf' : (x.status || '–'), tone(x.status)), E(x.source || '')]);
  return rings + (rows.length ? `<div class="chx-note">Ölçülen URL: <b>${E(shortUrl(g.final_url))}</b></div>` + table(['Metrik', 'Değer', 'Durum', 'Kaynak'], rows) : '');
}

/* ---------- pages ---------- */
function overview(m){
  const c = issueCounts(m); const r = m.report; const health = num(r.health_score);
  const idx = indexableCount(m);
  const critURLs = sum(m.groups.filter(g => m.rtype(g) === 'critical').map(g => g.count));
  const kpis = grid('chx-g5', [
    kpi('Sağlık skoru', health ?? '–', r.publish_status ? `Karar: ${r.publish_status}` : 'Dört skorun ortalaması', scoreTone(health), ring(health, 58)),
    kpi('Taranan URL', fmt(m.pages.length), `${fmt(m.html.length)} sayfa 2xx döndü`),
    kpi('Kritik bulgu', fmt(c.critical), `${fmt(critURLs)} kayıt etkileniyor`, c.critical ? 'bad' : 'good'),
    kpi('Uyarı', fmt(c.warning), `${fmt(c.manual_review)} manuel inceleme`, c.warning ? 'warn' : 'good'),
    kpi('İndekslenebilir', `%${pct(idx, m.pages.length)}`, `${fmt(idx)} / ${fmt(m.pages.length)} URL`, scoreTone(pct(idx, m.pages.length)))
  ]);
  const sc = r.scorecards || {};
  const fams = ['technical_seo', 'content_quality', 'accessibility', 'security_privacy'].filter(k => sc[k]);
  const famRings = fams.length ? `<div class="chx-ringcards">${fams.map(k => `<div class="chx-ringcard">${ring(num(sc[k].score), 56)}<div><b>${E(sc[k].label || FAMILY_LABELS[k])}</b><small>${fmt(sc[k].critical)} kritik · ${fmt(sc[k].warning)} uyarı</small></div></div>`).join('')}</div>` : empty('Skor kartı yok', 'Bu rapor dört skor modelinden önce üretilmiş.');
  const sev = donut(RT.map(([k, l, t]) => ({label:l, value:c[k] || 0, tone:t})), 132, fmt(m.groups.length), 'bulgu grubu');
  const famStack = fams.length ? '<div class="chx-note">&nbsp;</div>' + stackRows(fams.map(k => ({label:sc[k].label || FAMILY_LABELS[k], critical:sc[k].critical, warning:sc[k].warning, manual:sc[k].manual_review, measurement:sc[k].measurement})), [['critical', 'Kritik', 'bad'], ['warning', 'Uyarı', 'warn'], ['manual', 'Manuel', 'info'], ['measurement', 'Ölçüm', 'brand']]) : empty('Veri yok', '');
  const hist = runsOf(m).filter(x => num(x.health_score) !== null);
  const trend = lineChart(hist.map(x => ({label:dateLabel(x.finished_at), value:n0(x.health_score)})), {thresholds:[[80, 'good'], [60, 'warn']], aria:'Sağlık skoru trendi'});
  const times = m.html.map(p => num(p.load_time_ms)).filter(v => v !== null);
  const tEdges = [200, 500, 800, 1200, 1800], tLabels = ['<200', '200–500', '500–800', '0.8–1.2 sn', '1.2–1.8 sn', '1.8 sn+'];
  const tCounts = bucketize(times, tEdges, tLabels); const tMid = [100, 350, 650, 1000, 1500, 2500];
  const status = {}; for(const p of m.pages){ const s = n0(p.status_code); const k = s ? `${Math.floor(s / 100)}xx` : 'Hata'; status[k] = (status[k] || 0) + 1; }
  const codes = {}; for(const p of m.pages){ const s = String(p.status_code || 'hata'); codes[s] = (codes[s] || 0) + 1; }
  const statusBars = hbars(Object.entries(codes).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({label:`HTTP ${k}`, value:v, tone:tone(rule(m, 'statusCodeRule', k).status)})));
  const depthCounts = [0, 1, 2, 3, 4, 5].map(dp => m.pages.filter(p => dp === 5 ? n0(p.depth) >= 5 : n0(p.depth) === dp).length);
  return intro(m, '', 'Son taramanın durumu, en önemli işler ve sitenin genel görünümü.') + kpis +
    grid('chx-g12', [card('En önemli 5 iş', 'Öncelik sırasına göre; tamamı Yapılacaklar sekmesinde.', topTasks(m, 5)), card('Bulgu türleri', 'Bulgu gruplarının sonuç türüne göre dağılımı.', sev)]) +
    grid('chx-g12', [card('Dört ana skor', 'Her aile kendi içinde puanlanır; çapraz ağırlık yok.', famRings + famStack), card('Sağlık skoru trendi', 'Aynı alan adının son taramaları.', trend)]) +
    grid('chx-g3', [card('Yanıt süresi', '2xx sayfaların sunucu yanıt süresi.', vbars(tLabels.map((l, i) => ({label:l, value:tCounts[i], tone:tone(rule(m, 'ttfbRule', tMid[i]).status)})))), card('HTTP durum kodları', `${Object.keys(status).map(k => `${k}: ${status[k]}`).join(' · ')}`, statusBars), card('Tıklama derinliği', 'Ana sayfadan kaç tıkla ulaşılıyor.', vbars(depthCounts.map((v, i) => ({label:i === 5 ? '5+' : String(i), value:v, tone:tone(rule(m, 'depthRule', i).status)}))))]) +
    grid('chx-g2', [card('PageSpeed ve Core Web Vitals', 'Google ölçümleri (LCP, INP, CLS ve Lighthouse skorları).', psiBlock(m, true), {badge:m.edition === 'core' ? badge('Pro / Ent', 'info') : '', span2:true})]);
}

function topIssues(m){
  return m.groups.filter(g => ['critical', 'warning', 'manual_review'].includes(m.rtype(g))).slice().sort((a, b) => n0(b.count) - n0(a.count) || (a.title || '').localeCompare(b.title || '', 'tr')).slice(0, 10);
}

function findings(m, ctx){
  const top = topIssues(m); const total = sum(top.map(g => g.count)); let cum = 0;
  const sel = m.groups.find(g => g.code === ctx.state.chartsIssue) || top[0];
  const pareto = hbars(top.map(g => { cum += n0(g.count); return {label:g.title || g.code, value:n0(g.count), tone:tone(m.rtype(g)), issue:g.code, active:sel && sel.code === g.code, display:fmt(g.count), tip:`${g.title} · ${fmt(g.count)} kayıt · birikimli %${pct(cum, total)} · ayrıntı için tıklayın`}; }), {wide:true, emptyTitle:'Sorun yok', emptyText:'Kritik, uyarı veya manuel inceleme türünde bulgu çıkmadı.'});
  const cumLine = top.length ? note(`İlk 3 sorun, ilk 10'daki kayıtların <b>%${pct(sum(top.slice(0, 3).map(g => g.count)), total)}</b>'ini oluşturuyor. Satıra tıklayınca ayrıntı aşağıda açılır.`) : '';
  let drill = '';
  if(sel){
    const cols = Array.isArray(sel.columns) && sel.columns.length ? sel.columns.slice(0, 5) : Object.keys((sel.rows || [])[0] || {}).slice(0, 5);
    const rows = (sel.rows || []).slice(0, 30).map(row => cols.map(c => { const v = row[c]; const s = typeof v === 'object' && v !== null ? (v.text ?? v.label ?? v.value ?? JSON.stringify(v)) : v; return c === 'URL' ? `<span title="${E(s)}">${E(shortUrl(s))}</span>` : E(s); }));
    drill = `<div class="chx-drill" id="chxDrill"><div class="chx-head"><div><h3>${E(sel.title || sel.code)}</h3><p>${badge(RT.find(x => x[0] === m.rtype(sel))?.[1] || m.rtype(sel), tone(m.rtype(sel)))} ${E(secPath(sel.section || ''))} · ${fmt(sel.count)} kayıt · ${E(FAMILY_LABELS[sel.score_family] || sel.score_family || '')}</p></div><div class="chx-actions"><button type="button" class="chx-btn primary" data-chx-csv="${E(sel.code)}">CSV indir</button></div></div>${sel.why_it_matters ? `<p><b>Neden önemli:</b> ${E(sel.why_it_matters)}</p>` : ''}${sel.how_to_fix ? `<p><b>Nasıl düzeltilir:</b> ${E(sel.how_to_fix)}</p>` : ''}${table(cols, rows, {emptyTitle:'Satır yok'})}${(sel.rows || []).length > 30 ? note(`İlk 30 satır gösteriliyor; tamamı (${fmt((sel.rows || []).length)}) CSV'de.`) : ''}</div>`;
  }
  const cs = m.report.category_scores || {};
  const catRings = Object.keys(cs).length ? `<div class="chx-ringcards">${Object.entries(cs).map(([k, v]) => `<div class="chx-ringcard">${ring(num(v), 52)}<div><b>${E(FAMILY_LABELS[k] || k)}</b><small>${m.report.scorecards?.[k] ? `${fmt(m.report.scorecards[k].issue_groups)} bulgu grubu` : 'Kategori skoru'}</small></div></div>`).join('')}</div>` : empty('Kategori skoru yok', '');
  const fam = {};
  for(const item of m.registry){
    const k = item.score_family || 'other'; fam[k] = fam[k] || {label:item.score_family_label || FAMILY_LABELS[k] || k, pass:0, fail:0, skipped:0, disabled:0, other:0, total:0};
    let st = 'other'; try{ st = m.h.controlStatusForItem ? m.h.controlStatusForItem(item).runStatus : 'other'; }catch(_e){}
    if(st === 'not_available' || st === 'unknown') st = 'other';
    fam[k][st] = (fam[k][st] || 0) + 1; fam[k].total += 1;
  }
  const ctrl = m.registry.length ? stackRows(Object.values(fam).map(f => ({...f, display:`${fmt(f.total)}`})), [['pass', 'Temiz geçti', 'good'], ['fail', 'Bulgu var', 'bad'], ['skipped', 'Atlandı', 'muted'], ['disabled', 'Kapalı', 'soft'], ['other', 'Ulaşılamadı', 'warn']]) : empty('Kontrol listesi yüklenemedi', 'Kontrol kayıt defteri arka uçtan alınamadı.');
  const bySec = {};
  for(const g of m.groups){ if(m.rtype(g) === 'measurement') continue; const s = g.section || 'Diğer'; bySec[s] = bySec[s] || {label:secPath(s), critical:0, warning:0, manual:0, info:0}; const t = m.rtype(g); bySec[s][t === 'critical' ? 'critical' : t === 'warning' ? 'warning' : t === 'manual_review' ? 'manual' : 'info'] += 1; }
  const secRows = Object.values(bySec).sort((a, b) => (b.critical * 100 + b.warning * 10 + b.manual) - (a.critical * 100 + a.warning * 10 + a.manual)).slice(0, 14);
  const cmp = m.report.history_compare || {};
  const delta = (cmp.changed_issue_counts || []).slice(0, 12).map(x => ({label:m.titleOf(x.code), delta:n0(x.delta), previous:x.previous, current:x.current}));
  return intro(m, 'Bulgular', 'Hangi sorunların en çok sayfayı etkilediği, kontrollerin durumu ve önceki taramaya göre değişim.') +
    grid('chx-g12', [card('En sık 10 sorun', 'Etkilenen kayıt sayısı. Satıra tıklayın.', pareto + cumLine), card('Kategori skorları', 'Skor ailesi ve on-page alt skoru.', catRings)]) +
    drill +
    grid('chx-g2', [card(`Kontrollerin durumu (${fmt(m.registry.length)})`, 'Bu sürümde tanımlı kontrollerin bu taramadaki sonucu.', ctrl), card('Bölümlere göre bulgular', 'Ölçümler hariç bulgu grubu sayısı.', secRows.length ? stackRows(secRows, [['critical', 'Kritik', 'bad'], ['warning', 'Uyarı', 'warn'], ['manual', 'Manuel', 'info'], ['info', 'Bilgi', 'muted']]) : empty('Bulgu yok', ''))]) +
    grid('chx-g2', [card('Önceki taramaya göre değişim', cmp.has_previous ? `Karşılaştırılan: ${dateLabel(cmp.previous_finished_at)}` : 'İlk tarama — karşılaştırma yok.', cmp.has_previous ? diverging(delta) : empty('Önceki tarama yok', 'Aynı siteyi yeniden taradığınızda değişimler burada görünür.'), {span2:true})]);
}

function pagesView(m, ctx){
  const P = m.pages, H = m.html; const idxOk = P.filter(p => rule(m, 'indexabilityMeta', p).status === 'good');
  const critCodes = m.groups.filter(g => m.rtype(g) === 'critical'); const critUrls = new Set(); const siteWide = [];
  critCodes.forEach(g => { const urls = new Set((g.rows || []).map(r => String(r.URL || '')).filter(Boolean)); if(H.length > 3 && urls.size >= H.length * .8){ siteWide.push(g.title || g.code); return; } urls.forEach(u => critUrls.add(u)); });
  const canonBad = new Set(); m.groups.filter(g => ['multiple_canonical', 'cross_canonical', 'canonical_target_non_200', 'canonical_target_noindex', 'canonical_cycle'].includes(g.code)).forEach(g => (g.rows || []).forEach(r => { if(r.URL) canonBad.add(String(r.URL)); }));
  const canonOk = idxOk.filter(p => !truthy(p.non_self_canonical) && !canonBad.has(String(p.final_url || p.url)) && !canonBad.has(String(p.url)));
  const clean = canonOk.filter(p => !critUrls.has(String(p.final_url || p.url)) && !critUrls.has(String(p.url)));
  const steps = [['Taranan URL', P.length], ['2xx yanıt', H.length], ['İndekslenebilir', idxOk.length], ['Canonical uyumlu', canonOk.length], ['Sayfa düzeyinde kritik bulgu yok', clean.length]];
  let worst = null; steps.forEach((s, i) => { if(i && (!worst || steps[i - 1][1] - s[1] > worst.loss)) worst = {i, loss:steps[i - 1][1] - s[1]}; });
  const funnel = `<div class="chx-funnel">${steps.map(([l, v], i) => { const loss = i ? steps[i - 1][1] - v : 0; return `<div class="chx-frow"><span>${E(l)}</span><span class="ft"><span class="fb ${i === steps.length - 1 ? 'b-good' : 'b-brand'} ${cw(Math.max(8, pct(v, P.length || 1)))}">${fmt(v)}</span></span><span class="fd ${worst && worst.i === i && loss ? 'loss' : ''}">${i ? (loss ? `−${fmt(loss)}` : '0 kayıp') : '%100'}</span></div>`; }).join('')}</div>` + (worst && worst.loss ? callout(`En büyük kayıp <b>${E(steps[worst.i - 1][0])} → ${E(steps[worst.i][0])}</b> adımında: ${fmt(worst.loss)} URL.`) : '') + (siteWide.length ? note(`Site geneli kritik bulgular bu hunide sayfa kaybı olarak sayılmadı: <b>${E(siteWide.join(', '))}</b>.`) : '');
  const tl = H.map(p => n0(p.title_length)); const tE = [1, 20, 30, 61, 71], tL = ['Yok', '1–19', '20–29', '30–60', '61–70', '71+'], tM = [0, 10, 25, 45, 65, 90];
  const tc = bucketize(tl, tE, tL);
  const ml = H.map(p => n0(p.meta_description_length)); const mE = [1, 70, 120, 161, 201], mL = ['Yok', '1–69', '70–119', '120–160', '161–200', '201+'], mM = [0, 40, 95, 140, 180, 250];
  const mc = bucketize(ml, mE, mL);
  const wc = H.map(p => n0(p.word_count_main)); const wE = [100, 300, 600, 1000, 2000], wL = ['<100', '100–299', '300–599', '600–999', '1000–1999', '2000+'];
  const wcc = bucketize(wc, wE, wL);
  const read = {}; H.forEach(p => { const k = String(p.readability_label || 'yok'); read[k] = (read[k] || 0) + 1; });
  const RL = {kolay:['Kolay', 'good'], orta:['Orta', 'warn'], zor:['Zor', 'bad'], cok_zor:['Çok zor', 'bad'], yetersiz_veri:['Yetersiz metin', 'muted'], yok:['Ölçülmedi', 'muted']};
  const readSegs = Object.entries(read).map(([k, v]) => ({label:(RL[k] || [k])[0], value:v, tone:(RL[k] || [k, 'brand'])[1]}));
  const inb = H.map(p => n0(p.inbound_internal_links)); const iE = [1, 2, 3, 6, 11], iL = ['0', '1', '2', '3–5', '6–10', '11+'];
  const ic = bucketize(inb, iE, iL);
  const orphans = H.filter(p => n0(p.inbound_internal_links) === 0 && n0(p.depth) > 0).slice(0, 10).map(p => [`<span title="${E(p.final_url || p.url)}">${E(shortUrl(p.final_url || p.url))}</span>`, fmt(p.depth), fmt(p.word_count_main)]);
  const checks = [
    ['Title', p => rule(m, 'titleLenRule', p.title_length, p).status],
    ['Meta', p => rule(m, 'metaLenRule', p.meta_description_length, p).status],
    ['H1', p => n0(p.h1_count) === 1 ? 'good' : n0(p.h1_count) === 0 ? 'error' : 'warning'],
    ['Alt', p => n0(p.image_count) === 0 ? 'na' : n0(p.images_missing_alt) === 0 ? 'good' : n0(p.images_missing_alt) >= n0(p.image_count) ? 'error' : 'warning'],
    ['Canonical', p => !String(p.canonical || '').trim() ? 'warning' : truthy(p.non_self_canonical) ? 'warning' : 'good'],
    ['Viewport', p => truthy(p.viewport_found) ? 'good' : 'error'],
    ['Schema', p => (n0(p.schema_jsonld_count) + n0(p.schema_microdata_count)) ? (n0(p.schema_required_missing_count) ? 'warning' : 'good') : 'na'],
    ['Gelen link', p => n0(p.inbound_internal_links) >= 3 ? 'good' : n0(p.inbound_internal_links) >= 1 ? 'warning' : 'error'],
    ['Hız', p => rule(m, 'ttfbRule', p.load_time_ms).status]
  ];
  const hc = s => s === 'good' ? 'h-good' : s === 'warning' ? 'h-warn' : s === 'error' || s === 'critical' ? 'h-bad' : 'h-na';
  const hl = s => s === 'good' ? '✓' : s === 'warning' ? '!' : s === 'error' || s === 'critical' ? '✕' : '–';
  const scored = H.map(p => { const st = checks.map(([, f]) => f(p)); return {p, st, bad:st.filter(s => s === 'error').length * 3 + st.filter(s => s === 'warning').length}; }).sort((a, b) => b.bad - a.bad).slice(0, 20);
  const heat = scored.length ? `<div class="chx-hscroll"><table class="chx-heat"><thead><tr><th class="u">Sayfa</th>${checks.map(([l]) => `<th title="${E(l)}">${E(l)}</th>`).join('')}</tr></thead><tbody>${scored.map(r => `<tr><td class="u" title="${E(r.p.final_url || r.p.url)}">${E(shortUrl(r.p.final_url || r.p.url))}</td>${r.st.map((s, i) => `<td class="${hc(s)}" title="${E(checks[i][0])}">${hl(s)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` + legend([['Sorun yok', 'good'], ['İyileştirilebilir', 'warn'], ['Sorunlu', 'bad'], ['Uygulanmaz', 'muted']]) : empty('Sayfa yok', '');
  const types = {}; H.forEach(p => list(p.schema_types).forEach(t => { types[t] = types[t] || {label:t, ok:0, missing:0}; if(n0(p.schema_required_missing_count)) types[t].missing += 1; else types[t].ok += 1; }));
  const noSchema = H.filter(p => !list(p.schema_types).length).length;
  const schemaRows = Object.values(types).sort((a, b) => (b.ok + b.missing) - (a.ok + a.missing));
  return intro(m, 'Sayfalar', 'Sayfa düzeyinde dağılımlar: indeksleme, başlık ve açıklama uzunlukları, içerik, iç linkler ve yapısal veri.') + pageExplorer(m, ctx) +
    grid('chx-g12', [card('İndeksleme hunisi', 'Taranan URL’den sorunsuz sayfaya kadar.', funnel), card('Okunabilirlik', 'Ana içerik metninin okunabilirlik etiketi.', readSegs.length ? donut(readSegs, 128, fmt(H.length), 'sayfa') : empty('Veri yok', ''))]) +
    grid('chx-g3', [
      card('Başlık (title) uzunluğu', 'Karakter sayısı; yeşil bant önerilen aralık.', vbars(tL.map((l, i) => { const s = rule(m, 'titleLenRule', tM[i]).status; return {label:l, value:tc[i], tone:tone(s), band:s === 'good'}; }))),
      card('Meta açıklama uzunluğu', 'Karakter sayısı; yeşil bant önerilen aralık.', vbars(mL.map((l, i) => { const s = rule(m, 'metaLenRule', mM[i]).status; return {label:l, value:mc[i], tone:tone(s), band:s === 'good'}; }))),
      card('İçerik uzunluğu', 'Ana içerik kelime sayısı (ölçüm; puanı düşürmez).', vbars(wL.map((l, i) => ({label:l, value:wcc[i], tone:i === 0 ? 'info' : 'brand'}))) + note(`<b>${fmt(H.filter(p => truthy(p.low_content_signal)).length)}</b> sayfa, türüne göre düşük kapsam sinyali taşıyor.`))
    ]) +
    grid('chx-g2', [card('Gelen iç link', 'Sayfaya site içinden gelen link sayısı.', vbars(iL.map((l, i) => ({label:l, value:ic[i], tone:i === 0 ? 'bad' : i < 3 ? 'warn' : 'good'})))), card('Yetim sayfalar', 'Hiç iç link almayan sayfalar (ana sayfa hariç).', table(['URL', 'Derinlik', 'Kelime'], orphans, {num:[1, 2], emptyTitle:'Yetim sayfa yok', emptyText:'Taranan her sayfa en az bir iç link alıyor.'}))]) +
    grid('chx-g2', [card('Sayfa × kontrol ısı haritası', 'En çok sorunu olan 20 sayfa.', heat, {span2:true})]) +
    grid('chx-g2', [card('Yapısal veri (schema) türleri', `${fmt(noSchema)} sayfada schema yok. Schema her sayfada zorunlu değildir.`, schemaRows.length ? hbars(schemaRows.map(r => ({label:r.label, value:r.ok + r.missing, tone:r.missing ? 'warn' : 'good', display:r.missing ? `${fmt(r.ok + r.missing)} · ${fmt(r.missing)} eksik` : fmt(r.ok + r.missing), tip:`${r.label}: ${r.ok + r.missing} sayfa, ${r.missing} sayfada zorunlu alan eksik`}))) + legend([['Zorunlu alanlar tam', 'good'], ['Zorunlu alan eksik', 'warn']]) : empty('Schema bulunamadı', 'Hiçbir sayfada JSON-LD veya microdata tespit edilmedi.')), card('Sayfa türleri', 'URL, DOM ve schema sinyallerinden sınıflandırma.', hbars(Object.entries(H.reduce((a, p) => { const k = String(p.page_type || 'generic'); a[k] = (a[k] || 0) + 1; return a; }, {})).sort((a, b) => b[1] - a[1]).map(([k, v]) => ({label:k.replaceAll('_', ' '), value:v}))))]);
}

function performance(m){
  const H = m.html; const times = H.map(p => num(p.load_time_ms)).filter(v => v !== null).sort((a, b) => a - b);
  const p50 = quantile(times, .5), p75 = quantile(times, .75), p95 = quantile(times, .95); const SCALE = 2700;
  const gauge = times.length ? `<div class="chx-pgauge">${[['p50', p50], ['p75', p75], ['p95', p95]].map(([l, v], i) => `<span class="chx-pmark ${i === 1 ? 'alt' : ''} ${cl(Math.min(v, SCALE) * 100 / SCALE)}"><b>${l} · ${fmt(v)} ms</b></span>`).join('')}</div><div class="chx-pscale"><span>0</span><span>800 ms · iyi sınırı</span><span>1800 ms · zayıf sınırı</span><span>2.7 sn+</span></div>` + note(`Sayfaların yarısı <b>${fmt(p50)} ms</b>, %95'i <b>${fmt(p95)} ms</b> altında yanıt veriyor.`) : empty('Ölçüm yok', '');
  const bins = [100, 200, 300, 400, 600, 800, 1200, 1800], bl = ['<100', '100–199', '200–299', '300–399', '400–599', '600–799', '0.8–1.2 sn', '1.2–1.8 sn', '1.8 sn+'], bm = [50, 150, 250, 350, 500, 700, 1000, 1500, 2500];
  const bc = bucketize(times, bins, bl);
  const pts = H.filter(p => num(p.load_time_ms) !== null).map(p => ({x:n0(p.html_size_kb), y:n0(p.load_time_ms), label:shortUrl(p.final_url || p.url), tone:tone(rule(m, 'ttfbRule', p.load_time_ms).status)}));
  const sz = H.map(p => n0(p.html_size_kb)); const sE = [25, 50, 75, 100], sL = ['<25 KB', '25–50', '50–75', '75–100', '100 KB+'], sM = [10, 40, 60, 90, 150];
  const szc = bucketize(sz, sE, sL);
  const hops = [0, 1, 2, 3].map(k => m.pages.filter(p => k === 3 ? n0(p.redirect_chain_hops) >= 3 : n0(p.redirect_chain_hops) === k).length);
  const cov = (label, f) => { const v = H.filter(f).length; return {label, value:pct(v, H.length), display:`%${pct(v, H.length)}`, tone:scoreTone(pct(v, H.length)), tip:`${label}: ${v}/${H.length} sayfa`}; };
  const cache = [cov('Cache-Control başlığı', p => String(p.cache_control || '').trim()), cov('Sıkıştırma (gzip/br)', p => truthy(p.compression_enabled)), cov('ETag', p => String(p.etag || '').trim()), cov('Last-Modified', p => String(p.last_modified || '').trim()), cov('HTTP/2+', p => /2|3/.test(String(p.http_version || '')))];
  const tp = {}; H.forEach(p => list(p.third_party_domains).forEach(dm => { tp[dm] = (tp[dm] || 0) + 1; }));
  const tpRows = Object.entries(tp).sort((a, b) => b[1] - a[1]).slice(0, 10).map(([k, v]) => ({label:k, value:v, display:`${v} sayfa`}));
  const imgs = sum(H.map(p => p.image_count));
  const imgRows = [['Alt metni eksik', 'images_missing_alt'], ['Boyut (width/height) eksik', 'images_missing_dimensions'], ['srcset yok', 'images_without_srcset'], ['loading="lazy" yok', '__nolazy']].map(([l, k]) => { const v = k === '__nolazy' ? Math.max(0, imgs - sum(H.map(p => p.lazy_images))) : sum(H.map(p => p[k])); return {label:l, value:v, display:`${fmt(v)} / ${fmt(imgs)}`, tone:v ? 'warn' : 'good'}; });
  const blocking = sum(H.map(p => p.blocking_script_count));
  return intro(m, 'Performans', 'Sunucu yanıt süresi, sayfa ağırlığı, yönlendirme, önbellek, görseller ve üçüncü taraf kaynaklar.') +
    grid('chx-g2', [card('Yanıt süresi yüzdelikleri', 'p50 / p75 / p95 — 2xx sayfalar.', gauge), card('Yanıt süresi histogramı', `${fmt(times.length)} ölçüm`, vbars(bl.map((l, i) => ({label:l, value:bc[i], tone:tone(rule(m, 'ttfbRule', bm[i]).status)}))))]) +
    grid('chx-g12', [card('Boyut × süre', 'Her nokta bir sayfa; kesikli çizgiler 800 ve 1800 ms.', scatter(pts, {xLabel:'HTML KB', yLabel:'ms', thresholds:[[800, 'warn'], [1800, 'bad']], yMin:400})), card('HTML boyutu', 'Sıkıştırılmamış HTML.', vbars(sL.map((l, i) => ({label:l, value:szc[i], tone:tone(rule(m, 'htmlKbRule', sM[i]).status)}))))]) +
    grid('chx-g3', [card('Yönlendirme zinciri', 'URL başına yönlendirme adımı.', vbars(['Doğrudan', '1 adım', '2 adım', '3+'].map((l, i) => ({label:l, value:hops[i], tone:i === 0 ? 'good' : i === 1 ? 'warn' : 'bad'})))), card('Önbellek ve aktarım', 'Başlığı taşıyan sayfa oranı.', hbars(cache, {max:100})), card('Görseller', `${fmt(imgs)} görsel · ${fmt(blocking)} render engelleyen script`, hbars(imgRows, {max:Math.max(1, imgs)}))]) +
    grid('chx-g2', [card('Üçüncü taraf alan adları', 'Script, stil ve font yüklenen dış alan adları.', hbars(tpRows, {emptyTitle:'Üçüncü taraf kaynak yok', emptyText:'Sayfalar yalnız kendi alan adından kaynak yüklüyor.'})), card('PageSpeed ve Core Web Vitals', 'Lighthouse skorları ve alan verisi.', psiBlock(m, false), {badge:m.edition === 'core' ? badge('Pro / Ent', 'info') : ''})]);
}

function trend(m){
  const runs = runsOf(m);
  const cmp = m.report.history_compare || {};
  const pts = runs.filter(x => num(x.health_score) !== null).map(x => ({label:dateLabel(x.finished_at), value:n0(x.health_score)}));
  const sev = runs.map(x => ({label:dateLabel(x.finished_at), errors:x.errors, warnings:x.warnings, notices:x.notices}));
  const sp = (label, key, t, invert) => { const vals = runs.map(x => n0(x[key])); const last = vals[vals.length - 1] ?? 0, prev = vals[vals.length - 2]; const dlt = prev === undefined ? null : last - prev; const good = dlt === null || dlt === 0 ? 'chx-flat' : (invert ? dlt < 0 : dlt > 0) ? 'chx-down' : 'chx-up'; return `<div class="chx-sparkcard"><div class="t"><span>${E(label)}</span><span class="${good}">${dlt === null ? '' : (dlt > 0 ? '+' : '') + fmt(dlt)}</span></div><div class="n">${fmt(last)}</div>${spark(vals, t)}</div>`; };
  const sparks = runs.length ? `<div class="chx-sparks">${sp('Sağlık skoru', 'health_score', 'brand', false)}${sp('Kritik', 'errors', 'bad', true)}${sp('Uyarı', 'warnings', 'warn', true)}${sp('Bilgi', 'notices', 'muted', true)}${sp('Taranan URL', 'crawl_url_count', 'info', false)}${sp('Görsel', 'image_count', 'muted', false)}</div>` : empty('Geçmiş yok', '');
  const sd = cmp.severity_delta || {};
  const k = cmp.has_previous ? grid('chx-g4', [
    kpi('Yeni sorun türü', fmt(cmp.new_issues), 'Önceki taramada yoktu', n0(cmp.new_issues) ? 'bad' : 'good'),
    kpi('Kapanan sorun türü', fmt(cmp.resolved_issues), 'Bu taramada görülmedi', n0(cmp.resolved_issues) ? 'good' : ''),
    kpi('Sağlık değişimi', num(cmp.previous_health_score) === null ? '–' : `${n0(m.report.health_score) - n0(cmp.previous_health_score) > 0 ? '+' : ''}${n0(m.report.health_score) - n0(cmp.previous_health_score)}`, `Önceki: ${fmt(cmp.previous_health_score)}`, n0(m.report.health_score) >= n0(cmp.previous_health_score) ? 'good' : 'bad'),
    kpi('Kritik / uyarı farkı', `${n0(sd.error) > 0 ? '+' : ''}${fmt(sd.error)} / ${n0(sd.warning) > 0 ? '+' : ''}${fmt(sd.warning)}`, 'Grup sayısı farkı', n0(sd.error) + n0(sd.warning) > 0 ? 'bad' : 'good')
  ]) : '';
  const changes = (cmp.changed_issue_counts || []).map(x => [E(m.titleOf(x.code)), fmt(x.previous), fmt(x.current), `<span class="${n0(x.delta) < 0 ? 'chx-down' : 'chx-up'}">${n0(x.delta) > 0 ? '▲ +' : '▼ '}${fmt(x.delta)}</span>`]);
  const codeList = (codes, t) => (codes || []).length ? `<div class="chx-bars">${codes.slice(0, 12).map(c => `<div>${badge(t === 'bad' ? 'Yeni' : 'Kapandı', t)} ${E(m.titleOf(c))}</div>`).join('')}</div>` : note(t === 'bad' ? 'Yeni sorun türü yok.' : 'Kapanan sorun türü yok.');
  return intro(m, 'Trend', 'Aynı alan adının son taramaları: skor, bulgu sayıları ve son iki tarama arasındaki fark.') + k +
    grid('chx-g12', [card('Sağlık skoru', `${fmt(runs.length)} tarama · kesikli çizgiler 80 ve 60.`, lineChart(pts, {thresholds:[[80, 'good'], [60, 'warn']], aria:'Sağlık skoru'})), card('Bulgu sayıları', 'Tarama başına kritik, uyarı ve bilgi grubu.', runs.length ? vstack(sev, [['errors', 'Kritik', 'bad'], ['warnings', 'Uyarı', 'warn'], ['notices', 'Bilgi', 'muted']]) : empty('Geçmiş yok', ''))]) +
    grid('chx-g2', [card('Göstergeler', 'Son taramaların küçük trend grafikleri; sağ üstte son farkı.', sparks, {span2:true})]) +
    grid('chx-g21', [card('Yeni ve kapanan', cmp.has_previous ? `Önceki: ${dateLabel(cmp.previous_finished_at)}` : '', cmp.has_previous ? codeList(cmp.new_issue_codes, 'bad') + '<div class="chx-note">&nbsp;</div>' + codeList(cmp.resolved_issue_codes, 'good') : empty('Önceki tarama yok', 'Karşılaştırma ikinci taramadan sonra başlar.')), card('Değişen bulgu sayıları', 'Önceki → şimdiki kayıt sayısı.', table(['Bulgu', 'Önceki', 'Şimdi', 'Fark'], changes, {num:[1, 2, 3], emptyTitle:'Değişim yok', emptyText:cmp.has_previous ? 'Bulgu sayıları aynı kaldı.' : 'İlk tarama.'}))]);
}

function trust(m){
  const H = m.html; const cov = (label, f, invert) => { const v = H.filter(f).length; const p = pct(v, H.length); return {label, value:p, display:`%${p}`, tone:scoreTone(invert ? 100 - p : p), tip:`${label}: ${v}/${H.length} sayfa`}; };
  const sec = [cov('HTTPS', p => truthy(p.is_https)), cov('HSTS', p => truthy(p.hsts_found)), cov('Content-Security-Policy', p => truthy(p.csp_found) || truthy(p.csp_meta_found)), cov('X-Content-Type-Options', p => truthy(p.x_content_type_options_found)), cov('X-Frame-Options', p => truthy(p.x_frame_options_found)), cov('Referrer-Policy', p => truthy(p.referrer_policy_found)), cov('Permissions-Policy', p => truthy(p.permissions_policy_found))];
  const mixed = H.filter(p => n0(p.mixed_content_count) > 0).length;
  const tech = [cov('Canonical etiketi', p => String(p.canonical || '').trim()), cov('Viewport', p => truthy(p.viewport_found)), cov('lang niteliği', p => String(p.lang_attr || '').trim()), cov('Charset', p => truthy(p.charset_found)), cov('Favicon', p => truthy(p.favicon_found)), cov('Open Graph', p => truthy(p.og_found)), cov('Breadcrumb', p => truthy(p.breadcrumb_found) || truthy(p.breadcrumb_schema_found)), cov('Tek H1', p => n0(p.h1_count) === 1)];
  const eeat = [cov('Yazar bilgisi', p => truthy(p.author_meta_found)), cov('Yazar profil linki', p => truthy(p.author_profile_link_found)), cov('Yayın tarihi', p => truthy(p.publish_meta_found)), cov('Kaynakça bölümü', p => truthy(p.source_section_found)), cov('Hakkında linki', p => truthy(p.about_link_found)), cov('İletişim linki', p => truthy(p.contact_link_found)), cov('Gizlilik politikası', p => truthy(p.privacy_link_found))];
  const ymyl = H.filter(p => truthy(p.ymyl_risk)); const ymylNoAuthor = ymyl.filter(p => !truthy(p.author_meta_found)).length;
  const a11yAvg = H.length ? Math.round(sum(H.map(p => p.accessibility_score)) / H.length) : null;
  const a11y = [['Alt metni eksik görsel', sum(H.map(p => p.images_missing_alt))], ['lang eksik sayfa', H.filter(p => truthy(p.a11y_missing_lang)).length], ['main landmark eksik', H.filter(p => truthy(p.a11y_missing_main)).length], ['Etiketsiz form alanı', sum(H.map(p => p.form_label_issues))], ['Başlık seviyesi atlama', sum(H.map(p => p.a11y_heading_skip_count))], ['Boş link', sum(H.map(p => p.a11y_empty_links))], ['İsimsiz buton', sum(H.map(p => p.a11y_buttons_missing_name))], ['Düşük kontrast işareti', sum(H.map(p => p.low_contrast_flags))]].map(([l, v]) => ({label:l, value:v, tone:v ? 'warn' : 'good'}));
  const g = m.general; const verdict = {}; H.forEach(p => { const v = String(p.gsc_verdict || p.gsc_coverage_state || '').trim(); if(v) verdict[v] = (verdict[v] || 0) + 1; });
  const clicks = H.filter(p => n0(p.gsc_clicks) || n0(p.gsc_impressions)).sort((a, b) => n0(b.gsc_clicks) - n0(a.gsc_clicks)).slice(0, 10);
  let gsc;
  if(Object.keys(verdict).length || clicks.length){
    const vt = v => /fail|error|hata/i.test(v) ? 'bad' : /not indexed|excluded|discovered|crawled|neutral|hariç|dizine eklenmedi/i.test(v) ? 'warn' : /pass|indexed|dizine eklendi/i.test(v) ? 'good' : 'muted';
    gsc = (Object.keys(verdict).length ? donut(Object.entries(verdict).map(([k, v]) => ({label:k, value:v, tone:vt(k)})), 128, fmt(sum(Object.values(verdict))), 'URL') : '') + (clicks.length ? `<div class="chx-note">En çok tıklanan sayfalar (${fmt(g.gsc_days || 28)} gün)</div>` + hbars(clicks.map(p => ({label:shortUrl(p.final_url || p.url), value:n0(p.gsc_clicks), display:fmt(p.gsc_clicks), tip:`${fmt(p.gsc_impressions)} gösterim · ort. sıra ${num(p.gsc_position)?.toFixed(1) ?? '–'}`}))) : '');
  } else gsc = m.edition === 'core' ? locked('Search Console indeks durumu ve tıklama verisi Professional ve Enterprise sürümlerinde.') : empty('Search Console bağlı değil', 'Ayarlar › Google bölümünden bağlayıp URL denetimini açın.');
  return intro(m, 'Güven & Teknik', 'Güvenlik başlıkları, teknik SEO etiketleri, E-E-A-T sinyalleri, erişilebilirlik ve Google indeks durumu.') +
    grid('chx-g2', [card('Güvenlik başlıkları', `Başlığı taşıyan sayfa oranı${mixed ? ` · ${mixed} sayfada karışık içerik` : ''}.`, hbars(sec, {max:100, wide:true})), card('Teknik SEO etiketleri', 'Etiketi taşıyan sayfa oranı.', hbars(tech, {max:100, wide:true}))]) +
    grid('chx-g2', [card('E-E-A-T sinyalleri', 'Deneyim, uzmanlık, otorite ve güven işaretleri.', hbars(eeat, {max:100, wide:true}) + (ymyl.length ? callout(`<b>${fmt(ymyl.length)}</b> sayfa YMYL (sağlık, para, hukuk) riskli konu içeriyor; bunların <b>${fmt(ymylNoAuthor)}</b> tanesinde yazar bilgisi yok.`, ymylNoAuthor ? '' : 'good') : '')), card('YMYL riski', 'Hassas konu sınıflandırması.', donut([{label:'YMYL riskli', value:ymyl.length, tone:'warn'}, {label:'Riskli değil', value:H.length - ymyl.length, tone:'good'}], 128, `%${pct(ymyl.length, H.length)}`, 'YMYL'))]) +
    grid('chx-g21', [card('Erişilebilirlik skoru', 'Statik WCAG kontrollerinin sayfa ortalaması.', `<div class="chx-donutwrap">${ring(a11yAvg, 120, 'ortalama', 12)}<div class="chx-legrows"><div><i class="b-good"></i><span>80+ sayfa</span><b>${fmt(H.filter(p => n0(p.accessibility_score) >= 80).length)}</b></div><div><i class="b-warn"></i><span>60–79</span><b>${fmt(H.filter(p => n0(p.accessibility_score) >= 60 && n0(p.accessibility_score) < 80).length)}</b></div><div><i class="b-bad"></i><span>60 altı</span><b>${fmt(H.filter(p => n0(p.accessibility_score) < 60).length)}</b></div></div></div>`), card('Erişilebilirlik bulguları', 'Toplam kayıt sayısı.', hbars(a11y, {wide:true}))]) +
    grid('chx-g2', [card('Google indeks durumu', 'Search Console URL denetimi ve arama performansı.', gsc, {span2:true, badge:m.edition === 'core' ? badge('Pro / Ent', 'info') : ''})]);
}

/* ---------- tasks (Yapılacaklar) ---------- */
const PRIO = [['P0', 'P0 · Kritik', 'bad'], ['P1', 'P1 · Yüksek', 'warn'], ['P2', 'P2 · Orta', 'info'], ['P3', 'P3 · Düşük', 'muted']];
const prioKey = t => (String(t.priority_bucket || '').match(/P[0-3]/) || ['P3'])[0];
const prioTone = t => (PRIO.find(p => p[0] === prioKey(t)) || PRIO[3])[2];
function doneKey(m){ return 'seoAuditDone:' + String(m.d.domain || m.general.final_url || 'site'); }
function loadDone(m){ try{ return new Set(JSON.parse(localStorage.getItem(doneKey(m)) || '[]')); }catch(_e){ return new Set(); } }
function saveDone(m, set){ try{ localStorage.setItem(doneKey(m), JSON.stringify([...set])); }catch(_e){} }
function tasksOf(m){ const w = m.report.report_workflow || {}; return (Array.isArray(w.prioritized_issues) ? w.prioritized_issues : []).slice().sort((a, b) => n0(a.rank) - n0(b.rank)); }
function topTasks(m, n){
  const done = loadDone(m); const list = tasksOf(m).filter(t => !done.has(t.code)).slice(0, n);
  const rows = list.length ? `<div class="chx-tasks compact">${list.map(t => `<div class="chx-task-row"><span class="chx-badge ${prioTone(t)}">${E(prioKey(t))}</span><span class="tt" title="${E(t.first_action || '')}">${E(t.title || t.code)}</span><span class="mt">${E(t.owner || '')}</span><span class="ct">${fmt(t.count)} kayıt</span></div>`).join('')}</div>` : empty('Açık iş yok', tasksOf(m).length ? 'Bütün işler tamamlandı olarak işaretlenmiş.' : 'Bu taramada öncelikli görev çıkmadı.');
  return rows + `<div class="chx-actions"><button type="button" class="chx-btn primary" data-chx-goto="actions">Tüm yapılacaklar (${fmt(tasksOf(m).length)}) ›</button><button type="button" class="chx-btn" data-chx-goto="findings">Bulgu grafikleri ›</button><button type="button" class="chx-btn" data-chx-goto="pages">Sayfalar ›</button></div>`;
}
function actions(m, ctx){
  const w = m.report.report_workflow || {}; const all = tasksOf(m);
  const f = ctx.state.actionsFilter = ctx.state.actionsFilter || {prio:'', owner:'', quick:false, hideDone:false, cell:''};
  const done = loadDone(m); const quick = new Set((w.quick_wins || []).map(t => t.code));
  const LV = {'Düşük':0, 'Orta':1, 'Yüksek':2};
  let list = all.filter(t => (!f.prio || prioKey(t) === f.prio) && (!f.owner || t.owner === f.owner) && (!f.quick || quick.has(t.code)) && (!f.hideDone || !done.has(t.code)) && (!f.cell || `${t.impact}|${t.effort}` === f.cell));
  const chip = (attr, label, active, count) => `<button type="button" class="chx-fchip ${active ? 'active' : ''}" data-chx-filter="${E(attr)}">${E(label)}${count === undefined ? '' : ` <b>${fmt(count)}</b>`}</button>`;
  const prioChips = chip('prio:', 'Tümü', !f.prio, all.length) + PRIO.map(([k, l]) => chip('prio:' + k, l, f.prio === k, all.filter(t => prioKey(t) === k).length)).join('');
  const owners = Object.entries(all.reduce((a, t) => { const o = t.owner || '—'; a[o] = (a[o] || 0) + 1; return a; }, {})).sort((a, b) => b[1] - a[1]);
  const ownerChips = chip('owner:', 'Herkes', !f.owner) + owners.map(([o, c]) => chip('owner:' + o, o, f.owner === o, c)).join('');
  const toggles = chip('quick', 'Yalnız hızlı kazanımlar', f.quick, quick.size) + chip('hideDone', 'Tamamlananları gizle', f.hideDone, done.size) + (f.cell ? chip('cell:', 'Matris filtresini kaldır', true) : '');
  const groupsBy = Object.fromEntries(m.groups.map(g => [g.code, g]));
  const taskUrls = t => { const g = groupsBy[t.code] || {}; const u = [...new Set((g.rows || []).map(r => r.URL).filter(Boolean).map(String))]; return u.length ? u : (t.sample_urls || []); };
  const countLabel = t => { const n = taskUrls(t).length; return (t.section === 'Security' && m.html.length > 3 && n >= m.html.length) ? `site geneli (${fmt(n)} sayfa)` : `${fmt(t.count)} kayıt`; };
  const urlDetails = t => { const u = taskUrls(t); if(!u.length) return '—'; const s = u.slice(0, 50); return `<details><summary>${fmt(u.length)} sayfa</summary><ul class="chx-urls">${s.map(x => `<li title="${E(x)}">${E(shortUrl(x))}</li>`).join('')}</ul>${u.length > s.length ? note(`ve ${fmt(u.length - s.length)} sayfa daha`) : ''}</details>`; };
  const cards = list.length ? list.map(t => {
    const g = groupsBy[t.code] || {}; const isDone = done.has(t.code);
    const urls = (g.rows || []).map(r => r.URL).filter(Boolean); const sample = (urls.length ? urls : (t.sample_urls || [])).slice(0, 8);
    return `<article class="chx-task ${isDone ? 'done' : ''}"><div class="chx-task-top"><label class="chx-check" title="Tamamlandı olarak işaretle"><input type="checkbox" data-chx-done="${E(t.code)}" ${isDone ? 'checked' : ''}><span></span></label><div class="chx-task-main"><div class="chx-task-title"><span class="chx-badge ${prioTone(t)}">${E(PRIO.find(p => p[0] === prioKey(t))?.[1] || t.priority_bucket || '')}</span>${quick.has(t.code) ? '<span class="chx-badge good">Hızlı kazanım</span>' : ''}<b>${E(t.title || t.code)}</b></div><div class="chx-task-meta"><span>${E(t.owner || '—')}</span><span>Efor: ${E(t.effort || '—')}</span><span>Etki: ${E(t.impact || '—')}</span><span>${countLabel(t)}</span><span>${E(secPath(t.section || ''))}</span></div><p>${E(t.first_action || t.how_to_fix || '')}</p><details><summary>Ayrıntı ve etkilenen sayfalar</summary>${g.why_it_matters ? `<p><b>Neden önemli:</b> ${E(g.why_it_matters)}</p>` : ''}${t.how_to_fix && t.how_to_fix !== t.first_action ? `<p><b>Nasıl düzeltilir:</b> ${E(t.how_to_fix)}</p>` : ''}${sample.length ? `<ul class="chx-urls">${sample.map(u => `<li title="${E(u)}">${E(shortUrl(u))}</li>`).join('')}</ul>${urls.length > sample.length ? note(`ve ${fmt(urls.length - sample.length)} kayıt daha`) : ''}` : ''}<div class="chx-actions">${g.code ? `<button type="button" class="chx-btn" data-chx-csv="${E(t.code)}">CSV indir</button><button type="button" class="chx-btn" data-chx-goto="issue:${E(t.code)}">Bulgu listesinde aç ›</button>` : ''}</div></details></div></div></article>`;
  }).join('') : empty('Bu filtreyle iş yok', 'Filtreleri değiştirin.');
  const imp = ['Yüksek', 'Orta', 'Düşük'], eff = ['Düşük', 'Orta', 'Yüksek'];
  const cnt = (i, e) => all.filter(t => t.impact === i && t.effort === e).length;
  const mx = Math.max(1, ...imp.flatMap(i => eff.map(e => cnt(i, e))));
  const matrix = `<table class="chx-matrix"><thead><tr><th></th>${eff.map(e => `<th>Efor: ${E(e)}</th>`).join('')}</tr></thead><tbody>${imp.map(i => `<tr><th>Etki: ${E(i)}</th>${eff.map(e => { const c = cnt(i, e); const best = (LV[e] === 0 && i !== 'Düşük') || (LV[e] === 1 && i === 'Yüksek'); return `<td class="${c ? (best ? 'hot' : 'has') : ''} ${f.cell === `${i}|${e}` ? 'sel' : ''} lv-${Math.round(c * 4 / mx)}"${c ? ` data-chx-filter="cell:${E(i)}|${E(e)}" role="button" tabindex="0" title="${c} iş · filtrelemek için tıklayın"` : ''}>${c || ''}</td>`; }).join('')}</tr>`).join('')}</tbody></table>${note('Sol üst köşe (yüksek etki, düşük efor) önce yapılacaklar. Hücreye tıklayınca liste süzülür.')}`;
  const doneCount = all.filter(t => done.has(t.code)).length;
  const prog = `<div class="chx-donutwrap">${ring(all.length ? pct(doneCount, all.length) : null, 96, 'tamamlandı', 10)}<div class="chx-legrows"><div><i class="b-good"></i><span>Tamamlanan</span><b>${fmt(doneCount)}</b></div><div><i class="b-muted"></i><span>Açık</span><b>${fmt(all.length - doneCount)}</b></div></div></div>${note('İşaretler yalnız bu tarayıcıda saklanır; bir sonraki taramada bulgu kapanırsa listeden kendiliğinden düşer.')}`;
  const ownerBars = hbars(owners.map(([o, c]) => ({label:o, value:c})), {wide:true});
  const manual = (w.manual_review_items || []);
  const manualHtml = manual.length ? `<details class="chx-card chx-more"><summary><b>Manuel inceleme (${fmt(manual.length)})</b> — puanı düşürmeyen, bir insanın bakması gereken sinyaller</summary>${table(['Konu', 'Kayıt', 'Ne yapılır', 'Sayfalar'], manual.map(t => [E(t.title || t.code), countLabel(t), E(t.first_action || t.how_to_fix || ''), urlDetails(t)]), {num:[1], scroll:false})}</details>` : '';
  const val = (w.validation_tasks || []);
  const valHtml = val.length ? `<details class="chx-card chx-more"><summary><b>Düzeltmeden sonra doğrulama (${fmt(val.length)})</b></summary><ul class="chx-urls">${val.map(v => `<li><b>${E(v.title || '')}</b> — ${E(v.check || '')} <span class="chx-flat">(${E(v.owner || '')})</span></li>`).join('')}</ul></details>` : '';
  const exp = ctx.state.jobId ? `<a class="chx-btn" href="/api/export/${encodeURIComponent(ctx.state.jobId)}?format=csv&kind=tasks">Görev listesini CSV indir</a>` : '';
  return grid('chx-g5', PRIO.map(([k, l, t]) => kpi(l, fmt(all.filter(x => prioKey(x) === k && !done.has(x.code)).length), 'açık iş', all.some(x => prioKey(x) === k && !done.has(x.code)) ? t : 'good')).concat([kpi('Hızlı kazanım', fmt(quick.size), 'düşük eforlu düzeltme', quick.size ? 'good' : '')])) +
    `<div class="chx-filters"><div><span class="lbl">Öncelik</span>${prioChips}</div><div><span class="lbl">Sorumlu</span>${ownerChips}</div><div><span class="lbl">Göster</span>${toggles}${exp}</div></div>` +
    `<div class="chx-grid chx-g12"><section class="chx-card"><div class="chx-head"><div><h3>İş listesi</h3><p>${fmt(list.length)} / ${fmt(all.length)} iş · öncelik sırasına göre</p></div></div><div class="chx-tasks">${cards}</div></section><div class="chx-side">${card('İlerleme', '', prog)}${card('Etki × efor', 'İş sayısı.', matrix)}${card('Sorumluya göre', '', ownerBars)}</div></div>` + manualHtml + valHtml;
}

/* ---------- page explorer ---------- */
function urlIndex(m){
  const idx = new Map();
  for(const g of m.groups){ for(const r of (g.rows || [])){ const u = r.URL || r.url; if(!u) continue; const k = String(u); if(!idx.has(k)) idx.set(k, []); const arr = idx.get(k); if(!arr.includes(g)) arr.push(g); } }
  return idx;
}
function pageExplorer(m, ctx){
  const idx = urlIndex(m); const q = String(ctx.state.pageQuery || '').toLowerCase().trim();
  const nHtml = Math.max(1, m.html.length);
  const siteWide = new Set(m.groups.filter(g => { const u = new Set((g.rows || []).map(r => r.URL || r.url).filter(Boolean)); return m.html.length > 3 && u.size >= nHtml * .8; }).map(g => g.code));
  const issuesOf = p => { const a = idx.get(String(p.final_url || p.url)) || []; const b = p.final_url && p.url !== p.final_url ? (idx.get(String(p.url)) || []) : []; return [...new Set(a.concat(b))].filter(g => m.rtype(g) !== 'measurement' && !siteWide.has(g.code)); };
  const siteWideGroups = m.groups.filter(g => siteWide.has(g.code) && m.rtype(g) !== 'measurement');
  const w = t => t === 'critical' ? 100 : t === 'warning' ? 10 : t === 'manual_review' ? 1 : 0;
  const rows = m.pages.map(p => { const iss = issuesOf(p); return {p, iss, score:iss.reduce((a, g) => a + w(m.rtype(g)), 0) + (n0(p.status_code) >= 400 ? 1000 : 0)}; });
  const filtered = rows.filter(r => !q || String(r.p.final_url || r.p.url).toLowerCase().includes(q) || String(r.p.title || '').toLowerCase().includes(q)).sort((a, b) => b.score - a.score);
  const selUrl = ctx.state.pageSel && rows.some(r => (r.p.final_url || r.p.url) === ctx.state.pageSel) ? ctx.state.pageSel : (filtered[0] && (filtered[0].p.final_url || filtered[0].p.url));
  const cnt = (iss, t) => iss.filter(g => m.rtype(g) === t).length;
  const listHtml = filtered.slice(0, 40).map(r => { const u = r.p.final_url || r.p.url; return `<button type="button" class="chx-prow ${u === selUrl ? 'active' : ''}" data-chx-page="${E(u)}" title="${E(u)}"><span class="u">${E(shortUrl(u))}</span><span class="c">${n0(r.p.status_code) >= 400 ? `<i class="chx-badge bad">${E(r.p.status_code)}</i>` : ''}${cnt(r.iss, 'critical') ? `<i class="chx-badge bad">${cnt(r.iss, 'critical')}</i>` : ''}${cnt(r.iss, 'warning') ? `<i class="chx-badge warn">${cnt(r.iss, 'warning')}</i>` : ''}${cnt(r.iss, 'manual_review') ? `<i class="chx-badge info">${cnt(r.iss, 'manual_review')}</i>` : ''}</span></button>`; }).join('') + (filtered.length > 40 ? note(`İlk 40 gösteriliyor; aramayla daraltın (${fmt(filtered.length)} eşleşme).`) : '') || empty('Eşleşen sayfa yok', '');
  const sel = rows.find(r => (r.p.final_url || r.p.url) === selUrl);
  let detail = empty('Sayfa seçin', 'Soldan bir sayfa seçince bütün bulguları burada görünür.');
  if(sel){
    const p = sel.p; const st = s => tone(s);
    const facts = [['HTTP', p.status_code, st(rule(m, 'statusCodeRule', p.status_code).status)], ['Derinlik', p.depth, st(rule(m, 'depthRule', p.depth).status)], ['Yanıt', `${fmt(p.load_time_ms)} ms`, st(rule(m, 'ttfbRule', p.load_time_ms).status)], ['Başlık', `${fmt(p.title_length)} kr.`, st(rule(m, 'titleLenRule', p.title_length, p).status)], ['Meta', `${fmt(p.meta_description_length)} kr.`, st(rule(m, 'metaLenRule', p.meta_description_length, p).status)], ['Kelime', fmt(p.word_count_main), 'brand'], ['Gelen link', fmt(p.inbound_internal_links), n0(p.inbound_internal_links) >= 3 ? 'good' : n0(p.inbound_internal_links) ? 'warn' : 'bad'], ['Schema', list(p.schema_types).join(', ') || 'yok', list(p.schema_types).length ? 'good' : 'muted']];
    const order = {critical:0, warning:1, manual_review:2, information:3};
    const iss = sel.iss.slice().sort((a, b) => (order[m.rtype(a)] ?? 9) - (order[m.rtype(b)] ?? 9));
    detail = `<div class="chx-pdetail"><div class="chx-head"><div><h3 title="${E(p.final_url || p.url)}">${E(shortUrl(p.final_url || p.url))}</h3><p>${E(p.title || 'Başlık yok')}</p></div><span class="chx-badge muted">${E(String(p.page_type || 'generic').replaceAll('_', ' '))}</span></div><div class="chx-facts">${facts.map(([l, v, t]) => `<div class="chx-fact ${t}"><span>${E(l)}</span><b>${E(v)}</b></div>`).join('')}</div>${iss.length ? `<div class="chx-pissues">${iss.map(g => `<div class="chx-pissue"><span class="chx-badge ${tone(m.rtype(g))}">${E(RT.find(x => x[0] === m.rtype(g))?.[1] || m.rtype(g))}</span><div><b>${E(g.title || g.code)}</b><p>${E(g.how_to_fix || g.policy_action || '')}</p></div><button type="button" class="chx-btn" data-chx-goto="issue:${E(g.code)}">Aç ›</button></div>`).join('')}</div>` : callout('Bu sayfaya özgü kritik, uyarı veya manuel inceleme bulgusu yok.', 'good')}${siteWideGroups.length ? note(`Site genelindeki bulgular (bütün sayfalarda; burada sayılmadı): <b>${E(siteWideGroups.map(g => g.title || g.code).join(' · '))}</b>`) : ''}<div class="chx-actions"><a class="chx-btn" href="${E(p.final_url || p.url)}" target="_blank" rel="noopener noreferrer">Sayfayı yeni sekmede aç ↗</a></div></div>`;
  }
  return `<section class="chx-card chx-explorer"><div class="chx-head"><div><h3>Sayfa gezgini</h3><p>En çok sorunu olan sayfalar üstte. Bir sayfa seçin; bütün bulguları sağda.</p></div>${legend([['Kritik', 'bad'], ['Uyarı', 'warn'], ['Manuel', 'info']])}</div><div class="chx-exp"><div class="chx-plist"><input type="search" class="chx-search" data-chx-search placeholder="URL veya başlık ara…" value="${E(ctx.state.pageQuery || '')}"><div class="chx-prows">${listHtml}</div></div>${detail}</div></section>`;
}

const VIEWS = {overview, findings, pages:pagesView, performance, trend, trust, actions};

function csvFor(group){
  const cols = Array.isArray(group.columns) && group.columns.length ? group.columns : Object.keys((group.rows || [])[0] || {});
  const cell = v => { let s = typeof v === 'object' && v !== null ? (v.text ?? v.label ?? v.value ?? JSON.stringify(v)) : (v ?? ''); s = String(s); if(/^[=+\-@]/.test(s)) s = "'" + s; return /[",;\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  return '﻿' + [cols.map(cell).join(';')].concat((group.rows || []).map(r => cols.map(c => cell(r[c])).join(';'))).join('\r\n');
}

function bind(el, ctx){
  el.__chxCtx = ctx;
  if(el.__chxBound) return;
  el.__chxBound = true;
  const rerender = (focusSearch) => { const c = el.__chxCtx; return render(c).then(() => { if(focusSearch){ const inp = el.querySelector('[data-chx-search]'); if(inp){ inp.focus(); const v = inp.value; inp.setSelectionRange(v.length, v.length); } } }); };
  const handle = ev => {
    const c = el.__chxCtx; const t = ev.target;
    const issue = t.closest('[data-chx-issue]');
    if(issue){ c.state.chartsIssue = issue.dataset.chxIssue; rerender().then(() => { const dr = el.querySelector('#chxDrill'); if(dr && dr.scrollIntoView) dr.scrollIntoView({behavior:'smooth', block:'nearest'}); }); return; }
    const csv = t.closest('[data-chx-csv]');
    if(csv){ const g = (c.state.data?.issue_groups || []).find(x => x.code === csv.dataset.chxCsv); if(!g) return; const blob = new Blob([csvFor(g)], {type:'text/csv;charset=utf-8'}); const name = `seo-audit-${g.code}.csv`; if(c.helpers?.downloadBlob) c.helpers.downloadBlob(blob, name); else { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); } return; }
    const go = t.closest('[data-chx-goto]');
    if(go && typeof c.setSub === 'function'){ c.setSub(go.dataset.chxGoto); return; }
    const flt = t.closest('[data-chx-filter]');
    if(flt){ const f = c.state.actionsFilter = c.state.actionsFilter || {}; const v = flt.dataset.chxFilter; const k = v.split(':')[0]; const val = v.slice(k.length + 1);
      if(k === 'quick' || k === 'hideDone') f[k] = !f[k]; else f[k] = f[k] === val ? '' : val;
      rerender(); return; }
    const pg = t.closest('[data-chx-page]');
    if(pg){ c.state.pageSel = pg.dataset.chxPage; rerender(); return; }
  };
  el.addEventListener('click', handle);
  el.addEventListener('keydown', ev => { if((ev.key === 'Enter' || ev.key === ' ') && ev.target.closest('[data-chx-issue],[data-chx-filter][role="button"]')){ ev.preventDefault(); handle(ev); } });
  el.addEventListener('change', ev => {
    const cb = ev.target.closest('[data-chx-done]'); if(!cb) return;
    const c = el.__chxCtx; const m = model(c); const set = loadDone(m);
    if(cb.checked) set.add(cb.dataset.chxDone); else set.delete(cb.dataset.chxDone);
    saveDone(m, set); rerender();
  });
  let timer = null;
  el.addEventListener('input', ev => {
    const inp = ev.target.closest('[data-chx-search]'); if(!inp) return;
    el.__chxCtx.state.pageQuery = inp.value; el.__chxCtx.state.pageSel = '';
    clearTimeout(timer); timer = setTimeout(() => rerender(true), 220);
  });
}

export async function render(ctx){
  const el = ctx.el; if(!el) return;
  await ensureCss();
  if(!ctx.state?.data){ el.className = 'hero-empty'; el.innerHTML = 'Önce denetim başlatın; grafikler tarama bittiğinde burada oluşur.'; return; }
  const view = VIEWS[ctx.sub] || overview;
  const m = model(ctx);
  el.className = 'chx';
  try{ el.innerHTML = view(m, ctx); }
  catch(err){ console.error('charts render failed', err); el.innerHTML = `<div class="chx-callout">Grafikler oluşturulamadı: ${E(err && err.message || err)}</div>`; }
  bind(el, ctx);
}
