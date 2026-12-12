
@echo off
title VeloCity - Vehicle Analytics Launcher

cd /d "%~dp0"

echo ========================================
echo       VeloCity Vehicle Analytics
echo ========================================

echo Starting FastAPI Backend...
start "VeloCity Backend" cmd /k "cd /d "%~dp0backend" && ..\venv\Scripts\activate && uvicorn main:app --reload --host 127.0.0.1 --port 8000"

timeout /t 3 /nobreak >nul

echo Starting Vehicle Detection...
start "VeloCity Detection" cmd /k "cd /d "%~dp0backend" && ..\venv\Scripts\activate && python vehicle_counting.py"

echo Starting Frontend...
start "VeloCity Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

timeout /t 5 /nobreak >nul

echo Opening VeloCity Dashboard...
start http://localhost:5173

echo All application processes launched!
