#!/bin/zsh
set -e
cd "$(dirname "$0")"

PY="$HOME/telegram-env/bin/python"
if [ ! -x "$PY" ] || ! "$PY" -c "import fastapi, uvicorn, telethon, dotenv" 2>/dev/null; then
  PY="$PWD/.venv/bin/python"
  [ -x "$PY" ] || python3 -m venv .venv
  "$PY" -c "import fastapi, uvicorn, telethon, dotenv" 2>/dev/null || "$PY" -m pip install -r requirements.txt
fi

export ABRIR_NAVEGADOR=1
exec "$PY" app.py
