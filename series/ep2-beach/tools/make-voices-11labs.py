"""The voices of the second video through ElevenLabs (the owner, 24.11.2026: «голоса делай через elevenlabs»): every
line of ep2-beach/voice/lines.json spoken by a ready-made voice of the ElevenLabs library, one per hero (no clone of a
real person). The key is the environment's ELEVENLABS_API_KEY; it is never written anywhere.

Takes go to E:/ai-voice/work/ep2-11labs/<id>.wav (mono 44.1 kHz); ep2lib.py reads the takes from there.

    python make-voices-11labs.py [--only id,id] [--redo --reroll "почему заново"] [--approved "слова владельца"] [--jobs 8] [--backup NAME] [--dry]

Every take goes through the studio's gate (studio/tools/eleven_gate.py, the owner's budget rule of 25.11.2026): the
beach's animation approved (or the owner's words --approved), eleven_v4, one paid take a line (--redo of a line that
has a take is a second take: only with --reroll "reason"), the limits of studio/budget.json. A refusal stops the run.
"""
import json
import os
import sys
import time
import urllib.request
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), 'studio', 'tools'))
import eleven_gate  # noqa: E402
LINES = os.path.join(os.path.dirname(HERE), 'voice', 'lines.json')
OUT = 'E:/ai-voice/work/ep2-11labs'
MODEL = 'eleven_v4'   # the owner, 25.11.2026: every new take by Eleven v4
# library voices (characters and animation where there is one); their names in the ElevenLabs library
VOICES = {
    'jj': ('3awdZuMlVRRgxD1QCGlw', 'jmv: JJ voice of the account, chosen by the owner 24.11'),
    'mikey': ('2n1i1pBLjatExNxV7eeU', 'Mikey voice of the account, chosen by the owner 24.11'),
    'sister': ('cgSgspJ2msm6clMCkdW9', 'Jessica: playful, bright, warm young girl'),
    'host': ('fIGaHjfrR8KmMy0vGEVJ', 'Larry: high-energy announcer'),
    'boss': ('N2lVS1w4EtoT3dr4eOWO', 'Callum: husky trickster'),
}
SETTINGS = {'stability': 0.35, 'similarity_boost': 0.8, 'style': 0.45, 'use_speaker_boost': True}


GATE = None


def tts(text, voice, key, seed=None):
    """a take of the line `key` through the studio's gate; `seed`: another take of the same line (without it the service
    gives nearly the same take again, 27.11)"""
    body = {'text': text, 'model_id': MODEL, 'voice_settings': SETTINGS, **({'seed': seed} if seed is not None else {})}
    return GATE.call(send, f'/v1/text-to-speech/{voice}?output_format=pcm_44100', body, key=key)


def send(path, body):
    req = urllib.request.Request('https://api.elevenlabs.io' + path, data=json.dumps(body).encode(),
                                 headers={'xi-api-key': os.environ['ELEVENLABS_API_KEY'], 'Content-Type': 'application/json'})
    last, why = '', []
    for attempt in range(14):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                pcm, kind = r.read(), r.headers.get('Content-Type', '')
        except Exception as e:  # noqa: BLE001 (rate limits and network: wait and try again)
            last = f'{type(e).__name__}: {e}'
            why.append(last[:40])
            time.sleep(min(10, 1 + attempt))
            continue
        # the service may answer with a page instead of sound (25.11: «Access restricted», a page of HTML that was
        # written as a take of 0.02 s) or with a take of a few hundredths of a second: neither is a take; ask again,
        # and in the end fail without writing anything. The page is the VPN leaving through a region the service
        # closes (26.11: about half of new connections, not charged): a new request is a new connection, so it is asked
        # again at once, not after seconds of waiting (series/tools/voice-eleven.py, api)
        head = pcm[:200].lstrip().lower()
        if 'audio' not in kind and 'octet-stream' not in kind or head.startswith((b'<', b'{')):
            last = f'не звук ({kind or "без типа"}): {pcm[:120]!r}'
            why.append('страница «Access restricted» (выход VPN)' if b'restricted' in pcm.lower() or head.startswith(b'<') else 'не звук')
            continue
        if len(pcm) < 0.2 * 88200:
            last = f'дубль короче 0,2 с ({len(pcm) / 88200:.2f} с)'
            why.append('дубль короче 0,2 с')
            time.sleep(1)
            continue
        if why:
            print(f'  повторы: {", ".join(why)}', flush=True)
        return pcm
    raise RuntimeError(f'озвучка не дала дубль: {last}')


def main():
    """the lines in parallel (as many at once as the plan takes less two, --jobs N), every one through the gate; a take
    that replaces an older one keeps the older in OUT/_before-<--backup NAME, default v4> once; a refusal of the gate
    stops the run (exit 4), nothing ordered past it"""
    import shutil
    import threading
    from concurrent.futures import ThreadPoolExecutor
    a = sys.argv[1:]
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
    redo = '--redo' in a
    jobs = int(a[a.index('--jobs') + 1]) if '--jobs' in a else 8
    backup = f"{OUT}/_before-{a[a.index('--backup') + 1] if '--backup' in a else 'v4'}"
    if redo and '--reroll' not in a:
        sys.exit('--redo заказывает реплику второй раз: нужна причина --reroll "..." (ворота студии, правило владельца о бюджете)')
    global GATE
    GATE = eleven_gate.Gate('ep2-beach', 'make-voices-11labs', approved=a[a.index('--approved') + 1] if '--approved' in a else None,
                            reroll=a[a.index('--reroll') + 1] if '--reroll' in a else None)
    os.makedirs(OUT, exist_ok=True)
    lines = json.load(open(LINES, encoding='utf-8'))
    todo = [l for l in lines if (not only or l['id'] in only) and (redo or not os.path.exists(f"{OUT}/{l['id']}.wav"))]
    print(f'{len(todo)} of {len(lines)} lines to speak, {sum(len(l["text"]) for l in todo)} characters, {jobs} at once', flush=True)
    if '--dry' in a:
        return
    failed, stop, done, lock, t0 = [], [], [0], threading.Lock(), time.time()

    def one(k, l):
        if stop:
            return
        f = f"{OUT}/{l['id']}.wav"
        try:
            pcm = tts(l['text'], VOICES[l['voice']][0], l['id'])
        except eleven_gate.Refused as e:
            stop.append(str(e))
            return
        except RuntimeError as e:
            with lock:
                failed.append(l['id'])
            print(f"{k}/{len(todo)} {l['id']}: НЕТ ДУБЛЯ, файл не записан: {e}", flush=True)
            return
        old = None
        if os.path.exists(f):
            with wave.open(f) as w:
                old = w.getnframes() / w.getframerate()
            os.makedirs(backup, exist_ok=True)
            if not os.path.exists(f"{backup}/{l['id']}.wav"):
                shutil.copy2(f, f"{backup}/{l['id']}.wav")
        tmp = f + '.tmp'
        with wave.open(tmp, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(44100); w.writeframes(pcm)
        os.replace(tmp, f)
        with lock:
            done[0] += 1
        print(f"{done[0]}/{len(todo)} {l['id']} {l['voice']} {'' if old is None else f'{old:.2f} -> '}{len(pcm) / 88200:.2f}s  {l['text']}", flush=True)

    with ThreadPoolExecutor(jobs) as ex:
        list(ex.map(lambda kl: one(*kl), enumerate(todo, 1)))
    print(f'готово: {done[0]} из {len(todo)} за {time.time() - t0:.0f} с, символов {GATE.spent}; без дублей {len(failed)}'
          + (f': {",".join(failed)}' if failed else ''), flush=True)
    if stop:
        print(f'ворота не пустили заказ, дальше не заказывалось: {stop[0]}', flush=True)
        sys.exit(4)
    if failed:
        sys.exit(3)

if __name__ == '__main__':
    main()
