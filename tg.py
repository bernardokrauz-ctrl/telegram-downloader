"""Cliente do Telegram e cache de conversas."""
from typing import Dict, Optional

from telethon import TelegramClient

from nomes import limpar_nome

client: Optional[TelegramClient] = None
dialogs_cache: Dict[int, dict] = {}


async def garantir_dialogos():
    if not dialogs_cache:
        dialogs = await client.get_dialogs()
        for d in dialogs:
            tipo = "CANAL" if d.is_channel else ("GRUPO" if d.is_group else "CHAT")
            dialogs_cache[d.id] = {"id": d.id, "name": d.name or f"Chat {d.id}", "type": tipo, "entity": d.entity}


async def obter_entidade(chat_id: int):
    await garantir_dialogos()
    if chat_id in dialogs_cache:
        return dialogs_cache[chat_id]["entity"], limpar_nome(dialogs_cache[chat_id]["name"], 80)
    return chat_id, f"chat_{chat_id}"
