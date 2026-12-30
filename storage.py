"""Persistencia: fila em JSON e registro de baixados em SQLite."""
import json
import logging
import os
import sqlite3
from pathlib import Path
from typing import Dict, Optional

import config

log = logging.getLogger("tgdl")
jobs: Dict[str, dict] = {}


def salvar_jobs():
    tmp = config.JOBS_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, config.JOBS_PATH)


def carregar_jobs():
    jobs.clear()
    if not config.JOBS_PATH.exists():
        return
    try:
        jobs.update(json.loads(config.JOBS_PATH.read_text(encoding="utf-8")))
    except (OSError, ValueError):
        log.exception("jobs.json ilegivel, ignorando")
        return
    for job in jobs.values():
        if job["status"] == "running":
            job["status"] = "interrupted"
            for f in job["files"]:
                if f["status"] not in ("done", "skipped", "error"):
                    f.update(status="interrupted", speed=0, eta=None, wait=0)


def banco() -> sqlite3.Connection:
    con = sqlite3.connect(config.DB_PATH)
    con.execute("CREATE TABLE IF NOT EXISTS baixados (chat_id INTEGER, msg_id INTEGER, caminho TEXT, PRIMARY KEY (chat_id, msg_id))")
    return con


def registrar(chat_id: int, msg_id: int, caminho: Path):
    con = banco()
    with con:
        con.execute("INSERT OR REPLACE INTO baixados VALUES (?, ?, ?)", (chat_id, msg_id, str(caminho)))
    con.close()


def caminho_baixado(chat_id: int, msg_id: int) -> Optional[Path]:
    con = banco()
    linha = con.execute("SELECT caminho FROM baixados WHERE chat_id=? AND msg_id=?", (chat_id, msg_id)).fetchone()
    con.close()
    if linha and Path(linha[0]).exists():
        return Path(linha[0])
    return None
