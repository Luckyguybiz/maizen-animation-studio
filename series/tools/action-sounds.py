"""Звуки игры по действию (задача владельца №72, studio/night/2026-11-26-ideas-100.md; Монтажёр, 26.11.2026): шаги по
поверхности, приземление, падение, удар, брызги и плавание, бросок и ловля подставляются сами по действиям плана.
Звуки только из игры (кэш установленной игры, индекс как у series/ep2-beach/tools/auto-effects.mjs), копия кладётся в
series/<фильм>/sounds/<имя>.ogg.

    python series/tools/action-sounds.py <plan.json> [--world FILE] [--out FILE] [--id ID] [--preview FILE.mp4 --video SRC.mp4 [--as-is]]

План аниматора не меняется: итог пишется слоем монтажа series/<фильм>/edit/action-sounds/<id>.json
{plan, plan_sha, world, replace: [...], add: [...], summary}, и series/tools/cut.py при сборке монтажа кладёт его в
дорожку звуков источника (замены и добавки; лист устарел, если план сменился: plan_sha). С --preview пишет ролик сцены с
голосами и звуками без музыки для проверки на слух (через очередь: node studio/bin/gpu.mjs run ...).

Что ставится (время в плане, громкость в дБ; чего в плане уже нет рядом, ±0,3 с того же рода):
- шаги: у `walk` по шагу каждые 0,45 с (бег `run`: 0,3 с) по точкам пути; поверхность под ногой из мира сцены
  (series/<фильм>/world/*.json: блок сверху до высоты 2): песок step/sand, доски step/wood, трава и земля step/grass,
  камень, кварц и бетон step/stone, ковёр и шерсть step/cloth, гравий step/gravel, море (packed_ice) liquid/swim
  через шаг; дальше от камеры тише (как шаги движка). Если в плане на этом проходе уже есть шаги, свои не ставятся;
- приземление: `lift` от 0,5 до 1,5 блока шагом поверхности; от 1,5 падение damage/fallsmall (от 4 fallbig);
- падение позой (fall_forward, fall_back, lying_face_down, tip): damage/fallsmall, когда тело касается земли;
- удар (punch_r, kick_front): взмах entity/player/attack/strong, и damage/hit, если другой герой вздрагивает или
  падает в ближайшие 0,6 с; толчок (push_hands) только с такой реакцией: attack/knockback;
- брызги: эффект `splash` liquid/splash; поза плавания (swim_a, swim_b) liquid/swim;
- бросок и ловля: предмет летит (`to`, дуга или подъём, не звено цепочки): у героя на старте random/bow, на конце у
  героя на высоте руки random/pop (как подбор предмета в игре), в море liquid/splash, на земле шаг поверхности.
- храп: действие `do: snore` (спящий) звуком игры mob/fox/sleep раз в вдох, не поверх его же речи во сне; чих:
  после реплики, у которой «ACHOO» убран из текста (voice/lines.json, поле body_sound), mob/panda/sneeze; еда: укус
  (eat1) сразу после реплики, жевание (eat2) дважды перед ней, random/eat (voice/body-sounds.json).
- значки и реакции (заметка владельца №316): у `emote` (? ! идея лайк) и у эффектов пот, слёзы, злость, сердечки,
  пуф, головокружение, вспышка, искры, чары короткий звук игры точно в момент значка (note/bit, note/pling, note/bell,
  random/orb, block/beehive/drip, note/bass, note/icechime, random/fizz, note/xylobone, random/click, enchant, note/hat;
  таблицы ICON и REACT_FX), под репликой на 5 дБ тише, не чаще одного на 0,3 с;
- акула (плавник `fin`/`shark` плывёт по следу брызг, заметка владельца №315): на старте следа mob/dolphin/splash и
  пузыри block/bubble_column/upwards_ambient (0 и +3 дБ), по следу mob/dolphin/swim раз в 0,8 с (+5 дБ: в игре он на
  13 дБ тише гребка) и гребок liquid/swim между ними (-6 дБ); под репликой на 5 дБ тише. Прочие следы брызг: тихий гребок liquid/swim раз в 0,8 с (-15 дБ).
Замена: `block/sand/sand*` это не шаги, а фоновый шорох песка игры (8-9 с ветра); стоящие шагами, они заменяются на
step/sand того же времени и громкости (урок 26.11, общая причина передана инженеру).
"""
import glob
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
ASSETS = os.environ.get('MINECRAFT_ASSETS') or 'C:/Users/LUCKY/AppData/Roaming/PrismLauncher/assets'
B = 2.5            # студий в блоке
NEAR = 0.3         # звук того же рода ближе этого к событию: событие уже озвучено
STEP = {'walk': 0.45, 'run': 0.3}
COUNT = {'step/sand': 5, 'step/wood': 6, 'step/grass': 6, 'step/stone': 6, 'step/cloth': 4, 'step/gravel': 4, 'step/snow': 4,
         'liquid/swim': 18, 'liquid/splash': 2, 'entity/player/attack/strong': 6, 'entity/player/attack/knockback': 4,
         'damage/hit': 3, 'mob/fox/sleep': 5, 'mob/panda/sneeze': 3, 'random/eat': 3,
         'mob/dolphin/swim': 4, 'mob/dolphin/splash': 3, 'block/bubble_column/upwards_ambient': 5,
         'block/beehive/drip': 6, 'block/enchantment_table/enchant': 3}
FIN = re.compile(r'fin|shark')   # плавник над водой: акула плывёт (заметка владельца №315)
# значки и реакции (заметка владельца №316, 27.11.2026: «нет никакого короткого впопад звука»). Нотные стингеры
# (note/bit, pling, bell, bass, xylobone, hat, icechime, click), капля на пот и слёзы и fizz на «пуф» владелец по пробе
# назвал «странные неприятные звуки» (27.11, проба №2): убраны, таблицы пусты. На «?» и «!» без своей реплики рядом
# ставится короткий звук голосом самого героя (заметка №320), это реплика монтажа (edit/voice-add.json), не звук игры.
# Формат таблицы, если владелец скажет вернуть звук: {'question': ('звук игры', усиление дБ)}
ICON = {}
REACT_FX = {}
FALLS = ('fall_forward', 'fall_back', 'lying_face_down')
HITS = ('punch_r', 'kick_front')
REACT = ('flinch', 'fall_back', 'fall_forward', 'jolt_startle', 'lying_face_down', 'sit_dizzy', 'cower', 'scared_hands_up')
SWIM = ('swim_a', 'swim_b')
# бросок и ловля только с позой героя рядом (иначе это полёт сам по себе: птица, рыба, волна)
THROW = ('throw_up_r', 'hold_out_r', 'wind_up_r', 'kick_front', 'punch_r')
CATCH = ('hold_item_forward', 'hold_out_r', 'carry_front', 'hold_high', 'hold_up_trophy', 'reach_table', 'hands_up_small', 'scared_hands_up')
CREATURE = re.compile(r'chicken|fin|crab|duck|gull|bird|fish|squid|dolphin|turtle|bee|parrot|bat|cat|dog|wolf|fox|pig|cow|sheep|horse|villager|pillager|shark|frog|axolotl')


def rel(p):
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


# ---------------------------------------------------------------- звуки игры
_index = None


def game(name, sound_dir):
    """файл звука игры `name` (step/sand1) в папке звуков игры плана (audio.sources.game, иначе series/<фильм>/sounds);
    нет в папке: копия из кэша игры; нет в игре: None"""
    global _index
    out = os.path.join(sound_dir, *name.split('/')) + '.ogg'
    if os.path.exists(out):
        return out.replace(os.sep, '/')
    if _index is None:
        idx = os.path.join(ASSETS, 'indexes')
        files = sorted(glob.glob(os.path.join(idx, '*.json')), key=lambda f: (len(os.path.basename(f)), os.path.basename(f)))
        _index = {}
        for f in files:   # от старых к новым: новый индекс перекрывает
            _index.update(json.load(open(f, encoding='utf-8')).get('objects', {}))
    o = _index.get(f'minecraft/sounds/{name}.ogg')
    if not o:
        return None
    os.makedirs(os.path.dirname(out), exist_ok=True)
    shutil.copyfile(os.path.join(ASSETS, 'objects', o['hash'][:2], o['hash']), out)
    return out.replace(os.sep, '/')


def family(file):
    """род звука плана для сверки: step, swim, splash, hit, fall, catch, throw (или None)"""
    n = file.replace('\\', '/').split('/sounds/')[-1]
    n = re.sub(r'\d*\.ogg$', '', n)
    if n.startswith('step/') or n == 'block/sand/sand' or n.endswith('/step'):
        return 'step'
    if n == 'liquid/swim':
        return 'swim'
    if n.startswith('liquid/splash'):
        return 'splash'
    if n.startswith('entity/player/attack/') or n == 'damage/hit':
        return 'hit'
    if n.startswith('damage/fall'):
        return 'fall'
    if n == 'random/pop':
        return 'catch'
    if n == 'random/bow':
        return 'throw'
    if n == 'mob/fox/sleep':
        return 'snore'
    if n.startswith('mob/panda/sneeze') or n == 'mob/panda/pre_sneeze':
        return 'sneeze'
    if n in ('random/eat', 'random/burp'):
        return 'eat'
    return None


# ---------------------------------------------------------------- поверхность из мира сцены
NOT_FLOOR = re.compile(r'^(air|short_grass|tall_grass|dandelion|poppy|dead_bush|lantern|torch|.*_fence.*|.*_door.*|.*_sign.*|'
                       r'.*flower.*|.*_leaves|vine|.*sapling|fern|.*_button|.*_banner.*|redstone.*|.*_pane|.*glass_pane)$')


def kind_of(block):
    b = block.split('[')[0]
    if b in ('sand', 'red_sand', 'suspicious_sand'):
        return 'sand'
    if b.endswith(('_planks', '_slab', '_stairs', '_log', '_wood', 'barrel', 'bookshelf', 'crafting_table')) and not b.startswith(('stone', 'smooth_stone', 'sandstone', 'smooth_sandstone', 'quartz', 'smooth_quartz', 'cobblestone', 'brick')):
        return 'wood'
    if b in ('grass_block', 'dirt', 'coarse_dirt', 'podzol', 'dirt_path', 'moss_block', 'farmland', 'rooted_dirt', 'mud'):
        return 'grass'
    if b.endswith(('_carpet', '_wool')) or b in ('carpet', 'wool'):
        return 'cloth'
    if b == 'gravel':
        return 'gravel'
    if b in ('packed_ice', 'water', 'ice', 'blue_ice'):
        return 'water'
    if b.startswith('snow'):
        return 'snow'
    return 'stone'


class World:
    """блок сверху (до высоты 2 блока) в каждом столбце: из шагов постройки мира (ground, fill, set, path)"""

    def __init__(self, file):
        self.cols = {}
        w = json.load(open(file, encoding='utf-8'))
        for s in w.get('steps', []):
            if 'ground' in s:
                g = s['ground']
                x0, z0, x1, z1 = g['area']
                self._box(x0, 0, z0, x1, 0, z1, g.get('block', 'grass_block'))   # земля мира без блока: трава (как в движке)
            elif 'fill' in s:
                x0, y0, z0, x1, y1, z1 = s['fill']
                self._box(x0, y0, z0, x1, y1, z1, s['block'])
            elif 'set' in s:
                x, y, z = s['set']
                self._box(x, y, z, x, y, z, s['block'])
            elif 'path' in s:
                p = s['path']
                half = max(0, (p.get('width', 2) - 1) / 2)   # ширина и блок дорожки по умолчанию как в движке (blocky-scene.ts)
                pts = p['points']
                for (ax, az), (bx, bz) in zip(pts, pts[1:]):
                    n = int(max(abs(bx - ax), abs(bz - az))) + 1
                    for k in range(n + 1):
                        x, z = ax + (bx - ax) * k / n, az + (bz - az) * k / n
                        self._box(math.floor(x - half), 0, math.floor(z - half), math.floor(x + half), 0, math.floor(z + half), p.get('block', 'dirt_path'))

    def _box(self, x0, y0, z0, x1, y1, z1, block):
        y0, y1 = max(min(y0, y1), -1), min(max(y0, y1), 2)
        if y0 > y1:
            return
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for z in range(min(z0, z1), max(z0, z1) + 1):
                col = self.cols.setdefault((x, z), {})
                for y in range(y0, y1 + 1):
                    col[y] = block

    def under(self, x, z):
        """род поверхности под точкой (студии): sand, wood, grass, stone, cloth, gravel, water, snow"""
        col = self.cols.get((math.floor(x / B), math.floor(z / B)))
        if not col:
            return 'sand'
        for y in sorted(col, reverse=True):
            if not NOT_FLOOR.match(col[y].split('[')[0]):
                return kind_of(col[y])
        return 'sand'


SOUND_OF = {'sand': 'step/sand', 'wood': 'step/wood', 'grass': 'step/grass', 'stone': 'step/stone', 'cloth': 'step/cloth',
            'gravel': 'step/gravel', 'snow': 'step/snow', 'water': 'liquid/swim'}


# ---------------------------------------------------------------- события плана
def plan_sha(p):
    return hashlib.sha1(json.dumps([[s.get('dur'), s.get('actors'), s.get('props'), s.get('fx')] for s in p['shots']], sort_keys=True).encode()).hexdigest()[:16]


def along(start, pts, u):
    """точка на ломаной start -> pts при доле пути u"""
    path = [list(start)] + [list(p[:2]) for p in pts]
    segs = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:])]
    total = sum(segs)
    if total < 1e-9:
        return path[-1]
    d = u * total
    for i, L in enumerate(segs):
        if d <= L or i == len(segs) - 1:
            f = min(1.0, d / L) if L > 1e-9 else 1.0
            a, b = path[i], path[i + 1]
            return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f]
        d -= L
    return path[-1]


def quieter(cam, x, z):
    """шаги дальше от камеры тише (как footfalls движка: -20 lg(d/12), не больше 14 дБ)"""
    eye = (cam or {}).get('eye')
    if not eye:
        return 0.0
    far = math.hypot(x - eye[0], 1.0 - eye[1], z - eye[2])
    return -min(14.0, 20 * math.log10(max(1.0, far / 12)))


def line_spans(p):
    """(кто, начало, конец) каждой реплики плана: конец по длине дубля (wav), без дубля по числу букв"""
    import wave
    out = []
    for ln in p.get('lines', []):
        d = None
        v = ln.get('voice')
        if v and os.path.exists(v):
            try:
                with wave.open(v) as w:
                    d = w.getnframes() / w.getframerate()
            except (wave.Error, OSError):
                d = None
        if ln.get('stop') is not None:
            d = min(d or ln['stop'], ln['stop'])
        out.append((ln.get('who'), ln['t'], ln['t'] + (d if d is not None else 0.4 + 0.06 * len(ln.get('text', '')))))
    return out


def body_lines(film_dir):
    """реплики, у которых звук тела убран из текста и ставится звуком (voice/lines.json, поле body_sound): текст -> род"""
    out = {}
    if not film_dir:
        return out
    # свой лист монтажёра (voice/body-sounds.json: id, who, text, text_was, sound), он не переписывается постановкой;
    # реплика узнаётся и по новому тексту, и по прежнему (сборка аниматора могла вернуть прежний)
    f = os.path.join(film_dir, 'voice', 'body-sounds.json')
    if os.path.exists(f):
        for l in json.load(open(f, encoding='utf-8')).get('lines', []):
            for t in (l.get('text'), l.get('text_was')):
                if t:
                    out[(l.get('who'), t)] = l.get('sound', 'snore')
    f = os.path.join(film_dir, 'voice', 'lines.json')
    if os.path.exists(f):
        for l in json.load(open(f, encoding='utf-8')):
            b = l.get('body_sound') or ''
            if b:
                for t in (l.get('text'), l.get('text_was')):
                    if t:
                        out.setdefault((l.get('who'), t), 'sneeze' if 'чих' in b or 'sneeze' in b else 'snore')
    return out


TAKES = {'ep2-beach': 'E:/ai-voice/work/ep2-11labs'}   # дубли реплик монтажа (как VOICE_ADD_DIR в cut.py)


def montage_spans(p, film_dir):
    """(кто, начало, конец) реплик монтажа этого плана с готовым дублем (edit/voice-add.json, заметки №319, №320):
    храп не ложится поверх сонного бормотания, звуки под ними тише"""
    import wave
    if not film_dir:
        return []
    f = os.path.join(film_dir, 'edit', 'voice-add.json')
    if not os.path.exists(f):
        return []
    sid, out = str(p.get('id', '')).split('-')[-1], []
    for x in json.load(open(f, encoding='utf-8')):
        take = x.get('take') or os.path.join(TAKES.get(os.path.basename(film_dir), ''), f'{x["id"]}.wav')
        if x.get('src') != sid or not os.path.exists(take):
            continue
        try:
            with wave.open(take) as w:
                out.append((x['who'], x['t'], x['t'] + w.getnframes() / w.getframerate()))
        except (wave.Error, OSError):
            continue
    return out


def events(p, world, film_dir=None):
    """события действий плана: (t плана, род, имя звука или род поверхности, громкость, почему)"""
    out, T = [], 0.0
    spans = line_spans(p) + montage_spans(p, film_dir)
    talking = lambda who, t: any(w == who and a - 0.3 <= t <= b + 0.2 for w, a, b in spans)
    # чих: после реплики «Ah... ah...», у которой чих убран из текста (lines.json body_sound)
    body = body_lines(film_dir)
    for ln, (w, a, b) in zip(p.get('lines', []), spans):
        kind = body.get((ln.get('who'), ln.get('text')))
        if kind == 'sneeze':
            out.append((round(b + 0.05, 3), 'sneeze', 'mob/panda/sneeze', -6.0, f'{w}: чих (звук игры вместо «ACHOO»)'))
        elif kind == 'eat1':
            # укус сразу после реплики («Aaand...» и хрум): звук игры вместо слова «CHOMP»
            out.append((round(b + 0.08, 3), 'eat', 'random/eat', -6.0, f'{w}: укус (звук игры вместо слова)'))
        elif kind == 'eat2':
            # жевание дважды перед репликой («Mmm... So much cake!»), если там не говорит другой; иначе сразу после неё
            free = not any(o is not ln and a - 0.9 < y and x < a for o, (_, x, y) in zip(p.get('lines', []), spans))
            for k, u in enumerate((a - 0.75, a - 0.4) if free and a >= 0.8 else (b + 0.1, b + 0.45)):
                out.append((round(u, 3), 'eat', 'random/eat', -7.0, f'{w}: жуёт (звук игры вместо слова «chew»)'))
    for si, sh in enumerate(p['shots']):
        dur, cam, off = sh['dur'], sh.get('cam') or {}, (sh.get('at') or [0, 0, 0])
        actors = sh.get('actors') or {}
        inside = lambda t: -1e-6 <= t < dur - 0.02
        poses = {}   # кто какую позу принимает когда (для реакций на удар)
        for on, a in actors.items():
            for x in a.get('act', []) or []:
                if isinstance(x.get('pose'), str):
                    poses.setdefault(on, []).append((x.get('t', 0.0), x['pose']))
        for on, a in actors.items():
            pl = a.get('place') or [0, 0, 0]
            pos = [pl[0] + off[0], pl[1] + (off[2] if len(off) > 2 else 0)]
            pose = a.get('pose', '')
            acts = sorted(a.get('act', []) or [], key=lambda x: x.get('t', 0.0))
            for x in acts:
                t = x.get('t', 0.0)
                if 'walk' in x and isinstance(x['walk'], list) and x['walk']:
                    d = x.get('dur', 1.0)
                    gait = 'run' if x.get('run') or x.get('gait') == 'run' else 'walk'
                    every = STEP[gait]
                    wk = [x['walk']] if not isinstance(x['walk'][0], (list, tuple)) else x['walk']   # одна точка [x, z] тоже путь (v05b вампиров, 01.12)
                    pts = [[q[0] + off[0], q[1] + (off[2] if len(off) > 2 else 0)] for q in wk]
                    n = max(1, int(d / every))
                    steps = []
                    for k in range(n):
                        u = (k + 0.5) / n
                        tt = t + u * d
                        if not inside(tt):
                            continue
                        q = along(pos, pts, u)
                        kind = world.under(q[0], q[1]) if world else 'sand'
                        if kind == 'water' and k % 2:
                            continue
                        steps.append((round(T + tt, 3), 'swim' if kind == 'water' else 'step', SOUND_OF[kind],
                                      round((-12 if gait == 'run' else -14) + quieter(cam, q[0], q[1]), 1), f'{on}: {"бег" if gait == "run" else "шаг"} по {kind}, пл.{si + 1}'))
                    out.append(('walk', round(T + t, 3), round(T + min(dur, t + d), 3), steps))
                    pos = pts[-1]
                if isinstance(x.get('lift'), (int, float)) and x['lift'] >= 0.5 and 'walk' not in x:
                    land = t + x.get('dur', 0.22)
                    if inside(land):
                        kind = world.under(*pos) if world else 'sand'
                        if x['lift'] >= 1.5:
                            out.append((round(T + land, 3), 'fall', 'damage/fallbig' if x['lift'] >= 4 else 'damage/fallsmall', -8.0, f'{on}: приземление с {x["lift"]:g} бл., пл.{si + 1}'))
                        else:
                            out.append((round(T + land, 3), 'step', SOUND_OF[kind], -10.0, f'{on}: приземление на {kind}, пл.{si + 1}'))
                ps = x.get('pose') if isinstance(x.get('pose'), str) else None
                if ps and ps != pose:
                    if ps in FALLS or x.get('tip') is not None:
                        hit = t + min(0.45, x.get('dur', 0.35))
                        if inside(hit):
                            out.append((round(T + hit, 3), 'fall', 'damage/fallsmall', -9.0, f'{on}: падает ({ps}), пл.{si + 1}'))
                    if ps in HITS or ps == 'push_hands':
                        at = t + 0.12
                        react = [(tt, o, pp) for o, lst in poses.items() if o != on for tt, pp in lst if pp in REACT and at - 0.05 <= tt <= at + 0.6]
                        if ps in HITS and inside(at):
                            out.append((round(T + at, 3), 'hit', 'entity/player/attack/strong', -8.0, f'{on}: удар ({ps}), пл.{si + 1}'))
                        if react:
                            tt, o, pp = min(react)
                            if inside(tt):
                                if ps == 'push_hands':
                                    out.append((round(T + at, 3), 'hit', 'entity/player/attack/knockback', -9.0, f'{on}: толкает {o}, пл.{si + 1}'))
                                out.append((round(T + tt, 3), 'hit', 'damage/hit', -9.0, f'{o}: получил ({pp}), пл.{si + 1}'))
                    if ps in SWIM and inside(t):
                        out.append((round(T + t, 3), 'swim', 'liquid/swim', -13.0, f'{on}: гребок ({ps}), пл.{si + 1}'))
                    pose = ps
                if x.get('do') == 'snore':
                    # храп звуком игры (mob/fox/sleep), раз в вдох (ddur, не чаще 1,6 с) до конца плана; не поверх
                    # его же речи во сне
                    every, u = max(1.6, float(x.get('ddur', 2.0))), t + 0.2
                    while inside(u):
                        if not talking(on, T + u):
                            out.append((round(T + u, 3), 'snore', 'mob/fox/sleep', -13.0 + quieter(cam, *pos) / 2, f'{on}: храп, пл.{si + 1}'))
                        u += every
        # брызги: одиночные это всплеск; цепочка (3 и больше, промежутки меньше 0,6 с: след плывущего) это тихие гребки
        # раз в 0,8 с
        ts = sorted(fx.get('t', 0.0) for fx in sh.get('fx', []) or [] if fx.get('type') == 'splash')
        runs, cur = [], []
        for t in ts:
            if cur and t - cur[-1] >= 0.6:
                runs.append(cur)
                cur = []
            cur.append(t)
        if cur:
            runs.append(cur)
        # акула: плавник (props fin, shark) плывёт по следу брызг: заметно громче и гуще тихих гребков (заметка владельца
        # №315, 27.11.2026: начало пляжа «слишком тихое», «добавить звуки плавания акулы»). На старте следа плеск
        # mob/dolphin/splash и пузыри block/bubble_column, по следу рывок mob/dolphin/swim раз в 0,8 с и между ними
        # гребок liquid/swim; под чужой репликой на 5 дБ тише. Громкость по самим файлам: звуки дельфина и пузырей в игре
        # на 8-14 дБ тише гребка (средняя -33 дБ против -20), поэтому им усиление, гребку -6 вместо прежних -15
        shark = any(FIN.search(str(pr.get('kind', ''))) and pr.get('to') for pr in sh.get('props') or [])
        anyone = lambda t: any(a - 0.1 <= T + t <= b + 0.1 for _, a, b in spans)
        for r in runs:
            if len(r) >= 3 and shark:
                q = lambda t: -5.0 if anyone(t) else 0.0
                if inside(r[0]):
                    out.append((round(T + r[0], 3), 'shark', 'mob/dolphin/splash', 0.0 + q(r[0]), f'акула: плеск плавника, пл.{si + 1}'))
                    out.append((round(T + r[0] + 0.05, 3), 'bubble', 'block/bubble_column/upwards_ambient', 3.0 + q(r[0]),
                                f'акула: пузыри под плавником, пл.{si + 1}'))
                t = r[0]
                while t <= r[-1] + 1e-6:
                    if inside(t):
                        out.append((round(T + t, 3), 'shark', 'mob/dolphin/swim', 5.0 + q(t), f'акула плывёт, пл.{si + 1}'))
                    if inside(t + 0.4) and t + 0.4 <= r[-1] + 0.2:
                        out.append((round(T + t + 0.4, 3), 'swim', 'liquid/swim', -6.0 + q(t + 0.4), f'акула: гребок, пл.{si + 1}'))
                    t += 0.8
            elif len(r) >= 3:
                t = r[0]
                while t <= r[-1] + 1e-6:
                    if inside(t):
                        out.append((round(T + t, 3), 'swim', 'liquid/swim', -15.0, f'плывёт (след брызг), пл.{si + 1}'))
                    t += 0.8
            else:
                for t in r:
                    if inside(t):
                        out.append((round(T + t, 3), 'splash', 'liquid/splash', -9.0, f'брызги, пл.{si + 1}'))
        # значки (emote: ? ! идея лайк) и реакции (пот, слёзы, злость, сердечки, пуф, головокружение, вспышка, искры,
        # чары): короткий звук игры точно в момент значка (заметка владельца №316); удар (crit) озвучен ударом
        for x in sh.get('fx') or []:
            ty, tt = x.get('type'), x.get('t', 0.0)
            snd = ICON.get(x.get('icon')) if ty == 'emote' else REACT_FX.get(ty)
            if snd and inside(tt):
                out.append((round(T + tt, 3), 'icon', snd[0], snd[1] - (5.0 if anyone(tt) else 0.0),
                            f'{x.get("on", "")}: значок {x.get("icon") or ty}, пл.{si + 1}'))
        # полёт предмета: старт у героя бросок, конец у героя ловля, иначе падение в воду или на землю
        props = sh.get('props') or []
        for pr in props:
            if 'to' not in pr:
                continue
            a0, b0 = pr.get('at') or [0, 0, 0], pr['to']
            tm, d = pr.get('tm', 0.0), pr.get('dur', 0.4)
            flies = (abs(pr.get('arc', 0) or 0) >= 0.3 or abs(b0[1] - a0[1]) >= 1.0) and d >= 0.2
            if not flies or CREATURE.search(str(pr.get('kind', ''))):
                continue
            chained_in = any(q is not pr and q.get('kind') == pr.get('kind') and q.get('to') == a0 for q in props)
            chained_out = any(q is not pr and q.get('kind') == pr.get('kind') and q.get('at') == b0 and abs(q.get('tm', 0.0) - (tm + d)) < 0.05 for q in props)

            def near(pt, want, t0, t1):
                """герой не дальше 3 студий от точки, у которого в [t0, t1] поза из want (или такая поза с начала плана)"""
                best = None
                for o, a in actors.items():
                    pl = a.get('place') or [0, 0, 0]
                    dd = math.hypot(pt[0] - pl[0] - off[0], pt[2] - pl[1] - (off[2] if len(off) > 2 else 0))
                    posed = any(pp in want and t0 <= tt <= t1 for tt, pp in poses.get(o, [])) or (a.get('pose') in want and t0 <= 0.5)
                    if dd <= 3.0 and posed and (best is None or dd < best[0]):
                        best = (dd, o)
                return best and best[1]

            who = near(a0, THROW, tm - 0.5, tm + 0.2)
            if not chained_in and who and inside(tm):
                out.append((round(T + tm, 3), 'throw', 'random/bow', -12.0, f'{who}: бросает {pr.get("kind")}, пл.{si + 1}'))
            end = tm + d
            if not chained_out and inside(end):
                catcher = near(b0, CATCH, end - 0.4, end + 0.4) if b0[1] >= 1.0 else None
                if catcher:
                    out.append((round(T + end, 3), 'catch', 'random/pop', -10.0, f'{catcher}: ловит {pr.get("kind")}, пл.{si + 1}'))
                elif who or b0[1] < a0[1] - 1.0:
                    # на землю или в воду падает брошенное или падающее вниз (растущая куча, взлёт: не падение)
                    kind = world.under(b0[0], b0[2]) if world else 'sand'
                    if kind == 'water':
                        out.append((round(T + end, 3), 'splash', 'liquid/splash', -10.0, f'{pr.get("kind")} падает в воду, пл.{si + 1}'))
                    else:
                        out.append((round(T + end, 3), 'step', SOUND_OF[kind], -12.0, f'{pr.get("kind")} падает на {kind}, пл.{si + 1}'))
        T += dur
    return out


def build(plan_file, world_file=None, film_dir=None):
    p = json.load(open(plan_file, encoding='utf-8'))
    world = World(world_file) if world_file else None
    # звуки игры кладутся туда, где их ищет движок для этого плана (проверка «звук не из игры»)
    sound_dir = (((p.get('audio') or {}).get('sources') or {}).get('game')) or os.path.join(film_dir, 'sounds')
    cues = (p.get('audio') or {}).get('cues', [])
    # 1. замена: фоновый шорох песка, стоящий шагами, на шаг по песку
    replace, have = [], []
    for i, c in enumerate(cues):
        m = re.search(r'block/sand/sand(\d+)\.ogg$', c['file'].replace('\\', '/'))
        if m:
            f = game(f'step/sand{(int(m.group(1)) - 1) % COUNT["step/sand"] + 1}', sound_dir)
            replace.append({'i': i, 't': c['t'], 'from': c['file'], 'to': f, 'gain': c.get('gain', 0), 'why': 'block/sand/sand: шорох песка 8-9 с, не шаг'})
        have.append((c['t'], family(c['file'])))
    # 2. добавки: чего нет рядом
    add, made, k = [], {}, {}

    def nth(name):
        if name in COUNT:
            k[name] = k.get(name, 0) + 1
            return f'{name}{(k[name] * 7) % COUNT[name] + 1}' if COUNT[name] > 2 else (name if k[name] % 2 else f'{name}2')
        return name

    def present(t, fam, win=NEAR):
        return any(f == fam and abs(tt - t) <= win for tt, f in have) or any(f == fam and abs(tt - t) <= win for tt, f in made.get(fam, []))

    engine_steps = bool((p.get('audio') or {}).get('steps'))   # шаги считает движок (эпизод 1): своих не ставим
    for e in events(p, world, film_dir):
        if e[0] == 'walk':
            _, t0, t1, steps = e
            if engine_steps:
                continue
            # шаги этого прохода уже стоят в плане (хоть половина): свои не ставятся
            planned = sum(1 for tt, f in have if f == 'step' and t0 - 0.05 <= tt <= t1 + 0.05)
            if steps and planned >= max(1, len(steps) // 2):
                continue
            for t, fam, name, gain, why in steps:
                if present(t, fam, 0.12):
                    continue
                f = game(nth(name), sound_dir)
                if f:
                    add.append({'t': t, 'file': f, 'gain': gain, 'why': why})
                    made.setdefault(fam, []).append((t, fam))
            continue
        t, fam, name, gain, why = e
        if present(t, fam) or (engine_steps and fam == 'step' and name.startswith('step/')):
            continue
        f = game(nth(name), sound_dir)
        if f:
            add.append({'t': t, 'file': f, 'gain': gain, 'why': why})
            made.setdefault(fam, []).append((t, fam))
    add.sort(key=lambda c: c['t'])
    summary = {}
    for c in add:
        key = c['why'].split(':', 1)[-1].split(',')[0].strip().split(' (')[0]
        summary[key] = summary.get(key, 0) + 1
    return p, {'plan': os.path.relpath(plan_file, ROOT).replace(os.sep, '/'), 'plan_sha': plan_sha(p),
               'world': os.path.relpath(world_file, ROOT).replace(os.sep, '/') if world_file else None,
               'made': time.strftime('%Y-%m-%d %H:%M'), 'replace': replace, 'add': add,
               'summary': {'заменено block/sand на шаг': len(replace), 'добавлено': len(add), 'по родам': summary}}


def apply(cues, layer):
    """звуки плана с заменами и добавками слоя монтажа (для cut.py)"""
    out = [dict(c) for c in cues]
    for r in layer.get('replace', []):
        if r['i'] < len(out) and abs(out[r['i']]['t'] - r['t']) < 1e-3:
            out[r['i']]['file'] = r['to']
    return sorted(out + [{'t': c['t'], 'file': c['file'], 'gain': c['gain']} for c in layer.get('add', [])], key=lambda c: c['t'])


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith('--'):
        raise SystemExit(__doc__)
    plan_file = rel(a[0])
    m = re.search(r'[\\/]series[\\/]([^\\/]+)[\\/]', os.path.abspath(plan_file))
    film = m.group(1) if m else None
    film_dir = os.path.join(ROOT, 'series', film) if film else os.path.dirname(plan_file)
    world_file = rel(a[a.index('--world') + 1]) if '--world' in a else None
    if not world_file:
        worlds = glob.glob(os.path.join(film_dir, 'world', '*.json'))
        world_file = worlds[0] if len(worlds) == 1 else None
    sid = a[a.index('--id') + 1] if '--id' in a else os.path.basename(os.path.dirname(plan_file)) if os.path.basename(plan_file) == 'plan.json' else os.path.splitext(os.path.basename(plan_file))[0]
    out = rel(a[a.index('--out') + 1]) if '--out' in a else os.path.join(film_dir, 'edit', 'action-sounds', f'{sid}.json')
    p, layer = build(plan_file, world_file, film_dir)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(layer, open(out, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    s = layer['summary']
    print(f'{sid}: мир {layer["world"] or "нет (поверхность песок)"}; заменено block/sand на шаг: {s["заменено block/sand на шаг"]}, добавлено звуков: {s["добавлено"]}')
    for k_, v in sorted(s['по родам'].items(), key=lambda kv: -kv[1]):
        print(f'  {v:4d}  {k_}')
    print('слой монтажа:', out)
    if '--preview' in a:
        # --as-is: тот же ролик со звуками плана как есть (для сравнения на слух «было / стало»)
        use = {'replace': [], 'add': []} if '--as-is' in a else layer
        preview(p, use, sid + ('-as-is' if '--as-is' in a else ''), rel(a[a.index('--video') + 1]), rel(a[a.index('--preview') + 1]))


def preview(p, layer, sid, video, out):
    """ролик сцены с голосами и звуками слоя (без музыки) для проверки на слух: дорожки собирает cut.stems"""
    import importlib.util
    spec = importlib.util.spec_from_file_location('cut', os.path.join(HERE, 'cut.py'))
    cut = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cut)
    cache = os.path.join(os.path.dirname(out), 'cache')
    os.makedirs(cache, exist_ok=True)
    src = {'id': f'{sid}-preview', 'video': video, 'plan': p, 'dur': cut.probe_dur(video), 'stems': None, 'actions': layer}
    st = cut.stems(src, cache)
    tmp = out + '.tmp.mp4'
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-i', video, '-i', st['voices'], '-i', st['cues'], '-filter_complex',
                    '[1:a][2:a]amix=inputs=2:normalize=0[a]', '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', tmp], check=True)
    os.replace(tmp, out)
    print('проба на слух:', out)


if __name__ == '__main__':
    main()
