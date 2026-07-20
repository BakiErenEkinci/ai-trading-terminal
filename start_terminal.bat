@echo off
title AI Trading Terminal
echo AI Trading Terminal Baslatiliyor...

cd "C:\Users\erene\Desktop\VS projects\ai-trading-terminal\ai-service"
start "AI Trading Terminal - Python API" /MIN cmd /c ".\venv\Scripts\uvicorn main:app --host 0.0.0.0 --port 8000"

cd "C:\Users\erene\Desktop\VS projects\ai-trading-terminal\frontend"
start "AI Trading Terminal - Next.js" /MIN cmd /c "npm run dev"

echo Sunucular baslatiliyor... Lutfen 5 saniye bekleyin.
timeout /t 5 /nobreak > NUL

start http://localhost:3000
