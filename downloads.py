"""Fila de downloads."""
import asyncio
import logging
import os
import time
from pathlib import Path
from typing import Dict

import config
import tg
from nomes import nome_arquivo

jobs: Dict[str, dict] = {}

log = logging.getLogger("tgdl")
job_tasks: Dict[str, asyncio.Task] = {}
nomes_reservados_em_uso: set = set()
estado = {"vagas": None}


def reservar_destino(pasta: Path, nome: str) -> Path:
    base, ext = os.path.splitext(nome)
    destino, n = pasta / nome, 2
    while destino.exists() or destino in nomes_reservados_em_uso:
        destino = pasta / f"{base} ({n}){ext}"
        n += 1
    nomes_reservados_em_uso.add(destino)
    return destino


def atualizar_progresso(entry: dict, atual: int, total: int, inicio: float, base: int):
    if not total:
        return
    decorrido = max(time.monotonic() - inicio, 0.001)
    velocidade = (atual - base) / decorrido
    entry["progress"] = round(min(atual / total, 1) * 100, 1)
    entry["speed"] = int(velocidade)
    entry["eta"] = int((total - atual) / velocidade) if velocidade > 0 else None


async def baixar_um(job: dict, entry: dict, entity, pasta: Path):
    async with estado["vagas"]:
        destino = None
        try:
            entry["status"] = "downloading"
            msg = await tg.client.get_messages(entity, ids=entry["msg_id"])
            if not msg or not msg.media:
                raise ValueError("Mensagem sem midia")
            destino = reservar_destino(pasta, nome_arquivo(msg))
            entry["name"] = destino.name
            inicio = time.monotonic()
            await msg.download_media(
                file=str(destino),
                progress_callback=lambda a, t: atualizar_progresso(entry, a, t, inicio, 0),
            )
            entry.update(status="done", progress=100.0, speed=0, eta=None)
        except Exception as exc:
            log.exception("falha na mensagem %s", entry["msg_id"])
            entry.update(status="error", error=str(exc), speed=0, eta=None)
        finally:
            if destino:
                nomes_reservados_em_uso.discard(destino)
async def executar_download(job_id: str):
    job = jobs[job_id]
    tarefas = []
    try:
        entity, nome_canal = await tg.obter_entidade(job["chat_id"])
        pasta = config.PASTA_BASE / nome_canal
        pasta.mkdir(parents=True, exist_ok=True)
        tarefas = [
            asyncio.create_task(baixar_um(job, f, entity, pasta))
            for f in job["files"] if f["status"] not in ("done", "skipped")
        ]
        await asyncio.gather(*tarefas)
        job["status"] = "error" if any(f["status"] == "error" for f in job["files"]) else "done"
    except asyncio.CancelledError:
        for t in tarefas:
            t.cancel()
        await asyncio.gather(*tarefas, return_exceptions=True)
        estado = "interrupted" if job.pop("encerrando", False) else "cancelled"
        job["status"] = estado
        for f in job["files"]:
            if f["status"] not in ("done", "skipped", "error"):
                f.update(status=estado, speed=0, eta=None)
    except Exception as exc:
        log.exception("falha no job %s", job_id)
        job.update(status="error", error=str(exc))


def iniciar_job(job_id: str):
    jobs[job_id].update(status="running", error=None)
    job_tasks[job_id] = asyncio.create_task(executar_download(job_id))


def em_andamento(job_id: str) -> bool:
    task = job_tasks.get(job_id)
    return bool(task and not task.done())


async def encerrar():
    for job_id, task in list(job_tasks.items()):
        if not task.done():
            jobs[job_id]["encerrando"] = True
            task.cancel()
    await asyncio.gather(*job_tasks.values(), return_exceptions=True)
