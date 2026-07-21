# Stage 60 — Paket yapısı tamamlandı (core / services / reports / frontend / ops)

Stage 59'da başlayan modülerleştirme bitirildi. Kökteki 52 modülden 49'u 6 pakete
taşındı; sadece 3 giriş betiği kökte kaldı. Davranış değişmedi.

## Son yapı
```
web_app.py  run_desktop_app.py  desktop_shell_launcher.py   ← giriş betikleri (kökte)
core/       audit_models, audit_config, job_store, issue_builder, control_status_model, crawler_engine
analyzers/  technical_seo, content_quality, content_trust, accessibility, link_image,
            structured_data, security_privacy, onpage_head
services/   llm_client, integration_services, authority_providers, authority_serp_service,
            pagespeed_crux_service, analytics_log_service, url_safety, pinned_ip_adapter,
            render_compare_service, segment_explorer
reports/    report_export_helpers, report_pack_builder, white_label_report,
            client_bundle_builder, server_pdf_exporter
frontend/   frontend_*, offline_assets, ui_performance_budget, help_controls, audit_control_registry
ops/        pyinstaller_builder, desktop_packaging, desktop_shell_packaging, crash_diagnostics,
            production_hardening, local_settings_backup, project_profiles, batch_manager, qa_test_harness
routes/     (zaten paketti)
```

## Güncellenen referanslar
- Tüm `import` ifadeleri AST tabanlı rewriter ile paket yoluna taşındı (web_app, routes/,
  testler, intra-paket) — kökte hiçbir modülün düz importu kalmadı.
- `pyproject.toml` `py-modules`, `qa_test_harness.REQUIRED_MODULES` ve `REQUIRED_FILES`
  paket yollarına güncellendi.
- `SEOAuditSuite.spec` `hiddenimports` paket yollarına güncellendi (yalnızca giriş betiği
  `desktop_shell_launcher` düz bırakıldı).
- Kaynak-metin assertion'ları olan testler (stage 46/47/50/55/56) yeni yollara göre güncellendi;
  `test_stage58` artık dosyaları `rglob` ile bulur (taşımalara dayanıklı).

## Neden 3 betik kökte kaldı
`web_app.py`, `run_desktop_app.py`, `desktop_shell_launcher.py` launcher (`python web_app.py`),
`.bat/.ps1` ve `.spec` giriş referanslarınca dosya-yolu olarak kullanılıyor. Kökte tutmak bu
referansları kırmadan en büyük EXE riskini sıfırlar.

## Doğrulama
compile temiz · **150/150 test** · QA harness **19/19 (100/100)** · davranış korundu
(SSRF, hreflang, model varsayılanı, verified-egress).

## ⚠️ Yerel doğrulama gerekli (bu ortamda yapılamaz)
Spec `hiddenimports` paket yollarına çekildi. Python import grafiği + testler + QA import
kontrolü doğrulandı; ancak Windows EXE bu ortamda derlenemez. Lütfen bir kez çalıştır:
`pyinstaller SEOAuditSuite.spec` → üretilen binary'yi açıp bir audit + rapor akışını dene.
Beklenmedik bir `ModuleNotFoundError` çıkarsa ilgili modülü spec `hiddenimports`'a paket
yoluyla ekle (ör. `'services.llm_client'`).
