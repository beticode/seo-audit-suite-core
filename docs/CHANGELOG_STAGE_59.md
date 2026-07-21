# Stage 59 — Paket yapısı: `analyzers/` (adım 1)

İlk modülerleştirme adımı: 8 saf sayfa-analizörü modülü `analyzers/` paketine taşındı.
Davranış değişmedi; importlar paket yoluna güncellendi.

## Taşınanlar → `analyzers/`
technical_seo_analyzer, content_quality_analyzer, content_trust_analyzer,
accessibility_static_analyzer, link_image_analyzer, structured_data_analyzer,
security_privacy_analyzer, onpage_head_analyzer

## Güncellenen referanslar
- Tüm `import` ifadeleri (web_app, render_compare_service, testler, intra-paket) → `analyzers.<modül>`
- `pyproject.toml` `py-modules` ve `qa_test_harness.REQUIRED_MODULES` / `REQUIRED_FILES`
- Gevşek kök markdown'ları `docs/` altına alındı (konsolide doküman kuralına uyum)

## Doğrulama
compile temiz · 150/150 test · QA harness 19/19 (100/100). PyInstaller `.spec`
analyzers'a referans vermiyor; bu adım EXE yapısını etkilemez.

## Sonraki adımlar (öneri)
core/ · services/ · reports/ · frontend/ · ops/ paketleri — her biri ayrı adım,
spec/`hiddenimports` ve launcher referansları olanlar için yerel EXE smoke-test ile.
