"""Rotas da API."""
import uuid
import os
import subprocess
import sys
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel

import config
import tg
from nomes import formatar_duracao, nome_arquivo, tem_miniatura, tipo_midia
from downloads import em_andamento, iniciar_job, job_tasks, jobs
from storage import caminho_baixado, salvar_jobs

router = APIRouter()


class DownloadRequest(BaseModel):
    chat_id: int
    message_ids: List[int]
    skip_downloaded: bool = True
class FolderRequest(BaseModel):
    chat_id: int


@router.get("/api/dialogs")
async def listar_dialogos(refresh: bool = False):
    if refresh:
        tg.dialogs_cache.clear()
    await tg.garantir_dialogos()
    return {"dialogs": [{"id": d["id"], "name": d["name"], "type": d["type"]} for d in tg.dialogs_cache.values()]}


@router.get("/api/chats/{chat_id}/messages")
async def listar_mensagens(
    chat_id: int,
    start: int = Query(1, ge=1),
    end: Optional[int] = Query(None, ge=1),
    media_type: str = Query("all", pattern="^(all|photo|video|file)$"),
    q: str = "",
    cursor: int = Query(0, ge=0),
    index: int = Query(0, ge=0),
    page_size: int = Query(200, ge=1, le=500),
):
    entity, nome_canal = await tg.obter_entidade(chat_id)
    q = q.strip()
    itens = []
    idx = index
    ultimo = cursor
    tem_mais = False

    async for msg in tg.client.iter_messages(entity, reverse=True, offset_id=cursor, search=q or None):
        if not msg.media or not msg.file:
            ultimo = msg.id
            continue
        if not q and end and idx >= end:
            break
        if len(itens) >= page_size:
            tem_mais = True
            break
        idx += 1
        ultimo = msg.id
        if not q and idx < start:
            continue
        tipo = tipo_midia(msg)
        if media_type != "all" and tipo != media_type:
            continue
        size_bytes = msg.file.size or 0
        has_thumb = tem_miniatura(msg)
        itens.append({
            "index": idx,
            "id": msg.id,
            "type": tipo,
            "name": nome_arquivo(msg),
            "date": msg.date.timestamp() if msg.date else 0,
            "size_bytes": size_bytes,
            "size_mb": round(size_bytes / (1024 * 1024), 2),
            "duration": formatar_duracao(msg.file.duration) if tipo == "video" else None,
            "thumb_url": f"/api/chats/{chat_id}/messages/{msg.id}/thumb" if has_thumb else None,
            "downloaded": caminho_baixado(chat_id, msg.id) is not None,
        })

    return {
        "items": itens, "dest_folder": str(config.PASTA_BASE / nome_canal),
        "next_cursor": ultimo if tem_mais else None, "next_index": idx,
    }


@router.get("/api/chats/{chat_id}/messages/{msg_id}/thumb")
async def obter_thumb(chat_id: int, msg_id: int):
    cache_file = config.CACHE_DIR / f"{chat_id}_{msg_id}.jpg"
    if cache_file.exists() and cache_file.stat().st_size > 0:
        return FileResponse(cache_file, media_type="image/jpeg")
    entity, _ = await tg.obter_entidade(chat_id)
    msg = await tg.client.get_messages(entity, ids=msg_id)
    if not msg or not msg.media:
        raise HTTPException(status_code=404, detail="Mídia não encontrada")
    saved = await tg.client.download_media(msg, file=str(cache_file), thumb=-1)
    if not saved or not cache_file.exists():
        raise HTTPException(status_code=404, detail="Sem miniatura disponível")
    return FileResponse(cache_file, media_type="image/jpeg")

def buscar_job(job_id: str) -> dict:
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Download nao encontrado")
    return jobs[job_id]


@router.post("/api/downloads")
async def criar_download(req: DownloadRequest):
    if not req.message_ids:
        raise HTTPException(status_code=400, detail="Nenhum item selecionado")
    _, nome_canal = await tg.obter_entidade(req.chat_id)
    job_id = str(uuid.uuid4())
    jobs[job_id] = {
        "id": job_id, "chat_id": req.chat_id, "chat_name": nome_canal,
        "skip_downloaded": req.skip_downloaded, "status": "running", "error": None,
        "files": [{"msg_id": m, "name": f"Mensagem {m}", "status": "queued", "progress": 0.0,
                   "speed": 0, "eta": None, "wait": 0, "error": None} for m in dict.fromkeys(req.message_ids)],
    }
    iniciar_job(job_id)
    return {"job_id": job_id}


@router.get("/api/downloads")
async def listar_downloads():
    return {"jobs": list(jobs.values())}


@router.post("/api/downloads/{job_id}/resume")
async def retomar(job_id: str):
    job = buscar_job(job_id)
    if not em_andamento(job_id):
        for f in job["files"]:
            if f["status"] not in ("done", "skipped"):
                f.update(status="queued", error=None)
        iniciar_job(job_id)
    return {"status": "running"}


@router.post("/api/downloads/{job_id}/cancel")
async def cancelar(job_id: str):
    buscar_job(job_id)
    if em_andamento(job_id):
        job_tasks[job_id].cancel()
    return {"status": "cancelling"}


@router.delete("/api/downloads/{job_id}")
async def remover(job_id: str):
    buscar_job(job_id)
    if em_andamento(job_id):
        raise HTTPException(status_code=409, detail="Cancele antes de remover")
    del jobs[job_id]
    job_tasks.pop(job_id, None)
    salvar_jobs()
    return {"status": "removed"}


@router.post("/api/open-folder")
async def abrir_pasta(req: FolderRequest):
    _, nome_canal = await tg.obter_entidade(req.chat_id)
    pasta = config.PASTA_BASE / nome_canal
    pasta.mkdir(parents=True, exist_ok=True)
    if sys.platform == "win32":
        os.startfile(pasta)
    else:
        subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(pasta)])
    return {"status": "ok"}
