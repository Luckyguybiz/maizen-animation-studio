// every beat whose staging differs after the made-up takes, field by field, for the scenes named (or all)
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { pathToFileURL } from 'node:url';
const ROOT = 'E:/Манйкрафт Анимации Майзен', EP = path.join(ROOT, 'series/episode1'), mode = process.env.MODE ?? 'all', want = new Set(process.argv.slice(2));
const kit = await import(pathToFileURL(path.join(ROOT, 'series/tools/stagekit.mjs')).href);
const { beatStaging } = await import(pathToFileURL(path.join(ROOT, 'studio/lib/review.mjs')).href);
const J = (f) => JSON.parse(fs.readFileSync(f, 'utf8')), takes = J(path.join(EP, 'voice/takes.json'));
const A = 0.63, B = 0.067, SEED = process.env.SEED ?? '';
const jitter = (key) => 0.85 + (parseInt(crypto.createHash('sha1').update(key + SEED).digest('hex').slice(0, 6), 16) / 0xffffff) * 0.3;
const fake = (key, text) => ({ file: Object.values(takes)[0].file, seconds: Math.round(Math.max(0.45, (A + B * text.length) * jitter(key)) * 1000) / 1000, alignment: null });
const whole = (p) => ({ shot0: 1, shot1: p.shots.length, t0: 0, t1: p.shots.reduce((t, s) => t + s.dur, 0) + 1, beatOf: p._beatOf });
const dir = path.join(EP, 'script'), kinds = {};
let scenes = 0, beatsAll = 0, beatsBad = 0;
for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.txt')).sort()) for (const sc of kit.parseScript(fs.readFileSync(path.join(dir, f), 'utf8'), path.join(dir, f))) {
  if (want.size && !want.has(sc.id)) continue;
  const disk = J(path.join(EP, 'scenes', sc.id, 'plan.json')), sim = { ...takes };
  for (const w of kit.buildScene(sc, {}).wanted) if (w.voice !== 'villager' && (mode === 'all' || !takes[w.key])) sim[w.key] = fake(w.key, w.text);
  const P = kit.buildScene(sc, sim).plan, x = beatStaging(disk, whole(disk)), y = beatStaging(P, whole(P)), out = [];
  beatsAll += x.beats.length;
  x.beats.forEach((v, i) => {
    const w = y.beats[i];
    if (!w || JSON.stringify(v) === JSON.stringify(w)) return;
    const d = [];
    if (v[0] !== w[0]) d.push(`на ком ${v[0]}->${w[0]}`);
    if (v[1] !== w[1]) d.push(`объектив ${v[1]}->${w[1]}`);
    if (JSON.stringify(v[2]) !== JSON.stringify(w[2])) d.push('свет');
    const va = v.slice(3), wa = w.slice(3);
    for (const a of va) { const id = a.split('|')[0], b = wa.find((q) => q.startsWith(id + '|')); if (!b) d.push(`${id} пропал`); else if (a !== b) { const p = a.split('|'), q = b.split('|'); ['', 'поза', 'лицо', 'место', 'предмет'].forEach((n, k) => { if (k && p[k] !== q[k]) d.push(`${id} ${n} ${p[k]}->${q[k]}`); }); } }
    for (const b of wa) if (!va.some((q) => q.startsWith(b.split('|')[0] + '|'))) d.push(`${b.split('|')[0]} появился`);
    for (const t of d) { const k = t.replace(/^\S+ (?=поза|лицо|место|предмет)/, '').split(' ')[0]; kinds[k] = (kinds[k] ?? 0) + 1; }
    const splitBefore = (P._beatOf ?? []).filter((b) => b === i - 1).length !== (disk._beatOf ?? []).filter((b) => b === i - 1).length, splitSelf = (P._beatOf ?? []).filter((b) => b === i).length !== (disk._beatOf ?? []).filter((b) => b === i).length;
    out.push(`    бит ${i + 1}${splitSelf ? ' (сам делится иначе)' : splitBefore ? ' (бит перед ним делится иначе)' : ''}: ${d.join('; ')}`);
  });
  if (out.length) { scenes++; beatsBad += out.length; console.log(`${sc.id}: ${out.length} из ${x.beats.length} битов\n${out.join('\n')}`); }
}
console.log(`сцен с отличиями ${scenes}, битов ${beatsBad} из ${beatsAll}; что отличается: ${JSON.stringify(kinds)}`);
