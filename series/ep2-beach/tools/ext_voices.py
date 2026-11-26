"""The voices of the new lines of the beach (ids x..., ep2-beach/voice/lines.json) through make-voices-11labs.py's own
request and voices (imported as they are, the file is not changed). Only a real sound is written: an answer that is not
audio (the service's page «Access restricted» came back as text for some requests, 25.11) or shorter than 0.2 s is
taken as a failure of the network; the line is asked again after 60-120 s, at most 5 times (the coordinator's rule,
25.11), and a line that never passes is left without a take and listed at the end.

With --takes N every line gets N takes and keeps the cleanest by the purity of its tone (HNR, the measure of
series/tools/voice-reroll.py: rough, «robotic» takes measure 2-5 dB, clean ones 9-20), not longer than 1.3 times the
shortest of them. The manager, 25.11: «голос странный и роботизированный».

    python ext_voices.py [--only id,id] [--parts x01,x02] [--takes 3] [--redo]
    python ext_voices.py --measure [--below 7] [--all]  # the purity of every x take (--all: every line), the rough ones listed
"""
import importlib.util
import json
import os
import shutil
import sys
import time
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('mv11', os.path.join(HERE, 'make-voices-11labs.py'))
mv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mv)

TRIES = 5
LEAST = 0.2
BACKUP = f'{mv.OUT}/_before-retake'


def is_audio(pcm):
    if not pcm:
        return False
    head = bytes(pcm[:200]).lstrip().lower()
    if head.startswith((b'<', b'{')) or b'<html' in head or b'doctype' in head:
        return False
    return len(pcm) / 88200 >= LEAST


def hnr(x, sr=44100):
    """the median harmonics-to-noise ratio of the loud frames, dB (series/tools/voice-reroll.py); None when too short"""
    n, hop = 2048, 512
    if x is None or len(x) < n * 2:
        return None
    win = np.hanning(n)
    wa = np.correlate(win, win, 'full')[n - 1:]
    wa = wa / wa[0]
    frames = np.array([x[i:i + n] * win for i in range(0, len(x) - n, hop)])
    rms = np.sqrt((frames ** 2).mean(axis=1))
    loud = rms > 0.25 * rms.max()
    lo, hi = int(sr / 600), int(sr / 90)
    vals = []
    for fr in frames[loud]:
        ac = np.fft.irfft(np.abs(np.fft.rfft(fr, 2 * n)) ** 2)[:n]
        r = ac / (ac[0] + 1e-12) / (wa + 1e-12)
        p = r[lo:hi].max()
        if 0.3 < p < 0.999:
            vals.append(10 * np.log10(p / (1 - p)))
    return float(np.median(vals)) if len(vals) >= 5 else None


def pcm_hnr(pcm):
    return hnr(np.frombuffer(pcm, dtype=np.int16).astype(np.float64) / 32768)


def file_hnr(f):
    with wave.open(f) as w:
        return pcm_hnr(w.readframes(w.getnframes()))


def one_take(l):
    """one real take of a line, or None after TRIES failures"""
    for n in range(TRIES):
        try:
            pcm = mv.tts(l['text'], mv.VOICES[l['voice']][0], l['id'])
        except BaseException as e:  # noqa: BLE001 (make-voices-11labs.tts may raise or exit on a refusal)
            pcm, why = b'', str(e)[:80]
        else:
            why = 'not audio' if not is_audio(pcm) else ''
        if not why:
            return pcm
        if n < TRIES - 1:
            wait = 60 + 15 * n
            print(f"  {l['id']}: {why}, again in {wait} s ({n + 1}/{TRIES})", flush=True)
            time.sleep(wait)
    return None


def main():
    a = sys.argv[1:]
    lines = [l for l in json.load(open(mv.LINES, encoding='utf-8')) if l['id'].startswith('x') or '--all' in a]
    if '--measure' in a:
        below = float(a[a.index('--below') + 1]) if '--below' in a else 7.0
        rough = []
        for l in lines:
            f = f"{mv.OUT}/{l['id']}.wav"
            if os.path.exists(f):
                h = file_hnr(f)
                if h is None or h < below:
                    rough.append(l['id'])
                    print(f"{l['id']} {l['voice']:7s} {'-' if h is None else f'{h:5.1f}'} dB  {l['text']}")
        print(f'rough (below {below} dB): {len(rough)} of {len(lines)}')
        print(','.join(rough))
        return
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
    parts = set(a[a.index('--parts') + 1].split(',')) if '--parts' in a else None
    # every take through the studio's gate (make-voices-11labs.tts): a line with a take already is a second take
    mv.GATE = mv.eleven_gate.Gate('ep2-beach', 'ext_voices', approved=a[a.index('--approved') + 1] if '--approved' in a else None,
                                  reroll=a[a.index('--reroll') + 1] if '--reroll' in a else None)
    takes = int(a[a.index('--takes') + 1]) if '--takes' in a else 1
    redo = '--redo' in a
    todo = [l for l in lines if (not only or l['id'] in only) and (not parts or l['part'] in parts)
            and (redo or not os.path.exists(f"{mv.OUT}/{l['id']}.wav"))]
    print(f'{len(todo)} new lines to speak, {takes} take(s) each', flush=True)
    left = []
    os.makedirs(BACKUP, exist_ok=True)
    for k, l in enumerate(todo, 1):
        got = []
        for _ in range(takes):
            pcm = one_take(l)
            if pcm is not None:
                got.append((pcm_hnr(pcm) or 0.0, len(pcm), pcm))
        if not got:
            left.append(l['id'])
            print(f"{k}/{len(todo)} {l['id']}: no take after {TRIES} tries", flush=True)
            continue
        shortest = min(n for _, n, _ in got)
        h, n, pcm = max((g for g in got if g[1] <= 1.3 * shortest), key=lambda g: g[0])
        f = f"{mv.OUT}/{l['id']}.wav"
        if os.path.exists(f):
            shutil.copy2(f, f"{BACKUP}/{l['id']}.wav")
        with wave.open(f, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes(pcm)
        print(f"{k}/{len(todo)} {l['id']} {l['voice']} {n / 88200:.2f}s {h:.1f} dB (of {', '.join(f'{g[0]:.1f}' for g in got)})  {l['text']}", flush=True)
    print('left without a voice:', ', '.join(left) if left else 'none', flush=True)


if __name__ == '__main__':
    main()
