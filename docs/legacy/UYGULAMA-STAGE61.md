# Stage 57 — Profil Kontrolleri + Hazırlık Uyarıları

Bu paket, Stage 56 verified-egress ana paketinin üzerine **kalıcı olarak entegre edilmiş** kontrol profili ve açılış hazırlık uyarısı sürümüdür.

## Eklenen arayüz

URL alanının altına kısa profil butonları gelir:

```text
Ön Kontrol · SEO · Kalite · Derin · Özel
```

### Ön Kontrol

Yayın öncesi revizyon modudur. “Yüzeysel” değildir; içerik yayına alınmadan önce revizyon gerekip gerekmediğini görmeye yöneliktir.

Varsayılan ayarlar:

- Max URL: 5
- Crawl: link crawl
- Render: kapalı
- A11y: static
- Security / Analytics / Authority / SERP / LLM / GSC: kapalı

Bu modda backend’in mevcut deterministik HTML/içerik kontrolleri çalışır:

- title / browser title
- meta description
- robots meta
- canonical
- H1/H2/H3 yapısı
- kelime sayısı
- thin content sinyalleri
- okunabilirlik
- title–içerik ve meta–içerik uyumu
- schema varlığı
- görsel alt metni
- temel iç link sinyalleri
- URL/slug ve indexability sinyalleri

### SEO

Standart sayfa SEO ve sayfa kalitesi modudur.

- Max URL: 50
- Crawl: hybrid
- Render: kapalı
- A11y: static
- Security headers: açık
- LLM / GSC / GA4 / Authority / SERP: kapalı

Ön Kontrol’e ek olarak daha geniş sayfa SEO sinyalleri için kullanılır: pixel width, keyword yoğunluğu, görsel SEO, Open Graph, breadcrumb, structured data detayları ve link dengesi.

### Kalite

İçerik kalitesi, kaynak ve E-E-A-T odaklı moddur.

- Max URL: 25
- Security/privacy: full
- LLM key varsa otomatik olarak `Kaynak/E-E-A-T` modu açılabilir
- LLM key yoksa deterministik kaynak/E-E-A-T kontrolleri yine çalışır

Kullanım amacı: içerik doğru mu, kaynak yeterli mi, YMYL/E-E-A-T açısından revizyon gerekiyor mu?

### Derin

Kapsamlı teknik audit modudur. Daha uzun sürebilir.

- Max URL: 200
- Render compare: açık
- Render max URL: 25
- A11y rendered: açık
- PSI kategorileri: tümü
- Security/privacy: full
- GSC/GA4/LLM/Authority entegrasyonları yalnızca anahtar varsa akıllı açılır

### Özel

Hiçbir alanı değiştirmez. Elle yaptığın ayarları korur.

## Açılış hazırlık modalı

İlk girişte PSI, CrUX, GSC, GA4, LLM, Backlink ve SERP entegrasyonlarının bağlı olup olmadığını gösterir. Eksik entegrasyonlar programı bozmaz; sadece ilgili veri raporda boş kalır.

Modalı yeniden görmek için tarayıcı konsolunda:

```js
SeoAuditAddon.resetReadiness()
```

## Tarama öncesi uyarı

Denetle butonuna basıldığında açık olan ama anahtarı eksik özellikler için uyarı çıkar:

- LLM açık ama provider key yok
- Backlink/SERP provider seçilmiş ama CSV/key yok
- GSC URL Inspection açık ama token yok
- GA4 açık ama property ID/token yok

PSI/CrUX eksikliği yalnızca bilgi uyarısıdır; yerel fallback kontroller çalışır.

## Geri alma

Bu entegrasyon backend’i değiştirmez; yalnızca HTML + JS + CSS ekler. Geri almak için:

- `templates/index.html` içindeki `depth-and-readiness.css/js` satırlarını kaldır
- `static/assets/modules/depth-and-readiness.js` sil
- `static/assets/modules/depth-and-readiness.css` sil

## 1.1.1 çalışma klasörü düzeltmesi

ZIP arşivinden çıkarılan pakette `data/logs` veya diğer boş çalışma klasörleri
bulunmasa bile uygulama bunları başlangıçta otomatik oluşturur. Dosya logu
yazılamayan bir konumda çalıştırılırsa program kapanmak yerine konsol loguyla
devam eder.
