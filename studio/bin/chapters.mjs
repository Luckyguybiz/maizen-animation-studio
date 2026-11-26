#!/usr/bin/env node
// Главы ролика из карты монтажа (список инженера 26.11.2026, п. 23): series/<фильм>/edit/<фильм>-montage.map.json, клипы
// [{src, t0, t1}] по времени монтажа. Стык частей (src сменился) — место главы. Есть publish/chapters.txt: время каждой
// главы прижимается к ближайшему стыку в пределах --snap секунд (20), названия остаются; нет — главы собираются из
// частей (название из plan.json части, короче --min секунд (10) сливаются с соседом). YouTube: первая глава 0:00, глав
// от 3, каждая не короче 10 с. Без --write только печать; --write пишет publish/chapters.txt (это делает монтажёр).
//   node studio/bin/chapters.mjs --film ep2-beach [--snap 20] [--min 10] [--write]
import fs from 'node:fs';
import path from 'node:path';
import { parseArgv, SERIES, readJson } from '../lib/common.mjs';

const a = parseArgv(process.argv.slice(2), ['write', 'help']);
const film = typeof a.film === 'string' ? a.film : '';
if (a.help || !/^[\w-]+$/.test(film)) { console.log('node studio/bin/chapters.mjs --film FILM [--snap 20] [--min 10] [--write]'); process.exit(a.help ? 0 : 2); }
const snap = Number(a.snap) > 0 ? Number(a.snap) : 20, minLen = Number(a.min) > 0 ? Number(a.min) : 10;
const map = readJson(path.join(SERIES, film, 'edit', `${film}-montage.map.json`), null);
if (!map?.clips?.length) { console.error(`нет карты монтажа series/${film}/edit/${film}-montage.map.json`); process.exit(1); }
const end = Number(map.seconds) || map.clips.at(-1).t1;
const segs = [];
for (const c of map.clips) { const l = segs.at(-1); if (l && l.src === c.src) l.t1 = c.t1; else segs.push({ src: c.src, t0: c.t0, t1: c.t1 }); }
const mmss = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
const secOf = (s) => { const p = s.split(':').map(Number); return p.length === 3 ? p[0] * 3600 + p[1] * 60 + p[2] : p[0] * 60 + p[1]; };
const file = path.join(SERIES, film, 'publish', 'chapters.txt');
let out = [], notes = [];
if (fs.existsSync(file)) {
  const old = fs.readFileSync(file, 'utf8').split(/\r?\n/).map((l) => /^(\d+:\d{2}(?::\d{2})?)\s+(.+)$/.exec(l.trim())).filter(Boolean).map((m) => ({ t: secOf(m[1]), title: m[2] }));
  for (const c of old) {
    const near = segs.map((s) => s.t0).reduce((b, x) => (Math.abs(x - c.t) < Math.abs(b - c.t) ? x : b), 0);
    const t = c.t === 0 ? 0 : Math.abs(near - c.t) <= snap ? near : c.t;
    out.push({ t, title: c.title });
    notes.push(t !== c.t ? `  ${mmss(c.t)} -> ${mmss(t)} ${c.title} (стык частей в карте монтажа)` : `  ${mmss(c.t)} ${c.title}${c.t && Math.abs(near - c.t) > snap ? ` — стыка ближе ${snap} с нет, время прежнее` : ''}`);
  }
} else {
  for (const s of segs) {
    const title = readJson(path.join(SERIES, film, 'scenes', s.src, 'plan.json'), null)?.title || s.src;
    if (out.length && (s.t1 - s.t0 < minLen || out.at(-1).title === title)) continue;   // короткая часть или та же глава
    out.push({ t: out.length ? s.t0 : 0, title });
  }
}
const bad = [];
if (out[0]?.t !== 0) bad.push('первая глава не с 0:00');
if (out.length < 3) bad.push(`глав ${out.length}, нужно от 3`);
out.forEach((c, i) => { const next = out[i + 1]?.t ?? end; if (next - c.t < 10) bad.push(`глава «${c.title}» короче 10 с`); });
const text = out.map((c) => `${mmss(c.t)} ${c.title}`).join('\n') + '\n';
console.log(`${film}: ${segs.length} частей в карте монтажа (${mmss(end)}), глав ${out.length}${fs.existsSync(file) ? ', время по стыкам частей:' : ' из частей:'}`);
console.log(notes.length ? notes.join('\n') : text.trimEnd());
if (bad.length) console.log(`проверка YouTube: ${bad.join('; ')}`);
if (a.write) { fs.mkdirSync(path.dirname(file), { recursive: true }); fs.writeFileSync(file, text); console.log(`записано: ${path.relative(path.dirname(SERIES), file)}`); }
