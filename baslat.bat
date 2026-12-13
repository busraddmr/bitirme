@echo off
rem TedarIQ sunucusunu ve tarayiciyi acar. Kapatmak icin bu pencereyi kapatin.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Once kurulum gerekli: .venv bulunamadi.
  pause
  exit /b 1
)
if not exist "veri\tedariq.db" ".venv\Scripts\python.exe" -m tedariq.veri.hazirla
start "" /min cmd /c "ping -n 4 127.0.0.1 >nul & start http://127.0.0.1:8000"
".venv\Scripts\python.exe" -m tedariq.web.sunucu
pause
