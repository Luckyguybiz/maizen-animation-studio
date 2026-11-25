"""Checks every ElevenLabs take of the second video: it is recognised back into text and compared with its line; it must
not be silent or clipped. Prints the takes whose words differ.

The recogniser is local (Qwen3-ASR, as voice-ep1.py hears its takes), not the service's speech-to-text: a check spends
no credits of the owner's account (the owner's budget rule of 25.11.2026, studio/tools/eleven_gate.py). It needs the
GPU, so it runs through the queue:

    node studio/bin/gpu.mjs run --session "Монтажёр" --label "проверка дублей пляжа" -- E:/ai-voice/.venv/Scripts/python.exe series/ep2-beach/tools/check-voices-11labs.py [--only id,id]
"""
import json
import os
import re
import sys
import wave
from difflib import SequenceMatcher

os.environ.setdefault('HF_HOME', r'E:\ai-voice\cache\hf')

HERE = os.path.dirname(os.path.abspath(__file__))
LINES = json.load(open(os.path.join(os.path.dirname(HERE), 'voice', 'lines.json'), encoding='utf-8'))
TAKES = 'E:/ai-voice/work/ep2-11labs'


def words(s):
    return re.sub(r'[^a-z ]', ' ', s.lower()).split()


def hear(paths):
    """the text the local recogniser hears in every take, in batches of 8"""
    import torch
    from qwen_asr import Qwen3ASRModel
    asr = Qwen3ASRModel.from_pretrained('Qwen/Qwen3-ASR-1.7B', dtype=torch.bfloat16, device_map='cuda:0', local_files_only=True)
    out = {}
    for i in range(0, len(paths), 8):
        batch = paths[i:i + 8]
        for p, r in zip(batch, asr.transcribe(audio=batch, language=['English'] * len(batch))):
            out[p] = getattr(r, 'text', str(r))
    return out


def main():
    a = sys.argv[1:]
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
    lines = [l for l in LINES if not only or l['id'] in only]
    paths = [f"{TAKES}/{l['id']}.wav" for l in lines]
    heard = hear([p for p in paths if os.path.exists(p)])
    bad = 0
    for l, p in zip(lines, paths):
        if not os.path.exists(p):
            bad += 1
            print(f"CHECK {l['id']} ({l['voice']}): нет дубля {p}", flush=True)
            continue
        with wave.open(p) as w:
            dur = w.getnframes() / w.getframerate()
        a_, h = words(l['text']), words(heard.get(p, ''))
        # sounds (zzz, hehe, grrr) are not words: only lines with real words are compared
        real = [x for x in a_ if not re.fullmatch(r'(z+|h[ae]+(h[ae]+)*|g?r+|a+h*|o+w*|w+h?o+a+|blub|sniff|hmm+|pfft|eep|hup|ta|da|hrrah|yeow?ch|ye+o+w+c+h)', x)]
        score = SequenceMatcher(None, ' '.join(a_), ' '.join(h)).ratio() if real else 1.0
        if dur < 0.3 or (real and score < 0.6):
            bad += 1
            print(f"CHECK {l['id']} ({l['voice']}, {dur:.2f}s, {score:.2f}): «{l['text']}» -> «{heard.get(p, '')}»", flush=True)
    print(f'{len(lines)} takes, {bad} to look at')


if __name__ == '__main__':
    main()
