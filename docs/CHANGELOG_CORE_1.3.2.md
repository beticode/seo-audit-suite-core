# Core 1.3.2 Değişiklik Günlüğü

- `python web_app.py` çalıştırıldığında oluşan çift modül/JOBS registry hatası giderildi.
- Canlı tarama paneli artık çalışan worker'ın gerçek progress, sayaç ve son 5 URL verisini gösterir.
- Dört skor için aşırı agresif `weight * log(count) * 2` cezası kaldırıldı.
- Bulgu grubu başına sınırlandırılmış, açıklanabilir ceza modeli eklendi.
- Aynı şablon sorununun çok sayıda URL'de tekrarı artık bir skor ailesini tek başına sıfırlamaz.
- URL Explorer title/meta rozetleri: Uygun=yeşil, Kısa/Uzun=turuncu, Eksik/Çok kısa/Çok uzun=kırmızı.
- Salt kategori/ölçüm alanları mavi; teknik uyarılar turuncu; kritikler kırmızı gösterilir.
- Başarılı crawl kaynağı (`start`, `sitemap`, `link`) ölçüm/kategori olduğu için maviye çevrildi.


## 1.3.2 sonuç ekranı hotfix

- `repetition_reasons` backend tarafından metin olarak dönerken frontend'in `.join()` çağırması düzeltildi.
- Metin veya dizi gelebilen alanlar için `textList()` normalizasyonu eklendi.
- Canlı log alanı dizi veya çok satırlı metin yanıtını güvenli biçimde işliyor.
- Tarama tamamlandığında sonuç ekranının `(intermediate value).join is not a function` hatasıyla durması engellendi.
