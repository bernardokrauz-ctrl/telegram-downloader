"""Caminhos, credenciais e constantes."""
import os
from pathlib import Path

from dotenv import load_dotenv

CONFIG_DIR = Path.home() / ".config" / "baixar_telegram"
CACHE_DIR = Path.home() / ".cache" / "baixar_telegram" / "thumbs"
PASTA_BASE = Path.home() / "Downloads" / "telegram_arquivos"

for pasta in (CONFIG_DIR, CACHE_DIR, PASTA_BASE):
    pasta.mkdir(parents=True, exist_ok=True)

load_dotenv(CONFIG_DIR / ".env", encoding="utf-8-sig")

API_ID = int(os.getenv("TG_API_ID") or "0")
API_HASH = os.getenv("TG_API_HASH", "")
SESSAO_PATH = str(CONFIG_DIR / "sessao_telegram")
SIMULTANEOS = 2
BLOCO = 512 * 1024
JOBS_PATH = CONFIG_DIR / "jobs.json"
DB_PATH = CONFIG_DIR / "baixados.db"


def validar():
    if not API_ID or not API_HASH:
        raise RuntimeError(f"Defina TG_API_ID e TG_API_HASH em {CONFIG_DIR / '.env'}")
