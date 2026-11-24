' Maizen Animation Studio: start without a console window.
' Starts the studio server if port 4747 is silent, then opens the Edge app window (bin\open.mjs does the work).
Option Explicit
Dim fso, sh, dir, node
Set fso = CreateObject("Scripting.FileSystemObject")
Set sh = CreateObject("WScript.Shell")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
sh.CurrentDirectory = dir
node = sh.ExpandEnvironmentStrings("%ProgramFiles%") & "\nodejs\node.exe"
If Not fso.FileExists(node) Then node = "node"
sh.Run """" & node & """ """ & dir & "\bin\open.mjs""", 0, False
