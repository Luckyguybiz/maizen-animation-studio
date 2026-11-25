# Пляж после слияния движка 25.11.2026 (первая волна), одной командой:
#   python studio/tools/beach-calm-items.py            что будет изменено (ничего не пишет)
#   python studio/tools/beach-calm-items.py --apply    изменить три файла series/ep2-beach/tools
# 1) ep2lib.sway() без подскока, ep2lib.busy() держит одну позу (заметки владельца #150, #151, #169: «дрожат колени»,
#    «просто дёргаются»; движок больше не просит слушающего двигаться);
# 2) ep2lib.prop(): предмету игры, который лежит или летит сам, scale x16;
# 3) beach-props.py: лопаты и долька арбуза это предметы игры (держатся как в игре: заметки #133, #134, #176, #181, #182).
# После этого библиотека пляжа пересобирается в lib-new и подменяется:
#   node studio/tools/lib-swap.mjs --lib series/ep2-beach/lib
# Файлы аниматоров пляжа: применяет хозяин файлов или инженер по слову координатора. Без --apply ничего не пишется.
import os
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'series', 'ep2-beach', 'tools')
APPLY = '--apply' in sys.argv


def load(rel):
    p = os.path.join(ROOT, rel)
    b = open(p, 'rb').read()
    crlf = b.count(b'\r\n') > b.count(b'\n') / 2
    return p, b.decode('utf-8').replace('\r\n', '\n'), crlf


def save(p, s, crlf):
    print(('изменён: ' if APPLY else 'будет изменён: ') + os.path.relpath(p))
    if not APPLY:
        return
    if crlf:
        s = s.replace('\n', '\r\n')
    open(p, 'wb').write(s.encode('utf-8'))


def rep(s, old, new):
    if s.count(old) != 1:
        sys.exit(f'место не найдено (или уже изменено): {old[:70]!r}')
    return s.replace(old, new, 1)


# ---------------------------------------------------------------- ep2lib.py
p, s, crlf = load('ep2lib.py')
s = rep(s, '''def busy(a, b, t0, t1, step=0.5, face=None):
    """two poses in turn from t0 to t1 every `step` seconds: the engine's rule against a body standing idle"""
    out, t, k = [], t0, 0
    while t < t1 - 0.05:
        e = {'t': round(t, 2), 'pose': a if k % 2 == 0 else b}
        if face and k == 0:
            e['face'] = face
        out.append(e)
        t += step
        k += 1
    return out
''', '''def busy(a, b, t0, t1, step=0.5, face=None):
    """the body takes the pose `a` at t0 and holds it. Before 25.11.2026 this put two poses in turn every `step` seconds
    to pass the engine's rule against a body standing idle; on the screen it read as twitching (the owner, #151, #169:
    «они просто стоят на месте и просто дёргаются»). A body that listens or looks on is at rest for the engine now
    (its rules idle, still and frozen do not ask it to move), and work is shown by what is done: a thing that moves, an
    effect of the game, a step, a hand that goes to the thing. `b`, `t1` and `step` stay for the calls that name them."""
    e = {'t': round(t0, 2), 'pose': a}
    if face:
        e['face'] = face
    return [e]
''')
s = rep(s, "def sway(t0, t1, deg=3.0, every=0.9, lift=0.07):", "def sway(t0, t1, deg=3.0, every=0.9, lift=0.0):")
s = rep(s, "    back to where it stood, with a breath of a lift each time (in place of the engine's cycle «shake», which swings the\n    head ±30 degrees: the manager, 25.11, #114, #119, #121-#123)\"\"\"",
        "    back to where it stood (in place of the engine's cycle «shake», which swings the head ±30 degrees: the manager, 25.11,\n    #114, #119, #121-#123). Without the little lift of before (0.07 every 0.9 s): on the screen it was trembling knees\n    (the owner, 25.11, #150), and the engine no longer asks a body at rest to move\"\"\"")
s = rep(s, '''def prop(kind, at, **kw):
    p = {'kind': kind, 'at': [round(v, 3) for v in at]}
    for k, v in kw.items():
        p[k] = [round(x, 3) for x in v] if isinstance(v, (list, tuple)) else v
    return p
''', '''# the things that are items of the game in the library (beach-props.py, `item`): held, they are the game's own size
# whatever `scale` says; lying or flying by themselves they are one block at scale 1, where the cells of before were
# 16 to a block, so their `scale` is taken 16 times
ITEMS = {'spade', 'spade_gold', 'spade_wood'}


def prop(kind, at, **kw):
    p = {'kind': kind, 'at': [round(v, 3) for v in at]}
    for k, v in kw.items():
        p[k] = [round(x, 3) for x in v] if isinstance(v, (list, tuple)) else v
    if kind in ITEMS and 'hand' not in p and isinstance(p.get('scale'), (int, float)):
        p['scale'] = round(p['scale'] * 16, 3)
    return p
''')
save(p, s, crlf)

# ---------------------------------------------------------------- ext_lib.py
p, s, crlf = load('ext_lib.py')
s = rep(s, '''    # (the lift stays for now: the engine's rule idle counts it as the body's life; without it every standing hero is
    # «idle». The knees of #150 wait for the engineer's and the coordinator's decision on the norms)
    return ep2lib.sway(t0, t1)''', '''    # (decided 25.11.2026 by the coordinator on the owner's notes: ep2lib.sway has no lift any more, and the engine's
    # rules idle, still and frozen do not ask a body that listens or looks on to move)
    return ep2lib.sway(t0, t1)''')
save(p, s, crlf)

# ---------------------------------------------------------------- beach-props.py
p, s, crlf = load('beach-props.py')
s = rep(s, "PROPS['spade'] = {'cells': _gc.item_cells('iron_shovel'), 'hand': 90}\nPROPS['spade_gold'] = {'cells': _gc.item_cells('golden_shovel'), 'hand': 90}\nPROPS['spade_wood'] = {'cells': _gc.item_cells('wooden_shovel'), 'hand': 90}",
        "# items of the game (the engine holds them as the game does: its own display transforms, its size; 25.11.2026, the\n# owner: «лопату и все предметы должны держать как в майнкрафте»). Before: cells of the item's picture with 'hand': 90\nPROPS['spade'] = {'item': 'iron_shovel'}\nPROPS['spade_gold'] = {'item': 'golden_shovel'}\nPROPS['spade_wood'] = {'item': 'wooden_shovel'}")
save(p, s, crlf)

print('готово: теперь пересобери библиотеку пляжа в lib-new и подмени её (lib-swap.mjs)' if APPLY else 'проверено: все места найдены, ничего не записано; применить: --apply')
