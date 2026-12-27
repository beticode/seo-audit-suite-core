window.SEO_AUDIT_EDITION='core';
const state = {data:null,jobId:null,currentPage:'dashboard',chartsSub:'overview',chartsIssue:'',findingsSub:'v:findings',reportSub:'report',actionsFilter:null,pageQuery:'',pageSel:'',issueCode:'',projectSub:'setup',batchSub:'queue',packSub:'builder',auditSub:'indexability',seoSub:'onpage',psSub:'cwv',settingsSub:'crawler',reportFilter:'all',issueIndex:0,projects:[],currentProject:null,currentProjectId:'',currentProfileId:'',batches:[],currentBatchId:'',reportPacks:[],currentPackId:'',qaRuns:[],currentQaRun:null,desktopStatus:null,desktopPackages:[],exeStatus:null,exePackages:[],shellStatus:null,shellPackages:[],localSettings:null,backups:[],selectedBackup:'',backupInspect:null,whiteLabelDefaults:{brand_name:'Veteriner Fakülte',accent_color:'#1d4ed8',secondary_color:'#0f172a'},recoveryStatus:null,diagnostics:null,crashes:[],currentCrash:null,productionStatus:null,productionChecklist:[],productionEvents:[],offlineStatus:null,uiPerformanceStatus:null,lazyModuleStatus:null,lazyModuleManifest:null,lazyRouteModules:{},lazyRouteLog:[],controlRegistryLoaded:false,controlRegistrySource:'lazy',controlRegistryVersion:null,uiStateStatus:null,uiStateManifest:null,virtualTableWindows:{},virtualTableDefaultPageSize:100,virtualTableThreshold:150,tableViewStatus:null,tableViewManifest:null,tableExportStatus:null,tableExportManifest:null,tablePresetsStatus:null,tablePresetsManifest:null,teamPresetLibraryStatus:null,teamPresetLibraryManifest:null,teamPresetLibrary:{},tableExportRegistry:{},tableExportLast:null,tableViews:{},tableSearch:{},tableHiddenColumns:{},tableSort:{},tableSavedViews:{},tablePresets:{},helpPayload:null,helpQuery:'',googleTokenStatus:null,googleOauthLastUrl:'',indexNowStatus:null,indexNowLoading:false};

// Stage 30: minimal central UI state helper. It keeps transient interface state in one place without adding a framework.
const UIStore = {
  state,
  subscribers: [],
  get(path, fallback=null){
    return String(path).split('.').reduce((obj,key)=>(obj && obj[key] !== undefined ? obj[key] : undefined), this.state) ?? fallback;
  },
  set(path, value){
    const keys = String(path).split('.');
    let obj = this.state;
    while(keys.length > 1){
      const key = keys.shift();
      if(!obj[key] || typeof obj[key] !== 'object') obj[key] = {};
      obj = obj[key];
    }
    obj[keys[0]] = value;
    this.emit(path, value);
    return value;
  },
  patch(values){Object.assign(this.state, values || {}); this.emit('*', values);},
  subscribe(fn){ if(typeof fn==='function') this.subscribers.push(fn); },
  emit(path, value){ for(const fn of this.subscribers){ try{fn(path, value, this.state);}catch(e){console.warn(e);} } }
};


const nativeFetch = window.fetch.bind(window);
window.fetch = function(input, init={}){
  const token = localStorage.getItem('seoAuditAdminToken') || '';
  if(token){
    init = Object.assign({}, init || {});
    const headers = new Headers(init.headers || {});
    headers.set('X-Admin-Token', token);
    init.headers = headers;
  }
  return nativeFetch(input, init);
};
const auditTabs = [['discovery','Keşif'],['segments','Segmentler'],['compare','Tarama Karşılaştırma'],['indexability','Indexleme'],['architecture','Mimari'],['technical','Teknik'],['contenthealth','İçerik Sağlığı'],['a11y','Erişilebilirlik'],['ux','UX ve Semantik'],['links','Link Explorer']];
const chartsTabs = [['overview','Genel bakış'],['findings','Bulgular'],['pages','Sayfalar'],['performance','Performans'],['trend','Trend'],['trust','Güven & Teknik']];
const seoTabs = [['onpage','On-Page'],['head','Head'],['internal','İç Linkler'],['content','İçerik'],['semantic','Semantik'],['structured','Yapılandırılmış Veri'],['images','Görseller'],['international','Uluslararası'],['accessibility','Erişilebilirlik']];
const projectTabs = [['setup','Projeler'],['profiles','Profiller'],['controls','Tarama kontrolleri'],['sources','Keşif kaynakları'],['segments','Segmentler'],['keywords','Anahtar kelimeler'],['history','Tarama geçmişi']];
const batchTabs = [['queue','Manuel kuyruk'],['runs','Toplu çalıştırmalar'],['items','Öğeler'],['exports','Dışa aktarma']];
const packTabs = [['builder','Paket oluştur'],['packs','Kayıtlı paketler'],['summary','Yönetici özeti'],['tasks','Görev paketleri'],['exports','Dışa aktarma'],['theme','Marka (white label)']];
const psTabs = [['cwv','Core Web Vitals'],['google','Google verisi'],['analytics','Analytics ve loglar'],['authority','Otorite ve SERP'],['resources','Kaynaklar'],['server','Sunucu ve önbellek'],['dom','DOM ve render'],['security','Güvenlik'],['privacy','Gizlilik ve onay'],['ux','Gerçek kullanıcı deneyimi'],['extra','Fırsatlar']];
const settingsTabs = [['crawler','Tarayıcı'],['analysis','Analiz'],['exports','Dışa Aktarma'],['interface','Arayüz']];
const ENGINE_PROFILE = 'Öncelik: Google > Yandex > Bing > Yahoo (Türkiye pazar payı). Google resmi sabit sınır vermeyen alanlarda Screaming Frog / Semrush / Ahrefs heuristikleri uygulanır.';

// Stage 47: backend-owned control registry. The static chunk stays as an offline fallback only.
let CONTROL_REGISTRY = [];
let CONTROL_AREAS = {};
let controlRegistryPromise = null;
async function ensureControlRegistry(){
  if(state.controlRegistryLoaded) return CONTROL_REGISTRY;
  if(!controlRegistryPromise){
    controlRegistryPromise = fetch('/api/control-registry')
      .then(r => { if(!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); })
      .then(payload => {
        CONTROL_REGISTRY = Array.isArray(payload.registry) ? payload.registry : [];
        CONTROL_AREAS = payload.areas || {};
        state.controlRegistryLoaded = true;
        state.controlRegistrySource = payload.source || 'backend';
        state.controlRegistryVersion = payload.registry_version || payload.version || null;
        state.lazyRouteLog.push({module:'control-registry', status:'backend', source:state.controlRegistrySource, count:CONTROL_REGISTRY.length, at:new Date().toISOString()});
        return CONTROL_REGISTRY;
      })
      .catch(fetchErr => import('/static/assets/modules/control-registry.js')
        .then(mod => {
          CONTROL_REGISTRY = Array.isArray(mod.CONTROL_REGISTRY) ? mod.CONTROL_REGISTRY : [];
          CONTROL_AREAS = mod.CONTROL_AREAS || {};
          state.controlRegistryLoaded = true;
          state.controlRegistrySource = 'static-fallback';
          state.controlRegistryVersion = 'fallback-js-snapshot';
          state.lazyRouteLog.push({module:'control-registry', status:'fallback', error:String(fetchErr), count:CONTROL_REGISTRY.length, at:new Date().toISOString()});
          return CONTROL_REGISTRY;
        })
        .catch(importErr => {
          console.warn('Control registry load failed', fetchErr, importErr);
          state.controlRegistrySource = 'error';
          state.lazyRouteLog.push({module:'control-registry', status:'error', error:String(importErr), at:new Date().toISOString()});
          return CONTROL_REGISTRY;
        })
      );
  }
  return controlRegistryPromise;
}

const ROUTE_MODULE_GROUPS = {
  dashboard: 'core', charts: 'charts', actions: 'charts', pages: 'charts', findings: 'core', audit: 'core', seo: 'core', pagespeed: 'core', report: 'core', recent: 'core', settings: 'core', help: 'core', siteindex: 'core', indexnow: 'core',
  projects: 'workflow', batch: 'workflow', packs: 'workflow',
  desktop: 'admin', exe: 'admin', shell: 'admin', local: 'admin', production: 'admin', assets: 'admin', offline: 'admin', uibudget: 'admin', lazy: 'admin', uistate: 'admin', tableviews: 'admin', tableexport: 'admin', tablepresets: 'admin', presetlibrary: 'admin', recovery: 'admin', qa: 'admin'
};
const ROUTE_MODULE_URLS = {
  core: '/static/assets/modules/route-core.js',
  charts: '/static/assets/modules/charts.js',
  workflow: '/static/assets/modules/route-workflow.js',
  admin: '/static/assets/modules/route-admin.js'
};
async function ensureRouteModule(page){
  const group = ROUTE_MODULE_GROUPS[page];
  const url = ROUTE_MODULE_URLS[group];
  if(!url) return null;
  if(state.lazyRouteModules[group]?.loaded) return state.lazyRouteModules[group];
  if(state.lazyRouteModules[group]?.promise) return state.lazyRouteModules[group].promise;
  const started = performance.now();
  const promise = import(url).then(mod => {
    const info = {group, url, loaded:true, loaded_at:new Date().toISOString(), load_ms:Math.round(performance.now()-started), module:mod};
    state.lazyRouteModules[group] = info;
    state.lazyRouteLog.push({module:group, status:'loaded', ms:info.load_ms, at:info.loaded_at});
    if(typeof mod.activate === 'function') mod.activate({state, page, group});
    if(state.currentPage==='lazy') renderLazyModuleStatus();
    return info;
  }).catch(err => {
    state.lazyRouteModules[group] = {group, url, loaded:false, error:String(err)};
    state.lazyRouteLog.push({module:group, status:'error', error:String(err), at:new Date().toISOString()});
    if(state.currentPage==='lazy') renderLazyModuleStatus();
    return state.lazyRouteModules[group];
  });
  state.lazyRouteModules[group] = {group, url, promise, loading:true};
  return promise;
}

function esc(v){return String(v ?? '').replace(/[&<>"']/g, s=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[s]));}
function trunc(v,n=90){v=String(v??''); return v.length>n?esc(v.slice(0,n-1))+'…':esc(v)}
function safeRows(rows){return Array.isArray(rows)?rows:[]}
function textList(value, separator=' · '){
  if(Array.isArray(value)) return value.map(x=>String(x||'').trim()).filter(Boolean).join(separator);
  if(value===undefined || value===null || value==='') return '';
  return String(value).split(/\s*\|\s*|\r?\n/).map(x=>x.trim()).filter(Boolean).join(separator);
}
function logRows(value){
  if(Array.isArray(value)) return value;
  if(value===undefined || value===null || value==='') return [];
  return String(value).split(/\r?\n/).filter(Boolean);
}
function toNum(v){const n=Number(v); return Number.isFinite(n)?n:null;}
function statusLabel(status){return ({good:'İyi',critical:'Kritik',warning:'Uyarı',error:'Kritik',notice:'Bilgi',information:'Bilgi',measurement:'Ölçüm',manual_review:'Manuel İnceleme',disabled:'Kapalı',unknown:'N/A'})[status]||status||'N/A';}
function badgeClass(status){return ({good:'sev-good',critical:'sev-error',warning:'sev-warning',error:'sev-error',notice:'sev-notice',information:'sev-notice',measurement:'sev-measurement',manual_review:'sev-manual-review',disabled:'sev-disabled'})[status]||'sev-unknown';}
function badgeObj(status,label,tooltip=''){return {__type:'badge',status,label,tooltip};}
function metricObj(text,status,tooltip=''){return {__type:'metric',status,text,tooltip};}
function valueBadgeObj(value,status,label,tooltip='',suffix=''){return {__type:'valueBadge',value,status,label,tooltip,suffix};}
function textObj(text,tooltip=''){return {__type:'text',text,tooltip};}
function htmlObj(html,tooltip=''){return {__type:'html',html,tooltip};}
function shortUrlText(href){
  try{
    const u=new URL(String(href));
    const path=(u.pathname||'/') + (u.search||'') + (u.hash||'');
    return path || '/';
  }catch(e){
    const raw=String(href||'').trim();
    if(!raw) return '-';
    if(raw.startsWith('/')) return raw;
    return raw.replace(/^https?:\/\/[^/]+/i,'') || raw;
  }
}
function linkObj(href,text='',tooltip=''){
  const finalText = text || shortUrlText(href);
  const finalTip = tooltip || String(href||'');
  return {__type:'link',href,text:finalText,tooltip:finalTip};
}
function boolBadge(value, goodLabel='Var', badLabel='Yok', badStatus='warning', goodStatus='good', tipGood='', tipBad=''){const on=!!value;return badgeObj(on?goodStatus:badStatus,on?goodLabel:badLabel,on?(tipGood||`${goodLabel}.`):(tipBad||`${badLabel}.`));}
function badgeForStatus(status, tooltip=''){return `<span class="badge ${badgeClass(status)}" title="${esc(tooltip||statusLabel(status))}">${esc(statusLabel(status))}</span>`;}
function renderRich(cell){
  if(cell && typeof cell==='object' && cell.__type==='badge') return `<span class="badge ${badgeClass(cell.status)}" title="${esc(cell.tooltip||cell.label)}">${esc(cell.label)}</span>`;
  if(cell && typeof cell==='object' && cell.__type==='metric') return `<span class="metric-chip metric-${cell.status||'unknown'}" title="${esc(cell.tooltip||cell.text)}">${esc(cell.text)}</span>`;
  if(cell && typeof cell==='object' && cell.__type==='valueBadge'){const num=`${cell.value ?? '-'}${cell.suffix||''}`; return `<span class="value-badge metric-${cell.status||'unknown'}" title="${esc(cell.tooltip||num)}"><span class="num">${esc(num)}</span><span class="mini-badge ${badgeClass(cell.status)}">${esc(cell.label||statusLabel(cell.status))}</span></span>`;}
  if(cell && typeof cell==='object' && cell.__type==='link'){const href=String(cell.href||''); return href?`<a href="${esc(href)}" target="_blank" rel="noopener" title="${esc(cell.tooltip||href)}">${trunc(cell.text||href,80)}</a>`:'-';}
  if(cell && typeof cell==='object' && cell.__type==='text') return `<span title="${esc(cell.tooltip||cell.text)}">${trunc(cell.text,110)}</span>`;
  if(cell && typeof cell==='object' && cell.__type==='html') return `<div title="${esc(cell.tooltip||'')}">${cell.html||''}</div>`;
  return null;
}

function titleLenRule(len,page){len=toNum(len)||0; if(len&&page){if(page.title_too_long===true)return {status:'warning',label:'Uzun',tip:`Tahmini genişlik ${page.title_pixel_width||'-'} px; 600 px üstü başlıklar aramada kısalabilir.`};if(page.title_too_short===true)return {status:'warning',label:'Kısa',tip:'Title kısa olabilir; sayfanın ana konusunu açıklayıp açıklamadığını kontrol edin.'};if(page.title_too_short===false&&page.title_too_long===false)return {status:'good',label:'Uygun',tip:`Tahmini genişlik ${page.title_pixel_width||'-'} px (önizleme sınırı yaklaşık 600 px).`};} if(!len) return {status:'error',label:'Eksik',tip:'Title etiketi yok; indexlenebilir sayfalarda açıklayıcı title beklenir.'}; if(len<20) return {status:'error',label:'Çok kısa',tip:'Sabit arama motoru limiti değildir; ancak bu uzunluk çoğu sayfada konuyu açıklamak için yetersiz kalabilir.'}; if(len<30) return {status:'warning',label:'Kısa',tip:'Title kısa olabilir; sayfanın ana konusunu açıklayıp açıklamadığını kontrol edin.'}; if(len<=60) return {status:'good',label:'Uygun',tip:'30–60 karakter yalnız pratik SERP önizleme aralığıdır; kesin Google/Bing limiti değildir.'}; if(len<=70) return {status:'warning',label:'Uzun',tip:'Title bazı cihazlarda kısalabilir; açıklayıcılığı koruyarak sadeleştirin.'}; return {status:'error',label:'Çok uzun',tip:'Title belirgin biçimde uzun; arama sonucunda büyük olasılıkla kısaltılabilir veya yeniden yazılabilir.'};}
function metaLenRule(len,page){len=toNum(len)||0; if(len>=120&&page){if(page.meta_too_long===true)return {status:'warning',label:'Uzun',tip:`Tahmini genişlik ${page.meta_pixel_width||'-'} px; 960 px üstü açıklamalar aramada kısalabilir.`};if(page.meta_too_long===false)return {status:'good',label:'Uygun',tip:`Tahmini genişlik ${page.meta_pixel_width||'-'} px (önizleme sınırı yaklaşık 960 px).`};} if(!len) return {status:'warning',label:'Eksik',tip:'Meta description zorunlu değildir; önemli açılış sayfalarında snippet kalitesi için yararlıdır.'}; if(len<70) return {status:'error',label:'Çok kısa',tip:'Description çok kısa; sayfanın değerini ve konusunu açıklamakta yetersiz kalabilir.'}; if(len<120) return {status:'warning',label:'Kısa',tip:'Description kısa olabilir; kullanıcıya sayfanın faydasını yeterince anlatıp anlatmadığını kontrol edin.'}; if(len<=160) return {status:'good',label:'Uygun',tip:'120–160 karakter yalnız pratik snippet aralığıdır; kesin Google/Bing limiti değildir.'}; if(len<=200) return {status:'warning',label:'Uzun',tip:'Description bazı sorgu ve cihazlarda kısaltılabilir.'}; return {status:'error',label:'Çok uzun',tip:'Description belirgin biçimde uzun; daha odaklı bir özet yazılması önerilir.'};}
function h1Rule(count){count=toNum(count)||0; if(count===1) return {status:'good',label:'İyi',tip:'Bir adet H1 genelde en temiz yapıdır.'}; if(count===2) return {status:'warning',label:'Çift H1',tip:'Birden fazla H1 teknik olarak mümkün olsa da çoğu SEO aracı tek H1 yapısını önerir.'}; if(count===0) return {status:'error',label:'Eksik',tip:'H1 yok. Ana konu sinyali zayıflar.'}; return {status:'error',label:'Fazla',tip:'İkiden fazla H1 konu yapısını bulanıklaştırabilir.'};}
function h2Rule(count){count=toNum(count)||0; if(count>=1) return {status:'good',label:'Var',tip:'En az bir H2 içerik bölümlemesi için olumlu.'}; return {status:'warning',label:'Yok',tip:'H2 eksikliği içerik bölümlemesini zayıflatabilir.'};}
function keywordRule(hits, configured, placeLabel){hits=toNum(hits)||0; if(!configured) return {status:'notice',label:'N/A',tip:`Hedef anahtar kelime girilmediği için ${placeLabel} kontrolü yapılmadı.`}; if(hits>=1) return {status:'good',label:`Var (${hits})`,tip:`Hedef anahtar kelime ${placeLabel.toLowerCase()} içinde bulundu.`}; return {status:'warning',label:'Yok',tip:`Hedef anahtar kelime ${placeLabel.toLowerCase()} içinde tespit edilmedi.`};}
function statusCodeRule(code){code=toNum(code); if(code===null) return {status:'unknown',label:'-',tip:'HTTP durum kodu yok.'}; if(code>=200&&code<300) return {status:'good',label:String(code),tip:'Başarılı yanıt.'}; if(code>=300&&code<400) return {status:'warning',label:String(code),tip:'Yönlendirme yanıtı; kasıtlı olup olmadığını kontrol edin.'}; if(code>=400&&code<600) return {status:'error',label:String(code),tip:'İstemci veya sunucu hatası.'}; return {status:'unknown',label:String(code),tip:'Bilinmeyen durum.'};}
function canonicalRule(url, canonical){try{const base=new URL(String(url||'')); const cRaw=String(canonical||'').trim(); if(!cRaw) return {status:'error',label:'Eksik',tip:'Canonical etiketi yok.'}; const c=new URL(cRaw, base); const norm=u=>`${u.protocol}//${u.host}${u.pathname.replace(/\/$/,'')||'/'}${u.search}`; if(norm(c)===norm(base)) return {status:'good',label:'Self',tip:'Self-canonical tutarlı görünüyor.'}; return {status:'warning',label:'Çapraz',tip:'Canonical farklı bir URL’ye işaret ediyor. Kasıtlı olabilir; manuel kontrol et.'};}catch(e){const c=String(canonical||'').trim(); if(!c) return {status:'error',label:'Eksik',tip:'Canonical etiketi yok.'}; return {status:'notice',label:'Kontrol',tip:'Canonical URL normalizasyonu tamamlanamadı; manuel kontrol et.'};}}
function robotsRule(value){const txt=String(value||'').trim().toLowerCase(); if(!txt) return {status:'good',label:'Varsayılan',tip:'Robots meta yok; varsayılan davranış index, follow kabul edilir.'}; if(txt.includes('noindex')) return {status:'warning',label:'Noindex',tip:'Sayfa indexlenmeyebilir.'}; return {status:'good',label:'Indexable',tip:'Robots meta engelleyici görünmüyor.'};}
function depthRule(depth){depth=toNum(depth)||0; if(depth<=3) return {status:'good',label:'İyi',tip:'Keşif için uygun derinlik.'}; if(depth===4) return {status:'warning',label:'Derin',tip:'4 tıklama derinliği makul ama iyileştirilebilir.'}; return {status:'error',label:'Çok derin',tip:'5+ tıklama derinliği keşif ve otorite akışını zayıflatabilir.'};}
function htmlKbRule(kb){kb=toNum(kb)||0; if(kb<=50) return {status:'good',label:'İyi',tip:'Sıkıştırılmış HTML için hafif kabul edilir.'}; if(kb<=100) return {status:'warning',label:'Ağır',tip:'HTML boyutu yüksek sayılabilir.'}; return {status:'error',label:'Çok ağır',tip:'Büyük HTML boyutu TTFB ve render performansını zorlayabilir.'};}
function ttfbRule(ms){ms=toNum(ms); if(ms===null) return {status:'unknown',label:'-',tip:'TTFB ölçümü yok.'}; if(ms<=800) return {status:'good',label:'İyi',tip:'Google PageSpeed/CrUX dünyasında iyi kabul edilen seviye: 800ms ve altı.'}; if(ms<=1800) return {status:'warning',label:'Yavaş',tip:'800ms–1.8sn arası geliştirilebilir.'}; return {status:'error',label:'Çok yavaş',tip:'1.8sn üzeri TTFB zayıf kabul edilir.'};}
function domNodesRule(n){n=toNum(n)||0; if(n<=1500) return {status:'good',label:'İyi',tip:'1500 altı DOM düğümü iyi kabul edilir.'}; if(n<=3000) return {status:'warning',label:'Büyük',tip:'DOM büyüyor; INP/TBT etkilenebilir.'}; return {status:'error',label:'Çok büyük',tip:'Çok büyük DOM performansı ciddi etkileyebilir.'};}
function imageFormatRule(fmt){const f=String(fmt||'').toLowerCase(); if(['webp','avif'].includes(f)) return {status:'good',label:f.toUpperCase(),tip:'Modern görsel formatı.'}; if(f==='svg') return {status:'notice',label:'SVG',tip:'Vektör görseller için uygundur; fotoğrafik içerikte modern raster formatlar tercih edilir.'}; if(['jpg','jpeg','png'].includes(f)) return {status:'warning',label:f.toUpperCase(),tip:'Çalışır fakat WebP/AVIF çoğu durumda daha verimlidir.'}; if(!f || f==='-') return {status:'unknown',label:'-',tip:'Format tespit edilemedi.'}; return {status:'notice',label:f.toUpperCase(),tip:'Format manuel kontrol gerektirebilir.'};}
function loadingRule(v){const t=String(v||'').toLowerCase(); if(t==='lazy') return {status:'good',label:'Lazy',tip:'Ekran dışı görseller için genelde doğru seçim.'}; if(t==='eager') return {status:'notice',label:'Eager',tip:'Hero/LCP görsellerde mantıklı olabilir; tüm görseller için gerekli değildir.'}; return {status:'unknown',label:'-',tip:'Loading niteliği tespit edilemedi.'};}
function schemaRule(jsonld, microdata){const total=(toNum(jsonld)||0)+(toNum(microdata)||0); if(total>0) return {status:'good',label:'Var',tip:'Yapısal veri tespit edildi.'}; return {status:'notice',label:'Yok',tip:'Schema her sayfada zorunlu değildir; uygun sayfalarda faydalıdır.'};}
function semanticRule(score){score=toNum(score)||0; if(score>=4) return {status:'good',label:'İyi',tip:'Sayfa yapısına uygun semantik öğeler tespit edildi.'}; return {status:'manual_review',label:'İncele',tip:'Etiket adedi tek başına semantik kaliteyi kanıtlamaz; landmark, heading ve native HTML yapısı manuel incelenmelidir.'};}
function hreflangRule(row){const count=toNum(row['Hreflang'])||0; const multilingual=row['Multilingual URL']===true || row['Multilingual URL']==='Yes'; if(count>0) return {status:'good',label:'Var',tip:'Hreflang tespit edildi.'}; if(multilingual) return {status:'warning',label:'Eksik',tip:'Çok dilli URL yapısında hreflang eksik görünüyor.'}; return {status:'notice',label:'Opsiyonel',tip:'Tek dilli sayfada hreflang zorunlu değildir.'};}
function contentLanguageRule(metaValue, langAttr){const meta=String(metaValue||'').trim(); const lang=String(langAttr||'').trim(); if(meta) return {status:'good',label:'Var',tip:`Content-Language meta bulundu: ${meta}`}; if(lang) return {status:'notice',label:'Opsiyonel',tip:`HTML lang=${lang} olduğu için temel dil sinyali mevcut. Content-Language özellikle Bing/Yahoo uyumluluğu için ek bir sinyaldir.`}; return {status:'warning',label:'Eksik',tip:'Ne html lang ne de content-language meta tespit edildi.'};}
function multilingualRule(multilingual, hreflangCount){const multi=multilingual===true || multilingual==='Yes'; const count=toNum(hreflangCount)||0; if(multi && count>0) return {status:'good',label:'Çok dilli',tip:'URL yapısı ve hreflang birlikte görünüyor.'}; if(multi) return {status:'warning',label:'Çok dilli',tip:'Çok dilli yapı var ama hreflang eksik görünüyor.'}; return {status:'notice',label:'Tek dil',tip:'Sayfa tek dilli görünüyor; multilingual URL zorunlu değil.'};}
function srcsetRule(row){const has=!!row['has_srcset']; const applicable=row['srcset_applicable']!==false; const reason=String(row['srcset_reason']||'').trim(); if(has) return {status:'good',label:'Var',tip:'srcset/sizes bulundu.'}; if(!applicable) return {status:'notice',label:'N/A',tip:reason || 'Bu görsel türünde srcset zorunlu değildir.'}; return {status:'warning',label:'Yok',tip:'Raster içerik görselinde srcset/sizes yok. Responsive image fırsatı olabilir.'};}
function accessibilityRule(aria, role){const total=(toNum(aria)||0)+(toNum(role)||0); return {status:'measurement',label:String(total),tip:'ARIA yokluğu hata değildir; native HTML doğru kullanılmış olabilir. Bu yalnız ölçümdür.'};}
function thirdPartyRule(n){n=toNum(n)||0; if(n<=3) return {status:'good',label:'Düşük',tip:'Üçüncü taraf yükü düşük.'}; if(n<=5) return {status:'warning',label:'Orta',tip:'Üçüncü taraf kaynaklar artıyor.'}; return {status:'error',label:'Yüksek',tip:'Çok sayıda üçüncü taraf alan adı performansı zorlayabilir.'};}
function mixedRule(n){n=toNum(n)||0; if(n===0) return {status:'good',label:'Yok',tip:'Mixed content yok.'}; return {status:'error',label:String(n),tip:'HTTPS sayfada HTTP kaynak bulundu.'};}
function blockingRule(n){n=toNum(n)||0; if(n===0) return {status:'good',label:'Yok',tip:'Bloklayıcı script görünmüyor.'}; if(n<=2) return {status:'warning',label:String(n),tip:'Az sayıda bloklayıcı script var.'}; return {status:'error',label:String(n),tip:'Çok sayıda bloklayıcı script var.'};}
function cacheRule(v){const s=String(v||'').toLowerCase(); if(!s) return {status:'warning',label:'Eksik',tip:'Cache-Control yok veya tespit edilemedi.'}; if(s.includes('max-age') || s.includes('immutable')) return {status:'good',label:'Var',tip:'Cache-Control tespit edildi.'}; return {status:'notice',label:'Sınırlı',tip:'Cache-Control var ama strateji geliştirilebilir.'};}
function yesNo(v, goodLabel='Var', badLabel='Yok', badStatus='warning', goodTip='', badTip=''){return boolBadge(v, goodLabel, badLabel, badStatus, 'good', goodTip, badTip);}
function booleanText(v){return v?'Yes':'No';}
function pickField(obj, ...keys){ for(const k of keys){ if(obj && obj[k] !== undefined) return obj[k]; } return undefined; }
function ratioPct(n){ const x=toNum(n); return x===null ? '-' : `${x}%`; }
function badgeHtml(status,label,tooltip=''){return `<span class="badge ${badgeClass(status)}" title="${esc(tooltip||label)}">${esc(label)}</span>`;}
function statusWeight(status){return ({critical:6,error:6,warning:5,manual_review:3,notice:2,information:2,measurement:1,unknown:1,disabled:0,good:0})[status] ?? 0;}
function groupResultType(group){return group?.result_type||group?.revised_severity||({error:'critical',warning:'warning',notice:'information'}[group?.severity]||group?.severity||'information');}
function pickWorstStatus(list){let worst='good'; for(const s of list){ if(statusWeight(s)>statusWeight(worst)) worst=s; } return worst;}
function issueGroupByCode(code){return safeRows(state.data?.issue_groups).find(g=>g.code===code) || null;}
function issueCount(code){const g=issueGroupByCode(code); return Number(g?.count || 0);}
function issueRows(code){return safeRows(issueGroupByCode(code)?.rows || []);}
function issueUrlSet(code, key='URL'){return new Set(issueRows(code).map(r=>String(r[key]||'')).filter(Boolean));}
function average(arr){return arr.length ? Math.round(arr.reduce((a,b)=>a+(Number(b)||0),0)/arr.length) : 0;}
function thinMeta(words, pageType='generic', floor=0, lowSignal=false){
  words = toNum(words) || 0;
  floor = toNum(floor) || 0;
  const typeLabel = String(pageType||'generic').replaceAll('_',' ');
  if(lowSignal) return {status:'manual_review', label:'İncele', tip:`${words} ana içerik kelimesi · sayfa türü: ${typeLabel} · tür eşiği: ${floor || 'dinamik'}. Bu bir Google/Bing cezası değil, manuel kapsam inceleme sinyalidir.`};
  return {status:'measurement', label:`${words} kelime`, tip:`Kelime sayısı salt ölçümdür. Sayfa türü: ${typeLabel}${floor?` · tür eşiği: ${floor}`:''}. Tek başına thin content veya kalite hatası sayılmaz.`};
}
function readabilityMeta(score){
  score = toNum(score);
  if(score === null) return {status:'unknown', label:'N/A', tip:'Ateşman okunabilirlik skoru hesaplanamadı.'};
  const label = score >= 70 ? 'Kolay' : score >= 50 ? 'Orta' : score >= 30 ? 'Zor' : 'Çok zor';
  return {status:'measurement', label, tip:`Ateşman skoru ${score}. Bu bir Google/Bing sıralama kriteri değildir; hedef kitle ve içerik türüyle birlikte yorumlanır.`};
}
function textRatioMeta(ratio){
  ratio = toNum(ratio);
  if(ratio === null) return {status:'unknown', label:'N/A', tip:'Text/HTML oranı hesaplanamadı.'};
  if(ratio >= 5) return {status:'good', label:'Sağlıklı', tip:'5+ genelde sağlıklı metin yoğunluğu.'};
  if(ratio >= 2) return {status:'notice', label:'Düşük', tip:'2–5 düşük ama kabul edilebilir. Büyük şablon/tema yükü oranı aşağı çekebilir.'};
  return {status:'warning', label:'Çok düşük', tip:'2 altı oran, şablon yükünün metne göre ağır kaldığını gösterebilir.'};
}
function freshnessMeta(ageDays,lastModified){
  const age = toNum(ageDays);
  if(!lastModified) return {status:'measurement', label:'Header yok', tip:'Last-Modified zorunlu bir SEO kriteri değildir; teknik ölçüm olarak gösterilir.'};
  if(age === null) return {status:'measurement', label:'Var', tip:'Last-Modified var ancak yaşı hesaplanamadı.'};
  return {status:'measurement', label:`${age} gün`, tip:'İçerik yaşı tek başına kalite sorunu değildir; sorgunun tazelik ihtiyacı ve doğrulukla birlikte incelenir.'};
}
function linkEquityMeta(inlinks, depth){
  const n = toNum(inlinks) || 0;
  const d = toNum(depth) || 0;
  if(n >= 5) return {status:'good', label:'Güçlü', tip:'5+ inlink sayfa için güçlü iç link desteği gösteriyor.'};
  if(n >= 2) return {status:'notice', label:'Orta', tip:'2–4 inlink makul ama geliştirilebilir.'};
  if(d <= 1) return {status:'notice', label:'Beklenen', tip:'Ana sayfa veya üst seviye sayfalarda düşük inlink doğal olabilir.'};
  return {status:'warning', label:'Zayıf', tip:'0–1 inlink bu derinlikte zayıf iç link equity işaretidir.'};
}
function anchorRiskMeta(total, generic){
  total = toNum(total) || 0; generic = toNum(generic) || 0;
  if(total === 0) return {status:'unknown', label:'N/A', tip:'İç link anchor verisi yok.'};
  const ratio = generic / total;
  if(generic === 0) return {status:'good', label:'Temiz', tip:'Genel/generic anchor görülmedi.'};
  if(ratio <= 0.25) return {status:'notice', label:'İzle', tip:'Bir miktar generic anchor var ama baskın değil.'};
  return {status:'warning', label:'Yüksek', tip:'Generic anchor oranı yüksek. Bağlam açıklayan anchor metinleri tercih edilmeli.'};
}
function parameterRiskMeta(p){
  const variants = toNum(p.parameter_variant_count) || 0;
  if(variants > 1 || p.has_tracking_params) return {status:'warning', label:`${Math.max(variants,1)} varyant`, tip:'Parametreli URL varyantları canonical ve filtre yönetimi açısından izlenmeli.'};
  return {status:'good', label:'Temiz', tip:'Belirgin parametre varyantı sinyali yok.'};
}
function landmarkMeta(p){
  const items = [
    ['Header',pickField(p,'landmark_header','header_found')],
    ['Nav',pickField(p,'landmark_nav','nav_found')],
    ['Main',pickField(p,'landmark_main','main_found')],
    ['Article',pickField(p,'landmark_article','article_found')],
    ['Section',pickField(p,'landmark_section','section_found')],
    ['Footer',pickField(p,'landmark_footer','footer_found')],
    ['Aside',pickField(p,'landmark_aside','aside_found')]
  ];
  const present = items.filter(x=>!!x[1]).map(x=>x[0]);
  const core = ['Header','Nav','Main','Article','Footer'].filter(x=>present.includes(x)).length;
  const count = present.length;
  const status = core >= 4 ? (count >= 6 ? 'good' : 'notice') : 'warning';
  return {status, label:`${count}/7`, tip:`Var: ${present.join(', ') || '—'}`};
}
function architectureHealthMeta(p){
  const statuses = [depthRule(p.depth).status, semanticRule(p.semantic_html_score).status, p.breadcrumb_found ? 'good' : 'notice', landmarkMeta(p).status];
  const status = pickWorstStatus(statuses);
  const label = status==='good' ? 'Sağlam' : status==='notice' ? 'İzle' : status==='warning' ? 'Geliştir' : 'Kritik';
  return {status, label, tip:'Derinlik, semantik yapı, breadcrumb ve landmark sinyallerinin birleşik özeti.'};
}
function socialMetaMeta(p){
  const score = (p.og_found?1:0) + (p.twitter_found?1:0) + (p.favicon_found?1:0);
  if(score === 3) return {status:'good', label:'Tam', tip:'OG, Twitter ve favicon mevcut.'};
  if(score >= 1) return {status:'notice', label:'Kısmi', tip:'Sosyal meta sinyalleri kısmen mevcut.'};
  return {status:'warning', label:'Eksik', tip:'OG/Twitter/favikon sinyalleri eksik.'};
}
function indexabilityMeta(p){
  if((toNum(p.status_code) || 0) >= 400) return {status:'error', label:'Hata', tip:'4xx/5xx yanıtı.'};
  if(String(p.indexable||'').toLowerCase()==='noindex') return {status:'warning', label:'Noindex', tip:'Robots veya X-Robots-Tag ile noindex sinyali var.'};
  return {status:'good', label:'Indexable', tip:'Engelleyici sinyal görünmüyor.'};
}
function canonicalShortMeta(p){return canonicalRule(p.final_url||p.url, p.canonical);}
function renderLegendGrid(cards){return `<div class="legend-grid">${cards.join('')}</div>`;}

function infoTip(text){return `<span class="info-tip" data-tip="${esc(text)}" aria-label="${esc(text)}">i</span>`;}
function severityFromNumber(value, goodMin=80, warnMin=60){
  const n = Number(value);
  if(!Number.isFinite(n)) return 'neutral';
  if(n >= goodMin) return 'good';
  if(n >= warnMin) return 'warning';
  return 'error';
}
function inverseSeverity(value, warnMax=0, dangerMin=1){
  const n = Number(value);
  if(!Number.isFinite(n)) return 'neutral';
  if(n >= dangerMin) return 'error';
  if(n > warnMax) return 'warning';
  return 'good';
}
function textSeverity(value){
  const v = String(value||'').toLowerCase();
  if(v.includes('kritik') || v.includes('hazır değil')) return 'error';
  if(v.includes('yüksek') || v.includes('düzeltme')) return 'warning';
  if(v.includes('düşük') || v.includes('hazır')) return 'good';
  return 'neutral';
}
function metricCard(label, value, status='neutral', tip='', meta=''){
  const textual=String(value??'').length>10?' metric-textual':'';
  return `<article class="metric-card metric-${status}${textual}"><div class="metric-head"><div class="metric-label">${esc(label)}</div>${tip?infoTip(tip):''}</div><div class="metric-value">${esc(value)}</div>${meta?`<div class="metric-meta">${meta}</div>`:''}</article>`;
}
function buildSiteIndexSection(data){
  if(!data) return `<div class="hero-empty core-empty-state"><div class="core-empty-icon">◎</div><h3>Önce denetim çalıştırın</h3><p>Site index debug bağlantıları denetim sonucu ile gelir.</p></div>`;
  const d = data||{}; const g=d.general||{}; const checks=(d.index_checks||[]).map(x=>`<a href="${esc(x.url)}" target="_blank" rel="noopener"><strong>${esc(x.engine)}</strong><span class="mini">site: sorgusunu aç</span></a>`).join('') || '<div class="card"><div class="muted">Site index sorgusu üretilemedi.</div></div>';
  const summary = [
    metricCard('robots.txt', g.robots_txt || '-', textSeverity((g.robots_txt||'').toString().includes('Bul') ? 'good' : 'warning'), 'robots.txt durum özeti'),
    metricCard('Sitemap', g.sitemap_status || '-', textSeverity((g.sitemap_status||'').toString().includes('Bul') ? 'good' : 'warning'), 'Sitemap bulunma ve okunma durumu', `URL: ${esc(g.sitemap_url_count || 0)}`),
    metricCard('HTTPS', g.https_ok ? 'Aktif' : 'Kontrol et', g.https_ok ? 'good' : 'warning', 'HTTPS açık mı?'),
    metricCard('Indexlenebilir Sayfa', (d.pages||[]).filter(p=>indexabilityMeta(p).status==='good').length, severityFromNumber((d.pages||[]).filter(p=>indexabilityMeta(p).status==='good').length, 1, 1), '200 dönen ve noindex sinyali taşımayan sayfa adedi')
  ].join('');
  return `<div class="section slim-section"><div class="section-head"><h2>Site Index Debug ${infoTip('Arama motorlarındaki site: sorgularını hızlı açar; robots, sitemap ve indexlenebilirlik sinyallerini tek yerde toplar.')}</h2></div><div class="metric-grid metric-grid-4">${summary}</div></div><div class="section slim-section"><div class="section-head"><h2>Hızlı Sorgular</h2></div><div class="engine-links">${checks}</div></div>`;
}
function renderSiteIndex(){const el=document.getElementById('siteIndexContent'); if(el) el.innerHTML = buildSiteIndexSection(state.data);}

function legendCard(title, points){return `<div class="legend-card"><h3>${esc(title)}</h3><ul>${points.map(p=>`<li>${p}</li>`).join('')}</ul></div>`;}
function compactCell(lines, tooltip=''){return htmlObj(`<div class="compact-lines">${lines.map(line=>`<div class="line">${line}</div>`).join('')}</div>`, tooltip);}
function buildLinkAgg(links){
  const agg = {};
  for(const l of safeRows(links)){
    if(String(l.scope||'') !== 'Internal') continue;
    const key = String(l.source_url || '');
    if(!agg[key]) agg[key] = {total:0, generic:0, broken:0, content:0, nav:0, footer:0, header:0};
    agg[key].total += 1;
    if(l.generic_anchor) agg[key].generic += 1;
    if(String(l.broken||'') === 'Yes') agg[key].broken += 1;
    if(l.position === 'content') agg[key].content += 1;
    if(l.position === 'nav') agg[key].nav += 1;
    if(l.position === 'footer') agg[key].footer += 1;
    if(l.position === 'header') agg[key].header += 1;
  }
  return agg;
}

const HEADER_TIPS = {
  common: {
    'TITLE LEN':'Google sabit limit vermez. Uygulamada Google resmi kılavuzu + Screaming Frog/Semrush/Ahrefs heuristikleriyle 30–60 iyi kabul edilir.',
    'TITLE STATUS':'Rozet yanında gerçek title uzunluğu da gösterilir.',
    'META STATUS':'Rozet yanında gerçek meta açıklama uzunluğu da gösterilir.',
    'META LEN':'Google sabit limit vermez. Uygulamada 120–155 karakter pratik aralık kabul edilir.',
    'H1 STATUS':'Rozet yanında H1 sayısı da gösterilir. En temiz yapı genelde tek H1.',
    'TITLE KW':'Hedef anahtar kelime title içinde geçiyor mu?',
    'META KW':'Hedef anahtar kelime meta description içinde geçiyor mu?',
    'CONTENT-LANGUAGE':'Google için zorunlu değil. html lang varsa temel sinyal vardır; content-language özellikle Bing/Yahoo tarafında ek sinyal olabilir.',
    'CONTENT-LANGUAGE STATUS':'Content-Language meta değerlendirmesi.',
    'MULTILINGUAL URL':'Site tek dilli ise N/A/tek dil olarak okunmalı; çok dilli ise hreflang ile birlikte düşünülmeli.',
    'MULTILINGUAL STATUS':'Tek dilli mi, çok dilli mi?',
    'SRCSET':'SVG/logo gibi varlıklarda çoğu durumda gerekli değildir; raster içerik görsellerinde daha anlamlıdır.',
    'SRCSET STATUS':'Responsive image uygunluğu.',
    'COOKIE CONSENT':'Görünür olmasa bile DOM içindeki özel consent bileşenleri de algılanır.',
    'BREADCRUMB':'Görünür breadcrumb veya BreadcrumbList schema varsa olumlu sayılır.',
    'TTFB STATUS':'≤800ms iyi, 800ms–1.8sn uyarı, >1.8sn kritik.',
    'HTML SIZE STATUS':'Sıkıştırılmış HTML için <50KB iyi, 50–100KB uyarı, >100KB kritik.',
    'DOM STATUS':'<1500 iyi, 1500–3000 uyarı, >3000 kritik.',
    'THIN STATUS':'Ana içerik kelime sayısına göre kapsam sinyali. Sayfa tipiyle birlikte yorumlanmalı.',
    'READABILITY':'70+ kolay, 50–69 orta, 30–49 zor, 30 altı çok zor. Teknik içerikte düşük skor her zaman olumsuz değildir.',
    'TEXT/HTML %':'5+ sağlıklı, 2–5 düşük ama kabul edilebilir, 2 altı şablon yükünün ağır kaldığını gösterebilir.',
    'LANDMARKS':'Header/Nav/Main/Article/Section/Footer/Aside özet görünümü.',
    'LINK PROFILE':'İç, dış ve inbound link özeti.',
    'LINK ZONES':'İçerik, menü, footer ve header linklerinin dağılımı.',
    'FRESHNESS':'Last-Modified header ve yaş bilgisi birlikte yorumlanmalı.',
    'DETAIL':'Tablo sade kalsın diye ikincil metrikler bu sütunda gruplanır.',
    'ANCHOR RISK':'Generic anchor oranı ve tekrar riski.',
    'PARAMETER RISK':'Parametreli URL varyantı veya tracking parametresi sinyali.',
    'INDEXABILITY':'HTTP, robots ve X-Robots-Tag sonuçlarının özeti.'
  }
};
function headerTip(tableKey, col){return (HEADER_TIPS[tableKey] && HEADER_TIPS[tableKey][col]) || HEADER_TIPS.common[col] || col;}

function renderCell(tableKey, column, value){
  const rich = renderRich(value);
  if(rich) return rich;
  if(typeof value==='boolean') return badgeForStatus(value?'good':'warning', value?'Var':'Yok').replace(`>${esc(statusLabel(value?'good':'warning'))}<`,`>${value?'Var':'Yok'}<`);
  if(column==='Status' && typeof value==='string') return badgeForStatus(value, value);
  const s=String(value ?? '-');
  if(s.startsWith('http://') || s.startsWith('https://')) return `<a href="${esc(s)}" target="_blank" rel="noopener" title="${esc(s)}">${trunc(s,80)}</a>`;
  return `<span title="${esc(s)}">${trunc(s,110)}</span>`;
}

function tableViewKey(tableKey){return String(tableKey||'table').replace(/[^a-z0-9_:-]+/gi,'_').slice(0,90) || 'table';}
function loadTableViewState(){
  try{state.tableHiddenColumns=JSON.parse(localStorage.getItem('seoAuditTableHiddenColumns')||'{}')||{};}catch(e){state.tableHiddenColumns={};}
  try{state.tableSavedViews=JSON.parse(localStorage.getItem('seoAuditTableViews')||'{}')||{};}catch(e){state.tableSavedViews={};}
  try{state.tableSearch=JSON.parse(localStorage.getItem('seoAuditTableSearch')||'{}')||{};}catch(e){state.tableSearch={};}
}
function persistTableViewState(){
  try{localStorage.setItem('seoAuditTableHiddenColumns', JSON.stringify(state.tableHiddenColumns||{}));}catch(e){}
  try{localStorage.setItem('seoAuditTableViews', JSON.stringify(state.tableSavedViews||{}));}catch(e){}
  try{localStorage.setItem('seoAuditTableSearch', JSON.stringify(state.tableSearch||{}));}catch(e){}
  try{localStorage.setItem('seoAuditTableSort', JSON.stringify(state.tableSort||{}));}catch(e){}
}

function loadTablePresetState(){
  try{state.tablePresets=JSON.parse(localStorage.getItem('seoAuditTablePresets')||'{}')||{};}catch(e){state.tablePresets={};}
}
function persistTablePresetState(){
  try{localStorage.setItem('seoAuditTablePresets', JSON.stringify(state.tablePresets||{}));}catch(e){}
}
function tablePresetListForKey(key){
  key=tableViewKey(key);
  return Object.values(state.tablePresets||{}).filter(p=>p && (p.table_key===key || p.table_key==='*')).sort((a,b)=>String(b.updated_at||b.created_at||'').localeCompare(String(a.updated_at||a.created_at||'')));
}
function tablePresetId(name, key){
  return `${tableViewKey(key)}-${String(name||'preset').toLowerCase().replace(/[^a-z0-9_-]+/gi,'_').slice(0,40)}-${Date.now()}`;
}
function saveTablePreset(key){
  key=tableViewKey(key);
  const name=(prompt('Preset adı:', `Preset ${new Date().toLocaleDateString('tr-TR')}`)||'').trim();
  if(!name) return;
  const scope=(prompt('Kapsam: personal veya team', 'personal')||'personal').trim().toLowerCase()==='team'?'team':'personal';
  const id=tablePresetId(name, key);
  state.tablePresets[id]={id, name, scope, table_key:key, search:(state.tableSearch||{})[key]||'', hidden:safeRows(state.tableHiddenColumns[key]), sort:(state.tableSort||{})[key]||null, created_at:new Date().toISOString(), updated_at:new Date().toISOString(), source:'local'};
  persistTablePresetState(); renderAll(); alert('Preset kaydedildi: '+name);
}
function applyTablePreset(id){
  const preset=(state.tablePresets||{})[id];
  if(!preset){alert('Preset bulunamadı.'); return;}
  const key=tableViewKey(preset.table_key||'table');
  state.tableSearch[key]=preset.search||'';
  state.tableHiddenColumns[key]=safeRows(preset.hidden);
  if(preset.sort) state.tableSort[key]=preset.sort; else delete state.tableSort[key];
  delete state.virtualTableWindows[key];
  persistTableViewState(); renderAll();
}
function deleteTablePreset(id){
  const preset=(state.tablePresets||{})[id];
  if(!preset) return;
  if(!confirm(`Preset silinsin mi? ${preset.name||id}`)) return;
  delete state.tablePresets[id]; persistTablePresetState(); renderAll();
}
function applyFirstPresetForTable(key){
  const presets=tablePresetListForKey(key);
  if(!presets.length){alert('Bu tablo için kayıtlı preset yok.'); return;}
  if(presets.length===1){applyTablePreset(presets[0].id); return;}
  const text=presets.map((p,i)=>`${i+1}. ${p.name} [${p.scope||'personal'}]`).join('\n');
  const idx=Number(prompt('Uygulanacak preset numarası:\n'+text, '1')||'0')-1;
  if(presets[idx]) applyTablePreset(presets[idx].id);
}
function exportTablePresets(){
  const payload={schema:'seoAuditTablePresets.v1', exported_at:new Date().toISOString(), preset_count:Object.keys(state.tablePresets||{}).length, presets:Object.values(state.tablePresets||{})};
  downloadBlob(new Blob([JSON.stringify(payload,null,2)], {type:'application/json;charset=utf-8'}), `seo-audit-table-presets-${new Date().toISOString().slice(0,10)}.json`);
}
function importTablePresets(){
  const raw=prompt('Preset JSON içeriğini yapıştır:');
  if(!raw) return;
  try{
    const data=JSON.parse(raw);
    const list=Array.isArray(data)?data:(Array.isArray(data.presets)?data.presets:[]);
    let added=0;
    for(const item of list){
      if(!item || !item.name) continue;
      const key=tableViewKey(item.table_key||'*');
      const id=item.id && !state.tablePresets[item.id] ? item.id : tablePresetId(item.name, key);
      state.tablePresets[id]={id, name:String(item.name).slice(0,80), scope:item.scope==='team'?'team':'personal', table_key:key, search:item.search||'', hidden:safeRows(item.hidden), sort:item.sort||null, created_at:item.created_at||new Date().toISOString(), updated_at:new Date().toISOString(), source:'import'};
      added++;
    }
    persistTablePresetState(); renderAll(); alert(`${added} preset içe aktarıldı.`);
  }catch(e){alert('Preset JSON okunamadı: '+e.message);}
}
function clearAllTablePresets(){
  if(confirm('Tüm tablo preset/template kayıtları silinsin mi?')){state.tablePresets={}; persistTablePresetState(); renderAll();}
}

function currentPresetProjectKey(){
  const url=document.getElementById('url')?.value || state.data?.summary?.input_url || state.currentProjectId || 'global';
  return String(state.currentProjectId || url || 'global').replace(/[^a-z0-9_:-]+/gi,'_').slice(0,90) || 'global';
}
function loadTeamPresetLibraryState(){
  try{state.teamPresetLibrary=JSON.parse(localStorage.getItem('seoAuditTeamPresetLibrary')||'{}')||{};}catch(e){state.teamPresetLibrary={};}
}
function persistTeamPresetLibraryState(){
  try{localStorage.setItem('seoAuditTeamPresetLibrary', JSON.stringify(state.teamPresetLibrary||{}));}catch(e){}
}
function teamPresetLibraryId(name, projectKey){
  return `${tableViewKey(projectKey)}-${String(name||'library').toLowerCase().replace(/[^a-z0-9_-]+/gi,'_').slice(0,40)}-${Date.now()}`;
}
function saveTeamPresetLibraryFromCurrent(){
  const allPresets=Object.values(state.tablePresets||{});
  if(!allPresets.length){alert('Önce Table Presets içinde en az bir preset oluştur.'); return;}
  const onlyTeam=(prompt('Sadece team scope presetleri alınsın mı? evet/hayır', 'evet')||'evet').toLowerCase().startsWith('e');
  const presets=allPresets.filter(p=>!onlyTeam || p.scope==='team');
  if(!presets.length){alert('Team scope preset bulunamadı. Personal presetleri de dahil etmek için tekrar deneyip hayır yaz.'); return;}
  const project_key=currentPresetProjectKey();
  const name=(prompt('Library / shared view adı:', `Shared views ${new Date().toLocaleDateString('tr-TR')}`)||'').trim();
  if(!name) return;
  const id=teamPresetLibraryId(name, project_key);
  state.teamPresetLibrary[id]={id,name,project_key,scope:'project',preset_count:presets.length,presets:presets.map(p=>Object.assign({},p,{source:'library-snapshot'})),created_at:new Date().toISOString(),updated_at:new Date().toISOString(),source:'local-project-library'};
  persistTeamPresetLibraryState(); renderAll(); alert(`Library paketi kaydedildi: ${name} (${presets.length} preset)`);
}
function applyTeamPresetLibrary(id){
  const pack=(state.teamPresetLibrary||{})[id];
  if(!pack){alert('Library paketi bulunamadı.'); return;}
  const list=safeRows(pack.presets);
  let added=0;
  for(const item of list){
    if(!item || !item.name) continue;
    const key=tableViewKey(item.table_key||'*');
    const newId=tablePresetId(item.name, key);
    state.tablePresets[newId]={id:newId,name:String(item.name).slice(0,80),scope:item.scope==='team'?'team':'personal',table_key:key,search:item.search||'',hidden:safeRows(item.hidden),sort:item.sort||null,created_at:item.created_at||new Date().toISOString(),updated_at:new Date().toISOString(),source:`library:${pack.id}`};
    added++;
  }
  persistTablePresetState(); renderAll(); alert(`${added} preset aktif preset listesine eklendi.`);
}
function deleteTeamPresetLibrary(id){
  const pack=(state.teamPresetLibrary||{})[id];
  if(!pack) return;
  if(!confirm(`Library paketi silinsin mi? ${pack.name||id}`)) return;
  delete state.teamPresetLibrary[id]; persistTeamPresetLibraryState(); renderAll();
}
function exportTeamPresetLibrary(){
  const payload={schema:'seoAuditTeamPresetLibrary.v1',exported_at:new Date().toISOString(),library_count:Object.keys(state.teamPresetLibrary||{}).length,libraries:Object.values(state.teamPresetLibrary||{})};
  downloadBlob(new Blob([JSON.stringify(payload,null,2)], {type:'application/json;charset=utf-8'}), `seo-audit-team-preset-library-${new Date().toISOString().slice(0,10)}.json`);
}
function importTeamPresetLibrary(){
  const raw=prompt('Team Preset Library JSON içeriğini yapıştır:');
  if(!raw) return;
  try{
    const data=JSON.parse(raw);
    const list=Array.isArray(data)?data:(Array.isArray(data.libraries)?data.libraries:[]);
    let added=0;
    for(const item of list){
      if(!item || !item.name) continue;
      const project_key=tableViewKey(item.project_key||'global');
      const id=item.id && !state.teamPresetLibrary[item.id] ? item.id : teamPresetLibraryId(item.name, project_key);
      state.teamPresetLibrary[id]={id,name:String(item.name).slice(0,100),project_key,scope:item.scope||'project',preset_count:safeRows(item.presets).length,presets:safeRows(item.presets),created_at:item.created_at||new Date().toISOString(),updated_at:new Date().toISOString(),source:'import'};
      added++;
    }
    persistTeamPresetLibraryState(); renderAll(); alert(`${added} library paketi içe aktarıldı.`);
  }catch(e){alert('Team Preset Library JSON okunamadı: '+e.message);}
}
function clearTeamPresetLibrary(){
  if(confirm('Tüm team preset library paketleri silinsin mi?')){state.teamPresetLibrary={}; persistTeamPresetLibraryState(); renderAll();}
}
// Stage 53: Recent reports UI. Reads from the Stage 52 SQLite-backed
// /api/jobs endpoint and renders a table the user can re-open into the
// existing Report panel. No new module bundle — keeping it inline keeps
// the change small and predictable.
function renderRecentReports(){
  const el=document.getElementById('recentContent'); if(!el) return;
  el.innerHTML='<div class="hero-empty">Son taramalar yükleniyor…</div>';
  fetch('/api/jobs?limit=20').then(r=>r.json()).then(d=>{
    const rows=Array.isArray(d.jobs)?d.jobs:[];
    if(!rows.length){
      el.innerHTML='<div class="hero-empty">Henüz tamamlanmış tarama yok. Yeni bir tarama başlat; bittiğinde burada listelenir.</div>';
      return;
    }
    const fmtDate=(ts)=>{ if(!ts) return '-'; try{ return new Date(ts*1000).toLocaleString('tr-TR'); }catch(e){ return String(ts); } };
    const statusLabel=(s)=>({done:'Tamamlandı', error:'Hata', stopped:'Durduruldu', interrupted:'Yarıda kaldı', running:'Çalışıyor', pending:'Bekliyor'}[s]||s||'-');
    const statusBadge=(s)=>{ const cls=({done:'sev-good', error:'sev-error', stopped:'sev-warning', interrupted:'sev-warning', running:'sev-notice', pending:'sev-notice'}[s]||'sev-unknown'); return `<span class="badge ${cls}">${esc(statusLabel(s))}</span>`; };
    const head='<thead><tr><th>Bitiş</th><th>Domain</th><th>Durum</th><th>İlerleme</th><th>Job ID</th><th></th></tr></thead>';
    const body=rows.map(j=>{
      const id=j.job_id||'';
      const finished=fmtDate(j.finished_at||j.updated_at);
      const dom=j.domain||'-';
      const progress=(j.progress!=null?j.progress:'-')+'%';
      const status=statusBadge(j.status||'-');
      const action = (j.status==='done')
        ? `<button type="button" class="secondary" data-action="recent-open" data-job="${esc(id)}">Aç</button>`
        : '';
      return `<tr><td>${esc(finished)}</td><td>${esc(dom)}</td><td>${status}</td><td>${esc(progress)}</td><td><code>${esc(id.slice(0,12))}…</code></td><td>${action}</td></tr>`;
    }).join('');
    el.innerHTML='<div class="card"><div class="card-head"><h3>Son taramalar</h3><div class="hint">Sunucu yeniden başlasa bile burada listelenir. Tamamlanmışları "Aç" ile rapor ekranına çağırabilirsiniz.</div></div><div class="table-wrap"><table class="data-table">'+head+'<tbody>'+body+'</tbody></table></div></div>';
  }).catch(e=>{
    el.innerHTML='<div class="hero-empty">Liste alınamadı: '+esc(String(e.message||e))+'</div>';
  });
}

function openPersistedReport(jobId){
  if(!jobId) return;
  const el=document.getElementById('recentContent');
  if(el){
    const btn=el.querySelector(`[data-action="recent-open"][data-job="${jobId}"]`);
    if(btn){ btn.disabled=true; btn.textContent='Yükleniyor…'; }
  }
  fetch('/api/status/'+encodeURIComponent(jobId)).then(r=>r.json()).then(d=>{
    if(!d || !d.data){ alert('Bu işin raporu yüklenemedi.'); return; }
    state.lastResult = d.data;
    state.data = d.data;
    state.jobId = jobId;
    state.lastJobId = jobId;
    state.reportSub = 'report';
    if(typeof renderAll==='function') renderAll();
    showPage('report');
  }).catch(e=>alert('Rapor açılamadı: '+(e.message||e)));
}

function loadTeamPresetLibraryStatus(silent=false){fetch('/api/team-preset-library/status').then(r=>r.json()).then(d=>{state.teamPresetLibraryStatus=d; state.teamPresetLibraryManifest=d.manifest||null; renderTeamPresetLibraryStatus();}).catch(e=>{if(!silent) alert(e.message);});}
function renderTeamPresetLibraryStatus(){
  const el=document.getElementById('teamPresetLibraryContent'); if(!el) return;
  const data=state.teamPresetLibraryStatus||{};
  const counts=data.counts||{};
  const libraries=Object.values(state.teamPresetLibrary||{}).sort((a,b)=>String(b.updated_at||b.created_at||'').localeCompare(String(a.updated_at||a.created_at||'')));
  const currentProject=currentPresetProjectKey();
  const currentRows=libraries.filter(x=>!x.project_key || x.project_key===currentProject);
  const byProject={}; libraries.forEach(p=>{const k=p.project_key||'global'; byProject[k]=(byProject[k]||0)+1;});
  const libraryRows=libraries.map(p=>({'LIBRARY':textObj(p.name||p.id,p.id),'PROJECT':textObj(p.project_key||'global'),'PRESETS':metricObj(p.preset_count||safeRows(p.presets).length,'notice','Bundle içindeki preset sayısı'),'SOURCE':textObj(p.source||'-'),'UPDATED':textObj(p.updated_at||p.created_at||'-'),'ACTIONS':htmlObj(`<button type="button" class="secondary" data-action="team-preset-library-apply" data-key="${esc(p.id)}">Presetlere uygula</button> <button type="button" class="secondary" data-action="team-preset-library-delete" data-key="${esc(p.id)}">Sil</button>`)}));
  const projectRows=Object.entries(byProject).map(([project,count])=>({'PROJECT':textObj(project),'LIBRARIES':metricObj(count,'notice'),'CURRENT':badgeObj(project===currentProject?'good':'notice',project===currentProject?'Aktif':'Diğer')}));
  const checkRows=safeRows(data.checks).map(c=>({'STATUS':badgeObj(c.status==='pass'?'good':c.status==='warn'?'warning':'error',c.status||'-'),'CODE':textObj(c.code||'-'),'SEVERITY':textObj(c.severity||'-'),'DETAIL':textObj(c.detail||'-')}));
  el.innerHTML=`<div class="note"><strong></strong> Team Preset Library ve project-level shared views. Hazır ayarları proje/site bazlı paketler halinde kaydedip ekipte JSON olarak paylaşabilir, başka kurulumda içe aktarıp aktif tablo presetlerine uygulayabilirsin.</div>
    <div class="toolbar u-mt-12"><button type="button" class="pill active" data-action="team-preset-library-refresh">Yenile</button><button type="button" class="secondary" data-action="team-preset-library-save-current">Mevcut presetlerden library oluştur</button><button type="button" class="secondary" data-action="team-preset-library-export-json">Library JSON indir</button><button type="button" class="secondary" data-action="team-preset-library-import-json">Library JSON içe aktar</button><button type="button" class="secondary" data-action="team-preset-library-clear-all">Tüm library sil</button><a class="pill" href="/api/team-preset-library/manifest">Manifest JSON</a><a class="pill" href="/api/team-preset-library/export?format=md">Markdown</a><a class="pill" href="/api/team-preset-library/export?format=csv">CSV</a></div>
    <div class="card-grid u-mt-14"><div class="card"><h3>Skor</h3><div class="value">${esc(data.score??'-')}</div><div class="mini">${esc(data.summary||'-')}</div></div><div class="card"><h3>Library paketi</h3><div class="value">${esc(libraries.length)}</div><div class="mini">localStorage · secret içermez</div></div><div class="card"><h3>Aktif proje</h3><div class="value">${esc(currentRows.length)}</div><div class="mini mono">${esc(currentProject)}</div></div><div class="card"><h3>Aktif preset</h3><div class="value">${esc(Object.keys(state.tablePresets||{}).length)}</div><div class="mini">Hazır ayar havuzu</div></div><div class="card"><h3>Kontrol</h3><div class="value">${esc(counts.total||0)}</div><div class="mini">Pass ${esc(counts.pass||0)} · Fail ${esc(counts.fail||0)}</div></div></div>
    <div class="section"><div class="section-head"><h2>Team Preset Library</h2><div class="mini">Project-level shared view bundle listesi</div></div>${libraryRows.length?renderTable('team_preset_library',['LIBRARY','PROJECT','PRESETS','SOURCE','UPDATED','ACTIONS'],libraryRows):'<div class="card"><div class="muted">Henüz library paketi yok. “Mevcut presetlerden library oluştur” ile başla.</div></div>'}</div>
    <div class="section"><div class="section-head"><h2>Proje dağılımı</h2></div>${projectRows.length?renderTable('team_preset_library_projects',['PROJECT','LIBRARIES','CURRENT'],projectRows):'<div class="card"><div class="muted">Proje dağılımı yok.</div></div>'}</div>
    <div class="section"><div class="section-head"><h2>Kontroller</h2></div>${renderTable('team_preset_library_checks',['STATUS','CODE','SEVERITY','DETAIL'],checkRows)}</div>`;
}
function cellPlainText(value){
  if(value && typeof value==='object'){
    if(value.__type==='badge') return String(value.label||value.status||'');
    if(value.__type==='metric') return String(value.text??'');
    if(value.__type==='valueBadge') return `${value.value??''} ${value.label??''}`;
    if(value.__type==='link') return `${value.text||''} ${value.href||''}`;
    if(value.__type==='text') return String(value.text??'');
    if(value.__type==='html') return String(value.html||'').replace(/<[^>]+>/g,' ');
    return JSON.stringify(value);
  }
  return String(value??'');
}
function cellSortValue(v){
  if(v && typeof v==='object'){
    if(v.__type==='valueBadge' && v.value!==null && v.value!=='' && Number.isFinite(Number(v.value))) return Number(v.value);
    if(v.__type==='metric' && v.text!==null && v.text!=='' && Number.isFinite(Number(v.text))) return Number(v.text);
  }
  if(typeof v==='number' && Number.isFinite(v)) return v;
  const s=cellPlainText(v).trim(); const n=Number(s.replace(/\s*(ms|kb|%)$/i,'').replace(',','.'));
  return (s!=='' && s!=='-' && Number.isFinite(n)) ? n : s;
}
function compareCells(a,b){
  const A=cellSortValue(a), B=cellSortValue(b);
  if(typeof A==='number' && typeof B==='number') return A-B;
  if(typeof A==='number') return -1;
  if(typeof B==='number') return 1;
  if(A==='' || A==='-') return (B==='' || B==='-') ? 0 : 1;
  if(B==='' || B==='-') return -1;
  return String(A).localeCompare(String(B), 'tr', {numeric:true, sensitivity:'base'});
}
function applyTableViewState(tableKey, columns, rows){
  const key=tableViewKey(tableKey);
  const hidden=new Set(safeRows(state.tableHiddenColumns[key]).filter(Boolean));
  let visible=columns.filter(c=>!hidden.has(c));
  if(!visible.length) visible=columns.slice(0,1);
  const q=String((state.tableSearch||{})[key]||'').trim().toLowerCase();
  let filtered=safeRows(rows);
  if(q){
    filtered=filtered.filter(row=>columns.some(c=>cellPlainText(row[c]).toLowerCase().includes(q)));
  }
  const sort=state.tableSort?.[key];
  if(sort && sort.column){
    const dir=sort.dir==='desc'?-1:1;
    filtered=filtered.slice().sort((a,b)=>compareCells(a[sort.column], b[sort.column])*dir);
  }
  return {key, originalColumns:columns, visibleColumns:visible, rows:filtered, totalRows:safeRows(rows).length, query:q, hidden:[...hidden], sort:sort||null};
}
const COLUMN_LABELS_TR = {"URL": "URL", "HTTP": "HTTP", "DEPTH": "Derinlik", "TITLE": "Başlık", "META": "Meta", "WORDS": "Kelime", "SCHEMA": "Schema", "TTFB": "Yanıt (ms)", "CRAWL": "Tarama", "KAPSAM": "Kapsam", "INDEXABILITY": "İndekslenebilirlik", "ROBOTS": "Robots", "CANONICAL": "Canonical", "TARGET": "Hedef", "TARGET STATUS": "Hedef durumu", "HREFLANG": "Hreflang", "SOFT 404": "Soft 404", "SECTION": "Bölüm", "CONTROL": "Kontrol", "CONTROLS": "Kontroller", "SEVERITY": "Önem", "AFFECTED": "Etkilenen", "SAMPLE": "Örnek", "HOW TO FIX": "Nasıl düzeltilir", "ISSUE": "Bulgu", "ISSUES": "Bulgular", "SETTING": "Ayar", "VALUE": "Değer", "WHY": "Neden", "RANK": "Sıra", "PRIORITY": "Öncelik", "OWNER": "Sorumlu", "EFFORT": "Efor", "CODE": "Kod", "COUNT": "Adet", "FIRST ACTION": "İlk adım", "STATUS": "Durum", "SCORE": "Skor", "TOTAL": "Toplam", "PASS": "Geçti", "FAIL": "Bulgu var", "WARN": "Uyarı", "ERROR": "Hata", "SKIPPED": "Atlandı", "DISABLED": "Kapalı", "CHECKED": "Kontrol edilen", "DATE": "Tarih", "UPDATED": "Güncelleme", "CREATED": "Oluşturma", "DETAIL": "Ayrıntı", "DETAY": "Ayrıntı", "SOURCE": "Kaynak", "TYPE": "Tür", "METRIC": "Metrik", "MODULE": "Modül", "ROWS": "Satır", "COLUMNS": "Kolon", "TABLE": "Tablo", "TABLE KEY": "Tablo anahtarı", "SORT": "Sıralama", "EXPORT": "Dışa aktarma", "ACTIONS": "İşlemler", "RUN": "Çalıştırma", "AT": "Zaman", "QUERY": "Sorgu", "VERDICT": "Karar", "WORST": "En kötü", "H1 STATUS": "H1 durumu", "META STATUS": "Meta durumu", "TITLE STATUS": "Başlık durumu", "URL RISK": "URL riski", "KW DENSITY": "Anahtar kelime yoğunluğu", "CONTENT FIT": "İçerik uyumu", "H1↔TITLE": "H1↔Başlık", "MS": "ms", "HTML": "HTML", "N/A": "Uygulanmaz", "IMPRESSIONS": "Gösterim", "CLICKS": "Tıklama", "CTR": "TO", "POSITION": "Sıra", "POS": "Sıra", "BEST POS": "En iyi sıra", "KEYWORD": "Anahtar kelime", "KEYWORDS": "Anahtar kelimeler", "DEVICE": "Cihaz", "COUNTRY": "Ülke", "ENGINE": "Arama motoru", "INTENT": "Niyet", "VOL": "Hacim", "TOP KW": "En iyi kelime", "CANNIBAL": "Yamyamlık", "BACKLINKS": "Backlink", "REF DOMAINS": "Yönlendiren alan adı", "AUTHORITY": "Otorite", "AUTH AVG": "Ort. otorite", "FOLLOW": "Follow", "LOST": "Kaybedilen", "ANCHOR": "Bağlantı metni", "SESSIONS": "Oturum", "USERS": "Kullanıcı", "GA4 VIEWS": "GA4 görüntüleme", "HITS": "İstek", "BOT HITS": "Bot isteği", "LOG HITS": "Log isteği", "HUMAN": "İnsan", "GOOGLEBOT": "Googlebot", "SEARCHBOT": "Arama botu", "LAST BOT": "Son bot", "TOP BOT": "En sık bot", "LOG 4XX/5XX": "Log 4xx/5xx", "INSPECTION": "URL denetimi", "GOOGLE CANONICAL": "Google canonical", "COVERAGE": "Kapsam", "LOAD": "Yükleme", "SIZE": "Boyut", "BOYUT": "Boyut", "PATH": "Yol", "LABEL": "Etiket", "NOTE": "Not", "NOT": "Not", "KIND": "Tür", "PROFILE": "Profil", "PROFILES": "Profiller", "PROJECT": "Proje", "SEGMENT": "Segment", "SEGMENTS": "Segmentler", "SITE": "Site", "SITES": "Siteler", "SCOPE": "Kapsam", "LIMIT": "Sınır", "MODE": "Mod", "DEFAULT": "Varsayılan", "PROGRESS": "İlerleme", "ITEMS": "Öğeler", "PAGES": "Sayfalar", "JOB": "İş", "ID": "Kimlik", "PACK": "Paket", "DURATION": "Süre", "LAST RUN": "Son çalışma", "LAST": "Son", "CURRENT": "Şimdiki", "DELTA": "Fark", "PERCENT": "Yüzde", "RISK": "Risk", "AVG SCORE": "Ort. skor", "A11Y": "Erişilebilirlik", "RENDER": "Render", "SELECTOR": "Seçici", "CHECK": "Kontrol", "FEATURE": "Özellik", "INTEGRATION": "Entegrasyon", "EXISTS": "Var mı", "HIDDEN": "Gizli", "SAVED": "Kaydedildi", "PRESET": "Hazır ayar", "PRESETS": "Hazır ayarlar", "LIBRARY": "Kütüphane", "LIBRARIES": "Kütüphaneler", "AREA": "Alan", "ADET": "Adet", "DOMAIN": "Alan adı", "Domain": "Alan adı", "HOST": "Sunucu", "LINES": "Satır", "FILES": "Dosyalar", "HASH": "Özet", "SHA256": "SHA256", "PACKAGE": "Paket", "ASSET": "Varlık", "ROUTES": "Rotalar", "RAW": "Ham", "GZIP": "Gzip", "JS RAW": "JS ham", "JS GZIP": "JS gzip", "BACKUP": "Yedek", "BATCH": "Toplu iş", "CRASH": "Çökme", "E/W/N": "K/U/B", "DECL": "Bildirim", "SEARCH": "Arama", "TOP": "En üst", "UYARI": "Uyarı", "HATA": "Hata", "BİLGİ": "Bilgi", "BİTİŞ": "Bitiş", "Job ID": "İş kimliği", "Mixed Count": "Karışık içerik", "VERSION/ERROR": "Sürüm/hata", "FOLLOW/NOFOLLOW": "Follow/nofollow", "AI": "Yapay zekâ", "SKOR AİLESİ": "Skor ailesi", "NE YAPILIR": "Ne yapılır", "NE İŞE YARAR": "Ne işe yarar"};
function colLabel(c){ const s=String(c??''); return COLUMN_LABELS_TR[s] || (/^[A-Z0-9 /&()-]+$/.test(s) && s.length>3 ? s.charAt(0)+s.slice(1).toLowerCase() : s); }
function renderTableToolbar(tableKey, columns, view){
  const key=view.key;
  const saved=state.tableSavedViews?.[key]||null;
  const hidden=new Set(view.hidden||[]);
  const q=(state.tableSearch||{})[key]||'';
  const colChecks=columns.map(c=>`<label class="table-view-check"><input type="checkbox" data-action="tv-col-toggle" data-table-key="${esc(key)}" data-column="${esc(c)}" ${hidden.has(c)?'':'checked'}> ${esc(colLabel(c))}</label>`).join('');
  const sortOptions=['<option value="">Sıralama yok</option>'].concat(columns.map(c=>`<option value="${esc(c)}" ${view.sort?.column===c?'selected':''}>${esc(colLabel(c))}</option>`)).join('');
  return `<div class="table-view-toolbar" data-table-key="${esc(key)}"><div class="table-view-left"><input class="table-view-search" data-action="tv-search" data-table-key="${esc(key)}" value="${esc(q)}" placeholder="Tabloda ara…"><span class="hint">${esc(view.rows.length)} / ${esc(view.totalRows)} satır · ${esc(view.visibleColumns.length)} / ${esc(columns.length)} kolon</span></div><div class="table-view-right"><select class="table-view-sort" data-action="tv-sort" data-table-key="${esc(key)}">${sortOptions}</select><button type="button" class="secondary" data-action="tv-sort-dir" data-table-key="${esc(key)}">${view.sort?.dir==='desc'?'↓':'↑'}</button><details class="table-view-menu"><summary>Kolonlar</summary><div class="table-view-menu-panel">${colChecks}</div></details><details class="table-view-menu"><summary>Dışa aktar</summary><div class="table-view-menu-panel tv-actions"><button type="button" class="secondary" data-action="tv-export-csv" data-table-key="${esc(key)}">CSV</button><button type="button" class="secondary" data-action="tv-export-json" data-table-key="${esc(key)}">JSON</button><button type="button" class="secondary" data-action="tv-export-md" data-table-key="${esc(key)}">Markdown</button></div></details><details class="table-view-menu"><summary>Görünüm</summary><div class="table-view-menu-panel tv-actions"><button type="button" class="secondary" data-action="tv-save-view" data-table-key="${esc(key)}">Görünümü kaydet</button><button type="button" class="secondary" data-action="tv-apply-view" data-table-key="${esc(key)}" ${saved?'':'disabled'}>Kayıtlı görünümü uygula</button><button type="button" class="secondary" data-action="tv-save-preset" data-table-key="${esc(key)}">Hazır ayar olarak kaydet</button><button type="button" class="secondary" data-action="tv-apply-preset" data-table-key="${esc(key)}" ${tablePresetListForKey(key).length?'':'disabled'}>Hazır ayarı uygula</button><button type="button" class="secondary" data-action="tv-reset-view" data-table-key="${esc(key)}">Sıfırla</button></div></details></div></div>`;
}
function saveTableView(key){
  key=tableViewKey(key); state.tableSavedViews[key]={hidden:safeRows(state.tableHiddenColumns[key]), sort:state.tableSort?.[key]||null, saved_at:new Date().toISOString()}; persistTableViewState(); renderAll();
}
function applySavedTableView(key){
  key=tableViewKey(key); const saved=state.tableSavedViews?.[key]; if(!saved) return; state.tableHiddenColumns[key]=safeRows(saved.hidden); if(saved.sort) state.tableSort[key]=saved.sort; else delete state.tableSort[key]; persistTableViewState(); renderAll();
}
function resetTableView(key){
  key=tableViewKey(key); delete state.tableHiddenColumns[key]; delete state.tableSearch[key]; delete state.tableSort[key]; delete state.virtualTableWindows[key]; persistTableViewState(); renderAll();
}

function exportFilenameForTable(key, format){
  const stamp=new Date().toISOString().replace(/[:.]/g,'-').slice(0,19);
  const safe=String(key||'table').replace(/[^a-z0-9_-]+/gi,'_').slice(0,80)||'table';
  return `${safe}-filtered-export-${stamp}.${format}`;
}
function tableExportPlainRows(columns, rows){
  return safeRows(rows).map(row=>{
    const out={};
    for(const col of columns){ out[col]=cellPlainText(row[col]); }
    return out;
  });
}
function csvEscape(value){
  const s=String(value??'');
  return /[",\n\r;]/.test(s) ? `"${s.replace(/"/g,'""')}"` : s;
}
function tableRowsToCsv(columns, rows){
  const lines=[columns.map(csvEscape).join(',')];
  for(const row of rows){ lines.push(columns.map(c=>csvEscape(row[c])).join(',')); }
  return lines.join('\n')+'\n';
}
function tableRowsToJson(key, columns, rows, meta={}){
  return JSON.stringify({table_key:key, exported_at:new Date().toISOString(), columns, row_count:rows.length, meta, rows}, null, 2);
}
function tableRowsToMarkdown(columns, rows){
  const clean=v=>String(v??'').replace(/\|/g,'\\|').replace(/\r?\n/g,' ');
  const head=`| ${columns.map(clean).join(' | ')} |`;
  const sep=`| ${columns.map(()=> '---').join(' | ')} |`;
  const body=rows.map(row=>`| ${columns.map(c=>clean(row[c])).join(' | ')} |`);
  return [head,sep,...body].join('\n')+'\n';
}
function exportVisibleTable(key, format){
  key=tableViewKey(key);
  const item=state.tableExportRegistry?.[key];
  if(!item){alert('Bu tablo için export snapshot bulunamadı. Sayfayı yeniden açıp tabloyu render et.'); return;}
  const columns=safeRows(item.columns);
  const rows=tableExportPlainRows(columns, item.rows);
  const meta={query:item.query||'', hidden:item.hidden||[], sort:item.sort||null, total_rows:item.totalRows||rows.length, visible_columns:columns.length};
  let text='', type='text/plain', ext=format;
  if(format==='csv'){ text=tableRowsToCsv(columns, rows); type='text/csv;charset=utf-8'; ext='csv'; }
  else if(format==='json'){ text=tableRowsToJson(key, columns, rows, meta); type='application/json;charset=utf-8'; ext='json'; }
  else { text=`# Filtered Export — ${key}

- Export: ${new Date().toISOString()}
- Satır: ${rows.length} / ${meta.total_rows}
- Kolon: ${columns.length}
- Arama: ${meta.query || '-'}

`+tableRowsToMarkdown(columns, rows); type='text/markdown;charset=utf-8'; ext='md'; }
  state.tableExportLast={key,format:ext,row_count:rows.length,column_count:columns.length,exported_at:new Date().toISOString(),query:meta.query};
  downloadBlob(new Blob([text], {type}), exportFilenameForTable(key, ext));
  renderTableExportStatus();
}

function virtualTableKey(tableKey, columns, total){return `${tableKey}:${columns.join('|')}:${total}`;}
function renderTableRows(tableKey, columns, rows){
  const html = [`<div class="table-wrap"><table><thead><tr>${columns.map(c=>`<th title="${esc(headerTip(tableKey,c))}">${esc(colLabel(c))}</th>`).join('')}</tr></thead><tbody>`];
  for(const row of rows){
    html.push('<tr>');
    for(const c of columns){ html.push(`<td>${renderCell(tableKey, c, row[c])}</td>`); }
    html.push('</tr>');
  }
  html.push('</tbody></table></div>');
  return html.join('');
}
function renderVirtualTable(tableKey, columns, rows, view=null){
  const data = safeRows(rows); if(!data.length) return `<div class="card"><div class="muted">Veri bulunamadı.</div></div>`;
  const threshold = Number(localStorage.getItem('seoAuditVirtualThreshold') || state.virtualTableThreshold || 150);
  const pageSize = Number(localStorage.getItem('seoAuditVirtualPageSize') || state.virtualTableDefaultPageSize || 100);
  const vkey = virtualTableKey(view?.key || tableKey, columns, data.length);
  if(data.length <= threshold) return renderTableRows(tableKey, columns, data);
  const currentLimit = Math.min(data.length, Number(state.virtualTableWindows[vkey] || pageSize));
  const shown = data.slice(0, currentLimit);
  const pct = Math.round((shown.length / data.length) * 100);
  return `<div class="virtual-table-meta" data-vkey="${esc(vkey)}"><div><strong>Sanal tablo</strong> · ${esc(shown.length)} / ${esc(data.length)} satır gösteriliyor. İlk DOM yükü sınırlanır; export verisi etkilenmez.</div><div class="toolbar"><button type="button" class="secondary" data-action="vt-more" data-key="${esc(vkey)}">+${esc(pageSize)}</button><button type="button" class="secondary" data-action="vt-all" data-key="${esc(vkey)}">Tümünü göster</button><button type="button" class="secondary" data-action="vt-reset" data-key="${esc(vkey)}">Sıfırla</button></div><div class="virtual-progress"><progress max="100" value="${esc(pct)}">${esc(pct)}%</progress><span>${esc(pct)}%</span></div></div>${renderTableRows(tableKey, columns, shown)}`;
}
function renderTable(tableKey, columns, rows){
  const originalRows = safeRows(rows);
  const view = applyTableViewState(tableKey, columns, originalRows);
  const toolbar = renderTableToolbar(tableKey, columns, view);
  const body = renderVirtualTable(tableKey, view.visibleColumns, view.rows, view);
  state.tableExportRegistry[view.key]={tableKey, columns:view.visibleColumns.slice(), rows:view.rows.slice(), totalRows:view.totalRows, query:view.query, hidden:view.hidden, sort:view.sort, updated_at:new Date().toISOString()};
  return `<div class="table-view-shell" data-table-key="${esc(view.key)}">${toolbar}${body}</div>`;
}
function renderSubtabs(containerId, tabs, current, action){const el=document.getElementById(containerId); if(!el) return; el.innerHTML=tabs.map(([key,label])=>`<button type="button" class="subtab ${key===current?'active':''}" data-action="${action}" data-key="${key}">${label}</button>`).join('');}
function showPage(id){
  if(id==='audit'||id==='seo') id='findings';
  if(id==='charts') id='dashboard';
  if(id==='recent'){ state.reportSub='history'; id='report'; }
  state.currentPage=id;
  document.querySelectorAll('.page').forEach(p=>p.classList.remove('active'));
  const page=document.getElementById(id); if(page) page.classList.add('active');
  document.querySelectorAll('.main-tabs .tab').forEach(t=>t.classList.toggle('active', t.dataset.page===id));
  const activeNav=document.querySelector(`.main-tabs [data-page="${id}"]`);
  const title=document.getElementById('workspaceTitle');
  const subtitle=document.getElementById('workspaceSubtitle');
  if(title) title.textContent=activeNav?.dataset.title || activeNav?.textContent?.trim() || 'SEO Audit Core';
  if(subtitle) subtitle.textContent=activeNav?.dataset.subtitle || 'Yerel SEO denetim merkezi';
  document.body.classList.remove('sidebar-open');
  ensureRouteModule(id);
  const tools=document.querySelector('.nav-tools'); if(tools){ const isTool=!!tools.querySelector(`[data-page="${id}"]`); tools.querySelector('summary')?.classList.toggle('active', isTool); tools.removeAttribute('open'); }
  if(id==='findings') renderFindings();
  if(id==='actions') renderActions();
  if(id==='pages') renderPagesPage();
  if(id==='report') renderReportPage();
  if(id==='siteindex') renderSiteIndex();
  if(id==='indexnow') loadIndexNowStatus();
  window.scrollTo({top:0,behavior:'smooth'});
}
function setControlPanel(key){const panelKey=key||'crawl';document.querySelectorAll('.control-panel').forEach(p=>p.classList.toggle('active', p.dataset.panel===panelKey));document.querySelectorAll('.control-tab').forEach(t=>t.classList.toggle('active', t.dataset.controlPanel===panelKey));}
function setProjectTab(key){state.projectSub=key; renderSubtabs('projectSubtabs', projectTabs, state.projectSub, 'project-subtab'); renderProjects();}
function setBatchTab(key){state.batchSub=key; renderSubtabs('batchSubtabs', batchTabs, state.batchSub, 'batch-subtab'); renderBatchQueue();}
function setAuditTab(key){state.auditSub=key; renderSubtabs('auditSubtabs', auditTabs, state.auditSub, 'audit-subtab'); renderAudit();}
function setSeoTab(key){state.seoSub=key; renderSubtabs('seoSubtabs', seoTabs, state.seoSub, 'seo-subtab'); renderSEO();}
function setPsTab(key){state.psSub=key; renderSubtabs('psSubtabs', psTabs, state.psSub, 'ps-subtab'); renderPagespeed();}
function setSettingsTab(key){state.settingsSub=key; renderSubtabs('settingsSubtabs', settingsTabs, state.settingsSub, 'settings-subtab'); renderSettings();}
function chartHelpers(){return {groupResultType, controlStatusForItem, indexabilityMeta, titleLenRule, metaLenRule, ttfbRule, depthRule, htmlKbRule, statusCodeRule, downloadBlob};}
function renderCharts(){
  const el=document.getElementById('chartsContent'); if(!el) return;
  renderSubtabs('chartsSubtabs', chartsTabs, state.chartsSub, 'charts-subtab');
  if(!state.data){ el.className='hero-empty'; el.textContent='Önce denetim başlatın; grafikler tarama bittiğinde burada oluşur.'; return; }
  Promise.all([ensureControlRegistry(), Promise.resolve(ensureRouteModule('charts'))]).then(([registry, info])=>{
    const mod=info&&info.module;
    if(!mod||typeof mod.render!=='function'){ el.className='hero-empty'; el.textContent='Grafik modülü yüklenemedi'+(info&&info.error?': '+info.error:'.'); return null; }
    return mod.render({el, state, sub:state.chartsSub, registry:Array.isArray(registry)?registry:CONTROL_REGISTRY, edition:document.body.dataset.edition||'core', setSub:setChartsTab, helpers:chartHelpers()});
  }).catch(err=>{ el.className='hero-empty'; el.textContent='Grafikler oluşturulamadı: '+(err&&err.message||err); });
}
function setChartsTab(key){state.chartsSub=key; renderCharts();}
const FINDINGS_MAP = {
  'Genel': [['v:findings','Bulgu grafikleri'],['list','Bulgu listesi'],['a:compare','Tarama karşılaştırma']],
  'Teknik': [['a:discovery','Keşif'],['a:indexability','İndeksleme'],['a:architecture','Mimari'],['a:technical','Teknik'],['a:links','Link gezgini'],['a:segments','Segmentler']],
  'İçerik': [['s:onpage','On-Page'],['s:head','Head etiketleri'],['s:internal','İç linkler'],['s:content','İçerik'],['a:contenthealth','İçerik sağlığı'],['s:semantic','Semantik'],['s:structured','Yapılandırılmış veri'],['s:images','Görseller'],['s:international','Uluslararası']],
  'Kullanıcı ve güven': [['a:a11y','Erişilebilirlik'],['a:ux','UX ve semantik'],['v:performance','Performans'],['v:trust','Güvenlik ve güven']]
};
function findingsGroups(){
  const known=new Set(Object.values(FINDINGS_MAP).flat().map(x=>x[0]));
  const skip=new Set(['s:accessibility']);
  const extra=[...auditTabs.map(([k,l])=>['a:'+k,l]), ...seoTabs.map(([k,l])=>['s:'+k,l])].filter(([k])=>!known.has(k)&&!skip.has(k));
  const groups=Object.entries(FINDINGS_MAP).map(([g,items])=>[g, items.filter(([k])=>k[0]!=='a'||auditTabs.some(t=>'a:'+t[0]===k)).filter(([k])=>k[0]!=='s'||seoTabs.some(t=>'s:'+t[0]===k))]);
  if(extra.length) groups.push(['Diğer', extra]);
  return groups;
}
function famLabel(k){return ({technical_seo:'SEO ve İndeksleme',content_quality:'İçerik Kalitesi',accessibility:'Erişilebilirlik',security_privacy:'Güvenlik ve Gizlilik',on_page_seo:'On-Page SEO'})[k]||k||'-';}
function evLabel(k){return ({deterministic:'Kesin teknik kanıt',heuristic:'Sezgisel sinyal',derived_metric:'Türetilmiş ölçüm',measurement:'Ölçüm',external_api:'Harici veri',manual:'Manuel inceleme'})[k]||k||'-';}
const SEC_TR = {"General": "Genel", "Links": "Linkler", "Status Codes": "Durum kodları", "Accessibility": "Erişilebilirlik", "Discovery": "Keşif", "Content": "İçerik", "Privacy / Trust": "Gizlilik / güven", "Privacy": "Gizlilik", "Trust": "Güven", "Architecture": "Mimari", "Semantic": "Semantik", "Security": "Güvenlik", "Caching": "Önbellek", "Server": "Sunucu", "International": "Uluslararası", "Image SEO": "Görsel SEO", "Indexing": "İndeksleme", "Freshness": "Güncellik", "Structured Data": "Yapılandırılmış veri", "Redirects": "Yönlendirmeler", "Crawler": "Tarayıcı", "Access": "Erişim", "Pagespeed": "Performans", "Performance": "Performans", "Metrics": "Metrikler", "Integrations": "Entegrasyonlar", "Analytics": "Analitik", "Rendered HTML": "Render edilmiş HTML", "Authority / SERP": "Otorite / SERP", "Backlinks": "Backlink", "Rank Tracking": "Sıralama takibi", "Security / Privacy": "Güvenlik / gizlilik", "AI Trust Audit": "Yapay zekâ güven denetimi", "Other": "Diğer", "Diğer": "Diğer"};
function secLabel(s){ const t=String(s??''); return SEC_TR[t] || t; }
function secPath(s){ const t=String(s??''); return SEC_TR[t] || t.split(' / ').map(x=>SEC_TR[x]||x).join(' / '); }
const reportTabs = [['report','Rapor ve dışa aktarma'],['trend','Trend ve karşılaştırma'],['history','Geçmiş taramalar']];
function renderViewInto(id, sub){
  const el=document.getElementById(id); if(!el) return;
  if(!state.data){ el.className='hero-empty'; el.textContent='Önce denetim başlatın; bu ekran tarama bittiğinde dolar.'; return; }
  Promise.all([ensureControlRegistry(), Promise.resolve(ensureRouteModule('charts'))]).then(([registry, info])=>{
    const mod=info&&info.module;
    if(!mod||typeof mod.render!=='function'){ el.className='hero-empty'; el.textContent='Görünüm modülü yüklenemedi'+(info&&info.error?': '+info.error:'.'); return null; }
    return mod.render({el, state, sub, embedded:sub!=='overview', registry:Array.isArray(registry)?registry:CONTROL_REGISTRY, edition:document.body.dataset.edition||'core', setSub:goTo, helpers:chartHelpers()});
  }).catch(err=>{ el.className='hero-empty'; el.textContent='Görünüm oluşturulamadı: '+(err&&err.message||err); });
}
function goTo(t){
  t=String(t||'');
  if(t==='actions'||t==='pages') return showPage(t);
  if(t==='trend'){ state.reportSub='trend'; return showPage('report'); }
  if(t.startsWith('issue:')){ state.issueCode=t.slice(6); state.reportFilter='all'; state.findingsSub='list'; return showPage('findings'); }
  const map={findings:'v:findings', performance:'v:performance', trust:'v:trust'};
  if(map[t]){ state.findingsSub=map[t]; return showPage('findings'); }
}
function renderFindingsSubtabs(){
  const el=document.getElementById('findingsSubtabs'); if(!el) return;
  el.innerHTML=findingsGroups().map(([g,items])=>`<div class="ftab-group"><span class="ftab-label">${esc(g)}</span>${items.map(([k,l])=>`<button type="button" class="subtab ${k===state.findingsSub?'active':''}" data-action="findings-subtab" data-key="${esc(k)}">${esc(l)}</button>`).join('')}</div>`).join('');
}
function renderFindings(){
  renderFindingsSubtabs();
  const sub=state.findingsSub||'v:findings';
  const show=(id,on)=>document.getElementById(id)?.classList.toggle('is-hidden',!on);
  show('findingsViews', sub.startsWith('v:')); show('issueListContent', sub==='list'); show('auditContent', sub.startsWith('a:')); show('seoContent', sub.startsWith('s:'));
  if(sub.startsWith('v:')) renderViewInto('findingsViews', sub.slice(2));
  else if(sub==='list') renderIssueList();
  else if(sub.startsWith('a:')){ state.auditSub=sub.slice(2); renderAudit(); }
  else if(sub.startsWith('s:')){ state.seoSub=sub.slice(2); renderSEO(); }
}
function setFindingsTab(key){ state.findingsSub=key; renderFindings(); }
function renderActions(){
  const el=document.getElementById('actionsContent'); if(!el) return;
  renderViewInto('actionsContent','actions');
}
function renderPagesTable(){
  const el=document.getElementById('pagesTable'); const d=state.data; if(!el) return;
  if(!d){ el.innerHTML=''; return; }
  const pages=d.pages||[];
  const pageRows=pages.map(p=>{
    const http=statusCodeRule(p.status_code),depth=depthRule(p.depth),t=titleLenRule(p.title_length,p),m=metaLenRule(p.meta_description_length,p),soft=p.soft_404_likely?badgeObj('error','Şüpheli',p.soft_404_reason||'Soft 404 sinyali'):badgeObj('good','Temiz','Soft 404 sinyali yok'),schema=schemaRule(p.schema_jsonld_count,p.schema_microdata_count),ttfb=ttfbRule(p.load_time_ms);
    const crawlStatus=p.crawl_status==='error'?badgeObj('error',p.crawl_error_type||'error',p.crawl_error_detail||p.notes||'Crawl hatası'):badgeObj('measurement',p.crawl_source||'fetched',`Tarama kaynağı · Fetch: ${p.crawl_fetch_ms??p.load_time_ms??'-'} ms`);
    const contentStatus=p.low_content_signal?'manual_review':'measurement';
    return {'URL':linkObj(p.final_url||p.url),'CRAWL':crawlStatus,'HTTP':metricObj(http.label,http.status,http.tip),'DEPTH':metricObj(p.depth,depth.status,depth.tip),'TITLE':valueBadgeObj(p.title_length||0,t.status,t.label,t.tip),'META':valueBadgeObj(p.meta_description_length||0,m.status,m.label,m.tip),'WORDS':metricObj(p.word_count_main||0,'measurement',`Sayfa türü: ${p.page_type||'generic'} · inceleme eşiği: ${p.content_word_floor||'-'}`),'KAPSAM':badgeObj(contentStatus,p.low_content_signal?'İncele':'Ölçüm',p.low_content_signal?'Sayfa türüne göre düşük kapsam sinyali':'Kelime sayısı problem iddiası değildir.'),'SOFT 404':soft,'SCHEMA':valueBadgeObj((p.schema_jsonld_count||0)+(p.schema_microdata_count||0),schema.status,schema.label,'Yalnız sayfa türüne uygun schema bağlamında yorumlanır.'),'TTFB':metricObj(p.load_time_ms??'-',ttfb.status,ttfb.tip)};
  });
  el.innerHTML=`<div class="section slim-section"><div class="section-head"><h2>Tüm URL'ler</h2><div class="mini">Aranabilir, sıralanabilir ve dışa aktarılabilir tablo.</div></div>${renderTable('general',['URL','CRAWL','HTTP','DEPTH','TITLE','META','WORDS','KAPSAM','SOFT 404','SCHEMA','TTFB'],pageRows)}</div>`;
}
function renderPagesPage(){ renderViewInto('pagesViews','pages'); renderPagesTable(); }
function renderTrend(){
  const el=document.getElementById('trendContent'); const d=state.data; if(!el) return;
  if(!d){ el.innerHTML='<div class="hero-empty">Önce denetim başlatın.</div>'; return; }
  const report=d.report||{};
  el.innerHTML=`<div id="trendViews"></div>${renderHistoryPanel(report.history_compare||{}, report.history_recent_runs||[])}`;
  renderViewInto('trendViews','trend');
}
function renderReportPage(){
  renderSubtabs('reportSubtabs', reportTabs, state.reportSub, 'report-subtab');
  const sub=state.reportSub||'report';
  const show=(id,on)=>document.getElementById(id)?.classList.toggle('is-hidden',!on);
  show('reportContent', sub==='report'); show('trendContent', sub==='trend'); show('recentContent', sub==='history');
  if(sub==='report') renderReport(); else if(sub==='trend') renderTrend(); else renderRecentReports();
}
function setReportTab(key){ state.reportSub=key; renderReportPage(); }
function renderReport(){
  const d=state.data; const el=document.getElementById('reportContent'); if(!el||!d) return;
  el.className='';
  const report=d.report||{};
  const jobId=state.jobId||state.lastJobId||'';
  const j=encodeURIComponent(jobId);
  const exportBar=jobId?`<div class="toolbar"><a class="pill active" href="/api/export/${j}">JSON (tam veri)</a><a class="pill" href="/api/export/${j}?format=md">Markdown rapor</a><a class="pill" href="/api/export/${j}?format=csv&kind=issues">Bulgular CSV</a><a class="pill" href="/api/export/${j}?format=csv&kind=tasks">Görevler CSV</a><a class="pill" href="/api/export/${j}?format=csv&kind=pages">Sayfalar CSV</a><a class="pill" href="/api/export/${j}?format=csv&kind=images">Görseller CSV</a></div>`:'<div class="mini">Dışa aktarma bağlantıları için bir tarama çalıştırın veya “Geçmiş taramalar” listesinden bir rapor açın.</div>';
  const decision=[
    metricCard('Yayın kararı',report.publish_status||'-',textSeverity(report.publish_status||''),'Bloklayıcı teknik sorunlar ve SEO/İndeksleme skoru.',`Risk: ${esc(report.risk_level||'-')}`),
    metricCard('Bloklayıcı',safeRows(report.blocking_issues).length,inverseSeverity(safeRows(report.blocking_issues).length,0,1),'Genel puandan bağımsız yayın engelleri.',safeRows(report.blocking_issues).slice(0,3).map(esc).join(' · ')||'Yok'),
    metricCard('Skor güveni',report.score_confidence||'-',report.score_confidence==='yüksek'?'good':report.score_confidence==='orta'?'warning':'neutral','Tarama kapsamına göre puanların güven düzeyi.'),
    metricCard('Manuel / ölçüm',`${report.manual_reviews||0}/${report.measurements||0}`,'neutral','Puanı düşürmeyen manuel inceleme ve salt ölçüm sonuçları.')
  ].join('');
  el.innerHTML=`<div class="section slim-section"><div class="section-head"><h2>Yayın kararı</h2><div class="mini">Genel özet ${esc(report.health_score??'-')} yalnız eski raporlarla uyumluluk için tutulur.</div></div><div class="metric-grid metric-grid-4">${decision}</div></div><div class="section slim-section"><div class="section-head"><h2>Dışa aktarma</h2><div class="mini">Raporu ve tabloları dosya olarak indirin.</div></div>${exportBar}</div>${renderCoverageMatrix()}`;
}

function allIssueGroups(){ return safeRows(state.data?.issue_groups); }
function issueGroupMap(){ const map={}; for(const g of allIssueGroups()){ map[g.code]=g; } return map; }
function controlRunState(){ return state.data?.report?.control_run_state || {}; }
function controlRunItems(){ return safeRows(controlRunState().items); }
function controlRunFamilies(){ return controlRunState().families || {}; }
function controlRunSummary(){ return controlRunState().summary || {}; }
function runStatusLabel(status){return ({pass:'Çalıştı / temiz',fail:'Çalıştı / bulgu var',skipped:'Atlandı',disabled:'Kapalı',not_available:'Ulaşılamadı',unknown:'Bilinmiyor'})[status]||status||'Bilinmiyor';}
function runStatusToBadgeStatus(status){return ({pass:'good',fail:'error',skipped:'notice',disabled:'disabled',not_available:'warning',unknown:'unknown'})[status]||'unknown';}
function controlFamilyForItem(item){
  const cat=String(item?.category||''); const sec=String(item?.section||''); const code=String(item?.code||'');
  if(code.startsWith('llm_') || sec==='AI Trust Audit') return 'llm';
  if(sec==='Rendered HTML') return 'render';
  if(sec==='Accessibility') return 'accessibility';
  if(sec.includes('Security') || sec.includes('Privacy')) return 'security';
  if(sec==='Metrics' || code==='bad_metrics') return 'pagespeed_api';
  if(sec==='Integrations' || code.startsWith('gsc_') || code==='google_integration_errors') return 'gsc';
  if(sec==='Analytics' || sec==='Performance') return 'analytics';
  if(sec.includes('Authority') || sec.includes('Backlinks') || sec.includes('Rank Tracking') || sec==='Authority / SERP') return 'authority';
  if(sec==='Sitemap') return 'sitemap';
  if(sec==='Crawler' || sec==='Access' || sec==='Status Codes' || sec==='Redirects') return 'crawl';
  return 'static';
}
function controlStatusForItem(item){
  if(item && item.active===false) return {runStatus:'disabled',uiStatus:'disabled',label:'Kapalı',tip:item.action||'Bu kontrol Core 1.3 politikasında devre dışıdır.'};
  const hit = issueGroupByCode(item.code);
  if(hit){return {runStatus:'fail', uiStatus:hit.severity||'warning', label:statusLabel(hit.severity), tip:`${hit.title||item.title} · ${hit.count||0} kayıt`, issue:hit};}
  const famKey = controlFamilyForItem(item);
  const fam = controlRunFamilies()[famKey] || controlRunFamilies().static || {status:'pass', reason:'Statik HTML kontrolü çalıştı.'};
  const runStatus = fam.status || 'unknown';
  return {runStatus, uiStatus:runStatusToBadgeStatus(runStatus), label:runStatusLabel(runStatus), tip:fam.reason || fam.status_label || item.title, family:famKey};
}
function countControlStatuses(controls){
  const out={pass:0,fail:0,skipped:0,disabled:0,not_available:0,unknown:0,checked:0,total:safeRows(controls).length};
  for(const item of safeRows(controls)){
    const st=controlStatusForItem(item).runStatus || 'unknown';
    out[st]=(out[st]||0)+1;
    if(st==='pass' || st==='fail') out.checked+=1;
  }
  return out;
}
function areaConfig(pageKey, subKey){ return (CONTROL_AREAS[pageKey]||{})[subKey] || {label:subKey, sections:[]}; }
function controlsForArea(pageKey, subKey){
  const cfg = areaConfig(pageKey, subKey);
  return CONTROL_REGISTRY.filter(item => cfg.sections.some(([cat,sec]) => item.category===cat && item.section===sec));
}
function issuesForArea(pageKey, subKey){
  const codes = new Set(controlsForArea(pageKey, subKey).map(item => item.code));
  return allIssueGroups().filter(g => codes.has(g.code));
}
function renderAreaOverview(pageKey, subKey){
  const controls = controlsForArea(pageKey, subKey);
  const issues = issuesForArea(pageKey, subKey);
  const counts = countControlStatuses(controls);
  const errors = issues.filter(g=>groupResultType(g)==='critical').length;
  const warnings = issues.filter(g=>groupResultType(g)==='warning').length;
  const manuals = issues.filter(g=>groupResultType(g)==='manual_review').length;
  const notices = issues.filter(g=>groupResultType(g)==='information').length;
  const measurements = issues.filter(g=>groupResultType(g)==='measurement').length;
  return `<div class="card-grid u-mt-14 u-mb-12">
    <div class="card"><h3>Bu görünümdeki kontrol</h3><div class="value">${esc(counts.total)}</div><div class="mini">Backend registry + çalışma durumu · ${esc(state.controlRegistrySource||'backend')}</div></div>
    <div class="card"><h3>Çalışan kontrol</h3><div class="value">${esc(counts.checked)}/${esc(counts.total)}</div><div class="mini">Geçti + aktif bulgu</div></div>
    <div class="card"><h3>Geçti / bulgu</h3><div class="value">${esc(counts.pass)} / ${esc(counts.fail)}</div><div class="mini">Bulgu yoksa ve mod çalıştıysa “geçti” sayılır</div></div>
    <div class="card"><h3>Atlandı / Kapalı / N/A</h3><div class="mini">${badgeHtml(runStatusToBadgeStatus('skipped'), counts.skipped, 'Atlanan kontrol')} ${badgeHtml(runStatusToBadgeStatus('disabled'), counts.disabled, 'Kapalı kontrol')} ${badgeHtml(runStatusToBadgeStatus('not_available'), counts.not_available, 'API/bağımlılık eksik')}</div><div class="mini u-mt-6">Kritik ${esc(errors)} · Uyarı ${esc(warnings)} · Manuel ${esc(manuals)} · Bilgi ${esc(notices)} · Ölçüm ${esc(measurements)}</div></div>
  </div>`;
}
function renderAreaCoverage(pageKey, subKey){
  const controls = controlsForArea(pageKey, subKey);
  if(!controls.length) return '';
  const bySection = {};
  for(const item of controls){
    const key = `${item.category} / ${item.section}`;
    (bySection[key] ||= []).push(item);
  }
  const cards = Object.entries(bySection).map(([section, items]) => {
    const counts = countControlStatuses(items);
    const lis = items.map(item=>{
      const st = controlStatusForItem(item);
      const hit = st.issue;
      return `<li>${badgeHtml(st.uiStatus, st.label, st.tip)} ${esc(item.title)}${hit ? ` <span class="mini">· ${esc(hit.count)} URL</span>` : ` <span class="mini">· ${esc(st.family||controlFamilyForItem(item))}</span>`}</li>`;
    }).join('');
    return `<div class="legend-card"><h3>${esc(secPath(section))} <span class="mini">${counts.checked}/${items.length} çalıştı</span></h3><div class="mini u-mb-6">Geçti ${counts.pass} · Bulgu ${counts.fail} · Atlandı ${counts.skipped} · Kapalı ${counts.disabled} · Uygulanmaz ${counts.not_available}</div><ul>${lis}</ul></div>`;
  }).join('');
  return `<div class="section"><div class="section-head"><h2>Kontrol kapsamı</h2><div class="mini">Geçti / bulgu / atlandı / kapalı ayrımıyla</div></div><div class="legend-grid">${cards}</div></div>`;
}
function renderAreaIssueTable(pageKey, subKey, tableKey='area_issues'){
  const groups = issuesForArea(pageKey, subKey).slice().sort((a,b)=>{
    const order={error:0,warning:1,notice:2};
    return (order[a.severity]??9)-(order[b.severity]??9) || b.count-a.count;
  });
  if(!groups.length) return `<div class="section"><div class="section-head"><h2>Aktif bulgular</h2><div class="mini">Bu görünümde aktif bulgu yok</div></div><div class="card"><div class="muted">İlgili kontrol ailesinde tetiklenen bulgu bulunmadı.</div></div></div>`;
  const rows = groups.map(g=>({
    'SECTION': textObj(`${g.category} / ${g.section}`),
    'CONTROL': textObj(g.title || '-'),
    'SEVERITY': badgeObj(g.severity, statusLabel(g.severity), g.why_it_matters || g.title),
    'AFFECTED': metricObj(g.count || 0, g.severity, g.sample_value || g.title),
    'SAMPLE': textObj(g.sample_value || '-', g.sample_value || '-'),
    'HOW TO FIX': textObj(g.how_to_fix || '-', g.how_to_fix || '-')
  }));
  return `<div class="section"><div class="section-head"><h2>Aktif bulgular</h2><div class="mini">Bulgu motorunun tetiklediği kurallar</div></div>${renderTable(tableKey, ['SECTION','CONTROL','SEVERITY','AFFECTED','SAMPLE','HOW TO FIX'], rows)}</div>`;
}
function renderAreaShell(pageKey, subKey, title, note, tableHtml, extra=''){
  return `<div class="note"><strong>${esc(title)} görünüm notu:</strong> ${esc(note)}</div>${renderAreaOverview(pageKey, subKey)}${renderAreaCoverage(pageKey, subKey)}${extra}${tableHtml}${renderAreaIssueTable(pageKey, subKey, `${pageKey}_${subKey}_issues`)}`;
}
function renderCoverageMatrix(){
  const rows = [];
  const grouped = {};
  for(const item of CONTROL_REGISTRY){
    const key = `${item.category} / ${item.section}`;
    (grouped[key] ||= []).push(item);
  }
  for(const [section, items] of Object.entries(grouped).sort((a,b)=>a[0].localeCompare(b[0],'tr'))){
    const counts = countControlStatuses(items);
    const worst = items.reduce((acc,item)=>{
      const ui = controlStatusForItem(item).uiStatus;
      return statusWeight(ui) > statusWeight(acc) ? ui : acc;
    }, 'good');
    rows.push({
      'SECTION': textObj(section),
      'TOTAL': items.length,
      'CHECKED': metricObj(counts.checked, worst, `${counts.checked} kontrol gerçekten çalıştı`),
      'PASS': metricObj(counts.pass, 'good', 'Çalıştı ve issue üretmedi'),
      'ISSUE': metricObj(counts.fail, counts.fail ? worst : 'good', 'Çalıştı ve issue üretti'),
      'SKIPPED': metricObj(counts.skipped, counts.skipped ? 'notice' : 'good', 'Limit/kapsam/veri olmadığı için atlandı'),
      'DISABLED': metricObj(counts.disabled, counts.disabled ? 'unknown' : 'good', 'Kullanıcı ayarı veya API key nedeniyle kapalı'),
      'N/A': metricObj(counts.not_available, counts.not_available ? 'warning' : 'good', 'API/bağımlılık/erişim eksik'),
      'WORST': badgeObj(worst, worst==='good' ? 'Temiz' : statusLabel(worst), section),
      'CONTROLS': textObj(items.map(item=>`${item.title} [${runStatusLabel(controlStatusForItem(item).runStatus)}]`).join(' • '), items.map(item=>item.title).join(' • '))
    });
  }
  return `<div class="section"><div class="section-head"><h2>Tüm kontrol matrisi</h2><div class="mini">Kontrol kayıt defteri ve çalışma durumu</div></div>${renderTable('control_matrix',['SECTION','TOTAL','CHECKED','PASS','ISSUE','SKIPPED','DISABLED','N/A','WORST','CONTROLS'], rows)}</div>`;
}


function applyCoreAuditProfile(profile){
  const presets={
    quick:{maxPages:'5',crawlMode:'links',crawlDelay:'100',respectRobots:true},
    seo:{maxPages:'100',crawlMode:'hybrid',crawlDelay:'350',respectRobots:true},
    deep:{maxPages:'500',crawlMode:'hybrid',crawlDelay:'750',respectRobots:true}
  };
  const p=presets[profile];
  if(!p) return;
  const max=document.getElementById('maxPages'); if(max) max.value=p.maxPages;
  const mode=document.getElementById('crawlMode'); if(mode) mode.value=p.crawlMode;
  const delay=document.getElementById('crawlDelay'); if(delay) delay.value=p.crawlDelay;
  const robots=document.getElementById('respectRobots'); if(robots) robots.checked=p.respectRobots;
}
function syncScopeUi(){
  const mode=uiValue('scopeMode','all');
  const value=document.getElementById('scopeValue');
  const max=document.getElementById('maxPages');
  if(value){
    const hints={all:'Kapsam değeri gerekmez',subfolder:'/blog veya /haber',contains:'URL içinde aranacak ifade',regex:'Örn. ^/haber/',single:'Tam URL veya /sayfa-yolu'};
    value.placeholder=hints[mode]||'Kapsam değeri';
    value.disabled=mode==='all';
  }
  if(max){
    if(mode==='single'){
      if(!max.dataset.previousValue) max.dataset.previousValue=max.value;
      max.value='1'; max.disabled=true;
    }else{
      max.disabled=false;
      if(max.dataset.previousValue){max.value=max.dataset.previousValue; delete max.dataset.previousValue;}
    }
  }
}

function uiValue(id, fallback=''){
  const el=document.getElementById(id);
  if(!el || el.value===undefined || el.value===null) return fallback;
  return String(el.value);
}
function uiInt(id, fallback=0){
  const value=parseInt(uiValue(id, String(fallback)),10);
  return Number.isFinite(value) ? value : fallback;
}
function uiChecked(id, fallback=false){
  const el=document.getElementById(id);
  return el ? !!el.checked : !!fallback;
}
function resetAuditButtons(){
  const start=document.getElementById('startBtn'); if(start) start.disabled=false;
  const stop=document.getElementById('stopBtn'); if(stop) stop.style.display='none';
}
function startAudit(){
  const url=uiValue('urlInput').trim();
  if(!url){alert('URL gerekli'); return;}
  const start=document.getElementById('startBtn'); if(start) start.disabled=true;
  const exportBtn=document.getElementById('exportBtn'); if(exportBtn) exportBtn.style.display='none';
  const stop=document.getElementById('stopBtn'); if(stop) stop.style.display='';
  const dashboard=document.getElementById('dashboardContent');
  if(dashboard) dashboard.innerHTML=`<section class="crawl-live-panel"><div class="crawl-live-top"><div><span class="core-kicker">CANLI TARAMA</span><h2 id="crawlLiveTitle">Tarama hazırlanıyor</h2><p id="crawlLiveStatus">İstek sunucuya gönderiliyor…</p></div><div class="crawl-percent" id="crawlPercent">0%</div></div><div class="crawl-progress-track" aria-label="Tarama ilerlemesi"><div id="progressBar"></div></div><div class="crawl-live-stats"><div><span>İşlenen</span><strong id="crawlProcessed">0</strong></div><div><span>Keşfedilen</span><strong id="crawlDiscovered">0</strong></div><div><span>Kuyruk Tepe</span><strong id="crawlQueue">0</strong></div><div><span>Hata</span><strong id="crawlErrors">0</strong></div></div><div class="crawl-recent"><div class="crawl-recent-head"><strong>Son taranan 5 URL</strong><span>Canlı güncellenir</span></div><ol id="crawlRecentUrls"><li>Henüz URL taranmadı.</li></ol></div><details class="crawl-log-details"><summary>Teknik günlük</summary><div class="log" id="logBox"></div></details></section>`;
  document.body.classList.remove('launch-open');
  showPage('dashboard');
  const selectedScopeMode=uiValue('scopeMode','all');
  const payload={
    url,
    max_pages: selectedScopeMode==='single' ? 1 : uiInt('maxPages',100),
    keywords: uiValue('keywords'),
    scope_mode: selectedScopeMode,
    scope_value: uiValue('scopeValue'),
    crawl_mode: uiValue('crawlMode','hybrid'),
    crawl_delay_ms: uiInt('crawlDelay',350),
    render_mode: uiValue('renderMode','off'),
    render_max_pages: uiInt('renderMaxPages',0),
    render_wait_ms: uiInt('renderWaitMs',800),
    render_timeout_ms: uiInt('renderTimeoutMs',15000),
    psi_key: uiValue('psiKey'),
    psi_strategy: uiValue('psiStrategy','mobile'),
    psi_categories: uiValue('psiCategories','performance'),
    accessibility_mode: uiValue('accessibilityMode','static'),
    analytics_mode: uiValue('analyticsMode','off'),
    security_privacy_mode: uiValue('securityPrivacyMode','headers'),
    authority_serp_mode: uiValue('authoritySerpMode','off'),
    backlink_provider: uiValue('backlinkProvider','off'),
    backlink_csv_path: uiValue('backlinkCsvPath'),
    backlink_api_key: uiValue('backlinkKey'),
    backlink_custom_endpoint: uiValue('backlinkCustomEndpoint'),
    serp_provider: uiValue('serpProvider','off'),
    serp_csv_path: uiValue('serpCsvPath'),
    serp_api_key: uiValue('serpKey'),
    serp_custom_endpoint: uiValue('serpCustomEndpoint'),
    serp_country: uiValue('serpCountry','tr'),
    serp_device: uiValue('serpDevice','desktop'),
    serp_engine: uiValue('serpEngine','google'),
    serp_max_keywords: uiInt('serpMaxKeywords',25),
    access_log_path: uiValue('accessLogPath'),
    access_log_max_lines: uiInt('accessLogMaxLines',200000),
    ga4_property_id: uiValue('ga4PropertyId'),
    ga4_access_token: uiValue('ga4Token'),
    ga4_days: uiInt('ga4Days',28),
    crux_key: uiValue('cruxKey'),
    crux_scope: uiValue('cruxScope','url'),
    crux_form_factor: uiValue('cruxFormFactor','ALL'),
    gsc_access_token: uiValue('gscToken'),
    gsc_site_url: uiValue('gscSiteUrl'),
    gsc_days: uiInt('gscDays',28),
    gsc_url_inspection_enabled: uiChecked('gscInspection',false),
    gsc_inspection_max_pages: uiInt('gscInspectMax',0),
    llm_mode: uiValue('llmMode','off'),
    llm_provider: uiValue('llmProvider','off'),
    llm_key: uiValue('llmKey'),
    llm_model: uiValue('llmModel'),
    llm_max_pages: uiInt('llmMaxPages',0),
    llm_use_cache: uiChecked('llmUseCache',false),
    llm_use_search: uiChecked('llmUseSearch',false),
    llm_max_output_tokens: uiInt('llmMaxOutputTokens',0),
    respect_robots: uiChecked('respectRobots',true),
    include_subdomains: uiChecked('includeSubs',false),
    project_id: state.currentProjectId || '',
    profile_id: state.currentProfileId || ''
  };
  fetch('/api/audit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
    .then(async r=>{
      let data={};
      try{ data=await r.json(); }catch(_e){ data={error:`Sunucu JSON yanıtı vermedi (HTTP ${r.status}).`}; }
      if(!r.ok) throw new Error(data.error || `Audit başlatılamadı (HTTP ${r.status}).`);
      return data;
    })
    .then(d=>{
      if(d.error) throw new Error(d.error);
      if(!d.job_id) throw new Error('Sunucu job_id döndürmedi.');
      state.jobId=d.job_id;
      const log=document.getElementById('logBox'); if(log) log.innerHTML='<div>Tarama işi oluşturuldu; crawler başlatılıyor…</div>';
      pollStatus(d.job_id);
    })
    .catch(e=>{ alert(e.message || String(e)); resetAuditButtons(); });
}

function integrationPayload(provider){
  const data={
    provider,
    url: document.getElementById('urlInput')?.value.trim() || 'https://example.com/',
    target_url: document.getElementById('urlInput')?.value.trim() || 'https://example.com/'
  };
  if(provider==='psi'){
    data.api_key=document.getElementById('psiKey')?.value || '';
    data.strategy=document.getElementById('psiStrategy')?.value || 'mobile';
    data.category=(document.getElementById('psiCategories')?.value || 'performance').split(',')[0];
  } else if(provider==='crux'){
    data.api_key=document.getElementById('cruxKey')?.value || '';
    data.scope=document.getElementById('cruxScope')?.value || 'url';
  } else if(provider==='gsc'){
    data.access_token=document.getElementById('gscToken')?.value || '';
  } else if(provider==='ga4'){
    data.access_token=document.getElementById('ga4Token')?.value || '';
    data.property_id=document.getElementById('ga4PropertyId')?.value || '';
  } else if(['openai','claude','anthropic','gemini'].includes(provider)){
    data.api_key=document.getElementById('llmKey')?.value || '';
  } else if(['ahrefs','semrush','majestic','moz'].includes(provider)){
    data.api_key=document.getElementById('backlinkKey')?.value || '';
    data.endpoint=document.getElementById('backlinkCustomEndpoint')?.value || '';
  } else if(['serpapi','dataforseo'].includes(provider)){
    data.api_key=document.getElementById('serpKey')?.value || '';
    data.endpoint=document.getElementById('serpCustomEndpoint')?.value || '';
  }
  return data;
}
function showIntegrationResult(obj){
  const box=document.getElementById('integrationTestResult');
  if(!box) return;
  if(!obj){box.innerHTML=''; return;}
  const status=obj.ok?'good':(obj.status==='missing_key'||obj.status==='missing_token'||obj.status==='not_configured'?'notice':'warning');
  const detail=obj.details ? `<pre class="mono u-pre-wrap">${esc(JSON.stringify(obj.details,null,2))}</pre>` : '';
  box.innerHTML=`<div class="callout"><strong>${esc(obj.provider||'integration')}</strong> ${badgeHtml(status, obj.status||'-', '')}<div class="u-mt-8">${esc(obj.message||'')}</div>${detail}</div>`;
}
function testIntegration(provider){
  showIntegrationResult({provider,ok:false,status:'testing',message:'Bağlantı test ediliyor...'});
  fetch('/api/integrations/test',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(integrationPayload(provider))})
    .then(r=>r.json()).then(showIntegrationResult).catch(e=>showIntegrationResult({provider,ok:false,status:'error',message:e.message}));
}
function googleOauthStart(){
  fetch('/api/google/oauth/start').then(r=>r.json()).then(d=>{
    if(!d.configured){showIntegrationResult({provider:'google_oauth',ok:false,status:'not_configured',message:d.error||'OAuth yapılandırması eksik'}); return;}
    state.googleOauthLastUrl=d.auth_url||'';
    const box=document.getElementById('integrationTestResult');
    if(box){box.innerHTML=`<div class="callout"><strong>Google OAuth başlatıldı</strong><div class="u-mt-8"><a href="${esc(d.auth_url)}" target="_blank" rel="noopener">Google izin ekranını aç</a></div><div class="mini u-mt-8">State: ${esc(d.state||'-')} · Redirect: ${esc(d.redirect_uri||'-')}</div></div>`;}
    // Stage 54: re-render the token panel so the "Bağlan" guidance and
    // the link become visible inline next to the status card too.
    renderSettings();
  }).catch(e=>showIntegrationResult({provider:'google_oauth',ok:false,status:'error',message:e.message}));
}
function googleOauthRefresh(){
  fetch('/api/google/oauth/refresh',{method:'POST'}).then(r=>r.json()).then(d=>{
    showIntegrationResult(d);
    // Stage 54: pull the fresh status so the countdown/expiry indicator
    // updates immediately after a successful refresh.
    loadGoogleTokenStatus(true);
  }).catch(e=>showIntegrationResult({provider:'google_oauth',ok:false,status:'error',message:e.message}));
}
function googleOauthExchange(){
  const code=(document.getElementById('oauthCode')?.value||'').trim();
  const state_=(document.getElementById('oauthState')?.value||'').trim();
  if(!code){showIntegrationResult({provider:'google_oauth',ok:false,status:'missing_code',message:'OAuth code girilmedi.'}); return;}
  fetch('/api/google/oauth/exchange',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code,state:state_})})
    .then(r=>r.json()).then(d=>{
      showIntegrationResult(d);
      loadGoogleTokenStatus(true);
    }).catch(e=>showIntegrationResult({provider:'google_oauth',ok:false,status:'error',message:e.message}));
}

// Stage 54: Google OAuth token status surface. The backend already
// auto-refreshes via integration_services.get_google_access_token_from_store
// during audits, but the UI never showed the user what state the token
// was in. This panel reads /api/google/oauth/token-status and turns it
// into a clear "Bağlı / X dakika kaldı / refresh_token saklı" badge so
// the user knows whether they need to re-authorize.
function loadGoogleTokenStatus(forceRender){
  if(document.body?.dataset?.edition==='core' || !document.getElementById('gscToken')){
    const disabled={exists:false, edition_disabled:true};
    state.googleTokenStatus=disabled;
    return Promise.resolve(disabled);
  }
  return fetch('/api/google/oauth/token-status').then(r=>r.json()).then(d=>{
    state.googleTokenStatus = d || null;
    if(forceRender) renderSettings();
    return d;
  }).catch(e=>{
    state.googleTokenStatus = {error:String(e.message||e)};
    return null;
  });
}

function googleTokenStatusHtml(){
  const t = state.googleTokenStatus;
  if(!t){
    return '<div class="callout"><strong>Token durumu yükleniyor…</strong><div class="mini u-mt-8">Settings → Integrations açıldığında otomatik kontrol edilir.</div></div>';
  }
  if(t.error){
    return `<div class="callout"><strong>Token durumu alınamadı</strong><div class="mini u-mt-8">${esc(t.error)}</div></div>`;
  }
  if(!t.exists){
    return '<div class="callout"><strong>Henüz Google OAuth bağlantısı yok.</strong><div class="mini u-mt-8">Yukarıdaki <em>OAuth URL Oluştur</em> butonu ile başla. Bağlandıktan sonra GSC ve GA4 token elle yapıştırmak gerekmez; audit sırasında otomatik yenilenir.</div></div>';
  }
  const expiresIn = typeof t.expires_in_seconds==='number' ? t.expires_in_seconds : null;
  let badge, expiryLine;
  if(expiresIn===null){
    badge = '<span class="badge sev-unknown">Süre bilinmiyor</span>';
    expiryLine = '';
  } else if(expiresIn<=0){
    badge = '<span class="badge sev-error">Süresi dolmuş</span>';
    expiryLine = `<div class="mini u-mt-8">Token süresi dolmuş. <em>Token Yenile</em> butonuna basın; refresh_token varsa otomatik yenilenir.</div>`;
  } else if(expiresIn<300){
    badge = `<span class="badge sev-warning">${Math.max(1,Math.round(expiresIn/60))} dk kaldı</span>`;
    expiryLine = '<div class="mini u-mt-8">Audit sırasında otomatik yenilenir, ama el ile <em>Token Yenile</em> de mümkündür.</div>';
  } else {
    const mins = Math.round(expiresIn/60);
    badge = `<span class="badge sev-good">Bağlı · ${mins} dk geçerli</span>`;
    expiryLine = '<div class="mini u-mt-8">Audit başlatıldığında token gerekirse <strong>otomatik yenilenir</strong>. Refresh token kalıcı saklanıyor.</div>';
  }
  const scopeLine = t.scope ? `<div class="mini u-mt-4"><strong>Scope:</strong> ${esc(t.scope)}</div>` : '';
  const refreshLine = `<div class="mini u-mt-4"><strong>Refresh token:</strong> ${t.has_refresh_token ? 'kayıtlı ✔' : 'yok — yeniden yetkilendirme gerekir'}</div>`;
  const tokenPreview = t.access_token ? `<div class="mini u-mt-4"><strong>Access token:</strong> <code>${esc(t.access_token)}</code></div>` : '';
  return `<div class="callout"><div><strong>Google OAuth durumu</strong> ${badge}</div>${expiryLine}${scopeLine}${refreshLine}${tokenPreview}</div>`;
}

function exportResult(){
  if(!state.jobId) return;
  const a=document.createElement('a');
  a.href='/api/export/'+state.jobId;
  a.click();
}
function stopAudit(){
  if(!state.jobId) return;
  fetch('/api/stop/'+state.jobId,{method:'POST'}).then(r=>r.json()).then(d=>{
    if(d.error) throw new Error(d.error);
    const log=document.getElementById('logBox');
    if(log) log.innerHTML += `<div>${esc('İptal isteği gönderildi.')}</div>`;
  }).catch(e=>alert(e.message));
}

function batchBaseSettings(){
  return {
    max_pages: parseInt(document.getElementById('maxPages')?.value || '100',10),
    keywords: document.getElementById('keywords')?.value || '',
    scope_mode: document.getElementById('scopeMode')?.value || 'all',
    scope_value: document.getElementById('scopeValue')?.value || '',
    crawl_mode: document.getElementById('crawlMode')?.value || 'hybrid',
    crawl_delay_ms: parseInt(document.getElementById('crawlDelay')?.value || '350',10),
    render_mode: document.getElementById('renderMode')?.value || 'off',
    render_max_pages: parseInt(document.getElementById('renderMaxPages')?.value || '10',10),
    render_wait_ms: parseInt(document.getElementById('renderWaitMs')?.value || '800',10),
    render_timeout_ms: parseInt(document.getElementById('renderTimeoutMs')?.value || '15000',10),
    accessibility_mode: document.getElementById('accessibilityMode')?.value || 'static',
    analytics_mode: document.getElementById('analyticsMode')?.value || 'off',
    security_privacy_mode: document.getElementById('securityPrivacyMode')?.value || 'full',
    authority_serp_mode: document.getElementById('authoritySerpMode')?.value || 'off',
    respect_robots: !!document.getElementById('respectRobots')?.checked,
    include_subdomains: !!document.getElementById('includeSubs')?.checked,
    llm_mode: document.getElementById('llmMode')?.value || 'off',
    llm_provider: document.getElementById('llmProvider')?.value || 'claude',
    llm_model: document.getElementById('llmModel')?.value || '',
    llm_max_pages: parseInt(document.getElementById('llmMaxPages')?.value || '3',10),
    llm_max_output_tokens: parseInt(document.getElementById('llmMaxOutputTokens')?.value || '0',10),
    llm_use_search: !!document.getElementById('llmUseSearch')?.checked,
    llm_use_cache: !!document.getElementById('llmUseCache')?.checked,
    psi_strategy: document.getElementById('psiStrategy')?.value || 'mobile',
    psi_categories: document.getElementById('psiCategories')?.value || 'performance'
  };
}
function parseBatchLines(text){
  return (text||'').split(/\r?\n/).map(x=>x.trim()).filter(Boolean).map(line=>{
    let label='', url=line;
    if(line.includes('|')){ const parts=line.split('|'); label=parts[0].trim(); url=parts.slice(1).join('|').trim(); }
    else if(line.includes('\t')){ const parts=line.split('\t'); url=parts[0].trim(); label=(parts[1]||'').trim(); }
    return {url,label};
  }).filter(x=>x.url || x.project_id);
}
function loadBatches(silent=false){
  fetch('/api/batches').then(r=>r.json()).then(d=>{state.batches=safeRows(d.batches); if(!state.currentBatchId && state.batches[0]) state.currentBatchId=state.batches[0].id; renderBatchQueue();}).catch(e=>{if(!silent) console.warn(e.message);});
}
function currentBatch(){return safeRows(state.batches).find(b=>b.id===state.currentBatchId) || safeRows(state.batches)[0] || null;}
function selectBatch(id){state.currentBatchId=id; renderBatchQueue();}
function createBatchFromTextarea(){
  const name=(document.getElementById('batchName')?.value||'Manual Batch').trim() || 'Manual Batch';
  const items=parseBatchLines(document.getElementById('batchUrls')?.value||'');
  if(!items.length){alert('Batch için en az bir URL gir. Her satıra bir URL yazabilirsin.'); return;}
  fetch('/api/batches',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name,items,base_settings:batchBaseSettings(),run_mode:'sequential'})})
    .then(r=>r.json()).then(d=>{if(d.error) throw new Error(d.error); state.currentBatchId=d.batch.id; return loadBatches(true);}).catch(e=>alert(e.message));
}
function startBatch(id){
  if(!id) return;
  fetch(`/api/batches/${id}/start`,{method:'POST'}).then(r=>r.json()).then(d=>{if(d.error) throw new Error(d.error); state.currentBatchId=id; pollBatch(id); loadBatches(true);}).catch(e=>alert(e.message));
}
function stopBatch(id){
  if(!id) return;
  fetch(`/api/batches/${id}/stop`,{method:'POST'}).then(r=>r.json()).then(d=>{if(d.error) throw new Error(d.error); loadBatches(true);}).catch(e=>alert(e.message));
}
function deleteBatch(id){
  if(!id || !confirm('Bu batch kaydı silinsin mi?')) return;
  fetch(`/api/batches/${id}`,{method:'DELETE'}).then(r=>r.json()).then(d=>{if(d.error) throw new Error(d.error); state.currentBatchId=''; loadBatches(true);}).catch(e=>alert(e.message));
}
function pollBatch(id){
  const tick=()=>fetch(`/api/batches/${id}`).then(r=>r.json()).then(d=>{
    if(d.error) throw new Error(d.error);
    const idx=state.batches.findIndex(x=>x.id===id);
    if(idx>=0) state.batches[idx]=d.batch; else state.batches.unshift(d.batch);
    renderBatchQueue();
    if(['queued','running'].includes(d.batch.status)) setTimeout(tick, 1600);
  }).catch(e=>console.warn(e.message));
  tick();
}
function batchStatusBadge(status){return badgeObj(status==='done'?'good':status==='error'?'error':status==='running'?'warning':status==='stopped'?'notice':'unknown', status||'-', 'Batch status');}
function renderBatchQueue(){
  const box=document.getElementById('batchContent'); if(!box) return;
  const batch=currentBatch();
  if(state.batchSub==='queue'){
    const sample='https://example.com/\nAna sayfa | https://example.com/\nKategori | https://example.com/category/';
    box.innerHTML=`<div class="note"><strong>Manuel toplu kuyruk:</strong> Otomatik zamanlama yoktur. Burada birden fazla URL/proje sıraya alınır ve mevcut audit motoru her item için sırayla çalışır.</div>
    <div class="section"><div class="section-head"><h2>Yeni manuel kuyruk</h2><div class="mini">Her satıra URL yaz. İsteğe bağlı: Etiket | URL</div></div>
      <div class="card"><div class="toolbar"><input id="batchName" placeholder="Toplu iş adı" value="Manual Batch ${new Date().toISOString().slice(0,10)}"><button class="secondary" data-action="batch-create">Toplu iş oluştur</button><button class="secondary" data-action="batch-refresh">Yenile</button></div><textarea id="batchUrls" placeholder="${esc(sample)}"></textarea><div class="mini u-mt-8">Üst bardaki max pages, crawl/render/a11y/security/LLM gibi ana ayarlar temel ayarlar olarak kaydedilir. API key/token değerleri batch dosyasına yazılmaz.</div></div></div>
      ${renderBatchRunsTable()}`;
    return;
  }
  if(state.batchSub==='runs'){
    box.innerHTML=`<div class="section"><div class="section-head"><h2>Toplu çalıştırmalar</h2><div class="toolbar"><button class="secondary" data-action="batch-refresh">Yenile</button></div></div>${renderBatchRunsTable()}</div>`;
    return;
  }
  if(!batch){ box.innerHTML='<div class="hero-empty">Önce bir batch oluştur.</div>'; return; }
  if(state.batchSub==='items'){
    box.innerHTML=`${renderBatchHeader(batch)}<div class="section"><div class="section-head"><h2>Toplu iş öğeleri</h2><div class="toolbar"><button class="secondary" data-action="batch-start" data-key="${esc(batch.id)}">Başlat</button><button class="secondary" data-action="batch-stop" data-key="${esc(batch.id)}">Durdur</button></div></div>${renderBatchItemsTable(batch)}</div>`;
    return;
  }
  box.innerHTML=`${renderBatchHeader(batch)}<div class="section"><div class="section-head"><h2>Toplu dışa aktarma</h2><div class="mini">JSON ve CSV</div></div><div class="engine-links"><a href="/api/batches/${esc(batch.id)}/export"><strong>JSON</strong><span class="mini">Batch metadata + item durumları</span></a><a href="/api/batches/${esc(batch.id)}/export?format=csv"><strong>Items CSV</strong><span class="mini">URL bazlı skor/durum özeti</span></a></div></div>`;
}
function renderBatchHeader(batch){
  const c=batch.counts||{};
  return `<div class="card-grid"><div class="card"><h3>Batch</h3><div class="value value-md">${esc(batch.name||batch.id)}</div><div class="mini mono">${esc(batch.id)}</div></div><div class="card"><h3>Durum</h3><div>${renderRich(batchStatusBadge(batch.status))}</div><div class="mini">Progress: ${esc(batch.progress||0)}%</div></div><div class="card"><h3>Item</h3><div class="value">${esc(c.done||0)}/${esc(c.total||0)}</div><div class="mini">Hata ${esc(c.error||0)} · Kuyruk ${esc(c.queued||0)} · Running ${esc(c.running||0)}</div></div><div class="card"><h3>Komutlar</h3><div class="toolbar"><button class="secondary" data-action="batch-start" data-key="${esc(batch.id)}">Başlat</button><button class="secondary" data-action="batch-stop" data-key="${esc(batch.id)}">Durdur</button><button class="secondary" data-action="batch-delete" data-key="${esc(batch.id)}">Sil</button></div></div></div>`;
}
function renderBatchRunsTable(){
  const rows=safeRows(state.batches).map(b=>({
    'BATCH': textObj(b.name||b.id, b.id),
    'STATUS': batchStatusBadge(b.status),
    'PROGRESS': metricObj(b.progress||0, b.status==='done'?'good':b.status==='error'?'error':b.status==='running'?'warning':'notice', `${b.progress||0}%`),
    'ITEMS': textObj(`${b.counts?.done||0}/${b.counts?.total||0} done · ${b.counts?.error||0} error`),
    'CREATED': textObj(b.created_at||'-'),
    'ACTIONS': htmlObj(`<button class="secondary" data-action="batch-select" data-key="${esc(b.id)}">Seç</button> <button class="secondary" data-action="batch-start" data-key="${esc(b.id)}">Başlat</button> <button class="secondary" data-action="batch-stop" data-key="${esc(b.id)}">Durdur</button>`)
  }));
  return rows.length?renderTable('batch_runs',['BATCH','STATUS','PROGRESS','ITEMS','CREATED','ACTIONS'], rows):'<div class="card"><div class="muted">Henüz batch yok.</div></div>';
}
function renderBatchItemsTable(batch){
  const rows=safeRows(batch.items).map(item=>({
    'URL': item.url || item.project_id || '-',
    'LABEL': item.label || '-',
    'STATUS': batchStatusBadge(item.status),
    'PROGRESS': metricObj(item.progress||0, item.status==='done'?'good':item.status==='error'?'error':item.status==='running'?'warning':'notice', `${item.progress||0}%`),
    'JOB': item.job_id ? htmlObj(`<a href="/api/export/${esc(item.job_id)}" title="Bu item sonucunu JSON indir">${esc(item.job_id.slice(0,8))}</a>`) : '-',
    'SCORE': textObj(item.result_summary?.health_score ?? '-'),
    'RISK': textObj(item.result_summary?.risk_level ?? '-'),
    'ERROR': textObj(item.error || '-')
  }));
  return renderTable('batch_items',['URL','LABEL','STATUS','PROGRESS','JOB','SCORE','RISK','ERROR'], rows);
}

function setPackTab(key){state.packSub=key; renderSubtabs('packSubtabs', packTabs, state.packSub, 'pack-subtab'); renderReportPacks();}
function loadReportPacks(silent=false){
  fetch('/api/report-packs').then(r=>r.json()).then(d=>{state.reportPacks=safeRows(d.packs); if(!state.currentPackId && state.reportPacks[0]) state.currentPackId=state.reportPacks[0].id; renderReportPacks();}).catch(e=>{if(!silent) console.warn(e.message);});
}
function currentPackSummary(){return safeRows(state.reportPacks).find(p=>p.id===state.currentPackId) || safeRows(state.reportPacks)[0] || null;}
function createPackFromCurrentJob(){
  if(!state.jobId){alert('Önce en az bir audit tamamlanmalı.'); return;}
  const name=(document.getElementById('packName')?.value||`Report Pack ${new Date().toISOString().slice(0,10)}`).trim();
  createReportPack({name, job_ids:[state.jobId]});
}
function createPackFromBatch(){
  const batchId=(document.getElementById('packBatchSelect')?.value||state.currentBatchId||'').trim();
  if(!batchId){alert('Önce tamamlanmış job içeren bir batch seç.'); return;}
  const name=(document.getElementById('packName')?.value||`Batch Report Pack ${batchId}`).trim();
  createReportPack({name, batch_id:batchId});
}
function createPackFromJobList(){
  const raw=(document.getElementById('packJobIds')?.value||'').trim();
  const ids=raw.split(/[\s,;]+/).map(x=>x.trim()).filter(Boolean);
  if(!ids.length){alert('Job ID gir.'); return;}
  const name=(document.getElementById('packName')?.value||`Manual Report Pack ${new Date().toISOString().slice(0,10)}`).trim();
  createReportPack({name, job_ids:ids});
}
function createReportPack(payload){
  fetch('/api/report-packs',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)})
    .then(r=>r.json()).then(d=>{if(d.error) throw new Error(d.error); state.currentPackId=d.pack.id; state.packSub='summary'; loadReportPacks(true); renderLoadedPack(d.pack);})
    .catch(e=>alert(e.message));
}
function selectPack(id){state.currentPackId=id; state.packSub='summary'; renderSubtabs('packSubtabs', packTabs, state.packSub, 'pack-subtab'); loadPackDetail(id);}
function loadPackDetail(id){
  if(!id){renderReportPacks(); return;}
  fetch(`/api/report-packs/${id}`).then(r=>r.json()).then(d=>{if(d.error) throw new Error(d.error); renderLoadedPack(d.pack);}).catch(e=>alert(e.message));
}
function deletePack(id){
  if(!id || !confirm('Bu report pack silinsin mi?')) return;
  fetch(`/api/report-packs/${id}`,{method:'DELETE'}).then(r=>r.json()).then(d=>{if(d.error) throw new Error(d.error); state.currentPackId=''; loadReportPacks();}).catch(e=>alert(e.message));
}
function renderLoadedPack(pack){
  const box=document.getElementById('packContent'); if(!box) return;
  if(state.packSub==='summary') box.innerHTML=renderPackSummary(pack);
  else if(state.packSub==='tasks') box.innerHTML=renderPackTasks(pack);
  else if(state.packSub==='exports') box.innerHTML=renderPackExports(pack);
  else if(state.packSub==='theme') box.innerHTML=renderPackWhiteLabel(pack);
  else renderReportPacks();
}
function renderReportPacks(){
  renderSubtabs('packSubtabs', packTabs, state.packSub, 'pack-subtab');
  const box=document.getElementById('packContent'); if(!box) return;
  if(state.packSub==='builder'){
    const currentJobHint=state.jobId?`Son job: ${esc(state.jobId)}`:'Son job yok';
    const batchOptions=safeRows(state.batches).map(b=>`<option value="${esc(b.id)}" ${b.id===state.currentBatchId?'selected':''}>${esc(b.name||b.id)} · ${esc(b.status||'-')}</option>`).join('');
    box.innerHTML=`<div class="section"><div class="section-head"><h2>Report Pack Builder</h2><div class="mini">Tek job, batch veya job ID listesinden yönetici raporu + görev paketleri üretir.</div></div><div class="card-grid"><div class="card"><h3>Paket adı</h3><input id="packName" placeholder="Örn. Mayıs Teknik SEO Sprint Paketi" value="Report Pack ${new Date().toISOString().slice(0,10)}"><div class="mini u-mt-8">${currentJobHint}</div></div><div class="card"><h3>Son audit</h3><button class="secondary" data-action="pack-create-current">Mevcut job'dan oluştur</button><div class="mini u-mt-8">Report ekranındaki aktif audit sonucu kullanılır.</div></div><div class="card"><h3>Batch</h3><select id="packBatchSelect"><option value="">Toplu iş seç</option>${batchOptions}</select><button class="secondary u-mt-8" data-action="pack-create-batch">Batch'ten oluştur</button><div class="mini u-mt-8">Sadece bellekte sonucu bulunan tamamlanmış job'lar pakete dahil edilir.</div></div></div><div class="section"><div class="card"><h3>Manuel Job ID Listesi</h3><textarea id="packJobIds" placeholder="job_id_1\njob_id_2\njob_id_3"></textarea><button class="secondary" data-action="pack-create-joblist">Job listesinden oluştur</button></div></div></div>`;
    return;
  }
  if(state.packSub==='packs'){
    const rows=safeRows(state.reportPacks).map(p=>({
      'PACK': htmlObj(`<strong>${esc(p.name||p.id)}</strong><div class="mini mono">${esc(p.id)}</div>`),
      'CREATED': textObj(p.created_at||'-'),
      'SITES': textObj(p.summary?.snapshot_count ?? '-'),
      'AVG SCORE': textObj(p.summary?.avg_health_score ?? '-'),
      'ISSUES': textObj(`${p.summary?.total_errors||0}/${p.summary?.total_warnings||0}/${p.summary?.total_notices||0}`),
      'ACTIONS': htmlObj(`<button class="secondary" data-action="pack-select" data-key="${esc(p.id)}">Aç</button> <button class="secondary" data-action="pack-delete" data-key="${esc(p.id)}">Sil</button>`)
    }));
    box.innerHTML=`<div class="section"><div class="section-head"><h2>Saved Report Packs</h2><div class="toolbar"><button class="secondary" data-action="pack-refresh">Yenile</button></div></div>${rows.length?renderTable('report_packs',['PACK','CREATED','SITES','AVG SCORE','ISSUES','ACTIONS'],rows):'<div class="card"><div class="muted">Henüz report pack yok.</div></div>'}</div>`;
    return;
  }
  const summary=currentPackSummary();
  if(!summary){box.innerHTML='<div class="hero-empty">Önce bir report pack oluştur veya seç.</div>'; return;}
  loadPackDetail(summary.id);
}
function renderPackSummary(pack){
  const s=pack.summary||{};
  const cards=`<div class="card-grid"><div class="card"><h3>Kaynak</h3><div class="value">${esc(s.snapshot_count||0)}</div><div class="mini">Domain: ${esc(s.domain_count||0)}</div></div><div class="card"><h3>Ortalama Skor</h3><div class="value">${esc(s.avg_health_score ?? '-')}</div><div class="mini">Min/Max: ${esc(s.min_health_score ?? '-')} / ${esc(s.max_health_score ?? '-')}</div></div><div class="card"><h3>URL</h3><div class="value">${esc(s.total_crawl_urls||0)}</div><div class="mini">HTML: ${esc(s.total_html_pages||0)}</div></div><div class="card"><h3>Issue</h3><div class="value">${esc(s.unique_issue_codes||0)}</div><div class="mini">${esc(s.total_errors||0)} error · ${esc(s.total_warnings||0)} warning · ${esc(s.total_notices||0)} notice</div></div><div class="card"><h3>Görevler</h3><div class="value">${esc(s.developer_task_count||0)} / ${esc(s.content_task_count||0)}</div><div class="mini">Dev / Content · Quick win ${esc(s.quick_win_count||0)}</div></div></div>`;
  const bullets=(pack.executive_summary||[]).map(x=>`<li>${esc(x)}</li>`).join('');
  const siteRows=safeRows(pack.site_summaries).map(r=>({'SITE':textObj(r.label||r.domain), 'SCORE':textObj(r.health_score ?? '-'), 'RISK':textObj(r.risk_level||'-'), 'URL':textObj(r.crawl_url_count||0), 'HTML':textObj(r.html_page_count||0), 'E/W/N':textObj(`${r.errors||0}/${r.warnings||0}/${r.notices||0}`), 'TOP':textObj(r.top_section||'-')}));
  const issueRows=safeRows(pack.issue_matrix).slice(0,25).map(r=>({'P':textObj(r.priority_bucket), 'CODE':textObj(r.code), 'TITLE':textObj(r.title), 'SITES':textObj(r.site_count), 'COUNT':textObj(r.total_count), 'OWNER':textObj(r.category||'-')}));
  return `<div class="section"><div class="section-head"><h2>${esc(pack.name||pack.id)}</h2><div class="toolbar"><button class="secondary" data-action="pack-refresh">Yenile</button></div></div>${cards}<div class="section"><div class="note"><strong>Yönetici özeti</strong><ul>${bullets}</ul></div></div><div class="section"><div class="section-head"><h2>Site Özeti</h2></div>${renderTable('pack_sites',['SITE','SCORE','RISK','URL','HTML','E/W/N','TOP'],siteRows)}</div><div class="section"><div class="section-head"><h2>En Etkili Issue'lar</h2></div>${renderTable('pack_issues_top',['P','CODE','TITLE','SITES','COUNT','OWNER'],issueRows)}</div></div>`;
}
function renderPackTasks(pack){
  const t=pack.task_packs||{};
  return `<div class="section"><div class="section-head"><h2>Task Packs — ${esc(pack.name||pack.id)}</h2><div class="mini">Birleştirilmiş kritik yol, sprint, geliştirici, içerik ve hızlı kazanım listeleri</div></div>${renderTaskMiniTable('pack_critical','Kritik Yol','Tüm audit sonuçları içinden P0/P1 öncelikli maddeler', t.critical_path, 30)}${renderTaskMiniTable('pack_tasks','Öncelikli Görevler','Birleştirilmiş genel görev listesi', t.prioritized_tasks, 40)}${renderTaskMiniTable('pack_dev','Geliştirici Görevleri','Teknik ekibe aktarılacak maddeler', t.developer_tasks, 40)}${renderTaskMiniTable('pack_content','İçerik Görevleri','Editör/SEO içerik ekibine aktarılacak maddeler', t.content_tasks, 40)}${renderTaskMiniTable('pack_qw','Hızlı Kazanımlar','Düşük eforlu düzeltmeler', t.quick_wins, 40)}</div>`;
}
function renderPackExports(pack){
  const id=esc(pack.id);
  return `<div class="section"><div class="section-head"><h2>Report Pack Export</h2><div class="mini">Yönetici raporu + iş listeleri + müşteri teslim paketi</div></div><div class="engine-links"><a href="/api/report-packs/${id}/bundle"><strong>Client Delivery ZIP</strong><span class="mini">HTML + MD + JSON + tüm CSV dosyaları</span></a><a href="/api/report-packs/${id}/export?format=html"><strong>HTML Report</strong><span class="mini">Tarayıcıda açılabilir yönetici raporu</span></a><a href="/api/report-packs/${id}/export?format=pdf"><strong>PDF Report</strong><span class="mini">Server-side Playwright PDF çıktısı</span></a><button class="secondary" data-action="pack-theme-tab"><strong>White Label Export</strong><span class="mini">Kapaklı, logo/renk destekli HTML/ZIP/PDF</span></button><a href="/api/report-packs/${id}/export"><strong>JSON</strong><span class="mini">Tam paket verisi</span></a><a href="/api/report-packs/${id}/export?format=md"><strong>Markdown</strong><span class="mini">Yönetici raporu</span></a><a href="/api/report-packs/${id}/export?format=csv&kind=sites"><strong>Sites CSV</strong><span class="mini">Site/job özeti</span></a><a href="/api/report-packs/${id}/export?format=csv&kind=issues"><strong>Issues CSV</strong><span class="mini">Birleşik issue matrix</span></a><a href="/api/report-packs/${id}/export?format=csv&kind=critical_path"><strong>Critical Path CSV</strong><span class="mini">P0/P1 yol haritası</span></a><a href="/api/report-packs/${id}/export?format=csv&kind=developer_tasks"><strong>Dev Tasks CSV</strong><span class="mini">Geliştirici görevleri</span></a><a href="/api/report-packs/${id}/export?format=csv&kind=content_tasks"><strong>Content Tasks CSV</strong><span class="mini">İçerik görevleri</span></a><a href="/api/report-packs/${id}/export?format=csv&kind=quick_wins"><strong>Quick Wins CSV</strong><span class="mini">Hızlı kazanımlar</span></a><a href="/api/report-packs/${id}/export?format=csv&kind=weakest_pages"><strong>En zayıf sayfalar CSV</strong><span class="mini">En riskli URL'ler</span></a><a href="/api/report-packs/${id}/export?format=csv&kind=tasks"><strong>All Tasks CSV</strong><span class="mini">Tüm öncelikli görevler</span></a></div><div class="note u-mt-16"><strong></strong> HTML ve White Label raporlar artık uygulama içinden Playwright/Chromium ile PDF olarak da üretilebilir.</div></div>`;
}
function renderPackWhiteLabel(pack){
  const d=state.whiteLabelDefaults||{};
  return `<div class="section"><div class="section-head"><h2>White Label Report Theme</h2><div class="mini">${esc(pack.name||pack.id)} için kapaklı, yazdırılabilir, markalı HTML/ZIP rapor üret.</div></div>
  <div class="card-grid">
    <div class="card"><h3>Marka</h3><label>Marka adı</label><input id="wlBrandName" value="${esc(d.brand_name||'Veteriner Fakülte')}"><label>Logo URL</label><input id="wlLogoUrl" placeholder="https://.../logo.png"><label>Hazırlayan</label><input id="wlPreparedBy" value="${esc(d.brand_name||'Veteriner Fakülte')}"></div>
    <div class="card"><h3>Müşteri / Kapak</h3><label>Müşteri / site adı</label><input id="wlClientName" value="${esc(pack.name||'')}"><label>Kapak başlığı</label><input id="wlCoverTitle" value="SEO Audit Yönetici Raporu"><label>Kapak alt metni</label><input id="wlCoverSubtitle" value="Teknik SEO, içerik, performans ve önceliklendirilmiş görev paketi"></div>
    <div class="card"><h3>Renk / görünüm</h3><label>Vurgu rengi</label><input id="wlAccentColor" type="color" value="${esc(d.accent_color||'#1d4ed8')}"><label>Kapak koyu rengi</label><input id="wlSecondaryColor" type="color" value="${esc(d.secondary_color||'#0f172a')}"><label><input id="wlToc" type="checkbox" checked> İçindekiler ekle</label><label><input id="wlSignature" type="checkbox" checked> Onay/notlar sayfası ekle</label><label><input id="wlWatermark" type="checkbox"> Hafif watermark ekle</label></div>
    <div class="card"><h3>Teslim notları</h3><label>Gizlilik notu</label><input id="wlConfidentiality" value="Dahili kullanım / müşteri teslim raporu"><label>Footer notu</label><input id="wlFooterNote" value="Bu rapor SEO Audit Suite tarafından oluşturulmuştur."><div class="toolbar u-mt-14"><button class="secondary" data-action="pack-white-preview" data-key="${esc(pack.id)}">Önizle</button><button class="secondary" data-action="pack-white-html" data-key="${esc(pack.id)}">HTML indir</button><button class="secondary" data-action="pack-white-pdf" data-key="${esc(pack.id)}">PDF indir</button><button class="secondary" data-action="pack-white-zip" data-key="${esc(pack.id)}">White Label ZIP</button></div></div>
  </div>
  <div class="note u-mt-16"><strong>PDF notu:</strong> PDF çıktısı sunucu tarafında Playwright/Chromium üzerinden alınır. İlk kurulumda <code>python -m playwright install chromium</code> komutu gerekebilir.</div>
  </div>`;
}
function collectWhiteLabelTheme(){
  return {
    brand_name: document.getElementById('wlBrandName')?.value || 'Veteriner Fakülte',
    logo_url: document.getElementById('wlLogoUrl')?.value || '',
    prepared_by: document.getElementById('wlPreparedBy')?.value || '',
    client_name: document.getElementById('wlClientName')?.value || '',
    cover_title: document.getElementById('wlCoverTitle')?.value || 'SEO Audit Yönetici Raporu',
    cover_subtitle: document.getElementById('wlCoverSubtitle')?.value || '',
    accent_color: document.getElementById('wlAccentColor')?.value || '#1d4ed8',
    secondary_color: document.getElementById('wlSecondaryColor')?.value || '#0f172a',
    confidentiality: document.getElementById('wlConfidentiality')?.value || '',
    footer_note: document.getElementById('wlFooterNote')?.value || '',
    show_toc: !!document.getElementById('wlToc')?.checked,
    include_signature: !!document.getElementById('wlSignature')?.checked,
    show_watermark: !!document.getElementById('wlWatermark')?.checked
  };
}
function downloadBlob(blob, filename){
  const url=URL.createObjectURL(blob);
  const a=document.createElement('a');
  a.href=url; a.download=filename; document.body.appendChild(a); a.click(); a.remove();
  setTimeout(()=>URL.revokeObjectURL(url),1200);
}
function exportWhiteLabelPack(packId, format){
  const theme=collectWhiteLabelTheme();
  fetch(`/api/report-packs/${packId}/white-label/export`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({format,theme})})
    .then(async r=>{if(!r.ok){let t=await r.text(); throw new Error(t||'Export hatası');} return r.blob();})
    .then(blob=>downloadBlob(blob, `seo-audit-white-label-${packId}.${format==='zip'?'zip':(format==='pdf'?'pdf':'html')}`))
    .catch(e=>alert(e.message));
}
function previewWhiteLabelPack(packId){
  const theme=collectWhiteLabelTheme();
  fetch(`/api/report-packs/${packId}/white-label/preview`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({theme})})
    .then(async r=>{if(!r.ok){let t=await r.text(); throw new Error(t||'Önizleme hatası');} return r.text();})
    .then(html=>{const blob=new Blob([html],{type:'text/html'}); const previewUrl=URL.createObjectURL(blob); const w=window.open(previewUrl,'_blank'); if(!w){URL.revokeObjectURL(previewUrl); alert('Popup engellendi.'); return;} setTimeout(()=>URL.revokeObjectURL(previewUrl),60000);})
    .catch(e=>alert(e.message));
}



function byteSize(n){
  n=Number(n||0);
  if(n<1024) return n+' B';
  if(n<1024*1024) return (n/1024).toFixed(1)+' KB';
  if(n<1024*1024*1024) return (n/1024/1024).toFixed(1)+' MB';
  return (n/1024/1024/1024).toFixed(2)+' GB';
}
function renderDesktopPack(){
  const box=document.getElementById('desktopContent'); if(!box) return;
  const st=state.desktopStatus||{};
  const py=st.python||{};
  const pw=st.playwright||{};
  const flask=st.flask_import||{};
  const dirs=safeRows(st.runtime_dirs).map(d=>({
    'PATH':textObj(d.path),
    'STATUS':badgeObj(d.writable?'good':'bad', d.writable?'Yazılabilir':'Hata', d.error||''),
    'DETAIL':textObj(d.error||'-')
  }));
  const pkgs=safeRows(state.desktopPackages).map(p=>({
    'PACKAGE':htmlObj(`<strong>${esc(p.filename)}</strong><div class="mini mono">${esc(p.created_at||'-')}</div>`),
    'SIZE':textObj(byteSize(p.size_bytes)),
    'ACTIONS':htmlObj(`<a class="secondary" href="/api/desktop/packages/${encodeURIComponent(p.filename)}">İndir</a>`)
  }));
  box.innerHTML=`<div class="section"><div class="section-head"><h2>Desktop Packaging / Installer Preparation</h2><div class="toolbar"><button class="secondary" data-action="desktop-refresh">Durumu yenile</button><button data-action="desktop-build">Portable ZIP oluştur</button></div></div>
  <div class="note"><strong></strong> Windows için venv kurulum scriptleri, Playwright Chromium hazırlığı, ortam kontrolü ve secret içermeyen portable ZIP üretimi. Bu aşama gerçek .exe üretmeden önce güvenli masaüstü çalışma paketini standartlaştırır.</div></div>
  <div class="card-grid u-mt-14">
    <div class="card"><h3>Python</h3><div class="value">${esc(py.version||'-')}</div><div class="mini">${esc(py.executable||'-')}</div><div class="mini">${renderRich(badgeObj(py.ok?'good':'bad', py.ok?'Uygun':'Güncelle', py.recommended||''))}</div></div>
    <div class="card"><h3>Flask</h3><div class="value">${flask.ok?'OK':'-'}</div><div class="mini mono">${esc((flask.stdout||flask.stderr||flask.error||'').slice(0,160))}</div></div>
    <div class="card"><h3>Playwright</h3><div class="value">${pw.browser_ready?'OK':(pw.installed?'Kurulu':'-')}</div><div class="mini">${esc(pw.install_command||'python -m playwright install chromium')}</div></div>
    <div class="card"><h3>Komutlar</h3><div class="mini mono">INSTALL-WINDOWS.bat</div><div class="mini mono">START-WINDOWS.bat</div><div class="mini mono">python scripts/run_qa.py</div></div>
  </div>
  <div class="section"><div class="section-head"><h2>Windows Kurulum Akışı</h2></div><div class="card"><ol><li>ZIP'i kısa bir klasöre aç: <code>C:\SEOAuditSuite</code></li><li><code>INSTALL-WINDOWS.bat</code> çalıştır.</li><li>PDF/render gerekiyorsa Chromium kurulumuna izin ver.</li><li><code>START-WINDOWS.bat</code> çalıştır.</li><li><code>http://127.0.0.1:5000</code> adresini aç.</li></ol><div class="toolbar"><button class="secondary" data-action="desktop-probe">Playwright probe çalıştır</button><a class="secondary" href="/api/desktop/status" target="_blank">Status JSON</a></div></div></div>
  <div class="section"><div class="section-head"><h2>Runtime Klasörleri</h2></div>${dirs.length?renderTable('desktop_dirs',['PATH','STATUS','DETAIL'],dirs):'<div class="card"><div class="muted">Durum henüz yüklenmedi.</div></div>'}</div>
  <div class="section"><div class="section-head"><h2>Oluşturulan Portable Paketler</h2><div class="toolbar"><button class="secondary" data-action="desktop-packages-refresh">Paketleri yenile</button></div></div>${pkgs.length?renderTable('desktop_packages',['PACKAGE','SIZE','ACTIONS'],pkgs):'<div class="card"><div class="muted">Henüz desktop paketi oluşturulmadı.</div></div>'}</div>`;
}
function loadDesktopStatus(probe=false){
  fetch(`/api/desktop/status?probe_playwright=${probe?'1':'0'}`).then(r=>r.json()).then(d=>{state.desktopStatus=d; renderDesktopPack();}).catch(e=>console.warn(e));
}
function loadDesktopPackages(){
  fetch('/api/desktop/packages').then(r=>r.json()).then(d=>{state.desktopPackages=d.packages||[]; renderDesktopPack();}).catch(e=>console.warn(e));
}
function loadExeStatus(probe=false){
  fetch(`/api/exe/status?probe_playwright=${probe?'1':'0'}`).then(r=>r.json()).then(d=>{state.exeStatus=d; if(d&&Array.isArray(d.packages)&&(!state.exePackages||!state.exePackages.length)) state.exePackages=d.packages; renderExeBuilder();}).catch(e=>console.warn(e));
}
function loadExePackages(){
  fetch('/api/exe/builds').then(r=>r.json()).then(d=>{state.exePackages=d.packages||[]; renderExeBuilder();}).catch(e=>console.warn(e));
}
function buildExePackage(runBuild, mode){
  const box=document.getElementById('exeContent'); if(box) box.insertAdjacentHTML('afterbegin',`<div class="note">${runBuild?'PyInstaller derlemesi başlatıldı (uzun sürebilir, lütfen bekleyin)...':'Build hazırlığı yapılıyor...'}</div>`);
  fetch('/api/exe/build',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({mode:mode||'onedir',run_build:!!runBuild,probe_playwright:false})})
    .then(async r=>{const d=await r.json(); if(!r.ok || d.ok===false) throw new Error(d.error||'EXE paketi oluşturulamadı'); return d;})
    .then(d=>{loadExeStatus(false); loadExePackages(); alert('EXE işlemi tamamlandı: '+(d.filename||d.path||('mod: '+(d.mode||mode))));})
    .catch(e=>alert(e.message));
}
function cleanExeBuild(){
  fetch('/api/exe/clean',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})
    .then(r=>r.json()).then(()=>{loadExeStatus(false); loadExePackages(); alert('Build/dist klasörleri temizlendi.');})
    .catch(e=>alert(e.message));
}
function renderExeBuilder(){
  const box=document.getElementById('exeContent'); if(!box) return;
  const st=state.exeStatus||{};
  const py=st.python||{};
  const pin=st.pyinstaller||{};
  const spec=st.spec||{};
  const runner=st.runner||{};
  const cmds=st.commands||{};
  const pkgs=safeRows(state.exePackages).map(p=>({
    'PACKAGE':htmlObj(`<strong>${esc(p.filename)}</strong><div class="mini mono">${esc(p.created_at||'-')}</div>`),
    'SIZE':textObj(byteSize(p.size_bytes)),
    'ACTIONS':htmlObj(`<a class="secondary" href="/api/exe/builds/${encodeURIComponent(p.filename)}">İndir</a>`)
  }));
  box.innerHTML=`<div class="section"><div class="section-head"><h2>EXE Builder / PyInstaller</h2><div class="toolbar"><button class="secondary" data-action="exe-refresh">Durumu yenile</button><button class="secondary" data-action="exe-prepare">Build hazırla (spec)</button><button data-action="exe-build-custom">EXE derle</button><button class="secondary" data-action="exe-clean">Temizle</button></div></div>
  <div class="note"><strong></strong> PyInstaller ile tek-dizin (onedir) veya tek-dosya (onefile) Windows paketi üretimi. Derleme uzun sürebilir; önce "Build hazırla" ile spec/komutları kontrol edebilirsin. Gerçek .exe yalnızca Windows üzerinde üretilir.</div></div>
  <div class="card-grid u-mt-14">
    <div class="card"><h3>Python</h3><div class="value">${esc(py.version||'-')}</div><div class="mini mono">${esc(py.executable||'-')}</div></div>
    <div class="card"><h3>PyInstaller</h3><div class="value">${pin.installed?'OK':'-'}</div><div class="mini mono">${esc(pin.version||pin.install_command||'python -m pip install pyinstaller')}</div></div>
    <div class="card"><h3>Spec / Runner</h3><div>${renderRich(badgeObj(spec.exists?'good':'warning', spec.exists?'spec var':'spec yok','SEOAuditSuite.spec'))}</div><div class="mini mono">${esc(String((runner.exists?'runner: ':'')+(runner.path||'-')).slice(0,80))}</div></div>
    <div class="card"><h3>Çıktı</h3><div class="mini mono">${esc(st.output_dir||'data/exe_builds')}</div><div class="mini">dist: ${st.dist_exists?'var':'yok'} · build: ${st.build_exists?'var':'yok'}</div></div>
  </div>
  <div class="section"><div class="section-head"><h2>Derleme Modu</h2></div><div class="card"><div class="toolbar"><label class="mini">Mod: <select id="exeMode"><option value="onedir">onedir (klasör)</option><option value="onefile">onefile (tek .exe)</option></select></label><button data-action="exe-build-onedir">onedir derle</button><button data-action="exe-build-custom">Seçili modu derle</button></div>
  <div class="mini mono u-mt-14">${esc(cmds.build_onedir||'python scripts/build_exe.py --onedir')}</div><div class="mini mono">${esc(cmds.build_onefile||'python scripts/build_exe.py --onefile')}</div><div class="mini mono">${esc(cmds.clean||'python scripts/build_exe.py --clean')}</div>
  <div class="toolbar u-mt-14"><a class="secondary" href="/api/exe/status" target="_blank">Status JSON</a></div></div></div>
  <div class="section"><div class="section-head"><h2>Oluşturulan EXE Paketleri</h2><div class="toolbar"><button class="secondary" data-action="exe-packages-refresh">Paketleri yenile</button></div></div>${pkgs.length?renderTable('exe_builds',['PACKAGE','SIZE','ACTIONS'],pkgs):'<div class="card"><div class="muted">Henüz EXE paketi oluşturulmadı.</div></div>'}</div>`;
}
function buildDesktopPackage(){
  const box=document.getElementById('desktopContent'); if(box) box.insertAdjacentHTML('afterbegin','<div class="note">Portable ZIP oluşturuluyor...</div>');
  fetch('/api/desktop/build-package',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({probe_playwright:false})})
    .then(async r=>{const d=await r.json(); if(!r.ok || d.ok===false) throw new Error(d.error||'Paket oluşturulamadı'); return d;})
    .then(d=>{loadDesktopPackages(); alert('Portable paket oluşturuldu: '+(d.filename||d.path));})
    .catch(e=>alert(e.message));
}

function renderShellLauncher(){
  const box=document.getElementById('shellContent'); if(!box) return;
  const st=state.shellStatus||{};
  const py=st.python||{};
  const flask=st.flask_import||{};
  const webview=st.pywebview||{};
  const syntax=st.launcher_syntax||{};
  const imp=st.launcher_import||{};
  const dirs=safeRows(st.runtime_dirs).map(d=>({
    'PATH':textObj(d.path),
    'STATUS':badgeObj(d.writable?'good':'bad', d.writable?'Yazılabilir':'Hata', d.error||''),
    'DETAIL':textObj(d.error||'-')
  }));
  const pkgs=safeRows(state.shellPackages).map(p=>({
    'PACKAGE':htmlObj(`<strong>${esc(p.filename)}</strong><div class="mini mono">${esc(p.created_at||'-')}</div>`),
    'SIZE':textObj(byteSize(p.size_bytes)),
    'ACTIONS':htmlObj(`<a class="secondary" href="/api/shell/packages/${encodeURIComponent(p.filename)}">İndir</a>`)
  }));
  const webviewOk = webview.ok || (String(webview.stdout||'').toLowerCase().includes('ok'));
  box.innerHTML=`<div class="section"><div class="section-head"><h2>Desktop Shell / Launcher</h2><div class="toolbar"><button class="secondary" data-action="shell-refresh">Durumu yenile</button><button class="secondary" data-action="shell-probe">pywebview probe</button><button data-action="shell-build">Shell ZIP oluştur</button></div></div>
  <div class="note"><strong></strong> Flask çekirdeği bozulmadan uygulamayı yerel desktop shell gibi başlatan launcher eklendi. pywebview varsa tek pencere açar; yoksa otomatik olarak normal tarayıcıya düşer.</div></div>
  <div class="card-grid u-mt-14">
    <div class="card"><h3>Python</h3><div class="value">${esc(py.version||'-')}</div><div class="mini mono">${esc(py.executable||'-')}</div><div class="mini">${renderRich(badgeObj(py.ok?'good':'bad', py.ok?'Uygun':'Güncelle','Python 3.10+ önerilir'))}</div></div>
    <div class="card"><h3>Flask</h3><div class="value">${flask.ok?'OK':'-'}</div><div class="mini mono">${esc((flask.stdout||flask.stderr||flask.error||'').slice(0,160))}</div></div>
    <div class="card"><h3>pywebview</h3><div class="value">${webview.probe_skipped?'Probe yok':(webviewOk?'OK':'-')}</div><div class="mini mono">${esc(webview.install_command || 'python -m pip install pywebview')}</div></div>
    <div class="card"><h3>Launcher</h3><div>${renderRich(badgeObj((syntax.ok&&imp.ok)?'good':'warning',(syntax.ok&&imp.ok)?'Hazır':'Kontrol et','desktop_shell_launcher.py'))}</div><div class="mini mono">START-DESKTOP-SHELL.bat</div><div class="mini mono">python desktop_shell_launcher.py --mode auto</div></div>
  </div>
  <div class="section"><div class="section-head"><h2>Başlatma Modları</h2></div><div class="card"><div class="engine-links"><a><strong>Auto</strong><span class="mini mono">python desktop_shell_launcher.py --mode auto</span><span class="mini">pywebview varsa pencere, yoksa browser.</span></a><a><strong>Webview</strong><span class="mini mono">python desktop_shell_launcher.py --mode webview</span><span class="mini">pywebview zorunlu pencere modu.</span></a><a><strong>Browser</strong><span class="mini mono">python desktop_shell_launcher.py --mode browser</span><span class="mini">Yerel Flask + varsayılan tarayıcı.</span></a></div></div></div>
  <div class="section"><div class="section-head"><h2>Windows Komutları</h2></div><div class="card"><ol><li><code>INSTALL-WINDOWS.bat</code> ile bağımlılıkları kur.</li><li><code>START-DESKTOP-SHELL.bat</code> ile masaüstü kabuğu başlat.</li><li>pywebview istenirse <code>python -m pip install pywebview</code> çalıştır.</li><li>PDF/render için ayrıca <code>python -m playwright install chromium</code> gerekir.</li></ol><div class="toolbar"><a class="secondary" href="/api/shell/status" target="_blank">Shell Status JSON</a><button class="secondary" data-action="shell-probe">pywebview probe</button></div></div></div>
  <div class="section"><div class="section-head"><h2>Runtime Klasörleri</h2></div>${dirs.length?renderTable('shell_dirs',['PATH','STATUS','DETAIL'],dirs):'<div class="card"><div class="muted">Durum henüz yüklenmedi.</div></div>'}</div>
  <div class="section"><div class="section-head"><h2>Oluşturulan Shell Paketleri</h2><div class="toolbar"><button class="secondary" data-action="shell-packages-refresh">Paketleri yenile</button></div></div>${pkgs.length?renderTable('shell_packages',['PACKAGE','SIZE','ACTIONS'],pkgs):'<div class="card"><div class="muted">Henüz shell paketi oluşturulmadı.</div></div>'}</div>`;
}
function loadShellStatus(probe=false){
  fetch(`/api/shell/status?probe_webview=${probe?'1':'0'}`).then(r=>r.json()).then(d=>{state.shellStatus=d; renderShellLauncher();}).catch(e=>console.warn(e));
}
function loadShellPackages(){
  fetch('/api/shell/packages').then(r=>r.json()).then(d=>{state.shellPackages=d.packages||[]; renderShellLauncher();}).catch(e=>console.warn(e));
}
function buildShellPackage(){
  const box=document.getElementById('shellContent'); if(box) box.insertAdjacentHTML('afterbegin','<div class="note">Desktop Shell ZIP oluşturuluyor...</div>');
  fetch('/api/shell/build-package',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({probe_webview:false})})
    .then(async r=>{const d=await r.json(); if(!r.ok || d.ok===false) throw new Error(d.error||'Shell paketi oluşturulamadı'); return d;})
    .then(d=>{loadShellPackages(); alert('Shell paketi oluşturuldu: '+(d.filename||d.path));})
    .catch(e=>alert(e.message));
}


function recoveryBadge(ok){return badgeObj(ok?'good':'error', ok?'OK':'Fail', ok?'Kontrol başarılı':'Kontrol başarısız');}


function renderAssetSplitStatus(){
  const box=document.getElementById('assetContent'); if(!box) return;
  const data=state.assetStatus;
  if(!data){box.innerHTML='<div class="hero-empty">Frontend asset manifest ve CSP readiness yükleniyor…</div>'; return;}
  const inline=data.inline_scan||{};
  const assets=data.assets||{};
  const manifestRows=Object.entries(assets).map(([name,item])=>({
    'ASSET':textObj(name),
    'BOYUT':metricObj(item.size_bytes||0, item.exists?'good':'error', item.path||''),
    'SHA256':textObj((item.sha256||'-').slice(0,16)+(item.sha256?'…':'')),
    'DURUM':badgeObj(item.exists?'good':'error', item.exists?'Var':'Yok', item.path||'')
  }));
  const scanRows=[
    {'KONTROL':textObj('Inline <style> tag'), 'ADET':metricObj(inline.style_tag_count||0,(inline.style_tag_count||0)>0?'warning':'good','templates/index.html'), 'DURUM':badgeObj((inline.style_tag_count||0)>0?'warning':'good',(inline.style_tag_count||0)>0?'Kaldı':'Temiz','')},
    {'KONTROL':textObj('Inline <script> tag'), 'ADET':metricObj(inline.script_tag_count||0,(inline.script_tag_count||0)>0?'warning':'good','templates/index.html'), 'DURUM':badgeObj((inline.script_tag_count||0)>0?'warning':'good',(inline.script_tag_count||0)>0?'Kaldı':'Temiz','')},
    {'KONTROL':textObj('HTML style attribute'), 'ADET':metricObj(inline.template_style_attr_count||0,(inline.template_style_attr_count||0)>0?'warning':'good','template statik alan'), 'DURUM':badgeObj((inline.template_style_attr_count||0)>0?'warning':'good',(inline.template_style_attr_count||0)>0?'Kaldı':'Temiz','')},
    {'KONTROL':textObj('JS dinamik style attribute'), 'ADET':metricObj(inline.js_style_attr_count||0,(inline.js_style_attr_count||0)>0?'warning':'good','app.bundle.js içinde üretilen HTML'), 'DURUM':badgeObj((inline.js_style_attr_count||0)>0?'warning':'good',(inline.js_style_attr_count||0)>0?'Kaldı':'Temiz','')}
  ];
  const cls=data.csp_ready?'asset-ok':'asset-warn';
  box.innerHTML=`<div class="section"><div class="section-head"><h2>Frontend Asset Split / CSP Readiness</h2><div class="toolbar"><button class="secondary" data-action="assets-refresh">Yenile</button><a class="pill" href="/api/frontend-assets/manifest">Manifest JSON</a></div></div>
  <div class="card-grid u-mb-12"><div class="card ${cls}"><h3>CSP Hazırlığı</h3><div class="value value-lg">${data.csp_ready?'READY':'KONTROL'}</div><div class="mini">${esc(data.summary||'')}</div></div><div class="card"><h3>CSS</h3><div class="value">${assets.css&&assets.css.exists?'Ayrıldı':'Eksik'}</div><div class="mini">static/assets/app.bundle.css</div></div><div class="card"><h3>JS</h3><div class="value">${assets.js&&assets.js.exists?'Ayrıldı':'Eksik'}</div><div class="mini">static/assets/app.bundle.js</div></div><div class="card"><h3>Önerilen CSP</h3><div class="mini mono">${esc(data.recommended_csp||'-')}</div></div></div>
  <div class="section"><div class="section-head"><h2>Manifest</h2></div>${renderTable('asset_manifest',['ASSET','BOYUT','SHA256','DURUM'],manifestRows)}</div>
  <div class="section u-mt-12"><div class="section-head"><h2>Inline Temizlik Kontrolü</h2></div>${renderTable('asset_inline_scan',['KONTROL','ADET','DURUM'],scanRows)}</div></div>`;
}
function loadAssetSplitStatus(silent=false){
  fetch('/api/frontend-assets/status').then(r=>r.json()).then(d=>{state.assetStatus=d; renderAssetSplitStatus();}).catch(e=>{if(!silent) alert(e.message);});
}

function renderOfflineAssetsStatus(){
  const box=document.getElementById('offlineContent'); if(!box) return;
  const data=state.offlineStatus;
  if(!data){box.innerHTML='<div class="hero-empty">Offline asset durumu yükleniyor…</div>'; return;}
  const deps=data.dependencies||{};
  const checks=safeRows(data.checks).map(c=>({
    'STATUS':badgeObj(c.status==='pass'?'good':(c.status==='fail'?'error':'warn'), c.status||'-', c.detail||''),
    'KONTROL':textObj(c.title||c.code||'-'),
    'DETAY':textObj(c.detail||'-')
  }));
  const remoteRows=safeRows(deps.remote_dependencies).map(r=>({
    'SOURCE':textObj(r.source||'-'),
    'KIND':textObj(r.kind||'-'),
    'HOST':textObj(r.host||'-'),
    'URL':textObj(r.url||'-')
  }));
  const font=data.font_strategy||{};
  box.innerHTML=`<div class="section"><div class="section-head"><h2>Local Fonts / Offline Asset Mode</h2><div class="toolbar"><button class="secondary" data-action="offline-refresh">Yenile</button><a class="pill" href="/api/offline-assets/manifest">Offline Manifest</a></div></div>
    <div class="kpi-grid"><div class="card"><h3>Offline Ready</h3><div class="value ${data.offline_ready?'good':'bad'}">${data.offline_ready?'Hazır':'Eksik'}</div><div class="mini">${esc(data.summary||'')}</div></div>
      <div class="card"><h3>Remote URL</h3><div class="value">${esc(deps.remote_dependency_count||0)}</div><div class="mini">HTML/CSS/JS içinde dış bağlantı</div></div>
      <div class="card"><h3>Google Fonts</h3><div class="value">${esc(deps.google_font_dependency_count||0)}</div><div class="mini">fonts.googleapis / fonts.gstatic işareti</div></div>
      <div class="card"><h3>Font Binary</h3><div class="value">${font.font_binaries_included?'Var':'Yok'}</div><div class="mini">Sistem font stack kullanılır.</div></div></div></div>
    <div class="section"><div class="callout"><strong>Not:</strong> Bu paket font dosyası içermez. UI, işletim sistemi font yığınıyla çalışır; bu nedenle internet bağlantısı ve Google Fonts CSP izni gerekmez.</div></div>
    <div class="section"><div class="section-head"><h2>Offline Checks</h2><div class="mini">Dış bağımlılık ve sistem font kontrolleri</div></div>${checks.length?renderTable('offline_checks',['STATUS','KONTROL','DETAY'],checks):'<div class="mini">Kontrol yok.</div>'}</div>
    <div class="section"><div class="section-head"><h2>External Dependencies</h2><div class="mini">0 olması hedeflenir.</div></div>${remoteRows.length?renderTable('offline_remote',['SOURCE','KIND','HOST','URL'],remoteRows):'<div class="mini">Dış asset bağımlılığı bulunmadı.</div>'}</div>
    <div class="section"><div class="section-head"><h2>Recommended Offline CSP</h2><div class="mini">Remote font izni gerektirmez.</div></div><pre>${esc(data.recommended_csp||'')}</pre></div>`;
}
function loadOfflineAssetsStatus(silent=false){
  fetch('/api/offline-assets/status').then(r=>r.json()).then(d=>{state.offlineStatus=d; renderOfflineAssetsStatus();}).catch(e=>{if(!silent) alert(e.message);});
}


function renderUiPerformanceBudget(){
  const box=document.getElementById('uiBudgetContent'); if(!box) return;
  const data=state.uiPerformanceStatus;
  if(!data){box.innerHTML='<div class="hero-empty">UI performance budget verisi yükleniyor…</div>'; return;}
  const assets=data.assets||{};
  const counts=data.check_counts||{};
  const totals=data.totals||{};
  const assetRows=Object.entries(assets).map(([name,item])=>({
    'ASSET':textObj(name),
    'RAW':metricObj(byteSize(item.size_bytes||0), item.exists?'good':'error', item.path||''),
    'GZIP':metricObj(byteSize(item.gzip_bytes||0), item.exists?'good':'error', 'gzip -9 yaklaşık boyut'),
    'LINES':metricObj(item.line_count||0, (item.line_count||0)>3000?'warning':'good', 'Satır sayısı'),
    'SHA256':textObj((item.sha256||'-').slice(0,16)+(item.sha256?'…':'')),
    'PATH':textObj(item.path||'-')
  }));
  const checkRows=safeRows(data.checks).map(c=>({
    'STATUS':badgeObj(c.status==='pass'?'good':(c.status==='fail'?'error':'warning'), c.status||'-', c.detail||''),
    'CHECK':textObj(c.title||c.code||'-'),
    'VALUE':metricObj(c.unit==='bytes'?byteSize(c.value||0):(c.value??0), c.status==='fail'?'error':(c.status==='warn'?'warning':'good'), c.detail||''),
    'LIMIT':textObj(c.limit? (c.unit==='bytes'?byteSize(c.limit):String(c.limit)+' '+(c.unit||'')) : '-'),
    'PERCENT':textObj(c.percent===null||c.percent===undefined?'-':String(c.percent)+'%'),
    'DETAIL':textObj(c.detail||'-')
  }));
  const recRows=safeRows(data.recommendations).map((r,i)=>({'#':i+1,'ÖNERİ':textObj(r)}));
  const cssRows=safeRows(data.largest_css_selectors).map(r=>({'SELECTOR':textObj(r.selector||'-'),'DECL':r.declaration_count||0,'LEN':r.length||0}));
  box.innerHTML=`<div class="section"><div class="section-head"><h2>UI Performance Budget / Bundle Monitor</h2><div class="toolbar"><button class="secondary" data-action="ui-budget-refresh">Yenile</button><a class="pill" href="/api/ui-performance/manifest">Manifest JSON</a><a class="pill" href="/api/ui-performance/export?format=md">MD</a><a class="pill" href="/api/ui-performance/export?format=csv">CSV</a></div></div>
    <div class="card-grid u-mb-12"><div class="card ${data.ok?'asset-ok':'asset-warn'}"><h3>UI Budget</h3><div class="value value-lg">${esc(data.score??'-')}/100</div><div class="mini">${esc(data.summary||'')}</div></div>
      <div class="card"><h3>Raw Toplam</h3><div class="value">${esc(byteSize(totals.asset_bytes||0))}</div><div class="mini">CSS + JS raw bundle</div></div>
      <div class="card"><h3>Gzip Toplam</h3><div class="value">${esc(byteSize(totals.asset_gzip_bytes||0))}</div><div class="mini">Yaklaşık gzip -9</div></div>
      <div class="card"><h3>Kontrol</h3><div class="value">${esc(counts.total||0)}</div><div class="mini">Pass ${esc(counts.pass||0)} · Warn ${esc(counts.warn||0)} · Fail ${esc(counts.fail||0)}</div></div></div>
    <div class="section"><div class="section-head"><h2>Asset Summary</h2><div class="mini">Raw/gzip boyutları ve satır sayıları</div></div>${assetRows.length?renderTable('ui_budget_assets',['ASSET','RAW','GZIP','LINES','SHA256','PATH'],assetRows):'<div class="mini">Asset yok.</div>'}</div>
    <div class="section"><div class="section-head"><h2>Budget Checks</h2><div class="mini">Sınır aşımı fail; sınıra yaklaşma warning olur.</div></div>${renderTable('ui_budget_checks',['STATUS','CHECK','VALUE','LIMIT','PERCENT','DETAIL'],checkRows)}</div>
    <div class="section"><div class="section-head"><h2>Öneriler</h2></div>${recRows.length?renderTable('ui_budget_recs',['#','ÖNERİ'],recRows):'<div class="mini">Öneri yok.</div>'}</div>
    <div class="section"><div class="section-head"><h2>CSS Karmaşıklık Örnekleri</h2><div class="mini">En uzun selector/declaration blokları</div></div>${cssRows.length?renderTable('ui_budget_css',['SELECTOR','DECL','LEN'],cssRows):'<div class="mini">CSS selector kaydı yok.</div>'}</div></div>`;
}
function loadUiPerformanceBudget(silent=false){
  fetch('/api/ui-performance/status').then(r=>r.json()).then(d=>{state.uiPerformanceStatus=d; renderUiPerformanceBudget();}).catch(e=>{if(!silent) alert(e.message);});
}

function loadLazyModuleStatus(silent=false){fetch('/api/lazy-modules/status').then(r=>r.json()).then(d=>{state.lazyModuleStatus=d; state.lazyModuleManifest=d.manifest||null; renderLazyModuleStatus();}).catch(e=>{if(!silent) alert(e.message);});}


function loadTableViewsStatus(silent=false){fetch('/api/table-views/status').then(r=>r.json()).then(d=>{state.tableViewStatus=d; state.tableViewManifest=d.manifest||null; renderTableViews();}).catch(e=>{if(!silent) alert(e.message);});}
function renderTableViews(){
  const el=document.getElementById('tableViewsContent'); if(!el) return;
  const data=state.tableViewStatus||{}; const manifest=data.manifest||{}; const metrics=data.metrics||{}; const counts=data.counts||{};
  const savedRows=Object.entries(state.tableSavedViews||{}).map(([k,v])=>({'TABLE':textObj(k,k),'HIDDEN':textObj(safeRows(v.hidden).join(', ')||'-'),'SORT':textObj(v.sort?`${v.sort.column} ${v.sort.dir}`:'-'),'SAVED':textObj(v.saved_at||'-'),'ACTIONS':htmlObj(`<button class="secondary" data-action="tv-delete-saved" data-table-key="${esc(k)}">Sil</button>`)}));
  const searchRows=Object.entries(state.tableSearch||{}).filter(([,v])=>String(v||'').trim()).map(([k,v])=>({'TABLE':textObj(k,k),'SEARCH':textObj(v),'ACTIONS':htmlObj(`<button class="secondary" data-action="tv-clear-search" data-table-key="${esc(k)}">Temizle</button>`)}));
  const checkRows=safeRows(data.checks).map(c=>({'STATUS':badgeObj(c.status==='pass'?'good':(c.status==='fail'?'error':'warning'),c.status||'-'),'CODE':textObj(c.code||'-'),'SEVERITY':textObj(c.severity||'-'),'DETAIL':textObj(c.detail||'-')}));
  const featRows=safeRows(data.features||manifest.features).map(f=>({'FEATURE':textObj(f.title||f.id||'-'),'SCOPE':textObj(f.scope||'-')}));
  const assetRows=safeRows(data.assets).map(a=>({'ASSET':textObj(a.path||'-'),'EXISTS':badgeObj(a.exists?'good':'error',a.exists?'Var':'Yok'),'RAW':metricObj(a.size_bytes||0,'notice'),'GZIP':metricObj(a.gzip_bytes||0,'notice'),'HASH':textObj(String(a.sha256||'').slice(0,16))}));
  el.innerHTML=`<div class="note"><strong></strong> Her renderTable çıktısına hızlı arama, kolon görünürlüğü, sıralama ve local saved view eklenir. Export verileri etkilenmez; bu yalnızca UI görünümüdür.</div>
    <div class="toolbar u-mt-12"><button type="button" class="pill active" data-action="table-views-refresh">Yenile</button><a class="pill" href="/api/table-views/manifest">Manifest JSON</a><a class="pill" href="/api/table-views/export?format=md">Markdown</a><a class="pill" href="/api/table-views/export?format=csv">CSV</a><button type="button" class="secondary" data-action="tv-clear-all">Tüm table view state temizle</button></div>
    <div class="card-grid u-mt-14"><div class="card"><h3>Skor</h3><div class="value">${esc(data.score??'-')}</div><div class="mini">${esc(data.summary||'-')}</div></div><div class="card"><h3>Kontrol</h3><div class="value">${esc(counts.total||0)}</div><div class="mini">Pass ${esc(counts.pass||0)} · Fail ${esc(counts.fail||0)}</div></div><div class="card"><h3>Kayıtlı görünüm</h3><div class="value">${esc(Object.keys(state.tableSavedViews||{}).length)}</div><div class="mini">localStorage tabanlı</div></div><div class="card"><h3>Aktif arama</h3><div class="value">${esc(searchRows.length)}</div><div class="mini">Geçerli oturum/kalıcı arama</div></div><div class="card"><h3>renderTable</h3><div class="value">${esc(metrics.render_table_calls||0)}</div><div class="mini">Otomatik kapsanan tablo çağrısı</div></div></div>
    <div class="section"><div class="section-head"><h2>Özellikler</h2></div>${renderTable('table_views_features',['FEATURE','SCOPE'],featRows)}</div>
    <div class="section"><div class="section-head"><h2>Kayıtlı tablo görünümleri</h2></div>${savedRows.length?renderTable('table_views_saved',['TABLE','HIDDEN','SORT','SAVED','ACTIONS'],savedRows):'<div class="card"><div class="muted">Henüz kayıtlı görünüm yok.</div></div>'}</div>
    <div class="section"><div class="section-head"><h2>Aktif aramalar</h2></div>${searchRows.length?renderTable('table_views_searches',['TABLE','SEARCH','ACTIONS'],searchRows):'<div class="card"><div class="muted">Aktif tablo araması yok.</div></div>'}</div>
    <div class="section"><div class="section-head"><h2>Kontroller</h2></div>${renderTable('table_views_checks',['STATUS','CODE','SEVERITY','DETAIL'],checkRows)}</div>
    <div class="section"><div class="section-head"><h2>İlgili assetler</h2></div>${renderTable('table_views_assets',['ASSET','EXISTS','RAW','GZIP','HASH'],assetRows)}</div>`;
}

function loadTableExportStatus(silent=false){fetch('/api/table-export/status').then(r=>r.json()).then(d=>{state.tableExportStatus=d; state.tableExportManifest=d.manifest||null; renderTableExportStatus();}).catch(e=>{if(!silent) alert(e.message);});}
function renderTableExportStatus(){
  const el=document.getElementById('tableExportContent'); if(!el) return;
  const data=state.tableExportStatus||{}; const counts=data.counts||{}; const metrics=data.metrics||{}; const checks=safeRows(data.checks);
  const registryRows=Object.entries(state.tableExportRegistry||{}).map(([k,v])=>({'TABLE':textObj(k,k),'ROWS':metricObj(safeRows(v.rows).length,'notice','Filtrelenmiş/sıralanmış satır sayısı'),'COLUMNS':metricObj(safeRows(v.columns).length,'notice','Görünen kolon sayısı'),'QUERY':textObj(v.query||'-'),'SORT':textObj(v.sort?`${v.sort.column} ${v.sort.dir}`:'-'),'UPDATED':textObj(v.updated_at||'-'),'EXPORT':htmlObj(`<button type="button" class="secondary" data-action="tv-export-csv" data-table-key="${esc(k)}">CSV</button> <button type="button" class="secondary" data-action="tv-export-json" data-table-key="${esc(k)}">JSON</button> <button type="button" class="secondary" data-action="tv-export-md" data-table-key="${esc(k)}">MD</button>`)}));
  const checkRows=checks.map(c=>({'STATUS':badgeObj(c.status==='pass'?'good':(c.severity==='error'?'error':'warning'),c.status||'-'),'CODE':textObj(c.code||'-'),'SEVERITY':textObj(c.severity||'-'),'DETAIL':textObj(c.detail||'-')}));
  const featRows=safeRows(data.features).map(f=>({'FEATURE':textObj(f.title||f.id||'-'),'SCOPE':textObj(f.scope||'-')}));
  const assetRows=safeRows(data.assets).map(a=>({'ASSET':textObj(a.path||'-'),'EXISTS':badgeObj(a.exists?'good':'error',a.exists?'Var':'Yok'),'RAW':metricObj(a.size_bytes||0,'notice','Byte'),'GZIP':metricObj(a.gzip_bytes||0,'notice','Gzip byte'),'HASH':textObj(String(a.sha256||'').slice(0,16))}));
  const last=state.tableExportLast||{};
  el.innerHTML=`<div class="note"><strong>Filtrelenmiş dışa aktarma:</strong> Tablodaki aktif arama, sıralama ve görünen kolonlar dikkate alınarak CSV/JSON/Markdown çıktı üretilir. Virtual table kullanılsa bile export, DOM'da görünen satırlarla sınırlı kalmaz.</div>
    <div class="toolbar u-mt-12"><button type="button" class="pill active" data-action="table-export-refresh">Yenile</button><a class="pill" href="/api/table-export/manifest">Manifest JSON</a><a class="pill" href="/api/table-export/export?format=md">Markdown</a><a class="pill" href="/api/table-export/export?format=csv">CSV</a></div>
    <div class="card-grid u-mt-14"><div class="card"><h3>Skor</h3><div class="value">${esc(data.score??'-')}</div><div class="mini">${esc(data.summary||'-')}</div></div><div class="card"><h3>Aktif tablo snapshot</h3><div class="value">${esc(Object.keys(state.tableExportRegistry||{}).length)}</div><div class="mini">renderTable registry</div></div><div class="card"><h3>Format</h3><div class="value value-lg">CSV / JSON / MD</div><div class="mini">Aktif görünüm export</div></div><div class="card"><h3>Son export</h3><div class="value value-lg">${esc(last.format||'-')}</div><div class="mini">${esc(last.key||'Henüz yok')} · ${esc(last.row_count||0)} satır</div></div><div class="card"><h3>Kontrol</h3><div class="value">${esc(counts.total||0)}</div><div class="mini">Pass ${esc(counts.pass||0)} · Fail ${esc(counts.fail||0)}</div></div></div>
    <div class="section"><div class="section-head"><h2>Aktif tablo export registry</h2><div class="mini">Bu oturumda render edilmiş tablolar</div></div>${registryRows.length?renderTable('table_export_registry',['TABLE','ROWS','COLUMNS','QUERY','SORT','UPDATED','EXPORT'],registryRows):'<div class="card"><div class="muted">Henüz export edilebilir tablo snapshot oluşmadı. Önce bir rapor ekranı aç.</div></div>'}</div>
    <div class="section"><div class="section-head"><h2>Özellikler</h2></div>${renderTable('table_export_features',['FEATURE','SCOPE'],featRows)}</div>
    <div class="section"><div class="section-head"><h2>Kontroller</h2></div>${renderTable('table_export_checks',['STATUS','CODE','SEVERITY','DETAIL'],checkRows)}</div>
    <div class="section"><div class="section-head"><h2>İlgili assetler</h2></div>${renderTable('table_export_assets',['ASSET','EXISTS','RAW','GZIP','HASH'],assetRows)}</div>`;
}

function loadUiStateStatus(silent=false){fetch('/api/ui-state/status').then(r=>r.json()).then(d=>{state.uiStateStatus=d; state.uiStateManifest=d.manifest||null; const th=d.thresholds||{}; if(th.virtual_threshold_rows) state.virtualTableThreshold=Number(th.virtual_threshold_rows); if(th.virtual_page_size_rows) state.virtualTableDefaultPageSize=Number(th.virtual_page_size_rows); renderUiStateStore();}).catch(e=>{if(!silent) alert(e.message);});}
function renderUiStateStore(){
  const el=document.getElementById('uiStateContent'); if(!el) return;
  const data=state.uiStateStatus||{}; const manifest=data.manifest||{}; const summary=manifest.summary||{}; const thresholds=data.thresholds||{}; const metrics=data.metrics||{}; const checks=safeRows(data.checks);
  const windowRows=Object.entries(state.virtualTableWindows||{}).map(([k,v])=>({'TABLE KEY':textObj(k,k),'LIMIT':metricObj(v,'notice','Bu tablo için mevcut gösterim limiti.'),'ACTIONS':htmlObj(`<button type="button" class="secondary" data-action="vt-reset" data-key="${esc(k)}">Sıfırla</button>`) }));
  const checkRows=checks.map(c=>({'STATUS':badgeObj(c.status==='pass'?'good':(c.severity==='error'?'error':'warning'),c.status||'-'),'CODE':textObj(c.code||'-'),'SEVERITY':textObj(c.severity||'-'),'DETAIL':textObj(c.detail||'-')}));
  const assetRows=safeRows(data.assets).map(a=>({'ASSET':textObj(a.path||'-'),'EXISTS':badgeObj(a.exists?'good':'error',a.exists?'Var':'Yok'),'RAW':metricObj(a.size_bytes||0,'notice','Byte'),'GZIP':metricObj(a.gzip_bytes||0,'notice','Gzip byte'),'HASH':textObj(String(a.sha256||'').slice(0,16))}));
  el.innerHTML=`<div class="note"><strong></strong> Merkezi UI state ve büyük tablo virtualization katmanı. Büyük tablolar ilk yükte sınırlı satır üretir; kullanıcı isterse tabloyu kademeli açar.</div>
    <div class="toolbar u-mt-12"><button type="button" class="pill active" data-action="ui-state-refresh">Yenile</button><a class="pill" href="/api/ui-state/manifest">Manifest JSON</a><a class="pill" href="/api/ui-state/export?format=md">Markdown</a><a class="pill" href="/api/ui-state/export?format=csv">CSV</a></div>
    <div class="card-grid u-mt-14"><div class="card"><h3>Skor</h3><div class="value">${esc(summary.score ?? data.score ?? '-')}</div><div class="mini">${esc(summary.message||data.summary||'-')}</div></div><div class="card"><h3>Virtual threshold</h3><div class="value">${esc(thresholds.virtual_threshold_rows || state.virtualTableThreshold)}</div><div class="mini">Bu satır üstünde tablo kademeli yüklenir.</div></div><div class="card"><h3>Page size</h3><div class="value">${esc(thresholds.virtual_page_size_rows || state.virtualTableDefaultPageSize)}</div><div class="mini">+ butonu ile eklenecek satır sayısı.</div></div><div class="card"><h3>Açık virtual tablo</h3><div class="value">${esc(Object.keys(state.virtualTableWindows||{}).length)}</div><div class="mini">Runtime UI state içinde tutulan tablo pencereleri.</div></div><div class="card"><h3>Central store</h3><div class="value value-lg">${metrics.central_ui_store?'Var':'Yok'}</div><div class="mini">UIStore marker kontrolü.</div></div><div class="card"><h3>Virtual render</h3><div class="value value-lg">${metrics.virtualized_render_table?'Aktif':'Pasif'}</div><div class="mini">renderTable virtualization yönlendirmesi.</div></div></div>
    <div class="section"><div class="section-head"><h2>Runtime virtual windows</h2><div class="mini">Mevcut oturumda kademeli açılmış tablolar</div></div>${windowRows.length?renderTable('ui_virtual_windows',['TABLE KEY','LIMIT','ACTIONS'],windowRows):'<div class="card"><div class="muted">Henüz virtual table penceresi açılmadı.</div></div>'}</div>
    <div class="section"><div class="section-head"><h2>Kontroller</h2></div>${renderTable('ui_state_checks',['STATUS','CODE','SEVERITY','DETAIL'],checkRows)}</div>
    <div class="section"><div class="section-head"><h2>İlgili frontend assetleri</h2></div>${renderTable('ui_state_assets',['ASSET','EXISTS','RAW','GZIP','HASH'],assetRows)}</div>`;
}
function setVirtualTableWindow(key, mode){
  if(!key) return;
  const current=Number(state.virtualTableWindows[key] || state.virtualTableDefaultPageSize || 100);
  const parts=String(key).split(':');
  const total=Number(parts[parts.length-1]) || current;
  if(mode==='all') UIStore.set(`virtualTableWindows.${key}`, total);
  else if(mode==='reset') { delete state.virtualTableWindows[key]; UIStore.emit('virtualTableWindows', state.virtualTableWindows); }
  else UIStore.set(`virtualTableWindows.${key}`, Math.min(total, current + Number(state.virtualTableDefaultPageSize || 100)));
  renderAll();
}

function renderLazyModuleStatus(){
  const el=document.getElementById('lazyModuleContent'); if(!el) return;
  const data=state.lazyModuleStatus||{}; const manifest=data.manifest||{}; const modules=safeRows(data.modules||manifest.modules||[]);
  const loaded=Object.values(state.lazyRouteModules||{}).filter(x=>x&&x.loaded).map(x=>x.group);
  const rows=modules.map(m=>({
    'MODULE':textObj(m.id||'-',m.description||''),
    'ROUTES':textObj((m.routes||[]).join(', ')||'-'),
    'LOAD':badgeObj(loaded.includes(m.id)?'good':'notice',loaded.includes(m.id)?'Loaded':'Lazy','Route değişiminde import edilir.'),
    'JS RAW':metricObj(m.size_bytes||0,(m.size_bytes||0)<=120000?'good':'warning','Chunk raw byte'),
    'JS GZIP':metricObj(m.gzip_bytes||0,(m.gzip_bytes||0)<=40000?'good':'warning','Chunk gzip byte'),
    'PATH':textObj(m.path||'-'),
    'HASH':textObj(String(m.sha256||'').slice(0,12)||'-')
  }));
  const logRows=safeRows(state.lazyRouteLog).slice(-20).reverse().map(x=>({'MODULE':textObj(x.module||'-'),'STATUS':badgeObj(x.status==='loaded'?'good':'warning',x.status||'-'),'MS':x.ms??'-','AT':textObj(x.at||'-'),'ERROR':textObj(x.error||'-')}));
  const totals=data.totals||{};
  el.innerHTML = `<div class="note"><strong></strong> Route-based lazy module ve backend-first control registry katmanı. Kontrol sözlüğü önce /api/control-registry üzerinden gelir; static JS yalnız fallback olarak kullanılır.</div>
    <div class="toolbar u-mt-12"><button type="button" class="pill active" data-action="lazy-modules-refresh">Yenile</button><a class="pill" href="/api/lazy-modules/manifest">Manifest JSON</a></div>
    <div class="card-grid u-mt-14 u-mb-12"><div class="card ${data.ok?'asset-ok':'asset-warn'}"><h3>Lazy Module Score</h3><div class="value value-lg">${esc(data.score??'-')}/100</div><div class="mini">${esc(data.summary||'')}</div></div><div class="card"><h3>Chunk sayısı</h3><div class="value">${esc(totals.module_count||modules.length)}</div></div><div class="card"><h3>Toplam gzip</h3><div class="value">${esc(totals.total_gzip_bytes||0)}</div><div class="mini">bytes</div></div><div class="card"><h3>Yüklenen grup</h3><div class="value">${esc(loaded.length)}</div><div class="mini">${esc(loaded.join(', ')||'Henüz yok')}</div></div><div class="card"><h3>Control registry</h3><div class="value">${esc(state.controlRegistryLoaded?'Loaded':'Lazy')}</div><div class="mini">${esc(CONTROL_REGISTRY.length)} kontrol · ${esc(state.controlRegistrySource||'lazy')}</div></div></div>
    <div class="section"><div class="section-head"><h2>Lazy route modules</h2><div class="mini">Route/chunk haritası ve boyut bütçesi</div></div>${renderTable('lazy_modules',['MODULE','ROUTES','LOAD','JS RAW','JS GZIP','PATH','HASH'], rows)}</div>
    <div class="section"><div class="section-head"><h2>Runtime lazy load log</h2><div class="mini">Son 20 import olayı</div></div>${logRows.length?renderTable('lazy_log',['MODULE','STATUS','MS','AT','ERROR'], logRows):'<div class="mini">Henüz lazy import olayı yok.</div>'}</div>`;
}

function renderProductionHardening(){
  const st=state.productionStatus||{}; const cfg=st.config||{}; const counts=st.check_counts||{}; const checks=state.productionChecklist||[]; const events=state.productionEvents||st.events_recent||[];
  const checklistRows = checks.map(c=>({
    'STATUS': badgeObj(c.status==='pass'?'good':c.status==='fail'?'error':'warning', c.status||'-', c.detail||''),
    'CODE': textObj(c.code||'-'),
    'KONTROL': textObj(c.title||'-'),
    'DETAY': textObj(c.detail||'-')
  }));
  const eventRows = events.map(e=>({
    'TARİH': textObj(e.created_at||'-'),
    'SEVERITY': badgeObj(e.severity==='warning'?'warning':e.severity==='error'?'error':'notice', e.severity||'-'),
    'TÜR': textObj(e.type||'-'),
    'DETAY': textObj(JSON.stringify(e.detail||{}).slice(0,260))
  }));
  document.getElementById('productionContent').innerHTML=`
    <div class="section-head"><h2>Production Hardening / Security Lockdown</h2><div class="toolbar"><button type="button" class="secondary" data-action="production-refresh">Yenile</button><button type="button" class="secondary" data-action="production-checklist">Checklist</button></div></div>
    <div class="card-grid">
      <div class="card"><h3>Karar</h3><div class="value value-lg">${st.ok?'PASS':'KONTROL'}</div><div class="mini">Fail: ${esc(counts.fail||0)} · Warn: ${esc(counts.warn||0)} · Pass: ${esc(counts.pass||0)}</div></div>
      <div class="card"><h3>Admin Token</h3><div class="value value-lg">${cfg.admin_token_configured?'Var':'Yok'}</div><div class="mini">Zorunlu: ${cfg.require_admin_token?'Evet':'Hayır'} · Public: ${cfg.public_mode?'Evet':'Hayır'}</div></div>
      <div class="card"><h3>Rate Limit</h3><div class="value">${esc(cfg.rate_limit_per_minute||'-')}</div><div class="mini">Etkin: ${cfg.rate_limit_enabled?'Evet':'Hayır'} / dakika</div></div>
      <div class="card"><h3>Request Limit</h3><div class="value">${esc(cfg.max_content_length_mb||'-')} MB</div><div class="mini">Büyük upload ve gövde taşması engeli</div></div>
      <div class="card"><h3>CSP</h3><div class="value value-lg">${esc(cfg.csp_mode||'-')}</div><div class="mini">Uzak font izinleri kaldırıldı; Offline Assets ekranını kontrol et.</div></div>
      <div class="card"><h3>Security Events</h3><div class="value">${esc(events.length||0)}</div><div class="mini">Son kayıtlar</div></div>
    </div>
    <div class="section"><div class="callout"><strong>Not:</strong> Bu katman yerel kullanımı bozmaz. Public/ekip içi kullanımda <span class="mono">SEO_AUDIT_ADMIN_TOKEN</span> ve <span class="mono">SEO_AUDIT_REQUIRE_ADMIN_TOKEN=true</span> önerilir. Security headers, rate limit, request size limit ve path traversal guard varsayılan olarak devrededir.</div></div>
    <div class="section"><div class="section-head"><h2>Admin Token Helper</h2><div class="mini">Token tarayıcı localStorage içinde tutulur; proje/export verisine kaydedilmez.</div></div><div class="toolbar"><input id="productionAdminToken" type="password" placeholder="Admin token" autocomplete="off" value="${esc(localStorage.getItem('seoAuditAdminToken')||'')}"><button type="button" class="secondary" data-action="production-token-save">Token kaydet</button><button type="button" class="secondary" data-action="production-token-clear">Token temizle</button></div></div>
    <div class="section"><div class="section-head"><h2>Production Checklist</h2><div class="mini">Security Lockdown kontrol listesi</div></div>${checklistRows.length?renderTable('production_checklist',['STATUS','CODE','KONTROL','DETAY'],checklistRows):'<div class="mini">Checklist yüklenmedi.</div>'}</div>
    <div class="section"><div class="section-head"><h2>Security Events</h2><div class="mini">Rate limit, token ve path güvenliği kayıtları</div></div>${eventRows.length?renderTable('production_events',['TARİH','SEVERITY','TÜR','DETAY'],eventRows):'<div class="mini">Henüz security event yok.</div>'}</div>`;
}

function saveProductionToken(){
  const token=document.getElementById('productionAdminToken')?.value||'';
  if(token) localStorage.setItem('seoAuditAdminToken', token); else localStorage.removeItem('seoAuditAdminToken');
  alert(token?'Admin token tarayıcıya kaydedildi.':'Admin token temizlendi.');
  loadProductionSecurity(true);
  loadAssetSplitStatus(true);
}
function clearProductionToken(){localStorage.removeItem('seoAuditAdminToken'); const el=document.getElementById('productionAdminToken'); if(el) el.value=''; alert('Admin token temizlendi.'); loadProductionSecurity(true);}
function loadProductionSecurity(silent=false){
  Promise.all([
    fetch('/api/production/status').then(r=>r.json()),
    fetch('/api/production/checklist').then(r=>r.json()),
    fetch('/api/production/events').then(r=>r.json())
  ]).then(([status,checklist,events])=>{state.productionStatus=status; state.productionChecklist=checklist.checks||[]; state.productionEvents=events.events||[]; renderProductionHardening();}).catch(e=>{if(!silent) alert(e.message);});
}


function loadTablePresetsStatus(silent=false){fetch('/api/table-presets/status').then(r=>r.json()).then(d=>{state.tablePresetsStatus=d; state.tablePresetsManifest=d.manifest||null; renderTablePresetsStatus();}).catch(e=>{if(!silent) alert(e.message);});}
function renderTablePresetsStatus(){
  const el=document.getElementById('tablePresetsContent'); if(!el) return;
  const data=state.tablePresetsStatus||{};
  const counts=data.counts||{};
  const presets=Object.values(state.tablePresets||{}).sort((a,b)=>String(b.updated_at||b.created_at||'').localeCompare(String(a.updated_at||a.created_at||'')));
  const byTable={};
  presets.forEach(p=>{const k=p.table_key||'*'; byTable[k]=(byTable[k]||0)+1;});
  const presetRows=presets.map(p=>({'PRESET':textObj(p.name||p.id,p.id),'SCOPE':badgeObj(p.scope==='team'?'good':'notice',p.scope||'personal'),'TABLE':textObj(p.table_key||'*'),'SEARCH':textObj(p.search||'-'),'HIDDEN':metricObj(safeRows(p.hidden).length,'notice','Gizli kolon sayısı'),'SORT':textObj(p.sort?`${p.sort.column} ${p.sort.dir}`:'-'),'UPDATED':textObj(p.updated_at||p.created_at||'-'),'ACTIONS':htmlObj(`<button type="button" class="secondary" data-action="tv-apply-preset-id" data-key="${esc(p.id)}">Uygula</button> <button type="button" class="secondary" data-action="tv-delete-preset" data-key="${esc(p.id)}">Sil</button>`)}));
  const tableRows=Object.entries(byTable).map(([table,count])=>({'TABLE':textObj(table),'PRESETS':metricObj(count,'notice','Bu tablo için kayıtlı preset sayısı')}));
  const checkRows=safeRows(data.checks).map(c=>({'STATUS':badgeObj(c.status==='pass'?'good':c.status==='warn'?'warning':'error',c.status||'-'),'CODE':textObj(c.code||'-'),'SEVERITY':textObj(c.severity||'-'),'DETAIL':textObj(c.detail||'-')}));
  el.innerHTML=`<div class="note"><strong></strong> Named filter presets ve team view templates. Aktif arama, kolon görünürlüğü ve sıralama ayarları preset olarak kaydedilip JSON ile ekip içinde paylaşılabilir.</div>
    <div class="toolbar u-mt-12"><button type="button" class="pill active" data-action="table-presets-refresh">Yenile</button><button type="button" class="secondary" data-action="table-presets-export-json">Preset JSON indir</button><button type="button" class="secondary" data-action="table-presets-import-json">Preset JSON içe aktar</button><button type="button" class="secondary" data-action="table-presets-clear-all">Tüm presetleri sil</button><a class="pill" href="/api/table-presets/manifest">Manifest JSON</a><a class="pill" href="/api/table-presets/export?format=md">Markdown</a><a class="pill" href="/api/table-presets/export?format=csv">CSV</a></div>
    <div class="card-grid u-mt-14"><div class="card"><h3>Skor</h3><div class="value">${esc(data.score??'-')}</div><div class="mini">${esc(data.summary||'-')}</div></div><div class="card"><h3>Kayıtlı preset</h3><div class="value">${esc(presets.length)}</div><div class="mini">Tarayıcı localStorage</div></div><div class="card"><h3>Team template</h3><div class="value">${esc(presets.filter(p=>p.scope==='team').length)}</div><div class="mini">JSON ile paylaşılabilir</div></div><div class="card"><h3>Tablo kapsamı</h3><div class="value">${esc(Object.keys(byTable).length)}</div><div class="mini">Preset bağlı tablo sayısı</div></div><div class="card"><h3>Kontrol</h3><div class="value">${esc(counts.total||0)}</div><div class="mini">Pass ${esc(counts.pass||0)} · Fail ${esc(counts.fail||0)}</div></div></div>
    <div class="section"><div class="section-head"><h2>Kayıtlı presetler</h2><div class="mini">Named filter preset / team view template listesi</div></div>${presetRows.length?renderTable('table_presets_local',['PRESET','SCOPE','TABLE','SEARCH','HIDDEN','SORT','UPDATED','ACTIONS'],presetRows):'<div class="card"><div class="muted">Henüz preset yok. Herhangi bir tabloda “Preset kaydet” butonunu kullan.</div></div>'}</div>
    <div class="section"><div class="section-head"><h2>Tablo bazlı dağılım</h2></div>${tableRows.length?renderTable('table_presets_by_table',['TABLE','PRESETS'],tableRows):'<div class="card"><div class="muted">Preset dağılımı yok.</div></div>'}</div>
    <div class="section"><div class="section-head"><h2>Kontroller</h2></div>${renderTable('table_presets_checks',['STATUS','CODE','SEVERITY','DETAIL'],checkRows)}</div>`;
}
function renderRecovery(){
  const box=document.getElementById('recoveryContent'); if(!box) return;
  const st=state.recoveryStatus||{};
  const sm=st.safe_mode || state.diagnostics?.safe_mode || {};
  const diag=state.diagnostics||null;
  const crashRows=safeRows(state.crashes).map(c=>({
    'CRASH':htmlObj(`<strong>${esc(c.crash_id)}</strong><div class="mini mono">${esc(c.created_at||'-')}</div>`),
    'TYPE':textObj(c.error_type||'-'),
    'ERROR':textObj(c.error||'-'),
    'SIZE':textObj(byteSize(c.size_bytes||0)),
    'ACTIONS':htmlObj(`<button class="secondary" data-action="crash-select" data-key="${esc(c.crash_id)}">Aç</button> <button class="secondary" data-action="crash-export-md" data-key="${esc(c.crash_id)}">MD</button> <button class="secondary" data-action="crash-export-json" data-key="${esc(c.crash_id)}">JSON</button> <button class="danger" data-action="crash-delete" data-key="${esc(c.crash_id)}">Sil</button>`)
  }));
  const diagChecks=safeRows(diag?.checks).slice(0,120).map(c=>({'CHECK':c.name,'STATUS':recoveryBadge(!!c.ok),'DETAIL':textObj(c.error||c.path||'-')}));
  const modRows=safeRows(diag?.module_probes).map(m=>({'MODULE':m.name,'STATUS':recoveryBadge(!!m.ok),'VERSION/ERROR':textObj(m.version||m.error||'-')}));
  const currentCrash=state.currentCrash;
  const crashHtml=currentCrash?`<div class="section"><div class="section-head"><h2>Crash Detail</h2><div class="toolbar"><button class="secondary" data-action="crash-export-md" data-key="${esc(currentCrash.crash_id)}">MD indir</button><button class="secondary" data-action="crash-export-json" data-key="${esc(currentCrash.crash_id)}">JSON indir</button></div></div><div class="card"><div><strong>${esc(currentCrash.error_type||'-')}</strong> — ${esc(currentCrash.error||'-')}</div><div class="mini mono">${esc(currentCrash.created_at||'-')} · ${esc(currentCrash.crash_id||'-')}</div><pre class="mono pre-scroll-lg">${esc(String(currentCrash.traceback||'').slice(0,16000))}</pre></div></div>`:'';
  box.innerHTML=`<div class="section"><div class="section-head"><h2>Error Recovery / Crash Diagnostics / Safe Mode</h2><div class="toolbar"><button class="secondary" data-action="recovery-refresh">Yenile</button><button data-action="recovery-diagnostics">Diagnostics çalıştır</button><button class="secondary" data-action="recovery-support-bundle">Support ZIP indir</button></div></div><div class="note"><strong></strong> Uygulama hata verdiğinde crash raporu üretir; dependency, klasör yazılabilirliği, route registry ve log kuyruklarını kontrol eder. Safe Mode ağır modülleri kapatıp çekirdek crawler ile kurtarma denemesi yapar.</div></div>
  <div class="card-grid u-mt-14">
    <div class="card"><h3>Safe Mode</h3><div class="value">${sm.enabled?'Açık':'Kapalı'}</div><div class="mini">${esc(sm.reason||'-')}</div><div class="toolbar u-mt-10"><button data-action="safe-mode-on">Safe Mode aç</button><button class="secondary" data-action="safe-mode-off">Kapat</button><button class="secondary" data-action="safe-mode-reset">Sıfırla</button></div></div>
    <div class="card"><h3>Diagnostics</h3><div class="value">${diag?esc(diag.score):'-'}</div><div class="mini">${diag?esc(diag.verdict):'Henüz çalışmadı'} · Routes ${esc(diag?.routes_count||'-')}</div></div>
    <div class="card"><h3>Crash Reports</h3><div class="value">${esc(safeRows(state.crashes).length)}</div><div class="mini">Son kayıtlar listeleniyor</div><div class="toolbar u-mt-10"><button class="secondary" data-action="crashes-refresh">Yenile</button></div></div>
    <div class="card"><h3>Jobs</h3><div class="value">${esc(st.jobs?.active_jobs??'-')}</div><div class="mini">Memory jobs: ${esc(st.jobs?.total_jobs_in_memory??'-')}</div></div>
  </div>
  ${diag?`<div class="section"><div class="section-head"><h2>Module Probes</h2></div>${renderTable('recovery_modules',['MODULE','STATUS','VERSION/ERROR'],modRows)}</div><div class="section"><div class="section-head"><h2>System Checks</h2></div>${renderTable('recovery_checks',['CHECK','STATUS','DETAIL'],diagChecks)}</div>`:''}
  <div class="section"><div class="section-head"><h2>Crash Reports</h2></div>${crashRows.length?renderTable('recovery_crashes',['CRASH','TYPE','ERROR','SIZE','ACTIONS'],crashRows):'<div class="card"><div class="muted">Crash raporu yok.</div></div>'}</div>
  ${crashHtml}`;
}
function loadRecoveryStatus(silent=false){
  fetch('/api/recovery/status').then(r=>r.json()).then(d=>{state.recoveryStatus=d; state.crashes=d.crashes||state.crashes||[]; renderRecovery();}).catch(e=>{if(!silent) alert(e.message);});
}
function runRecoveryDiagnostics(){
  const box=document.getElementById('recoveryContent'); if(box) box.insertAdjacentHTML('afterbegin','<div class="note">Diagnostics çalışıyor...</div>');
  fetch('/api/recovery/diagnostics',{method:'POST'}).then(async r=>{const d=await r.json(); if(!r.ok) throw new Error(d.error||'Diagnostics çalıştırılamadı'); return d;})
    .then(d=>{state.diagnostics=d; loadRecoveryStatus(true); renderRecovery();})
    .catch(e=>alert(e.message));
}
function downloadSupportBundle(){
  fetch('/api/recovery/support-bundle',{method:'POST'}).then(async r=>{if(!r.ok){let t=await r.text(); throw new Error(t||'Support bundle oluşturulamadı');} return r.blob();})
    .then(blob=>downloadBlob(blob, `support_bundle_${Date.now()}.zip`)).catch(e=>alert(e.message));
}
function setSafeMode(enabled){
  const reason=enabled?'Kullanıcı Kurtarma Merkezinden güvenli modu açtı':'Kullanıcı Kurtarma Merkezinden güvenli modu kapattı';
  fetch('/api/recovery/safe-mode',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({enabled,reason})})
    .then(r=>r.json()).then(d=>{state.recoveryStatus=state.recoveryStatus||{}; state.recoveryStatus.safe_mode=d; renderRecovery(); alert(enabled?'Safe Mode açıldı.':'Safe Mode kapatıldı.');}).catch(e=>alert(e.message));
}
function resetSafeMode(){
  fetch('/api/recovery/safe-mode',{method:'DELETE'}).then(r=>r.json()).then(d=>{state.recoveryStatus=state.recoveryStatus||{}; state.recoveryStatus.safe_mode=d; renderRecovery();}).catch(e=>alert(e.message));
}
function loadCrashes(silent=false){
  fetch('/api/recovery/crashes').then(r=>r.json()).then(d=>{state.crashes=d.crashes||[]; renderRecovery();}).catch(e=>{if(!silent) console.warn(e);});
}
function selectCrash(crashId){
  fetch(`/api/recovery/crashes/${encodeURIComponent(crashId)}`).then(async r=>{const d=await r.json(); if(!r.ok) throw new Error(d.error||'Crash raporu açılamadı'); return d;})
    .then(d=>{state.currentCrash=d; showPage('recovery'); renderRecovery();}).catch(e=>alert(e.message));
}
function exportCrash(crashId, format){
  if(!crashId){alert('Önce crash raporu seç.'); return;}
  const url=`/api/recovery/crashes/${encodeURIComponent(crashId)}/export?format=${encodeURIComponent(format)}`;
  fetch(url).then(async r=>{if(!r.ok){let t=await r.text(); throw new Error(t||'Export hatası');} return r.blob();})
    .then(blob=>downloadBlob(blob, `${crashId}.${format==='md'?'md':'json'}`)).catch(e=>alert(e.message));
}
function deleteCrash(crashId){
  if(!crashId || !confirm('Crash raporu silinsin mi?')) return;
  fetch(`/api/recovery/crashes/${encodeURIComponent(crashId)}`,{method:'DELETE'}).then(r=>r.json()).then(d=>{if(d.ok===false) throw new Error(d.error||'Silinemedi'); state.currentCrash=null; loadCrashes();}).catch(e=>alert(e.message));
}

function getQaBadge(status){
  const map={pass:'good',warn:'warning',fail:'error',skip:'notice'};
  return badgeObj(map[status]||'notice', String(status||'-').toUpperCase(), String(status||'-').toUpperCase());
}
function renderQA(){
  const box=document.getElementById('qaContent'); if(!box) return;
  const latest=state.currentQaRun || (state.qaRuns && state.qaRuns.length ? state.qaRuns[0] : null);
  const rows=safeRows(state.qaRuns).map(r=>({
    RUN:r.run_id, DATE:r.generated_at, SCORE:r.score, VERDICT:{status:r.verdict==='pass'?'good':(r.verdict==='warn'?'warning':'bad'),label:r.verdict||'-'},
    PASS:r.passed, WARN:r.warnings, FAIL:r.failed, ACTIONS:`<button class="secondary" data-action="qa-select" data-key="${esc(r.run_id)}">Aç</button> <button class="secondary" data-action="qa-export-md" data-key="${esc(r.run_id)}">MD</button> <button class="secondary" data-action="qa-export-csv" data-key="${esc(r.run_id)}">CSV</button>`
  }));
  let html=`<div class="section"><div class="section-head"><h2>QA Test Harness / Regression Pack</h2><div class="toolbar"><button data-action="qa-run">QA çalıştır</button><button class="secondary" data-action="qa-refresh">Yenile</button></div></div>
  <div class="note"><strong></strong> Python syntax, modül import, Flask route registry, frontend marker, requirements/env/.gitignore ve runtime klasör yazılabilirlik kontrollerini çalıştırır. Bu testler canlı site taraması yapmaz; uygulama paketinin bozulup bozulmadığını kontrol eder.</div></div>`;
  if(latest && latest.checks){
    const sum=latest.summary||{};
    html+=`<div class="card-grid u-mt-14"><div class="card"><h3>QA Skoru</h3><div class="value">${esc(sum.score??'-')}</div><div class="mini">${renderRich(getQaBadge(sum.verdict))}</div></div><div class="card"><h3>Kontrol</h3><div class="value">${esc(sum.total??'-')}</div><div class="mini">Pass ${esc(sum.passed||0)} · Warn ${esc(sum.warnings||0)} · Fail ${esc(sum.failed||0)}</div></div><div class="card"><h3>Süre</h3><div class="value">${esc(latest.duration_ms||0)} ms</div><div class="mini">${esc(latest.generated_at||'-')}</div></div><div class="card"><h3>Export</h3><div class="toolbar"><button class="secondary" data-action="qa-export-md" data-key="${esc(latest.run_id)}">MD</button><button class="secondary" data-action="qa-export-csv" data-key="${esc(latest.run_id)}">CSV</button><button class="secondary" data-action="qa-export-json" data-key="${esc(latest.run_id)}">JSON</button></div></div></div>`;
    const checkRows=safeRows(latest.checks).map(c=>({STATUS:getQaBadge(c.status), CODE:c.code, TITLE:c.title, SEVERITY:c.severity, DURATION:(c.duration_ms||0)+' ms', DETAIL:c.detail||'-'}));
    html+=`<div class="section"><div class="section-head"><h2>Son QA Detayı</h2></div>${renderTable('qa_checks',['STATUS','CODE','TITLE','SEVERITY','DURATION','DETAIL'],checkRows)}</div>`;
  }
  html+=`<div class="section"><div class="section-head"><h2>QA Runs</h2></div>${rows.length?renderTable('qa_runs',['RUN','DATE','SCORE','VERDICT','PASS','WARN','FAIL','ACTIONS'],rows):'<div class="card"><div class="muted">Henüz QA run yok.</div></div>'}</div>`;
  box.innerHTML=html;
}
function loadQaRuns(silent=false){
  fetch('/api/qa/runs').then(r=>r.json()).then(d=>{state.qaRuns=d.runs||[]; renderQA();}).catch(e=>{if(!silent) console.warn(e);});
}
function runQaSuite(){
  const box=document.getElementById('qaContent'); if(box) box.innerHTML='<div class="hero-empty">QA testleri çalışıyor...</div>';
  fetch('/api/qa/run',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({include_imports:true})})
    .then(async r=>{const d=await r.json(); if(!r.ok) throw new Error(d.error||'QA çalıştırılamadı'); return d;})
    .then(d=>{state.currentQaRun=d; loadQaRuns(true); renderQA();})
    .catch(e=>{alert(e.message); loadQaRuns(true);});
}
function selectQaRun(runId){
  fetch(`/api/qa/runs/${encodeURIComponent(runId)}`).then(async r=>{const d=await r.json(); if(!r.ok) throw new Error(d.error||'QA run açılamadı'); return d;})
    .then(d=>{state.currentQaRun=d; showPage('qa'); renderQA();})
    .catch(e=>alert(e.message));
}
function exportQaRun(runId, format){
  if(!runId){alert('Önce QA run seç.'); return;}
  const url=`/api/qa/runs/${encodeURIComponent(runId)}/export?format=${encodeURIComponent(format)}`;
  if(format==='json'){window.open(url,'_blank'); return;}
  fetch(url).then(async r=>{if(!r.ok){let t=await r.text(); throw new Error(t||'Export hatası');} return r.blob();})
    .then(blob=>downloadBlob(blob, `${runId}.${format==='csv'?'csv':'md'}`))
    .catch(e=>alert(e.message));
}


function boolChecked(id, fallback=false){ const el=document.getElementById(id); return el?!!el.checked:fallback; }
function renderLocalSettings(){
  const box=document.getElementById('localContent'); if(!box) return;
  const st=state.localSettings||{};
  const audit=st.audit_defaults||{};
  const backup=(st.backup||{});
  const rows=safeRows(state.backups).map(b=>({
    'BACKUP':htmlObj(`<strong>${esc(b.filename)}</strong><div class="mini mono">${esc(b.created_at||'-')}</div><div class="mini">${esc(b.label||'-')}</div>`),
    'SIZE':textObj(byteSize(b.size_bytes||0)),
    'FILES':textObj(b.file_count??'-'),
    'SCOPE':textObj(safeRows(b.include_keys).join(', ')||'-'),
    'ACTIONS':htmlObj(`<button class="secondary" data-action="backup-inspect" data-key="${esc(b.filename)}">İncele</button> <a class="secondary" href="/api/backups/${encodeURIComponent(b.filename)}">İndir</a> <button class="secondary" data-action="backup-restore-dry" data-key="${esc(b.filename)}">Dry run</button> <button class="danger" data-action="backup-restore" data-key="${esc(b.filename)}">Geri yükle</button>`)
  }));
  const inspect=state.backupInspect||null;
  const inspectHtml=inspect?`<div class="section"><div class="section-head"><h2>Backup Inspect</h2></div><div class="card"><div><strong>${esc(inspect.filename||'-')}</strong></div><div class="mini">Entries: ${esc(inspect.entries_count||0)} · Secret-like: ${esc(safeRows(inspect.secret_like_entries).length)}</div><pre class="mono pre-scroll-md">${esc(JSON.stringify(inspect.manifest||{},null,2))}\n\n${esc(safeRows(inspect.entries_preview).slice(0,80).join('\n'))}</pre></div></div>`:'';
  box.innerHTML=`<div class="section"><div class="section-head"><h2>Local Settings / Backup & Restore</h2><div class="toolbar"><button class="secondary" data-action="local-refresh">Yenile</button><button data-action="local-save">Ayarları kaydet</button><button class="secondary" data-action="local-reset">Varsayılana dön</button></div></div>
  <div class="note"><strong></strong> Yerel UI/audit/export ayarlarını kaydeder; proje, batch, report pack ve yerel ayarları ZIP olarak yedekler. Secret/token/API key benzeri dosyalar varsayılan olarak yedeğe alınmaz ve geri yüklenmez.</div></div>
  <div class="card-grid u-mt-14">
    <div class="card"><h3>Audit Defaults</h3><label>Maksimum sayfa</label><input id="localMaxPages" type="number" min="1" value="${esc(audit.max_pages||100)}"><label>Crawl mode</label><select id="localCrawlMode"><option value="hybrid">hybrid</option><option value="links">links</option><option value="sitemap">sitemap</option></select><label>Render mode</label><select id="localRenderMode"><option value="off">off</option><option value="compare">compare</option><option value="discover">discover</option></select></div>
    <div class="card"><h3>UI / Export</h3><label>Yoğunluk</label><select id="localDensity"><option value="comfortable">comfortable</option><option value="compact">compact</option></select><label>Varsayılan export</label><select id="localExportFormat"><option value="html">html</option><option value="pdf">pdf</option><option value="md">md</option><option value="zip">zip</option></select><label><input id="localSaveRecent" type="checkbox" ${st.privacy?.save_recent_urls!==false?'checked':''}> Recent URL/history kaydet</label></div>
    <div class="card"><h3>Backup Scope</h3><label><input id="backupProjects" type="checkbox" ${backup.include_projects!==false?'checked':''}> Projects</label><label><input id="backupBatches" type="checkbox" ${backup.include_batches!==false?'checked':''}> Toplu işler</label><label><input id="backupReports" type="checkbox" ${backup.include_report_packs!==false?'checked':''}> Report packs</label><label><input id="backupLocal" type="checkbox" ${backup.include_local_settings!==false?'checked':''}> Local settings</label><label><input id="backupExports" type="checkbox" ${backup.include_exports===true?'checked':''}> Exports/history</label><label><input id="backupSecrets" type="checkbox" ${backup.include_secret_tokens===true?'checked':''}> Secret/token dosyalarını da dahil et</label><div class="mini warning">Secret seçeneği yalnızca bilinçli arşiv için kullanılmalı.</div></div>
    <div class="card"><h3>Backup Actions</h3><label>Yedek etiketi</label><input id="backupLabel" value="manual"><div class="toolbar u-mt-10"><button class="secondary" data-action="backup-plan">Planı göster</button><button data-action="backup-create">ZIP yedek oluştur</button><button class="secondary" data-action="backup-refresh">Yedekleri yenile</button></div><div id="backupPlanBox" class="mini mono u-mt-10"></div></div>
  </div>
  <div class="section"><div class="section-head"><h2>Yedekler</h2><div class="toolbar"><button class="secondary" data-action="backup-refresh">Yenile</button></div></div>${rows.length?renderTable('backups',['BACKUP','SIZE','FILES','SCOPE','ACTIONS'],rows):'<div class="card"><div class="muted">Henüz yedek yok.</div></div>'}</div>${inspectHtml}`;
  const cm=document.getElementById('localCrawlMode'); if(cm) cm.value=audit.crawl_mode||'hybrid';
  const rm=document.getElementById('localRenderMode'); if(rm) rm.value=audit.render_mode||'off';
  const den=document.getElementById('localDensity'); if(den) den.value=st.ui?.density||'comfortable';
  const ex=document.getElementById('localExportFormat'); if(ex) ex.value=st.exports?.default_report_format||'html';
}
function collectLocalSettings(){
  return {
    ui:{density:document.getElementById('localDensity')?.value||'comfortable', theme:'system', default_page:'dashboard', language:'tr'},
    audit_defaults:{max_pages:parseInt(document.getElementById('localMaxPages')?.value||'100',10), crawl_mode:document.getElementById('localCrawlMode')?.value||'hybrid', crawl_delay_ms:350, render_mode:document.getElementById('localRenderMode')?.value||'off', a11y_mode:'static', security_privacy_mode:'full', authority_serp_mode:'off'},
    exports:{default_report_format:document.getElementById('localExportFormat')?.value||'html', include_markdown:true, include_csv:true, include_json:true},
    privacy:{save_recent_urls:boolChecked('localSaveRecent',true), save_job_history:true, allow_secret_backup:boolChecked('backupSecrets',false)},
    backup:getBackupOptions()
  };
}
function getBackupOptions(){return {include_projects:boolChecked('backupProjects',true), include_batches:boolChecked('backupBatches',true), include_report_packs:boolChecked('backupReports',true), include_local_settings:boolChecked('backupLocal',true), include_exports:boolChecked('backupExports',false), include_secret_tokens:boolChecked('backupSecrets',false), keep_latest:25};}
function loadLocalSettings(){fetch('/api/local-settings').then(r=>r.json()).then(d=>{state.localSettings=d; renderLocalSettings();}).catch(e=>console.warn(e));}
function saveLocalSettings(){fetch('/api/local-settings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(collectLocalSettings())}).then(r=>r.json()).then(d=>{state.localSettings=d; renderLocalSettings(); alert('Yerel ayarlar kaydedildi.');}).catch(e=>alert(e.message));}
function resetLocalSettings(){if(!confirm('Yerel ayarlar varsayılana döndürülsün mü?')) return; fetch('/api/local-settings/reset',{method:'POST'}).then(r=>r.json()).then(d=>{state.localSettings=d; renderLocalSettings();}).catch(e=>alert(e.message));}
function loadBackups(){fetch('/api/backups').then(r=>r.json()).then(d=>{state.backups=d.backups||[]; renderLocalSettings();}).catch(e=>console.warn(e));}
function showBackupPlan(){const q=new URLSearchParams(getBackupOptions()).toString(); fetch('/api/backups/plan?'+q).then(r=>r.json()).then(d=>{const box=document.getElementById('backupPlanBox'); if(box) box.textContent=`Dosya: ${d.file_count||0} · Secret atlanan: ${d.skipped_secret_count||0}\n${safeRows(d.include_keys).join(', ')}`;}).catch(e=>alert(e.message));}
function createBackup(){const payload={label:document.getElementById('backupLabel')?.value||'manual',options:getBackupOptions()}; fetch('/api/backups/create',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}).then(async r=>{const d=await r.json(); if(!r.ok) throw new Error(d.error||'Yedek oluşturulamadı'); return d;}).then(d=>{loadBackups(); alert('Yedek oluşturuldu: '+d.filename);}).catch(e=>alert(e.message));}
function inspectBackup(filename){fetch(`/api/backups/${encodeURIComponent(filename)}/inspect`).then(async r=>{const d=await r.json(); if(!r.ok) throw new Error(d.error||'Yedek incelenemedi'); return d;}).then(d=>{state.backupInspect=d; showPage('local'); renderLocalSettings();}).catch(e=>alert(e.message));}
function restoreBackup(filename,dryRun=false){const msg=dryRun?'Bu yedek için dry-run çalıştırılsın mı?':'Bu yedek geri yüklenecek. Mevcut aynı dosyaların üzerine yazılabilir. Devam edilsin mi?'; if(!confirm(msg)) return; fetch('/api/backups/restore',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({filename,options:{dry_run:dryRun,allow_secret_restore:boolChecked('backupSecrets',false)}})}).then(async r=>{const d=await r.json(); if(!r.ok) throw new Error(d.error||'Restore hatası'); return d;}).then(d=>{alert((dryRun?'Dry run':'Restore')+` tamam: ${d.restored_count} dosya, ${d.skipped_count} atlandı.`); loadLocalSettings(); loadBackups();}).catch(e=>alert(e.message));}




// HOTFIX: Core buttons must work even if a non-critical dashboard/init renderer throws.
function reportFrontendInitError(stage, error){
  const msg = `${stage}: ${error && error.message ? error.message : error}`;
  console.error('[SEO Audit Suite init]', msg, error);
  try{
    const el = document.getElementById('dashboardContent');
    if(el && !document.getElementById('frontendInitWarning')){
      el.insertAdjacentHTML('afterbegin', `<div id="frontendInitWarning" class="callout"><strong>Arayüz başlatma uyarısı</strong><div class="mini">${esc(msg)}. Denetle butonu yine de çalışacak şekilde hotfix uygulanmıştır. Ayrıntı için tarayıcı Console ekranına bakın.</div></div>`);
    }
  }catch(_e){}
}
function safeInitStep(name, fn){
  try{ return typeof fn === 'function' ? fn() : null; }
  catch(error){ reportFrontendInitError(name, error); return null; }
}
function bindCoreActionButtons(){
  const start = document.getElementById('startBtn');
  const exportBtn = document.getElementById('exportBtn');
  const stop = document.getElementById('stopBtn');
  if(start && !start.dataset.coreBound){
    start.dataset.coreBound = '1';
    start.addEventListener('click', function(ev){ ev.preventDefault(); safeInitStep('startAudit', startAudit); });
  }
  if(exportBtn && !exportBtn.dataset.coreBound){
    exportBtn.dataset.coreBound = '1';
    exportBtn.addEventListener('click', function(ev){ ev.preventDefault(); safeInitStep('exportResult', exportResult); });
  }
  if(stop && !stop.dataset.coreBound){
    stop.dataset.coreBound = '1';
    stop.addEventListener('click', function(ev){ ev.preventDefault(); safeInitStep('stopAudit', stopAudit); });
  }
}
document.addEventListener('DOMContentLoaded', bindCoreActionButtons);
window.addEventListener('error', function(ev){ reportFrontendInitError('window.error', ev.error || ev.message); });
window.addEventListener('unhandledrejection', function(ev){ reportFrontendInitError('unhandledrejection', ev.reason || 'Promise rejection'); });

document.addEventListener('DOMContentLoaded', function(){
  loadTableViewState();
  loadTablePresetState();
  loadTeamPresetLibraryState();
  renderAll();
  ensureControlRegistry().then(()=>renderAll());
  ensureRouteModule(state.currentPage);
  loadProjects();
  loadBatches();
  loadReportPacks();
  loadQaRuns();
  loadLocalSettings();
  loadBackups();
  loadRecoveryStatus(true);
  loadCrashes(true);
  loadHelpControls();
  bindCoreActionButtons();
  document.getElementById('projectSelect')?.addEventListener('change', function(ev){selectProject(ev.target.value);});
  document.getElementById('profileSelect')?.addEventListener('change', function(ev){state.currentProfileId=ev.target.value; renderProjects();});
  document.querySelector('.main-tabs')?.addEventListener('click', function(ev){
    const tab = ev.target.closest('[data-page]');
    if(tab) showPage(tab.dataset.page);
  });
  document.getElementById('sidebarToggle')?.addEventListener('click', ()=>document.body.classList.toggle('sidebar-open'));
  document.addEventListener('click', ev=>{ const t=document.querySelector('.nav-tools[open]'); if(t && !t.contains(ev.target)) t.removeAttribute('open'); });
  document.getElementById('focusAuditBtn')?.addEventListener('click', ()=>{
    document.body.classList.add('launch-open');
    document.getElementById('auditLaunch')?.scrollIntoView({behavior:'smooth',block:'start'});
    setTimeout(()=>document.getElementById('urlInput')?.focus(),250);
  });
  document.getElementById('scopeMode')?.addEventListener('change', function(){
    const scope=document.getElementById('scopeValue');
    if(!scope) return;
    const mode=this.value;
    scope.disabled=(mode==='all');
    scope.placeholder=mode==='single'?'Tam URL veya /sayfa-yolu':mode==='subfolder'?'/blog':mode==='contains'?'URL içinde aranacak ifade':mode==='regex'?'Regex deseni':'Kapsam gerekmiyor';
    if(mode==='all') scope.value='';
    if(mode==='single') document.getElementById('maxPages').value='1';
  });
  try{ const ts=JSON.parse(localStorage.getItem('seoAuditTableSort')||'{}'); if(ts && typeof ts==='object') state.tableSort=Object.assign({}, ts, state.tableSort||{}); }catch(e){}
  const tvRerender=(tableKey, opts={})=>{
    const y=window.scrollY; renderAll();
    const sel=`.table-view-toolbar[data-table-key="${CSS.escape(tableKey)}"]`;
    if(opts.focusSearch){ const inp=document.querySelector(`${sel} [data-action="tv-search"]`); if(inp){ inp.focus({preventScroll:true}); const v=inp.value; inp.setSelectionRange(v.length,v.length); } }
    if(opts.openColumns){ const d=document.querySelector(`${sel} details.table-view-menu`); if(d) d.open=true; }
    window.scrollTo(0,y);
  };
  document.body.addEventListener('change', function(ev){
    const el=ev.target; if(!el || !el.dataset) return;
    if(el.dataset.action==='tv-sort'){ const tk=tableViewKey(el.dataset.tableKey||''); const cur=state.tableSort[tk]||{}; if(el.value){ const def=/^(WORDS|COUNT|ADET|TOTAL|AFFECTED|TTFB|MS|SCORE|SKOR|CLICKS|IMPRESSIONS|HITS|DEPTH|INLINKS|SIZE|ISSUES)$/i.test(el.value)?'desc':'asc'; state.tableSort[tk]={column:el.value, dir:cur.column===el.value?(cur.dir||def):def}; } else delete state.tableSort[tk]; persistTableViewState(); tvRerender(el.dataset.tableKey||tk); }
    else if(el.dataset.action==='tv-col-toggle'){ const tk=tableViewKey(el.dataset.tableKey||''); const col=el.dataset.column; const hidden=new Set(safeRows(state.tableHiddenColumns[tk])); if(el.checked) hidden.delete(col); else hidden.add(col); state.tableHiddenColumns[tk]=[...hidden]; persistTableViewState(); tvRerender(el.dataset.tableKey||tk, {openColumns:true}); }
  });
  let tvSearchTimer=null;
  document.body.addEventListener('input', function(ev){
    const el=ev.target; if(!el || !el.dataset || el.dataset.action!=='tv-search') return;
    const tk=tableViewKey(el.dataset.tableKey||''); state.tableSearch[tk]=el.value;
    clearTimeout(tvSearchTimer); tvSearchTimer=setTimeout(()=>{ persistTableViewState(); tvRerender(el.dataset.tableKey||tk, {focusSearch:true}); }, 250);
  });
  document.body.addEventListener('click', function(ev){
    const actionEl = ev.target.closest('[data-action]');
    if(!actionEl) return;
    const action = actionEl.dataset.action;
    const key = actionEl.dataset.key || '';
    if(action==='project-subtab') setProjectTab(key);
    else if(action==='recent-open') openPersistedReport(actionEl.dataset.job||'');
    else if(action==='batch-subtab') setBatchTab(key);
    else if(action==='pack-subtab') setPackTab(key);
    else if(action==='charts-subtab') setChartsTab(key);
    else if(action==='findings-subtab') setFindingsTab(key);
    else if(action==='report-subtab') setReportTab(key);
    else if(action==='audit-subtab') setAuditTab(key);
    else if(action==='seo-subtab') setSeoTab(key);
    else if(action==='ps-subtab') setPsTab(key);
    else if(action==='settings-subtab') setSettingsTab(key);
    else if(action==='test-integration') testIntegration(key);
    else if(action==='google-oauth-start') googleOauthStart();
    else if(action==='google-oauth-refresh') googleOauthRefresh();
    else if(action==='google-oauth-exchange') googleOauthExchange();
    else if(action==='google-oauth-status-refresh') loadGoogleTokenStatus(true);
    else if(action==='project-refresh') loadProjects(true);
    else if(action==='project-save') saveCurrentProject(false);
    else if(action==='project-update') saveCurrentProject(true);
    else if(action==='project-delete') deleteCurrentProject();
    else if(action==='project-apply') applyCurrentProjectProfile();
    else if(action==='project-save-profile') saveCurrentProfile();
    else if(action==='project-delete-profile') deleteCurrentProfile();
    else if(action==='batch-create') createBatchFromTextarea();
    else if(action==='batch-refresh') loadBatches(true);
    else if(action==='batch-select') selectBatch(key);
    else if(action==='batch-start') startBatch(key);
    else if(action==='batch-stop') stopBatch(key);
    else if(action==='batch-delete') deleteBatch(key);
    else if(action==='pack-refresh') loadReportPacks(true);
    else if(action==='pack-create-current') createPackFromCurrentJob();
    else if(action==='pack-create-batch') createPackFromBatch();
    else if(action==='pack-create-joblist') createPackFromJobList();
    else if(action==='pack-select') selectPack(key);
    else if(action==='pack-delete') deletePack(key);
    else if(action==='pack-theme-tab') setPackTab('theme');
    else if(action==='pack-white-preview') previewWhiteLabelPack(key || state.currentPackId);
    else if(action==='pack-white-html') exportWhiteLabelPack(key || state.currentPackId, 'html');
    else if(action==='pack-white-pdf') exportWhiteLabelPack(key || state.currentPackId, 'pdf');
    else if(action==='pack-white-zip') exportWhiteLabelPack(key || state.currentPackId, 'zip');
    else if(action==='desktop-refresh') loadDesktopStatus(false);
    else if(action==='desktop-probe') loadDesktopStatus(true);
    else if(action==='desktop-packages-refresh') loadDesktopPackages();
    else if(action==='desktop-build') buildDesktopPackage();
    else if(action==='exe-refresh') loadExeStatus(false);
    else if(action==='exe-probe') loadExeStatus(true);
    else if(action==='exe-packages-refresh') loadExePackages();
    else if(action==='exe-prepare') buildExePackage(false, document.getElementById('exeMode')?.value||'onedir');
    else if(action==='exe-build-onedir') buildExePackage(true, 'onedir');
    else if(action==='exe-build-custom') buildExePackage(true, document.getElementById('exeMode')?.value||'onedir');
    else if(action==='exe-clean') cleanExeBuild();
    else if(action==='shell-refresh') loadShellStatus(false);
    else if(action==='shell-probe') loadShellStatus(true);
    else if(action==='shell-packages-refresh') loadShellPackages();
    else if(action==='shell-build') buildShellPackage();
    else if(action==='local-refresh') loadLocalSettings();
    else if(action==='local-save') saveLocalSettings();
    else if(action==='local-reset') resetLocalSettings();
    else if(action==='backup-plan') showBackupPlan();
    else if(action==='backup-refresh') loadBackups();
    else if(action==='backup-create') createBackup();
    else if(action==='backup-inspect') inspectBackup(key);
    else if(action==='backup-restore-dry') restoreBackup(key,true);
    else if(action==='backup-restore') restoreBackup(key,false);
    else if(action==='production-refresh') loadProductionSecurity(false);
    else if(action==='production-checklist') loadProductionSecurity(false);
    else if(action==='production-token-save') saveProductionToken();
    else if(action==='production-token-clear') clearProductionToken();
    else if(action==='assets-refresh') loadAssetSplitStatus(false);
    else if(action==='offline-refresh') loadOfflineAssetsStatus(false);
    else if(action==='ui-budget-refresh') loadUiPerformanceBudget(false);
    else if(action==='lazy-modules-refresh') loadLazyModuleStatus(false);
    else if(action==='ui-state-refresh') loadUiStateStatus(false);
    else if(action==='table-views-refresh') loadTableViewsStatus(false);
    else if(action==='table-export-refresh') loadTableExportStatus(false);
    else if(action==='table-presets-refresh') loadTablePresetsStatus(false);
    else if(action==='table-presets-export-json') exportTablePresets();
    else if(action==='table-presets-import-json') importTablePresets();
    else if(action==='table-presets-clear-all') clearAllTablePresets();
    else if(action==='team-preset-library-refresh') loadTeamPresetLibraryStatus(false);
    else if(action==='team-preset-library-save-current') saveTeamPresetLibraryFromCurrent();
    else if(action==='team-preset-library-export-json') exportTeamPresetLibrary();
    else if(action==='team-preset-library-import-json') importTeamPresetLibrary();
    else if(action==='team-preset-library-clear-all') clearTeamPresetLibrary();
    else if(action==='team-preset-library-apply') applyTeamPresetLibrary(key);
    else if(action==='team-preset-library-delete') deleteTeamPresetLibrary(key);
    else if(action==='tv-export-csv') exportVisibleTable(actionEl.dataset.tableKey||key, 'csv');
    else if(action==='tv-export-json') exportVisibleTable(actionEl.dataset.tableKey||key, 'json');
    else if(action==='tv-export-md') exportVisibleTable(actionEl.dataset.tableKey||key, 'md');
    else if(action==='tv-sort-dir') { const tk=tableViewKey(actionEl.dataset.tableKey||key); const cur=state.tableSort[tk]||{}; if(cur.column){state.tableSort[tk]={column:cur.column,dir:cur.dir==='desc'?'asc':'desc'}; renderAll();} }
    else if(action==='tv-save-preset') saveTablePreset(actionEl.dataset.tableKey||key);
    else if(action==='tv-apply-preset') applyFirstPresetForTable(actionEl.dataset.tableKey||key);
    else if(action==='tv-apply-preset-id') applyTablePreset(key);
    else if(action==='tv-delete-preset') deleteTablePreset(key);
    else if(action==='tv-save-view') saveTableView(actionEl.dataset.tableKey||key);
    else if(action==='tv-apply-view') applySavedTableView(actionEl.dataset.tableKey||key);
    else if(action==='tv-reset-view') resetTableView(actionEl.dataset.tableKey||key);
    else if(action==='tv-clear-search') { const tk=tableViewKey(actionEl.dataset.tableKey||key); delete state.tableSearch[tk]; persistTableViewState(); renderAll(); }
    else if(action==='tv-delete-saved') { const tk=tableViewKey(actionEl.dataset.tableKey||key); delete state.tableSavedViews[tk]; persistTableViewState(); renderAll(); }
    else if(action==='tv-clear-all') { if(confirm('Tüm tablo arama, kolon ve saved view state temizlensin mi?')){state.tableSearch={};state.tableHiddenColumns={};state.tableSavedViews={};state.tableSort={};persistTableViewState();renderAll();} }
    else if(action==='vt-more') setVirtualTableWindow(key,'more');
    else if(action==='vt-all') setVirtualTableWindow(key,'all');
    else if(action==='vt-reset') setVirtualTableWindow(key,'reset');
    else if(action==='recovery-refresh') loadRecoveryStatus(false);
    else if(action==='recovery-diagnostics') runRecoveryDiagnostics();
    else if(action==='recovery-support-bundle') downloadSupportBundle();
    else if(action==='safe-mode-on') setSafeMode(true);
    else if(action==='safe-mode-off') setSafeMode(false);
    else if(action==='safe-mode-reset') resetSafeMode();
    else if(action==='crashes-refresh') loadCrashes(false);
    else if(action==='crash-select') selectCrash(key);
    else if(action==='crash-export-md') exportCrash(key || state.currentCrash?.crash_id, 'md');
    else if(action==='crash-export-json') exportCrash(key || state.currentCrash?.crash_id, 'json');
    else if(action==='crash-delete') deleteCrash(key);
    else if(action==='qa-run') runQaSuite();
    else if(action==='qa-refresh') loadQaRuns(true);
    else if(action==='qa-select') selectQaRun(key);
    else if(action==='qa-export-md') exportQaRun(key || state.currentQaRun?.run_id, 'md');
    else if(action==='qa-export-csv') exportQaRun(key || state.currentQaRun?.run_id, 'csv');
    else if(action==='qa-export-json') exportQaRun(key || state.currentQaRun?.run_id, 'json');
    else if(action==='indexnow-key') generateIndexNowKey();
    else if(action==='indexnow-refresh') loadIndexNowStatus(true);
    else if(action==='indexnow-submit') submitIndexNow();
    else if(action==='report-filter') setReportFilter(key);
    else if(action==='select-issue') selectIssue(parseInt(actionEl.dataset.index||'0',10));
  });
});
function pollStatus(jobId){
  const tick = ()=>fetch(`/api/status/${jobId}`).then(r=>r.json()).then(d=>{
    if(d.error) throw new Error(d.error);
    const progress=Math.max(0,Math.min(100,Number(d.progress||0)));
    const bar=document.getElementById('progressBar'); if(bar) bar.style.width=progress+'%';
    const percent=document.getElementById('crawlPercent'); if(percent) percent.textContent=progress+'%';
    const st=d.crawl_stats||{};
    const liveTitle=document.getElementById('crawlLiveTitle'); if(liveTitle) liveTitle.textContent=d.status==='running'?'Site taranıyor':d.status==='done'?'Tarama tamamlandı':'Tarama hazırlanıyor';
    const liveStatus=document.getElementById('crawlLiveStatus'); if(liveStatus) liveStatus.textContent=`${st.mode||'crawl'} modu · ${st.processed||0} URL işlendi`;
    const processed=document.getElementById('crawlProcessed'); if(processed) processed.textContent=st.processed||0;
    const discovered=document.getElementById('crawlDiscovered'); if(discovered) discovered.textContent=st.discovered||0;
    const queue=document.getElementById('crawlQueue'); if(queue) queue.textContent=st.queue_peak||0;
    const errors=document.getElementById('crawlErrors'); if(errors) errors.textContent=st.fetch_errors||0;
    const recent=document.getElementById('crawlRecentUrls');
    if(recent){
      const urls=Array.isArray(st.recent_urls)?st.recent_urls.slice(-5).reverse():[];
      recent.innerHTML=urls.length?urls.map((url,index)=>`<li><span>${index+1}</span><code title="${esc(url)}">${esc(url)}</code></li>`).join(''):'<li>Henüz URL taranmadı.</li>';
    }
    const log=document.getElementById('logBox');
    if(log){
      const statLine=`<div><strong>Durum:</strong> ${esc(d.status||'-')} · <strong>Mod:</strong> ${esc(st.mode||'-')} · <strong>İşlenen:</strong> ${esc(st.processed||0)} · <strong>Keşfedilen:</strong> ${esc(st.discovered||0)} · <strong>Kuyruk tepe:</strong> ${esc(st.queue_peak||0)} · <strong>Hata:</strong> ${esc(st.fetch_errors||0)} · <strong>Robots:</strong> ${esc(st.skipped_robots||0)}</div>`;
      log.innerHTML=statLine+logRows(d.logs).map(x=>`<div>${esc(x)}</div>`).join('');
    }
    if(d.status==='done' && d.data){state.data=d.data; document.getElementById('startBtn').disabled=false; document.getElementById('stopBtn').style.display='none'; document.getElementById('exportBtn').style.display=''; renderAll(); return;}
    if(d.status==='stopped'){document.getElementById('startBtn').disabled=false; document.getElementById('stopBtn').style.display='none'; return;}
    if(d.status==='error'){document.getElementById('startBtn').disabled=false; document.getElementById('stopBtn').style.display='none'; alert(d.error||'Hata'); return;}
    setTimeout(tick, 1400);
  }).catch(e=>{document.getElementById('startBtn').disabled=false; alert(e.message);});
  tick();
}
function loadIndexNowStatus(force=false){
  if(state.indexNowLoading) return;
  if(state.indexNowStatus && !force){renderIndexNow(); return;}
  state.indexNowLoading=true;
  fetch('/api/indexnow/status').then(async r=>{const d=await r.json(); if(!r.ok) throw new Error(d.error||'IndexNow durumu alınamadı'); return d;})
    .then(d=>{state.indexNowStatus=d; renderIndexNow();})
    .catch(e=>{const el=document.getElementById('indexNowContent'); if(el) el.innerHTML=`<div class="callout"><strong>IndexNow durumu alınamadı:</strong> ${esc(e.message)}</div>`;})
    .finally(()=>{state.indexNowLoading=false;});
}
function generateIndexNowKey(){
  const replace=Boolean(state.indexNowStatus?.configured) && confirm('Mevcut IndexNow anahtarı değiştirilsin mi? Eski anahtar dosyası artık geçersiz olabilir.');
  fetch('/api/indexnow/key',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({replace})})
    .then(async r=>{const d=await r.json(); if(!r.ok) throw new Error(d.error||'Anahtar üretilemedi'); return d;})
    .then(()=>loadIndexNowStatus(true)).catch(e=>alert(e.message));
}
function submitIndexNow(){
  const host=(document.getElementById('indexNowHost')?.value||'').trim();
  const key=(document.getElementById('indexNowKey')?.value||'').trim();
  const keyLocation=(document.getElementById('indexNowKeyLocation')?.value||'').trim();
  const urls=(document.getElementById('indexNowUrls')?.value||'').split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
  if(!confirm(`${urls.length} URL IndexNow'a bildirilsin mi? Bu işlem isteğe bağlı bir dış ağ çağrısı yapar.`)) return;
  const button=document.querySelector('[data-action="indexnow-submit"]'); if(button) button.disabled=true;
  fetch('/api/indexnow/submit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({host,key,keyLocation,urls})})
    .then(async r=>{const d=await r.json(); if(!r.ok) throw new Error(d.error||'Bildirim kabul edilmedi'); return d;})
    .then(d=>{alert(d.message||'URL bildirimi gönderildi.'); loadIndexNowStatus(true);})
    .catch(e=>alert(e.message)).finally(()=>{if(button) button.disabled=false;});
}
function renderIndexNow(){
  const el=document.getElementById('indexNowContent'); if(!el) return;
  const d=state.indexNowStatus;
  if(!d){el.innerHTML='<div class="loader"><div class="spin"></div><div>IndexNow durumu yükleniyor…</div></div>'; return;}
  const history=safeRows(d.history).map(row=>({
    'TARİH':textObj(row.submitted_at||'-'),
    'HOST':textObj(row.host||'-'),
    'URL':row.url_count||0,
    'HTTP':badgeObj(row.status==='submitted'?'good':'warning',row.http_status||row.status||'-',row.message||''),
    'SONUÇ':textObj(row.status==='submitted'?'Bildirildi':'Kabul edilmedi',row.message||'')
  }));
  el.innerHTML=`
    <div class="indexnow-warning"><strong>İsteğe bağlı dış bildirim</strong><span>Bu araç yalnız düğmeye bastığınızda ağ çağrısı yapar. “Gönderildi” sonucu tarama veya indeksleme garantisi değildir.</span></div>
    <div class="section indexnow-grid">
      <div class="indexnow-card">
        <div class="section-head"><h2>1. Anahtar</h2><span class="badge ${d.configured?'sev-good':'sev-warning'}">${d.configured?'Hazır':'Eksik'}</span></div>
        <p>Yerel anahtar üretin; ardından aynı anahtar değerini içeren <code>${esc(d.key_filename||'{anahtar}.txt')}</code> dosyasını hedef sitenin doğrulanabilir konumuna yükleyin.</p>
        <div class="toolbar"><button type="button" class="secondary" data-action="indexnow-key">${d.configured?'Anahtarı Yenile':'Anahtar Üret'}</button><button type="button" class="secondary" data-action="indexnow-refresh">Durumu Yenile</button></div>
      </div>
      <div class="indexnow-card">
        <div class="section-head"><h2>2. URL bildirimi</h2><span class="badge sev-manual-review">Harici çağrı</span></div>
        <div class="flat-grid">
          <label class="flat-field"><span>Host</span><input id="indexNowHost" placeholder="www.example.com"></label>
          <label class="flat-field"><span>Anahtar</span><input id="indexNowKey" value="${esc(d.key||'')}" autocomplete="off"></label>
          <label class="flat-field flat-span-2"><span>Key location</span><input id="indexNowKeyLocation" placeholder="https://www.example.com/${esc(d.key_filename||'{anahtar}.txt')}"></label>
          <label class="flat-field flat-span-2"><span>URL listesi — her satıra bir URL</span><textarea id="indexNowUrls" rows="8" placeholder="https://www.example.com/yeni-sayfa\nhttps://www.example.com/guncellenen-sayfa"></textarea></label>
        </div>
        <div class="toolbar u-mt-12"><button type="button" data-action="indexnow-submit">URL'leri Bildir</button></div>
      </div>
    </div>
    <div class="section slim-section"><div class="section-head"><h2>Gönderim Geçmişi</h2><div class="mini">Yalnız “bildirim alındı/kabul edilmedi” durumunu gösterir.</div></div>${history.length?renderTable('indexnow_history',['TARİH','HOST','URL','HTTP','SONUÇ'],history):'<div class="card"><div class="muted">Henüz IndexNow bildirimi yapılmadı.</div></div>'}</div>`;
}

function loadHelpControls(){
  fetch('/api/help/controls').then(r=>r.json()).then(d=>{state.helpPayload=d; renderHelp();}).catch(e=>console.warn('help controls yüklenemedi', e));
}
function helpSeverityMeaning(sev){
  return ({error:'Kritik: nesnel teknik arıza veya bloklayıcı sorun.',warning:'Uyarı: doğrulanmış ve düzeltilmesi gereken problem.',notice:'Bilgi: düşük öncelikli öneri.',information:'Bilgi: düşük öncelikli öneri.',measurement:'Ölçüm: problem iddiası taşımaz ve skoru düşürmez.',manual_review:'Manuel İnceleme: kural tabanlı sinyal; insan değerlendirmesi gerekir.',disabled:'Kapalı: Core 1.3 politikasında çalıştırılmaz.'})[sev] || 'Sonuç bağlamıyla birlikte yorumlanmalıdır.';
}
function describeControl(item){
  const code=String(item.code||'');
  const title=String(item.title||'Kontrol');
  const cat=String(item.category||'');
  const sec=String(item.section||'');
  const rules=[
    [/title/i,'Sayfanın arama sonucunda görünen başlık sinyalini ve konu netliğini ölçer.'],
    [/meta/i,'Arama sonucunda açıklama olarak kullanılabilecek description kalitesini kontrol eder.'],
    [/h1|heading/i,'İçerik başlık hiyerarşisinin kullanıcı ve bot için anlaşılır olup olmadığını değerlendirir.'],
    [/canonical/i,'Kopya URL ve tercih edilen indeks URL sinyalinin doğru verilip verilmediğini kontrol eder.'],
    [/hreflang|lang/i,'Dil/bölge hedefleme sinyallerinin doğru tanımlanıp tanımlanmadığını gösterir.'],
    [/schema|structured|faq|howto|breadcrumb/i,'Yapılandırılmış veri varlığını ve temel geçerliliğini kontrol eder.'],
    [/alt|image|img|srcset|webp|avif/i,'Görsel erişilebilirliği, görsel SEO ve performans risklerini ölçer.'],
    [/broken|4xx|5xx|status/i,'Kullanıcı ve botların hata sayfalarına düşüp düşmediğini gösterir.'],
    [/redirect/i,'Yönlendirme zinciri ve gereksiz geçişlerin performans/SEO etkisini kontrol eder.'],
    [/content|thin|readability|placeholder/i,'İçeriğin yeterliliği, okunabilirliği ve yayınlanabilirlik kalitesini değerlendirir.'],
    [/source|eeat|trust|ymyl|author/i,'Kaynak, uzmanlık, güven ve doğruluk sinyallerini yorumlar.'],
    [/link|anchor|orphan|inlink/i,'İç bağlantı yapısı, bulunabilirlik ve link otoritesi dağılımını ölçer.'],
    [/csp|hsts|frame|content_type|referrer|permissions|mixed|https|security/i,'Tarayıcı güvenliği, HTTPS ve temel security header risklerini kontrol eder.'],
    [/privacy|consent|cookie|analytics|tracker/i,'KVKK/GDPR açısından izleme ve izin/consent sinyallerini değerlendirir.'],
    [/render|js|dom/i,'JavaScript render sonrası içerik, link ve DOM farklarını kontrol eder.'],
    [/cache|compression|font|blocking|third_party|pagespeed|cwv|metrics/i,'Hız, Core Web Vitals, kaynak optimizasyonu ve üçüncü taraf yükünü değerlendirir.'],
    [/a11y|accessibility|contrast|label|landmark|skip|aria|table/i,'Erişilebilirlik, semantik HTML ve yardımcı teknoloji uyumluluğu sinyallerini kontrol eder.'],
    [/url|parameter|uppercase|ascii|tracking/i,'URL temizliği, parametre çoğalması ve okunabilir URL yapısını analiz eder.']
  ];
  for(const [re,desc] of rules){ if(re.test(code) || re.test(title) || re.test(sec) || re.test(cat)) return desc; }
  return 'Bu kontrol, ilgili kategori altında teknik SEO, içerik kalitesi veya yayınlanabilirlik riskini işaret eder.';
}
function actionForControl(item){
  if(item.action) return item.action;
  const sev=item.result_type||item.severity||'information';
  if(sev==='critical' || sev==='error') return 'Önce örnek URL listesini aç; indeksleme/erişim/güvenlik etkisi varsa geliştirici görevi olarak önceliklendir.';
  if(sev==='warning') return 'Etkilenen URL sayısına ve sayfa türüne göre düzeltme planına al; şablon kaynaklıysa toplu çöz.';
  return 'Bilgi notu olarak değerlendir; aynı uyarı çok sayfada tekrar ediyorsa kalite iyileştirmesine dönüştür.';
}
function renderHelp(){
  const el=document.getElementById('helpContent'); if(!el) return;
  const payload=state.helpPayload || {groups:[],usage_modes:[]};
  const q=String(state.helpQuery||'').trim().toLowerCase();
  const registry=safeRows(CONTROL_REGISTRY);
  const filtered=registry.filter(item=>{
    const blob=`${item.code||''} ${item.title||''} ${item.category||''} ${item.section||''} ${item.severity||''}`.toLowerCase();
    return !q || blob.includes(q);
  });
  const modes=safeRows(payload.usage_modes).map(m=>`<div class="card"><h3>${esc(m.name)}</h3><div class="muted">${esc(m.description)}</div></div>`).join('');
  const groups=safeRows(payload.groups).map(g=>`<div class="legend-card"><h3>${esc(g.area)}</h3><p class="muted">${esc(g.purpose)}</p><ul>${safeRows(g.checks).map(row=>`<li><strong>${esc(row[0])}</strong> — ${esc(row[1])}</li>`).join('')}</ul></div>`).join('');
  const rows=filtered.map(item=>({
    'KOD': textObj(item.code || '-', item.code || '-'),
    'ALAN': textObj(`${item.category||'-'} / ${item.section||'-'}`),
    'SONUÇ': badgeObj(item.result_type||item.severity||'information', item.result_type_label||statusLabel(item.result_type||item.severity), helpSeverityMeaning(item.result_type||item.severity)),
    'SKOR AİLESİ': textObj(item.score_family_label||item.score_family||'-'),
    'KANIT': textObj(item.evidence_type_label||item.evidence_type||'-'),
    'AĞIRLIK': item.score_weight??0,
    'KONTROL': textObj(item.title || '-'),
    'NE İŞE YARAR': textObj(describeControl(item)),
    'NE YAPILIR': textObj(actionForControl(item))
  }));
  el.innerHTML=`
    <div class="section">
      <div class="section-head"><h2>Yardım ve Kontrol Sözlüğü</h2><div class="mini">${esc(payload.summary||'Denetimdeki kontrollerin ne işe yaradığını açıklar.')}</div></div>
      <div class="note"><strong>Core 1.3:</strong> Kritik ve uyarılar nesnel teknik/uygulanabilir sorunlardır. Manuel inceleme sezgidir; Ölçüm problem iddiası taşımaz. Dört skor birbirinden bağımsızdır.</div>
      <div class="toolbar"><input id="helpSearch" data-action="help-search" value="${esc(state.helpQuery||'')}" placeholder="Kontrol ara: title, canonical, schema, eeat, csp..."><span class="mini">${esc(filtered.length)} / ${esc(registry.length)} kontrol gösteriliyor</span></div>
      <div class="card-grid u-mt-14">${modes || '<div class="card"><div class="muted">Kullanım modu bilgisi yükleniyor.</div></div>'}</div>
    </div>
    <div class="section"><div class="section-head"><h2>Kontrol aileleri</h2><div class="mini">Hangi alan neyi ölçer?</div></div><div class="legend-grid">${groups || '<div class="card"><div class="muted">Kontrol aileleri yükleniyor.</div></div>'}</div></div>
    <div class="section"><div class="section-head"><h2>Kontrol Sözlüğü</h2><div class="mini">/api/control-registry kaynaklı kontroller ve pratik anlamları · ${esc(state.controlRegistrySource||'backend')}</div></div>${renderTable('help_control_dictionary',['KOD','ALAN','SONUÇ','SKOR AİLESİ','KANIT','AĞIRLIK','KONTROL','NE İŞE YARAR','NE YAPILIR'], rows)}</div>
  `;
}


function renderAll(){state.chartsIssue=''; document.body.classList.toggle('has-report', !!state.data); if(state.data) document.body.classList.remove('launch-open'); renderIssueList(); {const cp=state.currentPage; if(cp==='findings') renderFindings(); else if(cp==='actions') renderActions(); else if(cp==='pages') renderPagesPage(); else if(cp==='report') renderReportPage();} renderSubtabs('projectSubtabs', projectTabs, state.projectSub, 'project-subtab'); renderSubtabs('batchSubtabs', batchTabs, state.batchSub, 'batch-subtab'); renderSubtabs('packSubtabs', packTabs, state.packSub, 'pack-subtab'); renderSubtabs('auditSubtabs', auditTabs, state.auditSub, 'audit-subtab'); renderSubtabs('seoSubtabs', seoTabs, state.seoSub, 'seo-subtab'); renderSubtabs('psSubtabs', psTabs, state.psSub, 'ps-subtab'); renderSubtabs('settingsSubtabs', settingsTabs, state.settingsSub, 'settings-subtab'); renderDashboard(); renderSiteIndex(); renderIndexNow(); renderProjects(); renderBatchQueue(); renderReportPacks(); renderDesktopPack(); renderExeBuilder(); renderShellLauncher(); renderLocalSettings(); renderProductionHardening(); renderAssetSplitStatus(); renderOfflineAssetsStatus(); renderUiPerformanceBudget(); renderLazyModuleStatus(); renderUiStateStore(); renderTableViews(); renderTableExportStatus(); renderTablePresetsStatus(); renderTeamPresetLibraryStatus(); renderRecovery(); renderQA(); renderAudit(); renderSEO(); renderPagespeed(); renderSettings(); renderHelp();}

function getCurrentRunMeta(){
  return {
    url: document.getElementById('urlInput')?.value.trim() || '-',
    maxPages: document.getElementById('maxPages')?.value || '-',
    keywords: document.getElementById('keywords')?.value.trim() || '-',
    scopeMode: document.getElementById('scopeMode')?.value || 'all',
    scopeValue: document.getElementById('scopeValue')?.value.trim() || '-',
    crawlMode: document.getElementById('crawlMode')?.value || 'hybrid',
    crawlDelay: document.getElementById('crawlDelay')?.value || '350',
    renderMode: document.getElementById('renderMode')?.value || 'off',
    renderMaxPages: document.getElementById('renderMaxPages')?.value || '10',
    renderWaitMs: document.getElementById('renderWaitMs')?.value || '800',
    renderTimeoutMs: document.getElementById('renderTimeoutMs')?.value || '15000',
    psiMode: document.getElementById('psiStrategy')?.value || '-',
    psiCategories: document.getElementById('psiCategories')?.value || 'performance',
    accessibilityMode: document.getElementById('accessibilityMode')?.value || 'static',
    analyticsMode: document.getElementById('analyticsMode')?.value || 'off',
    securityPrivacyMode: document.getElementById('securityPrivacyMode')?.value || 'full',
    accessLogPath: document.getElementById('accessLogPath')?.value.trim() || '',
    accessLogMaxLines: document.getElementById('accessLogMaxLines')?.value || '200000',
    ga4PropertyId: document.getElementById('ga4PropertyId')?.value.trim() || '',
    ga4Token: document.getElementById('ga4Token')?.value ? 'Bağlı' : 'Yok',
    ga4Days: document.getElementById('ga4Days')?.value || '28',
    psiKey: document.getElementById('psiKey')?.value ? 'Bağlı' : 'Yok',
    cruxKey: document.getElementById('cruxKey')?.value ? 'Bağlı' : 'Yok',
    cruxScope: document.getElementById('cruxScope')?.value || 'url',
    cruxFormFactor: document.getElementById('cruxFormFactor')?.value || 'ALL',
    gscToken: document.getElementById('gscToken')?.value ? 'Bağlı' : 'Yok',
    gscSiteUrl: document.getElementById('gscSiteUrl')?.value.trim() || '(origin)',
    gscDays: document.getElementById('gscDays')?.value || '28',
    gscInspection: document.getElementById('gscInspection')?.checked ? 'Açık' : 'Kapalı',
    gscInspectMax: document.getElementById('gscInspectMax')?.value || '5',
    llmMode: document.getElementById('llmMode')?.value || 'off',
    llmProvider: document.getElementById('llmProvider')?.value || 'openai',
    llmModel: document.getElementById('llmModel')?.value.trim() || 'varsayılan',
    llmKey: document.getElementById('llmKey')?.value ? 'Bağlı' : 'Env/boş',
    llmMaxPages: document.getElementById('llmMaxPages')?.value || '3',
    llmCache: document.getElementById('llmUseCache')?.checked ? 'Açık' : 'Kapalı',
    llmUseSearch: document.getElementById('llmUseSearch')?.checked ? 'Açık' : 'Kapalı',
    llmMaxOutputTokens: document.getElementById('llmMaxOutputTokens')?.value || '0',
    robots: document.getElementById('respectRobots')?.checked ? 'Açık' : 'Kapalı',
    includeSubs: document.getElementById('includeSubs')?.checked ? 'Açık' : 'Kapalı',
    serpEngine: document.getElementById('serpEngine')?.value || 'google',
    backlinkCustomEndpoint: document.getElementById('backlinkCustomEndpoint')?.value.trim() || '',
    serpCustomEndpoint: document.getElementById('serpCustomEndpoint')?.value.trim() || ''
  };
}

function projectApi(path='', options={}){
  return fetch('/api/projects'+path, options).then(r=>r.json().then(d=>{if(!r.ok || d.error) throw new Error(d.error||('HTTP '+r.status)); return d;}));
}
function currentProjectFromState(){return state.currentProject || null;}
function secretFreeSettings(){
  const payload = {
    max_pages: parseInt(document.getElementById('maxPages')?.value||'100',10),
    keywords: document.getElementById('keywords')?.value||'',
    scope_mode: document.getElementById('scopeMode')?.value||'all',
    scope_value: document.getElementById('scopeValue')?.value||'',
    crawl_mode: document.getElementById('crawlMode')?.value||'hybrid',
    crawl_delay_ms: parseInt(document.getElementById('crawlDelay')?.value||'350',10),
    render_mode: document.getElementById('renderMode')?.value||'off',
    render_max_pages: parseInt(document.getElementById('renderMaxPages')?.value||'10',10),
    render_wait_ms: parseInt(document.getElementById('renderWaitMs')?.value||'800',10),
    render_timeout_ms: parseInt(document.getElementById('renderTimeoutMs')?.value||'15000',10),
    psi_strategy: document.getElementById('psiStrategy')?.value||'mobile',
    psi_categories: document.getElementById('psiCategories')?.value||'performance',
    accessibility_mode: document.getElementById('accessibilityMode')?.value||'static',
    analytics_mode: document.getElementById('analyticsMode')?.value||'off',
    security_privacy_mode: document.getElementById('securityPrivacyMode')?.value||'full',
    authority_serp_mode: document.getElementById('authoritySerpMode')?.value||'off',
    backlink_provider: document.getElementById('backlinkProvider')?.value||'off',
    backlink_csv_path: document.getElementById('backlinkCsvPath')?.value||'',
    backlink_custom_endpoint: document.getElementById('backlinkCustomEndpoint')?.value||'',
    serp_provider: document.getElementById('serpProvider')?.value||'off',
    serp_csv_path: document.getElementById('serpCsvPath')?.value||'',
    serp_custom_endpoint: document.getElementById('serpCustomEndpoint')?.value||'',
    serp_country: document.getElementById('serpCountry')?.value||'tr',
    serp_device: document.getElementById('serpDevice')?.value||'desktop',
    serp_engine: document.getElementById('serpEngine')?.value || 'google',
    serp_max_keywords: parseInt(document.getElementById('serpMaxKeywords')?.value||'25',10),
    access_log_path: document.getElementById('accessLogPath')?.value||'',
    access_log_max_lines: parseInt(document.getElementById('accessLogMaxLines')?.value||'200000',10),
    ga4_property_id: document.getElementById('ga4PropertyId')?.value||'',
    ga4_days: parseInt(document.getElementById('ga4Days')?.value||'28',10),
    crux_scope: document.getElementById('cruxScope')?.value||'url',
    crux_form_factor: document.getElementById('cruxFormFactor')?.value||'ALL',
    gsc_site_url: document.getElementById('gscSiteUrl')?.value||'',
    gsc_days: parseInt(document.getElementById('gscDays')?.value||'28',10),
    gsc_url_inspection_enabled: !!document.getElementById('gscInspection')?.checked,
    gsc_inspection_max_pages: parseInt(document.getElementById('gscInspectMax')?.value||'5',10),
    llm_mode: document.getElementById('llmMode')?.value||'off',
    llm_provider: document.getElementById('llmProvider')?.value||'claude',
    llm_model: document.getElementById('llmModel')?.value||'',
    llm_max_pages: parseInt(document.getElementById('llmMaxPages')?.value||'3',10),
    llm_max_output_tokens: parseInt(document.getElementById('llmMaxOutputTokens')?.value||'0',10),
    llm_use_search: !!document.getElementById('llmUseSearch')?.checked,
    llm_use_cache: !!document.getElementById('llmUseCache')?.checked,
    respect_robots: !!document.getElementById('respectRobots')?.checked,
    include_subdomains: !!document.getElementById('includeSubs')?.checked
  };
  return payload;
}
function applySettingsToControls(settings){
  settings = settings || {};
  const map = {
    url:'urlInput', max_pages:'maxPages', keywords:'keywords', scope_mode:'scopeMode', scope_value:'scopeValue', crawl_mode:'crawlMode', crawl_delay_ms:'crawlDelay', render_mode:'renderMode', render_max_pages:'renderMaxPages', render_wait_ms:'renderWaitMs', render_timeout_ms:'renderTimeoutMs', psi_strategy:'psiStrategy', psi_categories:'psiCategories', accessibility_mode:'accessibilityMode', analytics_mode:'analyticsMode', security_privacy_mode:'securityPrivacyMode', authority_serp_mode:'authoritySerpMode', backlink_provider:'backlinkProvider', backlink_csv_path:'backlinkCsvPath', backlink_custom_endpoint:'backlinkCustomEndpoint', serp_provider:'serpProvider', serp_csv_path:'serpCsvPath', serp_custom_endpoint:'serpCustomEndpoint', serp_country:'serpCountry', serp_device:'serpDevice', serp_engine:'serpEngine', serp_max_keywords:'serpMaxKeywords', access_log_path:'accessLogPath', access_log_max_lines:'accessLogMaxLines', ga4_property_id:'ga4PropertyId', ga4_days:'ga4Days', crux_scope:'cruxScope', crux_form_factor:'cruxFormFactor', gsc_site_url:'gscSiteUrl', gsc_days:'gscDays', gsc_inspection_max_pages:'gscInspectMax', llm_mode:'llmMode', llm_provider:'llmProvider', llm_model:'llmModel', llm_max_pages:'llmMaxPages', llm_max_output_tokens:'llmMaxOutputTokens'
  };
  for(const [key,id] of Object.entries(map)){
    if(settings[key]===undefined || settings[key]===null) continue;
    const el=document.getElementById(id);
    if(!el) continue;
    el.value=String(settings[key]);
  }
  const boolMap={gsc_url_inspection_enabled:'gscInspection', llm_use_cache:'llmUseCache', llm_use_search:'llmUseSearch', respect_robots:'respectRobots', include_subdomains:'includeSubs'};
  for(const [key,id] of Object.entries(boolMap)){
    if(settings[key]===undefined) continue;
    const el=document.getElementById(id); if(el) el.checked=!!settings[key];
  }
}
function refreshProjectSelects(){
  const projectSelect=document.getElementById('projectSelect');
  if(projectSelect){
    projectSelect.innerHTML='<option value="">Proje seç</option>'+safeRows(state.projects).map(p=>`<option value="${esc(p.id)}" ${p.id===state.currentProjectId?'selected':''}>${esc(p.name||p.id)}</option>`).join('');
  }
  const profileSelect=document.getElementById('profileSelect');
  const project=currentProjectFromState();
  if(profileSelect){
    const profiles=safeRows(project?.profiles);
    profileSelect.innerHTML='<option value="">Profil seç</option>'+profiles.map(p=>`<option value="${esc(p.id)}" ${p.id===state.currentProfileId?'selected':''}>${esc(p.name||p.id)}</option>`).join('');
  }
}
function loadProjects(silent=false){
  return projectApi('').then(d=>{
    state.projects=safeRows(d.projects);
    if(state.currentProjectId && !state.projects.some(p=>p.id===state.currentProjectId)){state.currentProjectId=''; state.currentProject=null; state.currentProfileId='';}
    refreshProjectSelects();
    renderProjects();
    return d;
  }).catch(e=>{if(!silent) alert(e.message);});
}
function selectProject(projectId){
  state.currentProjectId=projectId||''; state.currentProject=null; state.currentProfileId='';
  if(!projectId){refreshProjectSelects(); renderProjects(); return;}
  projectApi('/'+encodeURIComponent(projectId)).then(d=>{
    state.currentProject=d.project;
    state.currentProfileId=d.project.default_profile_id || (safeRows(d.project.profiles)[0]?.id || '');
    refreshProjectSelects();
    renderProjects();
  }).catch(e=>alert(e.message));
}
function currentProjectPayload(updateExisting=false){
  const root=document.getElementById('urlInput')?.value.trim()||'';
  const current=currentProjectFromState();
  const name = updateExisting && current ? current.name : (prompt('Proje adı', current?.name || (root ? root.replace(/^https?:\/\//,'').replace(/\/$/,'') : 'Yeni SEO Projesi')) || '').trim();
  if(!name) return null;
  const rawKeywords=document.getElementById('keywords')?.value||'';
  const activeScope=document.getElementById('scopeValue')?.value||'';
  const segments=current?.segments || (activeScope ? [{name:'Aktif segment',mode:document.getElementById('scopeMode')?.value||'contains',value:activeScope,note:'Üst bardan kaydedildi'}] : []);
  return {
    id: updateExisting && current ? current.id : undefined,
    name,
    root_url: root || current?.root_url || '',
    description: current?.description || '',
    default_profile_id: current?.default_profile_id || 'standard',
    default_settings: secretFreeSettings(),
    profiles: current?.profiles || undefined,
    segments,
    keywords: rawKeywords,
    notes: current?.notes || ''
  };
}
function saveCurrentProject(updateExisting=false){
  const payload=currentProjectPayload(updateExisting);
  if(!payload) return;
  const path=updateExisting && state.currentProjectId ? '/'+encodeURIComponent(state.currentProjectId) : '';
  const method=updateExisting && state.currentProjectId ? 'PUT' : 'POST';
  projectApi(path,{method,headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)}).then(d=>{
    state.currentProject=d.project; state.currentProjectId=d.project.id; state.currentProfileId=d.project.default_profile_id || '';
    return loadProjects(true);
  }).then(()=>{refreshProjectSelects(); renderProjects();}).catch(e=>alert(e.message));
}
function saveCurrentProfile(){
  if(!state.currentProjectId){alert('Önce proje seç veya kaydet.'); return;}
  const name=(prompt('Profil adı', 'Yeni profil')||'').trim(); if(!name) return;
  const id=name.toLowerCase().replace(/[^a-z0-9ığüşöçİĞÜŞÖÇ]+/gi,'-').replace(/^-|-$/g,'') || 'profil';
  projectApi('/'+encodeURIComponent(state.currentProjectId)+'/profiles',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({id,name,description:'Arayüzden kaydedildi',settings:secretFreeSettings()})}).then(d=>{
    state.currentProject=d.project; const saved=safeRows(d.project.profiles).find(p=>p.name===name)||safeRows(d.project.profiles).slice(-1)[0]; state.currentProfileId=saved?.id||id; refreshProjectSelects(); renderProjects();
  }).catch(e=>alert(e.message));
}
function deleteCurrentProfile(){
  if(!state.currentProjectId || !state.currentProfileId){alert('Silinecek profil seçili değil.'); return;}
  if(!confirm('Seçili profil silinsin mi?')) return;
  projectApi('/'+encodeURIComponent(state.currentProjectId)+'/profiles/'+encodeURIComponent(state.currentProfileId),{method:'DELETE'}).then(d=>{
    state.currentProject=d.project; state.currentProfileId=d.project.default_profile_id || ''; refreshProjectSelects(); renderProjects();
  }).catch(e=>alert(e.message));
}
function deleteCurrentProject(){
  if(!state.currentProjectId){alert('Silinecek proje seçili değil.'); return;}
  if(!confirm('Seçili proje ve kayıtlı geçmişi silinsin mi?')) return;
  projectApi('/'+encodeURIComponent(state.currentProjectId),{method:'DELETE'}).then(()=>{
    state.currentProjectId=''; state.currentProfileId=''; state.currentProject=null; return loadProjects(true);
  }).catch(e=>alert(e.message));
}
function applyCurrentProjectProfile(){
  if(!state.currentProjectId){alert('Önce proje seç.'); return;}
  projectApi('/'+encodeURIComponent(state.currentProjectId)+'/effective-settings?profile_id='+encodeURIComponent(state.currentProfileId||'')).then(d=>{
    const settings=d.settings||{};
    if(d.project?.root_url) settings.url=d.project.root_url;
    applySettingsToControls(settings);
    state.currentProject=d.project;
    refreshProjectSelects();
    renderProjects();
  }).catch(e=>alert(e.message));
}
function renderProjectStatusCallout(){
  const p=currentProjectFromState();
  if(!p) return '<div class="note"><strong>Proje/profil:</strong> Kayıtlı proje seçilmedi. Üst bardaki “Yeni proje kaydet” ile mevcut ayarları siteye özel profil haline getirebilirsin.</div>';
  return `<div class="note"><strong>Aktif proje:</strong> ${esc(p.name)} · <span class="mono">${esc(p.root_url||'-')}</span> · Profil: <strong>${esc(state.currentProfileId||p.default_profile_id||'-')}</strong></div>`;
}
function renderProjects(){
  const meta=getCurrentRunMeta();
  const d=state.data||{};
  const g=d.general||{};
  const report=d.report||{};
  const history=report.history_compare||{};
  const pages=d.pages||[];
  const project=currentProjectFromState();
  let html=renderProjectStatusCallout();
  if(state.projectSub==='setup'){
    const projectRows=safeRows(state.projects).map(p=>({
      'PROJECT': textObj(p.name||p.id, p.description||''),
      'DOMAIN': textObj(p.domain||'-'),
      'URL': linkObj(p.root_url||''),
      'PROFILES': p.profile_count||0,
      'SEGMENTS': p.segment_count||0,
      'KEYWORDS': p.keyword_count||0,
      'LAST RUN': textObj(p.last_run?.finished_at||'-'),
      'STATUS': badgeObj(p.id===state.currentProjectId?'good':'notice', p.id===state.currentProjectId?'Seçili':'Kayıtlı', p.id)
    }));
    html += `<div class="toolbar u-mt-12"><button class="secondary" data-action="project-refresh">Yenile</button><button class="secondary" data-action="project-save">Mevcut ayarlarla yeni proje</button><button class="secondary" data-action="project-update">Seçili projeyi güncelle</button><button class="secondary" data-action="project-delete">Seçili projeyi sil</button>${project?`<a class="pill" href="/api/projects/${esc(project.id)}/export">Project JSON indir</a>`:''}</div>`;
    html += `<div class="card-grid u-mt-14">${[
      ['Kayıtlı proje', state.projects.length], ['Aktif proje', project?.name||'-'], ['Aktif profil', state.currentProfileId||'-'], ['Target URL', meta.url], ['HTML sayfa', g.html_page_count ?? pages.length], ['Sağlık skoru', report.health_score ?? '-']
    ].map(([k,v])=>`<div class="card"><h3>${esc(k)}</h3><div class="value">${esc(v)}</div></div>`).join('')}</div>`;
    html += `<div class="section"><div class="section-head"><h2>Kayıtlı Projeler</h2><div class="mini">data/projects altında JSON olarak saklanır</div></div>${renderTable('project_list',['PROJECT','DOMAIN','URL','PROFILES','SEGMENTS','KEYWORDS','LAST RUN','STATUS'], projectRows)}</div>`;
    html += renderLegendGrid([legendCard('Ne sağlar',['Proje bazlı varsayılan ayarlar saklanır.','Aynı site için birden fazla audit profili tutulur.','API anahtarları proje JSON’una yazılmaz; .env/OAuth kullanılır.']),legendCard('Kullanım akışı',['URL ve ayarları gir → Yeni proje kaydet.','Sonra istediğin profili seç → Profili uygula.','Denetle dediğinde job project_id/profile_id ile kaydedilir.'])]);
  } else if(state.projectSub==='profiles'){
    const profiles=safeRows(project?.profiles);
    const rows=profiles.map(p=>({
      'PROFILE': textObj(p.name||p.id, p.description||''),
      'ID': textObj(p.id),
      'DEFAULT': badgeObj(project?.default_profile_id===p.id?'good':'notice', project?.default_profile_id===p.id?'Varsayılan':'Profil', 'Project profile'),
      'CRAWL': textObj(`${p.settings?.crawl_mode||'-'} · max ${p.settings?.max_pages||'-'} · delay ${p.settings?.crawl_delay_ms||'-'}ms`),
      'RENDER': textObj(`${p.settings?.render_mode||'off'} · ${p.settings?.render_max_pages||0} URL`),
      'AI': textObj(`${p.settings?.llm_mode||'off'} / ${p.settings?.llm_provider||'-'}`),
      'A11Y': textObj(p.settings?.accessibility_mode||'-')
    }));
    html += `<div class="toolbar u-mt-12"><button class="secondary" data-action="project-apply">Seçili profili uygula</button><button class="secondary" data-action="project-save-profile">Mevcut ayarları yeni profil kaydet</button><button class="secondary" data-action="project-delete-profile">Seçili profili sil</button></div>`;
    html += `<div class="section"><div class="section-head"><h2>Audit Profilleri</h2><div class="mini">Standart, derin render, içerik güven gibi farklı koşular için</div></div>${project?renderTable('project_profiles',['PROFILE','ID','DEFAULT','CRAWL','RENDER','AI','A11Y'], rows):'<div class="card"><div class="muted">Önce proje seç.</div></div>'}</div>`;
  } else if(state.projectSub==='controls'){
    const rows=[
      {'CONTROL':'Max URL','VALUE':meta.maxPages,'STATUS':badgeObj('good','Aktif','Tarama üst limiti'),'NOT':textObj('Profil içinde saklanabilir.')},
      {'CONTROL':'Scope Mode','VALUE':meta.scopeMode,'STATUS':badgeObj(meta.scopeMode==='all'?'notice':'good',meta.scopeMode,'Segmentleme modu'),'NOT':textObj(meta.scopeValue&&meta.scopeValue!=='-'?`Değer: ${meta.scopeValue}`:'Henüz özel değer girilmedi.')},
      {'CONTROL':'Crawl mode','VALUE':meta.crawlMode,'STATUS':badgeObj(meta.crawlMode==='hybrid'?'good':'notice',meta.crawlMode,'Hybrid/link/sitemap'),'NOT':textObj('Aşama 2 ile backend’e bağlı.')},
      {'CONTROL':'Render mode','VALUE':meta.renderMode,'STATUS':badgeObj(meta.renderMode==='off'?'notice':'good',meta.renderMode,'Rendered HTML modu'),'NOT':textObj(`Max ${meta.renderMaxPages} URL · bekleme ${meta.renderWaitMs} ms`)},
      {'CONTROL':'Accessibility','VALUE':meta.accessibilityMode,'STATUS':badgeObj(meta.accessibilityMode==='off'?'notice':'good',meta.accessibilityMode,'WCAG ön kontrol'),'NOT':textObj('Static/rendered mod profil içinde saklanır.')},
      {'CONTROL':'Security / Privacy','VALUE':meta.securityPrivacyMode,'STATUS':badgeObj(meta.securityPrivacyMode==='off'?'notice':'good',meta.securityPrivacyMode,'Güvenlik/consent'),'NOT':textObj('Kontroller')},
      {'CONTROL':'Authority / SERP','VALUE':meta.authoritySerpMode,'STATUS':badgeObj(meta.authoritySerpMode==='off'?'notice':'good',meta.authoritySerpMode,'CSV/API'),'NOT':textObj('CSV yolları kaydedilir; API key kaydedilmez.')},
      {'CONTROL':'LLM trust audit','VALUE':`${meta.llmMode} / ${meta.llmProvider}`,'STATUS':badgeObj(meta.llmMode==='off'?'notice':'good',meta.llmMode==='off'?'Kapalı':meta.llmProvider,'AI doğruluk kontrolü'),'NOT':textObj(`Model: ${meta.llmModel} · Max sayfa: ${meta.llmMaxPages} · Cache: ${meta.llmCache}`)}
    ];
    html += `<div class="section"><div class="section-head"><h2>Aktif tarama kontrolleri</h2><div class="mini">Üst bardaki mevcut ayarlar</div></div>${renderTable('project_controls',['CONTROL','VALUE','STATUS','NOT'], rows)}</div>`;
  } else if(state.projectSub==='sources'){
    const rows=[
      {'SOURCE':'Start URL','STATUS':badgeObj('good','Aktif','Başlangıç noktası'),'DETAIL':textObj(meta.url)},
      {'SOURCE':'Project root','STATUS':badgeObj(project?'good':'notice',project?'Var':'Yok','Kayıtlı proje'),'DETAIL':textObj(project?.root_url||'-')},
      {'SOURCE':'Internal crawl queue','STATUS':badgeObj('good',g.crawl_mode||meta.crawlMode,'HTML linkleri + seçilen mod'),'DETAIL':textObj(`${g.crawl_processed_count ?? pages.length} işlendi · ${g.crawl_discovered_count ?? '-'} keşfedildi · hata ${g.crawl_fetch_errors ?? 0}`)},
      {'SOURCE':'Sitemap import','STATUS':badgeObj((g.sitemap_status||'').toLowerCase().includes('bul')?'good':'warning',g.sitemap_status||'Bilinmiyor','Sitemap kaynak durumu'),'DETAIL':textObj(`Sitemap URL sayısı: ${g.sitemap_url_count ?? 0}`)},
      {'SOURCE':'History compare','STATUS':badgeObj(history.has_previous?'good':'notice',history.has_previous?'Var':'Yok','Önceki tarama kıyası'),'DETAIL':textObj(history.previous_finished_at||'Önceki kayıt yok')}
    ];
    html += `<div class="section"><div class="section-head"><h2>Kaynak Haritası</h2><div class="mini">Proje + crawl + sitemap + history</div></div>${renderTable('project_sources',['SOURCE','STATUS','DETAIL'], rows)}</div>`;
  } else if(state.projectSub==='segments'){
    const rows=safeRows(project?.segments).map(s=>({'SEGMENT':textObj(s.name||s.value),'MODE':textObj(s.mode||'contains'),'VALUE':textObj(s.value||'-'),'NOTE':textObj(s.note||'-')}));
    const examples=[{'SEGMENT':'/blog/','MODE':'subfolder','VALUE':'/blog/','NOTE':textObj('Blog klasörü')},{'SEGMENT':'/etiket/','MODE':'contains','VALUE':'/etiket/','NOTE':textObj('Etiket sayfaları')},{'SEGMENT':'regex','MODE':'regex','VALUE':'^https://site\\.com/haber/','NOTE':textObj('Belirli desen')}];
    html += `<div class="section"><div class="section-head"><h2>Kayıtlı Segmentler</h2><div class="mini">Proje JSON içindeki segmentler</div></div>${project&&rows.length?renderTable('project_segments',['SEGMENT','MODE','VALUE','NOTE'], rows):renderTable('project_segments_example',['SEGMENT','MODE','VALUE','NOTE'], examples)}</div>`;
  } else if(state.projectSub==='keywords'){
    const rows=safeRows(project?.keywords).map(k=>({'KEYWORD':textObj(k.keyword||'-'),'INTENT':textObj(k.intent||'-'),'PRIORITY':badgeObj(k.priority==='high'?'warning':k.priority==='low'?'notice':'good',k.priority||'medium','Keyword priority'),'NOTE':textObj(k.note||'-')}));
    html += `<div class="section"><div class="section-head"><h2>Kayıtlı Hedef Kelimeler</h2><div class="mini">Proje profilinden audit keyword alanına uygulanabilir</div></div>${project&&rows.length?renderTable('project_keywords',['KEYWORD','INTENT','PRIORITY','NOTE'], rows):'<div class="card"><div class="muted">Proje seç veya keyword alanına virgülle kelime yazıp projeyi kaydet.</div></div>'}</div>`;
  } else {
    const projectHistory=safeRows(project?.run_history).map(run=>({'BİTİŞ':textObj(run.finished_at||'-'),'JOB':textObj(run.job_id||'-'),'SKOR':run.health_score??'-','HATA':run.errors??'-','UYARI':run.warnings??'-','BİLGİ':run.notices??'-','CRAWL':run.crawl_url_count??'-','HTML':run.html_page_count??'-'}));
    html += `<div class="section"><div class="section-head"><h2>Proje tarama geçmişi</h2><div class="mini">Tarama tamamlanınca seçili projeye özet kayıt düşer</div></div>${projectHistory.length?renderTable('project_history',['BİTİŞ','JOB','SKOR','HATA','UYARI','BİLGİ','CRAWL','HTML'], projectHistory):'<div class="card"><div class="muted">Bu proje için kayıtlı tarama geçmişi yok.</div></div>'}</div>`;
    html += renderHistoryPanel(history, report.history_recent_runs || []);
  }
  document.getElementById('projectContent').innerHTML = html;
}
function renderSettings(){
  const meta=getCurrentRunMeta();
  const exportLinks = state.jobId ? [
    ['JSON', `/api/export/${state.jobId}`],
    ['Bulgular CSV', `/api/export/${state.jobId}?format=csv&kind=issues`],
    ['Sayfalar CSV', `/api/export/${state.jobId}?format=csv&kind=pages`],
    ['Images CSV', `/api/export/${state.jobId}?format=csv&kind=images`],
    ['Metrics CSV', `/api/export/${state.jobId}?format=csv&kind=metrics`],
    ['Logs CSV', `/api/export/${state.jobId}?format=csv&kind=logs`],
    ['Analytics CSV', `/api/export/${state.jobId}?format=csv&kind=analytics`],
    ['Geçmiş CSV', `/api/export/${state.jobId}?format=csv&kind=history`]
  ] : [];
  let html='';
  if(state.settingsSub==='integrations'){
    // Stage 54: lazy-load Google OAuth token status the first time the
    // integrations tab is rendered. loadGoogleTokenStatus(true) flips
    // googleTokenStatus from null, so the second render shows real data.
    if(state.googleTokenStatus===null){ loadGoogleTokenStatus(true); }
    const rows=[
      {'INTEGRATION':'Google PSI API','STATUS':badgeObj(meta.psiKey==='Bağlı'?'good':'notice', meta.psiKey, 'Pagespeed API bağlantısı'),'DETAIL':textObj(`Strategy: ${meta.psiMode} · Categories: ${meta.psiCategories}`)},
      {'INTEGRATION':'CrUX API','STATUS':badgeObj(meta.cruxKey==='Bağlı'?'good':'notice', meta.cruxKey, 'Chrome UX Report gerçek kullanıcı verisi'),'DETAIL':textObj(`Scope: ${meta.cruxScope} · Device: ${meta.cruxFormFactor}`)},
      {'INTEGRATION':'GSC Search Analytics','STATUS':badgeObj(meta.gscToken==='Bağlı'?'good':'notice', meta.gscToken, 'Search Console OAuth access token'),'DETAIL':textObj(`SiteUrl: ${meta.gscSiteUrl} · Range: ${meta.gscDays} gün`)},
      {'INTEGRATION':'GSC URL Inspection','STATUS':badgeObj(meta.gscInspection==='Açık'?(meta.gscToken==='Bağlı'?'good':'warning'):'notice', meta.gscInspection, 'Search Console index inspection'),'DETAIL':textObj(`Max URL: ${meta.gscInspectMax}`)},
      {'INTEGRATION':'Accessibility / WCAG','STATUS':badgeObj(meta.accessibilityMode==='off'?'notice':(meta.accessibilityMode==='rendered'?'good':'notice'), meta.accessibilityMode, 'Static veya rendered erişilebilirlik ön taraması'),'DETAIL':textObj(meta.accessibilityMode==='rendered'?'Chromium rendered DOM + CSS sinyalleri kullanılır.':'Ham HTML / hızlı statik sinyaller kullanılır.')},
      {'INTEGRATION':'Analytics / Logs','STATUS':badgeObj((meta.analyticsMode||'off')==='off'?'notice':'good', meta.analyticsMode||'off', 'GA4 ve/veya access log analizi'),'DETAIL':textObj('Access log: '+(meta.accessLogPath?'Yol girildi':'Yok')+' · GA4 Property: '+(meta.ga4PropertyId?'Girilmiş':'Yok'))},
      {'INTEGRATION':'Security / Privacy','STATUS':badgeObj((meta.securityPrivacyMode||'full')==='off'?'notice':'good', meta.securityPrivacyMode||'full', 'Security headers, cookies, tracker ve consent analizi'),'DETAIL':textObj('HSTS/CSP/cookie flags + Privacy/Consent sinyalleri')},
      {'INTEGRATION':'LLM Trust API','STATUS':badgeObj(meta.llmMode==='off'?'notice':(meta.llmKey==='Bağlı'?'good':'warning'), meta.llmMode==='off'?'Kapalı':meta.llmProvider, 'OpenAI / Claude / Gemini seçilebilir'),'DETAIL':textObj(`Mode: ${meta.llmMode} · Model: ${meta.llmModel} · Cache: ${meta.llmCache} · Sayfa: ${meta.llmMaxPages}`)},
    ];
    const testRows=[
      ['psi','Google PSI','PageSpeed Insights anahtarını test eder'],
      ['crux','CrUX','Chrome UX Report API anahtarını test eder'],
      ['gsc','GSC','Search Console OAuth token ile site listesi sorgular'],
      ['ga4','GA4','GA4 Data API metadata endpointini test eder'],
      ['openai','OpenAI','LLM API key bağlantısını test eder'],
      ['claude','Claude','Anthropic/Claude API key bağlantısını test eder'],
      ['gemini','Gemini','Gemini API key bağlantısını test eder'],
      ['ahrefs','Ahrefs','Backlink sağlayıcı bağlantısını test eder'],
      ['semrush','Semrush','Backlink sağlayıcı bağlantısını test eder'],
      ['majestic','Majestic','Backlink sağlayıcı bağlantısını test eder'],
      ['moz','Moz','Backlink sağlayıcı bağlantısını test eder'],
      ['serpapi','SerpApi','SERP sağlayıcı bağlantısını test eder'],
      ['dataforseo','DataForSEO','SERP sağlayıcı bağlantısını test eder']
    ];
    const testButtons=testRows.map(([key,label,tip])=>`<button class="secondary" data-action="test-integration" data-key="${esc(key)}" title="${esc(tip)}">${esc(label)} Test</button>`).join('');
    const oauthPanel=`<div class="section"><div class="section-head"><h2>Google OAuth</h2><div class="mini">GSC ve GA4 için kalıcı token — audit başlatınca otomatik yenilenir</div></div>${googleTokenStatusHtml()}<div class="toolbar u-mt-8"><button class="secondary" data-action="google-oauth-start">OAuth URL Oluştur</button><button class="secondary" data-action="google-oauth-refresh">Token Yenile</button><input id="oauthCode" placeholder="Google OAuth code"><input id="oauthState" placeholder="State (opsiyonel)"><button class="secondary" data-action="google-oauth-exchange">Code Kaydet</button><button class="secondary" data-action="google-oauth-status-refresh" title="Token durumunu yeniden çek">↻ Durum</button></div><div class="note"><strong>3 adımda bağlan:</strong> 1) <code>.env</code> dosyasına <strong>GOOGLE_OAUTH_CLIENT_ID</strong>, <strong>GOOGLE_OAUTH_CLIENT_SECRET</strong> ve gerekiyorsa <strong>GOOGLE_OAUTH_REDIRECT_URI</strong> ekle (kendi Google Cloud projeden alacaksın). 2) <em>OAuth URL Oluştur</em> → Google izin ekranını aç → onayla. 3) Google sana bir <code>code</code> döner; <em>Code Kaydet</em> ile saklarsın. Token <span class="mono">data/google_oauth_token.json</span> içine yazılır ve audit sırasında otomatik yenilenir.</div></div>`;
    html = `<div class="note"><strong>Integrations:</strong> Harici veri bağlantıları artık tek tek test edilebilir. Google OAuth ile GSC/GA4 token elle yapıştırmadan kullanılabilir.</div><div class="section"><div class="section-head"><h2>Bağlantı Durumu</h2><div class="mini">Çalışan ve planlanan entegrasyonlar</div></div>${renderTable('settings_integrations',['INTEGRATION','STATUS','DETAIL'], rows)}</div>${oauthPanel}<div class="section"><div class="section-head"><h2>Bağlantı Testleri</h2><div class="mini">Seçili kutulardaki değerler veya .env kullanılır</div></div><div class="toolbar">${testButtons}</div><div id="integrationTestResult"></div></div>`;
  } else if(state.settingsSub==='crawler'){
    const rows=[
      {'SETTING':'Max pages','VALUE':meta.maxPages,'WHY':textObj('Tarama maliyetini ve hızını sınırlar.')},
      {'SETTING':'Scope mode','VALUE':meta.scopeMode,'WHY':textObj('Segment bazlı crawl ayrımı sağlar.')},
      {'SETTING':'Scope value','VALUE':meta.scopeValue,'WHY':textObj('Kuralın uygulanacağı alt desen.')},
      {'SETTING':'Crawl mode','VALUE':meta.crawlMode,'WHY':textObj('Hybrid, link-only veya sitemap-only tarama seçimi.')},
      {'SETTING':'Crawl delay','VALUE':`${meta.crawlDelay} ms`,'WHY':textObj('URL istekleri arasındaki bekleme süresi.')},
      {'SETTING':'Render mode','VALUE':meta.renderMode,'WHY':textObj('Ham HTML ile Playwright/Chromium rendered DOM farkını ölçer.')},
      {'SETTING':'Render max pages','VALUE':meta.renderMaxPages,'WHY':textObj('Render maliyetini sınırlar.')},
      {'SETTING':'Render wait','VALUE':`${meta.renderWaitMs} ms`,'WHY':textObj('DOMContentLoaded sonrası JS/hydration için bekleme süresi.')},
      {'SETTING':'Render timeout','VALUE':`${meta.renderTimeoutMs} ms`,'WHY':textObj('Tek render işlemi için üst süre; yavaş sitelerde artırılabilir.')},
      {'SETTING':'Accessibility mode','VALUE':meta.accessibilityMode,'WHY':textObj('Static hızlı HTML kontrolü; rendered mod gerçek tarayıcı DOM/CSS sinyali üretir.')},
      {'SETTING':'Security/privacy mode','VALUE':meta.securityPrivacyMode||'full','WHY':textObj('Security headers, cookie flags, tracker ve consent/KVKK sinyallerini denetler.')},
      {'SETTING':'Robots obey','VALUE':meta.robots,'WHY':textObj('Bot davranışını robots.txt ile hizalar.')},
      {'SETTING':'Include subdomains','VALUE':meta.includeSubs,'WHY':textObj('Aynı marka alt alanlarını tek taramada toplar.')},
      {'SETTING':'Start URL','VALUE':meta.url,'WHY':textObj('Projenin giriş noktasıdır.')}
    ];
    html = `<div class="note"><strong>Tarama ayarları:</strong> UI’da aktif olan tarama ayarlarını tek sayfaya toplar.</div><div class="section"><div class="section-head"><h2>Tarama ayarları</h2><div class="mini">Mevcut koşuda kullanılan parametreler</div></div>${renderTable('settings_crawler',['SETTING','VALUE','WHY'], rows)}</div>`;
  } else if(state.settingsSub==='analysis'){
    const rows=['General','Site Audit','SEO','Pagespeed'].map(cat=>{
      const controls = CONTROL_REGISTRY.filter(x=>x.category===cat);
      const counts = countControlStatuses(controls);
      const worst = controls.reduce((acc,item)=>{const ui=controlStatusForItem(item).uiStatus; return statusWeight(ui)>statusWeight(acc)?ui:acc;}, 'good');
      return {'AREA':cat,'TOTAL':counts.total,'CHECKED':counts.checked,'PASS':counts.pass,'ISSUE':counts.fail,'SKIPPED':counts.skipped,'DISABLED':counts.disabled,'N/A':counts.not_available,'WORST':badgeObj(worst, worst==='good'?'Temiz':statusLabel(worst), `${cat} çalışma durumu`),'DETAIL':textObj('Bulgu yokluğu yalnız mod gerçekten çalıştıysa pass sayılır.')};
    });
    html = `<div class="note"><strong>Analiz ayarları:</strong> Kural setleri ve kapsama matrisi burada geçti / bulgu / atlandı / kapalı / uygulanmaz ayrımıyla görünür.</div>${renderCoverageMatrix()}<div class="section"><div class="section-head"><h2>Analiz Alanları</h2><div class="mini">Kategori bazlı çalışma durumu</div></div>${renderTable('settings_analysis',['AREA','TOTAL','CHECKED','PASS','ISSUE','SKIPPED','DISABLED','N/A','WORST','DETAIL'], rows)}</div>`;
  } else if(state.settingsSub==='exports'){
    const exportHtml = exportLinks.length ? `<div class="engine-links">${exportLinks.map(([label,href])=>`<a href="${esc(href)}"><strong>${esc(label)}</strong><span class="mini">Dışa aktar</span></a>`).join('')}</div>` : '<div class="callout"><strong>Export hazır değil:</strong> Önce denetim çalıştırılmalı.</div>';
    html = `<div class="note"><strong>Dışa aktarma:</strong> JSON ve çoklu CSV paketleri rapor menüsünden bağımsız olarak burada da görünür.</div><div class="section"><div class="section-head"><h2>Dışa aktarma paketi</h2><div class="mini">Rapor paylaşımı ve veri inceleme için</div></div>${exportHtml}</div>`;
  } else {
    html = `<div class="note"><strong>Arayüz:</strong> Menü, kullanıcının soru sırasına göre düzenlendi: durum → yapılacaklar → bulgular → sayfalar → geçmiş.</div><div class="section"><div class="section-head"><h2>Bilgi Mimarisi</h2><div class="mini">Ana menü ve alt menü düzeni</div></div><div class="card-grid">${[
      ['Özet','Durum, en önemli 5 iş, dört skor ve genel grafikler'],
      ['Yapılacaklar','Öncelik (P0–P3), sorumlu, efor ve etkiye göre görev listesi; tamamlandı işaretleri'],
      ['Bulgular','Bulgu grafikleri ve listesi; teknik, içerik, erişilebilirlik, performans ve güven görünümleri'],
      ['Sayfalar','Sayfa gezgini, sayfa bazında bulgular, dağılımlar ve tüm URL tablosu'],
      ['Geçmiş ve Rapor','Yayın kararı, dışa aktarma, kontrol matrisi, trend ve geçmiş taramalar'],
      ['Araçlar','Projeler, kuyruk, Site Index Debug, IndexNow'],
      ['Ayarlar ve Yardım','Sağ üstteki ⚙ ve ? simgeleri']
    ].map(([k,v])=>`<div class="card"><h3>${esc(k)}</h3><div class="mini">${esc(v)}</div></div>`).join('')}</div></div>`;
  }
  document.getElementById('settingsContent').innerHTML = html;
}
function renderDashboard(){
  const d=state.data; if(!d) return; const g=d.general||{}; const pages=d.pages||[]; const report=d.report||{};
  const indexableCount = pages.filter(p=>indexabilityMeta(p).status==='good').length;
  const totalControls = CONTROL_REGISTRY.length;
  const activeDefined = CONTROL_REGISTRY.filter(x=>x.active!==false).length;
  const disabledDefined = totalControls-activeDefined;
  const activeIssues = allIssueGroups().length;
  const allControlCounts = countControlStatuses(CONTROL_REGISTRY);
  const scorecards=report.scorecards||{};
  const familyKeys=['technical_seo','content_quality','accessibility','security_privacy'];
  const familyTips={
    technical_seo:'HTTP, tarama, robots, sitemap, canonical, indexleme, yönlendirme ve URL mimarisi.',
    content_quality:'Title/meta, başlık yapısı, içerik kapsamı, okunabilirlik, schema ve görsel içerik sinyalleri.',
    accessibility:'Alt metin, form label, landmark, tablo semantiği ve yardımcı teknoloji uyumu.',
    security_privacy:'HTTPS, mixed content, güvenlik başlıkları, cookie/tracker ve gizlilik sinyalleri.'
  };
  const familyCards=familyKeys.map(key=>{
    const card=scorecards[key]||{label:key.replaceAll('_',' '),score:'-',critical:0,warning:0,manual_review:0};
    return metricCard(card.label,card.score,severityFromNumber(card.score,80,60),familyTips[key],`Kritik ${esc(card.critical||0)} · Uyarı ${esc(card.warning||0)} · Manuel ${esc(card.manual_review||0)}`);
  }).join('');
  const decisionCards=[
    metricCard('Yayın Kararı', report.publish_status||'-', textSeverity(report.publish_status||''), 'Teknik bloklayıcılar ve SEO/İndeksleme skoru üzerinden oluşturulan karar.', `Risk: ${esc(report.risk_level||'-')}`),
    metricCard('Bloklayıcı', safeRows(report.blocking_issues).length, inverseSeverity(safeRows(report.blocking_issues).length,0,1), 'Skordan bağımsız olarak yayın kararını engelleyebilen nesnel teknik sorunlar.', safeRows(report.blocking_issues).slice(0,3).map(esc).join(' · ')||'Yok'),
    metricCard('Skor Güveni', report.score_confidence||'-', report.score_confidence==='yüksek'?'good':report.score_confidence==='orta'?'warning':'neutral', 'Tarama kapsamına göre puanların güven düzeyi.'),
    metricCard('Genel Özet', report.health_score??'-', severityFromNumber(report.health_score??0,80,60), 'Dört skorun eşit ortalaması yalnız eski raporlarla uyumluluk için tutulur; ana karar dört ayrı skordur.', 'Uyumluluk özeti')
  ].join('');
  const cardsCrawl=[
    metricCard('Taranan URL',g.crawl_url_count??pages.length,severityFromNumber(g.crawl_url_count??pages.length,1,1),'Tarama sırasında ziyaret edilen URL adedi'),
    metricCard('Keşfedilen URL',g.crawl_discovered_count??'-','neutral','Crawler tarafından keşfedilen toplam URL adedi'),
    metricCard('Indexlenebilir',indexableCount,severityFromNumber(indexableCount,1,1),'200 dönen ve noindex sinyali taşımayan sayfa sayısı'),
    metricCard('Tarama hatası',g.crawl_fetch_errors??0,inverseSeverity(g.crawl_fetch_errors??0,0,1),'Fetch sırasında hata veren URL sayısı'),
    metricCard('Kuyruk Tepe',g.crawl_queue_peak??0,'neutral','Tarama sırasında kuyruğun gördüğü en yüksek URL sayısı')
  ].join('');
  const cardsControls=[
    metricCard('Tanımlı Kontrol',totalControls,'neutral','Registry içindeki toplam kontrol sayısı',`Aktif ${activeDefined} · Kapalı ${disabledDefined}`),
    metricCard('Çalışan Kontrol',allControlCounts.checked,severityFromNumber(allControlCounts.checked,activeDefined*.8,activeDefined*.5),'Bu taramada gerçekten çalışan aktif kontrol adedi'),
    metricCard('Geçen kontrol',allControlCounts.pass,'good','Temiz geçen aktif kontrol adedi'),
    metricCard('Aktif Bulgu',activeIssues,inverseSeverity(activeIssues,0,1),'En az bir kayıt üreten bulgu grubu'),
    metricCard('Manuel / Ölçüm',`${report.manual_reviews||0}/${report.measurements||0}`,'neutral','Skoru düşürmeyen manuel inceleme ve salt ölçüm sonuçları')
  ].join('');
  const cardsQuality=[
    metricCard('A11Y Skor',scorecards.accessibility?.score??g.accessibility_avg_score??'-',severityFromNumber(scorecards.accessibility?.score??g.accessibility_avg_score??0,80,60),'Ayrı Erişilebilirlik skoru'),
    metricCard('Ort. İçerik Kelimesi',average(pages.map(p=>p.word_count_main||0)),'neutral','Salt ölçüm; tek başına thin content veya kalite hatası değildir.'),
    metricCard('Düşük Kapsam Sinyali',pages.filter(p=>p.low_content_signal).length,'neutral','Sayfa türüne göre belirlenen eşiğin altında kalan manuel inceleme adayları.'),
    metricCard('Tekrar İncelemesi',pages.filter(p=>p.keyword_stuffing_risk).length,'neutral','Sabit yüzde yerine n-gram, art arda tekrar ve alan yoğunluğu sinyalleri.'),
    metricCard('URL Encoding',pages.filter(p=>p.url_encoding_issue).length,inverseSeverity(pages.filter(p=>p.url_encoding_issue).length,0,1),'Türkçe karakter değil; bozuk percent encoding veya Unicode normalizasyon sorunu.')
  ].join('');
  const explainCards=renderLegendGrid([
    legendCard('Sonuç sertliği',[
      '<strong>Kritik:</strong> nesnel ve bloklayıcı teknik arıza.',
      '<strong>Uyarı:</strong> doğrulanmış, düzeltilmesi gereken problem.',
      '<strong>Manuel inceleme:</strong> sezgisel sinyal; otomatik hüküm değildir.',
      '<strong>Ölçüm:</strong> problem iddiası taşımaz ve puanı düşürmez.'
    ]),
    legendCard('Dört skor',[
      '<strong>SEO ve İndeksleme:</strong> tarama ve görünürlük altyapısı.',
      '<strong>İçerik Kalitesi:</strong> on-page ve içerik sinyalleri.',
      '<strong>Erişilebilirlik:</strong> kullanıcı ve yardımcı teknoloji uyumu.',
      '<strong>Güvenlik ve Gizlilik:</strong> SEO’dan bağımsız güvenlik katmanı.'
    ])
  ]);
  const pageRows=pages.map(p=>{
    const http=statusCodeRule(p.status_code),depth=depthRule(p.depth),t=titleLenRule(p.title_length,p),m=metaLenRule(p.meta_description_length,p),soft=p.soft_404_likely?badgeObj('error','Şüpheli',p.soft_404_reason||'Soft 404 sinyali'):badgeObj('good','Temiz','Soft 404 sinyali yok'),schema=schemaRule(p.schema_jsonld_count,p.schema_microdata_count),ttfb=ttfbRule(p.load_time_ms);
    const crawlStatus=p.crawl_status==='error'?badgeObj('error',p.crawl_error_type||'error',p.crawl_error_detail||p.notes||'Crawl hatası'):badgeObj('measurement',p.crawl_source||'fetched',`Tarama kaynağı · Fetch: ${p.crawl_fetch_ms??p.load_time_ms??'-'} ms`);
    const contentStatus=p.low_content_signal?'manual_review':'measurement';
    return {'URL':linkObj(p.final_url||p.url),'CRAWL':crawlStatus,'HTTP':metricObj(http.label,http.status,http.tip),'DEPTH':metricObj(p.depth,depth.status,depth.tip),'TITLE':valueBadgeObj(p.title_length||0,t.status,t.label,t.tip),'META':valueBadgeObj(p.meta_description_length||0,m.status,m.label,m.tip),'WORDS':metricObj(p.word_count_main||0,'measurement',`Sayfa türü: ${p.page_type||'generic'} · inceleme eşiği: ${p.content_word_floor||'-'}`),'KAPSAM':badgeObj(contentStatus,p.low_content_signal?'İncele':'Ölçüm',p.low_content_signal?'Sayfa türüne göre düşük kapsam sinyali':'Kelime sayısı problem iddiası değildir.'),'SOFT 404':soft,'SCHEMA':valueBadgeObj((p.schema_jsonld_count||0)+(p.schema_microdata_count||0),schema.status,schema.label,'Yalnız sayfa türüne uygun schema bağlamında yorumlanır.'),'TTFB':metricObj(p.load_time_ms??'-',ttfb.status,ttfb.tip)};
  });
  let html='';
  html+=`<div id="ozetViews"></div><details class="ozet-more"><summary>Ayrıntılı metrikler ve yorumlama rehberi</summary>`;
  html+=`<div class="section slim-section"><div class="section-head"><h2>Karar ve Güven</h2></div><div class="metric-grid metric-grid-4">${decisionCards}</div></div>`;
  html+=`<div class="section slim-section"><div class="section-head"><h2>Tarama Özeti</h2></div><div class="metric-grid">${cardsCrawl}</div></div>`;
  html+=`<div class="section slim-section"><div class="section-head"><h2>Kontrol Çalışma Durumu</h2></div><div class="metric-grid">${cardsControls}</div></div>`;
  html+=`<div class="section slim-section"><div class="section-head"><h2>Kalite Sinyalleri</h2></div><div class="metric-grid">${cardsQuality}</div></div>`;
  html+=`<div class="section slim-section"><div class="section-head"><h2>Yorumlama Rehberi</h2></div>${explainCards}</div>`;
  html+=`</details>`;
  const _dc=document.getElementById('dashboardContent'); _dc.className='dashboard-content'; _dc.innerHTML=html;
  renderViewInto('ozetViews','overview');
}

function renderAudit(){
  const d=state.data; if(!d) return;
  const pages=d.pages||[]; const links=d.links||[]; const linkAgg=buildLinkAgg(links);
  const orphanSet=issueUrlSet('orphan_pages');
  let title='', note='', columns=[], rows=[], legends='';
  if(state.auditSub==='discovery'){
    title='Keşif gezgini';
    note='Erişim, sitemap, orphan ve temel keşif sinyalleri burada toplanır.';
    legends = renderLegendGrid([
      legendCard('Keşif mantığı', [
        'Sitemap kaynaklı orphan tespiti ile gerçek orphan aynı şey değildir.',
        'Harici URL kaynakları, loglar ve GSC olmadan discovery kısmı yine de sınırlıdır.'
      ])
    ]);
    columns=['URL','CRAWL','HTTP','INDEXABILITY','ORPHAN','SITEMAP','DEPTH','REDIRECTS','DETAIL'];
    rows=pages.map(p=>{
      const idx=indexabilityMeta(p), orphan = orphanSet.has(String(p.final_url||p.url));
      const cr=p.crawl_status==='error'?badgeObj('error',p.crawl_error_type||'error',p.crawl_error_detail||p.notes||'Crawl hatası'):badgeObj('good',p.crawl_source||'fetched',`Fetch: ${p.crawl_fetch_ms ?? p.load_time_ms ?? '-'} ms`);
      return {'URL':linkObj(p.final_url||p.url),'CRAWL':cr,'HTTP':metricObj(p.status_code??'-',statusCodeRule(p.status_code).status,statusCodeRule(p.status_code).tip),'INDEXABILITY':badgeObj(idx.status,idx.label,idx.tip),'ORPHAN':badgeObj(orphan?'warning':'good', orphan?'Sitemap-only':'Bağlı', orphan?'Sitemap içinde ama iç link almıyor.':'İç link veya crawl izi var.'),'SITEMAP':badgeObj((d.general?.sitemap_status||'').toLowerCase().includes('bul')?'good':'warning', d.general?.sitemap_status||'-', 'Sitemap genel durumu'),'DEPTH':metricObj(p.depth,depthRule(p.depth).status,depthRule(p.depth).tip),'REDIRECTS':metricObj(p.redirect_chain_hops||0,(p.redirect_chain_hops||0)>1?'warning':'good',p.redirect_chain||'Yönlendirme zinciri yok'),'DETAIL':compactCell([`<strong>Canonical</strong> ${esc(p.canonical_target_url||p.canonical||'—')}`,`<strong>Params</strong> ${esc(p.query_param_count||0)} · <strong>Track</strong> ${esc(p.has_tracking_params?'yes':'no')}`],'Discovery detayları')};
    });
  } else if(state.auditSub==='segments'){
    title='Segment gezgini';
    note='Manuel proje segmentleri + otomatik dizin, HTTP, derinlik ve sayfa tipi segmentleri. Büyük sitede hangi bölüm riskli hızlı gösterir.';
    const segReport=(d.report?.segment_explorer)||{};
    const facets=segReport.facets||{};
    legends = renderLegendGrid([
      legendCard('Segment mantığı', [
        'Proje içindeki manuel segmentler öncelikli gösterilir.',
        'Otomatik segmentler dizin, HTTP sınıfı, derinlik, indexability ve sayfa tipi üzerinden oluşur.',
        'Sağlık ipucu, segment içindeki kritik/uyarı/bilgi yoğunluğundan hesaplanan hızlı karar sinyalidir.'
      ]),
      legendCard('Facet özeti', [
        `Status: <strong>${esc(JSON.stringify(facets.status||{}))}</strong>`,
        `Indexability: <strong>${esc(JSON.stringify(facets.indexability||{}))}</strong>`,
        `Types: <strong>${esc(JSON.stringify(facets.types||{}))}</strong>`
      ])
    ]);
    columns=['SEGMENT','SOURCE','PAGES','HEALTH','ERROR','WARNING','NOTICE','INDEXABLE','NON-2XX','AVG DEPTH','AVG WORDS','TOP ISSUE'];
    rows=safeRows(segReport.segments).map(seg=>({
      'SEGMENT': textObj(seg.name||seg.id||'-', seg.note||seg.value||''),
      'SOURCE': badgeObj(seg.source==='manual'?'good':'notice', seg.source||'-', seg.mode||'-'),
      'PAGES': metricObj(seg.page_count||0, (seg.page_count||0)>0?'good':'unknown', 'Segmentteki URL sayısı'),
      'HEALTH': valueBadgeObj(seg.health_hint??'-', (seg.health_hint??100)>=80?'good':(seg.health_hint??100)>=60?'notice':'warning', seg.health_hint??'-', 'Segment bazlı hızlı sağlık sinyali'),
      'ERROR': metricObj(seg.errors||0, (seg.errors||0)>0?'error':'good', 'Segment içi error issue satırları'),
      'WARNING': metricObj(seg.warnings||0, (seg.warnings||0)>0?'warning':'good', 'Segment içi warning issue satırları'),
      'NOTICE': metricObj(seg.notices||0, (seg.notices||0)>0?'notice':'good', 'Segment içi notice issue satırları'),
      'INDEXABLE': metricObj(seg.indexable||0, 'good', 'Indexlenebilir URL'),
      'NON-2XX': metricObj(seg.non_2xx||0, (seg.non_2xx||0)>0?'warning':'good', '2xx dışı URL'),
      'AVG DEPTH': metricObj(seg.avg_depth??0, (seg.avg_depth||0)>3?'warning':'good', 'Ortalama crawl derinliği'),
      'AVG WORDS': metricObj(seg.avg_words??0, (seg.avg_words||0)<250?'warning':'good', 'Ortalama ana gövde kelime sayısı'),
      'TOP ISSUE': textObj(seg.top_issue_code||'-')
    }));
  } else if(state.auditSub==='compare'){
    title='Tarama karşılaştırma';
    note='Önceki tarama ile mevcut tarama arasındaki sayfa, bulgu ve segment farkları. history_compare alanını daha ayrıntılı hale getirir.';
    const cmp=(d.report?.crawl_comparison_v2)||{};
    const issueRows=safeRows(cmp.issue_deltas).slice(0,80).map(x=>({'CODE':textObj(x.code||'-'),'ÖNCE':x.before??0,'ŞİMDİ':x.after??0,'DELTA':badgeObj((x.delta||0)>0?'warning':(x.delta||0)<0?'good':'notice', x.delta??0, (x.delta||0)>0?'Artış':'Azalış / değişim')}));
    const segRows=safeRows(cmp.segment_deltas).slice(0,80).map(x=>({'SEGMENT':textObj(x.name||x.segment_id||'-'),'PAGES':`${x.pages_before??0} → ${x.pages_after??0}`,'PAGE Δ':x.page_delta??0,'ERROR Δ':badgeObj((x.error_delta||0)>0?'error':(x.error_delta||0)<0?'good':'notice', x.error_delta??0, 'Segment error değişimi'),'WARNING Δ':badgeObj((x.warning_delta||0)>0?'warning':(x.warning_delta||0)<0?'good':'notice', x.warning_delta??0, 'Segment warning değişimi')}));
    legends = renderLegendGrid([
      legendCard('Karşılaştırma özeti', [
        `Önceki: <strong>${esc(cmp.previous_finished_at||'Yok')}</strong>`,
        `Skor: <strong>${esc(cmp.health_score_before??'-')}</strong> → <strong>${esc(cmp.health_score_after??'-')}</strong>`,
        `Eklenen: <strong>${esc(cmp.page_added??0)}</strong> · Kaldırılan: <strong>${esc(cmp.page_removed??0)}</strong> · Değişen: <strong>${esc(cmp.page_changed??0)}</strong>`
      ])
    ]);
    columns=['URL','CHANGES','HTTP','TITLE BEFORE','TITLE AFTER','FIELDS'];
    rows=safeRows(cmp.page_changes).slice(0,200).map(x=>({
      'URL':linkObj(x.url||''),
      'CHANGES':metricObj(x.change_count||0,(x.change_count||0)>0?'warning':'good','Değişen alan sayısı'),
      'HTTP':`${esc(x.status_before??'-')} → ${esc(x.status_after??'-')}`,
      'TITLE BEFORE':textObj(x.title_before||'-'),
      'TITLE AFTER':textObj(x.title_after||'-'),
      'FIELDS':textObj(safeRows(x.changes).map(c=>c.field).join(', ')||'-')
    }));
    const topTables=`${legends}<div class="section"><div class="section-head"><h2>Bulgu değişimleri</h2><div class="mini">Bulgu kodu bazında önce/şimdi farkı</div></div>${issueRows.length?renderTable('compare_issues',['CODE','ÖNCE','ŞİMDİ','DELTA'], issueRows):'<div class="mini">Bulgu farkı yok veya önceki tarama bulunamadı.</div>'}</div><div class="section"><div class="section-head"><h2>Segment değişimleri</h2><div class="mini">Segment bazında sayfa/kritik/uyarı farkı</div></div>${segRows.length?renderTable('compare_segments',['SEGMENT','PAGES','PAGE Δ','ERROR Δ','WARNING Δ'], segRows):'<div class="mini">Segment farkı yok.</div>'}</div>`;
    legends=topTables;
  } else if(state.auditSub==='rendered'){
    title='Render edilmiş HTML gezgini';
    note='Ham HTML ile Playwright/Chromium render sonrası DOM farkları. Varsayılan kapalıdır; compare veya discover modunda veri üretir.';
    legends = renderLegendGrid([
      legendCard('Render modu neyi gösterir?', [
        '<strong>Compare</strong> sadece ham/render farkını ölçer.',
        '<strong>Discover</strong> render sonrası oluşan ek iç linkleri de kuyruğa ekler.',
        'Playwright/Chromium kurulu değilse ham HTML analizi çalışmaya devam eder.'
      ])
    ]);
    columns=['URL','STATUS','MS','TITLE','H1','META','CANONICAL','ROBOTS','Δ WORDS','Δ LINKS','EXTRA INTERNAL','SAMPLE'];
    rows=pages.map(p=>{
      const status = p.render_status==='ok' ? badgeObj(p.render_body_changed_likely?'warning':'good', p.render_body_changed_likely?'Fark var':'OK', `Rendered DOM ölçüldü. ${p.render_error||''}`) : badgeObj(p.render_status==='error'?'warning':p.render_status==='not_run'?'unknown':'notice', p.render_status||'not_run', p.render_error||'Render çalışmadı/atlanmış olabilir.');
      const title = badgeObj(p.render_title_changed?'warning':'good', p.render_title_changed?'Değişti':'Sabit', p.render_title_changed?`Raw: ${p.raw_title||p.title||'-'} / Rendered: ${p.rendered_title||'-'}`:'Title farkı yok');
      const h1 = badgeObj(p.render_h1_changed?'warning':'good', p.render_h1_changed?'Değişti':'Sabit', 'H1 raw/render karşılaştırması');
      const meta = badgeObj(p.render_meta_description_changed?'notice':'good', p.render_meta_description_changed?'Değişti':'Sabit', 'Meta description raw/render karşılaştırması');
      const canon = badgeObj(p.render_canonical_changed?'error':'good', p.render_canonical_changed?'Değişti':'Sabit', 'Canonical JS ile değişmemeli');
      const robots = badgeObj(p.render_robots_changed?'error':'good', p.render_robots_changed?'Değişti':'Sabit', 'Robots meta JS ile değişmemeli');
      const deltaStatus = Math.abs(p.render_text_word_delta||0)>=80 || Math.abs(p.render_text_word_delta_pct||0)>=40 ? 'warning':'good';
      return {'URL':linkObj(p.final_url||p.url),'STATUS':status,'MS':metricObj(p.render_ms??'-',(p.render_ms||0)>3000?'warning':'good','Render süresi'),'TITLE':title,'H1':h1,'META':meta,'CANONICAL':canon,'ROBOTS':robots,'Δ WORDS':metricObj(p.render_text_word_delta||0,deltaStatus,`Δ% ${p.render_text_word_delta_pct||0}`),'Δ LINKS':metricObj(p.render_links_delta||0,Math.abs(p.render_links_delta||0)>10?'notice':'good','Toplam link farkı'),'EXTRA INTERNAL':metricObj(p.render_extra_internal_links||0,(p.render_extra_internal_links||0)>0?'notice':'good','Render sonrası oluşan ek iç link'),'SAMPLE':textObj(p.render_extra_internal_link_sample||'-',p.rendered_text_snippet||p.render_extra_internal_link_sample||'-')};
    });
  } else if(state.auditSub==='a11y'){
    title='Erişilebilirlik (WCAG) gezgini';
    note='Static mod ham HTML üzerinde; rendered mod gerçek Chromium DOM/CSS ölçümleriyle kontrast, tap target ve gizli focusable öğeleri de yakalar.';
    legends = renderLegendGrid([
      legendCard('A11y modları', [
        '<strong>Static:</strong> Ham HTML üzerinden hızlı erişilebilirlik sinyali üretir.',
        '<strong>Render modu:</strong> Playwright/Chromium gerekir; CSS ile oluşan kontrast, tap target ve görünürlük sorunlarını daha iyi yakalar.',
        'Bu test axe-core yerine yerleşik deterministik kontrol setidir; uzman WCAG denetiminin yerine değil ön tarama yerine geçer.'
      ])
    ]);
    columns=['URL','SCORE','SOURCE','ERRORS','WARNINGS','NAMES','DOC/ARIA','LANDMARK','TABLE/IFRAME','RENDER UI','SUMMARY'];
    rows=pages.map(p=>{
      const score=Number(p.accessibility_score||0);
      const st=score>=90?'good':score>=80?'notice':'warning';
      const names=(p.a11y_empty_links||0)+(p.a11y_buttons_missing_name||0)+(p.a11y_inputs_missing_name||0);
      const doc=(p.a11y_missing_lang?1:0)+(p.a11y_duplicate_ids||0)+(p.a11y_aria_reference_issues||0);
      const lm=(p.a11y_missing_main?1:0)+(p.a11y_multiple_main?1:0)+(p.a11y_heading_skip_count||0)+(p.skip_link_found?0:1);
      const tbl=(p.tables_missing_headers||0)+(p.a11y_tables_missing_caption||0)+(p.a11y_iframes_missing_title||0);
      const ui=(p.a11y_tap_target_issues||0)+(p.low_contrast_flags||0)+(p.a11y_focusable_hidden||0);
      return {'URL':linkObj(p.final_url||p.url),'SCORE':valueBadgeObj(score,st,score,`A11y score · mode ${p.accessibility_mode||'-'}`),'SOURCE':badgeObj(p.accessibility_source==='rendered'?'good':'notice',p.accessibility_source||'raw','Analiz kaynağı'),'ERRORS':metricObj(p.accessibility_error_count||0,(p.accessibility_error_count||0)>0?'error':'good','Error sayısı'),'WARNINGS':metricObj(p.accessibility_warning_count||0,(p.accessibility_warning_count||0)>0?'warning':'good','Warning sayısı'),'NAMES':metricObj(names,names>0?'error':'good',`Link ${p.a11y_empty_links||0} · Button ${p.a11y_buttons_missing_name||0} · Input ${p.a11y_inputs_missing_name||0}`),'DOC/ARIA':metricObj(doc,doc>0?'warning':'good',`Lang:${p.a11y_missing_lang?'yok':'var'} · DupID:${p.a11y_duplicate_ids||0} · ARIA:${p.a11y_aria_reference_issues||0}`),'LANDMARK':metricObj(lm,lm>0?'notice':'good',`Main:${p.a11y_missing_main?'yok':'var'} · multi:${p.a11y_multiple_main?'evet':'hayır'} · Hskip:${p.a11y_heading_skip_count||0}`),'TABLE/IFRAME':metricObj(tbl,tbl>0?'notice':'good',`TH:${p.tables_missing_headers||0} · Caption:${p.a11y_tables_missing_caption||0} · Iframe:${p.a11y_iframes_missing_title||0}`),'RENDER UI':metricObj(ui,ui>0?'warning':'good',`Tap:${p.a11y_tap_target_issues||0} · Contrast:${p.low_contrast_flags||0} · Hidden:${p.a11y_focusable_hidden||0}`),'SUMMARY':textObj(p.a11y_issue_summary||'-',p.a11y_issue_summary||'-')};
    });
  } else if(state.auditSub==='indexability'){
    title='İndeksleme gezgini';
    note='Noindex, canonical hedefleri, soft 404 ve hreflang/indexability sinyalleri görünür hale getirildi.';
    columns=['URL','HTTP','INDEXABILITY','ROBOTS','CANONICAL','TARGET','TARGET STATUS','SOFT 404','HREFLANG'];
    rows=pages.map(p=>{
      const idx=indexabilityMeta(p), rob=robotsRule(p.robots_meta||p.x_robots_tag), can=canonicalShortMeta(p);
      const targetStatus = p.canonical_target_status ? statusCodeRule(p.canonical_target_status) : {status:'unknown',label:'-',tip:'Canonical hedef durumu yok'};
      const hreflang = p.hreflang_count>0 ? {status:'good',label:String(p.hreflang_count),tip:'Hreflang satırı var'} : (p.multilingual_url ? {status:'warning',label:'0',tip:'Çok dilli URL yapısında hreflang yok'} : {status:'notice',label:'0',tip:'Tek dilli görünüm'});
      return {'URL':linkObj(p.final_url||p.url),'HTTP':metricObj(p.status_code??'-',statusCodeRule(p.status_code).status,statusCodeRule(p.status_code).tip),'INDEXABILITY':badgeObj(idx.status,idx.label,idx.tip),'ROBOTS':badgeObj(rob.status,rob.label,rob.tip),'CANONICAL':badgeObj(can.status,can.label,can.tip),'TARGET':textObj(p.canonical_target_url||p.canonical||'-',p.canonical_target_url||p.canonical||'-'),'TARGET STATUS':badgeObj(targetStatus.status,targetStatus.label,targetStatus.tip),'SOFT 404':badgeObj(p.soft_404_likely?'error':'good', p.soft_404_likely?'Şüpheli':'Temiz', p.soft_404_reason||'Soft 404 sinyali yok'),'HREFLANG':badgeObj(hreflang.status,hreflang.label,hreflang.tip)};
    });
  } else if(state.auditSub==='architecture'){
    title='Mimari gezgini';
    note='Derinlik, inlink, semantik yapı ve breadcrumb sinyalleri aynı tabloda.';
    columns=['URL','DEPTH','INLINKS','LINK PROFILE','LINK ZONES','SEMANTIC','BREADCRUMB','LANDMARKS','STATUS'];
    rows=pages.map(p=>{
      const depth=depthRule(p.depth), sem=semanticRule(p.semantic_html_score), landmark=landmarkMeta(p), overall=architectureHealthMeta(p);
      return {'URL':linkObj(p.final_url||p.url),'DEPTH':metricObj(p.depth, depth.status, depth.tip),'INLINKS':metricObj(p.inbound_internal_links||0, linkEquityMeta(p.inbound_internal_links,p.depth).status, linkEquityMeta(p.inbound_internal_links,p.depth).tip),'LINK PROFILE':compactCell([`<strong>İç</strong> ${esc(p.internal_links||0)} · <strong>Dış</strong> ${esc(p.external_links||0)}`, `<strong>U.In</strong> ${esc(p.unique_inbound_internal_links||0)} · <strong>U.Out</strong> ${esc(p.unique_outbound_internal_links||0)}`], 'İç/dış link ve unique link özeti'),'LINK ZONES':compactCell([`<strong>İçerik</strong> ${esc(p.content_internal_links||0)}`, `<strong>Nav</strong> ${esc(p.nav_internal_links||0)} · <strong>Header</strong> ${esc(p.header_internal_links||0)} · <strong>Footer</strong> ${esc(p.footer_internal_links||0)}`], 'İç linklerin konuma göre dağılımı'),'SEMANTIC':valueBadgeObj(p.semantic_html_score||0, sem.status, sem.label, sem.tip),'BREADCRUMB':yesNo(p.breadcrumb_found,'Var','Yok','notice', p.breadcrumb_schema_found ? 'Breadcrumb ve/veya BreadcrumbList schema bulundu.' : 'Breadcrumb bulundu.', 'Breadcrumb sinyali tespit edilmedi.'),'LANDMARKS':valueBadgeObj(landmark.label, landmark.status, statusLabel(landmark.status), landmark.tip),'STATUS':badgeObj(overall.status, overall.label, overall.tip)};
    });
  } else if(state.auditSub==='technical'){
    title='Teknik gezgini';
    note='Durum kodları, yönlendirmeler, canonical varyasyonları ve güvenlik başlıkları bir arada.';
    columns=['URL','HTTP','HTTPS','REDIRECTS','CANONICAL COUNT','X-ROBOTS','HSTS','CSP','XFO','REFPOL'];
    rows=pages.map(p=>{
      const http=statusCodeRule(p.status_code), redirects=(p.redirect_chain_hops||0)>1?'warning':'good';
      return {'URL':linkObj(p.final_url||p.url),'HTTP':metricObj(p.status_code??'-',http.status,http.tip),'HTTPS':yesNo(p.is_https,'Evet','Hayır','error'),'REDIRECTS':metricObj(p.redirect_chain_hops||0,redirects,p.redirect_chain||'Yönlendirme zinciri yok'),'CANONICAL COUNT':metricObj(p.canonical_count||0,(p.canonical_count||0)>1?'warning':'good',(p.canonical_count||0)>1?'Birden fazla canonical bulundu':'Canonical sayısı normal'),'X-ROBOTS':textObj(p.x_robots_tag||'-'),'HSTS':yesNo(p.hsts_found,'Var','Yok','notice'),'CSP':yesNo(p.csp_found,'Var','Yok','notice'),'XFO':yesNo(p.x_frame_options_found,'Var','Yok','notice'),'REFPOL':yesNo(p.referrer_policy_found,'Var','Yok','notice')};
    });
  } else if(state.auditSub==='contenthealth'){
    title='İçerik sağlığı gezgini';
    note='İnce içerik, okunabilirlik, güncellik, placeholder ve medyasız/metinsiz sayfa sinyalleri burada.';
    columns=['URL','MAIN WORDS','READABILITY','TEXT/HTML','FRESHNESS','PLACEHOLDER','IMAGE-ONLY','JS EMPTY','AUTHOR/PUBLISH'];
    rows=pages.map(p=>{
      const thin=thinMeta(p.word_count_main,p.page_type,p.content_word_floor,p.low_content_signal), read=readabilityMeta(p.readability_score), ratio=textRatioMeta(p.text_to_html_ratio), fresh=freshnessMeta(p.last_modified_age_days,p.last_modified);
      const placeholder = p.placeholder_content_found || p.lorem_ipsum_found;
      const authorPublish = (p.author_meta_found?1:0) + (p.publish_meta_found?1:0);
      return {'URL':linkObj(p.final_url||p.url),'MAIN WORDS':metricObj(p.word_count_main||0,thin.status,thin.tip),'READABILITY':valueBadgeObj(p.readability_score ?? '-', read.status, read.label, read.tip),'TEXT/HTML':valueBadgeObj(p.text_to_html_ratio ?? '-', ratio.status, ratio.label, ratio.tip, '%'),'FRESHNESS':badgeObj(fresh.status,fresh.label,fresh.tip),'PLACEHOLDER':badgeObj(placeholder?'warning':'good', placeholder?'Var':'Yok', placeholder?'Placeholder/lorem ipsum sinyali var':'Placeholder sinyali yok'),'IMAGE-ONLY':badgeObj(p.image_only_page?'warning':'good', p.image_only_page?'Evet':'Hayır', p.image_only_page?'Metin yerine ağırlıklı görsel yapı':'Metin sinyali mevcut'),'JS EMPTY':badgeObj(p.js_heavy_empty_body?'warning':'good', p.js_heavy_empty_body?'Risk':'Temiz', p.js_heavy_empty_body?'JS yoğun ve boş gövde riski':'Boş gövde riski görünmüyor'),'AUTHOR/PUBLISH':metricObj(authorPublish,authorPublish===2?'good':authorPublish===1?'notice':'warning','Yazar ve yayın tarihi meta sinyalleri')};
    });
  } else if(state.auditSub==='joomla'){
    title='Joomla / VF gezgini';
    note='Joomla article body, VF bileşen standardı, faq-auto, source01 ve mobil tablo işaretleri.';
    columns=['URL','JOOMLA','VF SCORE','BODY H1','MANUAL','VF COMPONENTS','ALERTS','FAQ AUTO','TABLES','INLINE STYLE'];
    rows=pages.map(p=>{
      const manualStatus=pickWorstStatus([p.manual_toc_in_body?'notice':'good',p.manual_source_heading_in_body?'notice':'good',p.manual_schema_in_body?'warning':'good',p.hero_image_in_body?'notice':'good']);
      const tableStatus=pickWorstStatus([(p.tables_missing_source01||0)>0?'notice':'good',(p.tables_missing_data_label||0)>0?'notice':'good']);
      const alertStatus=(p.vf_alert_accessibility_issues||0)>0?'warning':'good';
      const faqStatus=(p.faq_auto_malformed||false)?'warning':((p.faq_auto_count||0)>0?'good':'unknown');
      return {'URL':linkObj(p.final_url||p.url),'JOOMLA':badgeObj(p.joomla_detected?'good':'unknown',p.joomla_detected?'Tespit':'N/A',p.joomla_detected?'Joomla/VF sinyali var':'Joomla sinyali görünmüyor'),'VF SCORE':valueBadgeObj(p.joomla_vf_score??'-',(p.joomla_vf_score||100)>=85?'good':(p.joomla_vf_score||100)>=65?'notice':'warning',(p.joomla_vf_score??'-'),'Joomla/VF kural uyumu'),'BODY H1':metricObj(p.article_body_h1_count||0,(p.article_body_h1_count||0)>0?'warning':'good','Article body içinde H1 olmamalı'),'MANUAL':badgeObj(manualStatus,manualStatus==='good'?'Temiz':statusLabel(manualStatus),`TOC:${p.manual_toc_in_body?'var':'yok'} · Kaynak:${p.manual_source_heading_in_body?'var':'yok'} · Schema:${p.manual_schema_in_body?'var':'yok'} · Hero:${p.hero_image_in_body?'var':'yok'}`),'VF COMPONENTS':metricObj(p.vf_component_count||0,(p.vf_component_count||0)>30?'notice':'good','VF class/bileşen sayısı'),'ALERTS':badgeObj(alertStatus,`${p.vf_alert_accessibility_issues||0}/${p.vf_alert_count||0}`,alertStatus==='good'?'Alert erişilebilirlik sorunu yok':'role=note / aria-label eksikleri var'),'FAQ AUTO':badgeObj(faqStatus,(p.faq_auto_count||0)>0?`${p.faq_auto_question_count||0} soru`:'Yok',faqStatus==='warning'?'faq-auto yapısı hatalı veya 5 sorudan az':'faq-auto sinyali'),'TABLES':badgeObj(tableStatus,`${p.tables_missing_source01||0} src / ${p.tables_missing_data_label||0} label`, 'source01 ve data-label eksikleri'),'INLINE STYLE':metricObj(p.inline_style_count||0,(p.inline_style_count||0)>0?'notice':'good','Article body inline style sayısı')};
    });
  } else if(state.auditSub==='ux'){
    title='UX ve erişilebilirlik gezgini';
    note='Viewport, landmark, form label, contrast ve consent sinyalleri görünür.';
    columns=['URL','VIEWPORT','LANDMARKS','SKIP LINK','ARIA/ROLE','FORMS','CONTRAST','COOKIE CONSENT'];
    rows=pages.map(p=>{
      const acc=accessibilityRule(p.aria_count,p.role_count), land=landmarkMeta(p);
      const forms=(p.form_inputs||0)>0 ? ((p.form_label_issues||0)>0 ? {status:'warning',label:`${p.form_label_issues}/${p.form_inputs}`,tip:'Label eşleşme sorunları var.'} : {status:'good',label:`0/${p.form_inputs}`,tip:'Form alanlarında label sorunu görünmüyor.'}) : {status:'unknown',label:'N/A',tip:'Form alanı yok.'};
      const contrast=(p.low_contrast_flags||0)>0 ? {status:'warning',label:String(p.low_contrast_flags),tip:'Düşük kontrast şüphesi tespit edildi.'} : {status:'good',label:'0',tip:'Belirgin düşük kontrast sinyali yok.'};
      return {'URL':linkObj(p.final_url||p.url),'VIEWPORT':yesNo(p.viewport_found,'Var','Yok','error'),'LANDMARKS':valueBadgeObj(land.label,land.status,statusLabel(land.status),land.tip),'SKIP LINK':yesNo(p.skip_link_found,'Var','Yok','notice'),'ARIA/ROLE':valueBadgeObj((p.aria_count||0)+(p.role_count||0),acc.status,acc.label,acc.tip),'FORMS':badgeObj(forms.status,forms.label,forms.tip),'CONTRAST':badgeObj(contrast.status,contrast.label,contrast.tip),'COOKIE CONSENT':yesNo(p.cookie_consent_found,'Var','Yok','notice')};
    });
  } else {
    title='Link gezgini';
    note='İç link equity, anchor riski ve parametre riski bu görünümde gruplanır.';
    columns=['URL','INLINKS','EQUITY','CONTEXT MIX','ANCHOR RISK','PARAMETER RISK','BROKEN OUT','REDIRECTS'];
    rows=pages.map(p=>{
      const agg=linkAgg[p.final_url||p.url] || {};
      const eq=linkEquityMeta(p.inbound_internal_links,p.depth);
      const anchor=anchorRiskMeta(agg.total, agg.generic);
      const param=parameterRiskMeta(p);
      return {'URL':linkObj(p.final_url||p.url),'INLINKS':metricObj(p.inbound_internal_links||0, eq.status, eq.tip),'EQUITY':badgeObj(eq.status, eq.label, eq.tip),'CONTEXT MIX':compactCell([`<strong>İçerik</strong> ${esc(p.content_internal_links||0)}`, `<strong>Nav</strong> ${esc(p.nav_internal_links||0)} · <strong>Header</strong> ${esc(p.header_internal_links||0)} · <strong>Footer</strong> ${esc(p.footer_internal_links||0)}`], 'Context link vs template link dağılımı'),'ANCHOR RISK':badgeObj(anchor.status, anchor.label, anchor.tip),'PARAMETER RISK':badgeObj(param.status, param.label, param.tip),'BROKEN OUT':metricObj(agg.broken||0, (agg.broken||0)>0?'error':'good', (agg.broken||0)>0?'Bu sayfadan çıkan kırık iç linkler var.':'Bu sayfadan çıkan kırık iç link görünmüyor.'),'REDIRECTS':metricObj(p.redirect_chain_hops||0, (p.redirect_chain_hops||0)>1?'warning':'good', p.redirect_chain||'Redirect zinciri yok')};
    });
  }
  const tableHtml = `<div class="section"><div class="section-head"><h2>${title}</h2><div class="mini">${esc(note)}</div></div>${legends}${renderTable('audit_'+state.auditSub, columns, rows)}</div>`;
  document.getElementById('auditContent').innerHTML = renderAreaShell('audit', state.auditSub, title, note, tableHtml);
}

function renderSEO(){
  const d=state.data; if(!d) return; const pages=d.pages||[]; const images=d.images||[]; const kwConfigured=Boolean((d.settings?.target_keywords||'').trim());
  let columns=[], rows=[], title='', note='', legends='';
  if(state.seoSub==='onpage'){
    title='On-Page gezgini';
    note='Title, meta, H1, URL kalitesi ve stuffing riski bir arada gösterilir.';
    columns=['URL','TITLE','TITLE STATUS','META STATUS','H1 STATUS','H1↔TITLE','CONTENT FIT','KW DENSITY','URL RISK'];
    rows=pages.map(p=>{const t=titleLenRule(p.title_length,p),m=metaLenRule(p.meta_description_length,p),h1=h1Rule(p.h1_count);const hsim=toNum(p.h1_title_similarity)||0;const csim=toNum(p.title_content_similarity)||0;const dens=toNum(p.keyword_density_pct);const repeatStatus=p.keyword_stuffing_risk?'manual_review':'measurement';const urlRisk=p.url_encoding_issue?'warning':parameterRiskMeta(p).status;return {'URL':linkObj(p.final_url||p.url),'TITLE':textObj(p.title||'-',p.title||'-'),'TITLE LEN':valueBadgeObj(p.title_length||0,t.status,t.label,t.tip),'META LEN':valueBadgeObj(p.meta_description_length||0,m.status,m.label,m.tip),'H1':valueBadgeObj(p.h1_count||0,p.h1_count===0?'warning':'measurement',p.h1_count===0?'Eksik':'Ölçüm','Birden fazla H1 tek başına SEO arızası değildir.'),'H1↔TITLE':valueBadgeObj(hsim,hsim<0.5?'manual_review':'good',hsim<0.5?'İncele':'Uygun','Site adı hariç ortak kelime oranı; puanı düşürmez.'),'CONTENT FIT':valueBadgeObj(csim,csim<0.5?'manual_review':'good',csim<0.5?'İncele':'Uygun','Title kelimelerinin içerikte geçme oranı; puanı düşürmez.'),'REPETITION':valueBadgeObj(p.repetition_risk_score??0,repeatStatus,p.keyword_stuffing_risk?'İncele':'Ölçüm',textList(p.repetition_reasons)||'Sabit yüzde eşiği kullanılmaz.'),'KW DENSITY':valueBadgeObj(dens===null?'-':dens,'measurement','Ölçüm','Yoğunluk tek başına stuffing kararı üretmez.'),'URL RISK':badgeObj(urlRisk,urlRisk==='good'?'Temiz':statusLabel(urlRisk),p.url_encoding_reason||'Parametre veya encoding/normalizasyon sinyali')};});
  } else if(state.seoSub==='head'){
    title='Head etiketleri gezgini';
    note='Head alanındaki temel sinyaller ve canonical/robots ilişkisi tek satırda özetlenir.';
    columns=['URL','CANONICAL','ROBOTS','VIEWPORT','CHARSET','SOCIAL META','LANG SIGNAL','NON-SELF','PAGINATION'];
    rows=pages.map(p=>{const can=canonicalShortMeta(p), rob=robotsRule(p.robots_meta), social=socialMetaMeta(p), lang=contentLanguageRule(p.content_language,p.lang_attr); const pag=p.has_pagination ? {status:'notice',label:'Var',tip:`Prev: ${p.pagination_prev||'-'} · Next: ${p.pagination_next||'-'}`} : {status:'unknown',label:'N/A',tip:'Pagination sinyali yok'}; return {'URL':linkObj(p.final_url||p.url),'CANONICAL':badgeObj(can.status,can.label,can.tip),'ROBOTS':badgeObj(rob.status,rob.label,rob.tip),'VIEWPORT':yesNo(p.viewport_found,'Var','Yok','error','Viewport meta bulundu','Viewport meta eksik'),'CHARSET':yesNo(p.charset_found,'Var','Yok','warning','Charset bulundu','Charset tespit edilemedi'),'SOCIAL META':badgeObj(social.status,social.label,social.tip),'LANG SIGNAL':badgeObj(lang.status,lang.label,lang.tip),'NON-SELF':badgeObj(p.non_self_canonical?'warning':'good',p.non_self_canonical?'Farklı hedef':'Self',p.non_self_canonical?`Canonical: ${p.canonical_target_url||'-'}`:'Self-canonical veya eşdeğer'),'PAGINATION':badgeObj(pag.status,pag.label,pag.tip)};});
  } else if(state.seoSub==='internal'){
    title='Internal Linking';
    note='İç link equity, anchor dağılımı ve discovery sinyalleri iç link perspektifiyle gösterilir.';
    const linkAgg=buildLinkAgg(d.links||[]);
    columns=['URL','INLINKS','EQUITY','CONTEXT MIX','ANCHOR RISK','BROKEN OUT','ORPHAN','BREADCRUMB'];
    const orphanSet=issueUrlSet('orphan_pages');
    rows=pages.map(p=>{const agg=linkAgg[p.final_url||p.url] || {}; const eq=linkEquityMeta(p.inbound_internal_links,p.depth); const anchor=anchorRiskMeta(agg.total, agg.generic); const orphan = orphanSet.has(String(p.final_url||p.url)); return {'URL':linkObj(p.final_url||p.url),'INLINKS':metricObj(p.inbound_internal_links||0, eq.status, eq.tip),'EQUITY':badgeObj(eq.status, eq.label, eq.tip),'CONTEXT MIX':compactCell([`<strong>İçerik</strong> ${esc(p.content_internal_links||0)}`, `<strong>Nav</strong> ${esc(p.nav_internal_links||0)} · <strong>Header</strong> ${esc(p.header_internal_links||0)} · <strong>Footer</strong> ${esc(p.footer_internal_links||0)}`], 'Context link vs template link dağılımı'),'ANCHOR RISK':badgeObj(anchor.status, anchor.label, anchor.tip),'BROKEN OUT':metricObj(agg.broken||0, (agg.broken||0)>0?'error':'good', (agg.broken||0)>0?'Bu sayfadan çıkan kırık iç linkler var.':'Kırık iç link görünmüyor.'),'ORPHAN':badgeObj(orphan?'warning':'good', orphan?'Sitemap-only':'Bağlı', orphan?'İç link almıyor olabilir':'İç link alıyor'),'BREADCRUMB':yesNo(p.breadcrumb_found,'Var','Yok','notice')};});
  } else if(state.seoSub==='content'){
    title='İçerik gezgini';
    note='Kelime kapsamı, okunabilirlik, tazelik, placeholder ve boş gövde sinyalleri birlikte değerlendirilir.';
    columns=['URL','MAIN WORDS','TOTAL WORDS','THIN STATUS','READABILITY','TEXT/HTML','FRESHNESS','DETAIL'];
    rows=pages.map(p=>{const thin=thinMeta(p.word_count_main,p.page_type,p.content_word_floor,p.low_content_signal), read=readabilityMeta(p.readability_score), fresh=freshnessMeta(p.last_modified_age_days,p.last_modified), ratio=textRatioMeta(p.text_to_html_ratio); return {'URL':linkObj(p.final_url||p.url),'MAIN WORDS':metricObj(p.word_count_main||0,thin.status,thin.tip),'TOTAL WORDS':textObj(p.word_count_total||0),'THIN STATUS':badgeObj(thin.status,thin.label,thin.tip),'READABILITY':valueBadgeObj(p.readability_score ?? '-', read.status, read.label, read.tip),'TEXT/HTML':valueBadgeObj(p.text_to_html_ratio ?? '-', ratio.status, ratio.label, ratio.tip, '%'),'FRESHNESS':badgeObj(fresh.status, fresh.label, fresh.tip),'DETAIL':compactCell([`<strong>Benzersiz</strong> ${esc(p.unique_word_count||0)} · <strong>Cümle</strong> ${esc(p.sentence_count||0)}`, `<strong>Placeholder</strong> ${esc((p.placeholder_content_found||p.lorem_ipsum_found)?'yes':'no')} · <strong>JS Empty</strong> ${esc(p.js_heavy_empty_body?'yes':'no')}`, `${badgeHtml(p.image_only_page?'warning':'good', p.image_only_page?'Yalnız görsel':'Metin var', 'Metin/görsel dengesi')}`], 'İkincil içerik metrikleri')};});
  } else if(state.seoSub==='sources'){
    title='Source / Accuracy gezgini';
    note='Kaynakça, atıf, resmi/akademik kaynak ve YMYL doğruluk riskleri.';
    columns=['URL','YMYL','SOURCE SECTION','CITATIONS','OFFICIAL','ACADEMIC','WEAK','SOURCE SCORE','CITATION FIT'];
    rows=pages.map(p=>{
      const score=p.source_quality_score||0;
      const scoreStatus=score>=60?'good':score>=30?'notice':'warning';
      const fitStatus=p.citation_without_sources?'warning':p.sources_without_citation?'notice':'good';
      return {'URL':linkObj(p.final_url||p.url),'YMYL':badgeObj(p.ymyl_risk?'warning':'good',p.ymyl_risk?'Riskli konu':'Normal',p.ymyl_risk?'Sağlık/mevzuat/finans/kamu desteği vb. sinyal':'YMYL sinyali zayıf'),'SOURCE SECTION':yesNo(p.source_section_found,'Var','Yok',p.ymyl_risk?'warning':'notice'),'CITATIONS':metricObj(p.citation_count||0,(p.citation_count||0)>0?'good':(p.ymyl_risk?'warning':'notice'),'Metin içi atıf sinyali'),'OFFICIAL':metricObj(p.official_source_links||0,(p.official_source_links||0)>0?'good':(p.ymyl_risk?'warning':'notice'),'Resmi kaynak linkleri'),'ACADEMIC':metricObj(p.academic_source_links||0,(p.academic_source_links||0)>0?'good':'notice','Akademik kaynak linkleri'),'WEAK':metricObj(p.weak_source_links||0,(p.weak_source_links||0)>0?'notice':'good','Zayıf kaynak linkleri'),'SOURCE SCORE':valueBadgeObj(score,scoreStatus,score,'Kaynak güven skoru'),'CITATION FIT':badgeObj(fitStatus,fitStatus==='good'?'Uyumlu':statusLabel(fitStatus),p.citation_without_sources?'Atıf var kaynak listesi yok':p.sources_without_citation?'Kaynak var atıf yok':'Atıf/kaynak sinyali dengeli')};
    });
  } else if(state.seoSub==='trust'){
    title='E-E-A-T ve güven gezgini';
    note='Deneyim/uzmanlık/otorite/güven sinyalleri: yazar, tarih, profil, hakkımızda, iletişim, kaynak kalitesi.';
    columns=['URL','E-E-A-T SCORE','AUTHOR','PROFILE','PUBLISH','ABOUT','CONTACT','PRIVACY','TRUST SIGNALS','YMYL'];
    rows=pages.map(p=>{
      const score=p.eeat_score||0;
      const scoreStatus=score>=70?'good':score>=45?'notice':'warning';
      return {'URL':linkObj(p.final_url||p.url),'E-E-A-T SCORE':valueBadgeObj(score,scoreStatus,score,'Deterministik güven sinyal skoru'),'AUTHOR':badgeObj(p.author_meta_found?'good':'notice',p.author_meta_found?'Var':'Yok',p.author_meta||'Author meta/yazar sinyali yok'),'PROFILE':yesNo(p.author_profile_link_found,'Var','Yok','notice'),'PUBLISH':badgeObj(p.publish_meta_found?'good':'notice',p.publish_meta_found?'Var':'Yok',p.publish_date||'Yayın/güncelleme tarihi yok'),'ABOUT':yesNo(p.about_link_found,'Var','Yok','notice'),'CONTACT':yesNo(p.contact_link_found,'Var','Yok','notice'),'PRIVACY':yesNo(p.privacy_link_found,'Var','Yok','notice'),'TRUST SIGNALS':metricObj(p.trust_signals_count||0,(p.trust_signals_count||0)>=4?'good':(p.trust_signals_count||0)>=2?'notice':'warning','Toplam güven sinyali'),'YMYL':badgeObj(p.ymyl_risk?'warning':'good',p.ymyl_risk?'Evet':'Hayır',p.ymyl_risk?'Daha sıkı kaynak/yazar kontrolü gerekir':'Normal içerik')};
    });
  } else if(state.seoSub==='semantic'){
    title='Semantik gezgini';
    note='Başlık-içerik uyumu, stuffing riski ve semantik içerik eşleşmesi bu görünümde.';
    columns=['URL','TITLE↔CONTENT','H1↔TITLE','KW DENSITY','STUFFING','AUTHOR','PUBLISH','FRESHNESS'];
    rows=pages.map(p=>{const csim=toNum(p.title_content_similarity)||0;const hsim=toNum(p.h1_title_similarity)||0;const dens=toNum(p.keyword_density_pct);const fresh=freshnessMeta(p.publish_age_days??p.last_modified_age_days,p.publish_date||p.last_modified);return {'URL':linkObj(p.final_url||p.url),'TITLE↔CONTENT':valueBadgeObj(csim,csim<0.5?'manual_review':'good',csim<0.5?'İncele':'Uygun','Title kelimelerinin içerikte geçme oranı; puanı düşürmez.'),'H1↔TITLE':valueBadgeObj(hsim,hsim<0.5?'manual_review':'good',hsim<0.5?'İncele':'Uygun','Site adı hariç ortak kelime oranı; puanı düşürmez.'),'KW DENSITY':valueBadgeObj(dens===null?'-':dens,'measurement','Ölçüm','Sabit yüzde eşiği kullanılmaz.'),'REPETITION':valueBadgeObj(p.repetition_risk_score??0,p.keyword_stuffing_risk?'manual_review':'measurement',p.keyword_stuffing_risk?'İncele':'Ölçüm',textList(p.repetition_reasons)||'Anormal tekrar sinyali yok.'),'AUTHOR':badgeObj(p.author_meta_found?'good':'notice',p.author_meta_found?'Var':'Yok',p.author_meta||'Author meta sinyali'),'PUBLISH':badgeObj(p.publish_meta_found?'good':'measurement',p.publish_meta_found?'Var':'Ölçüm',p.publish_date||'Yayın tarihi sinyali'),'FRESHNESS':badgeObj('measurement',fresh.label,fresh.tip)};});
  } else if(state.seoSub==='structured'){
    title='Structured Data';
    note='Schema türleri, required field eksikleri, FAQ/HowTo doğruluğu ve video/breadcrumb eşlemesi burada.';
    columns=['URL','SCHEMA','TYPES','REQUIRED','FAQ/HOWTO','BREADCRUMB','VIDEO'];
    rows=pages.map(p=>{const s=schemaRule(p.schema_jsonld_count,p.schema_microdata_count); const video=p.video_embed_found ? (p.video_schema_found ? {status:'good',label:'VideoObject',tip:'Video embed ve VideoObject schema birlikte bulundu.'} : {status:'notice',label:'Eksik',tip:'Video embed var ama VideoObject schema görünmüyor.'}) : {status:'unknown',label:'N/A',tip:'Video embed yok.'}; const req=p.schema_required_missing_count>0 ? {status:'warning',label:String(p.schema_required_missing_count),tip:p.schema_required_missing_fields||'Eksik alanlar'} : {status:'good',label:'0',tip:'Zorunlu alan eksiği görünmüyor.'}; const fh=(p.faq_schema_invalid||p.howto_schema_invalid) ? {status:'warning',label:'Sorun',tip:`FAQ: ${p.faq_schema_invalid?'evet':'hayır'} · HowTo: ${p.howto_schema_invalid?'evet':'hayır'}`} : {status:'good',label:'Temiz',tip:'FAQ/HowTo özel sorun görünmüyor.'}; return {'URL':linkObj(p.final_url||p.url),'SCHEMA':valueBadgeObj((p.schema_jsonld_count||0)+(p.schema_microdata_count||0),s.status,s.label,s.tip),'TYPES':textObj(p.schema_types||'-',p.schema_types||'-'),'REQUIRED':badgeObj(req.status,req.label,req.tip),'FAQ/HOWTO':badgeObj(fh.status,fh.label,fh.tip),'BREADCRUMB':yesNo(p.breadcrumb_schema_found,'Var','Yok','notice'),'VIDEO':badgeObj(video.status,video.label,video.tip)};});
  } else if(state.seoSub==='images'){
    title='Image SEO';
    note='Alt text, dimensions, modern format, srcset ve dosya adı kalitesi UI’da ayrı görünür.';
    columns=['SAYFA','GÖRSEL','ALT','BOYUT','FORMAT','SRCSET','SIZE KB','SVG','FILENAME'];
    rows=images.map(i=>{const fmt=imageFormatRule(i.format), src=srcsetRule(i), fname=i.seo_friendly_filename ? {status:'good',label:'İyi',tip:i.filename_reason||'Dosya adı açıklayıcı görünüyor.'} : {status:'warning',label:'Zayıf',tip:i.filename_reason||'Dosya adı zayıf.'}; return {'SAYFA':linkObj(i.page_url||''),'GÖRSEL':linkObj(i.src||'', i.filename||i.src||'-', i.src||'-'),'ALT':i.missing_alt ? badgeObj('warning','Eksik','Alt text eksik') : i.empty_alt ? badgeObj('notice','Boş','Alt text boş bırakılmış') : badgeObj('good','Var',i.alt||'Alt text var'),'BOYUT':i.missing_dimensions ? badgeObj('warning','Eksik','Width/height eksik') : badgeObj('good','Var',`${i.width||'-'}×${i.height||'-'}`),'FORMAT':badgeObj(fmt.status,fmt.label,fmt.tip),'SRCSET':badgeObj(src.status,src.label,src.tip),'SIZE KB':textObj(i.size_kb||'-'),'SVG':badgeObj(i.is_svg?'notice':'good',i.is_svg?'SVG':'Raster',i.is_svg?'SVG görsel':'Raster görsel'),'FILENAME':badgeObj(fname.status,fname.label,fname.tip)};});
  } else if(state.seoSub==='international'){
    title='International';
    note='Lang, content-language, hreflang, self-reference, reciprocal ve x-default sinyalleri görünür.';
    columns=['URL','LANG','CONTENT-LANGUAGE','MULTILINGUAL','HREFLANG','RECIPROCAL','X-DEFAULT','STATUS'];
    rows=pages.map(p=>{const lang=contentLanguageRule(p.content_language,p.lang_attr), multi=multilingualRule(p.multilingual_url,p.hreflang_count), hr=p.hreflang_count>0 ? {status:'good',label:`${p.hreflang_count}`,tip:'Hreflang satırı var.'} : (p.multilingual_url ? {status:'warning',label:'0',tip:'Çok dilli URL yapısında hreflang yok.'} : {status:'notice',label:'0',tip:'Tek dilli sayfada hreflang zorunlu değil.'}); const matrix = (p.hreflang_reciprocal_issues||0)>0 ? {status:'warning',label:`${p.hreflang_reciprocal_issues}`,tip:'Karşılıklı hreflang ilişkilerinde sorun var.'} : {status:'good',label:'0',tip:'Karşılıklılık sorunu görünmüyor.'}; const xdef = p.x_default_found ? {status:'good',label:'Var',tip:'x-default bulundu'} : (p.multilingual_url ? {status:'notice',label:'Yok',tip:'Çok dilli yapıda x-default ek fırsat olabilir'} : {status:'unknown',label:'N/A',tip:'Tek dilli görünüm'}); const status=pickWorstStatus([lang.status,multi.status,hr.status,matrix.status,xdef.status]); return {'URL':linkObj(p.final_url||p.url),'LANG':textObj(p.lang_attr||'-'),'CONTENT-LANGUAGE':badgeObj(lang.status,lang.label,lang.tip),'MULTILINGUAL':badgeObj(multi.status,multi.label,multi.tip),'HREFLANG':metricObj(p.hreflang_count||0,hr.status,hr.tip),'RECIPROCAL':badgeObj(matrix.status,matrix.label,matrix.tip),'X-DEFAULT':badgeObj(xdef.status,xdef.label,xdef.tip),'STATUS':badgeObj(status, status==='good'?'Sağlam':statusLabel(status), 'Dil ve hreflang sinyallerinin birleşik özeti')};});
  } else {
    title='Accessibility';
    note='Skip link, ARIA/role, consent, landmark, form labels ve contrast tek ekranda.';
    columns=['URL','SKIP LINK','ARIA/ROLE','COOKIE CONSENT','LANDMARKS','FORMS','CONTRAST'];
    rows=pages.map(p=>{const acc=accessibilityRule(p.aria_count,p.role_count), land=landmarkMeta(p); const forms=(p.form_inputs||0)>0 ? ((p.form_label_issues||0)>0 ? {status:'warning',label:`${p.form_label_issues}/${p.form_inputs}`,tip:'Label eşleşme sorunları var.'} : {status:'good',label:`0/${p.form_inputs}`,tip:'Form alanlarında label sorunu görünmüyor.'}) : {status:'unknown',label:'N/A',tip:'Form alanı yok.'}; const contrast=(p.low_contrast_flags||0)>0 ? {status:'warning',label:String(p.low_contrast_flags),tip:'Düşük kontrast şüphesi tespit edildi.'} : {status:'good',label:'0',tip:'Inline stil bazında belirgin düşük kontrast sinyali yok.'}; return {'URL':linkObj(p.final_url||p.url),'SKIP LINK':yesNo(p.skip_link_found,'Var','Yok','notice'),'ARIA/ROLE':valueBadgeObj((p.aria_count||0)+(p.role_count||0),acc.status,acc.label,acc.tip),'COOKIE CONSENT':yesNo(p.cookie_consent_found,'Var','Yok','notice'),'LANDMARKS':valueBadgeObj(land.label,land.status,statusLabel(land.status),land.tip),'FORMS':badgeObj(forms.status,forms.label,forms.tip),'CONTRAST':badgeObj(contrast.status,contrast.label,contrast.tip)};});
  }
  const tableHtml = `<div class="section"><div class="section-head"><h2>${title}</h2><div class="mini">${esc(note)}</div></div>${legends}${renderTable('seo_'+state.seoSub, columns, rows)}</div>`;
  document.getElementById('seoContent').innerHTML = renderAreaShell('seo', state.seoSub, title, note, tableHtml);
}

function renderPagespeed(){
  const d=state.data; if(!d) return; const metrics=d.pagespeed_metrics||[]; const opps=d.pagespeed_opportunities||[]; const pages=d.pages||[];
  let columns=[], rows=[], title='', note='';
  if(state.psSub==='cwv'){
    title='Core Web Vitals'; note='CWV eşikleri resmi Google/CrUX/PageSpeed değerlerine göre rozetlenir.';
    columns=['METRIC','VALUE','STATUS','SOURCE','DETAIL'];
    rows=metrics.filter(m=>m.group==='CWV' || m.group==='Metrics').map(m=>({'METRIC':textObj(m.name,m.detail||m.name),'VALUE':metricObj(m.value,m.status,m.detail||m.name),'STATUS':badgeObj(m.status,statusLabel(m.status),m.detail||m.name),'SOURCE':textObj(m.source||'-'),'DETAIL':textObj(m.detail||'-',m.detail||'-')}));
  } else if(state.psSub==='google'){
    title='Google Data'; note='PSI kategori skorları, CrUX gerçek kullanıcı verisi, GSC Search Analytics ve URL Inspection aynı ekranda.';
    const g=d.general||{};
    const integrationRows=[
      {'SOURCE':'PSI','STATUS':badgeObj(g.psi_success?'good':(g.psi_enabled?'warning':'notice'), g.psi_success?'OK':(g.psi_enabled?'Hata':'Kapalı'), g.psi_error||`Strategy: ${g.psi_strategy||'-'} · Categories: ${g.psi_categories||'-'}`),'DETAIL':textObj(`Perf ${g.psi_performance_score ?? '-'} · A11y ${g.psi_accessibility_score ?? '-'} · BP ${g.psi_best_practices_score ?? '-'} · SEO ${g.psi_seo_score ?? '-'}`)},
      {'SOURCE':'CrUX','STATUS':badgeObj(g.crux_status==='ok'?'good':(g.crux_status==='error'?'warning':'notice'), g.crux_status||'not_run', g.crux_error||`Scope: ${g.crux_scope||'-'} · Device: ${g.crux_form_factor||'-'}`),'DETAIL':textObj(`Origin: ${g.crux_origin||'-'}`)},
      {'SOURCE':'GSC Search Analytics','STATUS':badgeObj(g.gsc_search_analytics_status==='ok'?'good':(g.gsc_enabled?'warning':'notice'), g.gsc_search_analytics_status||'not_run', g.gsc_search_analytics_error||'Search Analytics'),'DETAIL':textObj(`Rows ${g.gsc_search_analytics_rows||0} · Clicks ${g.gsc_total_clicks||0} · Impressions ${g.gsc_total_impressions||0} · Avg Pos ${g.gsc_avg_position||'-'}`)},
      {'SOURCE':'GSC URL Inspection','STATUS':badgeObj(g.gsc_url_inspection_status==='ok'?'good':(g.gsc_url_inspection_status==='partial'?'warning':'notice'), g.gsc_url_inspection_status||'not_run', g.gsc_url_inspection_error||'URL Inspection'),'DETAIL':textObj(`Checked ${g.gsc_url_inspection_checked||0} · Errors ${g.gsc_url_inspection_errors||0}`)}
    ];
    const gscRows=pages.map(p=>({'URL':linkObj(p.final_url||p.url),'CLICKS':p.gsc_clicks??0,'IMPRESSIONS':p.gsc_impressions??0,'CTR':metricObj(((p.gsc_ctr||0)*100).toFixed(2)+'%', (p.gsc_impressions||0)>0?'good':'notice','Search Console CTR'),'POSITION':p.gsc_position?Number(p.gsc_position).toFixed(2):'-','INSPECTION':badgeObj(p.gsc_inspection_status==='ok'?'good':(p.gsc_inspection_status==='error'?'warning':'notice'),p.gsc_inspection_status||'not_run',p.gsc_inspection_error||p.gsc_coverage_state||'-'),'VERDICT':textObj(p.gsc_verdict||'-'),'COVERAGE':textObj(p.gsc_coverage_state||'-'),'GOOGLE CANONICAL':textObj(p.gsc_google_canonical||'-')}));
    const scoreRows=metrics.filter(m=>m.group==='Scores').map(m=>({'METRIC':textObj(m.name,m.detail||m.name),'VALUE':metricObj(m.value,m.status,m.detail||m.name),'STATUS':badgeObj(m.status,statusLabel(m.status),m.detail||m.name),'SOURCE':textObj(m.source||'-'),'DETAIL':textObj(m.detail||'-')}));
    const integrationTable=`<div class="section"><div class="section-head"><h2>Google entegrasyon özeti</h2><div class="mini">API bağlantı ve veri durumu</div></div>${renderTable('ps_google_integrations',['SOURCE','STATUS','DETAIL'], integrationRows)}</div>`;
    const scoreTable=`<div class="section"><div class="section-head"><h2>PSI kategori skorları</h2><div class="mini">Performance / Accessibility / Best Practices / SEO</div></div>${renderTable('ps_google_scores',['METRIC','VALUE','STATUS','SOURCE','DETAIL'], scoreRows)}</div>`;
    const gscTable=`<div class="section"><div class="section-head"><h2>GSC sayfa verisi</h2><div class="mini">Search Analytics + URL Inspection</div></div>${renderTable('ps_google_gsc',['URL','CLICKS','IMPRESSIONS','CTR','POSITION','INSPECTION','VERDICT','COVERAGE','GOOGLE CANONICAL'], gscRows)}</div>`;
    document.getElementById('pagespeedContent').innerHTML = renderAreaShell('pagespeed', state.psSub, title, note, `<div class="note"><strong>${esc(title)}:</strong> ${esc(note)}</div>${integrationTable}${scoreTable}${gscTable}`);
    return;
  } else if(state.psSub==='analytics'){
    title='Analytics / Logs'; note='GA4 sayfa trafiği ve access log bot davranışı birlikte gösterilir.';
    const g=d.general||{};
    const logRows=d.log_rows||[];
    const analyticsRows=d.analytics_rows||[];
    const integrationRows=[
      {'SOURCE':'Access Log','STATUS':badgeObj(g.access_log_status==='ok'?'good':(g.access_log_status==='error'?'warning':'notice'), g.access_log_status||'not_run', g.access_log_error||g.access_log_path||'Log kapalı'),'DETAIL':textObj(`Lines ${g.access_log_lines_parsed||0} · Hits ${g.access_log_total_hits||0} · Googlebot ${g.access_log_googlebot_hits||0} · Searchbot ${g.access_log_searchbot_hits||0}`)},
      {'SOURCE':'GA4','STATUS':badgeObj(g.ga4_status==='ok'?'good':(g.ga4_status==='error'?'warning':'notice'), g.ga4_status||'not_run', g.ga4_error||`Property: ${g.ga4_property_id||'-'} · Days: ${g.ga4_days||'-'}`),'DETAIL':textObj(`Rows ${g.ga4_rows||0} · Views ${g.ga4_total_views||0} · Users ${g.ga4_total_users||0} · Sessions ${g.ga4_total_sessions||0}`)},
      {'SOURCE':'Log/GA4 birleşik','STATUS':badgeObj((g.access_log_status==='ok'||g.ga4_status==='ok')?'good':'notice', g.analytics_mode||'off', 'Analytics modu'),'DETAIL':textObj(`Top bot: ${g.access_log_top_bot||'-'} · Orphan bot path: ${g.access_log_orphan_bot_paths||0} · Googlebot görmeyen crawl sayfa: ${g.access_log_crawled_pages_not_seen_by_googlebot||0}`)}
    ];
    const pageRows=pages.map(p=>({'URL':linkObj(p.final_url||p.url),'GA4 VIEWS':metricObj(p.ga4_views||0,(p.ga4_views||0)>0?'good':'notice','GA4 screenPageViews'),'USERS':p.ga4_users||0,'SESSIONS':p.ga4_sessions||0,'LOG HITS':metricObj(p.log_hits||0,(p.log_hits||0)>0?'good':'notice','Access log hit'),'GOOGLEBOT':metricObj(p.log_googlebot_hits||0,(p.log_googlebot_hits||0)>0?'good':'notice','Googlebot log hit'),'BOT HITS':p.log_searchbot_hits||0,'LOG 4XX/5XX':badgeObj(((p.log_4xx_hits||0)+(p.log_5xx_hits||0))>0?'error':'good',`${p.log_4xx_hits||0}/${p.log_5xx_hits||0}`,'Log status hataları'),'LAST BOT':textObj(p.log_last_googlebot_seen||'-')}));
    const logTableRows=logRows.slice(0,300).map(r=>({'PATH':linkObj(r.url||'', r.path||'-', r.url||''),'HITS':r.hits||0,'GOOGLEBOT':metricObj(r.googlebot_hits||0,(r.googlebot_hits||0)>0?'good':'notice','Googlebot hit'),'SEARCHBOT':r.searchbot_hits||0,'HUMAN':r.human_hits||0,'2XX/3XX':`${r.status_2xx||0}/${r.status_3xx||0}`,'4XX/5XX':badgeObj(((r.status_4xx||0)+(r.status_5xx||0))>0?'error':'good',`${r.status_4xx||0}/${r.status_5xx||0}`,'Log status'),'TOP BOT':textObj(r.top_bot||'-'),'LAST':textObj(r.last_seen||'-')}));
    const ga4Rows=analyticsRows.slice(0,300).map(r=>({'PATH':linkObj(r.url||'', r.path||'-', r.url||''),'VIEWS':r.views||0,'USERS':r.users||0,'SESSIONS':r.sessions||0,'ENGAGEMENT':metricObj(((r.engagement_rate||0)*100).toFixed(1)+'%', (r.engagement_rate||0)>0.4?'good':'notice','GA4 engagement rate'),'AVG SESSION':textObj(r.avg_session_duration?Number(r.avg_session_duration).toFixed(1)+' sn':'-')}));
    const summaryTable=`<div class="section"><div class="section-head"><h2>Analytics entegrasyon özeti</h2><div class="mini">GA4 ve access log bağlantı durumu</div></div>${renderTable('analytics_summary',['SOURCE','STATUS','DETAIL'], integrationRows)}</div>`;
    const pageTable=`<div class="section"><div class="section-head"><h2>Crawl sayfaları: GA4 + Log eşleşmesi</h2><div class="mini">Her URL için trafik ve bot sinyali</div></div>${renderTable('analytics_pages',['URL','GA4 VIEWS','USERS','SESSIONS','LOG HITS','GOOGLEBOT','BOT HITS','LOG 4XX/5XX','LAST BOT'], pageRows)}</div>`;
    const logTable=`<div class="section"><div class="section-head"><h2>Access log path özeti</h2><div class="mini">İlk 300 path; bot/hata öncelikli</div></div>${renderTable('analytics_logs',['PATH','HITS','GOOGLEBOT','SEARCHBOT','HUMAN','2XX/3XX','4XX/5XX','TOP BOT','LAST'], logTableRows)}</div>`;
    const ga4Table=`<div class="section"><div class="section-head"><h2>GA4 path özeti</h2><div class="mini">İlk 300 path; views öncelikli</div></div>${renderTable('analytics_ga4',['PATH','VIEWS','USERS','SESSIONS','ENGAGEMENT','AVG SESSION'], ga4Rows)}</div>`;
    document.getElementById('pagespeedContent').innerHTML = renderAreaShell('pagespeed', state.psSub, title, note, `<div class="note"><strong>${esc(title)}:</strong> ${esc(note)}</div>${summaryTable}${pageTable}${logTable}${ga4Table}`);
    return;

  } else if(state.psSub==='authority'){
    title='Authority / SERP'; note='Backlink, referring domain, anchor, kaybedilen bağlantı ve SERP/rank CSV/API hazırlık verileri aynı ekranda.';
    const backlinkRows=(state.data.backlink_rows||[]).slice(0,300).map(r=>({'SOURCE':linkObj(r.source_url||'-'),'TARGET':linkObj(r.target_url||'-'),'DOMAIN':textObj(r.source_domain||'-'),'ANCHOR':textObj(r.anchor||'-'),'FOLLOW':badgeObj(r.follow?'good':'notice',r.follow?'Follow':'Nofollow','Link rel sinyali'),'STATUS':badgeObj((r.status||'active')==='lost'?'warning':'good',r.status||'active','Backlink durumu'),'AUTHORITY':metricObj(r.authority||0,(r.authority||0)>=50?'good':(r.authority||0)>=20?'notice':'warning','Kaynak otorite skoru')}));
    const serpRows=(state.data.serp_rows||[]).slice(0,300).map(r=>({'KEYWORD':textObj(r.keyword||'-'),'URL':linkObj(r.url||'-'),'POS':metricObj(r.position||0,(r.position||999)<=3?'good':(r.position||999)<=10?'notice':'warning','SERP pozisyonu'),'VOL':r.search_volume||0,'ENGINE':textObj(r.engine||'-'),'COUNTRY':textObj(r.country||'-'),'DEVICE':textObj(r.device||'-'),'DATE':textObj(r.date||'-')}));
    const pageRows=pages.map(p=>({'URL':linkObj(p.final_url||p.url),'BACKLINKS':metricObj(p.backlink_count||0,(p.backlink_count||0)>0?'good':'notice','Backlink sayısı'),'REF DOMAINS':metricObj(p.referring_domains||0,(p.referring_domains||0)>0?'good':'notice','Referring domain'),'FOLLOW/NOFOLLOW':textObj(`${p.backlink_follow_count||0}/${p.backlink_nofollow_count||0}`),'LOST':metricObj(p.backlink_lost_count||0,(p.backlink_lost_count||0)>0?'warning':'good','Kaybedilen backlink'),'AUTH AVG':metricObj(p.backlink_authority_avg||0,(p.backlink_authority_avg||0)>=50?'good':(p.backlink_authority_avg||0)>=20?'notice':'warning','Ortalama otorite'),'BEST POS':metricObj(p.serp_best_position||0,(p.serp_best_position||999)<=3?'good':(p.serp_best_position||999)<=10?'notice':p.serp_best_position?'warning':'neutral','En iyi pozisyon'),'TOP KW':textObj(p.serp_top_keyword||'-'),'CANNIBAL':badgeObj(p.serp_cannibalization_risk?'warning':'good',p.serp_cannibalization_risk?'Risk':'OK','Aynı keyword birden çok URL')}));
    const integrationRows=[
      {'SOURCE':'Authority mode','STATUS':badgeObj((g.authority_serp_mode&&g.authority_serp_mode!=='off')?'good':'notice',g.authority_serp_mode||'off','Mod'),'DETAIL':textObj(`Backlink: ${g.backlink_status||'not_run'} · SERP: ${g.serp_status||'not_run'}`)},
      {'SOURCE':'Backlinks','STATUS':badgeObj(g.backlink_status==='ok'?'good':g.backlink_error?'warning':'notice',g.backlink_status||'not_run','Backlink import/API'),'DETAIL':textObj(`Links: ${g.backlink_total_links||0} · Ref domains: ${g.backlink_referring_domains||0} · Follow: ${g.backlink_follow_links||0} · Lost: ${g.backlink_lost_links||0} · ${g.backlink_error||''}`)},
      {'SOURCE':'SERP / Rank','STATUS':badgeObj(g.serp_status==='ok'?'good':g.serp_error?'warning':'notice',g.serp_status||'not_run','SERP import/API'),'DETAIL':textObj(`Keywords: ${g.serp_keywords_checked||0} · Top10: ${g.serp_top10_count||0} · Avg pos: ${g.serp_avg_position||0} · Cannibal: ${g.serp_cannibalized_keywords||0} · ${g.serp_error||''}`)}
    ];
    const summaryTable=`<div class="section"><div class="section-head"><h2>Authority / SERP özeti</h2><div class="mini">Backlink ve rank sağlayıcı durumu</div></div>${renderTable('authority_summary',['SOURCE','STATUS','DETAIL'], integrationRows)}</div>`;
    const pageTable=`<div class="section"><div class="section-head"><h2>Crawl sayfaları: Authority + Rank eşleşmesi</h2><div class="mini">Her URL için backlink ve SERP sinyali</div></div>${renderTable('authority_pages',['URL','BACKLINKS','REF DOMAINS','FOLLOW/NOFOLLOW','LOST','AUTH AVG','BEST POS','TOP KW','CANNIBAL'], pageRows)}</div>`;
    const backlinkTable=`<div class="section"><div class="section-head"><h2>Backlink import satırları</h2><div class="mini">İlk 300 satır</div></div>${renderTable('authority_backlinks',['SOURCE','TARGET','DOMAIN','ANCHOR','FOLLOW','STATUS','AUTHORITY'], backlinkRows)}</div>`;
    const serpTable=`<div class="section"><div class="section-head"><h2>SERP / Rank import satırları</h2><div class="mini">İlk 300 satır</div></div>${renderTable('authority_serp',['KEYWORD','URL','POS','VOL','ENGINE','COUNTRY','DEVICE','DATE'], serpRows)}</div>`;
    document.getElementById('pagespeedContent').innerHTML = renderAreaShell('pagespeed', state.psSub, title, note, `<div class="note"><strong>${esc(title)}:</strong> ${esc(note)}</div>${summaryTable}${pageTable}${backlinkTable}${serpTable}`);
    return;
  } else if(state.psSub==='resources'){
    title='Resources'; note='JS/CSS bloklama, görseller ve font yükü tek görünümde.';
    columns=['URL','BLOCKING JS','IMAGES','MODERN IMAGES','RESPONSIVE','MISSING DIMENSIONS','FONT FILES','WOFF2'];
    rows=pages.map(p=>{const b=blockingRule(p.blocking_script_count); return {'URL':linkObj(p.final_url||p.url),'BLOCKING JS':metricObj(p.blocking_script_count,b.status,b.tip),'IMAGES':p.image_count,'MODERN IMAGES':metricObj(p.modern_images,p.modern_images>0?'good':'warning','Modern görsel kullanımı'),'RESPONSIVE':metricObj(p.responsive_images,p.responsive_images>0?'good':'notice','Responsive görsel kullanımı'),'MISSING DIMENSIONS':metricObj(p.images_missing_dimensions,p.images_missing_dimensions===0?'good':'warning','Eksik boyut tanımları'),'FONT FILES':metricObj(p.font_file_count,(p.font_file_count||0)>6?'warning':'good','Font dosyası sayısı'),'WOFF2':metricObj(p.font_woff2_count,p.font_woff2_count>0?'good':'notice','WOFF2 kullanımı')};});
  } else if(state.psSub==='server'){
    title='Server & Cache'; note='TTFB, sıkıştırma, cache header ve üçüncü taraf yoğunluğu öne çıkarılır.';
    columns=['URL','TTFB','COMPRESSION','CACHE STATUS','CACHE-CONTROL','ETAG','IMMUTABLE','THIRD PARTY'];
    rows=pages.map(p=>{const t=ttfbRule(p.load_time_ms), c=cacheRule(p.cache_control), tp=thirdPartyRule(p.third_party_domains_count); return {'URL':linkObj(p.final_url||p.url),'TTFB':metricObj(p.load_time_ms??'-',t.status,t.tip),'COMPRESSION':yesNo(p.compression_enabled,'Açık','Kapalı','warning'),'CACHE STATUS':badgeObj(c.status,c.label,c.tip),'CACHE-CONTROL':textObj(p.cache_control||'-',p.cache_control||'Cache-Control yok'),'ETAG':textObj(p.etag||'-'),'IMMUTABLE':yesNo(p.immutable_cache,'Var','Yok','notice'),'THIRD PARTY':metricObj(p.third_party_domains_count,tp.status,tp.tip)};});
  } else if(state.psSub==='dom'){
    title='DOM & Render'; note='DOM büyüklüğü, HTML yükü ve request tahmini UI’da öne çıkarıldı.';
    columns=['URL','DOM NODES','DOM STATUS','DOM DEPTH','DOM WIDTH','HTML KB','REQUESTS','3P DOMAINS'];
    rows=pages.map(p=>{const dRule=domNodesRule(p.dom_nodes), hRule=htmlKbRule(p.html_size_kb), tp=thirdPartyRule(p.third_party_domains_count); return {'URL':linkObj(p.final_url||p.url),'DOM NODES':metricObj(p.dom_nodes,dRule.status,dRule.tip),'DOM STATUS':badgeObj(dRule.status,dRule.label,dRule.tip),'DOM DEPTH':p.dom_depth,'DOM WIDTH':p.dom_width,'HTML KB':metricObj(p.html_size_kb,hRule.status,hRule.tip),'REQUESTS':p.estimated_request_count,'3P DOMAINS':metricObj(p.third_party_domains_count,tp.status,tp.tip)};});
  } else if(state.psSub==='security'){
    title='Security'; note='HSTS, CSP, güvenlik headerları, CORS, cookie flags ve harici kaynak SRI riskleri bu görünümde.';
    columns=['URL','SCORE','HTTPS','MIXED','MISSING','HSTS','CSP','CORS','COOKIES','SRI','SERVER'];
    rows=pages.map(p=>{const m=mixedRule(p.mixed_content_count); const cookieRisk=(p.cookies_secure_missing||0)+(p.cookies_httponly_missing||0)+(p.cookies_samesite_missing||0); const sriRisk=(p.external_scripts_without_sri||0)+(p.external_stylesheets_without_sri||0); const score=p.security_header_score??100; const st=score<60?'error':score<80?'warning':'good'; return {'URL':linkObj(p.final_url||p.url),'SCORE':valueBadgeObj(score,st,score,`Security/privacy score · ${p.security_privacy_summary||''}`),'HTTPS':yesNo(p.is_https,'Evet','Hayır','error'),'MIXED':badgeObj(m.status,m.label,m.tip),'MISSING':textObj(p.security_missing_headers||'-',p.security_missing_headers||'-'),'HSTS':badgeObj((p.hsts_found&&!p.hsts_too_short)?'good':'warning',p.hsts_found?`${p.hsts_max_age||0}`:'Yok',`includeSubDomains:${p.hsts_include_subdomains?'evet':'hayır'} · preload:${p.hsts_preload?'evet':'hayır'}`),'CSP':badgeObj((p.csp_found||p.csp_meta_found)&&!p.csp_unsafe_eval?'good':'warning',(p.csp_found||p.csp_meta_found)?'Var':'Yok',`unsafe-inline:${p.csp_unsafe_inline?'evet':'hayır'} · unsafe-eval:${p.csp_unsafe_eval?'evet':'hayır'} · frame-ancestors:${p.csp_missing_frame_ancestors?'eksik':'var'}`),'CORS':badgeObj(p.cors_permissive?'warning':'good',p.cors_permissive?'Gevşek':'OK',`ACAO:${p.cors_allow_origin||'-'} · credentials:${p.cors_allow_credentials||'-'}`),'COOKIES':metricObj(cookieRisk,cookieRisk>0?'warning':'good',`Set-Cookie:${p.set_cookie_count||0} · Secure:${p.cookies_secure_missing||0} · HttpOnly:${p.cookies_httponly_missing||0} · SameSite:${p.cookies_samesite_missing||0}`),'SRI':metricObj(sriRisk,sriRisk>0?'notice':'good',`External JS:${p.external_script_count||0} · CSS:${p.external_stylesheet_count||0}`),'SERVER':textObj([p.server_header,p.powered_by_header].filter(Boolean).join(' / ')||'-')};});
  } else if(state.psSub==='privacy'){
    title='Privacy / Consent'; note='Tracker scriptleri, consent manager, Google Consent Mode v2, gizlilik/çerez politikası ve formlu sayfalardaki privacy riskleri gösterilir.';
    columns=['URL','TRACKERS','DOMAINS','CONSENT','CONSENT MODE V2','PRIVACY','COOKIE POLICY','FORM RISK','SUMMARY'];
    rows=pages.map(p=>{const trackers=p.tracker_script_count||0; const consentOk=p.cookie_consent_found||p.consent_manager_detected; const privacyOk=p.privacy_link_found; return {'URL':linkObj(p.final_url||p.url),'TRACKERS':metricObj(trackers,trackers>0?(p.analytics_without_consent_risk?'warning':'notice'):'good',`Analytics/tracker script sayısı`),'DOMAINS':textObj(p.tracker_domains||'-',p.tracker_domains||'-'),'CONSENT':badgeObj(consentOk?'good':'notice',consentOk?'Var':'Yok','Cookie/consent manager sinyali'),'CONSENT MODE V2':badgeObj(p.consent_mode_v2_detected?'good':'notice',p.consent_mode_v2_detected?'Var':'Yok','Google Consent Mode v2 parametreleri'),'PRIVACY':badgeObj(privacyOk?'good':'notice',privacyOk?'Var':'Yok','Gizlilik/KVKK linki'),'COOKIE POLICY':badgeObj(p.cookie_policy_link_found?'good':'notice',p.cookie_policy_link_found?'Var':'Yok','Çerez politikası linki'),'FORM RISK':badgeObj(p.privacy_contact_risk?'warning':'good',p.privacy_contact_risk?'Risk':'OK','Form var ama privacy linki zayıf olabilir'),'SUMMARY':textObj(p.security_privacy_summary||'-',p.security_privacy_summary||'-')};});
  } else if(state.psSub==='ux'){
    title='Real UX'; note='Viewport, lazy/eager, consent ve ilk içerik sinyalleri kullanıcı deneyimi açısından izlenir.';
    columns=['URL','VIEWPORT','IMAGES','LAZY','EAGER','COOKIE CONSENT','FIRST H1','MAIN'];
    rows=pages.map(p=>({'URL':linkObj(p.final_url||p.url),'VIEWPORT':yesNo(p.viewport_found,'Var','Yok','error'),'IMAGES':p.image_count,'LAZY':metricObj(p.lazy_images,p.lazy_images>0?'good':'notice','Lazy yüklenen görseller'),'EAGER':metricObj(p.eager_images,(p.eager_images||0)>3?'warning':'notice','Eager görsel yükü'),'COOKIE CONSENT':yesNo(p.cookie_consent_found,'Var','Yok','notice'),'FIRST H1':textObj(p.first_h1||'-'),'MAIN':yesNo(p.main_found,'Var','Yok','warning')}));    
  } else {
    title='Opportunities'; note='PSI fırsatları ve metric/asset bazlı ek fırsatlar burada listelenir.';
    columns=['TITLE','SAVINGS','STATUS','DESCRIPTION','GROUP'];
    rows=opps.map(o=>({'TITLE':textObj(o.title||'-'),'SAVINGS':textObj(o.savings||'-'),'STATUS':badgeObj(o.status||'notice',statusLabel(o.status||'notice'),o.description||o.title),'DESCRIPTION':textObj(o.description||'-'),'GROUP':textObj(o.group||'-')}));
  }
  const tableHtml = `<div class="section"><div class="section-head"><h2>${title}</h2><div class="mini">${esc(note)}</div></div>${renderTable('ps_'+state.psSub, columns, rows)}</div>`;
  document.getElementById('pagespeedContent').innerHTML = renderAreaShell('pagespeed', state.psSub, title, note, tableHtml);
}

function formatDelta(value){const n=toNum(value); if(n===null||n===0) return '0'; return n>0?`+${n}`:String(n);} 
function renderHistoryPanel(history, recentRuns){
  const changed=(history.changed_issue_counts||[]).slice(0,8);
  const changedRows=changed.map(row=>({'CODE':textObj(row.code||'-'), 'ÖNCE':row.previous ?? 0, 'ŞİMDİ':row.current ?? 0, 'DELTA':metricObj(formatDelta(row.delta), row.delta>0?'warning':row.delta<0?'good':'notice', 'Issue kayıt farkı')}));
  const recentRows=(recentRuns||[]).map(run=>({'BİTİŞ':textObj(run.finished_at||'-'), 'SKOR':run.health_score ?? '-', 'HATA':run.errors ?? '-', 'UYARI':run.warnings ?? '-', 'BİLGİ':run.notices ?? '-', 'CRAWL':run.crawl_url_count ?? '-', 'HTML':run.html_page_count ?? '-', 'GÖRSEL':run.image_count ?? '-'}));
  const newCodes=(history.new_issue_codes||[]).slice(0,8).join(', ');
  const resolvedCodes=(history.resolved_issue_codes||[]).slice(0,8).join(', ');
  const compareNote = history.has_previous ? `<div class="callout"><strong>Önceki tarama:</strong> ${esc(history.previous_finished_at||'-')} · skor ${esc(history.previous_health_score ?? '-')}<br><strong>Yeni code'lar:</strong> ${esc(newCodes||'Yok')}<br><strong>Kapanan code'lar:</strong> ${esc(resolvedCodes||'Yok')}</div>` : `<div class="callout"><strong>Geçmiş farkı:</strong> Bu alan için önceki tarama kaydı bulunamadı.</div>`;
  const changedTable = changedRows.length ? renderTable('history_changed', ['CODE','ÖNCE','ŞİMDİ','DELTA'], changedRows) : '<div class="mini">Bulgu sayısında fark yok.</div>';
  const recentTable = recentRows.length ? renderTable('history_recent', ['BİTİŞ','SKOR','HATA','UYARI','BİLGİ','CRAWL','HTML','GÖRSEL'], recentRows) : '<div class="mini">Geçmiş koşu kaydı yok.</div>';
  return `<div class="section"><div class="section-head"><h2>Geçmiş fark ekranı</h2><div class="mini">Son taramalar ve bulgu değişimleri</div></div>${compareNote}<div class="section u-mt-10"><div class="section-head"><h2>Bulgu sayısı değişimi</h2></div>${changedTable}</div><div class="section"><div class="section-head"><h2>Son taramalar</h2></div>${recentTable}</div></div>`;
}


function renderTaskMiniTable(id, title, note, rows, limit=12){
  rows = safeRows(rows).slice(0, limit);
  const mapped = rows.map(t=>({
    'RANK': t.rank ?? '-',
    'PRIORITY': badgeObj((String(t.priority_bucket||'').includes('P0')||String(t.priority_bucket||'').includes('P1'))?'warning':'notice', t.priority_bucket||'-', `Skor: ${t.priority_score ?? '-'}`),
    'OWNER': textObj(t.owner||'-'),
    'EFFORT': badgeObj(t.effort==='Düşük'?'good':t.effort==='Yüksek'?'warning':'notice', t.effort||'-', 'Tahmini efor'),
    'TITLE': textObj(t.title||'-', t.how_to_fix||t.why_it_matters||''),
    'CODE': textObj(t.code||'-'),
    'COUNT': t.count ?? 0,
    'FIRST ACTION': textObj(t.first_action||'-')
  }));
  const body = mapped.length ? renderTable(id, ['RANK','PRIORITY','OWNER','EFFORT','TITLE','CODE','COUNT','FIRST ACTION'], mapped) : '<div class="mini">Kayıt yok.</div>';
  return `<div class="section"><div class="section-head"><h2>${esc(title)}</h2><div class="mini">${esc(note)}</div></div>${body}</div>`;
}

function renderIssueList(){
  const d=state.data; if(!d) return;
  const report=d.report||{};
  const resultOrder={critical:0,error:0,warning:1,manual_review:2,information:3,notice:3,measurement:4,disabled:5};
  const groups=(d.issue_groups||[]).slice().sort((a,b)=>{
    const ar=a.result_type||a.revised_severity||a.severity||'information';
    const br=b.result_type||b.revised_severity||b.severity||'information';
    return (resultOrder[ar]??9)-(resultOrder[br]??9)||(b.count||0)-(a.count||0);
  });
  const groupType=g=>g.result_type||g.revised_severity||({error:'critical',warning:'warning',notice:'information'}[g.severity]||g.severity||'information');
  const filtered=groups.filter(g=>state.reportFilter==='all'||groupType(g)===state.reportFilter);
  if(state.issueCode){ const ix=filtered.findIndex(g=>g.code===state.issueCode); if(ix>=0) state.issueIndex=ix; state.issueCode=''; }
  if(state.issueIndex>=filtered.length) state.issueIndex=0;
  const selected=filtered[state.issueIndex]||null;
  const history=report.history_compare||{};
  const recentRuns=report.history_recent_runs||[];
  const workflow=report.report_workflow||{};
  const scorecards=report.scorecards||{};
  const exportBar=state.jobId?`<div class="toolbar u-mt-12"><a class="pill active" href="/api/export/${state.jobId}">JSON indir</a><a class="pill" href="/api/export/${state.jobId}?format=csv&kind=issues">Bulgular CSV</a><a class="pill" href="/api/export/${state.jobId}?format=csv&kind=tasks">Task CSV</a><a class="pill" href="/api/export/${state.jobId}?format=md">Markdown Rapor</a><a class="pill" href="/api/export/${state.jobId}?format=csv&kind=pages">Sayfalar CSV</a><a class="pill" href="/api/export/${state.jobId}?format=csv&kind=images">Images CSV</a></div>`:'';
  const familyCards=['technical_seo','content_quality','accessibility','security_privacy'].map(key=>{
    const x=scorecards[key]||{label:key,score:'-',critical:0,warning:0,manual_review:0,measurement:0};
    return metricCard(x.label,x.score,severityFromNumber(x.score,80,60),`${x.label} kendi kontrol ailesi içinde, bulgu grubu başına sınırlandırılmış ceza modeliyle hesaplanır; aynı şablon hatasının çok sayıda URL’de tekrarı skoru tek başına sıfırlamaz.`,`Kritik ${esc(x.critical||0)} · Uyarı ${esc(x.warning||0)} · Manuel ${esc(x.manual_review||0)} · Ölçüm ${esc(x.measurement||0)}`);
  }).join('');
  const historyCards=`<div class="section slim-section"><div class="section-head"><h2>Dört Ana Skor</h2><div class="mini">Sabit çapraz aile ağırlığı kullanılmaz.</div></div><div class="metric-grid metric-grid-4">${familyCards}</div></div><div class="metric-grid metric-grid-4 u-mb-12">${[
    metricCard('Yayın Kararı',report.publish_status||'-',textSeverity(report.publish_status||''),'Bloklayıcı teknik sorunlar ve SEO/İndeksleme skoru.',`Risk: ${esc(report.risk_level||'-')}`),
    metricCard('Bloklayıcı',safeRows(report.blocking_issues).length,inverseSeverity(safeRows(report.blocking_issues).length,0,1),'Genel özet puanından bağımsız yayın engelleri.'),
    metricCard('Manuel İnceleme',report.manual_reviews||0,'neutral','Skor cezası üretmeyen kural tabanlı sinyaller.'),
    metricCard('Ölçüm',report.measurements||0,'neutral','Problem iddiası taşımayan sayısal veya yapısal veriler.')
  ].join('')}</div>`;
  const historyPanel=renderHistoryPanel(history,recentRuns);
  const summary=`<div class="note"><strong>Core 1.3.2 rapor politikası:</strong> Kesin teknik arıza, uyarı, manuel inceleme ve ölçüm ayrıdır. Genel özet ${esc(report.health_score??'-')} yalnız eski rapor uyumluluğu içindir; skor güveni <strong>${esc(report.score_confidence||'-')}</strong>.</div>${exportBar}`;
  const priorityCards=`<div class="section"><div class="section-head"><h2>Öncelik ve sahiplik</h2><div class="mini">Yalnız puan etkili teknik/uyarı bulguları görev önceliğine taşınır.</div></div><div class="card-grid">${Object.entries(workflow.priority_counts||{}).map(([k,v])=>`<div class="card"><h3>${esc(k)}</h3><div class="value">${esc(v)}</div></div>`).join('')}${Object.entries(workflow.owner_counts||{}).slice(0,6).map(([k,v])=>`<div class="card"><h3>${esc(k)}</h3><div class="value">${esc(v)}</div></div>`).join('')}</div></div>`;
  const taskPanels=renderTaskMiniTable('report_critical_path','Kritik Yol','Önce çözülmesi gereken bloklayıcı maddeler',workflow.critical_path,12)+renderTaskMiniTable('report_next_sprint','Sonraki Sprint','Uygulanabilir teknik ve içerik görevleri',workflow.next_sprint,18)+renderTaskMiniTable('report_quick_wins','Hızlı Kazanımlar','Düşük eforlu düzeltmeler',workflow.quick_wins,15)+renderTaskMiniTable('report_dev_tasks','Geliştirici Görevleri','Teknik uygulama görevleri',workflow.developer_tasks,20)+renderTaskMiniTable('report_content_tasks','İçerik Görevleri','Editöryal görevler',workflow.content_tasks,20);
  const filterButton=(key,label)=>`<button type="button" class="pill ${state.reportFilter===key?'active':''}" data-action="report-filter" data-key="${key}">${label} (${groups.filter(g=>key==='all'||groupType(g)===key).length})</button>`;
  const listHtml=`<div class="toolbar">${filterButton('all','Tümü')}${filterButton('critical','Kritik')}${filterButton('warning','Uyarı')}${filterButton('manual_review','Manuel')}${filterButton('information','Bilgi')}${filterButton('measurement','Ölçüm')}</div><div class="issue-list">${filtered.map((g,idx)=>{const type=groupType(g);return `<button type="button" class="issue-card ${idx===state.issueIndex?'active':''}" data-action="select-issue" data-index="${idx}"><div class="top"><div><div>${badgeForStatus(type)} <span class="mini">${esc(secLabel(g.category))} / ${esc(secLabel(g.section))}</span></div><h4>${esc(g.title)}</h4></div><div class="badge sev-unknown">${g.count} kayıt</div></div><p>${esc(g.sample_value||g.why_it_matters||'')}</p><div class="issue-policy-line"><span>${esc(famLabel(g.score_family||'technical_seo'))}</span><span>${esc(evLabel(g.evidence_type||'deterministic'))}</span><span>Ağırlık ${esc(g.score_weight??0)}</span></div></button>`;}).join('')}</div>`;
  let detailHtml='<div class="detail"><div class="hero-empty">Seçili bulgu yok.</div></div>';
  if(selected){
    const type=groupType(selected);
    detailHtml=`<div class="detail"><div class="meta">${badgeForStatus(type)}<span class="badge sev-unknown">${esc(secLabel(selected.category))}</span><span class="badge sev-unknown">${esc(secLabel(selected.section))}</span><span class="badge sev-unknown">${selected.count} kayıt</span></div><h3>${esc(selected.title)}</h3><div class="policy-facts"><div><b>Skor ailesi</b><span>${esc(famLabel(selected.score_family))}</span></div><div><b>Kanıt türü</b><span>${esc(evLabel(selected.evidence_type))}</span></div><div><b>Skor ağırlığı</b><span>${esc(selected.score_weight??0)}</span></div><div><b>Sonuç türü</b><span>${esc(statusLabel(type))}</span></div></div><div class="explain"><div class="callout"><strong>Neden önemli:</strong> ${esc(selected.why_it_matters)}</div><div class="callout"><strong>Politika / aksiyon:</strong> ${esc(selected.policy_action||selected.how_to_fix||'Bağlamıyla değerlendirin.')}</div>${selected.sample_value?`<div class="callout"><strong>Kanıt örneği:</strong> ${esc(selected.sample_value)}</div>`:''}</div>${renderTable('report_issue',selected.columns,selected.rows)}</div>`;
  }
  const _il=document.getElementById('issueListContent'); if(_il) _il.innerHTML=`<div class="split"><div>${listHtml}</div><div>${detailHtml}</div></div>`;
}
function setReportFilter(key){state.reportFilter=key; state.issueIndex=0; renderIssueList();}
function selectIssue(idx){state.issueIndex=idx; renderIssueList();}
