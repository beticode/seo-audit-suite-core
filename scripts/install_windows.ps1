$ErrorActionPreference = "Stop"
Set-Location -Path (Split-Path -Parent $MyInvocation.MyCommand.Path)\..
Write-Host "[SEO Audit Suite] Windows kurulum basliyor..."

if (-not (Test-Path ".venv")) {
  py -3 -m venv .venv
}

& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt

$installChromium = Read-Host "Rendered crawl / PDF icin Playwright Chromium kurulsun mu? (E/H)"
if ($installChromium -match "^[EeYy]") {
  & .\.venv\Scripts\python.exe -m playwright install chromium
}

& .\.venv\Scripts\python.exe scripts\check_environment.py
Write-Host "[SEO Audit Suite] Kurulum tamamlandi. Baslatmak icin START-WINDOWS.bat calistirin."
