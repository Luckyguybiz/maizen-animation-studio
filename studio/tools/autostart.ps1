# Автозапуск студии после перезагрузки (цель ночи 26.11.2026: работа не встаёт). Задача планировщика Windows
# «Maizen Studio» через минуту после входа пользователя запускает node studio/bin/open.mjs --no-window: сервер студии,
# сайт проверки (ворота), сторож моделей и проброс сайта наружу, если он включён (data/tunnel.json). Без окна консоли:
# node идёт через conhost --headless (владелец, 26.11.2026: чёрные окна на экране мешают).
#
#   powershell -NoProfile -ExecutionPolicy Bypass -File studio/tools/autostart.ps1 -Status
#   powershell -NoProfile -ExecutionPolicy Bypass -File studio/tools/autostart.ps1 -Install     (поставить; это системная настройка: только с согласия владельца)
#   powershell -NoProfile -ExecutionPolicy Bypass -File studio/tools/autostart.ps1 -Remove      (снять)
#
# Очередь видеокарты после перезагрузки сама не продолжается: билеты принадлежали процессам сессий, и они тоже
# закрылись; сессии ставят свои задачи заново.
param([switch]$Install, [switch]$Remove, [switch]$Status)
$ErrorActionPreference = 'Stop'
$name = 'Maizen Studio'
$studio = Split-Path -Parent $PSScriptRoot
$project = Split-Path -Parent $studio
$open = Join-Path $studio 'bin\open.mjs'

function Show-State {
  $t = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
  if (-not $t) { Write-Output "автозапуска нет (задача «${name}» не поставлена)"; return }
  $i = Get-ScheduledTaskInfo -TaskName $name
  Write-Output "автозапуск есть: «${name}», при входе $($t.Triggers[0].UserId), $($t.Actions[0].Execute) $($t.Actions[0].Arguments)"
  Write-Output "  последний запуск: $($i.LastRunTime), итог $($i.LastTaskResult)"
}

if ($Install) {
  $node = (Get-Command node).Source
  $conhost = Join-Path $env:SystemRoot 'System32\conhost.exe'
  $action = New-ScheduledTaskAction -Execute $conhost -Argument "--headless `"$node`" `"$open`" --no-window" -WorkingDirectory $project
  $trigger = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
  $trigger.Delay = 'PT1M'   # минута после входа: сеть и диски успевают подняться
  $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
  Register-ScheduledTask -TaskName $name -Action $action -Trigger $trigger -Settings $settings -Description 'Maizen Animation Studio: сервер, сайт проверки и сторож после входа (studio/tools/autostart.ps1)' -Force | Out-Null
  Show-State
} elseif ($Remove) {
  if (Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue) { Unregister-ScheduledTask -TaskName $name -Confirm:$false; Write-Output "автозапуск снят" } else { Write-Output "автозапуска и не было" }
} else {
  Show-State
}
