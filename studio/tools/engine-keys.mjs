#!/usr/bin/env node
// В каких планах изменится картинка, если слить ветку движка: сверка ключей кусков (сегментов) нынешних планов на двух
// движках. Ключ куска считается из всего, что рисует план (состояния каждого кадра, библиотека, рендер, размер): тот же
// ключ это тот же кадр из кэша, другой ключ это перерисовка.
//
//   node studio/tools/engine-keys.mjs --pair sancho-engine-<тема> [--engine sancho-engine] [--only part3,episode1] [--json FILE]
//
// Зачем (26.11.2026): сверка промахов не видит, что изменится в кадре. Правка крупности прошла её с нулём новых промахов
// и при этом меняла картинку 161 плана эпизода 1: черновик пошёл перерисовываться с первого куска. То же самое делает
// engine-check.mjs --pair (итог пишет в файл второго прогона, его спрашивает engine-merge.mjs); эта команда отвечает
// быстро и без проверки норм: что сказать аниматорам о перерисовке.
// Кадров не рисует (render-blocky --cache-plan --keys); идёт через очередь, как всё тяжёлое.
import fs from 'node:fs';
import path from 'node:path';
import { PROJECT, SERIES, parseArgv, writeJsonAtomic } from '../lib/common.mjs';
import { viaQueue } from '../lib/heavy.mjs';
import { toolOf, pictureOf, pictureSum, pictureLines } from '../lib/enginekeys.mjs';

const a = parseArgv(process.argv.slice(2), ['help']);
if (a.help || typeof a.pair !== 'string') { console.log(fs.readFileSync(new URL(import.meta.url), 'utf8').split('\n').filter((l) => l.startsWith('//')).map((l) => l.slice(3)).join('\n')); process.exit(a.help ? 0 : 2); }
const A = path.resolve(PROJECT, typeof a.engine === 'string' ? a.engine : 'sancho-engine'), B = path.resolve(PROJECT, a.pair);
for (const e of [A, B]) if (!fs.existsSync(toolOf(e))) { console.error(`нет движка: ${toolOf(e)}`); process.exit(2); }
if (viaQueue({ label: `сверка ключей кадров: ${path.basename(A)} и ${path.basename(B)}`, stage: 'check' })) await new Promise(() => {});

/** нынешние планы фильмов: как у engine-check.mjs */
function plans() {
  const out = [];
  const film = path.join(SERIES, 'episode1', 'render', 'film.json');
  if (fs.existsSync(film)) out.push({ id: 'episode1', plan: film, lib: path.join(SERIES, 'tests', 'town', 'lib') });
  const list = path.join(SERIES, 'ep2-beach', 'scenes', 'film-list.txt');
  if (fs.existsSync(list)) for (const l of fs.readFileSync(list, 'utf8').split(/\r?\n/)) {
    const m = /scenes[\\/]([^\\/]+)[\\/][^\\/']+\.mp4/.exec(l);
    const plan = m && path.join(SERIES, 'ep2-beach', 'scenes', m[1], 'plan.json');
    if (plan && fs.existsSync(plan)) out.push({ id: `ep2-beach/${m[1]}`, plan, lib: path.join(SERIES, 'ep2-beach', 'lib') });
  }
  const only = typeof a.only === 'string' ? a.only.split(',').map((x) => x.trim()).filter(Boolean) : null;
  return only ? out.filter((p) => only.some((o) => p.id === o || p.id.endsWith('/' + o))) : out;
}

const t0 = Date.now(), done = {};
for (const p of plans()) {
  const r = done[p.id] = await pictureOf(A, B, p);
  console.log(r.error ? `${p.id}: ключи не сняты: ${r.error}` : `${p.id}: изменится ${r.changed.length} из ${r.shots}${r.changed.length ? `: ${r.changed.slice(0, 40).join(', ')}${r.changed.length > 40 ? ', ...' : ''}` : ''}`);
}
const pic = pictureSum(done);
console.log(pictureLines(pic).join('\n'));
console.log(`${path.basename(A)} -> ${path.basename(B)}, ${Math.round((Date.now() - t0) / 1000)} с`);
if (typeof a.json === 'string') writeJsonAtomic(path.resolve(a.json), { time: new Date().toISOString(), engines: [path.basename(A), path.basename(B)], ...pic });
