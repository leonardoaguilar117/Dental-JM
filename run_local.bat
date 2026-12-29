@echo off
setlocal
chcp 65001 >nul
title Odontrick - servidor local
cd /d "%~dp0"

echo ============================================
echo   Odontrick - ejecucion local
echo ============================================
echo.

rem --- 1. Verificar Python ---
where python >nul 2>nul
if errorlevel 1 (
    echo [ERROR] No se encontro Python. Instalalo desde https://www.python.org/downloads/
    echo         y marca la casilla "Add Python to PATH".
    pause
    exit /b 1
)

rem --- 2. Modo: normal (datos reales en .\data) o demo (datos ficticios en .\data_demo) ---
set "DATA_DIR=data"
set "SEED="
if /i "%~1"=="demo" (
    set "DATA_DIR=data_demo"
    set "SEED=demo"
    if /i "%~2"=="reset" if exist "data_demo\odontrick.db" (
        del /q "data_demo\odontrick.db*"
        echo [OK] Demostracion reiniciada.
    )
)

rem --- 3. Crear entorno virtual (solo la primera vez) ---
if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creando entorno virtual .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] No se pudo crear el entorno virtual.
        pause
        exit /b 1
    )
)

rem --- 4. Instalar dependencias (solo si cambio requirements.txt) ---
set "STAMP=.venv\requirements.stamp"
fc /b requirements.txt "%STAMP%" >nul 2>nul
if errorlevel 1 (
    echo [2/3] Instalando dependencias, puede tardar un par de minutos ...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip -q
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt -q
    if errorlevel 1 (
        echo [ERROR] Fallo la instalacion de dependencias.
        pause
        exit /b 1
    )
    copy /y requirements.txt "%STAMP%" >nul
) else (
    echo [2/3] Dependencias ya instaladas.
)

rem --- 5. Variables locales (la app genera su propia clave secreta en DATA_DIR) ---
set "SECRET_KEY="
set "SEED_DEMO="
set "DATABASE_URL="
set "ENVIRONMENT="
set "PORT=8000"

echo [3/3] Iniciando servidor en http://localhost:%PORT%
echo.
if "%SEED%"=="demo" (
    echo   DEMOSTRACION con datos ficticios. Usuarios: ana / demo123  y  pablo / demo123
) else (
    echo   La primera vez se abre el asistente para configurar tu consultorio.
    echo   Tus datos se guardan en la carpeta "data": respaldala.
    echo   Para ver una demostracion:  run_local.bat demo
)
echo.
echo   Para detener el servidor presiona Ctrl+C.
echo.

rem Abre el navegador unos segundos despues de arrancar
start "" /min cmd /c "timeout /t 4 >nul & start http://localhost:%PORT%"

".venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port %PORT%

echo.
echo Servidor detenido.
pause
endlocal
