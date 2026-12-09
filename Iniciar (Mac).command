#!/bin/bash
# Doble clic para abrir la app en Mac.
cd "$(dirname "$0")"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Falta Python. Instálalo desde https://www.python.org/downloads/ y vuelve a abrir este archivo."
  read -p "Enter para cerrar"; exit 1
fi

# ffmpeg (convierte el audio) y deno (YouTube lo exige para descargar)
if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v deno >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then
    echo "Instalando ffmpeg y deno (solo la primera vez)..."
    brew install ffmpeg deno
  else
    echo "Falta Homebrew. Instálalo desde https://brew.sh y vuelve a abrir este archivo."
    read -p "Enter para cerrar"; exit 1
  fi
fi

# Evita que Streamlit pida un correo la primera vez
mkdir -p ~/.streamlit
[ -f ~/.streamlit/credentials.toml ] || printf '[general]\nemail = ""\n' > ~/.streamlit/credentials.toml

[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
echo "Actualizando componentes..."
python -m pip install -q --upgrade pip
python -m pip install -q --upgrade -r requirements.txt

streamlit run app.py --browser.gatherUsageStats false
