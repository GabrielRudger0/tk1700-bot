@echo off
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" goto temvenv

echo Primeira vez: criando o ambiente e instalando as dependencias...
where py >nul 2>nul
if %errorlevel%==0 (py -3 -m venv .venv) else (python -m venv .venv)
if not exist ".venv\Scripts\python.exe" goto semython
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto erropip

:temvenv
if not exist ".env" goto semenv
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
".venv\Scripts\python.exe" bot.py
goto fim

:semython
echo.
echo ERRO: Python nao encontrado.
echo Instale o Python 3.11 ou mais novo em python.org e marque a opcao Add python.exe to PATH.
goto fim

:erropip
echo.
echo ERRO: nao consegui instalar as dependencias. Veja a mensagem acima.
goto fim

:semenv
echo.
echo ERRO: falta o arquivo .env nesta pasta.
echo Copie o .env.example para .env e preencha DISCORD_TOKEN e GUILD_ID.
goto fim

:fim
echo.
echo O bot parou. O registro esta em bot.log nesta pasta.
pause
