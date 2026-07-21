$ErrorActionPreference = "Stop"
Set-Location -Path (Split-Path -Parent $MyInvocation.MyCommand.Path)\..

if (Test-Path ".venv\Scripts\python.exe") {
  $python = ".\.venv\Scripts\python.exe"
} else {
  $python = "python"
}

Write-Host "[SEO Audit Suite] http://127.0.0.1:5000 adresinde baslatiliyor..."
& $python web_app.py
