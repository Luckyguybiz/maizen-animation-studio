# Maizen Animation Studio: download local AI models to D:\maizen-models.
# Safe to re-run: files that are already complete are skipped.
#   pwsh -File studio\tools\download-models.ps1                      everything, in the order below
#   pwsh -File studio\tools\download-models.ps1 -Only qwen3.6-35b,moss-sfx-v2
# A watchdog restarts a download that stops moving: over the VPN the Hugging Face transfer hangs every 20-40 minutes
# and never recovers by itself (seen 2026-11-24). Log: D:\maizen-models\logs\download.log
param([string[]]$Only, [int]$StallSeconds = 150, [int]$MaxTries = 40)

$ErrorActionPreference = 'Continue'
$Root = 'D:\maizen-models'
$env:HF_HOME = Join-Path $Root '.hf-home'          # keep HF cache off the nearly full C: drive
$env:HF_HUB_DISABLE_TELEMETRY = '1'
$env:HF_XET_CHUNK_CACHE_SIZE_BYTES = '150000000000' # keep downloaded chunks on D: so a restarted download does not start from zero
New-Item -ItemType Directory -Force $Root, (Join-Path $Root 'logs') | Out-Null
$Log = Join-Path $Root 'logs\download.log'
# own up-to-date downloader (huggingface_hub + hf_xet in D:\maizen-models\runtimes\hf-env); falls back to the system hf
$Hf = Join-Path $Root 'runtimes\hf-env\.venv\Scripts\hf.exe'
if (-not (Test-Path $Hf)) { $Hf = (Get-Command hf -ErrorAction Stop).Source }
$Py = Join-Path $Root 'runtimes\hf-env\.venv\Scripts\python.exe'
$Fetch = Join-Path $PSScriptRoot 'fetch_hf.py'
$env:PYTHONIOENCODING = 'utf-8'

# name, repo, local folder, include patterns (empty = whole repo). Order = priority.
$Models = @(
  @{ n='qwen3-vl-8b';      r='Qwen/Qwen3-VL-8B-Instruct-GGUF';        d='llm\qwen3-vl-8b';       i=@('Qwen3VL-8B-Instruct-Q4_K_M.gguf','mmproj-Qwen3VL-8B-Instruct-Q8_0.gguf','Qwen3VL-8B-Instruct-Q8_0.gguf','mmproj-Qwen3VL-8B-Instruct-F16.gguf') },
  @{ n='gepo-mcskin';      r='Lopleec/Gepo-MCSkin-Pixel-EDM';          d='skins\gepo-mcskin';     i=@() },
  @{ n='kimodo';           r='nvidia/Kimodo-SOMA-RP-v1.2';             d='motion\kimodo-soma-rp'; i=@() },
  @{ n='whisper-v3-turbo'; r='openai/whisper-large-v3-turbo';          d='audio\whisper-large-v3-turbo'; i=@() },
  @{ n='wan22-textenc';    r='city96/umt5-xxl-encoder-gguf';           d='video\text_encoders';   i=@('umt5-xxl-encoder-Q5_K_M.gguf') },
  @{ n='wan22-5b';         r='QuantStack/Wan2.2-TI2V-5B-GGUF';         d='video\wan2.2-ti2v-5b';  i=@('Wan2.2-TI2V-5B-Q8_0.gguf','VAE/*') },
  @{ n='qwen3.6-35b';      r='unsloth/Qwen3.6-35B-A3B-GGUF';           d='llm\qwen3.6-35b-a3b';   i=@('Qwen3.6-35B-A3B-UD-Q4_K_M.gguf','mmproj-F16.gguf') },
  @{ n='real-esrgan';      r='Comfy-Org/Real-ESRGAN';                  d='upscale\real-esrgan';   i=@() },
  @{ n='espeech-ru';       r='ESpeech/ESpeech-TTS-1_RL-V2';            d='voice\espeech-tts-ru';  i=@() },
  @{ n='moss-sfx-v2';      r='OpenMOSS-Team/MOSS-SoundEffect-v2.0';    d='sfx\moss-soundeffect-v2'; i=@() },
  @{ n='gpt-oss-120b';     r='ggml-org/gpt-oss-120b-GGUF';             d='llm\gpt-oss-120b';      i=@('gpt-oss-120b-MXFP4.gguf') },
  @{ n='qwen3.5-122b';     r='unsloth/Qwen3.5-122B-A10B-GGUF';         d='llm\qwen3.5-122b-a10b'; i=@('UD-Q3_K_XL/*','mmproj-F16.gguf') },
  @{ n='mistral-small-4';  r='unsloth/Mistral-Small-4-119B-2603-GGUF'; d='llm\mistral-small-4';   i=@('UD-Q3_K_XL/*','mmproj-F16.gguf') },
  @{ n='voxcpm2';          r='openbmb/VoxCPM2';                        d='voice\voxcpm2';         i=@() },
  @{ n='fish-s2-pro';      r='fishaudio/s2-pro';                       d='voice\fish-s2-pro';     i=@() },
  @{ n='molmo2-8b';        r='allenai/Molmo2-8B';                      d='vision\molmo2-8b';      i=@() }
)
# Not downloaded here on purpose (the voice session already keeps them in E:\ai-voice\cache\hf):
#   ACE-Step/Ace-Step1.5, Qwen/Qwen3-TTS-12Hz-1.7B-Base, Qwen3-TTS VoiceDesign, Qwen3-ASR, Qwen3-ForcedAligner.
# HY-Motion (needs 24 GB VRAM) is already on disk and is not fetched again.

function Write-Log($m) { $line = "$(Get-Date -Format s)  $m"; $line | Tee-Object -FilePath $Log -Append }

function Get-TreeIds([int]$rootId) {
  $all = Get-CimInstance Win32_Process -Property ProcessId, ParentProcessId
  $ids = [System.Collections.Generic.List[int]]::new(); $ids.Add($rootId)
  for ($i = 0; $i -lt $ids.Count; $i++) { foreach ($c in $all) { if ($c.ParentProcessId -eq $ids[$i] -and -not $ids.Contains([int]$c.ProcessId)) { $ids.Add([int]$c.ProcessId) } } }
  return $ids
}
function Get-TreeIo($ids) {
  $sum = [uint64]0
  foreach ($p in (Get-CimInstance Win32_Process -Property ProcessId, ReadTransferCount, WriteTransferCount, OtherTransferCount)) {
    if ($ids -contains [int]$p.ProcessId) { $sum += [uint64]$p.ReadTransferCount + [uint64]$p.WriteTransferCount + [uint64]$p.OtherTransferCount }
  }
  return $sum
}

# one attempt: returns the exit code, or 'stall' when the transfer stopped moving and was killed.
# Downloader: studio\tools\fetch_hf.py (16 connections, 16 MB pieces, resumes after any break). The stock `hf download`
# hangs over the VPN and restarts a big file from zero, so it is only the fallback when the hf-env python is missing.
function Invoke-Download($m, $dir) {
  $out = Join-Path $Root "logs\$($m.n).log"
  if (Test-Path $Py) {
    $exe = $Py
    $hfArgs = @("`"$Fetch`"", $m.r, '--local-dir', $dir)
  } else {
    $exe = $Hf
    $hfArgs = @('download', $m.r, '--local-dir', $dir)
  }
  foreach ($p in $m.i) { $hfArgs += @('--include', "`"$p`"") }
  $proc = Start-Process -FilePath $exe -ArgumentList $hfArgs -NoNewWindow -PassThru -RedirectStandardOutput $out -RedirectStandardError "$out.err"
  $last = [uint64]0; $moved = Get-Date
  while (-not $proc.HasExited) {
    Start-Sleep -Seconds 20
    $ids = Get-TreeIds $proc.Id
    $io = Get-TreeIo $ids
    if ($io -ne $last) { $last = $io; $moved = Get-Date }
    elseif (((Get-Date) - $moved).TotalSeconds -gt $StallSeconds) {
      foreach ($id in ($ids | Sort-Object -Descending)) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
      return 'stall'
    }
  }
  $proc.WaitForExit()
  return $proc.ExitCode
}

foreach ($m in $Models) {
  if ($Only -and ($Only -notcontains $m.n)) { continue }
  $dir = Join-Path $Root $m.d
  New-Item -ItemType Directory -Force $dir | Out-Null
  Write-Log "START $($m.n)  $($m.r) -> $dir"
  $ok = $false
  for ($try = 1; $try -le $MaxTries; $try++) {
    $r = Invoke-Download $m $dir
    if ($r -eq 0) { $ok = $true; break }
    Write-Log "RETRY $($m.n) ($(if ($r -eq 'stall') { "no data for $StallSeconds s, restarted" } else { "exit $r" }), try $try)"
    Start-Sleep -Seconds 5
  }
  if ($ok) {
    # leftovers of restarted attempts (half-written copies) are not needed once the model is complete
    Get-ChildItem (Join-Path $dir '.cache\huggingface\download') -Filter *.incomplete -Force -ErrorAction SilentlyContinue | Remove-Item -Force -ErrorAction SilentlyContinue
    Write-Log "DONE  $($m.n)"
  } else { Write-Log "FAIL  $($m.n)" }
}
Write-Log 'ALL FINISHED'
