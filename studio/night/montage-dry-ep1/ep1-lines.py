# Episode 1, the lines of the film plan: letters, what the ElevenLabs gate would refuse (its own text_check, no request
# is made), the words that are sounds of a body, what of it was already ordered in v4. Reads only.
import io
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = 'E:/Манйкрафт Анимации Майзен/'
sys.path.insert(0, ROOT + 'studio/tools')
import eleven_gate  # noqa: E402

film = json.load(io.open(ROOT + 'series/episode1/render/film.json', encoding='utf-8'))
lines, scenes, shots = film['lines'], film['_scenes'], film['shots']
starts = []
t = 0
for s in shots:
    starts.append(t)
    t += s['dur']
total = t


def where(l):
    sc = next((x for x in scenes if x['t0'] - 1e-6 <= l['t'] < x['t1'] - 1e-6), None)
    sh = max(i for i, st in enumerate(starts) if st <= l['t'] + 1e-6) + 1
    return (sc['id'] if sc else '?'), sh


print(f"реплик {len(lines)}, длина фильма {total / 60:.2f} мин, планов {len(shots)}, сцен {len(scenes)}")
chars = sum(len(l['text']) for l in lines)
uniq = {}
for l in lines:
    uniq.setdefault((l['who'], l['text']), 0)
    uniq[(l['who'], l['text'])] += 1
print(f"букв всего {chars}; разных реплик (герой+текст) {len(uniq)}, букв в них {sum(len(k[1]) for k in uniq)}; повторов {len(lines) - len(uniq)}")
by = Counter()
for l in lines:
    by[l['who']] += len(l['text'])
print('по героям (буквы):', ', '.join(f'{k} {v}' for k, v in by.most_common()))
print('голоса героев:', json.dumps({k: (v.get('voice') or v.get('name')) for k, v in film.get('speakers', {}).items()}, ensure_ascii=False)[:400])

# what the gate refuses and warns of
refused, warned = [], Counter()
for l in lines:
    bad, warns = eleven_gate.text_check(l['text'])
    if bad:
        refused.append((l, bad))
    for w in warns:
        warned[w.split(':')[0]] += 1
print(f"\nворота откажут: {len(refused)} реплик, букв {sum(len(l['text']) for l, _ in refused)}")
for l, bad in refused:
    sc, sh = where(l)
    print(f"  {sc} план {sh} {l['who']}: «{l['text']}» — {bad}")
print('предупреждения ворот:', dict(warned))

# sounds of a body said by words that the gate lets through
BODY = [
    (r'\b(chew|chomp|munch|nom|crunch|gobble)\w*\b', 'еда'),
    (r'\b(gulp|glug|slurp|sip)\w*\b', 'глоток'),
    (r'\b(burp|hic|hiccup)\w*\b', 'отрыжка, икота'),
    (r'\b(sniff|sniffle|sob|waa+h*|boo-?hoo)\w*\b', 'плач, всхлип'),
    (r'\b(yawn|snore|snoring)\w*\b', 'зевок, храп'),
    (r'\b(cough|ahem|ugh|urgh|blech|bleh|ptooey|ptui)\w*\b', 'кашель, плевок'),
    (r'\b(gasp|pant|huff|puff|phew|whew)\w*\b', 'вдох, выдох'),
    (r'\b(m{3,}|mmm+|mwah|smooch|muah)\w*\b', 'мычание, поцелуй'),
    (r'\b(a+h{2,}|a{3,}h*|e{3,}k*|o{3,}h*|waa+|gya+h*|ya+h{2,}|n[o]{4,})\b', 'крик буквами'),
]
body = defaultdict(list)
for l in lines:
    if eleven_gate.text_check(l['text'])[0]:
        continue
    for rx, kind in BODY:
        m = re.search(rx, l['text'], re.I)
        if m:
            body[kind].append((l, m.group(0)))
            break
print(f"\nзвуки тела словами, которые ворота пропустят: {sum(len(v) for v in body.values())}")
for kind, items in body.items():
    print(f"  {kind}: {len(items)}")
    for l, word in items[:40]:
        sc, sh = where(l)
        only = re.sub(r'[^A-Za-z]+', ' ', l['text']).strip().lower() == word.lower() or len(re.sub(r'[^A-Za-z]', '', l['text'])) <= len(word) + 2
        print(f"    {sc} план {sh} {l['who']}: «{l['text']}»{' (вся реплика)' if only else ''}")

# what is already there in v4
J = eleven_gate.journal_rows()
ep = [r for r in J if r.get('film') == 'episode1']
print(f"\nжурнал ворот: строк {len(J)}, из них episode1 {len(ep)}; виды: {dict(Counter((r.get('what') or r.get('result') or r.get('kind') or '?') for r in ep))}")
if J:
    print('  пример строки:', json.dumps(J[-1], ensure_ascii=False)[:400])
beach = [r for r in J if r.get('film') == 'ep2-beach']
print(f"  пляж: строк {len(beach)}")
takes = json.load(io.open(ROOT + 'series/episode1/voice/takes.json', encoding='utf-8'))
have = sum(1 for l in lines if l.get('voice') and os.path.exists(l['voice']))
print(f"\nдубли: в takes.json {len(takes)}; у реплик плана есть файл дубля: {have} из {len(lines)}")
mods = Counter()
for k, v in takes.items():
    mods[v.get('model') or v.get('model_id') or v.get('engine') or '?'] += 1
print('  модели в takes.json:', dict(mods))
for name in ('v4-jj.json', 'v4-mikey.json'):
    j = json.load(io.open(ROOT + 'series/episode1/voice/' + name, encoding='utf-8'))
    texts = {v['text'] for v in j.values()}
    who = 'JJ' if 'jj' in name else 'MIK'
    hit = [l for l in lines if l['text'] in texts and l['who'].startswith(who)]
    print(f"  {name}: {len(j)} дублей v4; реплик плана с таким текстом у {who}*: {len(hit)}, букв {sum(len(l['text']) for l in hit)}")
dur = [l for l in lines if l.get('dur')]
print(f"  у реплик есть dur: {len(dur)} из {len(lines)}; слов {sum(len(l['text'].split()) for l in lines)}, слов в минуту {sum(len(l['text'].split()) for l in lines) / (total / 60):.1f}")
