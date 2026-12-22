@echo off
title AI Trading Terminal
echo AI Trading Terminal Baslatiliyor...

if exist "%~dp0ai-service\venv\Scripts\uvicorn.exe" (
    start "AI Trading Terminal - Python API" /MIN cmd /c "cd /d "%~dp0ai-service" && .\venv\Scripts\uvicorn main:app --host 127.0.0.1 --port 8000"
) else (
    start "AI Trading Terminal - Python API" /MIN cmd /c "cd /d "%~dp0ai-service" && uvicorn main:app --host 127.0.0.1 --port 8000"
)

start "AI Trading Terminal - Next.js" /MIN cmd /c "cd /d "%~dp0frontend" && npm run dev"

echo Sunucular baslatiliyor... Lutfen 5 saniye bekleyin.
timeout /t 5 /nobreak > NUL

start http://localhost:3000
