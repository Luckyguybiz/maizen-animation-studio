"""The voices of the second video through ElevenLabs (the owner, 24.11.2026: «голоса делай через elevenlabs»): every
line of ep2-beach/voice/lines.json spoken by a ready-made voice of the ElevenLabs library, one per hero (no clone of a
real person). The key is the environment's ELEVENLABS_API_KEY; it is never written anywhere.

Takes go to E:/ai-voice/work/ep2-11labs/<id>.wav (mono 44.1 kHz); ep2lib.py reads the takes from there.

    python make-voices-11labs.py [--only id,id] [--redo]
"""
import json
import os
import sys
import time
import urllib.request
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
LINES = os.path.join(os.path.dirname(HERE), 'voice', 'lines.json')
OUT = 'E:/ai-voice/work/ep2-11labs'
MODEL = 'eleven_multilingual_v2'
# library voices (characters and animation where there is one); their names in the ElevenLabs library
VOICES = {
    'jj': ('3awdZuMlVRRgxD1QCGlw', 'jmv: JJ voice of the account, chosen by the owner 24.11'),
    'mikey': ('2n1i1pBLjatExNxV7eeU', 'Mikey voice of the account, chosen by the owner 24.11'),
    'sister': ('cgSgspJ2msm6clMCkdW9', 'Jessica: playful, bright, warm young girl'),
    'host': ('fIGaHjfrR8KmMy0vGEVJ', 'Larry: high-energy announcer'),
    'boss': ('N2lVS1w4EtoT3dr4eOWO', 'Callum: husky trickster'),
}
SETTINGS = {'stability': 0.35, 'similarity_boost': 0.8, 'style': 0.45, 'use_speaker_boost': True}


def tts(text, voice):
    req = urllib.request.Request(
        f'https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_44100',
        data=json.dumps({'text': text, 'model_id': MODEL, 'voice_settings': SETTINGS}).encode(),
        headers={'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
    for attempt in range(6):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                pcm = r.read()
            # the service now and then answers with a take of a few hundredths of a second (25.11: «Mine! I've got
            # it!» came back 0.02 s twice, then whole): such a take is asked for again
            if len(pcm) >= 0.25 * 88200 or attempt == 5:
                return pcm
            time.sleep(2)
        except Exception as e:  # noqa: BLE001 (rate limits and network: wait and try again)
            if attempt == 3:
                raise
            time.sleep(3 + 4 * attempt)


def main():
    a = sys.argv[1:]
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
    redo = '--redo' in a
    os.makedirs(OUT, exist_ok=True)
    lines = json.load(open(LINES, encoding='utf-8'))
    todo = [l for l in lines if (not only or l['id'] in only) and (redo or not os.path.exists(f"{OUT}/{l['id']}.wav"))]
    print(f'{len(todo)} of {len(lines)} lines to speak')
    for k, l in enumerate(todo, 1):
        pcm = tts(l['text'], VOICES[l['voice']][0])
        with wave.open(f"{OUT}/{l['id']}.wav", 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes(pcm)
        print(f"{k}/{len(todo)} {l['id']} {l['voice']} {len(pcm) / 88200:.2f}s  {l['text']}", flush=True)


if __name__ == '__main__':
    main()
