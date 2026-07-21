# Stage 58 — Yayın öncesi QA düzeltmeleri

Stage 57 readiness incelemesinde bulunan maddeler uygulandı. Tüm değişiklikler
mevcut testleri kırmadan yapıldı; paket **150/150 test** (141 mevcut + 9 yeni
regresyon) ve **0 uyarı** ile geçiyor.

## Uygulanan düzeltmeler

| Kod | Önem | Açıklama | Dosya(lar) |
|-----|------|----------|------------|
| M1 | Orta | LLM ve entegrasyon trafiği artık `verified_egress_session()` üzerinden gidiyor (DNS-rebinding yeniden doğrulaması her çağrıda). `pinned_ip_adapter` docstring'i gerçeğe göre güncellendi; `verified_egress_session()` artık aktif kullanımda. | `llm_client.py`, `integration_services.py`, `analytics_log_service.py`, `authority_providers.py`, `pinned_ip_adapter.py` |
| M2 | Orta | LLM çağrıları transient hatalarda (timeout / bağlantı / 429 / 5xx) exponential backoff ile yeniden deneniyor (`_post_json`). 400 gibi non-retryable yanıtlar dokunulmadan dönüyor (web_search fallback korunur). | `llm_client.py` |
| L1 | Düşük | Claude "deep" varsayılan modeli `claude-opus-4-7` → `claude-opus-4-8` (güncel GA). Env (`CLAUDE_MODEL_DEEP`) ile geçersiz kılınabilir. | `llm_client.py` |
| L2 | Düşük | hreflang doğrulayıcı artık UN M.49 bölge kodlarını (`es-419`) ve script+bölge (`zh-Hant-TW`) kabul ediyor; geçersizleri hâlâ reddediyor. | `technical_seo_analyzer.py` |
| L3 | Düşük | Deprecated `datetime.utcnow()` (8 çağrı / 5 modül) → `datetime.now(timezone.utc).replace(tzinfo=None)` (çıktı birebir korundu). | `technical_seo_analyzer.py`, `analytics_log_service.py`, `crash_diagnostics.py`, `local_settings_backup.py`, `web_app.py` |
| L5a | Düşük | `default_model_for_provider` bilinmeyen-mod fallback'i `normalise_llm_options` ile aynı (`quick`). | `llm_client.py` |

## Bilinçli olarak DEĞİŞTİRİLMEYENLER

- **`url_safety.pinned_ip_for()` ölü kodu kaldırılmadı.** `tests/test_stage56_pinned_ip_adapter.py` bu fonksiyonun sözleşmesini "ileride kullanım için" açıkça test ediyor; kaldırmak testleri kırardı ve niyetle çelişirdi.
- **Başlık hiyerarşisi (`heading_hierarchy_ok`) mantığı korundu.** Ardışık başlıklar arası atlamayı doğru yakalıyor; "h1 yok" durumu zaten `h1_count` ile ayrıca raporlanıyor. Mevcut davranış savunulabilir, semantik değişiklik riskli.

## Yeni testler
`tests/test_stage58_qa_fixes.py` — hreflang, model varsayılanı, deprecation taraması,
verified-egress wiring ve retry davranışını kilitler.
