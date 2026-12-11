# SEO Audit Core 1.3.4 Kurulumu

## Windows PowerShell

1. ZIP dosyasını tamamen yeni bir klasöre çıkarın. Eski sürümün üzerine kopyalamayın.
2. Klasöre girin:

```powershell
cd C:\Users\kayar\Downloads\seo-audit-suite-core-1.3.4
```

3. Bağımlılıkları kullandığınız Python yorumlayıcısıyla kurun:

```powershell
& C:\Users\kayar\AppData\Local\Python\pythoncore-3.14-64\python.exe -m pip install -r requirements.txt
```

4. Uygulamayı başlatın:

```powershell
& C:\Users\kayar\AppData\Local\Python\pythoncore-3.14-64\python.exe .\web_app.py
```

5. Tarayıcıda açın:

```text
http://127.0.0.1:5000
```

## Sürüm doğrulaması

Arayüzde ve konsol çıktısında `SEO Audit Core 1.3.4` görünmelidir. Eski görünüm açılırsa farklı klasörden çalıştırıyorsunuz.

## Port değiştirme

```powershell
$env:PORT="5001"
& C:\Users\kayar\AppData\Local\Python\pythoncore-3.14-64\python.exe .\web_app.py
```

## Veri klasörleri

`data/logs`, `data/history`, `data/jobs`, `data/indexnow` ve diğer runtime klasörleri gerektiğinde otomatik oluşturulur.

## IndexNow güvenlik notu

IndexNow varsayılan olarak herhangi bir bildirim göndermez. Anahtar üretmek ve URL göndermek için arayüzdeki **IndexNow** menüsünde açık kullanıcı eylemi gerekir. Gönderim, URL’nin taranacağı veya indeksleneceği anlamına gelmez.
