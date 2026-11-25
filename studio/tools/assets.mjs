#!/usr/bin/env node
// Лист героев и реквизита фильма (правило владельца 26.11.2026: «весь реквизит и персонажи, включая переодевания,
// готовятся моделями/иконками до анимации»; studio/README.md, «Лист героев и реквизита»).
//
//   node studio/tools/assets.mjs collect --film episode1 [--session ИМЯ]   собрать или дополнить лист по нынешним планам
//   node studio/tools/assets.mjs cards --film episode1                     карточки: скин героя спереди, предмет крупно
//   node studio/tools/assets.mjs cards --film episode1 --render            своим моделям и мобам: кадр из фильма, где предмет
//                                                                          впервые в кадре (рендер, сам встаёт в очередь видеокарты)
//   node studio/tools/assets.mjs check --film episode1 [--plans part3,x05] чего планы используют, а в листе нет (код 6)
//   node studio/tools/assets.mjs status [--film episode1]                  состав листа, карточки, одобрение
//
// Лист: series/<фильм>/assets.json, карточки: series/<фильм>/assets/. Имена героев и костюмов, пометки и категории
// аниматор правит прямо в файле: collect их не затирает. Одобрение листа: решение владельца (студия, вкладка «Эпизод»,
// или его слова из чата: node studio/bin/review.mjs owner-said --ep <фильм> --what assets --quote "...").
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseArgv, writeJsonAtomic, sessionName } from '../lib/common.mjs';
import { collectSheet, filmPaths, loadSheet, sheetMisses, sheetState, sheetPrint } from '../lib/assets.mjs';
import { assetsReview } from '../lib/review.mjs';
import { viaQueue } from '../lib/heavy.mjs';
import { PROJECT } from '../lib/common.mjs';
import { filmPlans } from '../lib/assets.mjs';
import os from 'node:os';

const a = parseArgv(process.argv.slice(3), ['help', 'json']);
const cmd = process.argv[2];
const HERE = path.dirname(fileURLToPath(import.meta.url));
const films = () => { try { return fs.readdirSync(path.dirname(filmPaths('x').dir), { withFileTypes: true }).filter((d) => d.isDirectory() && /^(episode\d+|ep\d+-[\w-]+)$/i.test(d.name)).map((d) => d.name); } catch { return []; } };
const need = () => { if (typeof a.film !== 'string') { console.error('назови фильм: --film episode1'); process.exit(2); } return a.film; };

if (cmd === 'collect') {
  const ep = need(), P = filmPaths(ep), before = loadSheet(ep);
  const sheet = collectSheet(ep, { by: sessionName(a.session) });
  writeJsonAtomic(P.sheet, sheet);
  const n = (k) => (sheet[k] || []).filter((x) => !x.unused).length;
  console.log(`${ep}: лист ${before ? 'дополнен' : 'собран'}: костюмов ${n('heroes')}, предметов ${n('items')}, мобов ${n('mobs')}, мест ${sheet.places.length}; отпечаток ${sheetPrint(sheet)}${before && sheetPrint(before) !== sheetPrint(sheet) ? ' (состав изменился: одобрение листа нужно заново)' : ''}`);
  console.log(`файл: ${path.relative(process.cwd(), P.sheet)}; карточки: node studio/tools/assets.mjs cards --film ${ep}`);
} else if (cmd === 'cards' && process.argv.includes('--render')) {
  // кадры из фильма для своих моделей и мобов (у них нет картинки 16x16): план, где предмет впервые в кадре, рисуется
  // одним кадром на предмет; тяжёлая задача, поэтому через очередь (одна тяжёлая задача на машину)
  const ep = need(), P = filmPaths(ep);
  if (viaQueue({ label: `карточки листа ${ep}: кадры из фильма`, stage: 'render', scene: ep })) await new Promise(() => {});
  const sheet = loadSheet(ep);
  if (!sheet) { console.error(`у фильма ${ep} нет листа`); process.exit(2); }
  const want = [...(sheet.items || []), ...(sheet.mobs || [])].filter((x) => !x.unused && x.first && x.cardFrom !== 'texture');
  const plans = new Map(filmPlans(ep).map((p) => [p.id, p.file]));
  const TOOL = path.join(PROJECT, 'sancho-engine', 'packages/backends/own/tools/render-blocky.ts');
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'maizen-cards-'));
  fs.mkdirSync(P.cards, { recursive: true });
  let done = 0;
  for (const [planId, file] of plans) {
    const mine = want.filter((x) => x.first.plan === planId);
    if (!mine.length) continue;
    // (кадр в тот момент плана, когда предмет уже на сцене: first.t; у каждого предмета свой кадр)
    const moments = [...new Set(mine.map((x) => `${x.first.shot}@${x.first.t ?? 0.4}`))], shots = moments, dir = path.join(tmp, planId);
    let out = '';
    try { out = execFileSync(process.execPath, ['--no-warnings', TOOL, file, path.join(tmp, 'x.mp4'), '--lib', P.lib, '--stills', dir, '--at', moments.join(','), '--bare'], { encoding: 'utf8', windowsHide: true, timeout: 20 * 60000, cwd: PROJECT, stdio: ['ignore', 'pipe', 'pipe'] }); }
    catch (e) { console.error(`${planId}: кадры не сняты: ${String(e.stderr || e.message).split(/\r?\n/).filter(Boolean).slice(-2).join(' ')}`); continue; }
    // строки вывода: «t21_25.png план 15 (+0.32 с)»
    // (the tool names a still by its moment on the grid of frames: the nearest one of the same shot is the thing's)
    const stills = [...out.matchAll(/(t[\d_]+\.png) план (\d+) \(\+([\d.]+) с\)/g)].map((m) => ({ file: m[1], shot: Number(m[2]), t: Number(m[3]) }));
    const byShot = { size: stills.length };
    for (const x of mine) {
      const f = stills.filter((y) => y.shot === x.first.shot).sort((p, q) => Math.abs(p.t - (x.first.t ?? 0.4)) - Math.abs(q.t - (x.first.t ?? 0.4)))[0]?.file;
      if (!f || !fs.existsSync(path.join(dir, f))) continue;
      const name = `frame-${x.kind}.png`;
      fs.copyFileSync(path.join(dir, f), path.join(P.cards, name));
      x.frame = `assets/${name}`; done++;
    }
    console.log(`${planId}: кадров ${byShot.size} (планы ${shots.join(', ')})`);
  }
  writeJsonAtomic(P.sheet, sheet);
  fs.rmSync(tmp, { recursive: true, force: true });
  console.log(`${ep}: кадров из фильма для карточек ${done} из ${want.length}`);
  process.stdout.write(execFileSync('python', [path.join(HERE, 'asset-cards.py'), ep], { encoding: 'utf8', windowsHide: true, timeout: 300000 }));
} else if (cmd === 'cards') {
  const ep = need();
  const out = execFileSync('python', [path.join(HERE, 'asset-cards.py'), ep], { encoding: 'utf8', windowsHide: true, timeout: 300000 });
  process.stdout.write(out);
} else if (cmd === 'check') {
  const ep = need();
  const misses = sheetMisses(ep, { plans: typeof a.plans === 'string' ? a.plans.split(',').map((x) => x.trim()).filter(Boolean) : null });
  const rv = assetsReview(ep);
  if (a.json) console.log(JSON.stringify({ review: rv, misses }, null, 1));
  else {
    console.log(`${ep}: ${rv.stateRu}`);
    if (!misses.length) console.log('в планах только то, что есть в листе');
    else { console.log(`в планах есть то, чего нет в листе (${misses.length}):`); for (const m of misses) console.log(`  ${m.text}`); }
  }
  process.exitCode = misses.length ? 6 : 0;
} else if (cmd === 'status') {
  for (const ep of typeof a.film === 'string' ? [a.film] : films()) {
    const s = sheetState(ep), rv = assetsReview(ep);
    if (a.json) { console.log(JSON.stringify({ ...s, review: rv })); continue; }
    console.log(s.exists ? `${ep}: костюмов ${s.counts.heroes}, предметов ${s.counts.items}, мобов ${s.counts.mobs}, мест ${s.counts.places}; карточек ${s.cards.have} из ${s.cards.need}; вне листа в планах ${s.misses.length}; ${rv.stateRu}` : `${ep}: листа нет (node studio/tools/assets.mjs collect --film ${ep})`);
  }
} else {
  console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').filter((l) => l.startsWith('//')).map((l) => l.slice(3)).join('\n'));
  process.exitCode = cmd && cmd !== 'help' ? 2 : 0;
}
