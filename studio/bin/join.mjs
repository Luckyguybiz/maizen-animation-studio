#!/usr/bin/env node
// Сборка фильма из частей без перекодирования (studio/lib/join.mjs): секунды; рядом карта сборки film/<фильм>.parts.json,
// по ней сайт переводит место правки в сцену и время внутри неё. Студия запускает её сама после перерисовки части.
//   node studio/bin/join.mjs --film ep2-beach [--force]     (без --force: только если ролик какой-нибудь части новее фильма)
import { parseArgv, sendEvent, sessionName } from '../lib/common.mjs';
import { joinFilm, joinDue } from '../lib/join.mjs';

const a = parseArgv(process.argv.slice(2), ['force', 'help']);
const film = typeof a.film === 'string' ? a.film : '';
if (!film || a.help) { console.log('node studio/bin/join.mjs --film FILM [--force]'); process.exit(film ? 0 : 2); }
const due = joinDue(film);
if (!due) { console.error(`${film}: нет scenes/film-list.txt или роликов частей`); process.exit(2); }
if (!due.due && !a.force) { console.log(`${film}: сборка свежая, ни одна часть не новее фильма`); process.exit(0); }
const t = Date.now();
try {
  const m = joinFilm(film);
  const sec = ((Date.now() - t) / 1000).toFixed(1);
  const total = m.parts.reduce((x, p) => x + p.dur, 0);
  console.log(`${film}: собран из ${m.parts.length} частей, ${Math.floor(total / 60)} мин ${Math.round(total % 60)} с, за ${sec} с; карта: film/${film}.parts.json`);
  await sendEvent({ stage: 'film', status: 'done', scene: film, session: sessionName(a.session) || 'Студия: сборка фильма', message: `${film}: фильм собран сам из ${m.parts.length} частей за ${sec} с (без перекодирования), место правки на сайте точное по карте сборки`, source: 'agent' }).catch(() => {});
} catch (e) {
  console.error(e.message);
  await sendEvent({ stage: 'film', status: 'error', scene: film, session: sessionName(a.session) || 'Студия: сборка фильма', message: `${film}: сборка не вышла: ${e.message.slice(0, 200)}`, source: 'agent' }).catch(() => {});
  process.exit(1);
}
