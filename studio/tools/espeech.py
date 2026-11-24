"""Русская озвучка моделью ESpeech-TTS (на F5-TTS): голос берётся из короткого образца.

    D:/maizen-models/runtimes/voice-env/.venv/Scripts/python.exe studio/tools/espeech.py \
        --ref E:/ai-voice/work/ref/jj.wav --ref-text "что сказано в образце" \
        --text "Привет, Майки! Смотри, что я нашёл!" --out D:/maizen-models/out/audio/line.wav [--speed 1.0] [--seed 7]

Образец: 3-12 секунд чистой речи одного голоса и точный текст того, что в нём сказано (на языке образца).
Клонировать можно только свои придуманные голоса студии, не голоса реальных людей.
Запускать через очередь видеокарты: node studio/bin/gpu.mjs run --session ИМЯ --label "ESpeech: ..." --stage voice --need-vram 3 -- <команда выше>
"""
import argparse
import os
import sys

os.environ.setdefault("HF_HOME", "D:/maizen-models/.hf-home")
MODEL = "D:/maizen-models/voice/espeech-tts-ru/espeech_tts_rlv2.pt"
VOCAB = "D:/maizen-models/voice/espeech-tts-ru/vocab.txt"
MODEL_CFG = dict(dim=1024, depth=22, heads=16, ff_mult=2, text_dim=512, conv_layers=4)

ap = argparse.ArgumentParser()
ap.add_argument("--ref", required=True)
ap.add_argument("--ref-text", required=True)
ap.add_argument("--text", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--speed", type=float, default=1.0)
ap.add_argument("--seed", type=int, default=7)
ap.add_argument("--steps", type=int, default=32)
ap.add_argument("--no-accent", action="store_true", help="не расставлять ударения (ruaccent)")
a = ap.parse_args()

import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from f5_tts.infer.utils_infer import infer_process, load_model, load_vocoder, preprocess_ref_audio_text  # noqa: E402
from f5_tts.model import DiT  # noqa: E402

text, ref_text = a.text, a.ref_text
if not a.no_accent:
    try:
        from ruaccent import RUAccent

        acc = RUAccent()
        acc.load(omograph_model_size="turbo3.1", use_dictionary=True, tiny_mode=False)
        text = acc.process_all(text)
        if any("а" <= c.lower() <= "я" for c in ref_text):
            ref_text = acc.process_all(ref_text)
    except Exception as e:  # noqa: BLE001
        print(f"ударения не расставлены ({type(e).__name__}: {e}); продолжаю без них", file=sys.stderr)

torch.manual_seed(a.seed)
model = load_model(DiT, MODEL_CFG, MODEL, vocab_file=VOCAB)
vocoder = load_vocoder()
ref_audio, ref_text = preprocess_ref_audio_text(a.ref, ref_text)
wave, sr, _ = infer_process(ref_audio, ref_text, text, model, vocoder, cross_fade_duration=0.15, nfe_step=a.steps, speed=a.speed)
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
sf.write(a.out, wave, sr)
print(f"{a.out}  {len(wave) / sr:.2f} с, {sr} Гц")
