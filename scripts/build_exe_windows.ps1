$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)
if (-not (Test-Path ".venv")) {
  throw ".venv bulunamadı. Önce INSTALL-WINDOWS.bat çalıştırın."
}
. .\.venv\Scripts\Activate.ps1
python -m pip install pyinstaller
python scripts\build_exe.py --onedir --clean
