# SEO Audit Suite — Kurulum Rehberi

> **Sürüm:** 5.50.1-stable
> **Hedef kitle:** Kendi makinesinde local olarak çalıştıracak SEO uzmanları, geliştiriciler ve içerik ekipleri.
> **Hesaplama tarafı:** Tamamen yerel (sitenin HTML'i senin makinende parse edilir). Sadece opsiyonel olarak Google PSI/CrUX/GSC/GA4 ve LLM (Claude / OpenAI / Gemini) için harici API'lar kullanılır.

---

## 1. Sistem Gereksinimleri

| Bileşen | Minimum | Önerilen |
|---|---|---|
| **İşletim sistemi** | Windows 10/11, macOS 12+, Ubuntu 22.04+ | — |
| **Python** | 3.10 | 3.12 |
| **RAM** | 2 GB | 4 GB+ (büyük siteler için 8 GB) |
| **Disk** | 500 MB (Chromium ile birlikte) | 2 GB+ (proje raporları için) |
| **İnternet** | Sadece tarama yapılacak siteyi açabilir olması yeterli | Opsiyonel API'lar için stabil bağlantı |

> **Not:** Tüm hesaplama yerel makinende. Harici API çağrıları sadece sen açıkça etkinleştirirsen yapılır.

---

## 2. Hızlı Kurulum (5 Adım)

### Adım 1 — Python'un yüklü olduğunu doğrula

```bash
python --version
# veya
python3 --version
```

Çıktı `Python 3.10.x` veya üstü olmalı. Yoksa [python.org/downloads](https://www.python.org/downloads/) üzerinden indir.

**Windows kullanıcıları:** Yüklerken **"Add Python to PATH"** seçeneğini mutlaka işaretle.

### Adım 2 — Paketi aç ve dizine gir

```bash
unzip seo-audit-suite-llm-v2-stable.zip
cd seo-audit-suite-llm-v2-stable
```

### Adım 3 — Sanal ortam oluştur ve aktive et (önerilir)

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Windows (cmd.exe):**
```cmd
python -m venv .venv
.venv\Scripts\activate.bat
```

> Aktive olduğunu komut satırının başındaki `(.venv)` etiketinden anlarsın.

### Adım 4 — Bağımlılıkları kur

```bash
pip install -r requirements.txt
```

Yaklaşık 1-2 dakika sürer. Hata alırsan en alttaki **Sorun Giderme** bölümüne bak.

### Adım 5 — Çalıştır

```bash
python web_app.py
```

İlk satırlardan birinde şu görünür:

```
 * Running on http://127.0.0.1:5000
```

Tarayıcıdan `http://127.0.0.1:5000` adresine git. **Hazır.**

> **Durdurmak için** terminal'de `Ctrl + C`.

### Sonraki defalar nasıl çalıştırılır?

Bilgisayarı yeniden başlattıktan veya başka bir gün çalıştıracağında:

```bash
cd seo-audit-suite-llm-v2-stable
source .venv/bin/activate   # Windows: .venv\Scripts\activate.bat
python web_app.py
```

---

## 3. Windows İçin Çift-Tık Kurulum (alternatif)

Komut satırı kullanmak istemiyorsan:

1. Python 3.12'yi yükle (PATH'e ekle).
2. Paket dizinindeki **`INSTALL-WINDOWS.bat`** dosyasına çift tıkla. Sanal ortam + bağımlılıklar otomatik kurulur.
3. **`START-WINDOWS.bat`** ile uygulamayı başlat.

> Bu yöntemde `.env` dosyası dizinin kökünde olmalı (aşağıya bak).

---

## 4. `.env` Dosyası — API Anahtarları

Uygulamanın temel SEO denetim özellikleri (HTML, içerik, schema, link, image, accessibility) **API anahtarı olmadan çalışır**. API anahtarları sadece şu opsiyonel özellikler için gereklidir:

| Özellik | API anahtarı gerekli mi? |
|---|---|
| **HTML/içerik denetimi, sitemap, robots.txt** | Hayır |
| **WCAG / accessibility statik analizi** | Hayır |
| **Schema.org / structured data kontrolü** | Hayır |
| **Cookie / security headers / privacy** | Hayır |
| **PageSpeed Insights (gerçek Lighthouse skoru)** | Evet — `GOOGLE_PSI_API_KEY` |
| **Chrome UX Report (CrUX) gerçek kullanıcı verisi** | Evet — `GOOGLE_CRUX_API_KEY` |
| **Search Console URL Inspection + Search Analytics** | Evet — `GSC_ACCESS_TOKEN` |
| **Google Analytics 4 log eşleştirme** | Evet — `GA4_ACCESS_TOKEN` |
| **LLM destekli trust / iddia-kaynak doğrulama** | Evet — provider'a göre (`ANTHROPIC_API_KEY` / `OPENAI_API_KEY` / `GEMINI_API_KEY`) |
| **Chromium render compare (JS-heavy siteler)** | Hayır (sadece Chromium yükleme gerekir) |

### 4.1 `.env` dosyasını oluştur

Paket içindeki **`.env.example`** dosyasını kopyala ve **`.env`** olarak yeniden adlandır:

**Linux / macOS:**
```bash
cp .env.example .env
```

**Windows:**
```powershell
Copy-Item .env.example .env
```

Sonra `.env` dosyasını bir metin editöründe (Notepad, VS Code, vs.) aç ve aşağıdaki bölümlerde **sadece kullanacağın özelliklerin** anahtarlarını doldur.

> **Önemli:** `.env` dosyası gizli bilgiler içerir. Git'e commit etme, başkasıyla paylaşma. Paket içindeki `.gitignore` zaten ignore ediyor.

### 4.2 LLM Provider — Claude (Anthropic)

`.env` içinde:
```env
ANTHROPIC_API_KEY=sk-ant-api03-...
```

**Anahtarı nereden alırım?**
1. [console.anthropic.com](https://console.anthropic.com/) — Hesap aç.
2. Sol menüde **Settings → API Keys**.
3. **Create Key** → adlandır → kopyala.

**Maliyet:** Anahtar oluşturmak ücretsiz ama LLM çağrıları kullanım başına ücretlidir. Yeni hesaba genellikle 5–10$ kredi tanınır. Varsayılan model `claude-sonnet-4-6`; 100 sayfa için yaklaşık 0.5–2$ maliyet.

### 4.3 LLM Provider — OpenAI

`.env` içinde:
```env
OPENAI_API_KEY=sk-proj-...
```

**Anahtarı nereden alırım?**
1. [platform.openai.com/api-keys](https://platform.openai.com/api-keys) — Hesap aç.
2. **Create new secret key** → adlandır → kopyala.
3. Bir kez gösterilir, kaydet.

**Maliyet:** Hesabına en az 5$ yüklemen gerekir. Varsayılan model `gpt-4o-mini`; 100 sayfa için yaklaşık 0.3–1$.

### 4.4 LLM Provider — Google Gemini

`.env` içinde:
```env
GEMINI_API_KEY=AIza...
```

**Anahtarı nereden alırım?**
1. [aistudio.google.com/apikey](https://aistudio.google.com/apikey) — Google hesabı ile giriş.
2. **Create API key** → mevcut Google Cloud projesini seç veya yeni oluştur.
3. Kopyala.

**Maliyet:** Gemini 2.5 Flash'ın cömert bir ücretsiz kotası var (dakikada 15 istek, günde 1500 istek). Çoğu denetim ücretsiz kapsamda kalır.

### 4.5 Google PageSpeed Insights (PSI)

`.env` içinde:
```env
GOOGLE_PSI_API_KEY=AIza...
```

**Anahtarı nereden alırım?**
1. [console.cloud.google.com](https://console.cloud.google.com/) — Google Cloud projesi oluştur.
2. Sol menüde **APIs & Services → Library** → **"PageSpeed Insights API"** ara → **Enable** et.
3. **APIs & Services → Credentials** → **Create Credentials → API key**.
4. Anahtarı kopyala. (İstersen **Restrict key → API restrictions → PageSpeed Insights API** ile kısıtla.)

**Maliyet:** Tamamen ücretsiz. Kota: günde 25.000 sorgu.

### 4.6 Chrome UX Report (CrUX)

`.env` içinde:
```env
GOOGLE_CRUX_API_KEY=AIza...
```

**Anahtarı nereden alırım?**
PSI ile aynı Google Cloud projesinde:
1. **APIs & Services → Library** → **"Chrome UX Report API"** → **Enable**.
2. Mevcut PSI anahtarını kullanabilirsin (key'in API restrictions'a CrUX'u eklemen yeterli) veya yeni bir anahtar oluştur.

**Maliyet:** Ücretsiz. CrUX sadece yeterli trafiğe sahip URL/origin'ler için veri döner.

### 4.7 Google Search Console (GSC)

GSC OAuth flow'u henüz UI'a entegre değil; **geçici bir access token** kullanılır. Bu token ~1 saatte expire olur, sık denetim yapacaksan bir kerelik birkaç dakika ayırarak yenilemen gerekebilir.

`.env` içinde:
```env
GSC_ACCESS_TOKEN=ya29.a0...
GSC_SITE_URL=https://example.com/
# veya: GSC_SITE_URL=sc-domain:example.com
```

**Token nasıl alırım?**

**Yöntem 1 — OAuth Playground (en hızlı, geçici test için):**
1. [developers.google.com/oauthplayground](https://developers.google.com/oauthplayground/) git.
2. Sağ üstte **gear ⚙ → Use your own OAuth credentials** işaretini kapat. (Varsayılan Google playground client kullanılır.)
3. Sol panelde scope listesinde **Search Console API v1** kısmında `https://www.googleapis.com/auth/webmasters.readonly` seç.
4. **Authorize APIs** → Google hesabınla onay ver. (Bu hesabın GSC property erişimi olmalı.)
5. **Exchange authorization code for tokens** tıkla.
6. Sağ panelde **Access token** kutusundaki değeri kopyala → `.env` içine yapıştır.

> Bu yöntemde token 1 saat geçerli. Süresi dolarsa adım 5'i tekrar et.

**Yöntem 2 — Kalıcı OAuth (geliştirici için):**
Kendi Google Cloud projende OAuth client (Desktop / Web) oluştur, `refresh_token` ile çalış. Bu paket bunun için ek bir yardımcı script içermiyor; ihtiyacın olursa GitHub'da `google-auth-oauthlib` örnekleri var.

**`GSC_SITE_URL` formatı:**
- URL prefix property: `https://example.com/` (sondaki `/` zorunlu)
- Domain property: `sc-domain:example.com`
- Property'i GSC arayüzünden tam aynı şekilde kopyala.

### 4.8 Google Analytics 4 (GA4)

`.env` içinde:
```env
GA4_ACCESS_TOKEN=ya29.a0...
```

**Token nasıl alırım?**
1. OAuth Playground'da (yukarıdaki gibi) scope olarak **Google Analytics Data API v1 — Read only** seç (`https://www.googleapis.com/auth/analytics.readonly`).
2. Aynı flow → access token kopyala.

GA4 property ID'sini UI'dan veya proje ayarlarından gireceksin.

### 4.9 Sunucu Access Log (alternatif Analytics)

API ya da token gerekmez. Yerel bir Apache/Nginx log dosyası varsa:

```env
ACCESS_LOG_PATH=/var/log/nginx/access.log
```

veya Windows için:
```env
ACCESS_LOG_PATH=C:\Logs\access.log
```

Common Log Format veya Combined Log Format desteklenir. Suite dosyayı parse eder, Googlebot hit'lerini URL'lerle eşleştirir.

---

## 5. Chromium / Playwright (Opsiyonel)

JS ile yüklenen siteler için **Render Compare** özelliği Chromium kullanır. Sadece bu özelliği kullanacaksan:

```bash
python -m playwright install chromium
```

(İlk seferde ~150 MB indirir.)

Render Compare olmadan da çoğu site doğru analiz edilir; sadece SPA / Vue / React / Angular gibi JS-heavy sitelerde ham HTML'de boş içerik göründüğünde Chromium gerekir.

> **Linux'ta ek sistem kütüphaneleri gerekirse:**
> ```bash
> sudo python -m playwright install-deps chromium
> ```

---

## 6. Çalıştırma ve Arayüz

### Başlatma

```bash
python web_app.py
```

Geliştirme sunucusu açılır: `http://127.0.0.1:5000`

### Production benzeri çalıştırma (Linux/macOS)

```bash
gunicorn -w 2 -b 127.0.0.1:5000 web_app:app
```

### Arayüz İlk Bakış

- **Üst bar:** Başlangıç URL, sayfa limiti, anahtar kelime, Denetle / Durdur / İndir.
- **Sekmeler** (kontrol grupları): Crawl · Render/PSI · AI/LLM · GSC/CrUX · Analytics · Security · Authority/SERP · Project.
- **Her kontrolün yanındaki `?` ikonu** → üzerine gel, ne işe yaradığı görünür.
- **Sol menü:**
  - **Ana menü:** Dashboard, Site Audit, SEO, PageSpeed, Report, Projects, Batch Queue, Yardım.
  - **Gelişmiş:** Report Packs, Settings, Recovery.
  - **Geliştirici / Sistem:** Production, Assets/CSP, UI Budget, QA/Tests vb.

### İlk Test Denetimi

1. **URL** kutusuna `https://example.com` yaz.
2. **Max URL** = 50.
3. **Anahtar kelime** = `domain, example` (opsiyonel).
4. **LLM modu** sekmesinde "LLM kapalı" bırak (ilk testte API key gerekmesin).
5. **Denetle** → 1-2 dakika içinde rapor çıkar.

---

## 7. Sorun Giderme

### "Python is not recognized" (Windows)
PATH'e Python eklenmemiş. [python.org](https://www.python.org/downloads/) yeniden yükle, **"Add Python to PATH"** kutusunu işaretle.

### "ModuleNotFoundError: No module named 'flask'"
Bağımlılıklar yüklenmedi veya yanlış sanal ortamdasın:
```bash
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### "Address already in use" / "Port 5000 in use"
Başka bir uygulama 5000 portunu kullanıyor (macOS'te AirPlay sık nedendir). Alternatif:
```bash
FLASK_RUN_PORT=5001 python web_app.py
```

### `pip install` çok yavaş ya da donuyor
```bash
pip install --upgrade pip
pip install -r requirements.txt --no-cache-dir
```

### Playwright Chromium kurulumu hata veriyor (Linux)
```bash
sudo apt-get update
sudo python -m playwright install-deps chromium
python -m playwright install chromium
```

### LLM çağrısı "401 unauthorized" / "invalid API key"
- `.env` dosyasının paket dizininin kökünde olduğundan emin ol.
- Boşluk veya tırnak işareti olmadığından emin ol: `OPENAI_API_KEY=sk-proj-...` (eşittirden sonra boşluksuz, tırnaksız).
- Anahtarı yeniden oluştur ve değiştir.
- `.env` değiştikten sonra **uygulamayı yeniden başlat** (auto-reload sırasında bazen okumaz).

### "GSC token expired"
Access token 1 saat sonra geçersizleşir. OAuth Playground'da yeni token al, `.env` dosyasını güncelle, uygulamayı yeniden başlat.

### Audit çok yavaş / RAM tüketiyor
- **Sayfa limiti**ni düşür (50 veya 100).
- **Bekleme** süresini 750 ms veya 1500 ms yap.
- **Render modu**nu "kapalı" tut.
- **LLM max sayfa**yı 3'ün üzerine çıkarma.

### Rapor kaybolduysa / job memory'de tutulduysa
Mevcut sürüm job state'i memory'de tutuyor. Uygulama yeniden başlarsa devam eden audit'ler kaybolur. **Çözüm önerisi:** Bittikten sonra **⬇ İndir** butonu ile raporu JSON olarak indir. Kalıcı job persistence sonraki sürümde planlanan iş.

---

## 8. Güvenlik Notları

- **Localhost varsayılan:** Uygulama yalnızca `127.0.0.1` dinler. LAN/internet'e açmak için ayrıca yapılandırma gerekir (önerilmez).
- **SSRF koruması:** Suite, kullanıcının verdiği URL'leri private IP / metadata endpoint'lerine yönlenmeden önce doğrular (`url_safety.py`).
- **CSP:** Varsayılan olarak report-only modda. Production'da `SEO_AUDIT_CSP_MODE=enforce` yapılabilir.
- **Cookie/secret hijyeni:** `.env`, `data/`, runtime klasörleri `.gitignore`'da. Repo'ya commit etme.
- **API anahtarları:** `.env` dosyası **proje profillerine kaydedilmez**. Sadece tek session için UI'a girilen anahtarlar `data/projects/*.json` içine yazılmaz.

---

## 9. Komut Özeti (cheatsheet)

```bash
# İlk kurulum
python -m venv .venv
source .venv/bin/activate                    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                         # Sonra .env'i düzenle
python -m playwright install chromium        # Opsiyonel (JS-heavy siteler için)

# Her kullanım
source .venv/bin/activate                    # Windows: .venv\Scripts\activate
python web_app.py
# → http://127.0.0.1:5000

# Testler ve doğrulama
python -m unittest discover -s tests         # Tüm testleri çalıştır
python scripts/run_qa.py                     # QA harness

# Production-benzeri (Linux/macOS)
gunicorn -w 2 -b 127.0.0.1:5000 web_app:app
```

---

## 10. İletişim ve Geri Bildirim

Sorun, öneri veya bug raporları için:
- `data/crash_reports/` altındaki en güncel JSON'u paylaş.
- Hangi adımda olduğunu yaz (URL, sayfa sayısı, LLM açık/kapalı, render açık/kapalı).
- Tarayıcı konsolundaki kırmızı hataların ekran görüntüsü çok yardımcı olur.

---

**SEO Audit Suite — 5.50.1-stable**
Yerel · TR öncelikli · Privacy-friendly · Açık kaynak bağımlılıklar

## 1.1.1 çalışma klasörü düzeltmesi

ZIP arşivinden çıkarılan pakette `data/logs` veya diğer boş çalışma klasörleri
bulunmasa bile uygulama bunları başlangıçta otomatik oluşturur. Dosya logu
yazılamayan bir konumda çalıştırılırsa program kapanmak yerine konsol loguyla
devam eder.
