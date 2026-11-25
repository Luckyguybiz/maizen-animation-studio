"""Isolated eleven_v4 order for one voice of episode 1 (Монтажёр, 25.11.2026; the coordinator's word: Mikey now, takes.json
and the takes the draft is drawn from untouched, the swap at stage 2).

    E:/ai-voice/.venv/Scripts/python.exe series/episode1/voice/order-v4-isolated.py --voice mikey [--texts FILE] [--jobs 4] [--dry]
    ... --voice jj --script [--budget 8000] [--batch NAME] [--dry]
        lines of the frozen script (script-lines.json, by script-lines.mjs) whose text has no v4 take yet, keyed by
        their stagekit keys; the takes of the batch in both lists (jj and mikey) stay within --budget characters
    ... --voice jj --script --limit 3     a try on the first 3 lines (timing: the summary line at the end)
    ... --voice jj --install     puts the v4 takes into takes.json under the script's stagekit keys (by text)
    [--approved "слова владельца"]  the owner's words past the studio's gate (an animation not approved yet, a limit)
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
LINES = os.path.join(HERE, 'script-lines.json')
BATCH = argv[argv.index('--batch') + 1] if '--batch' in argv else 'script-2026-11-25'
BUDGET = int(argv[argv.index('--budget') + 1]) if '--budget' in argv else 8000


def manifests():
    out = {}
    for v in ('jj', 'mikey'):
        f = os.path.join(HERE, f'v4-{v}.json')
        out[v] = man if v == voice else (json.load(open(f, encoding='utf-8')) if os.path.exists(f) else {})
    return out


if '--install' in argv:
    # the v4 takes go into takes.json under the stagekit keys of the frozen script (script-lines.json), matched by text:
    # the animator stages to their lengths. The take there before (v2) is kept in takes.before-v4.json once.
    lines = json.load(open(LINES, encoding='utf-8'))
    back = os.path.join(HERE, 'takes.before-v4.json')
    if not os.path.exists(back):
        json.dump(takes, open(back, 'w', encoding='utf-8'), ensure_ascii=False)
    put, miss = 0, []
    for v, m in manifests().items():
        by_text = {r['text']: r for r in m.values()}
        for ln in lines:
            if ln['voice'] != v:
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
    tmp = os.path.join(HERE, 'takes.json.tmp')
    json.dump(takes, open(tmp, 'w', encoding='utf-8'), ensure_ascii=False)
    os.replace(tmp, os.path.join(HERE, 'takes.json'))
    VE.log(f'в takes.json поставлено дублей v4: {put}, реплик JJ и Майки ещё без v4: {len(miss)}')
    sys.exit(0)
if '--script' in argv:
    # the frozen script (script-lines.json from script-lines.mjs, the stager's own parse and keys) instead of the film
    # plan: every line of the voice whose text has no v4 take yet, keyed by its stagekit key
    have = {r['text'] for r in man.values()}
    todo = [(ln['key'], ln['text']) for ln in json.load(open(LINES, encoding='utf-8')) if ln['voice'] == voice and ln['text'] not in have]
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
VE.open_gate('episode1', 'order-v4-isolated', approved=argv[argv.index('--approved') + 1] if '--approved' in argv else None)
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
