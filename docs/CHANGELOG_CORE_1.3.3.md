# SEO Audit Core 1.3.3

## Yeni
- **Grafikler** ana sekmesi ve altı alt sayfa (Genel bakış, Bulgular, Sayfalar, Performans, Trend, Güven & Teknik).
- Lazy modül: `static/assets/modules/charts.js` + `charts.css` (lazy-module-manifest'e eklendi).
- Bulgular sayfasında sorun ayrıntısı (neden önemli, nasıl düzeltilir, etkilenen kayıtlar) ve CSV indirme.
- Trend grafikleri mevcut taramayı da içerir (geçmiş listesi kayıt öncesi okunduğu için ayrıca eklenir).
- PageSpeed/CWV ve Search Console kartları Core'da 'Professional · Enterprise' olarak işaretlidir.

## Düzeltme
- `/api/recovery/status` bellekte iş varken 500 dönüyordu (`AuditWorker.started_at_ts` yok). `getattr` ile düzeltildi.

## Güvenlik ve uyumluluk
- Harici kütüphane, CDN veya ağ çağrısı yok; inline `style` niteliği kullanılmıyor (CSP enforce ile test edildi).
- Kontrol politikası ve skor modeli değişmedi (policy v3.1).
