# SEO Audit Core 1.3.4

## 1.3.4 — Kullanıcı odaklı menü

Üst menü kullanıcının soru sırasına göre yeniden düzenlendi: **Özet** (durum ve en önemli 5 iş), **Yapılacaklar** (P0–P3 görev listesi; sorumlu, efor ve etki filtreleri, tamamlandı işareti), **Bulgular** (Teknik Denetim ve İçerik ve SEO tek sekmede, gruplu alt menüyle; bulgu listesi ve grafikler), **Sayfalar** (sayfa gezgini: bir sayfa seçince bütün bulguları), **Geçmiş ve Rapor** (yayın kararı, dışa aktarma, kontrol matrisi, trend, geçmiş taramalar). Projeler, Kuyruk, Site Index Debug ve IndexNow **Araçlar** menüsünde; Ayarlar ve Yardım sağ üstte simge olarak. Tarama bittikten sonra “Denetim Başlat” paneli gizlenir, “Yeni Denetim” ile açılır. Tablo araç çubuğundaki düğmeler “Dışa aktar” ve “Görünüm” menülerinde toplandı; kolon başlıkları ve alt menüler Türkçe.


## 1.3.3 — Grafikler sayfası

Üst menüye **Grafikler** sekmesi eklendi (Genel Bakış'ın yanında). Altı alt sayfa vardır: Genel bakış, Bulgular, Sayfalar, Performans, Trend, Güven & Teknik. Grafikler mevcut tarama verisinden çizilir; yeni bir tarama özelliği, harici kütüphane veya ağ çağrısı yoktur. Bütün grafikler inline SVG ya da CSS sınıflarıyla boyutlanan HTML'dir; CSP (`style-src 'self'`, `script-src 'self'`) enforce modunda da çalışır. Modül `static/assets/modules/charts.js` ve `charts.css` olarak yalnız sekme açıldığında yüklenir. Bulgular sayfasında bir soruna tıklayınca etkilenen kayıtlar açılır ve CSV olarak indirilebilir.


SEO Audit Core; tarama, teknik SEO, içerik kalitesi, erişilebilirlik ve güvenlik kontrollerini yerel ortamda çalıştıran bir crawler ve denetim uygulamasıdır.

## Core 1.3.2 politika revizyonu

Bu sürüm, kontrolleri tek bir “SEO hatası” sınıfında toplamak yerine bulgunun gerçek niteliğini açıkça gösterir:

- **Kritik:** Nesnel teknik arıza veya bloklayıcı indeksleme sorunu
- **Uyarı:** Doğrulanmış ve düzeltilmesi gereken problem
- **Bilgi:** Düşük öncelikli iyileştirme önerisi
- **Ölçüm:** Problem iddiası taşımayan veri
- **Manuel İnceleme:** Kural tabanlı ve bağlama bağlı sinyal
- **Kapalı:** Bu sürümde güvenilir analyzer bulunmadığı için çalıştırılmayan kontrol

## Dört bağımsız skor

1. **SEO ve İndeksleme**
2. **İçerik Kalitesi**
3. **Erişilebilirlik**
4. **Güvenlik ve Gizlilik**

Aileler arasında sabit ağırlık uygulanmaz. Her skor kendi kontrol ailesi içinde hesaplanır. Eski genel sağlık skoru yalnız geriye dönük uyumluluk özeti olarak tutulur; bloklayıcı sorunları gizleyemez.

## Başlıca değişiklikler

- 103 kontrol tanımlıdır: **98 aktif, 5 kapalı**.
- Sabit 300 kelime cezası kaldırıldı. İçerik kapsamı sayfa türüne göre manuel inceleme sinyalidir.
- Sayfa türü URL, DOM, schema, title, heading ve form/landmark sinyalleriyle sınıflandırılır.
- Sabit `%4` keyword density kararı kaldırıldı; art arda tekrar, n-gram ve alan bazlı birikim değerlendirilir.
- Title–H1 ve title–içerik Jaccard sonuçları manuel inceleme düzeyindedir ve skor düşürmez.
- `alt=""` dekoratif görselde doğru kabul edilir; işlevsel veya bilgi taşıyan görsel manuel incelemeye alınır.
- Türkçe URL karakterleri hata değildir. Yalnız bozuk percent-encoding, kontrol karakterleri ve Unicode normalizasyon sorunları raporlanır.
- Genel `missing_schema`, ARIA yokluğu ve analyzer bulunmayan üç hayalet kontrol kapatıldı.
- HowTo/FAQ kontrolleri rich-result veya sıralama garantisi vermez.
- IndexNow ayrı ve isteğe bağlı araçtır; crawl sırasında otomatik dış istek yapılmaz.

## Kapsam

- Yerel crawler, robots.txt ve XML sitemap
- Site-geneli, alt klasör, regex ve tek sayfa taraması
- Canonical, hreflang, status code, yönlendirme ve iç link grafiği
- On-page, içerik, yapılandırılmış veri ve görsel kontrolleri
- Statik erişilebilirlik ve güvenlik kontrolleri
- Proje, toplu tarama, geçmiş, rapor paketi, yedekleme ve kurtarma araçları
- İsteğe bağlı IndexNow URL bildirimi

## Hızlı başlangıç

```powershell
cd C:\Users\kayar\Downloads\seo-audit-suite-core-1.3.4
& C:\Users\kayar\AppData\Local\Python\pythoncore-3.14-64\python.exe -m pip install -r requirements.txt
& C:\Users\kayar\AppData\Local\Python\pythoncore-3.14-64\python.exe .\web_app.py
```

Tarayıcıdan açın:

```text
http://127.0.0.1:5000
```

## Doğrulama

- Python unittest: **145/145 geçti**
- JavaScript syntax kontrolü geçti
- 103 tanımlı / 98 aktif / 5 kapalı kontrol doğrulandı
- Dört bağımsız skor testi geçti
- Sayfa türü, tekrar analizi, bağlamsal alt metin ve URL encoding testleri geçti
- IndexNow servis ve route testleri geçti

Test koşusunda eski DummyWorker test fixture’ına ait bir warning ve kapatılmamış test SQLite bağlantısına ait ResourceWarning görülebilir; test sonucu başarısız değildir.

## Belgeler

- `docs/CORE-1.3-CONTROL-POLICY.md`
- `docs/CORE-1.3-DECISION-MATRIX.md`
- `docs/CHANGELOG_CORE_1.3.1.md`

## Teknik uyumluluk

- Stage 50 — AuditConfig yapılandırma sözleşmesi korunur.
