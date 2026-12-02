"""Единый вход заказов ElevenLabs (решение владельца 25.11.2026: кредиты уходили на музыку, на вторые и третьи дубли и
на реплики, которые потом вырезали). Каждый инструмент, который ходит в api.elevenlabs.io, идёт через эти ворота:

    sys.path.insert(0, <studio/tools>)
    import eleven_gate
    G = eleven_gate.Gate(film='episode1', tool='voice-eleven', session=..., approved=..., reroll=...)
    r = G.call(api, f'/v1/text-to-speech/{voice}/with-timestamps?output_format=pcm_44100', body, key=line_key)
    r = G.call(api, path, body, key=line_key, reroll='первый дубль лепет')   # второй дубль этой реплики, с причиной

`api(path, body)` это своя функция запроса инструмента (ключ ELEVENLABS_API_KEY читает она, ворота ключа не видят).
Ворота решают до запроса (лимиты в studio/budget.json):

- музыка, звуки и создание голосов запрещены всегда (/v1/music, /v1/sound-generation и другие из `forbidden`);
- речь заказывается только моделью из `models` (eleven_v4);
- у фильма одобрена анимация (`review.mjs gate --ep <фильм> --for voices`): голос по неодобренной постановке вырежут;
- кэш: тот же голос, модель, текст и настройки уже заказаны: ответ берётся с диска, запроса нет;
- один дубль на реплику (`takesPerLine`): второй только с причиной (`reroll="почему"`);
- текст реплики (список инженера 26.11.2026, п. 21): не речь — отказ (Zzz, ACHOO, храп, *ремарки в звёздочках*: голос
  читает их буквами или хрипит); «...» и одно слово три раза подряд — предупреждение в журнале и выводе; «Hmm» — голос.
  Слова на заказ (`approved`) этот отказ не снимают: это другое решение. Снимают только слова о самом тексте
  (`text_ok="..."`). 01.12.2026 слова владельца «делай ещё 2 видоса» сняли его, и ролику 9 заказали три «ACHOOO!»;
- не больше `charsPerOrder` букв за запуск и `charsPerDay` за сутки: больше только со словами владельца или
  координатора (`approved="..."`).

Каждый заказ и каждый отказ пишутся в studio/data/budget/eleven.jsonl. Сводка: python studio/tools/eleven_gate.py status,
поиск обращений мимо ворот: python studio/tools/eleven_gate.py scan. Отказ это исключение Refused: инструмент
останавливается и печатает причину, а не обходит.
"""
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
STUDIO = os.path.dirname(HERE)
PROJECT = os.path.dirname(STUDIO)
DATA = os.environ.get('STUDIO_DATA_DIR') or os.path.join(STUDIO, 'data')
JOURNAL = os.path.join(DATA, 'budget', 'eleven.jsonl')
_LOCK = threading.Lock()


def machine():
    """какая это машина и можно ли с неё заказывать (studio/machines.json, то же правило, что studio/lib/machines.mjs):
    журнал трат лежит в данных студии одной машины и суточный лимит считается по нему; две машины с двумя журналами
    потратили бы вдвое больше лимита. Заказывает машина с voices: true, остальным ворота отказывают"""
    mid = (os.environ.get('STUDIO_MACHINE') or '').strip().lower() or ('pc' if sys.platform == 'win32' else 'mac' if sys.platform == 'darwin' else 'other')
    try:
        all_ = json.load(open(os.path.join(STUDIO, 'machines.json'), encoding='utf-8'))
    except (OSError, ValueError):
        all_ = {}
    m = all_.get(mid) if isinstance(all_.get(mid), dict) else None
    order = [k for k, v in all_.items() if isinstance(v, dict) and v.get('voices') is True]
    return {'id': mid, 'title': (m or {}).get('title') or mid, 'voices': bool(m and m.get('voices') is True), 'order': order}


class Refused(Exception):
    """ворота не пускают заказ: причина в тексте"""


# не речь: звук, который голос не скажет, а прочтёт буквами или прохрипит (#111 «хрипят»); ремарка в звёздочках
NOT_SPEECH = [
    (re.compile(r'\b[zZ]{2,}\b'), 'храп буквами (Zzz)'),
    (re.compile(r'\b[aA]+[cC]+[hH]+[oO]{2,}\b'), 'чих (ACHOO)'),
    # (храп звукоподражанием; слово snore в обычной фразе — речь: «He is snoring again!»)
    (re.compile(r'\b(sn+[rn]+k+|sno+r+k+|ho+nk+-?shoo+|mi(?:-?mi){2,}|хр+[-р]*п+ш*)\b', re.I), 'храп звукоподражанием'),
    (re.compile(r'\*[^*\n]{1,80}\*'), 'ремарка в звёздочках'),
]


def _not_speech():
    """Список «не речь» из studio/not-speech.json: тот же, что у ворот голосов студии (review.mjs gate --for voices,
    review.mjs lines: все реплики фильма до первого заказа). Файл не прочитался: список выше, без подсказки звука."""
    try:
        cfg = json.load(open(os.path.join(STUDIO, 'not-speech.json'), encoding='utf-8'))
        sounds = cfg.get('sounds') or {}
        return [(re.compile(p['re'], re.I if 'i' in (p.get('flags') or '') else 0), p['why'], sounds.get(p.get('sound'))) for p in cfg['patterns']]
    except Exception:  # noqa: BLE001
        return [(rx, why, None) for rx, why in NOT_SPEECH]


def text_check(text):
    """(отказ или None, [предупреждения]): не речь — отказ; «...» и повтор слова три раза подряд — предупреждение"""
    for rx, why, sound in _not_speech():
        m = rx.search(text)
        if m:
            return f'{why}: «{m.group(0)}»' + (f' ({sound})' if sound else ''), []
    warns = []
    if '...' in text or '\u2026' in text:
        warns.append('многоточие: голос тянет паузу или обрывает слово')
    if re.search(r'\b(\w+)(?:[\s,!.-]+\1\b){2,}', text, re.I):
        warns.append('одно слово три раза подряд: голос может сбиться')
    return None, warns


def text_misses(lines):
    """Реплики, которым ворота откажут за текст, до первого заказа (весь список сразу, а не отказ посреди прохода):
    lines — [{'key', 'text', ...}], ответ — [(реплика, причина)]"""
    out = []
    for w in lines:
        bad, _ = text_check(str(w.get('text') or ''))
        if bad:
            out.append((w, bad))
    return out


def limits():
    cfg = json.load(open(os.path.join(STUDIO, 'budget.json'), encoding='utf-8'))['eleven']
    return cfg


def _now():
    return datetime.datetime.now().astimezone()


def journal_rows():
    try:
        with open(JOURNAL, encoding='utf-8') as f:
            return [json.loads(l) for l in f if l.strip()]
    except FileNotFoundError:
        return []


def _write(row):
    os.makedirs(os.path.dirname(JOURNAL), exist_ok=True)
    with open(JOURNAL, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row, ensure_ascii=False) + '\n')


def take_hash(path, body):
    """один заказ: голос (он в пути), модель, текст, настройки голоса. Зерно не входит: другое зерно это другой дубль
    той же реплики"""
    voice = re.sub(r'\?.*$', '', path)
    what = [voice, body.get('model_id'), body.get('text'), json.dumps(body.get('voice_settings') or {}, sort_keys=True)]
    return hashlib.sha256(json.dumps(what, ensure_ascii=False).encode('utf-8')).hexdigest()[:24]


def animation_approved(film):
    """(можно, почему): ворота голосов студии. Код 0 можно, 6 нельзя"""
    r = subprocess.run(['node', os.path.join(STUDIO, 'bin', 'review.mjs'), 'gate', '--ep', film, '--for', 'voices'],
                       capture_output=True, text=True, encoding='utf-8', errors='replace', cwd=PROJECT)
    return r.returncode == 0, (r.stdout or r.stderr or '').strip().splitlines()[-1:] or ['']


class Gate:
    def __init__(self, film, tool, session=None, approved=None, reroll=None, check_review=None, text_ok=None):
        self.cfg = limits()
        self.film, self.tool = film, tool
        self.session = session or os.environ.get('MAIZEN_SESSION') or ''
        self.approved, self.reroll = (approved or '').strip(), (reroll or '').strip()
        self.text_ok = (text_ok or '').strip()   # слова владельца о тексте «не речь» (не о заказе вообще)
        self.spent = 0   # букв за этот запуск
        self._review = check_review or animation_approved
        self._review_ok = None
        cache = self.cfg.get('cacheDir') or 'studio/data/budget/eleven-cache'
        self.cache = cache if os.path.isabs(cache) else os.path.join(PROJECT, cache)
        if os.environ.get('STUDIO_DATA_DIR'):
            self.cache = os.path.join(DATA, 'budget', 'eleven-cache')

    # ------------------------------------------------------------ решения
    def _refuse(self, why, row):
        _write({**row, 'refused': why})
        raise Refused(f'ElevenLabs, заказ не отправлен: {why}')

    def _kind(self, path):
        p = re.sub(r'\?.*$', '', path)
        for f in self.cfg['forbidden']:
            if p.startswith(f):
                return 'forbidden'
        for f in self.cfg['speech']:
            if p.startswith(f):
                return 'speech'
        for f in self.cfg['free']:
            if p.startswith(f):
                return 'free'
        return 'unknown'

    def call(self, send, path, body=None, key=None, reroll=None):
        """запрос через ворота: ответ службы или тот же ответ с диска. `key`: имя реплики у инструмента (для счёта дублей).
        `reroll`: причина второго дубля именно этого вызова (у ворот одного запуска общий счёт букв: первые и повторные
        дубли вместе не больше charsPerOrder)"""
        reroll = (reroll or '').strip() or self.reroll
        kind = self._kind(path)
        if kind == 'free' and (body is None or '/settings' in path):
            return send(path, body)
        row = {'time': _now().isoformat(timespec='seconds'), 'film': self.film, 'tool': self.tool, 'session': self.session, 'path': re.sub(r'\?.*$', '', path), 'key': key}
        with _LOCK:
            if kind == 'forbidden':
                self._refuse('музыку, звуки и новые голоса в ElevenLabs не заказываем (музыка из библиотеки владельца series/sounds/music-km, звуки из игры)', row)
            if kind != 'speech' or not isinstance(body, dict) or not isinstance(body.get('text'), str):
                self._refuse(f'неизвестный вызов {row["path"]}: ворота пускают только речь ({", ".join(self.cfg["speech"])})', row)
            model, text = body.get('model_id'), body['text']
            h = take_hash(path, body)
            row.update({'model': model, 'chars': len(text), 'hash': h, 'text': text[:80]})
            if model not in self.cfg['models']:
                self._refuse(f'модель {model}: новые дубли только {", ".join(self.cfg["models"])}', row)
            hit = self._cached(h)
            if hit is not None and not reroll:
                _write({**row, 'cached': True, 'chars': 0, 'saved': len(text)})
                return hit
            # текст реплики: не речь — отказ (со словами владельца или координатора можно); сомнительное — предупреждение
            bad, warns = text_check(text)
            if bad and not self.text_ok:
                self._refuse(f'в тексте не речь — {bad}; перепиши реплику словами (храп и чих — звуки игры, ремарки — в постановку), или нужны слова владельца об этом тексте (text_ok="...", слова на заказ approved его не снимают)', row)
            if warns:
                row['warn'] = warns
                print(f'ElevenLabs, предупреждение ({key or h}): {"; ".join(warns)}: «{text[:60]}»', file=sys.stderr)
            me = machine()
            if not me['voices']:
                self._refuse(f'с этой машины ({me["title"]}) голоса не заказываются: журнал трат и суточный лимит одни на студию, заказывает {", ".join(me["order"]) or "машина с voices: true"} (studio/machines.json); попроси монтажёра на той машине', row)
            if not self.film:
                self._refuse('не назван фильм (film): заказ должен быть привязан к фильму с одобренной анимацией', row)
            if self.cfg.get('needsApprovedAnimation') and not self.approved:
                if self._review_ok is None:
                    self._review_ok = self._review(self.film)
                ok, why = self._review_ok
                if not ok:
                    self._refuse(f'анимация фильма {self.film} не одобрена, голоса заказываются после одобрения ({" ".join(why)}); со словами владельца: approved="..."', row)
            rows = journal_rows()
            line = key or h
            paid = [r for r in rows if r.get('film') == self.film and (r.get('key') or r.get('hash')) == line and not r.get('cached') and not r.get('refused') and not r.get('failed')]
            if len(paid) >= int(self.cfg.get('takesPerLine', 1)) and not reroll:
                self._refuse(f'у реплики {line} уже есть {len(paid)} оплаченный дубль: второй только с причиной (reroll="почему")', row)
            today = _now().date().isoformat()
            day = sum(int(r.get('chars') or 0) for r in rows if str(r.get('time', '')).startswith(today) and not r.get('refused') and not r.get('cached') and not r.get('failed'))
            if not self.approved:
                if self.spent + len(text) > int(self.cfg['charsPerOrder']):
                    self._refuse(f'за этот запуск уже {self.spent} букв, с этой репликой больше лимита {self.cfg["charsPerOrder"]}: нужны слова владельца или координатора (approved="...")', row)
                if day + len(text) > int(self.cfg['charsPerDay']):
                    self._refuse(f'за сегодня уже {day} букв, с этой репликой больше суточного лимита {self.cfg["charsPerDay"]}: нужны слова владельца или координатора (approved="...")', row)
            self.spent += len(text)
        # сам запрос вне замка: инструменты заказывают в несколько потоков
        try:
            r = send(path, body)
        except Exception as e:
            with _LOCK:
                self.spent -= len(text)
                _write({**row, 'failed': str(e)[:200], 'chars': 0})
            raise
        with _LOCK:
            _write({**row, **({'reroll': reroll[:200]} if reroll else {}), **({'approved': self.approved[:200]} if self.approved else {})})
            self._store(h, r)
        return r

    # ------------------------------------------------------------ кэш
    def _file(self, h):
        return os.path.join(self.cache, h[:2], h + '.json')

    def _cached(self, h):
        try:
            with open(self._file(h), encoding='utf-8') as f:
                return json.load(f)
        except (FileNotFoundError, ValueError):
            return None

    def _store(self, h, r):
        if not isinstance(r, dict):
            return   # ответ не JSON (сырой звук): инструмент хранит свой дубль сам, счёт дублей его всё равно знает
        f = self._file(h)
        os.makedirs(os.path.dirname(f), exist_ok=True)
        tmp = f + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as out:
            json.dump(r, out)
        os.replace(tmp, f)


# ---------------------------------------------------------------- сводка и поиск обходов
def status(film=None):
    rows = [r for r in journal_rows() if not film or r.get('film') == film]
    today = _now().date().isoformat()
    paid = [r for r in rows if not r.get('cached') and not r.get('refused') and not r.get('failed')]
    out = {
        'limits': {k: v for k, v in limits().items() if k in ('models', 'takesPerLine', 'charsPerOrder', 'charsPerDay', 'needsApprovedAnimation')},
        'orders': len(paid), 'chars': sum(int(r.get('chars') or 0) for r in paid),
        'today': sum(int(r.get('chars') or 0) for r in paid if str(r.get('time', '')).startswith(today)),
        'cached': sum(1 for r in rows if r.get('cached')), 'saved': sum(int(r.get('saved') or 0) for r in rows if r.get('cached')),
        'refused': [{'time': r.get('time'), 'tool': r.get('tool'), 'why': r.get('refused')} for r in rows if r.get('refused')][-8:],
        'byFilm': {},
        'machine': machine(),
    }
    for r in paid:
        f = out['byFilm'].setdefault(r.get('film') or '?', {'orders': 0, 'chars': 0, 'rerolls': 0})
        f['orders'] += 1
        f['chars'] += int(r.get('chars') or 0)
        f['rerolls'] += 1 if r.get('reroll') else 0
    return out


def scan():
    """файлы, которые ходят в ElevenLabs мимо ворот: упоминают api.elevenlabs.io и не подключают eleven_gate"""
    hits = []
    for top in ('series', 'studio'):
        for d, dirs, files in os.walk(os.path.join(PROJECT, top)):
            dirs[:] = [x for x in dirs if x not in ('node_modules', 'lib', 'lib-new', 'data', '.cache', '__pycache__', 'textures', 'render', 'scenes', 'voice', 'sounds')]
            for f in files:
                if not f.endswith(('.py', '.mjs', '.js', '.ts', '.sh')):
                    continue
                p = os.path.join(d, f)
                if os.path.abspath(p) == os.path.abspath(__file__):
                    continue
                try:
                    txt = open(p, encoding='utf-8', errors='replace').read()
                except OSError:
                    continue
                if 'api.elevenlabs.io' in txt and 'eleven_gate' not in txt:
                    paths = sorted(set(re.findall(r'/v1/[a-z\-]+', txt)))
                    hits.append((os.path.relpath(p, PROJECT).replace(os.sep, '/'), paths))
    return hits


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
    if cmd == 'status':
        film = sys.argv[sys.argv.index('--film') + 1] if '--film' in sys.argv else None
        s = status(film)
        if '--json' in sys.argv:
            print(json.dumps(s, ensure_ascii=False))
        else:
            L = s['limits']
            M = s['machine']
            print(f'машина: {M["title"]} ({M["id"]}); ' + ('заказ голосов с неё разрешён, журнал трат и суточный лимит считаются здесь' if M['voices'] else f'голоса с неё не заказываются (заказывает {", ".join(M["order"]) or "никто: нет машины с voices: true"}; studio/machines.json), журнал ниже только этой машины'))
            print(f'ElevenLabs: оплачено заказов {s["orders"]}, букв {s["chars"]} (сегодня {s["today"]} из {L["charsPerDay"]}); из кэша {s["cached"]} (сбережено {s["saved"]} букв)')
            for f, v in s['byFilm'].items():
                print(f'  {f}: заказов {v["orders"]}, букв {v["chars"]}, повторных дублей {v["rerolls"]}')
            for r in s['refused']:
                print(f'  отказ {r["time"]} ({r["tool"]}): {r["why"]}')
            print(f'лимиты: модель {", ".join(L["models"])}; дублей на реплику {L["takesPerLine"]}; букв за запуск {L["charsPerOrder"]}, за сутки {L["charsPerDay"]}; анимация должна быть одобрена: {"да" if L["needsApprovedAnimation"] else "нет"}')
    elif cmd == 'scan':
        hits = scan()
        for p, paths in hits:
            print(f'мимо ворот: {p} ({", ".join(paths) or "путь не найден"})')
        print('обращений мимо ворот нет' if not hits else f'файлов мимо ворот: {len(hits)}')
        sys.exit(3 if hits else 0)
    else:
        print(__doc__)
        sys.exit(2)
