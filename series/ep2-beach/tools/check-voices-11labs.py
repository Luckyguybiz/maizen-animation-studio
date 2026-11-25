"""Checks every ElevenLabs take of the second video: it is recognised back into text (ElevenLabs Scribe) and compared with
its line; it must not be silent or clipped. Prints the takes whose words differ.

    python check-voices-11labs.py
"""
import json
import os
import re
import urllib.request
import uuid
import wave
from difflib import SequenceMatcher

HERE = os.path.dirname(os.path.abspath(__file__))
LINES = json.load(open(os.path.join(os.path.dirname(HERE), 'voice', 'lines.json'), encoding='utf-8'))
TAKES = 'E:/ai-voice/work/ep2-11labs'


def words(s):
    return re.sub(r'[^a-z ]', ' ', s.lower()).split()


def stt(path):
    b = uuid.uuid4().hex
    body = (f'--{b}\r\nContent-Disposition: form-data; name="model_id"\r\n\r\nscribe_v1\r\n'
            f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="t.wav"\r\nContent-Type: audio/wav\r\n\r\n').encode()
    body += open(path, 'rb').read() + f'\r\n--{b}--\r\n'.encode()
    req = urllib.request.Request('https://api.elevenlabs.io/v1/speech-to-text', data=body,
                                 headers={'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': f'multipart/form-data; boundary={b}'})
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=90) as r:
                return json.load(r).get('text', '')
        except Exception:
            if k == 3:
                raise
            import time
            time.sleep(5)


bad = 0
for l in LINES:
    p = f"{TAKES}/{l['id']}.wav"
    with wave.open(p) as w:
        dur = w.getnframes() / w.getframerate()
    heard = stt(p)
    a, h = words(l['text']), words(heard)
    # sounds (zzz, hehe, grrr) are not words: only lines with real words are compared
    real = [x for x in a if not re.fullmatch(r'(z+|h[ae]+(h[ae]+)*|g?r+|a+h*|o+w*|w+h?o+a+|blub|sniff|hmm+|pfft|eep|hup|ta|da|hrrah|yeow?ch|ye+o+w+c+h)', x)]
    score = SequenceMatcher(None, ' '.join(a), ' '.join(h)).ratio() if real else 1.0
    if dur < 0.3 or (real and score < 0.6):
        bad += 1
        print(f"CHECK {l['id']} ({l['voice']}, {dur:.2f}s, {score:.2f}): «{l['text']}» -> «{heard}»", flush=True)
print(f'{len(LINES)} takes, {bad} to look at')
