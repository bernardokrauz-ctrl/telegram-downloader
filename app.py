"""Ponto de entrada: monta o FastAPI e sobe o servidor."""
import asyncio
import logging
import os
import socket
import threading
import time
import webbrowser
from contextlib import asynccontextmanager
from pathlib import Path
from logging.handlers import RotatingFileHandler

from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware
from telethon import TelegramClient, errors

import config
import downloads
import storage
import tg
from rotas import router

STATIC = Path(__file__).with_name("static")

log = logging.getLogger("tgdl")
log.setLevel(logging.INFO)
if not log.handlers:
    handler = RotatingFileHandler(config.CONFIG_DIR / "app.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(handler)


@asynccontextmanager
async def lifespan(app: FastAPI):
    config.validar()
    downloads.job_tasks.clear()
    downloads.estado["vagas"] = asyncio.Semaphore(config.SIMULTANEOS)
    storage.carregar_jobs()
    tg.client = TelegramClient(config.SESSAO_PATH, config.API_ID, config.API_HASH)
    await tg.client.start()
    await tg.garantir_dialogos()
    log.info("app iniciado")
    yield
    await downloads.encerrar()
    await tg.client.disconnect()


app = FastAPI(title="Telegram Downloader Local", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
app.include_router(router)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
async def index():
    return FileResponse(STATIC / "index.html")


@app.exception_handler(errors.FloodWaitError)
async def limite_telegram(request, exc):
    return JSONResponse({"detail": f"O Telegram pediu para aguardar {exc.seconds} segundos."}, status_code=429)


@app.exception_handler(Exception)
async def erro_geral(request, exc):
    log.error("erro em %s", request.url.path, exc_info=exc)
    return JSONResponse({"detail": f"Erro: {exc}"}, status_code=500)


def porta_aberta() -> bool:
    try:
        with socket.create_connection(("127.0.0.1", 8000), timeout=0.5):
            return True
    except OSError:
        return False


def abrir_quando_pronto():
    while not porta_aberta():
        time.sleep(0.5)
    webbrowser.open("http://127.0.0.1:8000")


if __name__ == "__main__":
    import uvicorn

    if os.getenv("ABRIR_NAVEGADOR") == "1":
        if porta_aberta():
            webbrowser.open("http://127.0.0.1:8000")
            raise SystemExit(0)
        threading.Thread(target=abrir_quando_pronto, daemon=True).start()
    uvicorn.run("app:app", host="127.0.0.1", port=8000, reload=False)
