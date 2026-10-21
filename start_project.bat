@echo off
title DBATU Extractor Launcher
echo ========================================================
echo        Starting DBATU Extractor Tool
echo ========================================================
echo.

:: 1. Launch Backend (Flask on Port 5000)
echo [1/2] Starting Flask Backend on http://localhost:5000 ...
start "DBATU Extractor - Backend" cmd /k "cd /d "%~dp0backend" && python app.py"

:: 2. Launch Frontend (Vite on Port 5173)
echo [2/2] Starting Vite Frontend on http://localhost:5173 ...
start "DBATU Extractor - Frontend" cmd /k "cd /d "%~dp0frontend" && npm run dev"

:: Wait 3 seconds and launch browser
echo.
echo Waiting for servers to initialize...
timeout /t 3 /nobreak >nul
start http://localhost:5173

echo.
echo All services launched!
echo - Frontend: http://localhost:5173
echo - Backend:  http://localhost:5000
echo ========================================================
