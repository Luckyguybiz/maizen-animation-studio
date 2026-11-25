"""The voices of episode 1 by ElevenLabs (the owner's choice of 24.11.2026: «голоса делай через elevenlabs»), in the
voices of the owner's own ElevenLabs account the owner picked by ear; the villagers keep the game's own sounds.

    python series/tools/voice-eleven.py [--only jj,mikey,villager] [--limit N] [--jobs 4] [--approved "слова владельца"]
                                        [--reroll "почему второй дубль"]

Reads series/episode1/voice/wanted.json (stagekit.mjs, the keys made with VOICE_MODEL.model = eleven_multilingual_v2),
writes E:/ai-voice/work/ep1/takes/<key>.wav and series/episode1/voice/takes.json {key: {file, seconds, alignment}}:
the alignment is the service's own time of every character (text-to-speech with timestamps), so the mouth follows
the words. The key comes from the environment (ELEVENLABS_API_KEY), never written anywhere.

The owner's rules: the speed is 1.0 in every request (C2: the voice is never sped up; a voice's saved speed is
replaced by 1.0). Every take is ordered through the studio's gate (studio/tools/eleven_gate.py, the owner's budget rule
of 25.11.2026: eleven_v4 only, the film's animation approved, one paid take a line, the limits of studio/budget.json);
a refusal stops the run with its reason. One take a line: a slow take (a line from 15 letters under 11 letters a
second) is ordered again with another seed, up to three times, only with --reroll "reason", and then the fastest of
the takes that are not a babble stays.
The other tools that order takes (voice-reroll.py, episode1/voice/order-v4-isolated.py) order through tts() here.
"""
import base64
import json
import os
import random
import re
import subprocess
import sys
import threading
import time
import urllib.request
import wave
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SERIES = os.path.dirname(HERE)
VOICE = os.path.join(SERIES, 'episode1', 'voice')
# the folder of the voice takes: E:/ai-voice/work on the Windows PC; on another machine the folder copied there, named by
# STUDIO_VOICE_DIR (the variable the studio reads too: studio/lib/common.mjs, VOICE_WORK)
VOICE_ROOT = (os.environ.get('STUDIO_VOICE_DIR') or 'E:/ai-voice/work').replace('\\', '/').rstrip('/')
TAKES = f'{VOICE_ROOT}/ep1/takes'
SND = os.path.join(SERIES, 'sounds').replace('\\', '/')
# the owner, 25.11.2026: every new take by Eleven v4 (v2 is the old model; it spent the most credits and sounds flatter).
# Keys in wanted.json still say eleven_multilingual_v2 (stagekit.mjs VOICE_MODEL): that is a cache label of the line, not
# the model a new take is ordered with, so the takes already in the film keep their keys
MODEL = 'eleven_v4'
RATE = 44100
# the owner's picks of 24.11.2026 (series/episode1/voice/eleven-samples): JJ «jmv», Mikey «Mikey»
VOICES = {
    'jj': '3awdZuMlVRRgxD1QCGlw',
    'mikey': '2n1i1pBLjatExNxV7eeU',
    'sister': None,   # her Qwen takes stay (the owner's pick of 24.11.2026: «sister_current_qwen»)
}


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


# the studio's gate of every ElevenLabs order (studio/tools/eleven_gate.py): open_gate() once a run, then every take
# through tts(); eleven_gate.Refused is a refusal (the run stops, nothing is ordered past it)
sys.path.insert(0, os.path.join(os.path.dirname(SERIES), 'studio', 'tools'))
import eleven_gate  # noqa: E402

Refused = eleven_gate.Refused
GATE = None


def open_gate(film, tool, approved=None, reroll=None):
    global GATE
    GATE = eleven_gate.Gate(film, tool, approved=approved, reroll=reroll)
    return GATE


def tts(voice_id, body, key, reroll=None):
    """a take of the line `key` through the gate; `reroll`: why another take of a line already paid for is ordered (a
    second take by a tool's own rule; the run's own --reroll covers every take of the run). One gate a run: the first
    and the second takes count together against the letters of the run"""
    if GATE is None:
        raise RuntimeError('ворота ElevenLabs не открыты: open_gate(film, tool) до заказа')
    return GATE.call(api, f'/v1/text-to-speech/{voice_id}/with-timestamps?output_format=pcm_{RATE}', body, key=key, reroll=reroll)


def api(path, body=None, tries=4):
    key = os.environ['ELEVENLABS_API_KEY']
    for attempt in range(tries):
        req = urllib.request.Request('https://api.elevenlabs.io' + path, data=json.dumps(body).encode() if body is not None else None,
                                     headers={'xi-api-key': key, 'content-type': 'application/json'}, method='POST' if body is not None else 'GET')
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                raw = r.read()
            try:
                return json.loads(raw)
            except ValueError:
                # not JSON: the page «Access restricted» the service sometimes sends by region (25.11.2026); retry, then fail
                if attempt < tries - 1:
                    time.sleep(30 * (attempt + 1))
                    continue
                raise RuntimeError(f'ElevenLabs: ответ не JSON, похоже на отказ по региону: {raw[:120]!r}')
        except urllib.error.HTTPError as e:
            msg = e.read()[:300].decode('utf-8', 'replace')
            if e.code in (429, 500, 502, 503) and attempt < tries - 1:
                time.sleep(5 * (attempt + 1))
                continue
            raise RuntimeError(f'ElevenLabs {e.code}: {msg}')
        except OSError:
            if attempt < tries - 1:
                time.sleep(5 * (attempt + 1))
                continue
            raise


def settings_of(voice_id):
    s = api(f'/v1/voices/{voice_id}/settings')
    s['speed'] = 1.0   # C2
    return s


def words(s):
    return re.sub(r'[^a-z ]', '', s.lower().replace('-', ' ')).split()


def speak(text, voice_id, settings, seed0, key):
    """one take, or with the run's --reroll the best of up to three: pcm 44.1 kHz and the time of every character"""
    best = None
    letters = len(re.sub(r'[^A-Za-z]', '', text))
    for attempt in range(3):
        if attempt and not GATE.reroll:
            break   # a take again only with a reason (the gate: one paid take a line)
        r = tts(voice_id, {'text': text, 'model_id': MODEL, 'voice_settings': settings, 'seed': seed0 + attempt * 101}, key)
        pcm = base64.b64decode(r['audio_base64'])
        al = r.get('alignment') or r.get('normalized_alignment')
        sec = len(pcm) / 2 / RATE
        ok = sec < 0.9 + 0.75 * max(1, len(words(text)))
        slow = letters >= 15 and letters / max(sec, 0.1) < 11
        if best is None or (ok and not best[2]) or (ok == best[2] and sec < best[3]):
            best = (pcm, al, ok, sec)
        if ok and (not slow or attempt >= 1):
            break
    return best[0], best[1]


def trim(pcm, al):
    """the silence round the voice cut (a short breath kept); the times of the characters moved with it"""
    import array
    a = array.array('h', pcm)
    peak = max((abs(x) for x in a), default=0)
    th = 0.02 * max(peak, 1)
    on = [i for i in range(0, len(a), 64) if abs(a[i]) > th]
    if not on:
        return pcm, al, 0.0
    i0 = max(0, on[0] - int(0.04 * RATE))
    i1 = min(len(a), on[-1] + int(0.12 * RATE))
    off = i0 / RATE
    cut = a[i0:i1].tobytes()
    sec = (i1 - i0) / RATE
    chars = al['characters']
    st = [round(min(max(0.0, t - off), sec), 3) for t in al['character_start_times_seconds']]
    en = [round(min(max(0.0, t - off), sec), 3) for t in al['character_end_times_seconds']]
    return cut, {'characters': chars, 'starts': st, 'ends': en}, sec


def write_wav(f, pcm):
    with wave.open(f, 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm)


def villager(text, key):
    """a villager speaks the game's own sounds: one «hmm» a word (1-4 of them), as voice-ep1.py did"""
    n = max(1, min(4, len(re.findall(r'hmm', text.lower()))))
    rnd = random.Random(key)
    parts = [f'{SND}/mob/villager/idle{rnd.randint(1, 3)}.ogg' for _ in range(n)]
    out = f'{TAKES}/{key}.wav'
    flt = ''.join(f'[{i}]' for i in range(n)) + f'concat=n={n}:v=0:a=1,aresample=48000[a]'
    args = ['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y']
    for p in parts:
        args += ['-i', p]
    subprocess.run(args + ['-filter_complex', flt, '-map', '[a]', '-ac', '1', out], check=True)
    with wave.open(out) as w:
        return out, w.getnframes() / w.getframerate()


def main():
    a = sys.argv[1:]
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
    limit = int(a[a.index('--limit') + 1]) if '--limit' in a else None
    jobs = int(a[a.index('--jobs') + 1]) if '--jobs' in a else 4
    open_gate('episode1', 'voice-eleven', approved=a[a.index('--approved') + 1] if '--approved' in a else None,
              reroll=a[a.index('--reroll') + 1] if '--reroll' in a else None)
    os.makedirs(TAKES, exist_ok=True)
    wanted = json.load(open(os.path.join(VOICE, 'wanted.json'), encoding='utf-8'))
    # the lines of the hand-made scenes 1-3 (extra.json, keyed «old-» for the Qwen takes): «el-» with the same hash
    # for the ElevenLabs takes (film.py voice_old reads them so)
    for e in json.load(open(os.path.join(VOICE, 'extra.json'), encoding='utf-8')):
        wanted.append({**e, 'key': 'el-' + e['key'][len('old-'):], 'qwen': e['key']})
    takes_file = os.path.join(VOICE, 'takes.json')
    takes = json.load(open(takes_file, encoding='utf-8')) if os.path.exists(takes_file) else {}
    todo, seen = [], set()
    for w in wanted:
        if w['key'] in takes or w['key'] in seen or (only and w['voice'] not in only):
            continue
        # the sister keeps her Qwen voice: a hand-made scene's line takes its Qwen take under the new key
        if w['voice'] == 'sister' and w.get('qwen') in takes:
            takes[w['key']] = takes[w['qwen']]
            continue
        if w['voice'] != 'villager' and not VOICES.get(w['voice']):
            continue
        seen.add(w['key'])
        todo.append(w)
    if limit:
        todo = todo[:limit]
    skipped = sorted({w['voice'] for w in wanted if w['voice'] != 'villager' and not VOICES.get(w['voice'])})
    log(f'реплик к озвучке: {len(todo)} (уже есть {len(takes)}){f"; без голоса пока: {skipped}" if skipped else ""}')
    sets = {v: settings_of(i) for v, i in VOICES.items() if i and any(w['voice'] == v for w in todo)}
    lock = threading.Lock()
    done = [0]
    stop = []

    def one(w):
        key, text, voice = w['key'], w['text'], w['voice']
        if stop:
            raise Refused(stop[0])
        if voice == 'villager':
            f, sec = villager(text, key)
            rec = {'file': f, 'seconds': round(sec, 3), 'alignment': None}
        else:
            try:
                pcm, al = speak(text, VOICES[voice], sets[voice], 11, key)
            except Refused as e:
                stop.append(str(e))
                raise
            pcm, al, sec = trim(pcm, al)
            f = f'{TAKES}/{key}.wav'
            write_wav(f, pcm)
            rec = {'file': f, 'seconds': round(sec, 3), 'alignment': al, 'model': MODEL, 'voice_id': VOICES[voice]}
        with lock:
            takes[key] = rec
            done[0] += 1
            if done[0] % 20 == 0:
                json.dump(takes, open(takes_file, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
                log(f'{done[0]}/{len(todo)} {voice}: {text[:50]}')

    errors = []
    with ThreadPoolExecutor(jobs) as ex:
        for w, fut in [(w, ex.submit(one, w)) for w in todo]:
            try:
                fut.result()
            except Exception as e:  # noqa: BLE001
                errors.append((w['key'], str(e)[:200]))
    json.dump(takes, open(takes_file, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    log(f'готово: озвучено {done[0]} из {len(todo)}, ошибок {len(errors)}')
    if stop:
        log('ворота не пустили заказ, дальше не заказывалось:', stop[0])
    for e in errors[:10]:
        log('  ошибка', e)
    if errors:
        sys.exit(1)


if __name__ == '__main__':
    main()
