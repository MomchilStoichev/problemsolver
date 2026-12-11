@echo off
chcp 65001 >nul
cd /d "%~dp0"
title DobrichAlert

where uv >nul 2>nul
if errorlevel 1 (
  echo uv is not installed. Ask your mentor to install uv.
  pause
  exit /b 1
)

rem First run only: create the new database and fill it with sample data.
if not exist "instance\dobrichalert_ready_v2.txt" (
  echo Preparing the database with sample data...
  uv run flask --app flask_template init-db || goto failed
  uv run flask --app flask_template seed-db || goto failed
  echo ready> "instance\dobrichalert_ready_v2.txt"
)

echo.
echo DobrichAlert is starting: http://localhost:8000
echo Demo login: obshtina@dobrichalert.bg / demo1234
echo Close this window to stop the app.
echo.
start "" cmd /c "timeout /t 4 >nul & start http://localhost:8000"
uv run flask --app flask_template run --debug --port 8000
pause
exit /b 0

:failed
echo Something went wrong. Show this window to your mentor.
pause
exit /b 1
