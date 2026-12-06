"""The voices of episode 1 by ElevenLabs (the owner's choice of 24.11.2026: «голоса делай через elevenlabs»), in the
voices of the owner's own ElevenLabs account the owner picked by ear; the villagers keep the game's own sounds.

    python series/tools/voice-eleven.py [--only jj,mikey,villager] [--limit N] [--jobs 4] [--approved "слова владельца"]
                                        [--reroll "почему второй дубль"]
    python series/tools/voice-eleven.py --ep ep6-prison [--scenes m01,m02] [--limit N] --approved "слова владельца"

--ep: another film (series/<ep>/voice/wanted.json -> series/<ep>/voice/takes.json, the takes in E:/ai-voice/work/ep6/takes
for ep6-prison); --scenes: only the lines of these scenes. Its stage.mjs then stages every line on the length of its take.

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
    # the sister: Jessica, the voice she has on the beach (series/ep2-beach/tools/make-voices-11labs.py). The owner's word
    # by the coordinator, 27.11.2026: every voice by ElevenLabs v4, one heroine has one voice in every film (before:
    # None, her local Qwen takes, the owner's pick of 24.11.2026)
    'sister': 'cgSgspJ2msm6clMCkdW9',
    # the roles of videos 3-5 (the owner's word of 4 Dec 2026, «Да, заказать», the voices of videos 3 and 5): voices of
    # the ElevenLabs voice library picked by the coordinator by their description (as video 2 picked its boss), no clone
    # of a real person; one role has one voice in every film
    'jj_baby': 'XjGYkUkzth8BPs29fmcV',          # Teddy Twinkle - Cute Cartoon Boy
    'mikey_baby': 'loY1uopAz31XyhAEhNSa',       # VALF - Child, Young, Playful & Sarcastic
    'jj_dad': 'LHi3adMlU7AICv8Yxpmm',           # Artspace - Engaging, Warm and Pleasant (male, middle-aged)
    'jj_sister_baby': 'cgSgspJ2msm6clMCkdW9',   # the sister as a child (video 4): her own voice, Jessica (06.12.2026)
    'parrot_kiwi': 'rBkiq5ZQ43ogwd6i4uIQ',      # Peanut - Tiny & Peppy (library: little birds), the parrot Kiwi of video 4
    'pillager_boss': 'N2lVS1w4EtoT3dr4eOWO',    # Callum: husky trickster, the boss of video 2 (ep2-beach make-voices-11labs.py)
    'pillager_kind': 'Bj9UqZbhQsanLzgalpEG',    # Austin Knox V3 - good ol' Texas boy, deep (the kind simpleton)
    'pillager_sleepy': 'pqHfZKP75CvOlQylNhV4',  # Bill - Wise, Mature, Balanced (old, slow: the sleepy one)
}


def log(*a):
    print(time.strftime('%H:%M:%S'), *a, flush=True)


# the studio's gate of every ElevenLabs order (studio/tools/eleven_gate.py): open_gate() once a run, then every take
# through tts(); eleven_gate.Refused is a refusal (the run stops, nothing is ordered past it)
sys.path.insert(0, os.path.join(os.path.dirname(SERIES), 'studio', 'tools'))
import eleven_gate  # noqa: E402

Refused = eleven_gate.Refused
GATE = None


def freeze_lenses(scenes=None):
    """Before a take changes the length of a line: the lens of every face beat of the approved plan goes into the fixes
    of the scenes (stagekit.mjs --freeze-lens --once; a scene that already carries its decisions is left alone). The
    engine's rules of faces count by shots, the takes change the shots: without it the fit by takes turned a face into a
    medium shot in a fifth of the scenes and the owner's approval did not hold (the rehearsal of 27.11.2026)."""
    cmd = ['node', '--no-warnings', os.path.join(HERE, 'stagekit.mjs'), '--freeze-lens', *([','.join(sorted(scenes))] if scenes else []), '--once']
    r = subprocess.run(cmd, cwd=os.path.dirname(SERIES), capture_output=True, text=True, encoding='utf-8', errors='replace')
    said = [x for x in (r.stdout or '').strip().splitlines() if x.strip()]
    log(said[-1] if said else 'заморозка объективов: вывода нет')
    if r.returncode:
        sys.exit(f'объективы одобренного плана не заморожены (stagekit.mjs --freeze-lens, код {r.returncode}): {(r.stderr or r.stdout or "")[-300:]}; дубли не тронуты')


def open_gate(film, tool, approved=None, reroll=None, scenes=None, text_ok=None):
    """`scenes`: голоса только этих сцен, и ворота спрашивают одобрение каждой сцены (review.mjs gate --scene; решение
    владельца 26.11.2026: сцена это единица работы), а не всего фильма"""
    global GATE
    check = None
    if scenes:
        def check(f):
            for sc in sorted(scenes):
                r = subprocess.run(['node', os.path.join(os.path.dirname(SERIES), 'studio', 'bin', 'review.mjs'), 'gate', '--ep', f, '--for', 'voices', '--scene', sc],
                                   capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=os.path.dirname(SERIES))
                if r.returncode != 0:
                    return False, [(r.stderr or r.stdout or '').strip().splitlines()[0] if (r.stderr or r.stdout) else f'сцена {sc} не одобрена']
            return True, ['']
    GATE = eleven_gate.Gate(film, tool, approved=approved, reroll=reroll, check_review=check, text_ok=text_ok)
    return GATE


def tts(voice_id, body, key, reroll=None):
    """a take of the line `key` through the gate; `reroll`: why another take of a line already paid for is ordered (a
    second take by a tool's own rule; the run's own --reroll covers every take of the run). One gate a run: the first
    and the second takes count together against the letters of the run"""
    if GATE is None:
        raise RuntimeError('ворота ElevenLabs не открыты: open_gate(film, tool) до заказа')
    return GATE.call(api, f'/v1/text-to-speech/{voice_id}/with-timestamps?output_format=pcm_{RATE}', body, key=key, reroll=reroll)


# The way to the service (measured 26.11.2026): the machine reaches api.elevenlabs.io through a VPN, and about half of
# the new connections leave it through a region the service closes: instead of JSON comes the page «Access restricted |
# ElevenLabs» (0.6 s, before the service: not charged). A connection that got JSON once keeps getting it (32 of 32 on
# kept connections). So every thread keeps its own connection; a blocked one is dropped and a new one tried at once (the
# old way waited 30, 60, 90 s on every such page: about 50 s a take, and a take in eleven failed four times over).
# Every repeat and its reason go to the log; STATS sums them for the run.
_LOCAL = threading.local()
STATS = {'requests': 0, 'seconds': 0.0, 'blocked': 0, 'busy': 0, 'net': 0, 'server': 0}
_SLOCK = threading.Lock()


def _conn(fresh=False):
    import http.client
    c = getattr(_LOCAL, 'conn', None)
    if fresh and c is not None:
        c.close()
        c = None
    if c is None:
        c = _LOCAL.conn = http.client.HTTPSConnection('api.elevenlabs.io', timeout=120)
    return c


def api(path, body=None, tries=14):
    """one request to the service over this thread's kept connection: the answer's JSON. A blocked connection (a page,
    not JSON) is replaced at once; 429 (too many at once or too often) and 5xx wait a moment (Retry-After when given);
    a broken connection is opened again. Anything else is an error with the service's own words."""
    import http.client
    key = os.environ['ELEVENLABS_API_KEY']
    data = json.dumps(body).encode() if body is not None else None
    why, t0 = [], time.time()

    def count(field):
        with _SLOCK:
            STATS[field] += 1

    for attempt in range(tries):
        c = _conn()
        try:
            c.request('POST' if data is not None else 'GET', path, body=data, headers={'xi-api-key': key, 'content-type': 'application/json'})
            r = c.getresponse()
            raw, code, retry_after = r.read(), r.status, r.getheader('Retry-After')
        except (OSError, http.client.HTTPException) as e:
            # a kept connection the far end closed, or the network: a new connection (a request cut after it was sent
            # may have been spoken already: the log says so)
            why.append(f'сеть ({type(e).__name__})')
            count('net')
            _conn(fresh=True)
            time.sleep(min(4.0, 0.5 * attempt))
            continue
        if raw[:1] == b'{' and code == 200:
            with _SLOCK:
                STATS['requests'] += 1
                STATS['seconds'] += time.time() - t0
            if why:
                log(f'  повторы запроса {path.split("?")[0][-40:]}: {", ".join(why)}; ответ за {time.time() - t0:.1f} с')
            return json.loads(raw)
        if 300 <= code < 400 or (raw[:1] != b'{' and code in (200, 403)):
            # the page «Access restricted», or the redirect to geo-restriction.elevenlabs.io that leads to it: this
            # connection leaves through a closed region; a new one at once
            why.append('страница «Access restricted» (выход VPN)')
            count('blocked')
            _conn(fresh=True)
            continue
        msg = raw[:300].decode('utf-8', 'replace')
        if code == 429 or code >= 500:
            why.append(f'{code} {"занято" if code == 429 else "сервер"}')
            count('busy' if code == 429 else 'server')
            try:
                wait = float(retry_after) if retry_after else 0.0
            except ValueError:
                wait = 0.0
            time.sleep(min(20.0, wait or (1.0 + attempt)))
            continue
        raise RuntimeError(f'ElevenLabs {code}: {msg}')
    raise RuntimeError(f'ElevenLabs: {tries} попыток без ответа ({", ".join(why)})')


# requests the service takes at once by plan (ElevenLabs, concurrency by tier); two places are left to other sessions
CONCURRENCY = {'free': 2, 'starter': 3, 'creator': 5, 'pro': 10, 'scale': 15, 'business': 15}


def jobs_by_plan(default=4):
    """how many takes to order at once: the plan's limit less two (one free request, GET /v1/user/subscription)"""
    try:
        tier = (api('/v1/user/subscription').get('tier') or '').lower()
    except Exception as e:  # noqa: BLE001
        log(f'тариф не прочитан ({str(e)[:80]}): заказов сразу {default}')
        return default
    lim = next((v for k, v in CONCURRENCY.items() if tier.startswith(k)), None)
    n = max(1, lim - 2) if lim else default
    log(f'тариф {tier}: сразу до {lim or "?"} запросов, заказов сразу {n}')
    return n


def stats_line():
    s = STATS
    n = max(1, s['requests'])
    return (f'запросов {s["requests"]}, в среднем {s["seconds"] / n:.1f} с на ответ; повторов: страница блокировки {s["blocked"]}, '
            f'занято (429) {s["busy"]}, сеть {s["net"]}, сервер {s["server"]}')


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


def takes_dir(ep):
    """the folder of an episode's takes: episode1 -> ep1, ep6-prison -> ep6 (the voice source of its film.py), else the
    episode's own name"""
    if ep == 'episode1':
        return f'{VOICE_ROOT}/ep1/takes'
    m = re.match(r'ep(\d+)(-|$)', ep)
    return f'{VOICE_ROOT}/ep{m.group(1)}/takes' if m else f'{VOICE_ROOT}/{ep}/takes'


def main():
    global VOICE, TAKES
    a = sys.argv[1:]
    only = set(a[a.index('--only') + 1].split(',')) if '--only' in a else None
    limit = int(a[a.index('--limit') + 1]) if '--limit' in a else None
    jobs = int(a[a.index('--jobs') + 1]) if '--jobs' in a else None
    # --ep: another film's lines (series/<ep>/voice/wanted.json, written by its stage.mjs); the takes go to its own
    # folder and its own takes.json, the gate counts them against that film. The coordinator, 1 Dec 2026: the voices of
    # the new films are ordered before the draft, so the scenes are staged on the lengths of their takes at once
    ep = a[a.index('--ep') + 1] if '--ep' in a else 'episode1'
    # --scenes m01,m02: only the lines of these scenes (the scenes whose text is frozen)
    scenes = set(a[a.index('--scenes') + 1].split(',')) if '--scenes' in a else None
    if ep != 'episode1':
        VOICE = os.path.join(SERIES, ep, 'voice')
        TAKES = takes_dir(ep)
        if not os.path.exists(os.path.join(VOICE, 'wanted.json')):
            sys.exit(f'нет {VOICE}/wanted.json: сначала постановка сцен эпизода (его tools/stage.mjs) пишет реплики без дубля')
    # --dry: what would be ordered (lines, letters, voices) and nothing else: no gate, no request
    dry = '--dry' in a
    # --text-ok "слова владельца": текст «не речь» (ACHOO, Zzz, *ремарка*) всё же заказать; --approved его не снимает
    text_ok = a[a.index('--text-ok') + 1] if '--text-ok' in a else None
    if not dry:
        open_gate(ep, 'voice-eleven', approved=a[a.index('--approved') + 1] if '--approved' in a else None,
                  reroll=a[a.index('--reroll') + 1] if '--reroll' in a else None, scenes=scenes, text_ok=text_ok)
    os.makedirs(TAKES, exist_ok=True)
    wanted = json.load(open(os.path.join(VOICE, 'wanted.json'), encoding='utf-8'))
    # the lines of the hand-made scenes 1-3 (extra.json, keyed «old-» for the Qwen takes): «el-» with the same hash
    # for the ElevenLabs takes (film.py voice_old reads them so)
    extra = os.path.join(VOICE, 'extra.json')
    for e in (json.load(open(extra, encoding='utf-8')) if os.path.exists(extra) else []):
        wanted.append({**e, 'key': 'el-' + e['key'][len('old-'):], 'qwen': e['key']})
    if scenes:
        unknown = scenes - {w.get('scene') for w in wanted}
        if unknown:
            log(f'в wanted.json нет реплик сцен {sorted(unknown)} (у них все дубли есть, или их нет в постановке)')
        wanted = [w for w in wanted if w.get('scene') in scenes]
    takes_file = os.path.join(VOICE, 'takes.json')
    takes = json.load(open(takes_file, encoding='utf-8')) if os.path.exists(takes_file) else {}
    todo, seen = [], set()
    for w in wanted:
        if w['key'] in takes or w['key'] in seen or (only and w['voice'] not in only):
            continue
        # (the sister has her ElevenLabs voice since 27.11.2026: her lines are ordered as the others are, a Qwen take is
        # no longer put under the new key)
        if w['voice'] != 'villager' and not VOICES.get(w['voice']):
            continue
        seen.add(w['key'])
        todo.append(w)
    if limit:
        todo = todo[:limit]
    skipped = sorted({w['voice'] for w in wanted if w['voice'] != 'villager' and not VOICES.get(w['voice'])})
    # текст «не речь» (звук тела словом, ремарка; заметки #180, #184): та же проверка, что у ворот заказа и у ворот голосов
    # студии (studio/not-speech.json), но до первого заказа и всем списком. 01.12.2026 ролику 9 ушли три «[sneezes]
    # ACHOOO!»: заказ шёл этим скриптом напрямую, а слова на заказ снимали отказ ворот
    misses = eleven_gate.text_misses(todo)
    if misses:
        head = f'{ep}: в тексте {len(misses)} реплик не речь (голос прочтёт это буквами):'
        lines = [f'  {w.get("scene", "")} {w["voice"]} [{w["key"]}]: «{w["text"][:70]}» — {why}' for w, why in misses]
        fix = 'Убери звук тела из текста реплики (слова рядом остаются речью) и поставь его звуком игры в это место; ремарку перенеси в постановку. Заказать как есть: --text-ok "слова владельца".'
        if dry:
            log(head + ' заказ откажет' + ('' if not text_ok else ' (есть --text-ok: закажется)'))
            for x in lines:
                log(x)
        elif not text_ok:
            sys.exit('\n'.join([head, *lines, fix, 'Ничего не заказано.']))
    if dry:
        by = {}
        for w in todo:
            by[w['voice']] = by.get(w['voice'], 0) + 1
        letters = sum(len(w['text']) for w in todo if w['voice'] != 'villager')
        log(f'{ep}: к заказу {len(todo)} реплик ({by}), букв {letters}; уже есть {len(takes)}; дубли в {TAKES}, список в {takes_file}')
        for w in todo[:8]:
            log(f'  {w.get("scene", "")} {w["voice"]}: {w["text"][:70]}')
        return
    # (the lenses of an approved plan are frozen before its lines change length: episode 1 only, the new films are
    # voiced before their draft, nothing is approved yet)
    if todo and ep == 'episode1':
        freeze_lenses()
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
    jobs = jobs or (jobs_by_plan() if any(w['voice'] != 'villager' for w in todo) else 4)
    t_run = time.time()
    with ThreadPoolExecutor(jobs) as ex:
        for w, fut in [(w, ex.submit(one, w)) for w in todo]:
            try:
                fut.result()
            except Exception as e:  # noqa: BLE001
                errors.append((w['key'], str(e)[:200]))
    json.dump(takes, open(takes_file, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    log(f'готово: озвучено {done[0]} из {len(todo)}, ошибок {len(errors)}; за {time.time() - t_run:.1f} с при {jobs} сразу; {stats_line()}')
    if stop:
        log('ворота не пустили заказ, дальше не заказывалось:', stop[0])
    for e in errors[:10]:
        log('  ошибка', e)
    if errors:
        sys.exit(1)


if __name__ == '__main__':
    main()
