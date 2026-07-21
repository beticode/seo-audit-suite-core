# Core 1.3.0 Değişiklik Günlüğü

## Kontrol politikası

- Dört bağımsız skor ailesi eklendi.
- `result_type`, `evidence_type`, `score_family`, `score_weight`, `action` alanları eklendi.
- 103 kontrolün 98'i aktif, 5'i kapalı olarak sınıflandırıldı.
- Kritik/uyarı/bilgi/ölçüm/manuel inceleme/kapalı ayrımı eklendi.

## İçerik ve on-page

- Sabit 300 kelime kritik cezası kaldırıldı.
- Çok sinyalli sayfa türü sınıflandırıcısı eklendi.
- Ateşman skoru ölçüm olarak gösterilir.
- Sabit `%4` keyword density kararı kaldırıldı.
- Art arda tekrar, n-gram ve alan bazlı birikim analizi eklendi.
- Jaccard uyumsuzlukları sıfır ağırlıklı manuel incelemeye çekildi.

## Görseller ve URL

- Dekoratif, işlevsel ve bilgilendirici boş alt bağlamları ayrıldı.
- Türkçe karakter cezası kaldırıldı.
- Bozuk percent-encoding, kontrol karakteri ve Unicode normalizasyon kontrolü eklendi.
- Görsel ölçülerinde HTML boyutları yanında CSS `aspect-ratio` kabul edilir.

## Schema ve platform

- Genel `missing_schema` kontrolü kapatıldı.
- HowTo/FAQ görünürlük garantisi kaldırıldı.
- Opsiyonel IndexNow anahtar, durum, gönderim ve geçmiş servisi eklendi.
- IndexNow crawl sırasında otomatik çalışmaz.

## Arayüz ve raporlama

- Dashboard dört skor kartını ana çıktı olarak gösterir.
- Rapor filtrelerine Manuel İnceleme ve Ölçüm eklendi.
- Kontrol sözlüğünde aile, kanıt, sonuç türü ve ağırlık gösterilir.
- Bloklayıcı issue’lar genel skordan bağımsız gösterilir.
