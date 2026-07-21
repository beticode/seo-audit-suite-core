@echo off
setlocal
cd /d %~dp0
if not exist .venv (
  echo .venv bulunamadi. Once INSTALL-WINDOWS.bat calistirin.
  pause
  exit /b 1
)
call .venv\Scripts\activate.bat
python -m pip install pyinstaller
python scripts\build_exe.py --onedir --clean
pause
