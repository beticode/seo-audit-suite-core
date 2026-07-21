/*
 * SEO Audit Suite — Onboarding readiness + depth profile addon
 *
 * Additive module. Loaded AFTER app.bundle.js from templates/index.html.
 * Does not modify any existing functions in the bundle; only:
 *   1. Injects a "Kontrol profili" chip group above the existing control-tabs.
 *   2. Shows a one-time readiness popup on first load of a session (or after
 *      "Bir daha gösterme" cleared).
 *   3. Wraps window.startAudit with a pre-flight check that warns when the
 *      user enabled features without the keys/providers they need.
 *
 * Safe to delete this file + its <link>/<script> tags in index.html to fully
 * remove the feature. No backend changes required.
 */
(function () {
  'use strict';

  // ---------------------------------------------------------------------------
  // Control profile definitions
  // ---------------------------------------------------------------------------
  // Each profile sets fields on the existing controls. Anything not listed is
  // left untouched, so the user's manual edits aren't clobbered for unrelated
  // fields. A profile is applied only when the user actively picks it.
  const DEPTH_PROFILES = {
    on_kontrol: {
      label: 'Ön Kontrol',
      help: 'Yayın öncesi revizyon kontrolü. Tek içerik veya az sayıda URL için title/meta, robots, canonical, H başlıkları, kelime sayısı, thin content, okunabilirlik, schema, görsel alt ve temel iç link kontrollerini hızlı çalıştırır. Ücretli/API gerektiren özellikler kapalıdır.',
      fields: {
        maxPages: '5',
        crawlMode: 'links',
        crawlDelay: '350',
        renderMode: 'off',
        renderMaxPages: '0',
        accessibilityMode: 'static',
        psiCategories: 'performance',
        securityPrivacyMode: 'off',
        analyticsMode: 'off',
        authoritySerpMode: 'off',
        backlinkProvider: 'off',
        serpProvider: 'off',
        llmMode: 'off',
        gscInspection: false,
      },
    },
    seo: {
      label: 'SEO',
      help: 'Standart SEO ve sayfa kalitesi. Ön Kontrol’e ek olarak daha geniş URL kapsamı, title/meta pixel değerlendirmesi, keyword yoğunluğu, iç/dış link dengesi, görsel SEO, Open Graph, breadcrumb ve structured data detaylarını hedefler.',
      fields: {
        maxPages: '50',
        crawlMode: 'hybrid',
        crawlDelay: '350',
        renderMode: 'off',
        renderMaxPages: '3',
        accessibilityMode: 'static',
        psiCategories: 'performance,seo',
        securityPrivacyMode: 'headers',
        analyticsMode: 'off',
        authoritySerpMode: 'off',
        backlinkProvider: 'off',
        serpProvider: 'off',
        llmMode: 'off',
        gscInspection: false,
      },
    },
    kalite: {
      label: 'Kalite',
      help: 'İçerik kalitesi ve güven sinyalleri. Kaynakça, resmi/akademik kaynak, YMYL riski, E-E-A-T, yazar/iletişim/gizlilik sinyalleri ve revizyon ihtiyacını öne çıkarır. LLM anahtarı varsa Kaynak/E-E-A-T modunu otomatik açabilir.',
      fields: {
        maxPages: '25',
        crawlMode: 'hybrid',
        crawlDelay: '350',
        renderMode: 'off',
        renderMaxPages: '3',
        accessibilityMode: 'static',
        psiCategories: 'performance,seo',
        securityPrivacyMode: 'full',
        analyticsMode: 'off',
        authoritySerpMode: 'off',
        backlinkProvider: 'off',
        serpProvider: 'off',
        llmMode: 'off',
        llmMaxPages: '3',
        gscInspection: false,
      },
    },
    derin: {
      label: 'Derin',
      help: 'Derin teknik audit. Daha uzun sürebilir: Render compare, A11y rendered, tüm PSI kategorileri, security/privacy, GSC/GA4/LLM/Authority entegrasyonları varsa akıllı şekilde devreye alınır.',
      fields: {
        maxPages: '200',
        crawlMode: 'hybrid',
        crawlDelay: '350',
        renderMode: 'compare',
        renderMaxPages: '25',
        renderWaitMs: '1500',
        accessibilityMode: 'rendered',
        psiCategories: 'performance,accessibility,best-practices,seo',
        securityPrivacyMode: 'full',
        // LLM/authority/analytics are toggled in code below based on integration_status,
        // so we don't force them here unconditionally.
      },
    },
    ozel: {
      label: 'Özel',
      help: 'Manuel ayarlar. Hiçbir alanı değiştirmez; mevcut seçimlerini korur. Profillerden sonra elle ince ayar yapmak için kullanılır.',
      fields: {},
    },
  };

  // Pre-flight checks: which feature needs which key.
  // type "warn"  → blocks with confirm dialog
  // type "info"  → soft notice, shown in startup modal but doesn't block audit
  const PREFLIGHT_RULES = [
    {
      id: 'llm',
      label: 'LLM kaynak/iddia kontrolü',
      enabledWhen: () => (val('llmMode') !== 'off'),
      ready: (intg) => {
        const provider = val('llmProvider');
        const localKey = val('llmKey');
        if (localKey) return true;
        if (!intg) return false;
        const k = intg.keys || {};
        if (provider === 'claude') return !!k.anthropic;
        if (provider === 'openai') return !!k.openai;
        if (provider === 'gemini') return !!k.gemini;
        return false;
      },
      missingMsg: 'LLM modu açık ama seçili sağlayıcı için API key yok.',
      fixHint: 'AI / LLM sekmesinden anahtar gir, ya da .env dosyasına ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY ekle.',
      type: 'warn',
    },
    {
      id: 'authority',
      label: 'Backlink / Authority',
      enabledWhen: () => (val('authoritySerpMode') !== 'off' && val('backlinkProvider') !== 'off'),
      ready: () => !!val('backlinkKey') || !!val('backlinkCsvPath'),
      missingMsg: 'Backlink provider seçili ama ne API key ne CSV yolu girilmiş.',
      fixHint: 'Authority / SERP sekmesinden CSV yükle veya API key gir.',
      type: 'warn',
    },
    {
      id: 'serp',
      label: 'SERP / sıralama',
      enabledWhen: () => (val('serpProvider') !== 'off'),
      ready: () => !!val('serpKey') || !!val('serpCsvPath'),
      missingMsg: 'SERP provider seçili ama anahtar veya CSV yok.',
      fixHint: 'Authority / SERP sekmesinden CSV veya API key ekle.',
      type: 'warn',
    },
    {
      id: 'gsc',
      label: 'Search Console URL Inspection',
      enabledWhen: () => !!byId('gscInspection')?.checked,
      ready: (intg) => !!val('gscToken') || !!(intg && intg.keys && intg.keys.gsc_access_token_env) || !!(intg && intg.google_oauth && intg.google_oauth.token && intg.google_oauth.token.exists),
      missingMsg: 'GSC URL Inspection açık ama token yok.',
      fixHint: 'GSC / CrUX sekmesinden token gir, ya da Settings → Integrations’tan Google OAuth ile bağlan.',
      type: 'warn',
    },
    {
      id: 'ga4',
      label: 'GA4 trafik verisi',
      enabledWhen: () => ['ga4', 'both'].includes(val('analyticsMode')),
      ready: (intg) => (!!val('ga4Token') && !!val('ga4PropertyId')) || (intg && intg.keys && intg.keys.ga4_access_token_env && intg.keys.ga4_property_id),
      missingMsg: 'GA4 modu açık ama property ID veya token eksik.',
      fixHint: 'Analytics sekmesinden GA4 property ID ve token gir.',
      type: 'warn',
    },
    // Soft info — these have local fallbacks, audit proceeds without blocking
    {
      id: 'psi',
      label: 'PageSpeed Insights',
      enabledWhen: () => true,
      ready: (intg) => !!val('psiKey') || !!(intg && intg.keys && intg.keys.psi),
      missingMsg: 'PSI API key yok. Yerel CWV heuristikleri kullanılır (LCP/INP/CLS yok).',
      fixHint: 'Render / PSI sekmesinden Google PSI API key gir (Google Cloud Console’dan ücretsiz alınır).',
      type: 'info',
    },
    {
      id: 'crux',
      label: 'CrUX gerçek kullanıcı verisi',
      enabledWhen: () => true,
      ready: (intg) => !!val('cruxKey') || !!(intg && intg.keys && intg.keys.crux),
      missingMsg: 'CrUX API key yok. Gerçek kullanıcı 75-percentile verisi gelmez; sadece lab/PSI verisi raporlanır.',
      fixHint: 'GSC / CrUX sekmesinden Chrome UX Report API key gir.',
      type: 'info',
    },
  ];

  // ---------------------------------------------------------------------------
  // Small helpers
  // ---------------------------------------------------------------------------
  function byId(id) { return document.getElementById(id); }
  function val(id) {
    const el = byId(id);
    if (!el) return '';
    if (el.type === 'checkbox') return el.checked;
    return (el.value || '').trim();
  }
  function setField(id, value) {
    const el = byId(id);
    if (!el) return;
    if (el.type === 'checkbox') {
      el.checked = !!value;
    } else {
      el.value = value;
    }
    // Fire change for any listeners (existing JS doesn't bind much on these,
    // but keeps the door open).
    el.dispatchEvent(new Event('change', { bubbles: true }));
  }

  function escapeHtml(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  // ---------------------------------------------------------------------------
  // Depth chip group
  // ---------------------------------------------------------------------------
  function injectDepthGroup() {
    if (document.getElementById('depthProfileBar')) return; // already injected
    const tabs = document.querySelector('.control-tabs');
    if (!tabs) {
      // App not ready; try again shortly.
      setTimeout(injectDepthGroup, 200);
      return;
    }
    const bar = document.createElement('div');
    bar.id = 'depthProfileBar';
    bar.className = 'depth-bar';
    bar.setAttribute('role', 'radiogroup');
    bar.setAttribute('aria-label', 'Kontrol profili');
    bar.innerHTML = [
      '<span class="depth-label">Kontrol profili <span class="help-dot" title="Ön Kontrol: yayın öncesi revizyon. SEO: standart sayfa SEO. Kalite: içerik/E-E-A-T. Derin: kapsamlı teknik audit. Özel: manuel ayarları korur.">?</span></span>',
      '<div class="depth-chips">',
      Object.entries(DEPTH_PROFILES).map(([key, p]) =>
        `<button type="button" class="depth-chip" data-depth="${key}" title="${escapeHtml(p.help)}">${escapeHtml(p.label)}</button>`
      ).join(''),
      '</div>',
      '<span class="depth-hint" id="depthHint"></span>',
    ].join('');
    tabs.parentNode.insertBefore(bar, tabs);

    bar.addEventListener('click', function (ev) {
      const btn = ev.target.closest('[data-depth]');
      if (!btn) return;
      applyDepthProfile(btn.dataset.depth, /*announce*/ true);
    });

    // Restore last chosen depth from localStorage
    let last = '';
    try { last = localStorage.getItem('seoAuditDepthProfile') || ''; } catch (_) {}
    if (DEPTH_PROFILES[last]) {
      applyDepthProfile(last, false);
    } else {
      // No prior choice: highlight "Ön Kontrol" as default but DO NOT apply (don't
      // override user-loaded project profile values).
      const def = bar.querySelector('[data-depth="on_kontrol"]');
      if (def) def.classList.add('is-default');
    }
  }

  function applyDepthProfile(key, announce) {
    const profile = DEPTH_PROFILES[key];
    if (!profile) return;
    Object.entries(profile.fields).forEach(([fieldId, value]) => setField(fieldId, value));

    // Derin: smart-enable keyed features only when integration_status confirms
    // we actually have the credentials. We read the cached status filled by
    // the startup modal; if not yet loaded, fetch it lazily.
    if (key === 'kalite') {
      ensureIntegrationStatus().then(applySmartKaliteToggles);
    }
    if (key === 'derin') {
      ensureIntegrationStatus().then(applySmartDerinToggles);
    }

    document.querySelectorAll('#depthProfileBar .depth-chip').forEach((b) => {
      b.classList.toggle('is-active', b.dataset.depth === key);
      b.classList.remove('is-default');
    });
    const hint = byId('depthHint');
    if (hint) hint.textContent = profile.help;
    try { localStorage.setItem('seoAuditDepthProfile', key); } catch (_) {}
    if (announce) {
      flashToast(`Profil uygulandı: ${profile.label}. Ayarları yine de tek tek düzenleyebilirsin.`);
    }
  }


  function applySmartKaliteToggles(intg) {
    if (!intg || !intg.keys) return;
    const k = intg.keys;
    // Kalite profile stays deterministic by default, but if a provider key exists
    // it can safely add the cheaper Source/E-E-A-T LLM pass.
    if (val('llmMode') === 'off' && (k.anthropic || k.openai || k.gemini)) {
      setField('llmMode', 'trust');
      const provider = k.anthropic ? 'claude' : (k.openai ? 'openai' : 'gemini');
      setField('llmProvider', provider);
      setField('llmMaxPages', '3');
    }
  }

  function applySmartDerinToggles(intg) {
    if (!intg || !intg.keys) return;
    const k = intg.keys;
    // LLM: enable trust mode only if at least one provider key is present.
    if (val('llmMode') === 'off' && (k.anthropic || k.openai || k.gemini)) {
      setField('llmMode', 'trust');
      // Pick the first available provider
      const provider = k.anthropic ? 'claude' : (k.openai ? 'openai' : 'gemini');
      setField('llmProvider', provider);
    }
    // GSC inspection: only enable if a token route exists
    const gscReady = !!k.gsc_access_token_env || (intg.google_oauth && intg.google_oauth.token && intg.google_oauth.token.exists);
    if (gscReady && byId('gscInspection') && !byId('gscInspection').checked) {
      setField('gscInspection', true);
    }
    // GA4: enable only if both token and property id are configured at env level
    if (k.ga4_access_token_env && k.ga4_property_id && val('analyticsMode') === 'off') {
      setField('analyticsMode', 'ga4');
    }
  }

  // ---------------------------------------------------------------------------
  // Integration status (cached)
  // ---------------------------------------------------------------------------
  let _integrationStatusPromise = null;
  let _integrationStatusValue = null;
  function ensureIntegrationStatus() {
    if (_integrationStatusValue) return Promise.resolve(_integrationStatusValue);
    if (_integrationStatusPromise) return _integrationStatusPromise;
    _integrationStatusPromise = fetch('/api/integrations/status')
      .then((r) => r.ok ? r.json() : null)
      .then((data) => {
        _integrationStatusValue = data || { keys: {} };
        return _integrationStatusValue;
      })
      .catch(() => ({ keys: {} }));
    return _integrationStatusPromise;
  }

  // ---------------------------------------------------------------------------
  // Readiness modal
  // ---------------------------------------------------------------------------
  const READINESS_DISMISS_KEY = 'seoAuditReadinessDismissed';
  const READINESS_SESSION_KEY = 'seoAuditReadinessSeen';

  function shouldShowReadinessModal() {
    try {
      if (localStorage.getItem(READINESS_DISMISS_KEY) === '1') return false;
      if (sessionStorage.getItem(READINESS_SESSION_KEY) === '1') return false;
    } catch (_) {}
    return true;
  }
  function markReadinessSeen(permanent) {
    try {
      sessionStorage.setItem(READINESS_SESSION_KEY, '1');
      if (permanent) localStorage.setItem(READINESS_DISMISS_KEY, '1');
    } catch (_) {}
  }

  function showReadinessModal() {
    ensureIntegrationStatus().then((intg) => {
      const k = (intg && intg.keys) || {};
      const oauth = (intg && intg.google_oauth) || {};
      const items = [
        // [label, ready?, why, fix]
        ['Google PageSpeed Insights (PSI)', !!k.psi, 'CWV: LCP / INP / CLS / FCP, fırsatlar', '.env: GOOGLE_PSI_API_KEY veya Render/PSI sekmesi'],
        ['Chrome UX Report (CrUX)', !!k.crux, 'Gerçek kullanıcı 75p verisi', '.env: GOOGLE_CRUX_API_KEY veya GSC/CrUX sekmesi'],
        ['Search Console (GSC)', !!k.gsc_access_token_env || !!(oauth.token && oauth.token.exists), 'İndeks durumu, clicks/impressions, URL Inspection', 'Settings → Google OAuth bağlan, ya da GSC token gir'],
        ['Google Analytics 4 (GA4)', !!k.ga4_access_token_env && !!k.ga4_property_id, 'Sayfa bazında gerçek trafik', 'Analytics sekmesi: property ID + token'],
        ['Claude / OpenAI / Gemini (LLM)', !!(k.anthropic || k.openai || k.gemini), 'Kaynak/iddia doğrulama, E-E-A-T yorumu', '.env: ANTHROPIC_API_KEY / OPENAI_API_KEY / GEMINI_API_KEY'],
        ['Backlink provider (Ahrefs/SEMrush/Majestic/Moz)', !!(k.ahrefs || k.semrush || k.majestic || k.moz), 'Otorite, referans domain, anchor', 'Authority/SERP sekmesi veya CSV içe aktarım'],
        ['SERP provider (SerpAPI/DataForSEO)', !!(k.serpapi || k.dataforseo), 'Anahtar kelime sıralaması, kannibal risk', 'Authority/SERP sekmesi'],
      ];
      const allReady = items.every((row) => row[1]);
      const readyCount = items.filter((row) => row[1]).length;

      const rows = items.map(([label, ok, why, fix]) => {
        const badge = ok
          ? '<span class="rd-pill rd-ok">Bağlı</span>'
          : '<span class="rd-pill rd-miss">Yok</span>';
        return `<tr>
          <td>${badge}</td>
          <td><div class="rd-cap">${escapeHtml(label)}</div><div class="rd-sub">${escapeHtml(why)}</div></td>
          <td class="rd-fix">${ok ? '<span class="rd-muted">—</span>' : escapeHtml(fix)}</td>
        </tr>`;
      }).join('');

      const overlay = document.createElement('div');
      overlay.className = 'rd-overlay';
      overlay.id = 'readinessOverlay';
      overlay.innerHTML = `
        <div class="rd-modal" role="dialog" aria-modal="true" aria-labelledby="rdTitle">
          <div class="rd-head">
            <h2 id="rdTitle">Tarama öncesi hazırlık kontrolü</h2>
            <button type="button" class="rd-close" aria-label="Kapat">×</button>
          </div>
          <p class="rd-lede">
            ${allReady
              ? '<strong>Tüm entegrasyonlar hazır.</strong> Derin moda geçebilirsin.'
              : `<strong>${readyCount}/${items.length} entegrasyon bağlı.</strong> Eksik olanları doldurmadan da tarama yapabilirsin — sadece o özelliklerle ilgili veriler raporda boş kalır.`}
          </p>
          <div class="rd-table-wrap">
            <table class="rd-table">
              <thead><tr><th>Durum</th><th>Servis</th><th>Eksikse ne yapılır?</th></tr></thead>
              <tbody>${rows}</tbody>
            </table>
          </div>
          <details class="rd-tips">
            <summary>Hızlı ipuçları</summary>
            <ul>
              <li>PSI ve CrUX anahtarı Google Cloud Console’dan <strong>ücretsiz</strong> alınır; CWV almak istiyorsan ikisini de aç.</li>
              <li>GSC ve GA4 için en pratik yol: <strong>Settings → Google OAuth</strong>’a bağlanmak. Tek seferde her ikisi de açılır.</li>
              <li>LLM olmadan da kaynak/E-E-A-T deterministik HTML kontrolleri çalışır; LLM açtığında <em>iddia–kaynak</em> derinliği eklenir.</li>
              <li>Backlink/SERP <strong>off</strong> bırakılabilir; özellikle Ön Kontrol, SEO ve Kalite profillerinde otorite verisi gelmez ama başka bir şey kırılmaz.</li>
            </ul>
          </details>
          <div class="rd-actions">
            <label class="rd-noshow"><input type="checkbox" id="rdDontShow"> Bir daha gösterme</label>
            <div class="rd-btns">
              <button type="button" class="rd-secondary" id="rdGotoSettings">Settings → Integrations</button>
              <button type="button" class="rd-primary" id="rdDismiss">Anladım, devam</button>
            </div>
          </div>
        </div>
      `;
      document.body.appendChild(overlay);

      const close = () => {
        const permanent = !!overlay.querySelector('#rdDontShow')?.checked;
        markReadinessSeen(permanent);
        overlay.remove();
      };
      overlay.querySelector('.rd-close').addEventListener('click', close);
      overlay.querySelector('#rdDismiss').addEventListener('click', close);
      overlay.querySelector('#rdGotoSettings').addEventListener('click', () => {
        close();
        const settingsTab = document.querySelector('.main-tabs [data-page="settings"]');
        if (settingsTab) settingsTab.click();
      });
      overlay.addEventListener('click', (ev) => { if (ev.target === overlay) close(); });
      document.addEventListener('keydown', function escHandler(ev) {
        if (ev.key === 'Escape') { close(); document.removeEventListener('keydown', escHandler); }
      });
    });
  }

  // ---------------------------------------------------------------------------
  // Pre-flight check (wraps startAudit)
  // ---------------------------------------------------------------------------
  function wrapStartAudit() {
    if (typeof window.startAudit !== 'function') {
      // bundle not ready yet, retry shortly
      setTimeout(wrapStartAudit, 150);
      return;
    }
    if (window.startAudit.__depthWrapped) return;
    const original = window.startAudit;
    const wrapped = function () {
      ensureIntegrationStatus().then((intg) => {
        const issues = PREFLIGHT_RULES
          .filter((rule) => rule.enabledWhen())
          .map((rule) => ({ rule, ready: rule.ready(intg) }))
          .filter((row) => !row.ready);

        const blocking = issues.filter((r) => r.rule.type === 'warn');
        const info = issues.filter((r) => r.rule.type === 'info');

        if (blocking.length === 0) {
          // info-only: don't interrupt, just toast a heads-up
          if (info.length > 0) {
            flashToast(`Not: ${info.length} özellik için anahtar yok — sadece o veriler raporda eksik kalacak.`);
          }
          return original.apply(this, arguments);
        }

        // Build a confirm overlay
        const rows = [...blocking, ...info].map((row) => {
          const cls = row.rule.type === 'warn' ? 'rd-pill rd-warn' : 'rd-pill rd-info';
          const tag = row.rule.type === 'warn' ? 'Eksik' : 'Bilgi';
          return `<tr>
            <td><span class="${cls}">${tag}</span></td>
            <td><div class="rd-cap">${escapeHtml(row.rule.label)}</div><div class="rd-sub">${escapeHtml(row.rule.missingMsg)}</div></td>
            <td class="rd-fix">${escapeHtml(row.rule.fixHint)}</td>
          </tr>`;
        }).join('');

        const overlay = document.createElement('div');
        overlay.className = 'rd-overlay';
        overlay.innerHTML = `
          <div class="rd-modal" role="dialog" aria-modal="true">
            <div class="rd-head"><h2>Tarama öncesi: eksik anahtar uyarısı</h2><button type="button" class="rd-close" aria-label="Kapat">×</button></div>
            <p class="rd-lede">Aşağıdaki özellikleri açtın ama gereken anahtar/yapılandırma yok. Devam edersen bu kısımlar boş kalır.</p>
            <div class="rd-table-wrap">
              <table class="rd-table">
                <thead><tr><th>Durum</th><th>Özellik</th><th>Nasıl çözülür?</th></tr></thead>
                <tbody>${rows}</tbody>
              </table>
            </div>
            <div class="rd-actions">
              <span class="rd-muted">Ayarları düzeltip tekrar denemek için iptal et.</span>
              <div class="rd-btns">
                <button type="button" class="rd-secondary" id="rdCancel">İptal</button>
                <button type="button" class="rd-primary" id="rdContinue">Yine de devam et</button>
              </div>
            </div>
          </div>`;
        document.body.appendChild(overlay);
        overlay.querySelector('.rd-close').addEventListener('click', () => overlay.remove());
        overlay.querySelector('#rdCancel').addEventListener('click', () => overlay.remove());
        overlay.querySelector('#rdContinue').addEventListener('click', () => {
          overlay.remove();
          original.call(window);
        });
      });
    };
    wrapped.__depthWrapped = true;
    window.startAudit = wrapped;
  }

  // ---------------------------------------------------------------------------
  // Lightweight toast (no dependency on bundle's UI helpers)
  // ---------------------------------------------------------------------------
  function flashToast(text) {
    let host = document.getElementById('depthToastHost');
    if (!host) {
      host = document.createElement('div');
      host.id = 'depthToastHost';
      document.body.appendChild(host);
    }
    const t = document.createElement('div');
    t.className = 'depth-toast';
    t.textContent = text;
    host.appendChild(t);
    setTimeout(() => t.classList.add('is-out'), 3200);
    setTimeout(() => t.remove(), 3800);
  }

  // ---------------------------------------------------------------------------
  // Boot
  // ---------------------------------------------------------------------------
  function boot() {
    injectDepthGroup();
    wrapStartAudit();
    // Show readiness modal after a tick so the bundle finishes its own init.
    setTimeout(() => {
      if (shouldShowReadinessModal()) showReadinessModal();
    }, 400);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', boot);
  } else {
    boot();
  }

  // Expose a tiny debug surface so the user can reset state from devtools:
  //   window.SeoAuditAddon.resetReadiness()
  //   window.SeoAuditAddon.applyDepth('derin')
  window.SeoAuditAddon = {
    resetReadiness() {
      try {
        localStorage.removeItem(READINESS_DISMISS_KEY);
        sessionStorage.removeItem(READINESS_SESSION_KEY);
      } catch (_) {}
      showReadinessModal();
    },
    applyDepth(key) { applyDepthProfile(key, true); },
    profiles: DEPTH_PROFILES,
  };
})();
