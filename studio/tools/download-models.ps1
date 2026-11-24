# Maizen Animation Studio: download local AI models to D:\maizen-models.
# Safe to re-run: hf download skips files that are already complete.
# Run:  pwsh -File studio\tools\download-models.ps1   (optional: -Only qwen3-vl-8b,kimodo)
param([string[]]$Only)

$ErrorActionPreference = 'Continue'
$Root = 'D:\maizen-models'
$env:HF_HOME = Join-Path $Root '.hf-home'          # keep HF cache off the nearly full C: drive
$env:HF_HUB_DISABLE_TELEMETRY = '1'
New-Item -ItemType Directory -Force $Root, (Join-Path $Root 'logs') | Out-Null
$Log = Join-Path $Root 'logs\download.log'

# name, repo, local folder, include patterns (empty = whole repo)
$Models = @(
  @{ n='qwen3-vl-8b';      r='Qwen/Qwen3-VL-8B-Instruct-GGUF';        d='llm\qwen3-vl-8b';       i=@('Qwen3VL-8B-Instruct-Q4_K_M.gguf','mmproj-Qwen3VL-8B-Instruct-Q8_0.gguf','Qwen3VL-8B-Instruct-Q8_0.gguf','mmproj-Qwen3VL-8B-Instruct-F16.gguf') },
  @{ n='gepo-mcskin';      r='Lopleec/Gepo-MCSkin-Pixel-EDM';          d='skins\gepo-mcskin';     i=@() },
  @{ n='kimodo';           r='nvidia/Kimodo-SOMA-RP-v1.2';             d='motion\kimodo-soma-rp'; i=@() },
  @{ n='hy-motion';        r='tencent/HY-Motion-1.0';                  d='motion\hy-motion-1.0';  i=@() },
  @{ n='wan22-5b';         r='QuantStack/Wan2.2-TI2V-5B-GGUF';         d='video\wan2.2-ti2v-5b';  i=@('Wan2.2-TI2V-5B-Q8_0.gguf','VAE/*') },
  @{ n='wan22-textenc';    r='city96/umt5-xxl-encoder-gguf';           d='video\text_encoders';  i=@('umt5-xxl-encoder-Q5_K_M.gguf') },
  @{ n='qwen3.6-35b';      r='unsloth/Qwen3.6-35B-A3B-GGUF';           d='llm\qwen3.6-35b-a3b';   i=@('Qwen3.6-35B-A3B-UD-Q4_K_M.gguf','mmproj-F16.gguf') },
  @{ n='gpt-oss-120b';     r='ggml-org/gpt-oss-120b-GGUF';             d='llm\gpt-oss-120b';      i=@('gpt-oss-120b-MXFP4.gguf') },
  @{ n='qwen3.5-122b';     r='unsloth/Qwen3.5-122B-A10B-GGUF';         d='llm\qwen3.5-122b-a10b'; i=@('UD-Q3_K_XL/*','mmproj-F16.gguf') },
  @{ n='mistral-small-4';  r='unsloth/Mistral-Small-4-119B-2603-GGUF'; d='llm\mistral-small-4';   i=@('UD-Q3_K_XL/*','mmproj-F16.gguf') },
  @{ n='molmo2-8b';        r='allenai/Molmo2-8B';                      d='vision\molmo2-8b';      i=@() },
  # --- extras added 2026-11-24: voice, speech-to-text, music, sound effects, upscale ---
  @{ n='whisper-v3-turbo'; r='openai/whisper-large-v3-turbo';          d='audio\whisper-large-v3-turbo'; i=@() },
  @{ n='espeech-ru';       r='ESpeech/ESpeech-TTS-1_RL-V2';            d='voice\espeech-tts-ru';  i=@() },
  @{ n='qwen3-tts-tok';    r='Qwen/Qwen3-TTS-Tokenizer-12Hz';          d='voice\qwen3-tts-tokenizer'; i=@() },
  @{ n='qwen3-tts-base';   r='Qwen/Qwen3-TTS-12Hz-1.7B-Base';          d='voice\qwen3-tts-1.7b-base'; i=@() },
  @{ n='qwen3-tts-voice';  r='Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice';   d='voice\qwen3-tts-1.7b-customvoice'; i=@() },
  @{ n='real-esrgan';      r='Comfy-Org/Real-ESRGAN';                  d='upscale\real-esrgan';   i=@() },
  @{ n='ace-step-1.5';     r='ACE-Step/Ace-Step1.5';                   d='music\ace-step-1.5';    i=@() },
  @{ n='moss-sfx-v2';      r='OpenMOSS-Team/MOSS-SoundEffect-v2.0';    d='sfx\moss-soundeffect-v2'; i=@() },
  @{ n='voxcpm2';          r='openbmb/VoxCPM2';                        d='voice\voxcpm2';         i=@() },
  @{ n='fish-s2-pro';      r='fishaudio/s2-pro';                       d='voice\fish-s2-pro';     i=@() }
)
$Extras = 'wan22-textenc','whisper-v3-turbo','espeech-ru','qwen3-tts-tok','qwen3-tts-base','qwen3-tts-voice','real-esrgan','ace-step-1.5','moss-sfx-v2','voxcpm2','fish-s2-pro'
if ($Only -contains 'extras') { $Only = $Extras }

function Write-Log($m) { $line = "$(Get-Date -Format s)  $m"; $line | Tee-Object -FilePath $Log -Append }

foreach ($m in $Models) {
  if ($Only -and ($Only -notcontains $m.n)) { continue }
  $dir = Join-Path $Root $m.d
  New-Item -ItemType Directory -Force $dir | Out-Null
  Write-Log "START $($m.n)  $($m.r) -> $dir"
  $hfArgs = @('download', $m.r, '--local-dir', $dir)
  foreach ($p in $m.i) { $hfArgs += @('--include', $p) }
  for ($try = 1; $try -le 3; $try++) {
    & hf @hfArgs 2>&1 | Out-File -Append -FilePath (Join-Path $Root "logs\$($m.n).log")
    if ($LASTEXITCODE -eq 0) { break }
    Write-Log "RETRY $($m.n) (exit $LASTEXITCODE, try $try)"
    Start-Sleep -Seconds 20
  }
  if ($LASTEXITCODE -eq 0) { Write-Log "DONE  $($m.n)" } else { Write-Log "FAIL  $($m.n)" }
}
Write-Log 'ALL FINISHED'
