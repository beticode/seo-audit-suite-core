# SEO Audit Core 1.3.4 Kullanımı

## Denetim başlatma

1. Üst alandaki başlangıç URL’sini girin.
2. Maksimum URL sayısını seçin.
3. Gerekirse gelişmiş ayarlardan kapsam ve tarama kaynağını belirleyin.
4. **Denetimi Başlat** düğmesine basın.
5. Canlı ilerleme panelinden yüzdeyi, işlenen/keşfedilen URL’leri ve son beş URL’yi izleyin.

## Kapsam modları

- **Tüm site:** Aynı host altındaki uygun bağlantılar ve sitemap URL’leri
- **Alt klasör:** Seçilen path altında kalan URL’ler
- **URL içerir:** Belirtilen ifadeyi içeren URL’ler
- **Regex:** Düzenli ifadeye uyan URL’ler
- **Tek sayfa:** Yalnız başlangıç URL’si

## Sonuç türleri

- **Kritik:** Teknik olarak doğrulanmış, tarama/indeksleme veya güvenliği doğrudan bozabilen bulgu
- **Uyarı:** Uygulanabilir ve düzeltilmesi gereken sorun
- **Bilgi:** Düşük öncelikli öneri
- **Ölçüm:** Kelime sayısı, title uzunluğu veya içerik yaşı gibi salt veri
- **Manuel İnceleme:** Thin content, Jaccard veya tekrar riski gibi bağlama bağlı sinyal
- **Kapalı:** Core sürümünde güvenilir biçimde hesaplanmayan kontrol

## Skorları okuma

Dört skor birbirinden bağımsızdır:

- **SEO ve İndeksleme:** Status code, canonical, sitemap, robots, hreflang, yönlendirme ve crawl sorunları
- **İçerik Kalitesi:** On-page, içerik kapsamı, okunabilirlik, schema ve görsel içerik sinyalleri
- **Erişilebilirlik:** Alt metin, form label, tablo başlığı, heading ve landmark kontrolleri
- **Güvenlik ve Gizlilik:** HTTPS, mixed content, CSP, HSTS, form action ve gizlilik sinyalleri

Bir skor yüksek olsa bile canonical döngüsü veya 5xx gibi bloklayıcı sorun varsa yayın durumu ayrıca “Hazır Değil” olabilir.

## Thin content

Kelime sayısı tek başına hata değildir. Araç sayfa türünü birden fazla sinyalle sınıflandırır ve düşük kapsam ihtimalini **Manuel İnceleme** olarak gösterir. Sonuç sağlık skorunu düşürmez.

## Keyword tekrar riski

Sabit yüzde 4 kuralı kullanılmaz. Araç art arda tekrar, n-gram tekrarları ve title/heading/anchor alanlarındaki birikimi inceler. Sonuç kesin spam kararı değil, manuel inceleme sinyalidir.

## Görsel alt metni

- `alt` niteliği hiç yoksa uyarı
- Dekoratif görselde `alt=""` doğru kullanım
- Link/button içindeki veya bilgi taşıyan görselde `alt=""` manuel inceleme

## IndexNow

IndexNow menüsü opsiyoneldir:

1. Yerel anahtar oluşturun.
2. Anahtar dosyasını sitenizin kökünde erişilebilir hâle getirin.
3. Aynı hosta ait URL’leri girin.
4. Açıkça **Bildir** düğmesine basın.

Arayüz “gönderildi/alındı” sonucunu gösterir; “indekslendi” iddiasında bulunmaz.

## Core sınırı

Normal crawl yalnız hedef siteye istek yapar. PageSpeed/CrUX, GSC, GA4, backlink/SERP ve LLM servisleri Core’da çalışmaz. IndexNow yalnız kullanıcı tarafından ayrı menüden açıkça tetiklendiğinde harici bildirim gönderir.
