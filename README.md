# Telegram Downloader Local

App web que roda só na sua máquina para baixar mídias de canais e grupos do seu Telegram.

## O que faz
- Lista conversas e mídias, com busca na legenda e páginas de 200 itens
- Baixa 2 arquivos por vez, retoma downloads interrompidos e respeita o limite do Telegram
- Guarda a fila e pula o que já foi baixado

## Tecnologias
Python, FastAPI, Telethon, SQLite e JavaScript puro.

## Como rodar
1. Crie suas credenciais em https://my.telegram.org
2. Copie `.env.example` para `~/.config/baixar_telegram/.env` e preencha
3. Windows: `instalar_windows.bat` e depois `iniciar_windows.bat`. macOS: `./iniciar_mac.command`

## Testes
    pip install pytest
    pytest

## Uso responsável
Baixe apenas conteúdo que você tem direito de salvar. O app usa sua conta pessoal.

## Sobre o desenvolvimento
Projeto criado com ajuda de IA (Gemini e Claude).

## O que aprendi
- **Segredos fora do código:** as credenciais ficam no `.env` e o login no `.session`. Nenhum dos dois vai para o Git.
- **Downloads confiáveis:** o arquivo baixa como `.part` e só ganha o nome final quando termina. Assim, um vídeo incompleto não se passa por pronto e dá para continuar de onde parou.
- **Limite de downloads simultâneos:** um semáforo deixa baixar 2 arquivos por vez, para não sobrecarregar a conexão nem o Telegram.
- **Dados de fora não são confiáveis:** nomes de canais são escritos por outras pessoas, por isso aparecem na tela com `textContent`, o que evita XSS.
- **Git na prática:** dividi o projeto em commits pequenos e corrigi o e-mail dos commits antes do primeiro push, quando ainda era seguro reescrever o histórico.
