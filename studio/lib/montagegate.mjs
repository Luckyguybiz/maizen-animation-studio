// Ворота монтажа открылись (список инженера 26.11.2026, п. 23, Р23): финал анимации фильма принят (lib/review.mjs
// animationFinal) — студия пишет это в ленту и один раз говорит каждой сессии монтажёра в командах, которые она и так
// зовёт (deadline.mjs check, gpu.mjs run): «ворота монтажа открыты, можно монтировать». Сессию монтажёра студия сама не
// запускает (монтаж — один раз на фильм, в своё время монтажёра: решение владельца 26.11.2026).
//   data/montage-gate.json  { <фильм>: { at (время принятого финала), why, opened, told: [сессии], closed? } }
import fs from 'node:fs';
import path from 'node:path';
import { DATA, readJson, writeJsonAtomic } from './common.mjs';
import { animationFinal } from './review.mjs';

export const FILE = path.join(DATA, 'montage-gate.json');
const save = (all) => { fs.mkdirSync(DATA, { recursive: true }); writeJsonAtomic(FILE, all); };

/** проверить фильмы: вновь открытые ворота [{ ep, at, why }] (запоминаются; закрылись — помечаются) */
export function checkGates(films) {
  const all = readJson(FILE, {}) || {}, opened = [];
  let changed = false;
  for (const ep of films) {
    let fin;
    try { fin = animationFinal(ep); } catch { continue; }
    const rec = all[ep];
    if (fin.accepted && (!rec || rec.at !== fin.at || rec.closed)) {
      all[ep] = { at: fin.at, why: fin.why, opened: new Date().toISOString(), told: [] };
      opened.push({ ep, ...all[ep] });
      changed = true;
    } else if (!fin.accepted && rec && !rec.closed) { rec.closed = new Date().toISOString(); changed = true; }
  }
  if (changed) save(all);
  return opened;
}

/** строка монтажёру: один раз на сессию и открытие ворот; role — роль сессии (roles.json), говорится только монтажёру */
export function tellEditor(session, role, { out = (s) => process.stderr.write(`${s}\n`) } = {}) {
  if (role !== 'editor' || !session) return 0;
  const all = readJson(FILE, {}) || {};
  let n = 0;
  for (const [ep, rec] of Object.entries(all)) {
    if (rec.closed || (rec.told || []).includes(session)) continue;
    out(`ВОРОТА МОНТАЖА ОТКРЫТЫ: ${ep} — ${rec.why}. Можно монтировать (studio/MONTAGE.md); главы по карте монтажа: node studio/bin/chapters.mjs --film ${ep}`);
    rec.told = [...(rec.told || []), session];
    n++;
  }
  if (n) save(all);
  return n;
}
