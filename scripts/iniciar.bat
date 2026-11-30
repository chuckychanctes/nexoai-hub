@echo off
title NexoAI Hub - Servidor local
color 0B

cd /d "%~dp0.."

echo ====================================
echo           NEXOAI HUB
echo          Version 0.1.0
echo ====================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: No se encontro el entorno virtual.
    pause
    exit /b 1
)

echo Iniciando servidor...
echo.
echo API: http://127.0.0.1:8000
echo Swagger: http://127.0.0.1:8000/docs
echo.

".venv\Scripts\python.exe" -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000

pause