"""Isolated eleven_v4 order for one voice of episode 1 (Монтажёр, 25.11.2026; the coordinator's word: Mikey now, takes.json
and the takes the draft is drawn from untouched, the swap at stage 2).

    E:/ai-voice/.venv/Scripts/python.exe series/episode1/voice/order-v4-isolated.py --voice mikey [--texts FILE] [--jobs 4] [--dry]
    ... --voice jj --script [--budget 8000] [--batch NAME] [--dry]
        lines of the frozen script (script-lines.json, by script-lines.mjs) whose text has no v4 take yet, keyed by
        their stagekit keys; the takes of the batch in both lists (jj and mikey) stay within --budget characters
    ... --voice jj --script --limit 3     a try on the first 3 lines (timing: the summary line at the end)
    ... --voice jj --install     puts the v4 takes into takes.json under the script's stagekit keys (by text)
    [--approved "слова владельца"]  the owner's words past the studio's gate (an animation not approved yet, a limit)

Voices of one scene (the owner's decision of 26.11.2026: a scene of about 2 minutes is the unit of work; its voices are
ordered by themselves as soon as its animation is approved, by «Инженер рендера», without the editor's session):
    node studio/bin/run.mjs --session "Инженер рендера" --stage voice --scene episode1/s04 --
        E:/ai-voice/.venv/Scripts/python.exe series/episode1/voice/order-v4-isolated.py --ep episode1 --scene s04 [--dry]
    [--budget 3000] [--jobs N] [--approved "слова владельца"] [--no-sister] [--session NAME]
It rebuilds script-lines.json (the stager's own lines and keys), orders the JJ and Mikey lines of the scene that have
no v4 take of the same text yet (a take of the same text in another scene is reused), as many at once as the plan
allows, through the gate with the approval of that scene (review.mjs gate --for voices --scene), within --budget
characters for the scene (default 3000, the gate's own limits too), puts the scene's takes into takes.json (only its
lines: other scenes keep their lengths until their own approval), voices the sister's new lines locally (Qwen,
voice-ep1.py through the GPU queue), and writes the sum to the studio's feed (event.mjs: characters, lengths,
clarity). With --dry: the counts only, nothing ordered or written but script-lines.json. Exit 4: the gate refused
(the scene not approved, a limit), nothing ordered past it.
Every take goes through the studio's gate (studio/tools/eleven_gate.py, voice-eleven.tts): the episode's animation
approved, eleven_v4, the limits of studio/budget.json; a refusal stops the run (exit 4), a refused second take keeps the first.

Lines: every line of the voice in render/film.json, plus the --texts file's "new" lines (keyed new-<sha1>), (one per take file, as voice-reroll.py finds them), the text replaced by
--texts {"map": {old: new}} where given. Takes: the same voice, settings (speed 1.0, rule C2) and model (voice-eleven.MODEL)
as voice-eleven.py; one take, a second only if the first is a babble or its tone clarity (HNR, voice-reroll.py) is under
7 dB; the cleaner of the two stays. At most 2 orders a line, so the characters are at most twice the text.
Writes E:/ai-voice/work/ep1/v4-<voice>/<old key>.wav and series/episode1/voice/v4-<voice>.json
{old key: {text_old, text, file, seconds, alignment, hnr, hnr_old, orders, model, voice_id}}; a line already there is
not ordered again (the run can be repeated after a failure). The key comes from the environment, never written.
Stage 2: after the texts are in script/a*.txt and extra.json, the new keys from stagekit get these files (by text).
"""
import base64, importlib.util, json, os, re, sys, threading, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'tools')
argv = sys.argv[1:]
sys.argv = [sys.argv[0]]


def mod(name, file):
    s = importlib.util.spec_from_file_location(name, os.path.join(TOOLS, file))
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


VE = mod('voice_eleven', 'voice-eleven.py')
VR = mod('voice_reroll', 'voice-reroll.py')
ROOT = os.path.dirname(os.path.dirname(TOOLS))
EP = argv[argv.index('--ep') + 1] if '--ep' in argv else 'episode1'
if EP != 'episode1':
    sys.exit(f'--ep {EP}: этот заказ знает сценарий и ключи дублей только эпизода 1 (stagekit.mjs); у пляжа свой: series/ep2-beach/tools/make-voices-11labs.py')
SCENES = set(argv[argv.index('--scene') + 1].split(',')) if '--scene' in argv else None
LINES = os.path.join(HERE, 'script-lines.json')
# the voices ordered by ElevenLabs v4 (the sister since 27.11.2026: voice-eleven.VOICES, Jessica as on the beach)
V4 = ('jj', 'mikey', 'sister')
V4_RU = {'jj': 'JJ', 'mikey': 'Майки', 'sister': 'сестра'}


# whose voice a hero of a hand-made scene speaks with (as series/tools/film.py OLD_VOICE)
OLD_VOICE = {'JJ': 'jj', 'JJP': 'jj', 'MIK': 'mikey', 'MIKS': 'mikey', 'MIKC': 'mikey', 'SIS': 'sister'}


def refresh_lines():
    """script-lines.json as the script says now (27.11.2026: the file was a line behind the script, and a line without
    a take stops the fit)"""
    import subprocess
    r = subprocess.run(['node', os.path.join(HERE, 'script-lines.mjs')], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        sys.exit(f'список реплик не собран (script-lines.mjs): {(r.stderr or r.stdout)[-400:]}')


def all_lines():
    """the lines the v4 takes are ordered and installed for: the frozen script (its stagekit keys) and the three
    hand-made scenes of the film (episode.json «old:»): the lines of their plans as they are now, keyed as film.py
    voice_old keys their takes («el-» + the hash of voice and text). The coordinator's word of 27.11.2026: the lines of
    scene1-3 left on v2 go to v4 too. Not extra.json: it lists lines the scenes no longer have."""
    import hashlib
    out = json.load(open(LINES, encoding='utf-8'))
    for item in json.load(open(os.path.join(os.path.dirname(HERE), 'episode.json'), encoding='utf-8'))['order']:
        if not item.startswith('old:'):
            continue
        plan = json.load(open(os.path.join(ROOT, 'series', 'scenes', item[4:], 'plan.json'), encoding='utf-8'))
        for ln in plan.get('lines', []):
            v, text = OLD_VOICE.get(ln.get('who')), ln.get('text') or ''
            if v and text.strip():
                out.append({'scene': item[4:], 'who': ln['who'], 'voice': v, 'text': text, 'key': 'el-' + hashlib.sha1((v + '|' + text).encode()).hexdigest()[:16], 'has': False, 'hand': True})
    return out


def opt(name):
    return [name, argv[argv.index(name) + 1]] if name in argv else []


def scene_order():
    """голоса сцены целиком: список реплик, JJ, Майки и сестра v4, установка, итог в ленту студии"""
    import statistics
    import subprocess
    tag = ','.join(sorted(SCENES))
    dry = '--dry' in argv
    session = argv[argv.index('--session') + 1] if '--session' in argv else (os.environ.get('MAIZEN_SESSION') or 'голоса сцены')
    r = subprocess.run(['node', os.path.join(HERE, 'script-lines.mjs')], cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace')
    if r.returncode:
        sys.exit(f'список реплик не собран (script-lines.mjs): {(r.stderr or r.stdout)[-400:]}')
    lines = json.load(open(LINES, encoding='utf-8'))
    unknown = SCENES - {ln['scene'] for ln in lines}
    if unknown:
        sys.exit(f'сцен {sorted(unknown)} нет в сценарии эпизода 1 с репликами (script/a*.txt; ручные scene1-3 идут через extra.json)')
    mine = [ln for ln in lines if ln['scene'] in SCENES]
    batch = (opt('--batch') or ['--batch', f'scene-{tag}'])[1]
    VE.log(f'голоса сцены {tag}: реплик {len(mine)} (JJ {sum(ln["voice"] == "jj" for ln in mine)}, Майки {sum(ln["voice"] == "mikey" for ln in mine)}, '
           f'сестра {sum(ln["voice"] == "sister" for ln in mine)}, жители {sum(ln["voice"] == "villager" for ln in mine)}: звуки игры)')
    passthrough = (['--dry'] if dry else []) + opt('--approved') + opt('--budget') + opt('--jobs')
    for v in V4:
        if not any(ln['voice'] == v for ln in mine) or (v == 'sister' and '--no-sister' in argv):
            continue
        code = subprocess.run([sys.executable, os.path.abspath(__file__), '--voice', v, '--script', '--scene', tag, '--batch', batch, *passthrough]).returncode
        if code == 4:
            VE.log(f'голоса сцены {tag}: ворота не пустили заказ (выше причина), дальше не заказывалось')
            sys.exit(4)
        if code:
            VE.log(f'голоса сцены {tag}: заказ {v} кончился с ошибками (код {code}), готовое сохранено; повторный запуск закажет оставшееся')
    if dry:
        VE.log('проба: ничего не заказано и не записано')
        return 0
    # (the sister is ordered with the others since 27.11.2026; her local Qwen pass through the GPU queue is gone)
    subprocess.run([sys.executable, os.path.abspath(__file__), '--voice', 'jj', '--install', '--scene', tag], check=True)
    # итог: символы этого заказа, длины и чистота дублей сцены
    recs, miss = [], []
    for v in V4:
        f = os.path.join(HERE, f'v4-{v}.json')
        by_text = {r['text']: r for r in (json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {}).values()}
        for ln in mine:
            if ln['voice'] == v:
                if ln['text'] in by_text:
                    recs.append(by_text[ln['text']])
                else:
                    miss.append(ln['text'])
    spent = sum(r.get('chars', 0) for r in recs if r.get('batch') == batch)
    hnr = [r['hnr'] for r in recs if r.get('hnr') is not None]
    if recs:
        msg = (f'голоса сцены {tag}: JJ, Майки и сестра {len(recs)} реплик v4 (без дубля {len(miss)}), символов {spent}, длина {sum(r["seconds"] for r in recs):.1f} с, '
               f'чистота медиана {statistics.median(hnr) if hnr else 0:.1f} дБ, ниже 7 дБ {sum(h < 7 for h in hnr)}')
    else:
        msg = f'голоса сцены {tag}: дублей v4 нет (без дубля {len(miss)})'
    VE.log(msg)
    subprocess.run(['node', os.path.join(ROOT, 'studio', 'bin', 'event.mjs'), '--session', session, '--stage', 'voice', '--status', 'done' if not miss else 'error',
                    '--scene', f'episode1/{tag}', '--msg', msg], cwd=ROOT)
    return 0 if not miss else 1


if SCENES and '--voice' not in argv:
    sys.exit(scene_order())
voice = argv[argv.index('--voice') + 1]
jobs = int(argv[argv.index('--jobs') + 1]) if '--jobs' in argv else None   # None: by the plan (voice-eleven.jobs_by_plan)
tj = json.load(open(argv[argv.index('--texts') + 1], encoding='utf-8')) if '--texts' in argv else {}
texts = tj.get('map', {})
new = tj.get('new', [])
dry = '--dry' in argv
CLEAN = 7.0
OUT = os.path.dirname(VE.TAKES) + f'/v4-{voice}'
MAN = os.path.join(HERE, f'v4-{voice}.json')
os.makedirs(OUT, exist_ok=True)
takes = json.load(open(os.path.join(HERE, 'takes.json'), encoding='utf-8'))
text_of = VR.texts(takes)
vid = VE.VOICES[voice]
import hashlib
man = json.load(open(MAN, encoding='utf-8')) if os.path.exists(MAN) else {}
BATCH = argv[argv.index('--batch') + 1] if '--batch' in argv else 'script-2026-11-25'
BUDGET = int(argv[argv.index('--budget') + 1]) if '--budget' in argv else (3000 if SCENES else 8000)


def manifests():
    out = {}
    for v in V4:
        f = os.path.join(HERE, f'v4-{v}.json')
        out[v] = man if v == voice else (json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {})
    return out


if '--install' in argv:
    # the v4 takes go into takes.json under the stagekit keys of the frozen script (script-lines.json) and the «el-» keys
    # of the hand-made scenes (extra.json), matched by text: the animator stages to their lengths. The take there
    # before (v2, Qwen) is kept in takes.before-v4.json once. --dry: the counts only, nothing written.
    if not dry:
        refresh_lines()
    lines = all_lines()
    if not dry:
        # (the lengths of the lines change with this step: the lenses of the approved plan are frozen first)
        VE.freeze_lenses(SCENES)
        back = os.path.join(HERE, 'takes.before-v4.json')
        if not os.path.exists(back):
            json.dump(takes, open(back, 'w', encoding='utf-8'), ensure_ascii=False)
    put, hand, miss = 0, 0, []
    for v, m in manifests().items():
        by_text = {r['text']: r for r in m.values()}
        for ln in lines:
            if ln['voice'] != v or (SCENES and ln['scene'] not in SCENES):
                continue
            r = by_text.get(ln['text'])
            if not r:
                miss.append(f'{v}: {ln["text"]}')
                continue
            old = takes.get(ln['key'])
            if old and old.get('file') == r['file']:
                continue
            takes[ln['key']] = {'file': r['file'], 'seconds': r['seconds'], 'alignment': r['alignment'], 'model': r['model'], 'voice_id': r['voice_id']}
            put += 1
            hand += 1 if ln.get('hand') else 0
    said = (f'дублей v4: {put}, из них под ключи ручных сцен {hand}' + (f' (сцены {",".join(sorted(SCENES))})' if SCENES else '')
            + f', реплик ещё без v4: {len(miss)} (' + ', '.join(f'{V4_RU[v]} {sum(x.startswith(v + ": ") for x in miss)}' for v in V4) + ')')
    if dry:
        VE.log('проба, ничего не записано: в takes.json встало бы ' + said)
        sys.exit(0)
    tmp = os.path.join(HERE, 'takes.json.tmp')
    json.dump(takes, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False)
    os.replace(tmp, os.path.join(HERE, 'takes.json'))
    VE.log('в takes.json поставлено ' + said)
    sys.exit(0)
if '--script' in argv:
    # the frozen script (script-lines.json from script-lines.mjs, the stager's own parse and keys) instead of the film
    # plan: every line of the voice whose text has no v4 take yet, keyed by its stagekit key
    have = {r['text'] for r in man.values()}
    todo, seen_t = [], set()
    if not dry:
        refresh_lines()
    for ln in all_lines():   # (the script and the hand-made scenes: scene1-3 by their «el-» keys)
        if ln['voice'] == voice and ln['text'] not in have and ln['text'] not in seen_t and (not SCENES or ln['scene'] in SCENES):
            todo.append((ln['key'], ln['text']))
            seen_t.add(ln['text'])
    texts = {}
else:
    todo = [(k, t) for k, t in text_of.items() if takes[k].get('voice_id') == vid]
    # new lines (no take yet): keyed new-<sha1 of the text>, ordered as written
    NEW = {'new-' + hashlib.sha1(t.encode()).hexdigest()[:16]: t for t in new}
    todo += list(NEW.items())
left = [(k, t) for k, t in todo if k not in man]
if '--limit' in argv:   # a try on the first N lines (the rest stay for the next run)
    left = left[:int(argv[argv.index('--limit') + 1])]
chars = sum(len(texts.get(t, t)) for _, t in left)
miss = [t for t in texts if t not in {o for _, o in todo}]
if miss:
    VE.log(f'текстов из --texts нет у голоса {voice} в плане фильма: {miss}')
VE.log(f'{voice}: реплик {len(todo)}, уже заказано {len(todo) - len(left)}, к заказу {len(left)}, символов {chars}, максимум x2 {2 * chars}')
# the limit of this order over both voices (records of the batch in both lists): a take that would go over it is not ordered
spent = [sum(r.get('chars', 0) for m in manifests().values() for r in m.values() if r.get('batch') == BATCH)]
VE.log(f'символов {chars} (заказ {BATCH}: потрачено {spent[0]} из {BUDGET})')
if dry:
    sys.exit(0)
# every take through the studio's gate (studio/tools/eleven_gate.py via voice-eleven.tts): the episode's animation
# approved (or the owner's words --approved), eleven_v4, the limits of studio/budget.json; the second take of a line is
# a reroll with the coordinator's rule as its reason
VE.open_gate('episode1', 'order-v4-scene' if SCENES else 'order-v4-isolated', approved=argv[argv.index('--approved') + 1] if '--approved' in argv else None, scenes=SCENES)
SECOND = 'второй дубль по правилу координатора 25.11: первый лепет или чистота тона ниже 7 дБ'
settings = VE.settings_of(vid)
lock = threading.Lock()
stop = []


def reserve(n):
    with lock:
        if spent[0] + n > BUDGET:
            return False
        spent[0] += n
        return True


def take(text, seed, k, reroll=None):
    r = VE.tts(vid, {'text': text, 'model_id': VE.MODEL, 'voice_settings': settings, 'seed': seed}, k, reroll=reroll)
    pcm = base64.b64decode(r['audio_base64'])
    al = r.get('alignment') or r.get('normalized_alignment')
    ok = len(pcm) / 2 / VE.RATE < 0.9 + 0.75 * max(1, len(VE.words(text)))
    pcm, al, sec = VE.trim(pcm, al)
    return {'pcm': pcm, 'al': al, 'sec': sec, 'ok': ok, 'hnr': VR.pcm_hnr(pcm)}


def one(k, old):
    text = texts.get(old, old)
    t_line = time.time()
    if stop:
        raise VE.Refused(stop[0])
    if not reserve(len(text)):
        raise RuntimeError(f'лимит {BUDGET} символов: не заказано')
    try:
        a = take(text, 11, k)
    except VE.Refused as e:
        with lock:
            spent[0] -= len(text)
            stop.append(str(e))
        raise
    orders = 1
    if (not a['ok'] or (a['hnr'] is not None and a['hnr'] < CLEAN)) and reserve(len(text)):
        try:
            b = take(text, 112, k, reroll=SECOND)
            orders = 2
            better = (b['ok'] and not a['ok']) or (b['ok'] == a['ok'] and (b['hnr'] or 0) > (a['hnr'] or 0))
            a = b if better else a
        except VE.Refused as e:   # the gate keeps the line at one take: the first stays
            with lock:
                spent[0] -= len(text)
            VE.log(f'второй дубль не пущен воротами, остаётся первый: {str(e)[:160]}')
    f = f'{OUT}/{k}.wav'
    VE.write_wav(f, a['pcm'])
    x_old, sr_old = VR.load_wav(takes[k]['file']) if k in takes else (None, None)
    rec = {'text_old': old, 'text': text, 'file': f, 'seconds': round(a['sec'], 3), 'alignment': a['al'],
           'hnr': None if a['hnr'] is None else round(a['hnr'], 1),
           'hnr_old': None if x_old is None else (lambda h: None if h is None else round(h, 1))(VR.hnr(x_old, sr_old)),
           'seconds_old': takes[k]['seconds'] if k in takes else None, 'babble': not a['ok'], 'orders': orders, 'chars': orders * len(text),
           'model': VE.MODEL, 'voice_id': vid, **({'batch': BATCH} if '--script' in argv else {})}
    with lock:
        man[k] = rec
        json.dump(man, open(MAN, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        VE.log(f'{len(man)}/{len(todo)} {rec["seconds_old"]}->{rec["seconds"]} с, {rec["hnr_old"]}->{rec["hnr"]} дБ, заказов {orders}, {time.time() - t_line:.1f} с: {text[:50]}')


errors = []
jobs = jobs or VE.jobs_by_plan()
t_run = time.time()
with ThreadPoolExecutor(jobs) as ex:
    for (k, t), fut in [((k, t), ex.submit(one, k, t)) for k, t in left]:
        try:
            fut.result()
        except Exception as e:  # noqa: BLE001
            errors.append((k, str(e)[:200]))
recs = [man[k] for k, _ in todo if k in man]
VE.log(f'готово: {len(recs)}/{len(todo)}, символов потрачено {sum(r["chars"] for r in recs)}, ошибок {len(errors)}')
VE.log(f'этот запуск: реплик {len(left)} за {time.time() - t_run:.1f} с при {jobs} сразу; {VE.stats_line()}')
if stop:
    VE.log('ворота не пустили заказ, дальше не заказывалось:', stop[0])
for e in errors[:10]:
    VE.log('  ошибка', e)
sys.exit(4 if stop else 1 if errors else 0)
