"""Время каждого слова в записи (Whisper large-v3 turbo на видеокарте). Для движения рта и субтитров.

    D:/maizen-models/runtimes/tools-env/.venv/Scripts/python.exe studio/tools/words.py take.wav [--lang en] [--json out.json]

Печатает JSON: {"text": "...", "words": [{"word": "Hello", "start": 0.12, "end": 0.48}, ...]}.
Запускать через очередь видеокарты: node studio/bin/gpu.mjs run --session ИМЯ --label "слова: take" --need-vram 2 -- <команда выше>
"""
import argparse
import json
import sys

MODEL = r"D:/maizen-models/audio/whisper-large-v3-turbo"

ap = argparse.ArgumentParser()
ap.add_argument("audio", nargs="+")
ap.add_argument("--lang", default=None, help="язык записи, например en или ru; без ключа определяется сам")
ap.add_argument("--json", default=None, help="куда записать результат (для одного файла)")
a = ap.parse_args()

import torch  # noqa: E402
from transformers import pipeline  # noqa: E402

dev = 0 if torch.cuda.is_available() else -1
asr = pipeline("automatic-speech-recognition", MODEL, device=dev, torch_dtype=torch.float16 if dev == 0 else torch.float32)
out = []
for path in a.audio:
    kw = {"language": a.lang} if a.lang else {}
    r = asr(path, return_timestamps="word", generate_kwargs=kw)
    words = [{"word": c["text"].strip(), "start": c["timestamp"][0], "end": c["timestamp"][1]} for c in r.get("chunks", [])]
    out.append({"file": path, "text": r["text"].strip(), "words": words})
res = out[0] if len(out) == 1 else out
text = json.dumps(res, ensure_ascii=False, indent=1)
if a.json:
    open(a.json, "w", encoding="utf-8").write(text)
sys.stdout.reconfigure(encoding="utf-8")
print(text)
