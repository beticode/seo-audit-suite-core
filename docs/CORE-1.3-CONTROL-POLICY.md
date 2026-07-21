# Core 1.3.0 Kontrol Politikası

Bu belge, tanımlı 103 kontrolün yeni sonuç sınıfını, skor ailesini, kanıt türünü, ağırlığını ve uygulanacak aksiyonu gösterir.

## Özet

| Alan | Değer |
|---|---:|
| Tanımlı kontrol | 103 |
| Aktif kontrol | 98 |
| Kapalı kontrol | 5 |

### Sonuç türleri

| Sonuç | Adet |
|---|---:|
| critical | 13 |
| disabled | 5 |
| information | 7 |
| manual_review | 18 |
| measurement | 31 |
| warning | 29 |

### Skor aileleri

| Skor ailesi | Adet |
|---|---:|
| accessibility | 9 |
| content_quality | 32 |
| security_privacy | 13 |
| technical_seo | 49 |

## 103 kontrol matrisi

| No | Kod | Kontrol | Aktif | Sonuç | Skor ailesi | Kanıt | Ağırlık | Aksiyon |
|---:|---|---|:---:|---|---|---|---:|---|
| 1 | `missing_title` | Title eksik | Evet | Kritik | İçerik Kalitesi | Kesin teknik kanıt | 5.0 | Her indexlenebilir HTML sayfaya açıklayıcı ve benzersiz bir title ekleyin. |
| 2 | `duplicate_title` | Duplicate title | Evet | Uyarı | İçerik Kalitesi | Kesin teknik kanıt | 2.5 | Farklı arama niyetli indexlenebilir sayfaların title değerlerini ayrıştırın. |
| 3 | `missing_meta` | Meta description eksik | Evet | Uyarı | İçerik Kalitesi | Kesin teknik kanıt | 1.0 | Önemli arama açılış sayfalarına özgün ve açıklayıcı description yazın. |
| 4 | `duplicate_meta` | Duplicate meta description | Evet | Bilgi | İçerik Kalitesi | Kesin teknik kanıt | 0.35 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 5 | `missing_h1` | H1 eksik | Evet | Uyarı | İçerik Kalitesi | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 6 | `multiple_h1` | Birden fazla H1 | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Sayfa yapısını inceleyin; birden fazla H1 tek başına SEO arızası değildir. |
| 7 | `heading_hierarchy` | Başlık hiyerarşisi bozuk | Evet | Ölçüm | Erişilebilirlik | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 8 | `missing_viewport` | Viewport etiketi eksik | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 9 | `missing_charset` | Charset etiketi eksik | Evet | Bilgi | SEO ve İndeksleme | Kesin teknik kanıt | 0.35 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 10 | `missing_favicon` | Favicon eksik | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 11 | `missing_og` | Open Graph eksik | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 12 | `missing_twitter` | Twitter Card eksik | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 13 | `missing_canonical` | Canonical eksik | Evet | Manuel İnceleme | SEO ve İndeksleme | Kesin teknik kanıt | 0.0 | Yalnız duplicate, parametreli veya alternatif URL riski varsa canonical gereksinimini inceleyin. |
| 14 | `noindex_pages` | Noindex sayfalar | Evet | Manuel İnceleme | SEO ve İndeksleme | Kesin teknik kanıt | 0.0 | Noindex kararını sitemap, iç linkler ve projenin beklenen indexleme niyetiyle karşılaştırın. |
| 15 | `https_off` | HTTPS kullanılmıyor | Evet | Kritik | SEO ve İndeksleme | Kesin teknik kanıt | 8.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 16 | `missing_hreflang` | Hreflang eksik | Evet | Manuel İnceleme | SEO ve İndeksleme | Kesin teknik kanıt | 0.0 | Yalnız eşdeğer çok dilli veya çok bölgeli sayfa kümelerinde hreflang bekleyin. |
| 17 | `missing_schema` | Schema eksik | Hayır | Kapalı | İçerik Kalitesi | İnsan incelemesi gerekli | 0.0 | Genel schema zorunluluğu kaldırıldı; yalnız sayfa türüne uygun schema kuralları çalışır. |
| 18 | `missing_alt` | Alt text eksik görseller | Evet | Uyarı | Erişilebilirlik | Kesin teknik kanıt | 2.0 | Alt niteliği hiç bulunmayan bilgilendirici veya işlevsel görselleri düzeltin. |
| 19 | `missing_img_dimensions` | Boyut eksik görseller | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 1.0 | HTML width/height veya CSS aspect-ratio ile görsel alanını önceden ayırın. |
| 20 | `deep_pages` | Derin sayfalar | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 21 | `broken_internal_links` | Broken internal links | Evet | Kritik | SEO ve İndeksleme | Kesin teknik kanıt | 8.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 22 | `nofollow_internal` | İç linklerde nofollow var | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 23 | `missing_breadcrumb` | Breadcrumb eksik | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 24 | `missing_skip` | Skip link eksik | Evet | Ölçüm | Erişilebilirlik | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 25 | `low_aria` | ARIA sinyalleri zayıf | Hayır | Kapalı | Erişilebilirlik | İnsan incelemesi gerekli | 0.0 | ARIA yokluğu hata değildir; hatalı ARIA referansları ayrı erişilebilirlik kontrollerinde ölçülür. |
| 26 | `cookie_consent` | Cookie consent bulunamadı | Evet | Manuel İnceleme | Güvenlik ve Gizlilik | Kural tabanlı tahmin | 0.0 | Yalnız non-essential cookie veya tracker tespit edildiğinde consent gereksinimini değerlendirin. |
| 27 | `mixed_content` | Mixed content | Evet | Kritik | Güvenlik ve Gizlilik | Kesin teknik kanıt | 8.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 28 | `cache_headers` | Önbellek header'ları zayıf | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 29 | `compression_off` | Sıkıştırma kapalı | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 30 | `thin_content` | İnce içerik / düşük kelime sayısı | Evet | Manuel İnceleme | İçerik Kalitesi | Kural tabanlı tahmin | 0.0 | Sayfa türü ve arama niyetine göre içerik kapsamını manuel olarak değerlendirin. |
| 31 | `hard_readability` | Okunabilirlik zor | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Ateşman skorunu hedef kitle ve içerik türüyle birlikte yorumlayın. |
| 32 | `soft_404` | Soft 404 şüphesi | Evet | Kritik | SEO ve İndeksleme | Kural tabanlı tahmin | 8.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 33 | `orphan_pages` | Orphan / sitemap-only sayfalar | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 34 | `low_inlink_equity` | İç link equity zayıf | Evet | Manuel İnceleme | SEO ve İndeksleme | Kural tabanlı tahmin | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 35 | `parameter_duplication` | URL parametre duplikasyonu | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 36 | `redirect_chains` | Yönlendirme zinciri | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 37 | `anchor_distribution` | Anchor text dağılımı zayıf | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 38 | `link_position_imbalance` | İçerik içi link zayıf | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 39 | `freshness_last_modified` | İçerik güncelliği / Last-Modified | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Last-Modified bilgisini teknik ölçüm olarak gösterin; eksikliğini SEO hatası saymayın. |
| 40 | `image_filename_seo` | Görsel dosya adı SEO zayıf | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 41 | `video_schema_missing` | Video embed var ama VideoObject yok | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 42 | `title_too_short` | Title çok kısa | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 43 | `title_too_long` | Title çok uzun | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 44 | `meta_too_short` | Meta description çok kısa | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 45 | `meta_too_long` | Meta description çok uzun | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 46 | `duplicate_h1` | Duplicate H1 | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 47 | `title_h1_mismatch` | Title ve H1 uyumu zayıf | Evet | Manuel İnceleme | İçerik Kalitesi | Kural tabanlı tahmin | 0.0 | Düşük sözcük örtüşmesini eş anlamlılar ve sayfa bağlamıyla manuel kontrol edin. |
| 48 | `title_content_mismatch` | Title ve içerik uyumu zayıf | Evet | Manuel İnceleme | İçerik Kalitesi | Kural tabanlı tahmin | 0.0 | Jaccard sonucu semantik anlamı ölçmez; yalnız editöryal inceleme sinyali olarak kullanın. |
| 49 | `keyword_stuffing_risk` | Keyword stuffing riski | Evet | Manuel İnceleme | İçerik Kalitesi | Kural tabanlı tahmin | 0.0 | Yoğunluk yüzdesi yerine art arda tekrar, n-gram ve alan bazlı birikimi inceleyin. |
| 50 | `missing_lang_attr` | HTML lang eksik | Evet | Uyarı | Erişilebilirlik | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 51 | `invalid_hreflang` | Geçersiz hreflang kodu | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 52 | `hreflang_self_missing` | Hreflang self-reference eksik | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 53 | `hreflang_reciprocal` | Hreflang return tag sorunu | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 54 | `hreflang_xdefault_missing` | x-default eksik | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 55 | `multiple_canonical` | Birden fazla canonical | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 56 | `cross_canonical` | Cross-canonical sayfalar | Evet | Manuel İnceleme | SEO ve İndeksleme | Kural tabanlı tahmin | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 57 | `canonical_target_non_200` | Canonical hedefi 4xx/5xx | Evet | Kritik | SEO ve İndeksleme | Kesin teknik kanıt | 8.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 58 | `canonical_target_noindex` | Canonical hedefi noindex | Evet | Kritik | SEO ve İndeksleme | Kesin teknik kanıt | 6.0 | Canonical hedefindeki noindex çelişkisini kaldırın veya canonical hedefini değiştirin. |
| 59 | `canonical_cycle` | Canonical döngüsü | Evet | Kritik | SEO ve İndeksleme | Kesin teknik kanıt | 8.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 60 | `sitemap_noindex` | Sitemap'te noindex URL | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 61 | `sitemap_redirects` | Sitemap'te yönlenen URL | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 1.5 | Sitemap içinde yalnız nihai canonical 200 URL'leri bırakın. |
| 62 | `sitemap_broken_urls` | Sitemap'te kırık URL | Evet | Kritik | SEO ve İndeksleme | Kesin teknik kanıt | 8.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 63 | `client_error_pages` | 4xx sayfalar | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 2.0 | İç link veya sitemap ile keşfedilen 4xx URL'leri düzeltin; bilinçli kaldırılmış bağlantısız URL'leri ayırın. |
| 64 | `server_error_pages` | 5xx sayfalar | Evet | Kritik | SEO ve İndeksleme | Kesin teknik kanıt | 8.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 65 | `long_urls` | Çok uzun URL | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 66 | `deep_path_urls` | Path derinliği yüksek URL | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 67 | `uppercase_urls` | Büyük harf içeren URL | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 68 | `non_ascii_urls` | URL encoding / normalizasyon sorunu | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 1.0 | Türkçe karakteri değil, bozuk percent-encoding ve Unicode normalizasyon çakışmasını düzeltin. |
| 69 | `tracking_params` | Tracking parametreli URL | Evet | Manuel İnceleme | SEO ve İndeksleme | Kural tabanlı tahmin | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 70 | `schema_required_missing` | Schema required field eksik | Evet | Uyarı | İçerik Kalitesi | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 71 | `faq_schema_invalid` | FAQ schema geçersiz | Evet | Manuel İnceleme | İçerik Kalitesi | Kural tabanlı tahmin | 0.0 | FAQ işaretlemesini görünür sorularla eşleştirin; rich-result görünürlüğünün sınırlı olabileceğini belirtin. |
| 72 | `howto_schema_invalid` | HowTo schema geçersiz | Evet | Manuel İnceleme | İçerik Kalitesi | Kural tabanlı tahmin | 0.0 | HowTo işaretlemesini yalnız gerçek adımlı içerikte doğrulayın; Google rich-result avantajı vaat etmeyin. |
| 73 | `breadcrumb_schema_missing` | Breadcrumb var ama schema yok | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 74 | `missing_theme_color` | Theme-color etiketi eksik | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 75 | `missing_hsts` | HSTS eksik | Evet | Uyarı | Güvenlik ve Gizlilik | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 76 | `missing_csp` | CSP eksik | Evet | Bilgi | Güvenlik ve Gizlilik | Kesin teknik kanıt | 0.35 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 77 | `missing_x_frame_options` | X-Frame-Options eksik | Evet | Bilgi | Güvenlik ve Gizlilik | Kesin teknik kanıt | 0.35 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 78 | `missing_x_content_type_options` | X-Content-Type-Options eksik | Evet | Bilgi | Güvenlik ve Gizlilik | Kesin teknik kanıt | 0.35 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 79 | `missing_referrer_policy` | Referrer-Policy eksik | Evet | Bilgi | Güvenlik ve Gizlilik | Kesin teknik kanıt | 0.35 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 80 | `missing_permissions_policy` | Permissions-Policy eksik | Evet | Bilgi | Güvenlik ve Gizlilik | Kesin teknik kanıt | 0.35 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 81 | `insecure_form_actions` | Güvensiz form action | Evet | Kritik | Güvenlik ve Gizlilik | Kesin teknik kanıt | 8.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 82 | `form_label_issues` | Form label eksikleri | Evet | Uyarı | Erişilebilirlik | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 83 | `table_header_missing` | Table header semantics eksik | Evet | Uyarı | Erişilebilirlik | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 84 | `missing_main_landmark` | Main landmark eksik | Evet | Uyarı | Erişilebilirlik | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 85 | `low_semantic_html` | Semantik HTML sinyali zayıf | Evet | Manuel İnceleme | SEO ve İndeksleme | Kural tabanlı tahmin | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 86 | `placeholder_content` | Placeholder / lorem ipsum içerik | Hayır | Kapalı | İçerik Kalitesi | İnsan incelemesi gerekli | 0.0 | Aktif analyzer tamamlanana kadar kontrol çalıştırılmaz. |
| 87 | `image_only_pages` | Metinsiz / görsel ağırlıklı sayfa | Hayır | Kapalı | İçerik Kalitesi | İnsan incelemesi gerekli | 0.0 | Güvenilir sayfa amacı sınıflandırıcısı tamamlanana kadar kontrol çalıştırılmaz. |
| 88 | `js_heavy_empty_body` | JS ağır / boş gövde riski | Hayır | Kapalı | İçerik Kalitesi | İnsan incelemesi gerekli | 0.0 | Rendered DOM olmayan Core sürümünde kontrol çalıştırılmaz. |
| 89 | `empty_alt_images` | Boş alt text görseller | Evet | Manuel İnceleme | Erişilebilirlik | Kural tabanlı tahmin | 0.0 | Boş alt dekoratif görselde doğrudur; yalnız işlevsel veya bilgi taşıyan görselleri düzeltin. |
| 90 | `missing_image_srcset` | Responsive image srcset eksik | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 91 | `legacy_image_formats` | Modern görsel formatı kullanılmıyor | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 92 | `broken_images` | Broken images | Evet | Uyarı | İçerik Kalitesi | Kesin teknik kanıt | 2.0 | HTTP ile doğrulanan kırık görsel kaynaklarını düzeltin veya kaldırın. |
| 93 | `publish_date_missing` | Yayın / güncelleme tarihi sinyali eksik | Evet | Manuel İnceleme | İçerik Kalitesi | Kural tabanlı tahmin | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 94 | `stale_publish_age` | Eski tarihli içerik | Evet | Ölçüm | İçerik Kalitesi | Hesaplanan ölçüm | 0.0 | İçerik yaşını yalnız sorgunun tazelik ihtiyacı ve doğrulukla birlikte değerlendirin. |
| 95 | `site_access` | Site erişim sorunu | Evet | Kritik | SEO ve İndeksleme | Kesin teknik kanıt | 8.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 96 | `security_headers_missing` | Güvenlik header eksikleri | Evet | Uyarı | Güvenlik ve Gizlilik | Kesin teknik kanıt | 2.0 | Eksik güvenlik başlıklarını güvenlik skoru kapsamında düzeltin; saf SEO skoru etkilenmez. |
| 97 | `security_csp_weak` | CSP eksik veya zayıf | Evet | Uyarı | Güvenlik ve Gizlilik | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 98 | `security_external_sri_missing` | Harici kaynaklarda SRI eksik | Evet | Manuel İnceleme | Güvenlik ve Gizlilik | Kural tabanlı tahmin | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 99 | `privacy_policy_signals_missing` | Gizlilik/çerez politikası sinyalleri zayıf | Evet | Manuel İnceleme | Güvenlik ve Gizlilik | Kural tabanlı tahmin | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 100 | `crawl_fetch_errors` | Crawler erişim/fetch hataları | Evet | Kritik | SEO ve İndeksleme | Kesin teknik kanıt | 8.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 101 | `crawl_robots_skipped` | Robots nedeniyle atlanan URL'ler | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 102 | `crawl_unsafe_skipped` | Güvenli olmayan hedefler atlandı | Evet | Uyarı | SEO ve İndeksleme | Kesin teknik kanıt | 3.0 | Bulguyu kanıtı ve sayfa bağlamıyla birlikte değerlendirin. |
| 103 | `crawl_max_pages_reached` | Max URL sınırına ulaşıldı | Evet | Ölçüm | SEO ve İndeksleme | Hesaplanan ölçüm | 0.0 | Bu bir kalite hatası değil, tarama kapsamı uyarısıdır; limiti gerekirse artırın. |