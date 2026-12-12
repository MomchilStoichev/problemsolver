@echo off
chcp 65001 >nul
cd /d "%~dp0"
title DobrichAlert - phone link

where uv >nul 2>nul
if errorlevel 1 (
  echo uv is not installed. Ask your mentor to install uv.
  pause
  exit /b 1
)

rem First run only: create the new database and fill it with sample data.
if not exist "instance\dobrichalert_ready_v4.txt" (
  echo Preparing the database with sample data...
  uv run flask --app flask_template init-db || goto failed
  uv run flask --app flask_template seed-db || goto failed
  echo ready> "instance\dobrichalert_ready_v4.txt"
)

rem First run only: download cloudflared (gives the app a temporary https address).
if not exist "tools\cloudflared.exe" (
  echo Downloading cloudflared from Cloudflare, about 50 MB...
  if not exist tools mkdir tools
  curl -L --fail -o "tools\cloudflared.exe" "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe" || goto failed
)

rem The app itself, in its own window (only this laptop can reach it directly).
start "DobrichAlert server - close me too" cmd /k uv run flask --app flask_template run --port 8000

echo.
echo Creating the https address for the phone. Wait about 10 seconds...
echo Look for a line with  https://....trycloudflare.com  and open it on the phone.
echo It works on any internet, the phone does not need the same Wi-Fi.
echo To stop: close this window AND the "DobrichAlert server" window.
echo.
if exist "tools\cloudflared.log" del "tools\cloudflared.log"
"tools\cloudflared.exe" tunnel --no-autoupdate --logfile "tools\cloudflared.log" --url http://localhost:8000
pause
exit /b 0

:failed
echo Something went wrong. Show this window to your mentor.
pause
exit /b 1
