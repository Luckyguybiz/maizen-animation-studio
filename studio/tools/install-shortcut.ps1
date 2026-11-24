# Creates "Maizen Animation Studio.lnk" on the user's desktop (the real one, even if it is on OneDrive).
# Target: wscript.exe start.vbs (no console window); icon: studio\icon.ico; working dir: studio.
#   powershell -NoProfile -ExecutionPolicy Bypass -File studio\tools\install-shortcut.ps1
$ErrorActionPreference = 'Stop'
$studio = Split-Path -Parent $PSScriptRoot
$desktop = [Environment]::GetFolderPath('Desktop')
$lnk = Join-Path $desktop 'Maizen Animation Studio.lnk'
$sh = New-Object -ComObject WScript.Shell
$s = $sh.CreateShortcut($lnk)
$s.TargetPath = Join-Path $env:WINDIR 'System32\wscript.exe'
$s.Arguments = '"' + (Join-Path $studio 'start.vbs') + '"'
$s.WorkingDirectory = $studio
$s.IconLocation = (Join-Path $studio 'icon.ico') + ',0'
$s.Description = 'Maizen Animation Studio: live view of the episode work'
$s.WindowStyle = 1
$s.Save()
Write-Output "shortcut: $lnk"
