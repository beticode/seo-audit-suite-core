from __future__ import annotations

from typing import Any


HELP_CONTROL_GROUPS = [
    {
        "area": "Başlangıç ve Crawl",
        "purpose": "Sitenin erişilebilir olup olmadığını, hangi URL'lerin tarandığını, robots.txt/sitemap davranışını ve tarama kapsamını açıklar.",
        "checks": [
            ["site_access", "Ana URL'ye erişilip erişilemediğini ve DNS/timeout/HTTP hata riskini ölçer."],
            ["robots", "robots.txt kurallarının taramaya izin verip vermediğini değerlendirir."],
            ["sitemap", "Sitemap kaynaklarını, kırık/noindex/yönlenen sitemap URL'lerini kontrol eder."],
            ["redirect_chains", "URL'lerin gereksiz yönlendirme zincirleriyle yavaşlayıp yavaşlamadığını gösterir."],
            ["client_error_pages / server_error_pages", "4xx ve 5xx durum kodlarını yakalayarak indeksleme ve kullanıcı deneyimi risklerini gösterir."],
        ],
    },
    {
        "area": "Indexability ve Canonical",
        "purpose": "Sayfaların arama motorları tarafından indekslenebilir olup olmadığını ve canonical sinyallerinin tutarlılığını ölçer.",
        "checks": [
            ["noindex_pages", "İndeks dışı bırakılmış sayfaları listeler."],
            ["missing_canonical", "Canonical etiketi olmayan sayfaları bulur."],
            ["multiple_canonical", "Bir sayfada birden fazla canonical sinyali olup olmadığını kontrol eder."],
            ["canonical_target_non_200", "Canonical hedefinin 200 yerine hata/yönlendirme dönüp dönmediğini gösterir."],
            ["canonical_cycle", "Canonical döngüsü gibi arama motorlarını yanıltabilecek durumları yakalar."],
        ],
    },
    {
        "area": "On-Page SEO",
        "purpose": "Title, meta description, H1 ve başlık yapısının arama sonucuna ve içerik konusuna uygunluğunu kontrol eder.",
        "checks": [
            ["missing_title / duplicate_title", "Başlık etiketi olmayan veya aynı title'ı tekrar eden sayfaları bulur."],
            ["title_too_short / title_too_long", "SERP önizleme ölçümüdür; sabit Google/Bing karakter sınırı değildir."],
            ["missing_meta / duplicate_meta", "Meta description eksikliği ve tekrarlarını kontrol eder."],
            ["missing_h1 / multiple_h1 / duplicate_h1", "Ana başlık yapısının netliğini ölçer."],
            ["title_h1_mismatch", "Yalnız sözcük örtüşmesini ölçen manuel inceleme sinyalidir; puanı düşürmez."],
        ],
    },
    {
        "area": "İçerik Kalitesi",
        "purpose": "Sayfa türü, içerik kapsamı, Ateşman okunabilirliği ve tekrar kalıpları için ölçüm veya manuel inceleme sinyalleri üretir.",
        "checks": [
            ["thin_content", "URL, DOM, schema, title ve heading sinyalleriyle sınıflanan sayfa türüne göre düşük kapsam adaylarını manuel incelemeye taşır."],
            ["hard_readability", "Ateşman okunabilirlik ölçümüdür; Google/Bing cezası veya teknik SEO hatası değildir."],
            ["placeholder_content", "Aktif analyzer tamamlanana kadar kapalıdır; çalışıyormuş gibi gösterilmez."],
            ["image_only_pages", "Güvenilir sayfa amacı sınıflandırması tamamlanana kadar kapalıdır."],
            ["freshness_last_modified / publish_date_missing", "Güncellik, yayın/güncelleme tarihi ve tazelik sinyallerini kontrol eder."],
        ],
    },
    {
        "area": "Kaynak, Doğruluk ve E-E-A-T",
        "purpose": "Özellikle akademik, mevzuat, destek/hibe ve YMYL benzeri içeriklerde kaynakça, güven ve doğruluk sinyallerini ölçer.",
        "checks": [
            ["source_section_missing", "Kaynakça/kaynak bölümü olmayan içerikleri işaretler."],
            ["official_source_missing", "Resmi kurum/akademik kaynak ihtiyacı olan sayfalarda eksik kaynak riskini gösterir."],
            ["ymyl_trust_risk", "Sağlık, hukuk, finans, destek/hibe gibi yüksek güven gerektiren içeriklerde güven riskini belirtir."],
            ["author_signal_missing", "Yazar/uzmanlık/güncelleme sinyalleri zayıf olan sayfaları gösterir."],
            ["llm source_eeat / deep_audit", "LLM açıksa iddia-kaynak uyumu ve E-E-A-T yorumunu derinleştirir."],
        ],
    },
    {
        "area": "İç Linkleme ve Mimari",
        "purpose": "Sayfaların site içinde bulunabilirliğini, link otoritesi dağılımını ve mimari derinliğini analiz eder.",
        "checks": [
            ["orphan_pages", "Sitemap'te olup iç link almayan veya zor bulunan sayfaları gösterir."],
            ["low_inlink_equity", "Az iç link alan zayıf sayfaları yakalar."],
            ["deep_pages / deep_path_urls", "Tıklama veya URL path derinliği yüksek sayfaları gösterir."],
            ["broken_internal_links", "Kırık iç bağlantıları listeler."],
            ["anchor_distribution", "Anchor text dağılımı zayıf veya anlamsız linkleri işaretler."],
        ],
    },
    {
        "area": "Görsel SEO",
        "purpose": "Görsellerin erişilebilirlik, SEO ve performans açısından doğru kullanılıp kullanılmadığını ölçer.",
        "checks": [
            ["missing_alt / empty_alt_images", "Alt niteliği olmayan görselleri uyarır; alt="" dekoratif görselde doğru, bilgi/işlev taşıyanda manuel incelemedir."],
            ["missing_img_dimensions", "HTML width/height veya CSS aspect-ratio ile alan ayrılmayan görselleri bulur."],
            ["missing_image_srcset", "Responsive image kullanımının eksik olduğu görselleri gösterir."],
            ["legacy_image_formats", "WebP/AVIF yerine ağır eski format kullanımını işaretler."],
            ["broken_images", "Yüklenmeyen görsel URL'lerini yakalar."],
        ],
    },
    {
        "area": "Structured Data",
        "purpose": "Yalnız sayfa türüne uygun schema işaretlemelerinin temel yapısını doğrular; her sayfada schema zorunluluğu yoktur.",
        "checks": [
            ["missing_schema", "Genel schema zorunluluğu kaldırılmıştır ve bu kontrol kapalıdır."],
            ["schema_required_missing", "Schema içinde gerekli alanların eksik olduğu durumları işaretler."],
            ["faq_schema_invalid / howto_schema_invalid", "Gerçek görünür içerikle eşleşmeyi manuel incelemeye taşır; Google rich-result görünürlüğü vaat etmez."],
            ["breadcrumb_schema_missing", "Breadcrumb görsel olarak var ama schema yoksa uyarır."],
            ["video_schema_missing", "Video embed bulunan sayfalarda VideoObject eksikliğini gösterir."],
        ],
    },
    {
        "area": "Performans ve PageSpeed",
        "purpose": "Core Web Vitals ve kaynak performansını sayfa deneyimi sinyali olarak yorumlar; tek başına sıralama garantisi vermez.",
        "checks": [
            ["bad_metrics", "PSI/CrUX metriklerinde riskli değerleri özetler."],
            ["blocking_js", "Render-blocking script riskini gösterir."],
            ["large_dom", "DOM boyutunun performans ve etkileşim maliyetini artırıp artırmadığını ölçer."],
            ["third_party", "Üçüncü taraf script/kaynak yoğunluğunu işaretler."],
            ["cache_headers / compression_off", "Önbellek ve sıkıştırma header kalitesini kontrol eder."],
        ],
    },
    {
        "area": "Erişilebilirlik",
        "purpose": "Klavye, ekran okuyucu, semantik HTML, kontrast ve form erişilebilirliği için otomatik sinyaller üretir.",
        "checks": [
            ["missing_skip", "Skip link eksikliği nedeniyle klavye kullanıcılarının zorlanabileceğini gösterir."],
            ["missing_main_landmark", "Ana içerik landmark'ının eksik olup olmadığını kontrol eder."],
            ["form_label_issues", "Form input-label ilişkisi eksiklerini yakalar."],
            ["table_header_missing", "Tablolarda th/header semantiği eksiklerini gösterir."],
            ["low_contrast", "Düşük renk kontrastı şüphesini işaretler."],
        ],
    },
    {
        "area": "Güvenlik ve Gizlilik",
        "purpose": "Temel security header'ları, mixed content, cookie/consent ve analytics gizlilik sinyallerini kontrol eder.",
        "checks": [
            ["https_off / mixed_content", "HTTPS veya karma içerik risklerini gösterir."],
            ["missing_hsts / missing_csp", "HSTS ve CSP gibi güvenlik başlığı eksiklerini yakalar."],
            ["missing_x_frame_options", "Clickjacking riskini azaltan frame korumasını kontrol eder."],
            ["missing_referrer_policy / missing_permissions_policy", "Tarayıcı gizlilik/izin politikası eksiklerini gösterir."],
            ["privacy_analytics_without_consent", "Analytics/izleme kodlarının consent olmadan çalışıp çalışmadığını işaretler."],
        ],
    },
    {
        "area": "Render ve JavaScript",
        "purpose": "Rendered DOM gerektiren kontroller Core sürümünde kapalıdır; Professional sürümde ham/render farkı ile çalıştırılabilir.",
        "checks": [
            ["render_title_changed", "JS render sonrasında title değişiyorsa gösterir."],
            ["render_body_delta", "Ham HTML ile render sonrası gövde içeriği farkını ölçer."],
            ["render_links_added", "JS ile sonradan gelen bağlantıları gösterir."],
            ["js_heavy_empty_body", "Rendered DOM olmayan Core sürümünde kapalıdır."],
            ["render discover", "Render modunda bulunan ek URL'lerin crawl kapsamına katılmasını sağlar."],
        ],
    },
]


def build_help_payload(app_version: str) -> dict[str, Any]:
    total_groups = len(HELP_CONTROL_GROUPS)
    total_examples = sum(len(group.get("checks", [])) for group in HELP_CONTROL_GROUPS)
    return {
        "version": app_version,
        "title": "SEO Audit Suite Yardım ve Kontrol Sözlüğü",
        "summary": "Core 1.3 sözlüğü; kesin teknik bulgu, uyarı, manuel inceleme, ölçüm ve kapalı kontrol ayrımını açıklar.",
        "group_count": total_groups,
        "example_count": total_examples,
        "groups": HELP_CONTROL_GROUPS,
        "usage_modes": [
            {"name": "Hızlı denetim", "description": "Yerel crawler ile temel teknik SEO, içerik, erişilebilirlik ve güvenlik sinyallerini dört ayrı skor halinde üretir."},
            {"name": "Yayın öncesi içerik kontrolü", "description": "Kesin arızaları önerilerden ayırır; kelime sayısı, kelime örtüşmesi ve okunabilirliği ölçüm/manuel inceleme olarak gösterir."},
            {"name": "Opsiyonel IndexNow", "description": "Açık kullanıcı işlemiyle URL değişikliklerini bildirir; gönderim tarama veya indeksleme garantisi değildir."},
        ],
    }
