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
TAKES = (os.environ.get('STUDIO_VOICE_DIR') or 'E:/ai-voice/work').replace('\\', '/').rstrip('/') + '/ep2-11labs'
STRICT = 0.75   # слова совпали: сходство текста и услышанного не ниже (координатор 27.11: мерило дубля это слова)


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


def flaws(path):
    """брак звука дубля: тишина внутри реплики дольше 0,8 с, обрыв в начале или в конце (громко у самого края),
    щелчок (скачок соседних отсчётов больше 0,6 шкалы)"""
    import numpy as np
    with wave.open(path) as w:
        sr, x = w.getframerate(), np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768
    out = []
    if len(x) < sr * 0.1:
        return ['дубль короче 0,1 с']
    n = int(sr * 0.02)
    rms = np.sqrt(np.convolve(x * x, np.ones(n) / n, mode='valid')[::n])
    top = rms.max() or 1e-9
    on = np.where(rms > 0.06 * top)[0]
    if len(on) >= 2:
        gaps = np.diff(on) * 0.02
        if gaps.max() > 0.8:
            out.append(f'тишина внутри {gaps.max():.1f} с')
    if rms[0] > 0.3 * top:
        out.append('обрыв в начале')
    if rms[-1] > 0.3 * top:
        out.append('обрыв в конце')
    jumps = int((np.abs(np.diff(x)) > 0.6).sum())
    if jumps:
        out.append(f'щелчок ({jumps})')
    return out


def main():
    a = sys.argv[1:]
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
    lines = [l for l in LINES if not only or l['id'] in only]
    paths = [f"{TAKES}/{l['id']}.wav" for l in lines]
    heard = hear([p for p in paths if os.path.exists(p)])
    bad, report = 0, []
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
        fl = flaws(p)
        words_bad = dur < 0.3 or (real and score < STRICT)
        report.append({'id': l['id'], 'voice': l['voice'], 'text': l['text'], 'heard': heard.get(p, ''), 'score': round(score, 2),
                       'seconds': round(dur, 2), 'flaws': fl, 'bad': bool(words_bad or fl)})
        if words_bad or fl:
            bad += 1
            print(f"CHECK {l['id']} ({l['voice']}, {dur:.2f}s, слова {score:.2f}{'; ' + ', '.join(fl) if fl else ''}): «{l['text']}» -> «{heard.get(p, '')}»", flush=True)
    print(f'{len(lines)} takes, {bad} to look at')
    if '--json' in a:
        json.dump(report, open(a[a.index('--json') + 1], 'w', encoding='utf-8'), indent=1, ensure_ascii=False)


if __name__ == '__main__':
    main()
