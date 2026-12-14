@echo off
rem Para o bot que roda em segundo plano (so o desta pasta).
powershell -NoProfile -Command "$p = (Get-Location).Path; $alvos = Get-CimInstance Win32_Process | Where-Object { $_.Name -match '^pythonw?\.exe$' -and $_.CommandLine -like '*bot.py*' -and $_.CommandLine -like ('*' + $p + '*') }; if ($alvos) { $alvos | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }; Write-Host 'Bot parado.' } else { Write-Host 'O bot nao estava rodando em segundo plano.' }"
pause
