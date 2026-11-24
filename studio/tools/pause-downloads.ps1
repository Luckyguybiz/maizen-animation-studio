# Maizen Animation Studio: pause or resume the model downloads and environment installs of D:\maizen-models
# Processes are frozen, not killed. On resume, uv installs continue; hf downloads are restarted instead
# (a frozen hf download never recovers its connections: seen 2026-11-24), the download script retries them and
# skips every file that is already complete, so only the file that was in flight is fetched again.
#   pwsh -File studio\tools\pause-downloads.ps1 suspend            freeze now
#   pwsh -File studio\tools\pause-downloads.ps1 resume             continue
#   pwsh -File studio\tools\pause-downloads.ps1 suspend -Minutes 60   freeze, then continue by itself after 60 minutes
#   pwsh -File studio\tools\pause-downloads.ps1 status
param([Parameter(Position=0)][ValidateSet('suspend','resume','status')][string]$Action = 'status', [int]$Minutes = 0)

$StateFile = 'D:\maizen-models\logs\paused-pids.json'
Add-Type -Namespace Maizen -Name Nt -MemberDefinition @'
[DllImport("ntdll.dll")] public static extern int NtSuspendProcess(IntPtr h);
[DllImport("ntdll.dll")] public static extern int NtResumeProcess(IntPtr h);
'@

function Get-Mine {
  # hf downloads into D:\maizen-models, and uv installs started by install-runtimes.sh or for D:\maizen-models\runtimes
  $all = Get-CimInstance Win32_Process
  $byId = @{}; foreach ($p in $all) { $byId[[int]$p.ProcessId] = $p }
  function Test-Ancestor($p, $re) {
    for ($i = 0; $i -lt 8 -and $p; $i++) { if ($p.CommandLine -match $re) { return $true }; $p = $byId[[int]$p.ParentProcessId] }
    return $false
  }
  $all | Where-Object {
    ($_.Name -in 'hf.exe','python.exe' -and $_.CommandLine -match 'hf(\.exe)?"?\s+download' -and $_.CommandLine -match 'maizen-models') -or
    ($_.Name -eq 'uv.exe' -and (Test-Ancestor $_ 'install-runtimes\.sh|maizen-models'))
  }
}

if ($Action -eq 'status') {
  $saved = if (Test-Path $StateFile) { Get-Content $StateFile -Raw | ConvertFrom-Json } else { $null }
  "paused: " + $(if ($saved) { "yes, since $($saved.since), pids $($saved.pids -join ', ')" } else { 'no' })
  Get-Mine | Select-Object ProcessId, Name, @{n='cmd';e={$_.CommandLine.Substring(0,[math]::Min(110,$_.CommandLine.Length))}} | Format-Table -AutoSize | Out-String -Width 180
  exit 0
}

function Set-State($ids, [bool]$suspend) {
  foreach ($id in $ids) {
    try {
      $p = Get-Process -Id $id -ErrorAction Stop
      if (-not $suspend -and $p.ProcessName -in 'hf','python') { Stop-Process -Id $id -Force; "restarting $id $($p.ProcessName) (download script retries it)"; continue }
      $r = if ($suspend) { [Maizen.Nt]::NtSuspendProcess($p.Handle) } else { [Maizen.Nt]::NtResumeProcess($p.Handle) }
      "{0} {1} {2}: {3}" -f $(if ($suspend) {'suspended'} else {'resumed'}), $id, $p.ProcessName, $(if ($r -eq 0) {'ok'} else {"ntstatus $r"})
    } catch { "skip $id (gone)" }
  }
}

if ($Action -eq 'suspend') {
  if (Test-Path $StateFile) { 'already paused; run resume first'; exit 1 }
  $ids = @(Get-Mine | ForEach-Object { [int]$_.ProcessId })
  if (-not $ids.Count) { 'nothing to pause'; exit 0 }
  @{ since = (Get-Date -Format s); pids = $ids } | ConvertTo-Json | Set-Content $StateFile
  Set-State $ids $true
  if ($Minutes -gt 0) {
    "will resume by itself in $Minutes min"
    Start-Sleep -Seconds ($Minutes * 60)
    if (Test-Path $StateFile) { Set-State ((Get-Content $StateFile -Raw | ConvertFrom-Json).pids) $false; Remove-Item $StateFile -Force; 'resumed by timer' } else { 'already resumed earlier' }
  }
  exit 0
}

if ($Action -eq 'resume') {
  if (-not (Test-Path $StateFile)) { 'not paused'; exit 0 }
  Set-State ((Get-Content $StateFile -Raw | ConvertFrom-Json).pids) $false
  Remove-Item $StateFile -Force
}
