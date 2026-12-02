@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [AVISO] El entorno virtual no esta configurado.
    echo Ejecuta primero setup.bat para instalar las dependencias.
    pause
    exit /b 1
)

echo Iniciando Metrorrey...
.venv\Scripts\python.exe src\interface.py
pause