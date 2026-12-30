"""Fila de downloads."""
import asyncio
import logging
import os
import time
from pathlib import Path
from typing import Dict

from telethon import errors

import config
import tg
from nomes import nome_arquivo
from storage import caminho_baixado, jobs, registrar, salvar_jobs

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


async def transferir(msg, parcial: Path, entry: dict) -> Path:
    """Baixa para o arquivo .part. Documentos continuam de onde pararam."""
    inicio = time.monotonic()
    if msg.document:
        total = msg.document.size
        feito = parcial.stat().st_size if parcial.exists() else 0
        if feito > total:
            feito = 0
        if feito == total and total:
            return parcial
        feito -= feito % config.BLOCO
        base = feito
        with open(parcial, "r+b" if parcial.exists() else "wb") as arq:
            arq.seek(feito)
            arq.truncate()
            async for pedaco in tg.client.iter_download(msg.media, offset=feito, request_size=config.BLOCO, file_size=total):
                arq.write(pedaco)
                feito += len(pedaco)
                atualizar_progresso(entry, feito, total, inicio, base)
        if feito != total:
            raise ConnectionError("download incompleto")
        return parcial

    salvo = await msg.download_media(
        file=str(parcial),
        progress_callback=lambda a, t: atualizar_progresso(entry, a, t, inicio, 0),
    )
    if not salvo:
        raise ValueError("Esse tipo de midia nao gera arquivo")
    return Path(salvo)
async def baixar_um(job: dict, entry: dict, entity, pasta: Path):
    chat_id, msg_id = job["chat_id"], entry["msg_id"]
    async with estado["vagas"]:
        destino = None
        try:
            existente = caminho_baixado(chat_id, msg_id)
            if existente and job["skip_downloaded"]:
                entry.update(status="skipped", name=existente.name, progress=100.0)
                return
            falhas = 0
            while True:
                try:
                    entry["status"] = "downloading"
                    msg = await tg.client.get_messages(entity, ids=msg_id)
                    if not msg or not msg.media:
                        raise ValueError("Mensagem sem midia")
                    nome = nome_arquivo(msg)
                    entry["name"] = nome
                    # arquivos baixados pela versao antiga: mesmo nome e tamanho
                    igual = pasta / nome
                    if job["skip_downloaded"] and msg.document and igual.is_file() and igual.stat().st_size == msg.document.size:
                        registrar(chat_id, msg_id, igual)
                        entry.update(status="skipped", progress=100.0)
                        return
                    parcial = pasta / f".{chat_id}_{msg_id}.part"
                    pronto = await transferir(msg, parcial, entry)
                    destino = reservar_destino(pasta, nome)
                    os.replace(pronto, destino)
                    registrar(chat_id, msg_id, destino)
                    entry.update(status="done", name=destino.name, progress=100.0, speed=0, eta=None)
                    break
                except errors.FloodWaitError as exc:
                    log.warning("FloodWait de %ss", exc.seconds)
                    for resta in range(exc.seconds + 1, 0, -1):
                        entry.update(status="waiting", wait=resta, speed=0, eta=None)
                        await asyncio.sleep(1)
                except (ConnectionError, TimeoutError, errors.FileReferenceExpiredError, errors.ServerError):
                    falhas += 1
                    if falhas >= 5:
                        raise
                    log.warning("tentativa %s falhou na mensagem %s", falhas, msg_id, exc_info=True)
                    await asyncio.sleep(3 * falhas)
            await asyncio.sleep(1)
        except Exception as exc:
            log.exception("falha na mensagem %s", msg_id)
            entry.update(status="error", error=str(exc), speed=0, eta=None)
        finally:
            if destino:
                nomes_reservados_em_uso.discard(destino)
            salvar_jobs()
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
    finally:
        salvar_jobs()


def iniciar_job(job_id: str):
    jobs[job_id].update(status="running", error=None)
    salvar_jobs()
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
    salvar_jobs()
