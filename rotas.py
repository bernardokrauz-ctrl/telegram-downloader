"""Rotas da API."""
from typing import Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse

import config
import tg
from nomes import formatar_duracao, nome_arquivo, tem_miniatura, tipo_midia

router = APIRouter()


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
