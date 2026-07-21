# SEO Audit Core 1.2.0 — Fonksiyon ve Süreç Denetimi

Bu belge, Core 1.2.0 paketindeki işlevleri statik envanter, otomatik test, route smoke testi ve uçtan uca crawler/UI senaryolarıyla denetler. “Tek tek kontrol” ifadesi burada her fonksiyonun kaynak envanterine alınması ve ilgili katmanın otomatik doğrulamalardan geçirilmesi anlamındadır; 1.254 fonksiyonun her olası veri kombinasyonu manuel olarak kanıtlanmış değildir.

## Sonuç özeti

| Ölçüm | Sonuç |
|---|---:|
| Aktif Core kontrolü | 103 |
| Uygulama Python fonksiyon/metodu | 780 |
| Test Python fonksiyon/metodu | 175 |
| Python sınıfı | 97 |
| Adlandırılmış JavaScript fonksiyonu | 299 |
| Flask route | 92 |
| Route + HTTP metot bağlantısı | 105 |
| GET route smoke testi | 74/74 |
| Pytest regresyon testi | 144/144 |
| Backend crawler E2E | Başarılı |
| Browser UI E2E | Başarılı, 0 console error |
| Python compileall | Başarılı |
| JavaScript syntax | Başarılı |

## Uçtan uca doğrulanan kritik süreçler

1. URL doğrulama ve `/api/audit` job oluşturma.
2. Worker thread başlatma, tarama kuyruğu ve durum polling.
3. İki sayfalık bağlantı crawl’ı ve tamamlanmış rapor.
4. Tek sayfa scope normalizasyonu ve yalnız bir URL tarama.
5. `startAudit()` için eksik DOM alanlarına karşı güvenli değer okuma.
6. Sol menü, dashboard/denetim geçişleri ve sonuç ekranı.
7. Runtime klasörlerinin otomatik oluşturulması ve log fallback.
8. HTTP 404 gibi Werkzeug durumlarının 500’e çevrilmemesi.

## Core’da bilinçli olarak kapalı yetenekler

- JavaScript render / Playwright
- PageSpeed Insights ve CrUX
- Google Search Console ve GA4
- Access log entegrasyon ekranı
- Backlink, authority, SERP ve rank tracking
- OpenAI, Anthropic ve Gemini
- Enterprise Joomla/VF uzman kontrolleri

Bu modüllerin bazı kaynak dosyaları ortak Stage61 tabanı nedeniyle pakette bulunabilir; edition policy bunları çalıştırmaz ve Core arayüzü bunları sunmaz.

## Route denetimi

| Metot | Route | Endpoint | GET smoke |
|---|---|---|---:|
| GET | `/` | `home` | 200 |
| POST | `/api/audit` | `audit_job_routes.api_audit` | — |
| GET | `/api/backups` | `backup_routes.api_backups_list` | 200 |
| GET | `/api/backups/<path:filename>` | `backup_routes.api_backups_download` | 404 |
| GET | `/api/backups/<path:filename>/inspect` | `backup_routes.api_backups_inspect` | 404 |
| POST | `/api/backups/create` | `backup_routes.api_backups_create` | — |
| GET | `/api/backups/plan` | `backup_routes.api_backups_plan` | 200 |
| POST | `/api/backups/restore` | `backup_routes.api_backups_restore` | — |
| GET, POST | `/api/batches` | `batch_routes.api_batches` | 200 |
| DELETE, GET | `/api/batches/<batch_id>` | `batch_routes.api_batch_detail` | 404 |
| GET | `/api/batches/<batch_id>/export` | `batch_routes.api_batch_export` | 404 |
| POST | `/api/batches/<batch_id>/start` | `batch_routes.api_batch_start` | — |
| POST | `/api/batches/<batch_id>/stop` | `batch_routes.api_batch_stop` | — |
| GET | `/api/compare/<job_id>` | `analysis_routes.api_crawl_compare` | 404 |
| GET | `/api/control-registry` | `core_routes.api_control_registry` | 200 |
| POST | `/api/desktop/build-package` | `packaging_routes.api_desktop_build_package` | — |
| GET | `/api/desktop/packages` | `packaging_routes.api_desktop_packages` | 200 |
| GET | `/api/desktop/packages/<path:filename>` | `packaging_routes.api_desktop_package_download` | 404 |
| GET | `/api/desktop/status` | `packaging_routes.api_desktop_status` | 200 |
| POST | `/api/exe/build` | `packaging_routes.api_exe_build` | — |
| GET | `/api/exe/builds` | `packaging_routes.api_exe_builds` | 200 |
| GET | `/api/exe/builds/<path:filename>` | `packaging_routes.api_exe_build_download` | 404 |
| POST | `/api/exe/clean` | `packaging_routes.api_exe_clean` | — |
| GET | `/api/exe/status` | `packaging_routes.api_exe_status` | 200 |
| GET, POST | `/api/explorer/<job_id>` | `analysis_routes.api_page_explorer` | 404 |
| GET | `/api/export/<job_id>` | `export_routes.api_export` | 404 |
| GET | `/api/frontend-assets/manifest` | `frontend_feature_routes.api_frontend_assets_manifest` | 200 |
| GET | `/api/frontend-assets/status` | `frontend_feature_routes.api_frontend_assets_status` | 200 |
| GET | `/api/health` | `core_routes.api_health` | 200 |
| GET | `/api/help/controls` | `core_routes.api_help_controls` | 200 |
| GET | `/api/history-files/<job_id>` | `analysis_routes.api_history_files` | 404 |
| GET | `/api/jobs` | `audit_job_routes.api_jobs_list` | 200 |
| GET | `/api/lazy-modules/manifest` | `frontend_feature_routes.api_lazy_modules_manifest` | 200 |
| GET | `/api/lazy-modules/status` | `frontend_feature_routes.api_lazy_modules_status` | 200 |
| GET | `/api/local-settings` | `backup_routes.api_local_settings_get` | 200 |
| POST | `/api/local-settings` | `backup_routes.api_local_settings_save` | 200 |
| POST | `/api/local-settings/reset` | `backup_routes.api_local_settings_reset` | — |
| GET | `/api/offline-assets/manifest` | `frontend_feature_routes.api_offline_assets_manifest` | 200 |
| GET | `/api/offline-assets/status` | `frontend_feature_routes.api_offline_assets_status` | 200 |
| GET | `/api/production/checklist` | `production_routes.api_production_checklist` | 200 |
| GET | `/api/production/events` | `production_routes.api_production_events` | 200 |
| GET | `/api/production/status` | `production_routes.api_production_status` | 200 |
| GET, POST | `/api/projects` | `project_routes.api_projects` | 200 |
| DELETE, GET, PUT | `/api/projects/<project_id>` | `project_routes.api_project_detail` | 404 |
| GET | `/api/projects/<project_id>/effective-settings` | `project_routes.api_project_effective_settings` | 404 |
| GET | `/api/projects/<project_id>/export` | `project_routes.api_project_export` | 404 |
| POST | `/api/projects/<project_id>/profiles` | `project_routes.api_project_profile_save` | — |
| DELETE | `/api/projects/<project_id>/profiles/<profile_id>` | `project_routes.api_project_profile_delete` | — |
| POST | `/api/projects/import` | `project_routes.api_projects_import` | — |
| POST | `/api/qa/run` | `qa_routes.api_qa_run` | — |
| GET | `/api/qa/runs` | `qa_routes.api_qa_runs` | 200 |
| GET | `/api/qa/runs/<run_id>` | `qa_routes.api_qa_run_detail` | 404 |
| GET | `/api/qa/runs/<run_id>/export` | `qa_routes.api_qa_run_export` | 404 |
| GET | `/api/qa/status` | `qa_routes.api_qa_status` | 200 |
| GET | `/api/recovery/crashes` | `recovery_routes.api_recovery_crashes` | 200 |
| DELETE, GET | `/api/recovery/crashes/<crash_id>` | `recovery_routes.api_recovery_crash_detail` | 404 |
| GET | `/api/recovery/crashes/<crash_id>/export` | `recovery_routes.api_recovery_crash_export` | 404 |
| GET, POST | `/api/recovery/diagnostics` | `recovery_routes.api_recovery_diagnostics` | 200 |
| DELETE, GET, POST | `/api/recovery/safe-mode` | `recovery_routes.api_recovery_safe_mode` | 200 |
| GET | `/api/recovery/status` | `recovery_routes.api_recovery_status` | 200 |
| POST | `/api/recovery/support-bundle` | `recovery_routes.api_recovery_support_bundle` | — |
| GET, POST | `/api/report-packs` | `reportpack_routes.api_report_packs` | 200 |
| DELETE, GET | `/api/report-packs/<pack_id>` | `reportpack_routes.api_report_pack_detail` | 404 |
| GET | `/api/report-packs/<pack_id>/bundle` | `reportpack_routes.api_report_pack_bundle` | 404 |
| GET | `/api/report-packs/<pack_id>/export` | `reportpack_routes.api_report_pack_export` | 404 |
| GET, POST | `/api/report-packs/<pack_id>/white-label/export` | `reportpack_routes.api_report_pack_white_label_export` | 404 |
| POST | `/api/report-packs/<pack_id>/white-label/preview` | `reportpack_routes.api_report_pack_white_label_preview` | — |
| POST | `/api/shell/build-package` | `packaging_routes.api_shell_build_package` | — |
| GET | `/api/shell/packages` | `packaging_routes.api_shell_packages` | 200 |
| GET | `/api/shell/packages/<path:filename>` | `packaging_routes.api_shell_package_download` | 404 |
| GET | `/api/shell/status` | `packaging_routes.api_shell_status` | 200 |
| GET | `/api/status/<job_id>` | `audit_job_routes.api_status` | 404 |
| POST | `/api/stop/<job_id>` | `audit_job_routes.api_stop` | — |
| GET | `/api/table-export/export` | `frontend_feature_routes.api_table_export_export` | 200 |
| GET | `/api/table-export/manifest` | `frontend_feature_routes.api_table_export_manifest` | 200 |
| GET | `/api/table-export/status` | `frontend_feature_routes.api_table_export_status` | 200 |
| GET | `/api/table-presets/export` | `frontend_feature_routes.api_table_presets_export` | 200 |
| GET | `/api/table-presets/manifest` | `frontend_feature_routes.api_table_presets_manifest` | 200 |
| GET | `/api/table-presets/status` | `frontend_feature_routes.api_table_presets_status` | 200 |
| GET | `/api/table-views/export` | `frontend_feature_routes.api_table_views_export` | 200 |
| GET | `/api/table-views/manifest` | `frontend_feature_routes.api_table_views_manifest` | 200 |
| GET | `/api/table-views/status` | `frontend_feature_routes.api_table_views_status` | 200 |
| GET | `/api/team-preset-library/export` | `frontend_feature_routes.api_team_preset_library_export` | 200 |
| GET | `/api/team-preset-library/manifest` | `frontend_feature_routes.api_team_preset_library_manifest` | 200 |
| GET | `/api/team-preset-library/status` | `frontend_feature_routes.api_team_preset_library_status` | 200 |
| GET | `/api/ui-performance/export` | `frontend_feature_routes.api_ui_performance_export` | 200 |
| GET | `/api/ui-performance/manifest` | `frontend_feature_routes.api_ui_performance_manifest` | 200 |
| GET | `/api/ui-performance/status` | `frontend_feature_routes.api_ui_performance_status` | 200 |
| GET | `/api/ui-state/export` | `frontend_feature_routes.api_ui_state_export` | 200 |
| GET | `/api/ui-state/manifest` | `frontend_feature_routes.api_ui_state_manifest` | 200 |
| GET | `/api/ui-state/status` | `frontend_feature_routes.api_ui_state_status` | 200 |
| GET | `/favicon.ico` | `favicon` | 204 |

## Python fonksiyon ve metot envanteri

| Dosya | Satır | Tür | İmza |
|---|---:|---|---|
| `analyzers/accessibility_static_analyzer.py` | 12 | function | `extract_inline_style_map(style_text)` |
| `analyzers/accessibility_static_analyzer.py` | 22 | function | `hex_to_rgb(value)` |
| `analyzers/accessibility_static_analyzer.py` | 34 | function | `_channel_luminance(channel)` |
| `analyzers/accessibility_static_analyzer.py` | 39 | function | `contrast_ratio(rgb1, rgb2)` |
| `analyzers/accessibility_static_analyzer.py` | 49 | function | `_tag_text(tag)` |
| `analyzers/accessibility_static_analyzer.py` | 56 | function | `accessible_name_for_tag(tag, soup)` |
| `analyzers/accessibility_static_analyzer.py` | 82 | function | `compute_accessibility_score(signals)` |
| `analyzers/accessibility_static_analyzer.py` | 137 | function | `analyze_accessibility_signals_from_soup(soup)` |
| `analyzers/accessibility_static_analyzer.py` | 235 | function | `apply_accessibility_signals_to_page(page, signals, mode, source)` |
| `analyzers/content_quality_analyzer.py` | 30 | function | `jaccard_similarity(a, b)` |
| `analyzers/content_quality_analyzer.py` | 38 | function | `tokenize_words(text)` |
| `analyzers/content_quality_analyzer.py` | 42 | function | `count_sentences(text)` |
| `analyzers/content_quality_analyzer.py` | 47 | function | `count_syllables_tr(word)` |
| `analyzers/content_quality_analyzer.py` | 53 | function | `compute_readability_tr(text)` |
| `analyzers/content_quality_analyzer.py` | 73 | function | `cleaned_text_from_node(node, strip_boilerplate)` |
| `analyzers/content_quality_analyzer.py` | 87 | function | `find_main_content_node(soup)` |
| `analyzers/content_quality_analyzer.py` | 107 | function | `detect_link_position(a_tag)` |
| `analyzers/content_quality_analyzer.py` | 128 | function | `is_generic_anchor_text(text)` |
| `analyzers/content_quality_analyzer.py` | 137 | function | `domain_matches(host, patterns)` |
| `analyzers/content_quality_analyzer.py` | 142 | function | `classify_source_url(url)` |
| `analyzers/content_quality_analyzer.py` | 153 | function | `node_html_text(node)` |
| `analyzers/content_quality_analyzer.py` | 164 | function | `count_structured_citations(node)` |
| `analyzers/content_quality_analyzer.py` | 179 | function | `find_article_body_node(soup, main_node)` |
| `analyzers/content_quality_analyzer.py` | 195 | function | `has_source_section(node)` |
| `analyzers/content_quality_analyzer.py` | 211 | function | `first_paragraph_quality(main_node, title, h1)` |
| `analyzers/content_quality_analyzer.py` | 227 | function | `count_missing_table_data_labels(node)` |
| `analyzers/content_quality_analyzer.py` | 241 | function | `count_tables_missing_source01(node)` |
| `analyzers/content_quality_analyzer.py` | 266 | function | `detect_manual_joomla_body_fields(article_body)` |
| `analyzers/content_quality_analyzer.py` | 298 | function | `detect_vf_component_signals(article_body)` |
| `analyzers/content_trust_analyzer.py` | 30 | function | `same_scope(base_netloc, candidate_netloc, include_subdomains)` |
| `analyzers/content_trust_analyzer.py` | 40 | function | `clean_for_prompt(text, limit)` |
| `analyzers/content_trust_analyzer.py` | 45 | function | `thin_content_label(main_word_count)` |
| `analyzers/content_trust_analyzer.py` | 57 | function | `detect_soft_404(status_code, title, main_text, url)` |
| `analyzers/content_trust_analyzer.py` | 72 | function | `apply_content_quality_and_trust_signals(page, soup, html, final_url, response_status_code, base_netloc, include_subdomains, target_keywords)` |
| `analyzers/link_image_analyzer.py` | 24 | function | `same_scope(base_netloc, candidate_netloc, include_subdomains)` |
| `analyzers/link_image_analyzer.py` | 36 | function | `image_filename_details(src)` |
| `analyzers/link_image_analyzer.py` | 53 | function | `analyze_links_and_images(page, soup, final_url, base_netloc, include_subdomains, in_segment_fn, depth)` |
| `analyzers/onpage_head_analyzer.py` | 17 | function | `canonical_value(link, base_url)` |
| `analyzers/onpage_head_analyzer.py` | 27 | function | `apply_head_onpage_signals(page, soup, final_url, response_headers, keyword_hits_fn, html_lower)` |
| `analyzers/security_privacy_analyzer.py` | 30 | function | `has_any_pattern(text, patterns)` |
| `analyzers/security_privacy_analyzer.py` | 35 | function | `classify_tracker_domain(src_or_text)` |
| `analyzers/security_privacy_analyzer.py` | 40 | function | `get_all_header_values(response, header_name)` |
| `analyzers/security_privacy_analyzer.py` | 57 | function | `parse_hsts_header(value)` |
| `analyzers/security_privacy_analyzer.py` | 75 | function | `_split_set_cookie_chunks(raw)` |
| `analyzers/security_privacy_analyzer.py` | 119 | function | `cookie_security_counters(set_cookie_headers, is_https)` |
| `analyzers/security_privacy_analyzer.py` | 140 | function | `csp_directives(csp_value)` |
| `analyzers/security_privacy_analyzer.py` | 149 | function | `get_http_version(response)` |
| `analyzers/security_privacy_analyzer.py` | 155 | function | `normalized_base_path_url(url)` |
| `analyzers/security_privacy_analyzer.py` | 161 | function | `extract_parameter_keys(url)` |
| `analyzers/security_privacy_analyzer.py` | 173 | function | `apply_initial_security_cache_headers(page, response)` |
| `analyzers/security_privacy_analyzer.py` | 222 | function | `apply_consent_signals(page, soup, html_lower)` |
| `analyzers/security_privacy_analyzer.py` | 229 | function | `apply_resource_signals(page, soup, final_url, base_netloc, include_subdomains, third_party_domains)` |
| `analyzers/security_privacy_analyzer.py` | 288 | function | `apply_security_privacy_score(page, security_privacy_mode)` |
| `analyzers/structured_data_analyzer.py` | 26 | function | `_schema_types_from_node(node)` |
| `analyzers/structured_data_analyzer.py` | 45 | function | `apply_structured_data_signals(page, soup)` |
| `analyzers/technical_seo_analyzer.py` | 10 | function | `approximate_pixel_width(text)` |
| `analyzers/technical_seo_analyzer.py` | 24 | function | `trim_to_pixel(text, max_px)` |
| `analyzers/technical_seo_analyzer.py` | 35 | function | `jaccard_similarity(a, b)` |
| `analyzers/technical_seo_analyzer.py` | 43 | function | `flatten_schema_nodes(node)` |
| `analyzers/technical_seo_analyzer.py` | 64 | function | `parse_iso_age_days(value)` |
| `analyzers/technical_seo_analyzer.py` | 87 | function | `is_valid_hreflang(code)` |
| `analyzers/technical_seo_analyzer.py` | 96 | function | `path_depth_for_url(url)` |
| `core/app_settings.py` | 121 | function | `ensure_runtime_directories()` |
| `core/app_settings.py` | 127 | function | `setup_logging()` |
| `core/audit_config.py` | 73 | method | `AuditConfig.to_dict(self)` |
| `core/audit_helpers.py` | 22 | function | `extract_inline_style_map(style_text)` |
| `core/audit_helpers.py` | 31 | function | `hex_to_rgb(value)` |
| `core/audit_helpers.py` | 39 | function | `_channel_luminance(channel)` |
| `core/audit_helpers.py` | 43 | function | `contrast_ratio(rgb1, rgb2)` |
| `core/audit_helpers.py` | 51 | function | `safe_local_path(raw)` |
| `core/audit_helpers.py` | 57 | function | `classify_request_exception(exc)` |
| `core/audit_helpers.py` | 79 | function | `safe_counter_value(counter, key)` |
| `core/audit_helpers.py` | 85 | function | `decode_response_content(response)` |
| `core/audit_helpers.py` | 104 | function | `safe_int(value, default)` |
| `core/audit_helpers.py` | 110 | function | `safe_float(value, default)` |
| `core/audit_helpers.py` | 116 | function | `domain_key(url)` |
| `core/audit_helpers.py` | 120 | function | `walk_dom_metrics(root)` |
| `core/audit_helpers.py` | 135 | function | `normalized_base_path_url(url)` |
| `core/audit_helpers.py` | 140 | function | `extract_parameter_keys(url)` |
| `core/audit_helpers.py` | 151 | function | `clean_for_prompt(text, limit)` |
| `core/audit_helpers.py` | 155 | function | `llm_model_default(provider, mode)` |
| `core/audit_helpers.py` | 159 | function | `build_llm_prompt(page_payload, mode)` |
| `core/audit_helpers.py` | 195 | function | `llm_cache_key(provider, model, mode, page_url, page_text, source_payload, use_search, max_output_tokens)` |
| `core/audit_helpers.py` | 219 | function | `normalize_gsc_site_url(value, fallback_url)` |
| `core/audit_helpers.py` | 230 | function | `gsc_auth_headers(access_token)` |
| `core/audit_worker.py` | 101 | method | `AuditWorker.__init__(self, config)` |
| `core/audit_worker.py` | 297 | method | `AuditWorker._log(self, msg, level)` |
| `core/audit_worker.py` | 307 | method | `AuditWorker._progress(self, value)` |
| `core/audit_worker.py` | 311 | method | `AuditWorker.stop(self)` |
| `core/audit_worker.py` | 318 | method | `AuditWorker._stat(self, key, amount)` |
| `core/audit_worker.py` | 321 | method | `AuditWorker._stats_payload(self)` |
| `core/audit_worker.py` | 349 | method | `AuditWorker._fetch_rendered_html(self, url)` |
| `core/audit_worker.py` | 358 | method | `AuditWorker._render_and_compare(self, url, raw_html, base_netloc)` |
| `core/audit_worker.py` | 370 | method | `AuditWorker._apply_render_result(self, page, result)` |
| `core/audit_worker.py` | 373 | method | `AuditWorker._keyword_hits(self, text)` |
| `core/audit_worker.py` | 379 | method | `AuditWorker._single_target_url(self)` |
| `core/audit_worker.py` | 387 | method | `AuditWorker._in_segment(self, url)` |
| `core/audit_worker.py` | 404 | method | `AuditWorker._site_access(self)` |
| `core/audit_worker.py` | 412 | method | `AuditWorker._fetch_robots(self, final_url)` |
| `core/audit_worker.py` | 415 | method | `AuditWorker._load_robot_parser(self, robots_url)` |
| `core/audit_worker.py` | 418 | method | `AuditWorker._allowed_by_robots(self, url)` |
| `core/audit_worker.py` | 428 | method | `AuditWorker._is_safe_target(self, url)` |
| `core/audit_worker.py` | 431 | method | `AuditWorker._safe_request(self, method, url, allow_redirects, stream, timeout, max_redirects, **kwargs)` |
| `core/audit_worker.py` | 455 | method | `AuditWorker._fetch_sitemaps(self, final_url, robots_url)` |
| `core/audit_worker.py` | 469 | method | `AuditWorker._parse_page(self, url, final_url, response, depth, base_netloc)` |
| `core/audit_worker.py` | 590 | method | `AuditWorker._apply_scope_to_results(self, general, pages, links, images)` |
| `core/audit_worker.py` | 619 | method | `AuditWorker._crawl(self)` |
| `core/audit_worker.py` | 864 | method | `AuditWorker._postprocess_links(self, pages, links)` |
| `core/audit_worker.py` | 910 | method | `AuditWorker._enrich_link_graph(self, pages, links)` |
| `core/audit_worker.py` | 939 | method | `AuditWorker._enrich_images(self, images)` |
| `core/audit_worker.py` | 962 | method | `AuditWorker._sitewide_checks(self, general, pages, links, images)` |
| `core/audit_worker.py` | 1070 | method | `AuditWorker._fetch_pagespeed(self, general, url, pages)` |
| `core/audit_worker.py` | 1086 | method | `AuditWorker._apply_gsc_search_analytics(self, general, pages)` |
| `core/audit_worker.py` | 1152 | method | `AuditWorker._apply_gsc_url_inspection(self, general, pages)` |
| `core/audit_worker.py` | 1212 | method | `AuditWorker._apply_security_privacy_summary(self, general, pages)` |
| `core/audit_worker.py` | 1234 | method | `AuditWorker._build_issue_groups(self, general, pages, links, images, metrics, opps)` |
| `core/audit_worker.py` | 2038 | method | `AuditWorker._fetch_source_excerpt(self, url)` |
| `core/audit_worker.py` | 2058 | method | `AuditWorker._run_llm_trust_audit(self, pages)` |
| `core/audit_worker.py` | 2228 | method | `AuditWorker._score(self, issue_groups, metrics, total_pages)` |
| `core/audit_worker.py` | 2321 | method | `AuditWorker._report_owner_for_issue(self, group)` |
| `core/audit_worker.py` | 2341 | method | `AuditWorker._report_effort_for_issue(self, group)` |
| `core/audit_worker.py` | 2353 | method | `AuditWorker._report_priority_for_issue(self, group)` |
| `core/audit_worker.py` | 2382 | method | `AuditWorker._report_sample_urls(self, group, limit)` |
| `core/audit_worker.py` | 2394 | method | `AuditWorker._first_action_for_issue(self, group)` |
| `core/audit_worker.py` | 2402 | method | `AuditWorker._build_report_workflow(self, general, pages, groups, metrics, opps)` |
| `core/audit_worker.py` | 2474 | method | `AuditWorker._compare_with_previous(self, domain, current_groups, current_general)` |
| `core/audit_worker.py` | 2540 | method | `AuditWorker._save_snapshot(self, snapshot)` |
| `core/audit_worker.py` | 2546 | method | `AuditWorker._load_recent_history(self, domain, limit)` |
| `core/audit_worker.py` | 2570 | method | `AuditWorker._build_index_checks(self, final_url)` |
| `core/audit_worker.py` | 2575 | method | `AuditWorker._apply_access_log_analysis(self, general, pages)` |
| `core/audit_worker.py` | 2587 | method | `AuditWorker._apply_ga4_analytics(self, general, pages)` |
| `core/audit_worker.py` | 2601 | method | `AuditWorker._read_csv_file(self, path, max_rows)` |
| `core/audit_worker.py` | 2604 | method | `AuditWorker._parse_backlink_csv(self, general, pages)` |
| `core/audit_worker.py` | 2607 | method | `AuditWorker._parse_serp_csv(self, general, pages)` |
| `core/audit_worker.py` | 2618 | method | `AuditWorker._dict_to_backlink_row(self, row, general)` |
| `core/audit_worker.py` | 2621 | method | `AuditWorker._dict_to_serp_row(self, row, general)` |
| `core/audit_worker.py` | 2632 | method | `AuditWorker._fetch_api_provider_data(self, general)` |
| `core/audit_worker.py` | 2635 | method | `AuditWorker._apply_authority_serp_analysis(self, general, pages)` |
| `core/audit_worker.py` | 2638 | method | `AuditWorker._build_authority_serp_issue_groups(self, general, pages)` |
| `core/audit_worker.py` | 2641 | method | `AuditWorker._build_analytics_issue_groups(self, general, pages)` |
| `core/audit_worker.py` | 2696 | method | `AuditWorker.run(self)` |
| `core/audit_worker.py` | 1239 | function | `add(group)` |
| `core/audit_worker.py` | 2239 | function | `_penalty(count, k)` |
| `core/audit_worker.py` | 2277 | function | `score_for(category, sections)` |
| `core/audit_worker.py` | 2448 | function | `count_by(key)` |
| `core/control_status_model.py` | 16 | function | `_get(obj, name, default)` |
| `core/control_status_model.py` | 22 | function | `_item(key, label, status, reason, checked, total, family)` |
| `core/control_status_model.py` | 37 | function | `_status_from_external(raw_status, enabled, ok_values)` |
| `core/control_status_model.py` | 51 | function | `summarize_control_statuses(items)` |
| `core/control_status_model.py` | 64 | function | `build_control_run_state(worker, general, pages, metrics, issue_groups, llm_summary)` |
| `core/crawler_engine.py` | 36 | function | `default_log(_message)` |
| `core/crawler_engine.py` | 40 | function | `safe_request(session, method, url, stop_requested, is_safe_target, allow_redirects, stream, timeout, max_redirects, **kwargs)` |
| `core/crawler_engine.py` | 116 | function | `site_access(start_url, safe_request_fn, timeout, log_fn)` |
| `core/crawler_engine.py` | 134 | function | `fetch_robots(final_url, safe_request_fn, timeout)` |
| `core/crawler_engine.py` | 145 | function | `load_robot_parser(robots_url, safe_request_fn, timeout)` |
| `core/crawler_engine.py` | 158 | function | `_valid_lastmod(value)` |
| `core/crawler_engine.py` | 171 | function | `fetch_sitemaps(final_url, robots_url, safe_request_fn, is_safe_target, stop_requested, timeout, log_fn, max_validation_files)` |
| `core/crawler_engine.py` | 214 | function | `walk_sitemap(candidate)` |
| `core/edition_policy.py` | 22 | function | `enforce_payload(raw)` |
| `core/edition_policy.py` | 52 | function | `apply_worker_policy(worker)` |
| `core/edition_policy.py` | 85 | function | `filter_issue_groups(groups)` |
| `core/edition_policy.py` | 89 | function | `filter_control_run_state(state)` |
| `core/issue_builder.py` | 8 | function | `build_issue_group(code, severity, category, section, title, why, fix, columns, rows, sample_value)` |
| `core/job_store.py` | 64 | method | `JobStore.__init__(self, db_path)` |
| `core/job_store.py` | 70 | method | `JobStore._init_schema(self)` |
| `core/job_store.py` | 76 | method | `JobStore._connection(self)` |
| `core/job_store.py` | 97 | method | `JobStore.upsert(self, job_id, status, progress, started_at, finished_at, error, domain, project_id, snapshot, logs_tail)` |
| `core/job_store.py` | 155 | method | `JobStore.mark_interrupted_jobs(self)` |
| `core/job_store.py` | 171 | method | `JobStore.delete(self, job_id)` |
| `core/job_store.py` | 177 | method | `JobStore.cleanup_old(self, keep_days)` |
| `core/job_store.py` | 187 | method | `JobStore.load(self, job_id)` |
| `core/job_store.py` | 196 | method | `JobStore.list(self, limit, status)` |
| `core/job_store.py` | 209 | method | `JobStore.count(self)` |
| `core/job_store.py` | 214 | method | `JobStore._row_to_dict(self, row, include_snapshot)` |
| `desktop_shell_launcher.py` | 18 | function | `_find_free_port(preferred, host)` |
| `desktop_shell_launcher.py` | 32 | function | `_wait_for_http(url, timeout)` |
| `desktop_shell_launcher.py` | 44 | function | `_start_flask_server(host, port, debug)` |
| `desktop_shell_launcher.py` | 56 | function | `_open_pywebview(url, title, width, height, resizable)` |
| `desktop_shell_launcher.py` | 70 | function | `launch(host, port, mode, title, width, height, open_path, debug)` |
| `desktop_shell_launcher.py` | 106 | function | `main(argv)` |
| `desktop_shell_launcher.py` | 48 | function | `run()` |
| `frontend/audit_control_registry.py` | 12 | function | `get_control_registry()` |
| `frontend/audit_control_registry.py` | 16 | function | `get_control_areas()` |
| `frontend/audit_control_registry.py` | 20 | function | `summarize_registry(registry)` |
| `frontend/audit_control_registry.py` | 41 | function | `build_control_registry_payload(app_version)` |
| `frontend/frontend_assets.py` | 43 | function | `_read(path)` |
| `frontend/frontend_assets.py` | 49 | function | `_asset_info(root, rel)` |
| `frontend/frontend_assets.py` | 63 | function | `build_frontend_asset_manifest(root)` |
| `frontend/frontend_assets.py` | 81 | function | `scan_inline_frontend_markers(root)` |
| `frontend/frontend_assets.py` | 97 | function | `frontend_asset_status(root)` |
| `frontend/frontend_lazy_modules.py` | 17 | function | `_sha256(data)` |
| `frontend/frontend_lazy_modules.py` | 20 | function | `_asset_info(root, rel_path)` |
| `frontend/frontend_lazy_modules.py` | 27 | function | `build_lazy_module_manifest(root)` |
| `frontend/frontend_lazy_modules.py` | 42 | function | `lazy_module_status(root)` |
| `frontend/frontend_lazy_modules.py` | 50 | function | `add(code, ok, detail, severity)` |
| `frontend/frontend_state_virtualization.py` | 18 | function | `_read(path)` |
| `frontend/frontend_state_virtualization.py` | 22 | function | `_sha256(data)` |
| `frontend/frontend_state_virtualization.py` | 26 | function | `_asset_info(root, rel_path)` |
| `frontend/frontend_state_virtualization.py` | 40 | function | `_env_int(name, default)` |
| `frontend/frontend_state_virtualization.py` | 49 | function | `_feature_checks(root)` |
| `frontend/frontend_state_virtualization.py` | 76 | function | `build_ui_state_virtualization_manifest(root)` |
| `frontend/frontend_state_virtualization.py` | 123 | function | `ui_state_virtualization_status(root)` |
| `frontend/frontend_state_virtualization.py` | 139 | function | `ui_state_virtualization_markdown(payload)` |
| `frontend/frontend_state_virtualization.py` | 166 | function | `ui_state_virtualization_csv(payload)` |
| `frontend/frontend_state_virtualization.py` | 56 | function | `add(code, ok, detail, severity, evidence)` |
| `frontend/frontend_table_export.py` | 29 | function | `_read(path)` |
| `frontend/frontend_table_export.py` | 36 | function | `_sha256(path)` |
| `frontend/frontend_table_export.py` | 46 | function | `_gzip_size(path)` |
| `frontend/frontend_table_export.py` | 52 | function | `_asset(root, rel)` |
| `frontend/frontend_table_export.py` | 63 | function | `build_table_export_manifest(root)` |
| `frontend/frontend_table_export.py` | 155 | function | `write_table_export_manifest(root)` |
| `frontend/frontend_table_export.py` | 164 | function | `table_export_status(root)` |
| `frontend/frontend_table_export.py` | 188 | function | `table_export_markdown(payload)` |
| `frontend/frontend_table_export.py` | 206 | function | `table_export_csv(payload)` |
| `frontend/frontend_table_presets.py` | 30 | function | `_read(path)` |
| `frontend/frontend_table_presets.py` | 37 | function | `_sha256(path)` |
| `frontend/frontend_table_presets.py` | 47 | function | `_gzip_size(path)` |
| `frontend/frontend_table_presets.py` | 53 | function | `_asset(root, rel)` |
| `frontend/frontend_table_presets.py` | 64 | function | `build_table_presets_manifest(root)` |
| `frontend/frontend_table_presets.py` | 154 | function | `write_table_presets_manifest(root)` |
| `frontend/frontend_table_presets.py` | 163 | function | `table_presets_status(root)` |
| `frontend/frontend_table_presets.py` | 188 | function | `table_presets_markdown(payload)` |
| `frontend/frontend_table_presets.py` | 206 | function | `table_presets_csv(payload)` |
| `frontend/frontend_table_views.py` | 31 | function | `_read(path)` |
| `frontend/frontend_table_views.py` | 38 | function | `_sha256(path)` |
| `frontend/frontend_table_views.py` | 48 | function | `_gzip_size(path)` |
| `frontend/frontend_table_views.py` | 54 | function | `_asset(path, rel)` |
| `frontend/frontend_table_views.py` | 65 | function | `build_table_views_manifest(root)` |
| `frontend/frontend_table_views.py` | 155 | function | `write_table_views_manifest(root)` |
| `frontend/frontend_table_views.py` | 164 | function | `table_views_status(root)` |
| `frontend/frontend_table_views.py` | 187 | function | `table_views_markdown(payload)` |
| `frontend/frontend_table_views.py` | 205 | function | `table_views_csv(payload)` |
| `frontend/frontend_team_preset_library.py` | 31 | function | `_read(path)` |
| `frontend/frontend_team_preset_library.py` | 38 | function | `_sha256(path)` |
| `frontend/frontend_team_preset_library.py` | 48 | function | `_gzip_size(path)` |
| `frontend/frontend_team_preset_library.py` | 54 | function | `_asset(root, rel)` |
| `frontend/frontend_team_preset_library.py` | 65 | function | `build_team_preset_library_manifest(root)` |
| `frontend/frontend_team_preset_library.py` | 150 | function | `write_team_preset_library_manifest(root)` |
| `frontend/frontend_team_preset_library.py` | 159 | function | `team_preset_library_status(root)` |
| `frontend/frontend_team_preset_library.py` | 184 | function | `team_preset_library_markdown(payload)` |
| `frontend/frontend_team_preset_library.py` | 202 | function | `team_preset_library_csv(payload)` |
| `frontend/help_controls.py` | 142 | function | `build_help_payload(app_version)` |
| `frontend/offline_assets.py` | 52 | function | `_read(path)` |
| `frontend/offline_assets.py` | 58 | function | `_asset_info(root, rel)` |
| `frontend/offline_assets.py` | 72 | function | `_remote_rows(name, text)` |
| `frontend/offline_assets.py` | 91 | function | `scan_offline_asset_dependencies(root)` |
| `frontend/offline_assets.py` | 128 | function | `build_offline_asset_manifest(root)` |
| `frontend/offline_assets.py` | 167 | function | `offline_asset_status(root)` |
| `frontend/ui_performance_budget.py` | 76 | function | `_read_text(path)` |
| `frontend/ui_performance_budget.py` | 82 | function | `_read_bytes(path)` |
| `frontend/ui_performance_budget.py` | 88 | function | `_gzip_size(data)` |
| `frontend/ui_performance_budget.py` | 94 | function | `_asset_info(root, rel)` |
| `frontend/ui_performance_budget.py` | 111 | function | `load_ui_budgets()` |
| `frontend/ui_performance_budget.py` | 126 | function | `_budget_check(code, title, value, limit, unit, warn_ratio)` |
| `frontend/ui_performance_budget.py` | 150 | function | `_count_css_rules(css_text)` |
| `frontend/ui_performance_budget.py` | 156 | function | `_top_css_selectors(css_text, limit)` |
| `frontend/ui_performance_budget.py` | 172 | function | `_function_count(js_text)` |
| `frontend/ui_performance_budget.py` | 176 | function | `_event_listener_count(js_text)` |
| `frontend/ui_performance_budget.py` | 180 | function | `analyze_ui_performance(root)` |
| `frontend/ui_performance_budget.py` | 297 | function | `build_ui_performance_manifest(root)` |
| `frontend/ui_performance_budget.py` | 306 | function | `ui_performance_markdown(payload)` |
| `frontend/ui_performance_budget.py` | 333 | function | `ui_performance_csv(payload)` |
| `ops/batch_manager.py` | 21 | function | `now_iso()` |
| `ops/batch_manager.py` | 25 | function | `safe_slug(value, fallback)` |
| `ops/batch_manager.py` | 32 | function | `strip_secret_settings(data)` |
| `ops/batch_manager.py` | 63 | method | `BatchItem.to_dict(self)` |
| `ops/batch_manager.py` | 84 | method | `BatchRun.counts(self)` |
| `ops/batch_manager.py` | 90 | method | `BatchRun.progress(self)` |
| `ops/batch_manager.py` | 97 | method | `BatchRun.log(self, message)` |
| `ops/batch_manager.py` | 101 | method | `BatchRun.to_dict(self, include_secret_settings)` |
| `ops/batch_manager.py` | 113 | method | `BatchManager.__init__(self, data_dir)` |
| `ops/batch_manager.py` | 121 | method | `BatchManager._path(self, batch_id)` |
| `ops/batch_manager.py` | 124 | method | `BatchManager._load_existing(self)` |
| `ops/batch_manager.py` | 150 | method | `BatchManager.save(self, run)` |
| `ops/batch_manager.py` | 153 | method | `BatchManager.list(self)` |
| `ops/batch_manager.py` | 159 | method | `BatchManager.get(self, batch_id)` |
| `ops/batch_manager.py` | 163 | method | `BatchManager.create(self, name, items, base_settings, run_mode)` |
| `ops/batch_manager.py` | 200 | method | `BatchManager.stop(self, batch_id)` |
| `ops/batch_manager.py` | 213 | method | `BatchManager.delete(self, batch_id)` |
| `ops/batch_manager.py` | 228 | method | `BatchManager.start(self, batch_id, runner, poller, stopper)` |
| `ops/batch_manager.py` | 252 | method | `BatchManager._run_thread(self, batch_id, runner, poller, stopper)` |
| `ops/batch_manager.py` | 342 | method | `BatchManager.export_items_csv(self, batch_id)` |
| `ops/crash_diagnostics.py` | 45 | function | `utc_now()` |
| `ops/crash_diagnostics.py` | 49 | function | `data_dir(base_dir)` |
| `ops/crash_diagnostics.py` | 53 | function | `ensure_dirs(base_dir)` |
| `ops/crash_diagnostics.py` | 68 | function | `_is_secret_key(key)` |
| `ops/crash_diagnostics.py` | 73 | function | `redact(value, key)` |
| `ops/crash_diagnostics.py` | 89 | function | `safe_env_flags()` |
| `ops/crash_diagnostics.py` | 112 | function | `tail_file(path, max_lines, max_bytes)` |
| `ops/crash_diagnostics.py` | 128 | function | `_safe_mode_path(base_dir)` |
| `ops/crash_diagnostics.py` | 132 | function | `get_safe_mode_status(base_dir)` |
| `ops/crash_diagnostics.py` | 149 | function | `set_safe_mode(base_dir, enabled, reason, profile)` |
| `ops/crash_diagnostics.py` | 163 | function | `reset_safe_mode(base_dir)` |
| `ops/crash_diagnostics.py` | 170 | function | `parse_bool(value, default)` |
| `ops/crash_diagnostics.py` | 178 | function | `apply_safe_mode_to_payload(base_dir, payload)` |
| `ops/crash_diagnostics.py` | 221 | function | `crash_report_path(base_dir, crash_id)` |
| `ops/crash_diagnostics.py` | 226 | function | `record_crash(base_dir, error, context, tb)` |
| `ops/crash_diagnostics.py` | 250 | function | `list_crashes(base_dir, limit)` |
| `ops/crash_diagnostics.py` | 269 | function | `load_crash(base_dir, crash_id)` |
| `ops/crash_diagnostics.py` | 283 | function | `delete_crash(base_dir, crash_id)` |
| `ops/crash_diagnostics.py` | 295 | function | `crash_markdown(crash)` |
| `ops/crash_diagnostics.py` | 324 | function | `system_fingerprint(base_dir)` |
| `ops/crash_diagnostics.py` | 339 | function | `probe_module(name)` |
| `ops/crash_diagnostics.py` | 348 | function | `check_writeable(path)` |
| `ops/crash_diagnostics.py` | 359 | function | `run_diagnostics(base_dir, app, jobs_snapshot)` |
| `ops/crash_diagnostics.py` | 415 | function | `diagnostics_markdown(payload)` |
| `ops/crash_diagnostics.py` | 440 | function | `diagnostics_csv(payload)` |
| `ops/crash_diagnostics.py` | 451 | function | `build_support_bundle(base_dir, diagnostics)` |
| `ops/crash_diagnostics.py` | 186 | function | `set_if_changed(key, value)` |
| `ops/desktop_packaging.py` | 42 | function | `_now()` |
| `ops/desktop_packaging.py` | 46 | function | `_run(cmd, cwd, timeout)` |
| `ops/desktop_packaging.py` | 75 | function | `_read_requirements()` |
| `ops/desktop_packaging.py` | 82 | function | `_playwright_status()` |
| `ops/desktop_packaging.py` | 99 | function | `desktop_environment_status(include_playwright_probe)` |
| `ops/desktop_packaging.py` | 154 | function | `_should_exclude(path, root)` |
| `ops/desktop_packaging.py` | 167 | function | `_write_zip(zf, file_path, arcname)` |
| `ops/desktop_packaging.py` | 171 | function | `create_portable_source_bundle(output_dir, include_empty_runtime_dirs, include_playwright_probe)` |
| `ops/desktop_packaging.py` | 226 | function | `_portable_readme()` |
| `ops/desktop_packaging.py` | 265 | function | `latest_desktop_packages(limit)` |
| `ops/desktop_shell_packaging.py` | 44 | function | `_now()` |
| `ops/desktop_shell_packaging.py` | 48 | function | `_run(cmd, timeout)` |
| `ops/desktop_shell_packaging.py` | 72 | function | `_module_probe(module_name, attr_name)` |
| `ops/desktop_shell_packaging.py` | 79 | function | `desktop_shell_status(probe_webview)` |
| `ops/desktop_shell_packaging.py` | 121 | function | `_should_exclude(path, root)` |
| `ops/desktop_shell_packaging.py` | 134 | function | `_launcher_readme()` |
| `ops/desktop_shell_packaging.py` | 178 | function | `create_shell_bundle(output_dir, include_empty_runtime_dirs, probe_webview)` |
| `ops/desktop_shell_packaging.py` | 221 | function | `latest_shell_packages(limit)` |
| `ops/local_settings_backup.py` | 77 | function | `utc_now()` |
| `ops/local_settings_backup.py` | 81 | function | `safe_slug(value)` |
| `ops/local_settings_backup.py` | 92 | function | `deep_merge(base, incoming)` |
| `ops/local_settings_backup.py` | 102 | function | `settings_dir(base_dir)` |
| `ops/local_settings_backup.py` | 108 | function | `backups_dir(base_dir)` |
| `ops/local_settings_backup.py` | 114 | function | `settings_path(base_dir)` |
| `ops/local_settings_backup.py` | 118 | function | `read_json(path, default)` |
| `ops/local_settings_backup.py` | 127 | function | `write_json(path, payload)` |
| `ops/local_settings_backup.py` | 134 | function | `get_local_settings(base_dir)` |
| `ops/local_settings_backup.py` | 146 | function | `save_local_settings(base_dir, payload)` |
| `ops/local_settings_backup.py` | 156 | function | `reset_local_settings(base_dir)` |
| `ops/local_settings_backup.py` | 163 | function | `_is_secret_path(path)` |
| `ops/local_settings_backup.py` | 168 | function | `_iter_files(root)` |
| `ops/local_settings_backup.py` | 179 | function | `backup_plan(base_dir, options)` |
| `ops/local_settings_backup.py` | 216 | function | `_prune_backups(base_dir, keep_latest)` |
| `ops/local_settings_backup.py` | 227 | function | `create_backup(base_dir, options, label)` |
| `ops/local_settings_backup.py` | 266 | function | `backup_readme(manifest)` |
| `ops/local_settings_backup.py` | 270 | function | `list_backups(base_dir, limit)` |
| `ops/local_settings_backup.py` | 285 | function | `inspect_backup(path)` |
| `ops/local_settings_backup.py` | 305 | function | `_safe_extract_member(zf, member, target_root)` |
| `ops/local_settings_backup.py` | 317 | function | `restore_backup(base_dir, filename, options)` |
| `ops/production_hardening.py` | 22 | function | `now_iso()` |
| `ops/production_hardening.py` | 26 | function | `parse_bool(value, default)` |
| `ops/production_hardening.py` | 39 | function | `safe_int(value, default, min_value, max_value)` |
| `ops/production_hardening.py` | 51 | function | `security_dir(base_dir)` |
| `ops/production_hardening.py` | 57 | function | `mask_sensitive(value, key)` |
| `ops/production_hardening.py` | 71 | function | `record_security_event(base_dir, event_type, detail, severity)` |
| `ops/production_hardening.py` | 88 | function | `list_security_events(base_dir, limit)` |
| `ops/production_hardening.py` | 121 | function | `get_security_config()` |
| `ops/production_hardening.py` | 161 | function | `client_key_from_request(req)` |
| `ops/production_hardening.py` | 166 | function | `has_valid_admin_token(req)` |
| `ops/production_hardening.py` | 181 | function | `endpoint_requires_admin(req)` |
| `ops/production_hardening.py` | 200 | function | `request_has_traversal(req)` |
| `ops/production_hardening.py` | 205 | function | `resolve_safe_child(base_dir, filename, allowed_suffixes)` |
| `ops/production_hardening.py` | 219 | function | `apply_security_headers(response)` |
| `ops/production_hardening.py` | 251 | function | `production_security_status(base_dir, app, app_version)` |
| `ops/production_hardening.py` | 274 | function | `production_checklist(base_dir, app)` |
| `ops/production_hardening.py` | 143 | method | `SimpleRateLimiter.__init__(self, per_minute)` |
| `ops/production_hardening.py` | 147 | method | `SimpleRateLimiter.allow(self, key, per_minute)` |
| `ops/production_hardening.py` | 281 | function | `add(code, title, status, detail, severity, evidence)` |
| `ops/project_profiles.py` | 89 | function | `now_iso()` |
| `ops/project_profiles.py` | 93 | function | `slugify(value, fallback)` |
| `ops/project_profiles.py` | 100 | function | `project_path(project_id)` |
| `ops/project_profiles.py` | 105 | function | `project_folder(project_id)` |
| `ops/project_profiles.py` | 109 | function | `read_json(path, default)` |
| `ops/project_profiles.py` | 118 | function | `write_json(path, data)` |
| `ops/project_profiles.py` | 125 | function | `domain_from_url(url)` |
| `ops/project_profiles.py` | 133 | function | `normalize_url_for_project(url)` |
| `ops/project_profiles.py` | 144 | function | `strip_secret_settings(settings)` |
| `ops/project_profiles.py` | 154 | function | `sanitize_profile(profile, fallback_id)` |
| `ops/project_profiles.py` | 167 | function | `normalize_segments(raw)` |
| `ops/project_profiles.py` | 194 | function | `normalize_keywords(raw)` |
| `ops/project_profiles.py` | 228 | function | `create_project_payload(payload, existing)` |
| `ops/project_profiles.py` | 271 | function | `list_projects()` |
| `ops/project_profiles.py` | 293 | function | `get_project(project_id)` |
| `ops/project_profiles.py` | 300 | function | `save_project(payload)` |
| `ops/project_profiles.py` | 308 | function | `delete_project(project_id)` |
| `ops/project_profiles.py` | 316 | function | `add_or_update_profile(project_id, profile)` |
| `ops/project_profiles.py` | 336 | function | `delete_profile(project_id, profile_id)` |
| `ops/project_profiles.py` | 351 | function | `effective_settings(project_id, profile_id, overrides)` |
| `ops/project_profiles.py` | 368 | function | `record_project_run(project_id, job_id, snapshot)` |
| `ops/project_profiles.py` | 396 | function | `import_project(payload)` |
| `ops/pyinstaller_builder.py` | 44 | function | `_now()` |
| `ops/pyinstaller_builder.py` | 48 | function | `_run(cmd, cwd, timeout)` |
| `ops/pyinstaller_builder.py` | 77 | function | `_pyinstaller_version()` |
| `ops/pyinstaller_builder.py` | 81 | function | `_playwright_browser_hint()` |
| `ops/pyinstaller_builder.py` | 94 | function | `ensure_runner_file()` |
| `ops/pyinstaller_builder.py` | 102 | function | `_spec_datas()` |
| `ops/pyinstaller_builder.py` | 113 | function | `generate_spec(app_name, onefile, console)` |
| `ops/pyinstaller_builder.py` | 172 | function | `_safe_app_name(name)` |
| `ops/pyinstaller_builder.py` | 177 | function | `pyinstaller_status(include_browser_probe)` |
| `ops/pyinstaller_builder.py` | 211 | function | `latest_exe_packages(limit)` |
| `ops/pyinstaller_builder.py` | 224 | function | `_zip_dir(src_dir, target_zip)` |
| `ops/pyinstaller_builder.py` | 237 | function | `build_pyinstaller_package(app_name, mode, console, clean, run_build, include_browser_probe, timeout)` |
| `ops/pyinstaller_builder.py` | 305 | function | `clean_pyinstaller_artifacts()` |
| `ops/qa_test_harness.py` | 356 | function | `_now_iso()` |
| `ops/qa_test_harness.py` | 360 | function | `_duration_ms(start)` |
| `ops/qa_test_harness.py` | 364 | function | `_check(code, title, status, severity, detail, start, **evidence)` |
| `ops/qa_test_harness.py` | 376 | function | `_read_text(path)` |
| `ops/qa_test_harness.py` | 380 | function | `check_required_files(root)` |
| `ops/qa_test_harness.py` | 387 | function | `check_python_syntax(root)` |
| `ops/qa_test_harness.py` | 401 | function | `check_module_imports(root)` |
| `ops/qa_test_harness.py` | 420 | function | `check_flask_routes(app)` |
| `ops/qa_test_harness.py` | 436 | function | `check_template_markers(root)` |
| `ops/qa_test_harness.py` | 458 | function | `check_frontend_asset_split(root)` |
| `ops/qa_test_harness.py` | 479 | function | `check_offline_assets(root)` |
| `ops/qa_test_harness.py` | 501 | function | `check_ui_performance_budget(root)` |
| `ops/qa_test_harness.py` | 523 | function | `check_lazy_modules(root)` |
| `ops/qa_test_harness.py` | 545 | function | `check_ui_state_virtualization(root)` |
| `ops/qa_test_harness.py` | 569 | function | `check_table_views(root)` |
| `ops/qa_test_harness.py` | 591 | function | `check_table_export(root)` |
| `ops/qa_test_harness.py` | 614 | function | `check_table_presets(root)` |
| `ops/qa_test_harness.py` | 638 | function | `check_team_preset_library(root)` |
| `ops/qa_test_harness.py` | 660 | function | `check_requirements(root)` |
| `ops/qa_test_harness.py` | 671 | function | `check_env_example(root)` |
| `ops/qa_test_harness.py` | 697 | function | `check_runtime_dirs(root)` |
| `ops/qa_test_harness.py` | 714 | function | `check_changelog(root)` |
| `ops/qa_test_harness.py` | 721 | function | `check_security_hygiene(root)` |
| `ops/qa_test_harness.py` | 741 | function | `_score(checks)` |
| `ops/qa_test_harness.py` | 767 | function | `_save_run(payload)` |
| `ops/qa_test_harness.py` | 774 | function | `check_consolidated_docs(root)` |
| `ops/qa_test_harness.py` | 783 | function | `run_qa_suite(app, root, include_imports)` |
| `ops/qa_test_harness.py` | 821 | function | `list_qa_runs(limit)` |
| `ops/qa_test_harness.py` | 839 | function | `load_qa_run(run_id)` |
| `ops/qa_test_harness.py` | 849 | function | `qa_markdown_report(payload)` |
| `ops/qa_test_harness.py` | 880 | function | `qa_csv_text(payload)` |
| `ops/qa_test_harness.py` | 352 | method | `QACheck.passed(self)` |
| `reports/client_bundle_builder.py` | 26 | function | `safe_slug(value, fallback)` |
| `reports/client_bundle_builder.py` | 33 | function | `h(value)` |
| `reports/client_bundle_builder.py` | 37 | function | `safe_int(value, default)` |
| `reports/client_bundle_builder.py` | 46 | function | `safe_float(value, default)` |
| `reports/client_bundle_builder.py` | 55 | function | `_table(rows, columns, limit)` |
| `reports/client_bundle_builder.py` | 69 | function | `_priority_class(bucket)` |
| `reports/client_bundle_builder.py` | 80 | function | `build_client_html_report(pack)` |
| `reports/client_bundle_builder.py` | 194 | function | `build_bundle_readme(pack)` |
| `reports/client_bundle_builder.py` | 226 | function | `bundle_manifest(pack)` |
| `reports/client_bundle_builder.py` | 247 | function | `build_client_delivery_bundle(pack)` |
| `reports/report_export_helpers.py` | 15 | function | `row_to_dict(row)` |
| `reports/report_export_helpers.py` | 37 | function | `serialise_cell(value)` |
| `reports/report_export_helpers.py` | 43 | function | `csv_response(rows, filename)` |
| `reports/report_export_helpers.py` | 65 | function | `build_export_payload(job_id, snapshot, app_title, app_version)` |
| `reports/report_export_helpers.py` | 92 | function | `flatten_report_tasks(snapshot, key)` |
| `reports/report_export_helpers.py` | 98 | function | `task_rows_for_export(snapshot, key)` |
| `reports/report_export_helpers.py` | 121 | function | `build_markdown_report(snapshot, app_title, app_version)` |
| `reports/report_export_helpers.py` | 147 | function | `add_task_section(title, key, limit)` |
| `reports/report_pack_builder.py` | 16 | function | `now_iso()` |
| `reports/report_pack_builder.py` | 20 | function | `safe_slug(value, fallback)` |
| `reports/report_pack_builder.py` | 27 | function | `to_dict(obj)` |
| `reports/report_pack_builder.py` | 48 | function | `safe_int(value, default)` |
| `reports/report_pack_builder.py` | 57 | function | `safe_float(value, default)` |
| `reports/report_pack_builder.py` | 66 | function | `first_non_empty(*values)` |
| `reports/report_pack_builder.py` | 73 | function | `domain_from_snapshot(snapshot)` |
| `reports/report_pack_builder.py` | 85 | function | `snapshot_title(snapshot, meta)` |
| `reports/report_pack_builder.py` | 90 | function | `normalize_snapshot(raw, meta)` |
| `reports/report_pack_builder.py` | 109 | function | `issue_weight(severity)` |
| `reports/report_pack_builder.py` | 113 | function | `priority_bucket(score)` |
| `reports/report_pack_builder.py` | 123 | function | `owner_for_issue(issue)` |
| `reports/report_pack_builder.py` | 134 | function | `issue_samples(issue, limit)` |
| `reports/report_pack_builder.py` | 148 | function | `summarize_snapshot(snapshot, pack_index)` |
| `reports/report_pack_builder.py` | 184 | function | `task_rows_from_snapshot(snapshot, key)` |
| `reports/report_pack_builder.py` | 190 | function | `merged_issue_matrix(snapshots)` |
| `reports/report_pack_builder.py` | 229 | function | `merge_task_rows(snapshots, key, limit)` |
| `reports/report_pack_builder.py` | 277 | function | `weakest_pages(snapshots, limit)` |
| `reports/report_pack_builder.py` | 316 | function | `build_markdown(pack)` |
| `reports/report_pack_builder.py` | 351 | function | `build_report_pack(name, snapshots, source)` |
| `reports/report_pack_builder.py` | 419 | function | `rows_for_kind(pack, kind)` |
| `reports/report_pack_builder.py` | 440 | function | `csv_text(rows)` |
| `reports/report_pack_builder.py` | 458 | method | `ReportPackStore.__init__(self, data_dir)` |
| `reports/report_pack_builder.py` | 462 | method | `ReportPackStore.path(self, pack_id)` |
| `reports/report_pack_builder.py` | 465 | method | `ReportPackStore.save(self, pack)` |
| `reports/report_pack_builder.py` | 471 | method | `ReportPackStore.get(self, pack_id)` |
| `reports/report_pack_builder.py` | 480 | method | `ReportPackStore.delete(self, pack_id)` |
| `reports/report_pack_builder.py` | 487 | method | `ReportPackStore.list(self)` |
| `reports/server_pdf_exporter.py` | 37 | function | `_truthy(value, default)` |
| `reports/server_pdf_exporter.py` | 50 | function | `normalise_pdf_options(raw)` |
| `reports/server_pdf_exporter.py` | 75 | function | `_ensure_pdf_ready_message(exc)` |
| `reports/server_pdf_exporter.py` | 87 | function | `html_to_pdf_bytes(html, options)` |
| `reports/server_pdf_exporter.py` | 129 | function | `build_report_pack_pdf(pack, options)` |
| `reports/server_pdf_exporter.py` | 134 | function | `build_white_label_pdf(pack, theme, options)` |
| `reports/server_pdf_exporter.py` | 139 | function | `write_pdf(path, pdf_bytes)` |
| `reports/white_label_report.py` | 17 | function | `h(value)` |
| `reports/white_label_report.py` | 21 | function | `safe_int(value, default)` |
| `reports/white_label_report.py` | 30 | function | `safe_float(value, default)` |
| `reports/white_label_report.py` | 39 | function | `safe_slug(value, fallback)` |
| `reports/white_label_report.py` | 46 | function | `_clean_hex(value, fallback)` |
| `reports/white_label_report.py` | 51 | function | `normalise_theme(raw)` |
| `reports/white_label_report.py` | 79 | function | `_table(rows, columns, limit)` |
| `reports/white_label_report.py` | 93 | function | `_priority_class(bucket)` |
| `reports/white_label_report.py` | 104 | function | `_toc(enabled)` |
| `reports/white_label_report.py` | 121 | function | `build_white_label_html_report(pack, theme)` |
| `reports/white_label_report.py` | 240 | function | `build_white_label_manifest(pack, theme)` |
| `reports/white_label_report.py` | 259 | function | `build_white_label_readme(pack, theme)` |
| `reports/white_label_report.py` | 290 | function | `build_white_label_bundle(pack, theme)` |
| `routes/analysis_routes.py` | 13 | function | `create_analysis_routes(get_job)` |
| `routes/analysis_routes.py` | 17 | function | `api_page_explorer(job_id)` |
| `routes/analysis_routes.py` | 28 | function | `api_crawl_compare(job_id)` |
| `routes/analysis_routes.py` | 38 | function | `api_history_files(job_id)` |
| `routes/audit_job_routes.py` | 11 | function | `create_audit_job_routes(base_dir, cleanup_jobs, start_audit_job_from_payload, job_status_payload, get_job)` |
| `routes/audit_job_routes.py` | 34 | function | `api_audit()` |
| `routes/audit_job_routes.py` | 52 | function | `api_status(job_id)` |
| `routes/audit_job_routes.py` | 60 | function | `api_stop(job_id)` |
| `routes/audit_job_routes.py` | 70 | function | `api_jobs_list()` |
| `routes/backup_routes.py` | 20 | function | `create_backup_routes(BACKUP_DIR, parse_bool)` |
| `routes/backup_routes.py` | 24 | function | `api_local_settings_get()` |
| `routes/backup_routes.py` | 28 | function | `api_local_settings_save()` |
| `routes/backup_routes.py` | 36 | function | `api_local_settings_reset()` |
| `routes/backup_routes.py` | 43 | function | `api_backups_plan()` |
| `routes/backup_routes.py` | 55 | function | `api_backups_list()` |
| `routes/backup_routes.py` | 59 | function | `api_backups_create()` |
| `routes/backup_routes.py` | 70 | function | `api_backups_download(filename)` |
| `routes/backup_routes.py` | 78 | function | `api_backups_inspect(filename)` |
| `routes/backup_routes.py` | 87 | function | `api_backups_restore()` |
| `routes/batch_routes.py` | 10 | function | `create_batch_routes(BATCH_MANAGER, _job_status_payload, _start_audit_job_from_payload, get_job)` |
| `routes/batch_routes.py` | 14 | function | `api_batches()` |
| `routes/batch_routes.py` | 30 | function | `api_batch_detail(batch_id)` |
| `routes/batch_routes.py` | 40 | function | `api_batch_start(batch_id)` |
| `routes/batch_routes.py` | 58 | function | `api_batch_stop(batch_id)` |
| `routes/batch_routes.py` | 63 | function | `api_batch_export(batch_id)` |
| `routes/batch_routes.py` | 41 | function | `runner(payload)` |
| `routes/batch_routes.py` | 43 | function | `poller(job_id)` |
| `routes/batch_routes.py` | 45 | function | `stopper(job_id)` |
| `routes/core_routes.py` | 24 | function | `create_core_routes(app_title, app_version, base_dir, max_concurrent_jobs, active_job_count, cleanup_jobs, report_pack_store)` |
| `routes/core_routes.py` | 42 | function | `api_health()` |
| `routes/core_routes.py` | 78 | function | `api_control_registry()` |
| `routes/core_routes.py` | 82 | function | `api_help_controls()` |
| `routes/export_routes.py` | 11 | function | `create_export_routes(get_job, domain_key, app_title, app_version)` |
| `routes/export_routes.py` | 22 | function | `api_export(job_id)` |
| `routes/frontend_feature_routes.py` | 18 | function | `_export_payload(payload, fmt, md_text, csv_text, basename)` |
| `routes/frontend_feature_routes.py` | 26 | function | `create_frontend_feature_routes(base_dir)` |
| `routes/frontend_feature_routes.py` | 31 | function | `api_frontend_assets_status()` |
| `routes/frontend_feature_routes.py` | 35 | function | `api_frontend_assets_manifest()` |
| `routes/frontend_feature_routes.py` | 39 | function | `api_offline_assets_status()` |
| `routes/frontend_feature_routes.py` | 43 | function | `api_offline_assets_manifest()` |
| `routes/frontend_feature_routes.py` | 47 | function | `api_ui_performance_status()` |
| `routes/frontend_feature_routes.py` | 51 | function | `api_ui_performance_manifest()` |
| `routes/frontend_feature_routes.py` | 55 | function | `api_ui_performance_export()` |
| `routes/frontend_feature_routes.py` | 67 | function | `api_ui_state_status()` |
| `routes/frontend_feature_routes.py` | 71 | function | `api_ui_state_manifest()` |
| `routes/frontend_feature_routes.py` | 75 | function | `api_ui_state_export()` |
| `routes/frontend_feature_routes.py` | 87 | function | `api_table_views_status()` |
| `routes/frontend_feature_routes.py` | 91 | function | `api_table_views_manifest()` |
| `routes/frontend_feature_routes.py` | 95 | function | `api_table_views_export()` |
| `routes/frontend_feature_routes.py` | 107 | function | `api_table_export_status()` |
| `routes/frontend_feature_routes.py` | 111 | function | `api_table_export_manifest()` |
| `routes/frontend_feature_routes.py` | 115 | function | `api_table_export_export()` |
| `routes/frontend_feature_routes.py` | 127 | function | `api_table_presets_status()` |
| `routes/frontend_feature_routes.py` | 131 | function | `api_table_presets_manifest()` |
| `routes/frontend_feature_routes.py` | 135 | function | `api_table_presets_export()` |
| `routes/frontend_feature_routes.py` | 147 | function | `api_team_preset_library_status()` |
| `routes/frontend_feature_routes.py` | 151 | function | `api_team_preset_library_manifest()` |
| `routes/frontend_feature_routes.py` | 155 | function | `api_team_preset_library_export()` |
| `routes/frontend_feature_routes.py` | 167 | function | `api_lazy_modules_status()` |
| `routes/frontend_feature_routes.py` | 171 | function | `api_lazy_modules_manifest()` |
| `routes/integration_routes.py` | 14 | function | `create_integration_routes()` |
| `routes/integration_routes.py` | 18 | function | `api_integrations_status()` |
| `routes/integration_routes.py` | 22 | function | `api_integrations_test()` |
| `routes/integration_routes.py` | 29 | function | `api_google_oauth_start()` |
| `routes/integration_routes.py` | 35 | function | `api_google_oauth_callback()` |
| `routes/integration_routes.py` | 46 | function | `api_google_oauth_exchange()` |
| `routes/integration_routes.py` | 52 | function | `api_google_oauth_refresh()` |
| `routes/integration_routes.py` | 57 | function | `api_google_oauth_token_status()` |
| `routes/packaging_routes.py` | 20 | function | `create_packaging_routes(DESKTOP_PACKAGE_DIR, EXE_BUILD_DIR, SHELL_PACKAGE_DIR, parse_bool)` |
| `routes/packaging_routes.py` | 24 | function | `api_desktop_status()` |
| `routes/packaging_routes.py` | 29 | function | `api_desktop_build_package()` |
| `routes/packaging_routes.py` | 39 | function | `api_desktop_packages()` |
| `routes/packaging_routes.py` | 43 | function | `api_desktop_package_download(filename)` |
| `routes/packaging_routes.py` | 51 | function | `api_exe_status()` |
| `routes/packaging_routes.py` | 56 | function | `api_exe_build()` |
| `routes/packaging_routes.py` | 73 | function | `api_exe_clean()` |
| `routes/packaging_routes.py` | 77 | function | `api_exe_builds()` |
| `routes/packaging_routes.py` | 81 | function | `api_exe_build_download(filename)` |
| `routes/packaging_routes.py` | 89 | function | `api_shell_status()` |
| `routes/packaging_routes.py` | 94 | function | `api_shell_build_package()` |
| `routes/packaging_routes.py` | 103 | function | `api_shell_packages()` |
| `routes/packaging_routes.py` | 107 | function | `api_shell_package_download(filename)` |
| `routes/production_routes.py` | 11 | function | `create_production_routes(app, base_dir, app_version, safe_int)` |
| `routes/production_routes.py` | 22 | function | `api_production_status()` |
| `routes/production_routes.py` | 26 | function | `api_production_checklist()` |
| `routes/production_routes.py` | 33 | function | `api_production_events()` |
| `routes/project_routes.py` | 18 | function | `create_project_routes()` |
| `routes/project_routes.py` | 22 | function | `api_projects()` |
| `routes/project_routes.py` | 30 | function | `api_projects_import()` |
| `routes/project_routes.py` | 36 | function | `api_project_detail(project_id)` |
| `routes/project_routes.py` | 51 | function | `api_project_profile_save(project_id)` |
| `routes/project_routes.py` | 60 | function | `api_project_profile_delete(project_id, profile_id)` |
| `routes/project_routes.py` | 68 | function | `api_project_effective_settings(project_id)` |
| `routes/project_routes.py` | 81 | function | `api_project_export(project_id)` |
| `routes/qa_routes.py` | 10 | function | `create_qa_routes(app, app_stage, safe_int, parse_bool)` |
| `routes/qa_routes.py` | 21 | function | `api_qa_status()` |
| `routes/qa_routes.py` | 31 | function | `api_qa_run()` |
| `routes/qa_routes.py` | 38 | function | `api_qa_runs()` |
| `routes/qa_routes.py` | 42 | function | `api_qa_run_detail(run_id)` |
| `routes/qa_routes.py` | 49 | function | `api_qa_run_export(run_id)` |
| `routes/recovery_routes.py` | 12 | function | `create_recovery_routes(app, base_dir, safe_int, parse_bool, jobs_diagnostics_snapshot)` |
| `routes/recovery_routes.py` | 24 | function | `api_recovery_status()` |
| `routes/recovery_routes.py` | 34 | function | `api_recovery_diagnostics()` |
| `routes/recovery_routes.py` | 44 | function | `api_recovery_support_bundle()` |
| `routes/recovery_routes.py` | 50 | function | `api_recovery_crashes()` |
| `routes/recovery_routes.py` | 54 | function | `api_recovery_crash_detail(crash_id)` |
| `routes/recovery_routes.py` | 64 | function | `api_recovery_crash_export(crash_id)` |
| `routes/recovery_routes.py` | 74 | function | `api_recovery_safe_mode()` |
| `routes/reportpack_routes.py` | 23 | function | `create_reportpack_routes(PDF_EXPORT_DIR, REPORT_BUNDLE_DIR, REPORT_PACK_STORE, WHITE_LABEL_BUNDLE_DIR, _snapshots_for_report_pack)` |
| `routes/reportpack_routes.py` | 27 | function | `api_report_packs()` |
| `routes/reportpack_routes.py` | 45 | function | `api_report_pack_detail(pack_id)` |
| `routes/reportpack_routes.py` | 55 | function | `api_report_pack_export(pack_id)` |
| `routes/reportpack_routes.py` | 117 | function | `api_report_pack_bundle(pack_id)` |
| `routes/reportpack_routes.py` | 135 | function | `api_report_pack_white_label_export(pack_id)` |
| `routes/reportpack_routes.py` | 186 | function | `api_report_pack_white_label_preview(pack_id)` |
| `run_desktop_app.py` | 10 | function | `_open_browser(host, port)` |
| `scripts/build_exe.py` | 14 | function | `main()` |
| `scripts/build_shell_package.py` | 12 | function | `main()` |
| `scripts/run_coverage.py` | 21 | function | `main()` |
| `services/analytics_log_service.py` | 30 | function | `safe_float(value, default)` |
| `services/analytics_log_service.py` | 39 | function | `safe_int(value, default)` |
| `services/analytics_log_service.py` | 48 | function | `normalize_log_path(value)` |
| `services/analytics_log_service.py` | 70 | function | `normalize_log_path_no_query(value)` |
| `services/analytics_log_service.py` | 74 | function | `is_static_log_path(path)` |
| `services/analytics_log_service.py` | 79 | function | `parse_apache_time(raw)` |
| `services/analytics_log_service.py` | 91 | function | `classify_log_user_agent(user_agent)` |
| `services/analytics_log_service.py` | 112 | function | `parse_access_log_file(log_path, base_url, max_lines)` |
| `services/analytics_log_service.py` | 215 | function | `apply_access_log_analysis(general, pages, analytics_mode, access_log_path, access_log_max_lines, base_url, analytics_errors, log_fn)` |
| `services/analytics_log_service.py` | 281 | function | `apply_ga4_analytics(general, pages, analytics_mode, ga4_access_token, ga4_property_id, ga4_days, base_url, analytics_errors, log_fn)` |
| `services/authority_providers.py` | 37 | function | `_hostname(value)` |
| `services/authority_providers.py` | 45 | function | `_same_or_subdomain(url, target_host)` |
| `services/authority_providers.py` | 52 | function | `_target_domain(target_url)` |
| `services/authority_providers.py` | 56 | function | `_bool_from_any(value, default)` |
| `services/authority_providers.py` | 69 | function | `_float(value, default)` |
| `services/authority_providers.py` | 78 | function | `_int(value, default)` |
| `services/authority_providers.py` | 87 | function | `_headers_bearer(api_key)` |
| `services/authority_providers.py` | 95 | function | `_raise_for_response(resp, provider)` |
| `services/authority_providers.py` | 101 | function | `_blocked_ip(ip_value)` |
| `services/authority_providers.py` | 116 | function | `_allowed_custom_provider_host(host)` |
| `services/authority_providers.py` | 126 | function | `validate_custom_endpoint(endpoint)` |
| `services/authority_providers.py` | 172 | function | `_raise_for_redirect(resp, provider)` |
| `services/authority_providers.py` | 178 | function | `_parse_csv_text(text)` |
| `services/authority_providers.py` | 196 | function | `fetch_ahrefs_backlinks(api_key, target_url, limit)` |
| `services/authority_providers.py` | 237 | function | `fetch_semrush_backlinks(api_key, target_url, limit)` |
| `services/authority_providers.py` | 275 | function | `fetch_majestic_backlinks(api_key, target_url, limit)` |
| `services/authority_providers.py` | 315 | function | `fetch_moz_backlinks(api_key, target_url, limit)` |
| `services/authority_providers.py` | 349 | function | `fetch_custom_backlinks(api_key, endpoint, target_url, limit)` |
| `services/authority_providers.py` | 362 | function | `fetch_backlink_provider(provider, api_key, target_url, limit, custom_endpoint)` |
| `services/authority_providers.py` | 382 | function | `fetch_serpapi_ranks(api_key, keywords, target_url, country, device, limit_keywords)` |
| `services/authority_providers.py` | 426 | function | `_dataforseo_auth(api_key)` |
| `services/authority_providers.py` | 437 | function | `_location_code(country)` |
| `services/authority_providers.py` | 442 | function | `fetch_dataforseo_ranks(api_key, keywords, target_url, country, device, limit_keywords)` |
| `services/authority_providers.py` | 488 | function | `fetch_ahrefs_serp(api_key, keywords, target_url, country, device, limit_keywords)` |
| `services/authority_providers.py` | 529 | function | `fetch_custom_serp(api_key, endpoint, keywords, target_url, country, device, limit_keywords)` |
| `services/authority_providers.py` | 551 | function | `fetch_serp_provider(provider, api_key, keywords, target_url, country, device, limit_keywords, custom_endpoint)` |
| `services/authority_serp_service.py` | 18 | function | `first_present(row, names, default)` |
| `services/authority_serp_service.py` | 26 | function | `parse_float_any(value, default)` |
| `services/authority_serp_service.py` | 35 | function | `parse_int_any(value, default)` |
| `services/authority_serp_service.py` | 44 | function | `normalize_import_url(value, base_url)` |
| `services/authority_serp_service.py` | 59 | function | `same_domain_url(url, root_url)` |
| `services/authority_serp_service.py` | 65 | function | `normalized_base_path_url(url)` |
| `services/authority_serp_service.py` | 73 | function | `safe_local_path(value)` |
| `services/authority_serp_service.py` | 82 | function | `read_csv_file(path, max_rows)` |
| `services/authority_serp_service.py` | 106 | function | `parse_backlink_csv(general, pages, backlink_csv_path, start_url)` |
| `services/authority_serp_service.py` | 147 | function | `parse_serp_csv(general, pages, serp_csv_path, start_url, serp_engine, serp_country, serp_device)` |
| `services/authority_serp_service.py` | 178 | function | `dict_to_backlink_row(row, general, start_url, backlink_provider)` |
| `services/authority_serp_service.py` | 214 | function | `dict_to_serp_row(row, general, start_url, serp_provider, serp_engine, serp_country, serp_device)` |
| `services/authority_serp_service.py` | 238 | function | `fetch_api_provider_data(worker, general)` |
| `services/authority_serp_service.py` | 305 | function | `apply_authority_serp_analysis(worker, general, pages)` |
| `services/authority_serp_service.py` | 415 | function | `build_authority_serp_issue_groups(worker, general, pages)` |
| `services/integration_services.py` | 46 | function | `mask_secret(value, visible)` |
| `services/integration_services.py` | 55 | function | `_load_json(path)` |
| `services/integration_services.py` | 64 | function | `_save_json(path, data)` |
| `services/integration_services.py` | 69 | function | `google_oauth_config()` |
| `services/integration_services.py` | 81 | function | `build_google_oauth_url(redirect_uri, scopes)` |
| `services/integration_services.py` | 110 | function | `exchange_google_code(code, redirect_uri, state)` |
| `services/integration_services.py` | 143 | function | `refresh_google_token()` |
| `services/integration_services.py` | 173 | function | `get_google_access_token_from_store(refresh_if_needed)` |
| `services/integration_services.py` | 185 | function | `google_token_status()` |
| `services/integration_services.py` | 198 | function | `integration_status()` |
| `services/integration_services.py` | 220 | function | `_result_from_response(provider, resp, ok_codes, details)` |
| `services/integration_services.py` | 231 | function | `_origin(url)` |
| `services/integration_services.py` | 238 | function | `_bearer(token)` |
| `services/integration_services.py` | 242 | function | `test_integration(provider, payload)` |
| `services/integration_services.py` | 42 | method | `IntegrationTestResult.to_dict(self)` |
| `services/llm_client.py` | 43 | function | `_http_session()` |
| `services/llm_client.py` | 58 | function | `_post_json(url, headers, json_body, timeout, max_attempts)` |
| `services/llm_client.py` | 147 | function | `_norm(value)` |
| `services/llm_client.py` | 151 | function | `normalize_provider(provider)` |
| `services/llm_client.py` | 163 | function | `default_model_for_provider(provider, mode)` |
| `services/llm_client.py` | 179 | function | `resolve_llm_api_key(provider, api_key)` |
| `services/llm_client.py` | 193 | function | `normalise_llm_options(data)` |
| `services/llm_client.py` | 238 | function | `system_prompt_for_mode(mode)` |
| `services/llm_client.py` | 255 | function | `build_ai_prompt(mode, audit_payload)` |
| `services/llm_client.py` | 295 | function | `_compact_audit_payload(payload)` |
| `services/llm_client.py` | 320 | function | `call_llm(prompt, options, system_prompt)` |
| `services/llm_client.py` | 333 | function | `_provider_api_key(options, env_name, *fallback_env_names)` |
| `services/llm_client.py` | 344 | function | `_call_claude(prompt, options, system)` |
| `services/llm_client.py` | 374 | function | `_call_openai(prompt, options, system)` |
| `services/llm_client.py` | 407 | function | `_call_gemini(prompt, options, system)` |
| `services/llm_client.py` | 441 | function | `parse_ai_json(text)` |
| `services/llm_client.py` | 461 | function | `attach_ai_analysis_to_snapshot(worker, snapshot)` |
| `services/pagespeed_crux_service.py` | 14 | function | `safe_float(value, default)` |
| `services/pagespeed_crux_service.py` | 23 | function | `status_from_threshold(value, good_max, warn_max)` |
| `services/pagespeed_crux_service.py` | 31 | function | `normalize_psi_categories(value)` |
| `services/pagespeed_crux_service.py` | 50 | function | `normalize_crux_form_factor(value)` |
| `services/pagespeed_crux_service.py` | 55 | function | `category_score_status(score)` |
| `services/pagespeed_crux_service.py` | 65 | function | `crux_status_from_fraction(good_density)` |
| `services/pagespeed_crux_service.py` | 75 | function | `fetch_pagespeed_metrics(general, url, pages, session, psi_api_key, psi_strategy, psi_categories, crux_api_key, crux_scope, crux_form_factor, log_fn, default_timeout)` |
| `services/pagespeed_crux_service.py` | 130 | function | `add_metric(name, key, unit, good, warn, group)` |
| `services/pagespeed_crux_service.py` | 244 | function | `add_crux(name, key, good, warn, unit)` |
| `services/pinned_ip_adapter.py` | 54 | function | `_verify_or_raise(url)` |
| `services/pinned_ip_adapter.py` | 108 | function | `verified_egress_session()` |
| `services/pinned_ip_adapter.py` | 96 | method | `PinnedIPHTTPAdapter.send(self, request, **kwargs)` |
| `services/render_compare_service.py` | 17 | function | `same_scope(base_netloc, candidate_netloc, include_subdomains)` |
| `services/render_compare_service.py` | 27 | function | `walk_dom_metrics(root)` |
| `services/render_compare_service.py` | 43 | function | `normalize_compare_value(value)` |
| `services/render_compare_service.py` | 47 | function | `render_count_delta_pct(raw_value, rendered_value)` |
| `services/render_compare_service.py` | 53 | function | `collect_dom_links(soup, base_url, base_netloc, include_subdomains)` |
| `services/render_compare_service.py` | 73 | function | `extract_render_signals_from_html(html, base_url, base_netloc, include_subdomains)` |
| `services/render_compare_service.py` | 120 | function | `fetch_rendered_html(url, render_timeout_ms, render_wait_ms, user_agent, stop_requested)` |
| `services/render_compare_service.py` | 350 | function | `render_and_compare(url, raw_html, base_netloc, include_subdomains, render_timeout_ms, render_wait_ms, user_agent, stop_requested)` |
| `services/render_compare_service.py` | 428 | function | `apply_render_result(page, result, accessibility_mode)` |
| `services/segment_explorer.py` | 23 | function | `to_dict(obj)` |
| `services/segment_explorer.py` | 44 | function | `snapshot_dict(snapshot)` |
| `services/segment_explorer.py` | 53 | function | `safe_int(value, default)` |
| `services/segment_explorer.py` | 62 | function | `safe_float(value, default)` |
| `services/segment_explorer.py` | 71 | function | `status_bucket(code)` |
| `services/segment_explorer.py` | 86 | function | `url_key(url)` |
| `services/segment_explorer.py` | 101 | function | `page_url(page)` |
| `services/segment_explorer.py` | 105 | function | `first_directory(url)` |
| `services/segment_explorer.py` | 113 | function | `second_directory(url)` |
| `services/segment_explorer.py` | 123 | function | `page_type(page)` |
| `services/segment_explorer.py` | 139 | function | `issue_url_index(issue_groups)` |
| `services/segment_explorer.py` | 160 | function | `normalize_manual_segments(project)` |
| `services/segment_explorer.py` | 181 | function | `segment_matches(segment, page)` |
| `services/segment_explorer.py` | 213 | function | `auto_segments(pages)` |
| `services/segment_explorer.py` | 240 | function | `page_matches_segment(segment, page)` |
| `services/segment_explorer.py` | 246 | function | `summarize_segment(segment, pages, url_issue_idx)` |
| `services/segment_explorer.py` | 283 | function | `build_segment_summary(snapshot, project)` |
| `services/segment_explorer.py` | 304 | function | `build_facets(pages, idx)` |
| `services/segment_explorer.py` | 324 | function | `build_page_explorer(snapshot, project, filters, limit)` |
| `services/segment_explorer.py` | 400 | function | `domain_key(domain)` |
| `services/segment_explorer.py` | 407 | function | `list_history_files(domain, limit)` |
| `services/segment_explorer.py` | 431 | function | `load_history_snapshot(domain, previous_file, exclude_finished_at)` |
| `services/segment_explorer.py` | 455 | function | `changed_values(prev, cur)` |
| `services/segment_explorer.py` | 465 | function | `issue_code_counts(groups)` |
| `services/segment_explorer.py` | 469 | function | `compare_snapshots(current, previous, previous_file, project)` |
| `services/segment_explorer.py` | 544 | function | `build_stage13_report(snapshot, project)` |
| `services/url_safety.py` | 38 | function | `_cache_resolved_ips(host, ips)` |
| `services/url_safety.py` | 43 | function | `_cached_resolved_ips(host)` |
| `services/url_safety.py` | 55 | function | `clear_dns_cache()` |
| `services/url_safety.py` | 61 | function | `pinned_ip_for(host)` |
| `services/url_safety.py` | 96 | function | `normalize_url(url)` |
| `services/url_safety.py` | 105 | function | `strip_fragment(url)` |
| `services/url_safety.py` | 110 | function | `_normalize_hostname(host)` |
| `services/url_safety.py` | 121 | function | `_is_blocked_ip(ip_value)` |
| `services/url_safety.py` | 136 | function | `_resolve_hostname_ips(host)` |
| `services/url_safety.py` | 149 | function | `validate_url(url)` |
| `services/url_safety.py` | 188 | function | `verify_no_rebinding(url)` |
| `tests/test_core_120_contract.py` | 6 | function | `test_flat_sidebar_and_audit_ids_exist()` |
| `tests/test_core_120_contract.py` | 14 | function | `test_start_audit_uses_null_safe_input_helpers()` |
| `tests/test_core_120_contract.py` | 21 | function | `test_inaccessible_target_short_circuits_extra_fetches()` |
| `tests/test_core_120_contract.py` | 25 | function | `test_version_is_120()` |
| `tests/test_core_frontend_contract.py` | 6 | function | `test_start_audit_uses_safe_field_helpers()` |
| `tests/test_core_frontend_contract.py` | 13 | function | `test_core_does_not_request_google_status_without_controls()` |
| `tests/test_core_frontend_contract.py` | 17 | function | `test_http_exception_passthrough_present()` |
| `tests/test_edition_package.py` | 10 | method | `EditionPackageTests.test_edition_and_registry_count(self)` |
| `tests/test_edition_package.py` | 15 | method | `EditionPackageTests.test_enterprise_features_are_forced_off(self)` |
| `tests/test_edition_package.py` | 30 | method | `EditionPackageTests.test_render_policy(self)` |
| `tests/test_qa_harness.py` | 10 | method | `QAHarnessSmokeTest.test_suite_runs_without_flask_app(self)` |
| `tests/test_qa_harness.py` | 16 | method | `QAHarnessSmokeTest.test_markdown_and_csv_export(self)` |
| `tests/test_runtime_directories.py` | 4 | function | `test_runtime_directories_are_created()` |
| `tests/test_stage33_security_llm.py` | 12 | method | `Stage33LLMKeyFlowTest.test_ui_llm_key_is_preserved_in_options(self)` |
| `tests/test_stage33_security_llm.py` | 22 | method | `Stage33LLMKeyFlowTest.test_ui_key_precedes_environment_key(self)` |
| `tests/test_stage33_security_llm.py` | 27 | method | `Stage33LLMKeyFlowTest.test_environment_key_used_when_ui_key_missing(self)` |
| `tests/test_stage33_security_llm.py` | 34 | method | `Stage33CustomEndpointSafetyTest.test_localhost_endpoint_is_blocked(self)` |
| `tests/test_stage33_security_llm.py` | 38 | method | `Stage33CustomEndpointSafetyTest.test_private_ip_endpoint_is_blocked(self)` |
| `tests/test_stage33_security_llm.py` | 42 | method | `Stage33CustomEndpointSafetyTest.test_credentials_are_blocked(self)` |
| `tests/test_stage33_security_llm.py` | 46 | method | `Stage33CustomEndpointSafetyTest.test_public_https_ip_literal_can_pass_without_network_call(self)` |
| `tests/test_stage34_endpoints.py` | 6 | method | `CoreEndpointTests.setUp(self)` |
| `tests/test_stage34_endpoints.py` | 12 | method | `CoreEndpointTests.test_health_endpoint_returns_core_version(self)` |
| `tests/test_stage34_endpoints.py` | 18 | method | `CoreEndpointTests.test_help_controls_is_core_filtered(self)` |
| `tests/test_stage34_endpoints.py` | 25 | method | `CoreEndpointTests.test_audit_invalid_private_url_returns_400(self)` |
| `tests/test_stage34_endpoints.py` | 29 | method | `CoreEndpointTests.test_audit_valid_payload_starts_job_without_real_crawl(self)` |
| `tests/test_stage34_endpoints.py` | 36 | method | `CoreEndpointTests.test_unknown_job_status_returns_404(self)` |
| `tests/test_stage35_modularization.py` | 7 | method | `Stage35ModularizationTests.test_url_safety_rejects_private_targets(self)` |
| `tests/test_stage35_modularization.py` | 15 | method | `Stage35ModularizationTests.test_help_payload_is_versioned(self)` |
| `tests/test_stage35_modularization.py` | 23 | method | `Stage35ModularizationTests.test_audit_models_are_importable(self)` |
| `tests/test_stage36_exports.py` | 8 | method | `Stage36ExportHelperTests.test_csv_helper_accepts_dataclass_rows(self)` |
| `tests/test_stage36_exports.py` | 23 | method | `Stage36ExportHelperTests.test_issue_builder_skips_empty_rows(self)` |
| `tests/test_stage36_exports.py` | 31 | method | `Stage36ExportHelperTests.test_api_csv_export_pages_accepts_page_dataclasses(self)` |
| `tests/test_stage37_crawler_engine.py` | 18 | method | `FakeResponse.ok(self)` |
| `tests/test_stage37_crawler_engine.py` | 22 | method | `FakeResponse.is_redirect(self)` |
| `tests/test_stage37_crawler_engine.py` | 27 | method | `Stage37CrawlerEngineTests.test_safe_request_validates_redirect_target(self)` |
| `tests/test_stage37_crawler_engine.py` | 38 | method | `Stage37CrawlerEngineTests.test_fetch_sitemaps_returns_discovered_urls_and_meta(self)` |
| `tests/test_stage37_crawler_engine.py` | 47 | function | `fake_request(method, url, **kwargs)` |
| `tests/test_stage38_html_analyzers.py` | 8 | method | `Stage38AnalyzerModuleTests.test_technical_helpers_are_importable_and_stable(self)` |
| `tests/test_stage38_html_analyzers.py` | 16 | method | `Stage38AnalyzerModuleTests.test_content_quality_helpers_detect_sources_and_generic_anchor(self)` |
| `tests/test_stage38_html_analyzers.py` | 29 | method | `Stage38AnalyzerModuleTests.test_accessibility_module_scores_missing_signals(self)` |
| `tests/test_stage39_parse_modules.py` | 8 | method | `Stage39ParseModuleTests.test_link_image_analyzer_populates_rows_and_counters(self)` |
| `tests/test_stage39_parse_modules.py` | 37 | method | `Stage39ParseModuleTests.test_structured_data_analyzer_detects_invalid_faq(self)` |
| `tests/test_stage39_parse_modules.py` | 52 | method | `Stage39ParseModuleTests.test_security_privacy_score_recomputes_form_privacy_risk(self)` |
| `tests/test_stage40_onpage_trust.py` | 10 | method | `Stage40OnpageTrustTests.test_head_onpage_extracts_canonical_robots_and_semantics(self)` |
| `tests/test_stage40_onpage_trust.py` | 47 | method | `Stage40OnpageTrustTests.test_content_trust_scores_sources_and_joomla_vf_signals(self)` |
| `tests/test_stage41_services.py` | 16 | method | `Stage41ServiceModuleTests.test_render_service_extracts_dom_signals_without_playwright(self)` |
| `tests/test_stage41_services.py` | 31 | method | `Stage41ServiceModuleTests.test_pagespeed_service_uses_local_metrics_without_api(self)` |
| `tests/test_stage41_services.py` | 62 | method | `Stage41ServiceModuleTests.test_analytics_log_service_maps_googlebot_hits_to_pages(self)` |
| `tests/test_stage41_services.py` | 88 | method | `Stage41ServiceModuleTests.test_authority_serp_service_parses_csv_and_builds_issue(self)` |
| `tests/test_stage42_route_blueprints.py` | 5 | method | `Stage42RouteBlueprintTests.test_route_modules_are_registered(self)` |
| `tests/test_stage42_route_blueprints.py` | 13 | method | `Stage42RouteBlueprintTests.test_frontend_feature_endpoints_still_respond(self)` |
| `tests/test_stage42_route_blueprints.py` | 29 | method | `Stage42RouteBlueprintTests.test_export_route_lives_in_blueprint_and_keeps_404_contract(self)` |
| `tests/test_stage43_quality_pass.py` | 15 | method | `Stage43ModelDefaultsTest.test_llm_client_defaults_are_real_model_names(self)` |
| `tests/test_stage43_quality_pass.py` | 25 | method | `Stage43ModelDefaultsTest.test_web_app_and_llm_client_agree_on_claude_default(self)` |
| `tests/test_stage43_quality_pass.py` | 41 | method | `Stage43SchemaDateBugTest._make_page(self)` |
| `tests/test_stage43_quality_pass.py` | 46 | method | `Stage43SchemaDateBugTest.test_published_wins_over_modified_regardless_of_graph_order(self)` |
| `tests/test_stage43_quality_pass.py` | 66 | method | `Stage43SchemaDateBugTest.test_modified_used_when_no_published_present(self)` |
| `tests/test_stage43_quality_pass.py` | 86 | method | `Stage43PictureElementTest.test_picture_with_avif_source_counts_as_modern(self)` |
| `tests/test_stage43_quality_pass.py` | 133 | method | `Stage43CookieParserTest.test_expires_comma_is_not_a_cookie_boundary(self)` |
| `tests/test_stage43_quality_pass.py` | 153 | method | `Stage43CrawlerRedirectMethodTest.test_post_demoted_to_get_on_302(self)` |
| `tests/test_stage43_quality_pass.py` | 186 | method | `Stage43ProductionStageDynamicTest.test_stage_label_comes_from_app_version(self)` |
| `tests/test_stage43_quality_pass.py` | 200 | method | `Stage43ScoreFormulaTest._score(self, errors, warnings, notices)` |
| `tests/test_stage43_quality_pass.py` | 211 | method | `Stage43ScoreFormulaTest.test_score_keeps_moving_past_old_cap(self)` |
| `tests/test_stage43_quality_pass.py` | 218 | method | `Stage43ScoreFormulaTest.test_score_version_is_exposed(self)` |
| `tests/test_stage43_quality_pass.py` | 227 | method | `Stage43PyprojectTest.test_pyproject_declares_python_requirement(self)` |
| `tests/test_stage43_quality_pass.py` | 158 | function | `fake_request(method, url, timeout, allow_redirects, stream, **kwargs)` |
| `tests/test_stage44_ui_controls.py` | 8 | method | `CoreFlatUiControlsTest.test_flat_ui_has_grouped_sidebar_and_compact_audit_form(self)` |
| `tests/test_stage44_ui_controls.py` | 17 | method | `CoreFlatUiControlsTest.test_start_payload_is_null_safe_and_core_policy_is_enforced(self)` |
| `tests/test_stage44_ui_controls.py` | 26 | method | `CoreFlatUiControlsTest.test_offline_registry_matches_core_allowlist(self)` |
| `tests/test_stage45_menu_groups.py` | 7 | method | `CoreSidebarNavigationTest.setUp(self)` |
| `tests/test_stage45_menu_groups.py` | 12 | method | `CoreSidebarNavigationTest.test_sidebar_groups_and_primary_pages(self)` |
| `tests/test_stage45_menu_groups.py` | 17 | method | `CoreSidebarNavigationTest.test_enterprise_pages_are_not_visible_navigation(self)` |
| `tests/test_stage45_menu_groups.py` | 22 | method | `CoreSidebarNavigationTest.test_mobile_sidebar_and_dynamic_titles_are_wired(self)` |
| `tests/test_stage46_control_status.py` | 19 | method | `Stage46ControlStatusTest.test_disabled_and_unavailable_modules_are_not_counted_as_pass(self)` |
| `tests/test_stage46_control_status.py` | 63 | method | `Stage46ControlStatusTest.test_render_and_psi_success_are_counted_as_checked(self)` |
| `tests/test_stage46_control_status.py` | 116 | method | `Stage46ControlStatusTest.test_frontend_distinguishes_pass_issue_skipped_disabled_na(self)` |
| `tests/test_stage46_control_status.py` | 127 | method | `Stage46ControlStatusTest.test_web_app_attaches_control_run_state_to_report(self)` |
| `tests/test_stage47_backend_control_registry.py` | 9 | method | `CoreBackendControlRegistryTests.test_backend_registry_is_core_canonical_and_unique(self)` |
| `tests/test_stage47_backend_control_registry.py` | 22 | method | `CoreBackendControlRegistryTests.test_area_map_contains_only_core_workflows(self)` |
| `tests/test_stage47_backend_control_registry.py` | 29 | method | `CoreBackendControlRegistryTests.test_control_registry_route_and_frontend_backend_first(self)` |
| `tests/test_stage47_backend_control_registry.py` | 36 | method | `CoreBackendControlRegistryTests.test_summary_matches_core_registry_counts(self)` |
| `tests/test_stage48_route_blueprints.py` | 7 | method | `CoreRouteBlueprintTests.read(self, p)` |
| `tests/test_stage48_route_blueprints.py` | 8 | method | `CoreRouteBlueprintTests.test_required_core_blueprints_keep_public_urls(self)` |
| `tests/test_stage48_route_blueprints.py` | 19 | method | `CoreRouteBlueprintTests.test_web_app_registers_core_blueprints_and_version(self)` |
| `tests/test_stage48_route_blueprints.py` | 25 | method | `CoreRouteBlueprintTests.test_audit_routes_are_not_inline(self)` |
| `tests/test_stage49_unified_llm_client.py` | 20 | method | `Stage49UnifiedLLMClientTest.test_legacy_provider_helpers_removed_from_web_app(self)` |
| `tests/test_stage49_unified_llm_client.py` | 31 | method | `Stage49UnifiedLLMClientTest.test_web_app_delegates_page_trust_calls_to_llm_client(self)` |
| `tests/test_stage49_unified_llm_client.py` | 46 | method | `Stage49UnifiedLLMClientTest.test_llm_cache_key_accounts_for_search_and_token_settings(self)` |
| `tests/test_stage49_unified_llm_client.py` | 55 | method | `Stage49UnifiedLLMClientTest.test_provider_normalization_and_default_model_are_single_source(self)` |
| `tests/test_stage49_unified_llm_client.py` | 64 | method | `Stage49UnifiedLLMClientTest.test_resolve_llm_api_key_uses_alias_env_names(self)` |
| `tests/test_stage50_audit_config.py` | 23 | method | `Stage50AuditConfigTests.test_audit_config_is_typed_slots_dataclass(self)` |
| `tests/test_stage50_audit_config.py` | 34 | method | `Stage50AuditConfigTests.test_audit_worker_constructor_accepts_single_config_object(self)` |
| `tests/test_stage50_audit_config.py` | 42 | method | `Stage50AuditConfigTests.test_payload_builder_creates_config_then_worker(self)` |
| `tests/test_stage50_audit_config.py` | 48 | method | `Stage50AuditConfigTests.test_stage_files_are_registered(self)` |
| `tests/test_stage51_hardening.py` | 21 | method | `Stage51DnsRebindingTest.setUp(self)` |
| `tests/test_stage51_hardening.py` | 25 | method | `Stage51DnsRebindingTest.test_validate_url_caches_resolved_ips_for_later_check(self)` |
| `tests/test_stage51_hardening.py` | 34 | method | `Stage51DnsRebindingTest.test_verify_no_rebinding_detects_disjoint_reresolution(self)` |
| `tests/test_stage51_hardening.py` | 47 | method | `Stage51DnsRebindingTest.test_verify_no_rebinding_blocks_internal_ip_on_reresolution(self)` |
| `tests/test_stage51_hardening.py` | 57 | method | `Stage51DnsRebindingTest.test_verify_no_rebinding_accepts_overlapping_resolution(self)` |
| `tests/test_stage51_hardening.py` | 66 | method | `Stage51DnsRebindingTest.test_crawler_safe_request_uses_rebinding_check_by_default(self)` |
| `tests/test_stage51_hardening.py` | 80 | method | `Stage51LcpElementTest.test_general_summary_exposes_lcp_element_fields(self)` |
| `tests/test_stage51_hardening.py` | 88 | method | `Stage51LcpElementTest.test_pagespeed_parser_extracts_lcp_node_when_image(self)` |
| `tests/test_stage51_hardening.py` | 163 | method | `Stage51HreflangReciprocalTest.test_hreflang_uncovered_field_exists(self)` |
| `tests/test_stage51_hardening.py` | 169 | method | `Stage51HreflangReciprocalTest.test_sitewide_check_no_longer_caps_at_ten_targets(self)` |
| `tests/test_stage51_hardening.py` | 181 | method | `Stage51RequirementsLockTest.test_lock_file_exists_with_pins(self)` |
| `tests/test_stage51_hardening.py` | 192 | method | `Stage51CoverageScriptTest.test_run_coverage_script_exists(self)` |
| `tests/test_stage51_hardening.py` | 93 | method | `FakeSession.__init__(self, payload)` |
| `tests/test_stage51_hardening.py` | 105 | method | `FakeSession.get(self, url, params, timeout)` |
| `tests/test_stage51_hardening.py` | 108 | method | `FakeSession.post(self, *args, **kwargs)` |
| `tests/test_stage51_hardening.py` | 97 | method | `_Resp.__init__(self, payload)` |
| `tests/test_stage51_hardening.py` | 102 | method | `_Resp.json(self)` |
| `tests/test_stage51_hardening.py` | 113 | method | `_Empty.json(self)` |
| `tests/test_stage52_job_persistence.py` | 13 | method | `Stage52JobStoreBasicTest.setUp(self)` |
| `tests/test_stage52_job_persistence.py` | 18 | method | `Stage52JobStoreBasicTest.tearDown(self)` |
| `tests/test_stage52_job_persistence.py` | 21 | method | `Stage52JobStoreBasicTest.test_upsert_then_load_round_trip(self)` |
| `tests/test_stage52_job_persistence.py` | 37 | method | `Stage52JobStoreBasicTest.test_upsert_preserves_started_at_on_update(self)` |
| `tests/test_stage52_job_persistence.py` | 47 | method | `Stage52JobStoreBasicTest.test_upsert_with_snapshot_json_round_trip(self)` |
| `tests/test_stage52_job_persistence.py` | 54 | method | `Stage52JobStoreBasicTest.test_mark_interrupted_jobs_flips_running_rows(self)` |
| `tests/test_stage52_job_persistence.py` | 65 | method | `Stage52JobStoreBasicTest.test_list_returns_newest_first(self)` |
| `tests/test_stage52_job_persistence.py` | 73 | method | `Stage52JobStoreBasicTest.test_list_respects_status_filter(self)` |
| `tests/test_stage52_job_persistence.py` | 80 | method | `Stage52JobStoreBasicTest.test_delete_removes_row(self)` |
| `tests/test_stage52_job_persistence.py` | 86 | method | `Stage52JobStoreBasicTest.test_cleanup_old_drops_stale_rows(self)` |
| `tests/test_stage52_job_persistence.py` | 102 | method | `Stage52JobStoreConcurrencyTest.setUp(self)` |
| `tests/test_stage52_job_persistence.py` | 107 | method | `Stage52JobStoreConcurrencyTest.tearDown(self)` |
| `tests/test_stage52_job_persistence.py` | 110 | method | `Stage52JobStoreConcurrencyTest.test_concurrent_upserts_serialize_without_errors(self)` |
| `tests/test_stage52_job_persistence.py` | 141 | method | `Stage52WebAppIntegrationTest.test_status_endpoint_falls_back_to_persisted_snapshot(self)` |
| `tests/test_stage52_job_persistence.py` | 171 | method | `Stage52WebAppIntegrationTest.test_jobs_listing_endpoint_returns_persisted_rows(self)` |
| `tests/test_stage52_job_persistence.py` | 116 | function | `worker(idx)` |
| `tests/test_stage53_recent_reports.py` | 7 | method | `CoreRecentReportsUITest.setUpClass(cls)` |
| `tests/test_stage53_recent_reports.py` | 10 | method | `CoreRecentReportsUITest.test_recent_page_is_visible_in_sidebar(self)` |
| `tests/test_stage53_recent_reports.py` | 13 | method | `CoreRecentReportsUITest.test_recent_content_and_api_wiring(self)` |
| `tests/test_stage54_google_oauth_ui.py` | 7 | method | `CoreNoGoogleIntegrationTest.test_google_ui_and_routes_are_not_exposed(self)` |
| `tests/test_stage54_google_oauth_ui.py` | 14 | method | `CoreNoGoogleIntegrationTest.test_core_policy_discards_google_credentials(self)` |
| `tests/test_stage54_google_oauth_ui.py` | 19 | method | `CoreNoGoogleIntegrationTest.test_integration_helpers_can_remain_internal_without_route(self)` |
| `tests/test_stage55_rendered_contrast.py` | 42 | method | `Stage55JsSnippetTest.setUpClass(cls)` |
| `tests/test_stage55_rendered_contrast.py` | 45 | method | `Stage55JsSnippetTest.test_snippet_defines_resolve_background_helper(self)` |
| `tests/test_stage55_rendered_contrast.py` | 52 | method | `Stage55JsSnippetTest.test_snippet_defines_css_path_helper(self)` |
| `tests/test_stage55_rendered_contrast.py` | 58 | method | `Stage55JsSnippetTest.test_snippet_distinguishes_large_text(self)` |
| `tests/test_stage55_rendered_contrast.py` | 66 | method | `Stage55JsSnippetTest.test_snippet_emits_new_return_fields(self)` |
| `tests/test_stage55_rendered_contrast.py` | 73 | method | `Stage55PageResultFieldsTest.test_pageresult_has_rendered_contrast_fields_with_defaults(self)` |
| `tests/test_stage55_rendered_contrast.py` | 88 | method | `Stage55ApplySignalsTest._make_page(self)` |
| `tests/test_stage55_rendered_contrast.py` | 98 | method | `Stage55ApplySignalsTest.test_rendered_mode_persists_findings_to_page(self)` |
| `tests/test_stage55_rendered_contrast.py` | 124 | method | `Stage55ApplySignalsTest.test_static_mode_does_not_invent_rendered_findings(self)` |
| `tests/test_stage55_rendered_contrast.py` | 141 | method | `Stage55UiRegistryTest.test_rendered_contrast_is_not_exposed_in_core_registry(self)` |
| `tests/test_stage55_rendered_contrast.py` | 147 | method | `Stage55WebAppIssueGroupTest.test_build_issue_groups_registers_rendered_contrast_group(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 38 | method | `Stage56AdapterShapeTest.test_adapter_is_http_adapter_subclass(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 43 | method | `Stage56AdapterShapeTest.test_verified_egress_session_factory(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 54 | method | `Stage56SendVerifiesTest.setUp(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 58 | method | `Stage56SendVerifiesTest.test_send_calls_verify_no_rebinding_before_dialing(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 70 | method | `Stage56SendVerifiesTest.test_send_raises_connection_error_when_verify_rejects(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 85 | method | `Stage56SendVerifiesTest.test_send_skips_non_http_schemes(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 98 | method | `Stage56SendVerifiesTest.test_send_swallows_verify_exceptions_fail_open(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 117 | method | `Stage56UrlSafetyApiTest.setUp(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 121 | method | `Stage56UrlSafetyApiTest.test_pinned_ip_for_returns_none_on_cold_cache(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 125 | method | `Stage56UrlSafetyApiTest.test_pinned_ip_for_returns_cached_ip(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 135 | method | `Stage56UrlSafetyApiTest.test_pinned_ip_for_prefers_ipv4(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 142 | method | `Stage56UrlSafetyApiTest.test_pinned_ip_for_ip_literal_returns_itself(self)` |
| `tests/test_stage56_pinned_ip_adapter.py` | 153 | method | `Stage56AuditWorkerMountTest.test_audit_worker_mounts_adapter(self)` |
| `tests/test_stage57_profile_readiness.py` | 6 | method | `CoreProfileReadinessTest.setUp(self)` |
| `tests/test_stage57_profile_readiness.py` | 9 | method | `CoreProfileReadinessTest.test_local_profile_selector_is_inline_and_external_profile_module_removed(self)` |
| `tests/test_stage57_profile_readiness.py` | 15 | method | `CoreProfileReadinessTest.test_profiles_only_change_core_fields(self)` |
| `tests/test_stage57_profile_readiness.py` | 21 | method | `CoreProfileReadinessTest.test_single_page_ui_forces_one_url(self)` |
| `tests/test_stage58_qa_fixes.py` | 38 | method | `Stage58HreflangTest.test_accepts_un_region_and_script_region(self)` |
| `tests/test_stage58_qa_fixes.py` | 43 | method | `Stage58HreflangTest.test_still_rejects_garbage(self)` |
| `tests/test_stage58_qa_fixes.py` | 50 | method | `Stage58ModelDefaultTest.test_claude_deep_default_is_current_opus(self)` |
| `tests/test_stage58_qa_fixes.py` | 56 | method | `Stage58ModelDefaultTest.test_unknown_mode_fallback_matches_normalise(self)` |
| `tests/test_stage58_qa_fixes.py` | 66 | method | `Stage58DeprecationTest.test_no_utcnow_in_runtime_modules(self)` |
| `tests/test_stage58_qa_fixes.py` | 75 | method | `Stage58VerifiedEgressWiringTest.test_service_modules_use_verified_egress_session(self)` |
| `tests/test_stage58_qa_fixes.py` | 105 | method | `Stage58RetryTest._run(self, seq)` |
| `tests/test_stage58_qa_fixes.py` | 112 | method | `Stage58RetryTest.test_retries_transient_status_then_succeeds(self)` |
| `tests/test_stage58_qa_fixes.py` | 117 | method | `Stage58RetryTest.test_retries_timeout_then_succeeds(self)` |
| `tests/test_stage58_qa_fixes.py` | 122 | method | `Stage58RetryTest.test_does_not_retry_non_retryable_400(self)` |
| `tests/test_stage58_qa_fixes.py` | 88 | method | `_Resp.__init__(self, code)` |
| `tests/test_stage58_qa_fixes.py` | 94 | method | `_Seq.__init__(self, seq)` |
| `tests/test_stage58_qa_fixes.py` | 98 | method | `_Seq.post(self, *a, **k)` |
| `web_app.py` | 31 | function | `_load_env_file()` |
| `web_app.py` | 202 | function | `parse_bool(value, default)` |
| `web_app.py` | 235 | function | `production_hardening_before_request()` |
| `web_app.py` | 251 | function | `production_hardening_after_request(response)` |
| `web_app.py` | 256 | function | `handle_request_entity_too_large(exc)` |
| `web_app.py` | 262 | function | `handle_unexpected_error(exc)` |
| `web_app.py` | 300 | function | `cleanup_jobs()` |
| `web_app.py` | 317 | function | `register_job(job_id, worker)` |
| `web_app.py` | 338 | function | `get_job(job_id)` |
| `web_app.py` | 343 | function | `load_persisted_job(job_id)` |
| `web_app.py` | 354 | function | `active_job_count()` |
| `web_app.py` | 360 | function | `favicon()` |
| `web_app.py` | 365 | function | `home()` |
| `web_app.py` | 369 | function | `_build_audit_worker_from_payload(raw_data)` |
| `web_app.py` | 472 | function | `_start_audit_job_from_payload(data)` |
| `web_app.py` | 488 | function | `_job_status_payload(job_id, include_data)` |
| `web_app.py` | 537 | function | `_jobs_diagnostics_snapshot()` |
| `web_app.py` | 559 | function | `register_blueprints()` |
| `web_app.py` | 635 | function | `_snapshot_dict_from_job(job_id)` |
| `web_app.py` | 645 | function | `_snapshots_for_report_pack(payload)` |

## JavaScript fonksiyon envanteri

| Dosya | Satır | İmza |
|---|---:|---|
| `static/assets/app.bundle.js` | 53 | `ensureControlRegistry()` |
| `static/assets/app.bundle.js` | 98 | `ensureRouteModule(page)` |
| `static/assets/app.bundle.js` | 122 | `esc(v)` |
| `static/assets/app.bundle.js` | 123 | `trunc(v,n=90)` |
| `static/assets/app.bundle.js` | 124 | `safeRows(rows)` |
| `static/assets/app.bundle.js` | 125 | `toNum(v)` |
| `static/assets/app.bundle.js` | 126 | `statusLabel(status)` |
| `static/assets/app.bundle.js` | 127 | `badgeClass(status)` |
| `static/assets/app.bundle.js` | 128 | `badgeObj(status,label,tooltip='')` |
| `static/assets/app.bundle.js` | 129 | `metricObj(text,status,tooltip='')` |
| `static/assets/app.bundle.js` | 130 | `valueBadgeObj(value,status,label,tooltip='',suffix='')` |
| `static/assets/app.bundle.js` | 131 | `textObj(text,tooltip='')` |
| `static/assets/app.bundle.js` | 132 | `htmlObj(html,tooltip='')` |
| `static/assets/app.bundle.js` | 133 | `shortUrlText(href)` |
| `static/assets/app.bundle.js` | 145 | `linkObj(href,text='',tooltip='')` |
| `static/assets/app.bundle.js` | 150 | `boolBadge(value, goodLabel='Var', badLabel='Yok', badStatus='warning', goodStatus='good', tipGood='', tipBad='')` |
| `static/assets/app.bundle.js` | 151 | `badgeForStatus(status, tooltip='')` |
| `static/assets/app.bundle.js` | 152 | `renderRich(cell)` |
| `static/assets/app.bundle.js` | 162 | `titleLenRule(len)` |
| `static/assets/app.bundle.js` | 163 | `metaLenRule(len)` |
| `static/assets/app.bundle.js` | 164 | `h1Rule(count)` |
| `static/assets/app.bundle.js` | 165 | `h2Rule(count)` |
| `static/assets/app.bundle.js` | 166 | `keywordRule(hits, configured, placeLabel)` |
| `static/assets/app.bundle.js` | 167 | `statusCodeRule(code)` |
| `static/assets/app.bundle.js` | 168 | `canonicalRule(url, canonical)` |
| `static/assets/app.bundle.js` | 169 | `robotsRule(value)` |
| `static/assets/app.bundle.js` | 170 | `depthRule(depth)` |
| `static/assets/app.bundle.js` | 171 | `htmlKbRule(kb)` |
| `static/assets/app.bundle.js` | 172 | `ttfbRule(ms)` |
| `static/assets/app.bundle.js` | 173 | `domNodesRule(n)` |
| `static/assets/app.bundle.js` | 174 | `imageFormatRule(fmt)` |
| `static/assets/app.bundle.js` | 175 | `loadingRule(v)` |
| `static/assets/app.bundle.js` | 176 | `schemaRule(jsonld, microdata)` |
| `static/assets/app.bundle.js` | 177 | `semanticRule(score)` |
| `static/assets/app.bundle.js` | 178 | `hreflangRule(row)` |
| `static/assets/app.bundle.js` | 179 | `contentLanguageRule(metaValue, langAttr)` |
| `static/assets/app.bundle.js` | 180 | `multilingualRule(multilingual, hreflangCount)` |
| `static/assets/app.bundle.js` | 181 | `srcsetRule(row)` |
| `static/assets/app.bundle.js` | 182 | `accessibilityRule(aria, role)` |
| `static/assets/app.bundle.js` | 183 | `thirdPartyRule(n)` |
| `static/assets/app.bundle.js` | 184 | `mixedRule(n)` |
| `static/assets/app.bundle.js` | 185 | `blockingRule(n)` |
| `static/assets/app.bundle.js` | 186 | `cacheRule(v)` |
| `static/assets/app.bundle.js` | 187 | `yesNo(v, goodLabel='Var', badLabel='Yok', badStatus='warning', goodTip='', badTip='')` |
| `static/assets/app.bundle.js` | 188 | `booleanText(v)` |
| `static/assets/app.bundle.js` | 189 | `pickField(obj, ...keys)` |
| `static/assets/app.bundle.js` | 190 | `ratioPct(n)` |
| `static/assets/app.bundle.js` | 191 | `badgeHtml(status,label,tooltip='')` |
| `static/assets/app.bundle.js` | 192 | `statusWeight(status)` |
| `static/assets/app.bundle.js` | 193 | `pickWorstStatus(list)` |
| `static/assets/app.bundle.js` | 194 | `issueGroupByCode(code)` |
| `static/assets/app.bundle.js` | 195 | `issueCount(code)` |
| `static/assets/app.bundle.js` | 196 | `issueRows(code)` |
| `static/assets/app.bundle.js` | 197 | `issueUrlSet(code, key='URL')` |
| `static/assets/app.bundle.js` | 198 | `average(arr)` |
| `static/assets/app.bundle.js` | 199 | `thinMeta(words)` |
| `static/assets/app.bundle.js` | 206 | `readabilityMeta(score)` |
| `static/assets/app.bundle.js` | 214 | `textRatioMeta(ratio)` |
| `static/assets/app.bundle.js` | 221 | `freshnessMeta(ageDays,lastModified)` |
| `static/assets/app.bundle.js` | 229 | `linkEquityMeta(inlinks, depth)` |
| `static/assets/app.bundle.js` | 237 | `anchorRiskMeta(total, generic)` |
| `static/assets/app.bundle.js` | 245 | `parameterRiskMeta(p)` |
| `static/assets/app.bundle.js` | 250 | `landmarkMeta(p)` |
| `static/assets/app.bundle.js` | 266 | `architectureHealthMeta(p)` |
| `static/assets/app.bundle.js` | 272 | `socialMetaMeta(p)` |
| `static/assets/app.bundle.js` | 278 | `indexabilityMeta(p)` |
| `static/assets/app.bundle.js` | 283 | `canonicalShortMeta(p)` |
| `static/assets/app.bundle.js` | 284 | `renderLegendGrid(cards)` |
| `static/assets/app.bundle.js` | 285 | `legendCard(title, points)` |
| `static/assets/app.bundle.js` | 286 | `compactCell(lines, tooltip='')` |
| `static/assets/app.bundle.js` | 287 | `buildLinkAgg(links)` |
| `static/assets/app.bundle.js` | 337 | `headerTip(tableKey, col)` |
| `static/assets/app.bundle.js` | 339 | `renderCell(tableKey, column, value)` |
| `static/assets/app.bundle.js` | 349 | `tableViewKey(tableKey)` |
| `static/assets/app.bundle.js` | 350 | `loadTableViewState()` |
| `static/assets/app.bundle.js` | 355 | `persistTableViewState()` |
| `static/assets/app.bundle.js` | 361 | `loadTablePresetState()` |
| `static/assets/app.bundle.js` | 364 | `persistTablePresetState()` |
| `static/assets/app.bundle.js` | 367 | `tablePresetListForKey(key)` |
| `static/assets/app.bundle.js` | 371 | `tablePresetId(name, key)` |
| `static/assets/app.bundle.js` | 374 | `saveTablePreset(key)` |
| `static/assets/app.bundle.js` | 383 | `applyTablePreset(id)` |
| `static/assets/app.bundle.js` | 393 | `deleteTablePreset(id)` |
| `static/assets/app.bundle.js` | 399 | `applyFirstPresetForTable(key)` |
| `static/assets/app.bundle.js` | 407 | `exportTablePresets()` |
| `static/assets/app.bundle.js` | 411 | `importTablePresets()` |
| `static/assets/app.bundle.js` | 428 | `clearAllTablePresets()` |
| `static/assets/app.bundle.js` | 432 | `currentPresetProjectKey()` |
| `static/assets/app.bundle.js` | 436 | `loadTeamPresetLibraryState()` |
| `static/assets/app.bundle.js` | 439 | `persistTeamPresetLibraryState()` |
| `static/assets/app.bundle.js` | 442 | `teamPresetLibraryId(name, projectKey)` |
| `static/assets/app.bundle.js` | 445 | `saveTeamPresetLibraryFromCurrent()` |
| `static/assets/app.bundle.js` | 458 | `applyTeamPresetLibrary(id)` |
| `static/assets/app.bundle.js` | 472 | `deleteTeamPresetLibrary(id)` |
| `static/assets/app.bundle.js` | 478 | `exportTeamPresetLibrary()` |
| `static/assets/app.bundle.js` | 482 | `importTeamPresetLibrary()` |
| `static/assets/app.bundle.js` | 499 | `clearTeamPresetLibrary()` |
| `static/assets/app.bundle.js` | 506 | `renderRecentReports()` |
| `static/assets/app.bundle.js` | 536 | `openPersistedReport(jobId)` |
| `static/assets/app.bundle.js` | 552 | `loadTeamPresetLibraryStatus(silent=false)` |
| `static/assets/app.bundle.js` | 553 | `renderTeamPresetLibraryStatus()` |
| `static/assets/app.bundle.js` | 571 | `cellPlainText(value)` |
| `static/assets/app.bundle.js` | 583 | `applyTableViewState(tableKey, columns, rows)` |
| `static/assets/app.bundle.js` | 600 | `renderTableToolbar(tableKey, columns, view)` |
| `static/assets/app.bundle.js` | 609 | `saveTableView(key)` |
| `static/assets/app.bundle.js` | 612 | `applySavedTableView(key)` |
| `static/assets/app.bundle.js` | 615 | `resetTableView(key)` |
| `static/assets/app.bundle.js` | 619 | `exportFilenameForTable(key, format)` |
| `static/assets/app.bundle.js` | 624 | `tableExportPlainRows(columns, rows)` |
| `static/assets/app.bundle.js` | 631 | `csvEscape(value)` |
| `static/assets/app.bundle.js` | 635 | `tableRowsToCsv(columns, rows)` |
| `static/assets/app.bundle.js` | 640 | `tableRowsToJson(key, columns, rows, meta={})` |
| `static/assets/app.bundle.js` | 643 | `tableRowsToMarkdown(columns, rows)` |
| `static/assets/app.bundle.js` | 650 | `exportVisibleTable(key, format)` |
| `static/assets/app.bundle.js` | 673 | `virtualTableKey(tableKey, columns, total)` |
| `static/assets/app.bundle.js` | 674 | `renderTableRows(tableKey, columns, rows)` |
| `static/assets/app.bundle.js` | 684 | `renderVirtualTable(tableKey, columns, rows, view=null)` |
| `static/assets/app.bundle.js` | 695 | `renderTable(tableKey, columns, rows)` |
| `static/assets/app.bundle.js` | 703 | `renderSubtabs(containerId, tabs, current, action)` |
| `static/assets/app.bundle.js` | 704 | `showPage(id)` |
| `static/assets/app.bundle.js` | 719 | `setControlPanel(key)` |
| `static/assets/app.bundle.js` | 720 | `setProjectTab(key)` |
| `static/assets/app.bundle.js` | 721 | `setBatchTab(key)` |
| `static/assets/app.bundle.js` | 722 | `setAuditTab(key)` |
| `static/assets/app.bundle.js` | 723 | `setSeoTab(key)` |
| `static/assets/app.bundle.js` | 724 | `setPsTab(key)` |
| `static/assets/app.bundle.js` | 725 | `setSettingsTab(key)` |
| `static/assets/app.bundle.js` | 727 | `allIssueGroups()` |
| `static/assets/app.bundle.js` | 728 | `issueGroupMap()` |
| `static/assets/app.bundle.js` | 729 | `controlRunState()` |
| `static/assets/app.bundle.js` | 730 | `controlRunItems()` |
| `static/assets/app.bundle.js` | 731 | `controlRunFamilies()` |
| `static/assets/app.bundle.js` | 732 | `controlRunSummary()` |
| `static/assets/app.bundle.js` | 733 | `runStatusLabel(status)` |
| `static/assets/app.bundle.js` | 734 | `runStatusToBadgeStatus(status)` |
| `static/assets/app.bundle.js` | 735 | `controlFamilyForItem(item)` |
| `static/assets/app.bundle.js` | 749 | `controlStatusForItem(item)` |
| `static/assets/app.bundle.js` | 757 | `countControlStatuses(controls)` |
| `static/assets/app.bundle.js` | 766 | `areaConfig(pageKey, subKey)` |
| `static/assets/app.bundle.js` | 767 | `controlsForArea(pageKey, subKey)` |
| `static/assets/app.bundle.js` | 771 | `issuesForArea(pageKey, subKey)` |
| `static/assets/app.bundle.js` | 775 | `renderAreaOverview(pageKey, subKey)` |
| `static/assets/app.bundle.js` | 789 | `renderAreaCoverage(pageKey, subKey)` |
| `static/assets/app.bundle.js` | 808 | `renderAreaIssueTable(pageKey, subKey, tableKey='area_issues')` |
| `static/assets/app.bundle.js` | 824 | `renderAreaShell(pageKey, subKey, title, note, tableHtml, extra='')` |
| `static/assets/app.bundle.js` | 827 | `renderCoverageMatrix()` |
| `static/assets/app.bundle.js` | 857 | `applyCoreAuditProfile(profile)` |
| `static/assets/app.bundle.js` | 870 | `syncScopeUi()` |
| `static/assets/app.bundle.js` | 890 | `uiValue(id, fallback='')` |
| `static/assets/app.bundle.js` | 895 | `uiInt(id, fallback=0)` |
| `static/assets/app.bundle.js` | 899 | `uiChecked(id, fallback=false)` |
| `static/assets/app.bundle.js` | 903 | `resetAuditButtons()` |
| `static/assets/app.bundle.js` | 907 | `startAudit()` |
| `static/assets/app.bundle.js` | 991 | `integrationPayload(provider)` |
| `static/assets/app.bundle.js` | 1020 | `showIntegrationResult(obj)` |
| `static/assets/app.bundle.js` | 1028 | `testIntegration(provider)` |
| `static/assets/app.bundle.js` | 1033 | `googleOauthStart()` |
| `static/assets/app.bundle.js` | 1044 | `googleOauthRefresh()` |
| `static/assets/app.bundle.js` | 1052 | `googleOauthExchange()` |
| `static/assets/app.bundle.js` | 1069 | `loadGoogleTokenStatus(forceRender)` |
| `static/assets/app.bundle.js` | 1085 | `googleTokenStatusHtml()` |
| `static/assets/app.bundle.js` | 1118 | `exportResult()` |
| `static/assets/app.bundle.js` | 1124 | `stopAudit()` |
| `static/assets/app.bundle.js` | 1133 | `batchBaseSettings()` |
| `static/assets/app.bundle.js` | 1162 | `parseBatchLines(text)` |
| `static/assets/app.bundle.js` | 1170 | `loadBatches(silent=false)` |
| `static/assets/app.bundle.js` | 1173 | `currentBatch()` |
| `static/assets/app.bundle.js` | 1174 | `selectBatch(id)` |
| `static/assets/app.bundle.js` | 1175 | `createBatchFromTextarea()` |
| `static/assets/app.bundle.js` | 1182 | `startBatch(id)` |
| `static/assets/app.bundle.js` | 1186 | `stopBatch(id)` |
| `static/assets/app.bundle.js` | 1190 | `deleteBatch(id)` |
| `static/assets/app.bundle.js` | 1194 | `pollBatch(id)` |
| `static/assets/app.bundle.js` | 1204 | `batchStatusBadge(status)` |
| `static/assets/app.bundle.js` | 1205 | `renderBatchQueue()` |
| `static/assets/app.bundle.js` | 1227 | `renderBatchHeader(batch)` |
| `static/assets/app.bundle.js` | 1231 | `renderBatchRunsTable()` |
| `static/assets/app.bundle.js` | 1242 | `renderBatchItemsTable(batch)` |
| `static/assets/app.bundle.js` | 1256 | `setPackTab(key)` |
| `static/assets/app.bundle.js` | 1257 | `loadReportPacks(silent=false)` |
| `static/assets/app.bundle.js` | 1260 | `currentPackSummary()` |
| `static/assets/app.bundle.js` | 1261 | `createPackFromCurrentJob()` |
| `static/assets/app.bundle.js` | 1266 | `createPackFromBatch()` |
| `static/assets/app.bundle.js` | 1272 | `createPackFromJobList()` |
| `static/assets/app.bundle.js` | 1279 | `createReportPack(payload)` |
| `static/assets/app.bundle.js` | 1284 | `selectPack(id)` |
| `static/assets/app.bundle.js` | 1285 | `loadPackDetail(id)` |
| `static/assets/app.bundle.js` | 1289 | `deletePack(id)` |
| `static/assets/app.bundle.js` | 1293 | `renderLoadedPack(pack)` |
| `static/assets/app.bundle.js` | 1301 | `renderReportPacks()` |
| `static/assets/app.bundle.js` | 1326 | `renderPackSummary(pack)` |
| `static/assets/app.bundle.js` | 1334 | `renderPackTasks(pack)` |
| `static/assets/app.bundle.js` | 1338 | `renderPackExports(pack)` |
| `static/assets/app.bundle.js` | 1342 | `renderPackWhiteLabel(pack)` |
| `static/assets/app.bundle.js` | 1354 | `collectWhiteLabelTheme()` |
| `static/assets/app.bundle.js` | 1371 | `downloadBlob(blob, filename)` |
| `static/assets/app.bundle.js` | 1377 | `exportWhiteLabelPack(packId, format)` |
| `static/assets/app.bundle.js` | 1384 | `previewWhiteLabelPack(packId)` |
| `static/assets/app.bundle.js` | 1394 | `byteSize(n)` |
| `static/assets/app.bundle.js` | 1401 | `renderDesktopPack()` |
| `static/assets/app.bundle.js` | 1429 | `loadDesktopStatus(probe=false)` |
| `static/assets/app.bundle.js` | 1432 | `loadDesktopPackages()` |
| `static/assets/app.bundle.js` | 1435 | `loadExeStatus(probe=false)` |
| `static/assets/app.bundle.js` | 1438 | `loadExePackages()` |
| `static/assets/app.bundle.js` | 1441 | `buildExePackage(runBuild, mode)` |
| `static/assets/app.bundle.js` | 1448 | `cleanExeBuild()` |
| `static/assets/app.bundle.js` | 1453 | `renderExeBuilder()` |
| `static/assets/app.bundle.js` | 1479 | `buildDesktopPackage()` |
| `static/assets/app.bundle.js` | 1487 | `renderShellLauncher()` |
| `static/assets/app.bundle.js` | 1519 | `loadShellStatus(probe=false)` |
| `static/assets/app.bundle.js` | 1522 | `loadShellPackages()` |
| `static/assets/app.bundle.js` | 1525 | `buildShellPackage()` |
| `static/assets/app.bundle.js` | 1534 | `recoveryBadge(ok)` |
| `static/assets/app.bundle.js` | 1537 | `renderAssetSplitStatus()` |
| `static/assets/app.bundle.js` | 1561 | `loadAssetSplitStatus(silent=false)` |
| `static/assets/app.bundle.js` | 1565 | `renderOfflineAssetsStatus()` |
| `static/assets/app.bundle.js` | 1592 | `loadOfflineAssetsStatus(silent=false)` |
| `static/assets/app.bundle.js` | 1597 | `renderUiPerformanceBudget()` |
| `static/assets/app.bundle.js` | 1632 | `loadUiPerformanceBudget(silent=false)` |
| `static/assets/app.bundle.js` | 1636 | `loadLazyModuleStatus(silent=false)` |
| `static/assets/app.bundle.js` | 1639 | `loadTableViewsStatus(silent=false)` |
| `static/assets/app.bundle.js` | 1640 | `renderTableViews()` |
| `static/assets/app.bundle.js` | 1658 | `loadTableExportStatus(silent=false)` |
| `static/assets/app.bundle.js` | 1659 | `renderTableExportStatus()` |
| `static/assets/app.bundle.js` | 1676 | `loadUiStateStatus(silent=false)` |
| `static/assets/app.bundle.js` | 1677 | `renderUiStateStore()` |
| `static/assets/app.bundle.js` | 1690 | `setVirtualTableWindow(key, mode)` |
| `static/assets/app.bundle.js` | 1701 | `renderLazyModuleStatus()` |
| `static/assets/app.bundle.js` | 1723 | `renderProductionHardening()` |
| `static/assets/app.bundle.js` | 1753 | `saveProductionToken()` |
| `static/assets/app.bundle.js` | 1760 | `clearProductionToken()` |
| `static/assets/app.bundle.js` | 1761 | `loadProductionSecurity(silent=false)` |
| `static/assets/app.bundle.js` | 1770 | `loadTablePresetsStatus(silent=false)` |
| `static/assets/app.bundle.js` | 1771 | `renderTablePresetsStatus()` |
| `static/assets/app.bundle.js` | 1788 | `renderRecovery()` |
| `static/assets/app.bundle.js` | 1815 | `loadRecoveryStatus(silent=false)` |
| `static/assets/app.bundle.js` | 1818 | `runRecoveryDiagnostics()` |
| `static/assets/app.bundle.js` | 1824 | `downloadSupportBundle()` |
| `static/assets/app.bundle.js` | 1828 | `setSafeMode(enabled)` |
| `static/assets/app.bundle.js` | 1833 | `resetSafeMode()` |
| `static/assets/app.bundle.js` | 1836 | `loadCrashes(silent=false)` |
| `static/assets/app.bundle.js` | 1839 | `selectCrash(crashId)` |
| `static/assets/app.bundle.js` | 1843 | `exportCrash(crashId, format)` |
| `static/assets/app.bundle.js` | 1849 | `deleteCrash(crashId)` |
| `static/assets/app.bundle.js` | 1854 | `getQaBadge(status)` |
| `static/assets/app.bundle.js` | 1858 | `renderQA()` |
| `static/assets/app.bundle.js` | 1876 | `loadQaRuns(silent=false)` |
| `static/assets/app.bundle.js` | 1879 | `runQaSuite()` |
| `static/assets/app.bundle.js` | 1886 | `selectQaRun(runId)` |
| `static/assets/app.bundle.js` | 1891 | `exportQaRun(runId, format)` |
| `static/assets/app.bundle.js` | 1901 | `boolChecked(id, fallback=false)` |
| `static/assets/app.bundle.js` | 1902 | `renderLocalSettings()` |
| `static/assets/app.bundle.js` | 1930 | `collectLocalSettings()` |
| `static/assets/app.bundle.js` | 1939 | `getBackupOptions()` |
| `static/assets/app.bundle.js` | 1940 | `loadLocalSettings()` |
| `static/assets/app.bundle.js` | 1941 | `saveLocalSettings()` |
| `static/assets/app.bundle.js` | 1942 | `resetLocalSettings()` |
| `static/assets/app.bundle.js` | 1943 | `loadBackups()` |
| `static/assets/app.bundle.js` | 1944 | `showBackupPlan()` |
| `static/assets/app.bundle.js` | 1945 | `createBackup()` |
| `static/assets/app.bundle.js` | 1946 | `inspectBackup(filename)` |
| `static/assets/app.bundle.js` | 1947 | `restoreBackup(filename,dryRun=false)` |
| `static/assets/app.bundle.js` | 1953 | `reportFrontendInitError(stage, error)` |
| `static/assets/app.bundle.js` | 1963 | `safeInitStep(name, fn)` |
| `static/assets/app.bundle.js` | 1967 | `bindCoreActionButtons()` |
| `static/assets/app.bundle.js` | 2151 | `pollStatus(jobId)` |
| `static/assets/app.bundle.js` | 2168 | `loadHelpControls()` |
| `static/assets/app.bundle.js` | 2171 | `helpSeverityMeaning(sev)` |
| `static/assets/app.bundle.js` | 2174 | `describeControl(item)` |
| `static/assets/app.bundle.js` | 2202 | `actionForControl(item)` |
| `static/assets/app.bundle.js` | 2208 | `renderHelp()` |
| `static/assets/app.bundle.js` | 2240 | `renderAll()` |
| `static/assets/app.bundle.js` | 2242 | `getCurrentRunMeta()` |
| `static/assets/app.bundle.js` | 2290 | `projectApi(path='', options={})` |
| `static/assets/app.bundle.js` | 2293 | `currentProjectFromState()` |
| `static/assets/app.bundle.js` | 2294 | `secretFreeSettings()` |
| `static/assets/app.bundle.js` | 2344 | `applySettingsToControls(settings)` |
| `static/assets/app.bundle.js` | 2361 | `refreshProjectSelects()` |
| `static/assets/app.bundle.js` | 2373 | `loadProjects(silent=false)` |
| `static/assets/app.bundle.js` | 2382 | `selectProject(projectId)` |
| `static/assets/app.bundle.js` | 2392 | `currentProjectPayload(updateExisting=false)` |
| `static/assets/app.bundle.js` | 2413 | `saveCurrentProject(updateExisting=false)` |
| `static/assets/app.bundle.js` | 2423 | `saveCurrentProfile()` |
| `static/assets/app.bundle.js` | 2431 | `deleteCurrentProfile()` |
| `static/assets/app.bundle.js` | 2438 | `deleteCurrentProject()` |
| `static/assets/app.bundle.js` | 2445 | `applyCurrentProjectProfile()` |
| `static/assets/app.bundle.js` | 2456 | `renderProjectStatusCallout()` |
| `static/assets/app.bundle.js` | 2461 | `renderProjects()` |
| `static/assets/app.bundle.js` | 2535 | `renderSettings()` |
| `static/assets/app.bundle.js` | 2623 | `renderDashboard()` |
| `static/assets/app.bundle.js` | 2690 | `renderAudit()` |
| `static/assets/app.bundle.js` | 2881 | `renderSEO()` |
| `static/assets/app.bundle.js` | 2955 | `renderPagespeed()` |
| `static/assets/app.bundle.js` | 3047 | `formatDelta(value)` |
| `static/assets/app.bundle.js` | 3048 | `renderHistoryPanel(history, recentRuns)` |
| `static/assets/app.bundle.js` | 3061 | `renderTaskMiniTable(id, title, note, rows, limit=12)` |
| `static/assets/app.bundle.js` | 3077 | `renderReport()` |
| `static/assets/app.bundle.js` | 3108 | `setReportFilter(key)` |
| `static/assets/app.bundle.js` | 3109 | `selectIssue(idx)` |
