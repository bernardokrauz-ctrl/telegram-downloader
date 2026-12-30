@echo off
setlocal
cd /d "%~dp0"

set "PY="
py -3 --version >nul 2>nul && set "PY=py -3"
if not defined PY python --version >nul 2>nul && set "PY=python"
if defined PY goto venv

echo Python nao encontrado. Tentando instalar pelo winget...
winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
if errorlevel 1 goto sem_python
echo.
echo Python instalado. FECHE esta janela e execute instalar_windows.bat de novo.
pause
exit /b 0

:venv
if not exist ".venv\Scripts\python.exe" (
  echo Criando ambiente virtual...
  %PY% -m venv .venv
)
if not exist ".venv\Scripts\python.exe" goto erro

echo Instalando dependencias...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto erro

set "CFG=%USERPROFILE%\.config\baixar_telegram"
if not exist "%CFG%" mkdir "%CFG%"
if exist "%CFG%\.env" goto fim

echo.
echo Informe os dados da API do Telegram. Sao os mesmos que voce usa no Mac.
set "API_ID="
set "API_HASH="
set /p "API_ID=TG_API_ID: "
set /p "API_HASH=TG_API_HASH: "
if not defined API_ID goto sem_dados
if not defined API_HASH goto sem_dados
>"%CFG%\.env" echo TG_API_ID=%API_ID%
>>"%CFG%\.env" echo TG_API_HASH=%API_HASH%

:fim
echo.
echo Tudo pronto. Agora execute iniciar_windows.bat
pause
exit /b 0

:sem_python
echo Instale o Python 3.11 ou superior em https://www.python.org/downloads/
echo marcando "Add python.exe to PATH" e execute este arquivo de novo.
pause
exit /b 1

:sem_dados
echo Dados em branco. Execute este arquivo de novo.
pause
exit /b 1

:erro
echo Falha na instalacao. Veja a mensagem acima.
pause
exit /b 1
