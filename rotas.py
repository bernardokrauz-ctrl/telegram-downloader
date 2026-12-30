"""Rotas da API."""

from fastapi import APIRouter

import tg

router = APIRouter()


@router.get("/api/dialogs")
async def listar_dialogos(refresh: bool = False):
    if refresh:
        tg.dialogs_cache.clear()
    await tg.garantir_dialogos()
    return {"dialogs": [{"id": d["id"], "name": d["name"], "type": d["type"]} for d in tg.dialogs_cache.values()]}
