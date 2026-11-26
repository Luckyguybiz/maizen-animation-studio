"""Кто идёт по морю (правка владельца 26.11.2026, #304: «идут по воде, когда должны были запрыгнуть в воду и плыть»;
#303: «висит над водой»). Море пляжа для движка это твёрдые блоки (packed_ice, верх на высоте SEA_Y), и проверка движка
видит на нём обычную ходьбу: названий блоков она не знает. Здесь это видно по плану и миру сцены.

    python series/ep2-beach/tools/sea-walk.py [part8b x12 ...]      без имён: все сцены scenes/film-order.txt

Что считается: герой плана стоит, идёт, бежит или лежит в позе плавания над клеткой моря на высоте его поверхности
(у place нет четвёртого числа глубже -0,5) дольше 0,3 с подряд, вне своего прыжка (lift от 0,3 блока: пока он в
воздухе). Тело в воде ставится глубиной: place [x, z, поворот, -1.9] по пояс (как part8s план 10), для плывущего глубже,
с отметками wall и ground и причиной. Высоту внутри плана сменить нельзя: вход в воду это склейка (прыжок с брызгами,
следующий план уже в воде).
Не считается: кого несут (holds), кто за кадром плана по смыслу сцены здесь не проверяется: строка это повод посмотреть
кадр. Код выхода 1, если строки есть. Мир: series/ep2-beach/world/beach.json (тот же разбор, что у
series/tools/action-sounds.py).
"""
import importlib.util
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
EP = os.path.dirname(HERE)
ROOT = os.path.dirname(os.path.dirname(EP))
spec = importlib.util.spec_from_file_location('action_sounds', os.path.join(ROOT, 'series', 'tools', 'action-sounds.py'))
AS = importlib.util.module_from_spec(spec)
spec.loader.exec_module(AS)

DEEP = -0.5      # глубже этого тело в воде
LEAST = 0.3      # с подряд
STEP = 0.1
JUMP = 0.3       # lift от этой высоты (блоки): прыжок, тело в воздухе по своей воле


def track(actor, dur):
    """место героя по времени плана: [(t, x, z)] шагом STEP (place, walk по точкам, move сдвигом)"""
    place = actor.get('place') or [0, 0, 0]
    x, z = place[0], place[1]
    segs = []   # (t0, t1, x0, z0, x1, z1)
    for a in sorted(actor.get('act') or [], key=lambda q: q.get('t', 0)):
        t0 = a.get('t', 0)
        if isinstance(a.get('walk'), list) and a['walk']:
            pts = [p for p in a['walk'] if isinstance(p, list) and len(p) >= 2]
            d = a.get('dur') or max(0.4, 0.4 * len(pts))
            cur = (x, z)
            lens = [math.hypot(p[0] - q[0], p[1] - q[1]) for q, p in zip([cur] + pts[:-1], pts)]
            total = sum(lens) or 1.0
            t = t0
            for p, ln in zip(pts, lens):
                t1 = t + d * ln / total
                segs.append((t, t1, cur[0], cur[1], p[0], p[1]))
                cur, t = (p[0], p[1]), t1
            x, z = cur
        elif isinstance(a.get('move'), list) and len(a['move']) >= 2:
            d = a.get('dur') or 0.4
            segs.append((t0, t0 + d, x, z, x + a['move'][0], z + a['move'][1]))
            x, z = x + a['move'][0], z + a['move'][1]
    out, t = [], 0.0
    px, pz = place[0], place[1]
    while t < dur + 1e-6:
        for (a0, a1, x0, z0, x1, z1) in segs:
            if t >= a1:
                px, pz = x1, z1
            elif t >= a0:
                u = (t - a0) / max(a1 - a0, 1e-6)
                px, pz = x0 + (x1 - x0) * u, z0 + (z1 - z0) * u
                break
        out.append((round(t, 2), px, pz))
        t += STEP
    return out


def pose_at(actor, t):
    name = actor.get('pose') or ''
    for a in sorted(actor.get('act') or [], key=lambda q: q.get('t', 0)):
        if isinstance(a.get('pose'), str) and a.get('t', 0) <= t + 1e-6:
            name = a['pose']
    return name


def in_jump(actor, t):
    return any(isinstance(a.get('lift'), (int, float)) and a['lift'] >= JUMP and a.get('t', 0) - 0.05 <= t <= a.get('t', 0) + (a.get('dur') or 0.22) + 0.1
               for a in actor.get('act') or [])


def check(sid, world):
    plan = json.load(open(os.path.join(EP, 'scenes', sid, 'plan.json'), encoding='utf-8'))
    lines = []
    for n, shot in enumerate(plan['shots'], 1):
        at = shot.get('at') or [0, 0, 0, 0]
        carried = {h for a in shot.get('actors', {}).values() for h in (a.get('holds') or [])}
        for who, actor in shot.get('actors', {}).items():
            place = actor.get('place') or [0, 0, 0]
            if who in carried or (len(place) > 3 and place[3] <= DEEP) or actor.get('hidden') or actor.get('visible') is False:
                continue
            run, best = [], []
            for t, x, z in track(actor, shot['dur']):
                on = world.under(at[0] + x, at[2] + z) == 'water' and not in_jump(actor, t)
                if on:
                    run.append(t)
                else:
                    if len(run) > len(best):
                        best = run
                    run = []
            if len(run) > len(best):
                best = run
            if best and best[-1] - best[0] + STEP >= LEAST - 1e-6:
                pose = pose_at(actor, best[len(best) // 2])
                how = 'лежит в позе плавания над водой' if pose.startswith(('swim', 'tread')) else 'идёт по воде' if any(a.get('walk') or a.get('move') for a in actor.get('act') or []) else 'стоит на воде'
                lines.append(f'sea {who}: план {n}, {best[-1] - best[0] + STEP:.1f} с {how} (с {best[0]:.1f} с плана, поза {pose}): в воде тело ставится глубиной, place [x, z, поворот, -1.9]; вход в воду склейкой')
    return lines


def selftest(world):
    """регрессия по правкам #303 и #304: на клетке моря стоящий, идущий и лежащий в позе плавания названы; тот, кто в
    воде глубиной, кто прыгает и кто на песке, нет"""
    sea = next(((x, z) for z in range(-30, -200, -5) for x in range(-100, 101, 25) if world.under(x, z) == 'water' and world.under(x, z - 10) == 'water'), None)
    sand = next(((x, z) for z in range(30, -14, -2) for x in (0, 40, -40) if world.under(x, z) == 'sand'), None)
    assert sea and sand, 'в мире пляжа не нашлось клетки моря или песка'
    cases = {
        'идёт по морю (#304)': ({'place': [sea[0], sea[1], 0], 'pose': 'run_happy', 'act': [{'t': 0, 'walk': [[sea[0], sea[1] - 8]], 'dur': 1.5, 'run': True}]}, True),
        'лежит в позе плавания на поверхности (#303)': ({'place': [sea[0], sea[1], 0], 'pose': 'swim_a', 'act': [{'t': 0.2, 'move': [0, -4], 'dur': 1.0}]}, True),
        'в воде по пояс': ({'place': [sea[0], sea[1], 0, -1.9], 'pose': 'swim_a', 'act': [{'t': 0.2, 'move': [0, -4], 'dur': 1.0}]}, False),
        'прыжок над водой': ({'place': [sea[0], sea[1], 0], 'pose': 'jump', 'act': [{'t': 0, 'lift': 1.5, 'dur': 2.0}]}, False),
        'на песке': ({'place': [sand[0], sand[1], 0], 'pose': 'run_happy', 'act': [{'t': 0, 'move': [2, 0], 'dur': 1.0}]}, False),
    }
    bad = 0
    for name, (actor, want) in cases.items():
        run = [t for t, x, z in track(actor, 2.0) if world.under(x, z) == 'water' and not in_jump(actor, t)]
        deep = len(actor['place']) > 3 and actor['place'][3] <= DEEP
        got = (not deep) and bool(run) and (max(run) - min(run) + STEP >= LEAST - 1e-6)
        print(('да ' if got == want else 'НЕТ ') + name + (': названо' if got else ': не названо'))
        bad += got != want
    print(f'самопроверка: {"все " + str(len(cases)) + " случаев верны" if not bad else str(bad) + " неверно"}')
    sys.exit(1 if bad else 0)


def main():
    if '--selftest' in sys.argv:
        selftest(AS.World(os.path.join(EP, 'world', 'beach.json')))
    order = [l.strip() for l in open(os.path.join(EP, 'scenes', 'film-order.txt'), encoding='utf-8') if l.strip() and not l.startswith('#')]
    ids = [a for a in sys.argv[1:] if not a.startswith('--')] or order
    world = AS.World(os.path.join(EP, 'world', 'beach.json'))
    total = 0
    for sid in ids:
        lines = check(sid, world)
        total += len(lines)
        for l in lines:
            print(f'{sid}: {l}')
    print(f'итого: сцен {len(ids)}, строк {total}')
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
