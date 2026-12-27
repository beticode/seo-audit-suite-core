# SEO Audit Core 1.3.4

## Menü ve ekranlar
- Üst menü: Özet · Yapılacaklar · Bulgular · Sayfalar · Geçmiş ve Rapor · Araçlar ▾ · ⚙ · ?
- Yapılacaklar: rapor iş akışındaki önceliklendirilmiş görevler (P0–P3), sorumlu/efor/etki filtreleri, etki × efor matrisi, tamamlandı işaretleri (tarayıcıda saklanır), manuel inceleme ve doğrulama listeleri.
- Özet: en önemli 5 iş, bulgu türleri, dört skor, trend, yanıt süresi, HTTP kodları, derinlik. Eski metrik kartları “Ayrıntılı metrikler” altında.
- Bulgular: Teknik Denetim ve İçerik ve SEO birleşti (gruplu alt menü: Genel, Teknik, İçerik, Kullanıcı ve güven). Bulgu listesi Rapor'dan buraya taşındı; aynı Erişilebilirlik görünümü tekrar etmiyor.
- Sayfalar: sayfa gezgini (arama, sayfa başına bulgu sayıları, seçilen sayfanın bütün bulguları, site geneli bulgular ayrı), dağılım grafikleri, tüm URL tablosu.
- Geçmiş ve Rapor: yayın kararı, dışa aktarma bağlantıları, kontrol matrisi; trend ve karşılaştırma; geçmiş taramalar.
- Tarama bittikten sonra Denetim Başlat paneli gizlenir; Yeni Denetim düğmesi açar.
- Tablo araç çubuğu: CSV/JSON/MD “Dışa aktar”, görünüm/hazır ayar işlemleri “Görünüm” menüsünde.
- Türkçeleştirme: alt menüler, tablo başlıkları (görüntüde; veri anahtarları değişmedi), gezgin başlıkları, bölüm adları; ekranda görünen geliştirme “Stage” notları kaldırıldı.

## Düzeltmeler
- Geçmiş listesinden açılan rapor ekranda görünmüyordu (`state.data` güncellenmiyordu).
- Bulgu kartları dar alanda üst üste biniyordu (sabit buton yüksekliği).
- Tablo araç çubuğunda arama kutusu, sıralama listesi ve kolon seçimi hiç çalışmıyordu (olay dinleyicisi yoktu). Artık çalışıyor; sayısal kolonlar sayı olarak sıralanıyor (ör. Kelime, Yanıt), sıralama tercihi tarayıcıda saklanıyor.

## Revizyon 1 (12.12.2026) — kayaramazan.com denetiminde bulunan araç hataları
- **robots.txt artık RFC 9309'a göre uygulanıyor.** Python'un `urllib.robotparser`'ı yerine kendi eşleştiricimiz (`core.crawler_engine.RobotsRules`) kullanılıyor: en uzun eşleşen kural geçerli, eşitlikte Allow kazanır, `*` ve `$` joker karakterleri destekleniyor, BOM ve yorum satırları sorun çıkarmıyor. Joomla'nın `Allow: /*.css$` ile başlayan robots.txt'sinde `Disallow: /arama` yok sayılıp `/arama` taranıyordu; artık atlanıyor ve "Robots nedeniyle atlanan URL'ler" sayısına ekleniyor.
- "Robots nedeniyle atlanan URL'ler" sayısı artık benzersiz URL sayısı: her sayfanın menüsünde bağlantısı olan tek bir engelli adres (ör. `/arama`) 37 değil 1 sayılıyor; günlüğe de bir kez yazılıyor.
- Tarama günlüğüne robots.txt durumu yazılıyor ("robots.txt kuralları yüklendi: N kural" / "robots.txt okunamadı").
- **"Canonical hedefi noindex" kendine canonical veren sayfalarda tetiklenmiyor.** Kendini canonical gösteren bir noindex sayfa (ör. arama sayfası) çelişki değildir; bu kayıt tek kritik bulgu olduğunda yayın kararını yanlışlıkla "Yayına hazır değil"e düşürüyordu. Başka bir URL'nin noindex hedefe canonical vermesi hâlâ raporlanır.
- Testler: `tests/test_core_134r1_robots_canonical.py`.

## Revizyon 2 (27.12.2026) — yanlış ve tekrarlı uyarılar
- **Eksik CSP tek bulgu.** Aynı eksik üç ayrı iş olarak yazılıyordu (ikisi P1). Artık CSP yoksa yalnız "CSP eksik" (P3), CSP varsa ve gevşekse yalnız "CSP zayıf" çıkar; "Güvenlik header eksikleri" CSP dışındaki başlıklar içindir. CSP yalnız meta etiketindeyse de var sayılır. Bu değişiklik CSP'si olmayan sitelerde sağlık skorunu yükseltir; eski taramalarla karşılaştırırken dikkate alın.
- **Title ve açıklama uzunluğu gerçek piksel genişliğiyle.** Title 20 px, açıklama 14 px Arial genişlik tablosuyla hesaplanır (sınır 600 / 960 px); karakter sayısı artık "çok uzun" kararı vermez.
- **Title çok kısa:** "Vernik | Site Adı" gibi, H1 ile aynı kısa konu adları işaretlenmez.
- **Title–H1 ve title–içerik:** Jaccard yerine site adı hariç ortak kelime oranı (eşik 0,5; Türkçe ekler tanınır). İçerik uzadıkça oran düşmez.
- **Yayın tarihi eksik:** yalnız makale sayfalarında; `<article>` kartları olan ana sayfa işaretlenmez.
- **Yapılacaklar ekranı:** manuel inceleme tablosunda etkilenen sayfalar açılır listede; tüm sayfaları etkileyen güvenlik bulgusu "46 kayıt" yerine "site geneli (46 sayfa)".
- Testler: `tests/test_core_134r2_reporting.py`.
