#!/usr/bin/env bash
# Maizen Animation Studio: Python environments for the local models (all on D:, nothing on C:).
# Safe to re-run. Run from Git Bash:  bash studio/tools/install-runtimes.sh [kimodo hymotion acestep tools voice]
R="D:/maizen-models/runtimes"
export UV_CACHE_DIR="D:/maizen-models/.uv-cache" UV_PYTHON_INSTALL_DIR="D:/maizen-models/.uv-python" UV_LINK_MODE=hardlink UV_HTTP_TIMEOUT=900
export UV_PROJECT_ENVIRONMENT=""
TORCH_IDX="https://download.pytorch.org/whl/cu124"
LOG="D:/maizen-models/logs/install.log"
say() { echo "$(date +%FT%T)  $*" | tee -a "$LOG"; }
want() { [ $# -eq 0 ] && return 0; for x in "$@"; do [ "$x" = "$NAME" ] && return 0; done; return 1; }
venv() { [ -x "$1/.venv/Scripts/python.exe" ] || uv venv --python 3.11 "$1/.venv" >>"$LOG" 2>&1; }
check() { "$1/.venv/Scripts/python.exe" -c "import torch;print('torch',torch.__version__,'cuda',torch.cuda.is_available())" 2>&1 | tail -1; }

NAME=kimodo; if want "$@"; then say "START kimodo"; cd "$R/kimodo" && venv . \
  && uv pip install --python .venv/Scripts/python.exe torch torchvision --index-url $TORCH_IDX >>"$LOG" 2>&1 \
  && uv pip install --python .venv/Scripts/python.exe -e ".[soma]" >>"$LOG" 2>&1 \
  && say "DONE kimodo $(check .)" || say "FAIL kimodo"; fi

NAME=hymotion; if want "$@"; then say "START hymotion"; cd "$R/HY-Motion-1.0" && venv . \
  && uv pip install --python .venv/Scripts/python.exe torch==2.5.1 torchvision==0.20.1 --index-url $TORCH_IDX >>"$LOG" 2>&1 \
  && uv pip install --python .venv/Scripts/python.exe -r requirements.txt --index-strategy unsafe-best-match --extra-index-url $TORCH_IDX >>"$LOG" 2>&1 \
  && say "DONE hymotion $(check .)" || say "FAIL hymotion"; fi

NAME=acestep; if want "$@"; then say "START acestep"; cd "$R/ACE-Step-1.5" \
  && uv sync --python 3.11 >>"$LOG" 2>&1 \
  && say "DONE acestep $(check .)" || say "FAIL acestep"; fi

NAME=tools; if want "$@"; then say "START tools"; mkdir -p "$R/tools-env" && cd "$R/tools-env" && venv . \
  && uv pip install --python .venv/Scripts/python.exe torch torchvision torchaudio --index-url $TORCH_IDX >>"$LOG" 2>&1 \
  && uv pip install --python .venv/Scripts/python.exe faster-whisper diffusers transformers accelerate safetensors soundfile pillow numpy spandrel opencv-python-headless >>"$LOG" 2>&1 \
  && say "DONE tools $(check .)" || say "FAIL tools"; fi

NAME=voice; if want "$@"; then say "START voice"; mkdir -p "$R/voice-env" && cd "$R/voice-env" && venv . \
  && uv pip install --python .venv/Scripts/python.exe torch torchaudio --index-url $TORCH_IDX >>"$LOG" 2>&1 \
  && uv pip install --python .venv/Scripts/python.exe voxcpm f5-tts soundfile >>"$LOG" 2>&1 \
  && say "DONE voice $(check .)" || say "FAIL voice"; fi
say "INSTALL FINISHED"
