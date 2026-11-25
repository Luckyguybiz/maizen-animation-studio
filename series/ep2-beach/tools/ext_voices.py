"""The voices of the new lines of the beach (ids x..., ep2-beach/voice/lines.json) through make-voices-11labs.py's own
request and voices (imported as they are, the file is not changed). Only a real sound is written: an answer that is not
audio (the service's page «Access restricted» came back as text for some requests, 25.11) or shorter than 0.2 s is
taken as a failure of the network; the line is asked again after 60-120 s, at most 5 times (the coordinator's rule,
25.11), and a line that never passes is left without a take and listed at the end.

    python ext_voices.py [--only id,id] [--parts x01,x02]
"""
import importlib.util
import json
import os
import sys
import time
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('mv11', os.path.join(HERE, 'make-voices-11labs.py'))
mv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mv)

TRIES = 5
LEAST = 0.2


def is_audio(pcm):
    if not pcm:
        return False
    head = bytes(pcm[:200]).lstrip().lower()
    if head.startswith((b'<', b'{')) or b'<html' in head or b'doctype' in head:
        return False
    return len(pcm) / 88200 >= LEAST


def main():
    a = sys.argv[1:]
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
    parts = set(a[a.index('--parts') + 1].split(',')) if '--parts' in a else None
    lines = json.load(open(mv.LINES, encoding='utf-8'))
    todo = [l for l in lines if l['id'].startswith('x') and (not only or l['id'] in only) and (not parts or l['part'] in parts)
            and not os.path.exists(f"{mv.OUT}/{l['id']}.wav")]
    print(f'{len(todo)} new lines to speak', flush=True)
    left = []
    for k, l in enumerate(todo, 1):
        ok = False
        for n in range(TRIES):
            try:
                pcm = mv.tts(l['text'], mv.VOICES[l['voice']][0])
            except Exception as e:  # noqa: BLE001
                pcm, why = b'', str(e)[:80]
            else:
                why = 'not audio' if not is_audio(pcm) else ''
            if not why:
                with wave.open(f"{mv.OUT}/{l['id']}.wav", 'wb') as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes(pcm)
                print(f"{k}/{len(todo)} {l['id']} {l['voice']} {len(pcm) / 88200:.2f}s  {l['text']}", flush=True)
                ok = True
                break
            if n < TRIES - 1:
                wait = 60 + 15 * n
                print(f"{k}/{len(todo)} {l['id']}: {why}, again in {wait} s ({n + 1}/{TRIES})", flush=True)
                time.sleep(wait)
        if not ok:
            left.append(l['id'])
            print(f"{k}/{len(todo)} {l['id']}: no take after {TRIES} tries", flush=True)
    print('left without a voice:', ', '.join(left) if left else 'none', flush=True)


if __name__ == '__main__':
    main()
