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

start "" ".venv\Scripts\pythonw.exe" "agente_gui.pyw"
exit /b 0
