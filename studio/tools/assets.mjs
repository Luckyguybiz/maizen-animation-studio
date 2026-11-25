#!/usr/bin/env node
// Лист героев и реквизита фильма (правило владельца 26.11.2026: «весь реквизит и персонажи, включая переодевания,
// готовятся моделями/иконками до анимации»; studio/README.md, «Лист героев и реквизита»).
//
//   node studio/tools/assets.mjs collect --film episode1 [--session ИМЯ]   собрать или дополнить лист по нынешним планам
//   node studio/tools/assets.mjs cards --film episode1                     карточки: скин героя спереди, предмет крупно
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
