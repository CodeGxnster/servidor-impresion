@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    py -3 -m venv .venv 2>nul
    if not exist ".venv\Scripts\python.exe" python -m venv .venv 2>nul
)

if not exist ".venv\Scripts\python.exe" (
    echo Python no encontrado.
    echo Instala Python 3.10 o superior y marca "Add Python to PATH".
    pause
    exit /b 1
)

echo Instalando dependencias...
".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
    echo Error al instalar las dependencias.
    pause
    exit /b 1
)

if not exist "tools\SumatraPDF.exe" (
    echo Descargando visor de PDF...
    if not exist "tools" mkdir tools
    powershell -NoProfile -ExecutionPolicy Bypass -Command "$ErrorActionPreference='Stop'; $ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; Invoke-WebRequest -UseBasicParsing -Uri 'https://www.sumatrapdfreader.org/dl/rel/3.5.2/SumatraPDF-3.5.2-64.exe' -OutFile 'tools\SumatraPDF.tmp'; Move-Item -Force 'tools\SumatraPDF.tmp' 'tools\SumatraPDF.exe'; Unblock-File -Path 'tools\SumatraPDF.exe'"
    if not exist "tools\SumatraPDF.exe" (
        if exist "tools\SumatraPDF.tmp" del /q "tools\SumatraPDF.tmp"
        echo Aviso: no se pudo descargar el visor de PDF.
    )
)

start "" ".venv\Scripts\pythonw.exe" "agente_gui.pyw"
exit /b 0
