"""Nomes de arquivo seguros para Windows e macOS."""
import os
import re
from typing import Optional

from telethon.tl.types import DocumentAttributeFilename

NOMES_RESERVADOS = {"CON", "PRN", "AUX", "NUL"} | {f"{p}{i}" for p in ("COM", "LPT") for i in range(1, 10)}


def limpar_nome(texto: str, limite: int = 100) -> str:
    texto = " ".join((texto or "").splitlines())
    texto = re.sub(r'[\\/*?:"<>|\x00-\x1f]', "-", texto)
    texto = re.sub(r"\s+", " ", texto).strip(" .")
    texto = texto[:limite].strip(" .") or "sem_nome"
    if texto.split(".")[0].strip().upper() in NOMES_RESERVADOS:
        texto = f"_{texto}"
    return texto


def limpar_nome_arquivo(nome: str) -> str:
    """Limpa o nome sem cortar a extensao quando ele for longo."""
    base, ext = os.path.splitext(nome)
    if len(ext) > 12:
        base, ext = nome, ""
    return limpar_nome(base) + re.sub(r'[^.\w-]', "", ext)


def obter_extensao(msg) -> str:
    if msg.file and msg.file.ext:
        return msg.file.ext
    if msg.document:
        for attr in msg.document.attributes:
            if isinstance(attr, DocumentAttributeFilename):
                _, ext = os.path.splitext(attr.file_name)
                if ext:
                    return ext
    return ""


def nome_arquivo(msg) -> str:
    ext = obter_extensao(msg)
    if msg.text and msg.text.strip():
        nome_legenda = limpar_nome(msg.text)
        if nome_legenda != "sem_nome":
            if ext and not nome_legenda.lower().endswith(ext.lower()):
                return f"{nome_legenda}{ext}"
            return nome_legenda
    if msg.file and msg.file.name:
        return limpar_nome_arquivo(msg.file.name)
    if msg.document:
        for attr in msg.document.attributes:
            if isinstance(attr, DocumentAttributeFilename):
                return limpar_nome_arquivo(attr.file_name)
    return f"mensagem_{msg.id}{ext}"


def tipo_midia(msg) -> str:
    if msg.photo:
        return "photo"
    if msg.video:
        return "video"
    return "file"


def formatar_duracao(segundos: Optional[float]) -> Optional[str]:
    if not segundos:
        return None
    total = int(segundos)
    h, resto = divmod(total, 3600)
    m, s = divmod(resto, 60)
    return f"{h:d}:{m:02d}:{s:02d}" if h > 0 else f"{m:d}:{s:02d}"


def tem_miniatura(msg) -> bool:
    return bool(msg.photo or (msg.document and getattr(msg.document, "thumbs", None)))
