@echo off
cd /d "%~dp0"
rem Cria um atalho na pasta Inicializar do Windows para o bot abrir sozinho quando voce entrar.
powershell -NoProfile -Command "$s=(New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup')+'\Bot TK1700.lnk'); $s.TargetPath='wscript.exe'; $s.Arguments='\"%~dp0iniciar_segundo_plano.vbs\"'; $s.WorkingDirectory='%~dp0'; $s.Save()"
echo Pronto: o bot vai abrir sozinho (sem janela) toda vez que voce entrar no Windows.
echo Para desfazer, apague o atalho "Bot TK1700" em: shell:startup (Win+R).
pause
