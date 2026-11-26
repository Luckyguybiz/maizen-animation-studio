#!/usr/bin/env node
// Сборка фильма из частей без перекодирования (studio/lib/join.mjs): секунды; рядом карта сборки film/<фильм>.parts.json,
// по ней сайт переводит место правки в сцену и время внутри неё. Студия запускает её сама после перерисовки части.
// Каждая сборка пишет новый файл film/<фильм>.ГГГГММДД-ЧЧММСС.mp4, карта указывает на него (прежний ролик могут смотреть).
// Итог в data/join.json; упала — студия показывает это у фильма в «Ждёт тебя» и передаёт хозяину фильма (lib/handed.mjs).
//   node studio/bin/join.mjs --film ep2-beach [--force]     (без --force: только если ролик какой-нибудь части новее фильма)
import { parseArgv, sendEvent, sessionName } from '../lib/common.mjs';
import { joinFilm, joinDue, recordJoin } from '../lib/join.mjs';

const a = parseArgv(process.argv.slice(2), ['force', 'help']);
const film = typeof a.film === 'string' ? a.film : '';
if (!film || a.help) { console.log('node studio/bin/join.mjs --film FILM [--force]'); process.exit(film ? 0 : 2); }
const due = joinDue(film);
if (!due) { console.error(`${film}: нет scenes/film-list.txt или роликов частей`); process.exit(2); }
if (!due.due && !a.force) { console.log(`${film}: сборка свежая, ни одна часть не новее фильма`); process.exit(0); }
const t = Date.now();
try {
  const m = joinFilm(film);
  const sec = Math.round((Date.now() - t) / 100) / 10;
  const total = m.parts.reduce((x, p) => x + p.dur, 0);
  try { recordJoin(film, { ok: true, at: new Date().toISOString(), video: m.video, sec, newest: due.newest }); } catch { /* итог не записался: сборка всё равно есть */ }
  console.log(`${film}: собран из ${m.parts.length} частей, ${Math.floor(total / 60)} мин ${Math.round(total % 60)} с, за ${sec} с: film/${m.video}; карта: film/${film}.parts.json`);
  await sendEvent({ stage: 'film', status: 'done', scene: film, session: sessionName(a.session) || 'Студия: сборка фильма', message: `${film}: фильм собран сам из ${m.parts.length} частей за ${sec} с (без перекодирования): film/${m.video}; место правки на сайте точное по карте сборки`, source: 'agent' }).catch(() => {});
} catch (e) {
  const why = String(e.message || e).split('\n')[0].slice(0, 300);
  console.error(why);
  // хозяину фильма (аниматор его частей) тем же путём, что правки: «ТЕБЕ ПЕРЕДАНО» в его командах; одно и то же падение
  // (те же части) передаётся один раз
  let session = null;
  try {
    const { handOver } = await import('../lib/handed.mjs');
    session = handOver({ key: `join-fail:${film}:${Math.floor(due.newest)}`, kind: 'join-fail', scene: film, text: `сборка фильма ${film} не вышла: ${why}. Черновик целиком у владельца стоит на прежней сборке; студия повторит сама, когда изменится часть, или через 30 мин` }).session;
  } catch { /* роли не прочитались: падение видно в студии */ }
  try { recordJoin(film, { ok: false, at: new Date().toISOString(), error: why, newest: due.newest, session }); } catch { /* */ }
  await sendEvent({ stage: 'film', status: 'error', scene: film, session: sessionName(a.session) || 'Студия: сборка фильма', message: `${film}: сборка не вышла: ${why.slice(0, 200)}${session ? ` (передано ${session})` : ''}`, source: 'agent' }).catch(() => {});
  process.exit(1);
}
