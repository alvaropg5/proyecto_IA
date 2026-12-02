@echo off
cd /d "%~dp0" REM Ensures that the script always runs from the project's root folder.


if not exist ".venv" (
    echo Creando entorno virtual...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] No se pudo crear el entorno virtual. Comprueba que Python este instalado y en el PATH.
        pause
        exit /b 1
    )
) else (
    echo El entorno virtual ya existe.
)

echo Actualizando pip e instalando dependencias...
.venv\Scripts\python.exe -m pip install --upgrade pip
.venv\Scripts\python.exe -m pip install -r requirements.txt

if errorlevel 1 (
    echo [ERROR] Fallo la instalacion de dependencias.
    pause
    exit /b 1
)

echo.
echo === Instalacion completada. Ya puedes ejecutar run.bat ===
pause