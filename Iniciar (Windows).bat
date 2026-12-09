@echo off
REM Doble clic para abrir la app en Windows.
cd /d "%~dp0"

where python >nul 2>nul || (
  echo Falta Python. Instalalo desde https://www.python.org/downloads/ marcando "Add Python to PATH".
  pause & exit /b 1
)

set REABRIR=0
where ffmpeg >nul 2>nul || (
  echo Instalando ffmpeg ^(solo la primera vez^)...
  winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
  set REABRIR=1
)
where deno >nul 2>nul || (
  echo Instalando deno ^(solo la primera vez^)...
  winget install -e --id DenoLand.Deno --accept-source-agreements --accept-package-agreements
  set REABRIR=1
)
if "%REABRIR%"=="1" (
  echo.
  echo Listo. Cierra esta ventana y vuelve a abrir "Iniciar (Windows).bat".
  pause & exit /b 0
)

if not exist "%USERPROFILE%\.streamlit\credentials.toml" (
  mkdir "%USERPROFILE%\.streamlit" 2>nul
  > "%USERPROFILE%\.streamlit\credentials.toml" echo [general]
  >> "%USERPROFILE%\.streamlit\credentials.toml" echo email = ""
)

if not exist .venv python -m venv .venv
call .venv\Scripts\activate
echo Actualizando componentes...
python -m pip install -q --upgrade pip
python -m pip install -q --upgrade -r requirements.txt

streamlit run app.py --browser.gatherUsageStats false
pause
