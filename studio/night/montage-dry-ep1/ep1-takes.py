# every line of the film of episode 1: whose voice, what take it has now (model), is there a v4 take of its text,
# is its key a key of the frozen script. Reads only.
import io, json, os
from collections import Counter, defaultdict
R = 'E:/Манйкрафт Анимации Майзен/series/episode1/'
film = json.load(io.open(R + 'render/film.json', encoding='utf-8'))
takes = json.load(io.open(R + 'voice/takes.json', encoding='utf-8'))
script = {x['key']: x for x in json.load(io.open(R + 'voice/script-lines.json', encoding='utf-8'))}
extra = json.load(io.open(R + 'voice/extra.json', encoding='utf-8'))
v4 = {}
for who, name in (('jj', 'v4-jj.json'), ('mikey', 'v4-mikey.json')):
    for k, v in json.load(io.open(R + 'voice/' + name, encoding='utf-8')).items():
        v4[(who, v['text'])] = v
group = lambda w: 'jj' if w.startswith('JJ') else 'mikey' if w.startswith('MIK') else 'sister' if w.startswith('SIS') else 'villager' if w.startswith('VIL') else w
rows = defaultdict(Counter); letters = defaultdict(Counter)
nofile = []
for l in film['lines']:
    g = group(l['who']); key = os.path.splitext(os.path.basename(l.get('voice') or ''))[0]
    t = takes.get(key)
    model = (t.get('model') or t.get('model_id') or 'без модели (Qwen или старый)') if t else ('нет записи дубля' if key else 'нет пути')
    exists = bool(l.get('voice')) and os.path.exists(l['voice'])
    kind = ('сценарий' if key in script else 'ручная сцена' if key.startswith(('el-', 'old-')) else 'иной ключ')
    has4 = (g, l['text']) in v4
    tag = f"{model}{'' if exists else ' [файла нет]'} | {kind}{' | есть v4 по тексту' if has4 else ''}"
    rows[g][tag] += 1; letters[g][tag] += len(l['text'])
    if not exists: nofile.append(l)
for g in rows:
    print(f"== {g}: реплик {sum(rows[g].values())}, букв {sum(letters[g].values())}")
    for tag, n in rows[g].most_common(): print(f"   {n:4d} реплик {letters[g][tag]:5d} букв: {tag}")
print('без файла дубля:', len(nofile), 'из', len(film['lines']), '; пример пути:', (nofile[0].get('voice') if nofile else None))
print('extra.json (ручные сцены):', Counter(e['voice'] for e in extra), 'с дублем el-:', sum(1 for e in extra if ('el-' + e['key'][4:]) in takes), 'с дублем old-:', sum(1 for e in extra if e['key'] in takes))
print('PRI:', json.dumps(film['speakers'].get('PRI'), ensure_ascii=False)[:200], '| cast PRI:', json.dumps(film['cast'].get('PRI'), ensure_ascii=False)[:200])
