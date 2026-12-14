' Liga o bot escondido (sem janela). O registro fica em bot.log.
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
pasta = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = pasta
py = pasta & "\.venv\Scripts\pythonw.exe"
If Not fso.FileExists(py) Then
  MsgBox "Ambiente nao encontrado. Rode o iniciar.bat uma vez para preparar tudo.", 48, "Bot TK1700"
  WScript.Quit 1
End If
If Not fso.FileExists(pasta & "\.env") Then
  MsgBox "Falta o arquivo .env nesta pasta.", 48, "Bot TK1700"
  WScript.Quit 1
End If
sh.Run """" & py & """ """ & pasta & "\bot.py""", 0, False
