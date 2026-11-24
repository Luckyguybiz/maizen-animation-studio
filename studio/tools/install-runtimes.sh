#!/usr/bin/env bash
# Maizen Animation Studio: Python environments for the local models (all on D:, nothing on C:).
# Safe to re-run. Run from Git Bash:
#   bash studio/tools/install-runtimes.sh                 everything
#   bash studio/tools/install-runtimes.sh comfyui tools   only these
# Names: hf comfyui kimodo hymotion acestep tools voice voxcpm skins
# Check afterwards: node studio/bin/ai.mjs doctor
R="D:/maizen-models/runtimes"
export UV_CACHE_DIR="D:/maizen-models/.uv-cache" UV_PYTHON_INSTALL_DIR="D:/maizen-models/.uv-python" UV_LINK_MODE=hardlink UV_HTTP_TIMEOUT=1800
CU124="https://download.pytorch.org/whl/cu124"   # torch 2.6: enough for Kimodo, Whisper, skins, TTS
CU130="https://download.pytorch.org/whl/cu130"   # torch 2.14: ComfyUI needs cu130 or newer (comfy-kitchen fails on 2.6)
LOG="D:/maizen-models/logs/install.log"
mkdir -p "$R" "D:/maizen-models/logs"
say() { echo "$(date +%FT%T)  $*" | tee -a "$LOG"; }
want() { [ $# -eq 0 ] && return 0; for x in "$@"; do [ "$x" = "$NAME" ] && return 0; done; return 1; }
venv() { [ -x "$1/.venv/Scripts/python.exe" ] || uv venv --python 3.11 "$1/.venv" >>"$LOG" 2>&1; }
pipi() { local d="$1"; shift; uv pip install --python "$d/.venv/Scripts/python.exe" "$@" >>"$LOG" 2>&1; }
check() { "$1/.venv/Scripts/python.exe" -c "import torch;print('torch',torch.__version__,'cuda',torch.cuda.is_available())" 2>&1 | tail -1; }
clone() { [ -d "$R/$1" ] || git clone --depth 1 "$2" "$R/$1" >>"$LOG" 2>&1; }

# own up-to-date Hugging Face downloader, used by download-models.ps1
NAME=hf; if want "$@"; then say "START hf"; mkdir -p "$R/hf-env" && venv "$R/hf-env" \
  && pipi "$R/hf-env" -U huggingface_hub hf_xet && say "DONE hf" || say "FAIL hf"; fi

NAME=comfyui; if want "$@"; then say "START comfyui"; clone ComfyUI https://github.com/comfyanonymous/ComfyUI.git \
  && { [ -d "$R/ComfyUI/custom_nodes/ComfyUI-GGUF" ] || git clone --depth 1 https://github.com/city96/ComfyUI-GGUF.git "$R/ComfyUI/custom_nodes/ComfyUI-GGUF" >>"$LOG" 2>&1; } \
  && venv "$R/ComfyUI" && pipi "$R/ComfyUI" torch torchvision torchaudio --index-url $CU130 \
  && pipi "$R/ComfyUI" -r "$R/ComfyUI/requirements.txt" -r "$R/ComfyUI/custom_nodes/ComfyUI-GGUF/requirements.txt" \
  && say "DONE comfyui $(check "$R/ComfyUI")" || say "FAIL comfyui"; fi

NAME=kimodo; if want "$@"; then say "START kimodo"; clone kimodo https://github.com/nv-tlabs/kimodo.git \
  && venv "$R/kimodo" && pipi "$R/kimodo" torch torchvision --index-url $CU124 \
  && (cd "$R/kimodo" && uv pip install --python .venv/Scripts/python.exe -e ".[soma]" >>"$LOG" 2>&1) \
  && say "DONE kimodo $(check "$R/kimodo")" || say "FAIL kimodo"; fi

# HY-Motion needs 24 GB VRAM (parked on this PC). Upstream pins conflict: diffusers 0.26.3 imports a function that
# huggingface_hub 0.30 no longer has, so diffusers is raised after the requirements.
NAME=hymotion; if want "$@"; then say "START hymotion"; clone HY-Motion-1.0 https://github.com/Tencent-Hunyuan/HY-Motion-1.0.git \
  && venv "$R/HY-Motion-1.0" && pipi "$R/HY-Motion-1.0" torch==2.5.1 torchvision==0.20.1 --index-url $CU124 \
  && pipi "$R/HY-Motion-1.0" -r "$R/HY-Motion-1.0/requirements.txt" --index-strategy unsafe-best-match --extra-index-url $CU124 \
  && pipi "$R/HY-Motion-1.0" "diffusers==0.32.2" \
  && say "DONE hymotion $(check "$R/HY-Motion-1.0")" || say "FAIL hymotion"; fi

NAME=acestep; if want "$@"; then say "START acestep"; clone ACE-Step-1.5 https://github.com/ace-step/ACE-Step-1.5.git \
  && (cd "$R/ACE-Step-1.5" && uv sync --python 3.11 >>"$LOG" 2>&1) \
  && say "DONE acestep $(check "$R/ACE-Step-1.5")" || say "FAIL acestep"; fi

# Whisper (word timing), Gepo skins, upscaling
NAME=tools; if want "$@"; then say "START tools"; mkdir -p "$R/tools-env" && venv "$R/tools-env" \
  && pipi "$R/tools-env" torch torchvision torchaudio --index-url $CU124 \
  && pipi "$R/tools-env" faster-whisper diffusers transformers accelerate safetensors soundfile pillow numpy spandrel opencv-python-headless pyyaml \
  && say "DONE tools $(check "$R/tools-env")" || say "FAIL tools"; fi

# ESpeech (Russian TTS on F5-TTS)
NAME=voice; if want "$@"; then say "START voice"; mkdir -p "$R/voice-env" && venv "$R/voice-env" \
  && pipi "$R/voice-env" torch torchaudio --index-url $CU124 && pipi "$R/voice-env" f5-tts soundfile ruaccent \
  && say "DONE voice $(check "$R/voice-env")" || say "FAIL voice"; fi

# VoxCPM2 in its own environment: together with f5-tts the resolver picked an old voxcpm that needs a C++ compiler
NAME=voxcpm; if want "$@"; then say "START voxcpm"; mkdir -p "$R/voxcpm-env" && venv "$R/voxcpm-env" \
  && pipi "$R/voxcpm-env" torch torchaudio --index-url $CU124 && pipi "$R/voxcpm-env" voxcpm soundfile \
  && say "DONE voxcpm $(check "$R/voxcpm-env")" || say "FAIL voxcpm"; fi

# Gepo MCSkin: versions pinned by the model (with newer diffusers/transformers the skins come out flatter)
NAME=skins; if want "$@"; then say "START skins"; mkdir -p "$R/skins-env" && venv "$R/skins-env" \
  && pipi "$R/skins-env" torch==2.6.0 torchvision==0.21.0 --index-url $CU124 \
  && pipi "$R/skins-env" "diffusers==0.39.0" "transformers==5.14.1" "accelerate==1.14.0" "safetensors==0.8.0" "numpy>=2.0,<3" "Pillow>=12.0,<14" "PyYAML>=6.0,<7" "tqdm>=4.67,<5" \
  && say "DONE skins $(check "$R/skins-env")" || say "FAIL skins"; fi

say "INSTALL FINISHED"
