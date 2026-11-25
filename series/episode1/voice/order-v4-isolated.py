"""Isolated eleven_v4 order for one voice of episode 1 (Монтажёр, 25.11.2026; the coordinator's word: Mikey now, takes.json
and the takes the draft is drawn from untouched, the swap at stage 2).

    E:/ai-voice/.venv/Scripts/python.exe series/episode1/voice/order-v4-isolated.py --voice mikey [--texts FILE] [--jobs 4] [--dry]

Lines: every line of the voice in render/film.json, plus the --texts file's "new" lines (keyed new-<sha1>), (one per take file, as voice-reroll.py finds them), the text replaced by
--texts {"map": {old: new}} where given. Takes: the same voice, settings (speed 1.0, rule C2) and model (voice-eleven.MODEL)
as voice-eleven.py; one take, a second only if the first is a babble or its tone clarity (HNR, voice-reroll.py) is under
7 dB; the cleaner of the two stays. At most 2 orders a line, so the characters are at most twice the text.
Writes E:/ai-voice/work/ep1/v4-<voice>/<old key>.wav and series/episode1/voice/v4-<voice>.json
{old key: {text_old, text, file, seconds, alignment, hnr, hnr_old, orders, model, voice_id}}; a line already there is
not ordered again (the run can be repeated after a failure). The key comes from the environment, never written.
Stage 2: after the texts are in script/a*.txt and extra.json, the new keys from stagekit get these files (by text).
"""
import base64, importlib.util, json, os, re, sys, threading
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
jobs = int(argv[argv.index('--jobs') + 1]) if '--jobs' in argv else 4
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
todo = [(k, t) for k, t in text_of.items() if takes[k].get('voice_id') == vid]
# new lines (no take yet): keyed new-<sha1 of the text>, ordered as written
import hashlib
NEW = {'new-' + hashlib.sha1(t.encode()).hexdigest()[:16]: t for t in new}
todo += list(NEW.items())
man = json.load(open(MAN, encoding='utf-8')) if os.path.exists(MAN) else {}
left = [(k, t) for k, t in todo if k not in man]
chars = sum(len(texts.get(t, t)) for _, t in left)
miss = [t for t in texts if t not in {o for _, o in todo}]
if miss:
    VE.log(f'текстов из --texts нет у голоса {voice} в плане фильма: {miss}')
VE.log(f'{voice}: реплик {len(todo)}, уже заказано {len(todo) - len(left)}, к заказу {len(left)}, символов {chars}, максимум x2 {2 * chars}')
if dry:
    sys.exit(0)
settings = VE.settings_of(vid)
lock = threading.Lock()


def take(text, seed):
    r = VE.api(f'/v1/text-to-speech/{vid}/with-timestamps?output_format=pcm_{VE.RATE}',
               {'text': text, 'model_id': VE.MODEL, 'voice_settings': settings, 'seed': seed})
    pcm = base64.b64decode(r['audio_base64'])
    al = r.get('alignment') or r.get('normalized_alignment')
    ok = len(pcm) / 2 / VE.RATE < 0.9 + 0.75 * max(1, len(VE.words(text)))
    pcm, al, sec = VE.trim(pcm, al)
    return {'pcm': pcm, 'al': al, 'sec': sec, 'ok': ok, 'hnr': VR.pcm_hnr(pcm)}


def one(k, old):
    text = texts.get(old, old)
    a = take(text, 11)
    orders = 1
    if not a['ok'] or (a['hnr'] is not None and a['hnr'] < CLEAN):
        b = take(text, 112)
        orders = 2
        better = (b['ok'] and not a['ok']) or (b['ok'] == a['ok'] and (b['hnr'] or 0) > (a['hnr'] or 0))
        a = b if better else a
    f = f'{OUT}/{k}.wav'
    VE.write_wav(f, a['pcm'])
    x_old, sr_old = VR.load_wav(takes[k]['file']) if k in takes else (None, None)
    rec = {'text_old': old, 'text': text, 'file': f, 'seconds': round(a['sec'], 3), 'alignment': a['al'],
           'hnr': None if a['hnr'] is None else round(a['hnr'], 1),
           'hnr_old': None if x_old is None else (lambda h: None if h is None else round(h, 1))(VR.hnr(x_old, sr_old)),
           'seconds_old': takes[k]['seconds'] if k in takes else None, 'babble': not a['ok'], 'orders': orders, 'chars': orders * len(text),
           'model': VE.MODEL, 'voice_id': vid}
    with lock:
        man[k] = rec
        json.dump(man, open(MAN, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        VE.log(f'{len(man)}/{len(todo)} {rec["seconds_old"]}->{rec["seconds"]} с, {rec["hnr_old"]}->{rec["hnr"]} дБ, заказов {orders}: {text[:50]}')


errors = []
with ThreadPoolExecutor(jobs) as ex:
    for (k, t), fut in [((k, t), ex.submit(one, k, t)) for k, t in left]:
        try:
            fut.result()
        except Exception as e:  # noqa: BLE001
            errors.append((k, str(e)[:200]))
recs = [man[k] for k, _ in todo if k in man]
VE.log(f'готово: {len(recs)}/{len(todo)}, символов потрачено {sum(r["chars"] for r in recs)}, ошибок {len(errors)}')
for e in errors[:10]:
    VE.log('  ошибка', e)
sys.exit(1 if errors else 0)
