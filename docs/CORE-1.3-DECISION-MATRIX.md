# Core 1.3.0 Karar Matrisi

Bu sürüm, kullanıcının seçtiği Claude, Gemini ve GPT kararlarını tek politika altında birleştirir.

## Seçilen 12 karar

| No | Kaynak | Seçilen yaklaşım | Core 1.3 uygulaması |
|---:|---|---|---|
| 1 | Claude | Boş alt değerini bağlama göre değerlendir | Dekoratif `alt=""` geçer; işlevsel/bilgilendirici boş alt manuel inceleme |
| 2 | Gemini | Thin content için sayfa türü sınıflandır | URL, DOM, schema, title, heading ve form sinyalleriyle dinamik tür/eşik |
| 3 | GPT | Jaccard kontrollerini bilgi/manual düzeye indir | Title–H1 ve title–içerik sıfır ağırlıklı manuel inceleme |
| 4 | GPT | Hayalet kontrolleri açıkça kapat | 5 kontrol registry’de kapalı; kullanıcıya çalışıyor gibi gösterilmez |
| 5 | Claude | Dört skoru ana çıktı yap | SEO/İndeksleme, İçerik, Erişilebilirlik, Güvenlik bağımsız |
| 6 | Claude | Sabit aile ağırlığı kullanma | Aileler arasında %50/%25 gibi zorunlu ağırlık yok |
| 7 | Claude | IndexNow ürün boşluğunu kapat | Ayrı, isteğe bağlı ve kullanıcı eylemi gerektiren araç |
| 8 | GPT | “İndekslendi” değil “bildirildi” de | API sonucu yalnız gönderim/alınma olarak raporlanır |
| 9 | GPT | HowTo için rich-result vaadi verme | Manuel inceleme; semantik kullanım olabilir, görünürlük garantisi yok |
| 10 | GPT | CWV etkisini temkinli ifade et | Sayfa deneyimi sinyali; sıralama garantisi değil |
| 11 | GPT | Sayfa türünde çoklu sinyal kullan | URL kalıbı tek karar kaynağı değildir |
| 12 | Nihai karar | Sabit %4 yerine tekrar kalıpları | Art arda tekrar, n-gram ve title/heading/anchor birikimi |

## Ortak bulguların uygulanması

- Google/Bing’in niteliksel önerileri sabit sayısal ceza olarak sunulmaz.
- Title/meta uzunluğu ölçüm veya SERP önizleme sinyalidir.
- Kelime sayısı tek başına kalite ya da ceza değildir.
- Kırık link/görsel, 5xx, canonical döngüsü ve sitemap çelişkileri güçlü teknik kontrollerdir.
- Schema yalnız uygun sayfa türünde ve güncel özellik bağlamında değerlendirilir.
- Güvenlik ve erişilebilirlik saf SEO skorundan ayrıdır.
- Kesin teknik bulgu, sezgi, ölçüm ve manuel inceleme açıkça ayrılır.

## Farklı görüşlerin çözümü

| Tartışma | Nihai Core kararı |
|---|---|
| Thin kontrolü silinsin mi? | Silinmez; manuel inceleme ve sıfır ağırlıkla korunur. |
| Jaccard kalsın mı? | Core’da yalnız editöryal sinyal olarak kalır; puan düşürmez. |
| Genel skor kalsın mı? | Yalnız uyumluluk özeti; dört skor ana gösterim ve bloklayıcı durum bağımsızdır. |
| Hayalet kontroller silinsin mi? | Geçmiş/registry uyumu için kapalı tutulur; analyzer yokken sonuç üretmez. |
| IndexNow zorunlu mu? | Hayır; tamamen opsiyonel ve açık kullanıcı eylemi gerektirir. |
| `alt=""` her zaman pass mi? | Hayır; yalnız dekoratif bağlamda pass. |
