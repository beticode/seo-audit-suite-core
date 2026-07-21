# Stage 61 — web_app.py iç ayrıştırması (AuditWorker çıkarımı)

Stage 60'ta düz kök → 6 paket klasör yeniden yapılandırması yapılmıştı. Stage 61
bunun devamı olarak **`web_app.py` monolitinin iç mantığını** böler. Davranış
korunur; bu yalnızca yapısal bir ayrıştırmadır.

## Ne değişti
`web_app.py` 4614 → **662 satır** (%86 azalma). Üç adımda yapıldı:

### Adım 1 — AuditWorker çıkarımı

İçinden çıkarılan 2751 satırlık
`AuditWorker` sınıfı ve onun bağımlılık zemini üç yeni `core/` modülüne taşındı:

| Yeni modül | İçerik | Satır |
|---|---|---|
| `core/app_settings.py` | 53 yapılandırma sabiti + `setup_logging` + paylaşılan singleton'lar (`JOB_STORE`, `LOGGER`) | ~150 |
| `core/audit_helpers.py` | AuditWorker'ın kullandığı 20 saf yardımcı (LLM prompt/cache, güvenli dönüşümler, DOM/kontrast metrikleri, GSC yardımcıları) | ~230 |
| `core/audit_worker.py` | `AuditWorker` — crawl orkestrasyonu, analiz birleştirme, issue grupları, skorlama, LLM güven denetimi, snapshot üretimi | ~2850 |

Bağımlılık zinciri (dairesel import yok):
`app_settings → audit_helpers → audit_worker → web_app`

### Adım 2 — 50 inline route → blueprint'ler
`web_app.py` içindeki 50 `@app.route` handler'ı, mevcut factory desenine uygun 7 yeni
blueprint modülüne taşındı (`home` route'u tek satırlık olduğu için inline kaldı):

| Yeni blueprint | İçerik | Route |
|---|---|---|
| `routes/packaging_routes.py` | masaüstü / EXE / shell paketleme | 13 |
| `routes/backup_routes.py` | local-settings + yedekleme | 9 |
| `routes/integration_routes.py` | entegrasyonlar + Google OAuth | 7 |
| `routes/project_routes.py` | projeler | 7 |
| `routes/analysis_routes.py` | explorer / compare / history | 3 |
| `routes/batch_routes.py` | toplu işler | 5 |
| `routes/reportpack_routes.py` | rapor paketleri + white-label | 6 |

Her biri `create_X_routes(*, deps) -> Blueprint` factory'si; servis fonksiyonları
doğrudan import edilir, web_app'e özgü bağımlılıklar (DIR sabitleri, `BATCH_MANAGER`,
`REPORT_PACK_STORE`, job-glue fonksiyonları, `parse_bool`) enjekte edilir. Route
gövdeleri birebir taşındı (`@app.` → `@bp.`). `register_blueprints()` çağrısı,
enjekte edilen tüm bağımlılıklar tanımlandıktan sonra çalışması için dosya sonuna alındı.

**Çalışma-zamanı doğrulaması (bu ortamda yapılabildi):** Flask kurulu olduğu için
`web_app` import edilip `test_client` ile doğrulandı — 51 route'un tamamı `url_map`'te
kayıtlı, tüm parametresiz GET uçları 200 dönüyor, 14 blueprint kayıtlı. (AuditWorker'dan
farklı olarak route katmanı burada uçtan uca test edilebildi.)

### Adım 3 — ölü kod + kullanılmayan import temizliği
AuditWorker ve route'lar çıkınca `web_app.py`'de geride kalan ölü ağırlık budandı:
**20 ölü fonksiyon** (`detect_soft_404`, `cookie_security_counters`, `parse_hsts_header`,
`canonical_value`, `get_http_version`, `parse_float_any`… — analiz mantığı `analyzers/`'a
taşınınca ölmüş ama silinmemiş kalıntılar) ve **kullanılmayan import'ların tamamı**
(46 tam ifade + 13 kısmi ifadeden fazla isimler) kaldırıldı. Budama, ölü kodun yeni ölü
kod doğurması nedeniyle sabit noktaya kadar tekrarlandı.

Geriye kalan `web_app.py` tam olarak bir **kompozisyon kökü**: `app` kurulumu, middleware /
hata yöneticileri, job registry + yaşam döngüsü glue'u (`register_job`, `_build_audit_worker_from_payload`…),
`register_blueprints()`, tek inline `home` route'u ve rapor-paketi veri yardımcıları.
Korunan istisnalar: `from __future__ import annotations`, decorator ile kayıtlı middleware'ler,
ve `test_stage43`'ün `web_app.llm_model_default`'a eriştiği için tutulan tek geri-export.

## Korunan davranış
- `BASE_DIR` kök dizine çözülür (`parents[1]`), `LOGGER` adı `seo_audit`, `JOB_STORE`
  aynı singleton — modüller arası import aynı nesneyi verir.
- `decode_response_content` opsiyonel `chardet` ile çalışır (korumalı import taşındı).
- AuditWorker örneklendirme + `__init__` (session, pinned-IP adapter, normalize_url,
  tüm config normalizasyonu) çalışma-zamanında doğrulandı.

## Doğrulama
- `python3 -m py_compile` tüm modüller ✓
- `pytest tests/` → 150/150 geçti (kaynak-assertion testleri yeni modül konumlarına yönlendirildi)
- `scripts/run_qa.py` → Skor 100/100, Pass/Warn/Fail 19/0/0 (QA harness artık 3 yeni modülü import ederek doğruluyor)

## ÖNEMLİ — yerel doğrulama gerekli
AuditWorker çalışma-zamanının kalbidir (gerçek crawl + analiz). Testlerin çoğu
kaynak-string/birim kontrolüdür ve bu ortamda Flask GUI/EXE çalıştırılamaz.
Çıkarma, kodu birebir taşıyıp import'ları doğru kurarak davranışı korur; yine de
**yerelde gerçek bir audit çalıştırıp** motorun uçtan uca çalıştığını teyit edin.
PyInstaller hiddenimports, pyproject py-modules ve QA REQUIRED_MODULES üç yeni
modülü içerecek şekilde güncellendi.
