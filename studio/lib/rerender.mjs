// Студия сама перерисовывает устаревшие части, когда очередь видеокарты пуста (координатор 26.11.2026, слово за обе
// сессии пляжа и эпизода 1: «исправлено -> ролик» у пляжа 212-296 минут, видеокарта простаивает между задачами сессий).
// Часть фильма из частей перерисовывается сама, если: её план новее ролика; план не менялся 10 минут (аниматор его
// сейчас не правит); сессия её не удерживает (метка «не перерисовывать сам», снимается сама через 60 минут); у
// библиотеки серии нет ожидающей подмены (папка lib-new рядом: lib-swap ещё не прошёл). Задача ставится в очередь
// видеокарты этапом auto: она идёт только на пустую машину и после всех задач сессий. После рендера лист кадров, его
// проверка моделью и сборка фильма идут сами (сервер студии).
import fs from 'node:fs';
import path from 'node:path';
import { DATA, SERIES, readJson, writeJsonAtomic, statSafe } from './common.mjs';

export const HOLDS = path.join(DATA, 'rerender-holds.json');
export const LOG = path.join(DATA, 'rerender-log.jsonl');
export const QUIET_MS = 10 * 60000;
export const HOLD_MS = 60 * 60000;

/** время библиотеки серии: позже из её сборки (manifest.json) и последней подмены (lib-swap: lib -> lib-old-<время>).
 *  Ролик части старше него нарисован на прежней библиотеке («Ночь: пляж, новые сцены», 26.11.2026: x04, x06, x09
 *  нарисованы за минуты до подмены 06:13 и остались со старой маской Майки, хотя ролик новее плана) */
export function libTime(film) {
  const dir = path.join(SERIES, film);
  let t = statSafe(path.join(dir, 'lib', 'manifest.json'))?.mtimeMs || 0;
  try {
    for (const n of fs.readdirSync(dir)) {
      const m = /^lib-old-(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})(\d{2})$/.exec(n);
      if (m) t = Math.max(t, new Date(+m[1], +m[2] - 1, +m[3], +m[4], +m[5], +m[6]).getTime());
    }
  } catch { /* нет папки */ }
  return t;
}

/** фильмы из частей: есть scenes/film-list.txt и нет общего плана render/film.json */
export function partFilms() {
  try { return fs.readdirSync(SERIES).filter((f) => fs.existsSync(path.join(SERIES, f, 'scenes', 'film-list.txt')) && !fs.existsSync(path.join(SERIES, f, 'render', 'film.json'))); } catch { return []; }
}

export function holds(now = Date.now()) {
  const all = readJson(HOLDS, {}) || {};
  return Object.fromEntries(Object.entries(all).filter(([, h]) => Date.parse(h.until) > now));
}
export function hold(key, { session, minutes = 60 } = {}) {
  const all = holds();
  all[key] = { session: session || null, at: new Date().toISOString(), until: new Date(Date.now() + Math.min(minutes, 240) * 60000).toISOString() };
  fs.mkdirSync(DATA, { recursive: true });
  writeJsonAtomic(HOLDS, all);
  return all[key];
}
export function release(key) { const all = holds(); delete all[key]; writeJsonAtomic(HOLDS, all); }

/** части, у которых план новее ролика: [{ key, film, id, plan, video, lib, quietMin, held, libPending, why }] */
export function staleParts(now = Date.now(), queued = new Set()) {
  const out = [], hs = holds(now);
  for (const film of partFilms()) {
    let text = '';
    try { text = fs.readFileSync(path.join(SERIES, film, 'scenes', 'film-list.txt'), 'utf8'); } catch { continue; }
    const libPending = fs.existsSync(path.join(SERIES, film, 'lib-new'));
    const lt = libTime(film);
    for (const l of text.split(/\r?\n/)) {
      const m = /scenes[\\/]([^\\/]+)[\\/]([^\\/']+\.mp4)/i.exec(l);
      if (!m) continue;
      const id = m[1], key = `${film}/${id}`;
      const plan = path.join(SERIES, film, 'scenes', id, 'plan.json'), video = path.join(SERIES, film, 'scenes', id, m[2]);
      const ps = statSafe(plan), vs = statSafe(video);
      const oldLib = !!vs && lt > vs.mtimeMs + 2000;
      if (!ps || (vs && ps.mtimeMs <= vs.mtimeMs + 2000 && !oldLib)) continue;
      const quietMin = Math.floor((now - ps.mtimeMs) / 60000);
      const held = hs[key] || null;
      const why = held ? `удержана сессией «${held.session || '?'}» до ${new Date(held.until).toLocaleTimeString('ru-RU')}`
        : libPending ? 'ждёт подмены библиотеки (lib-new)' : queued.has(key) ? 'её задача уже в очереди'
          : now - ps.mtimeMs < QUIET_MS ? `план правят: тишина ${quietMin} мин из 10` : null;
      out.push({ key, film, id, plan, video, lib: path.join(SERIES, film, 'lib'), quietMin, held, libPending, why, reason: vs && ps.mtimeMs <= vs.mtimeMs + 2000 ? 'библиотека новее ролика' : 'план новее ролика' });
    }
  }
  return out.sort((a, b) => b.quietMin - a.quietMin);
}

/**
 * Фильм с планом (эпизод 1) рисуется черновиком кусками (series/tools/render-film.py): неизменные куски он пропускает
 * сам, изменённые берут из кэша всё, что не менялось. Студия запускает его сама, если: есть сцена, изменённая после
 * черновика; film.json не менялся 10 минут; сессия не удерживает ни одной сцены фильма; черновик сейчас не рисуется
 * (нет его задач в очереди, ни один кусок и его журнал не менялись 5 минут). null — запускать не надо.
 */
export function planFilmDue(film, { tickets = [], staleScenes = 0, now = Date.now() } = {}) {
  const render = path.join(SERIES, film, 'render'), plan = statSafe(path.join(render, 'film.json'));
  if (!plan || !staleScenes) return null;
  const why = (w) => ({ film, why: w });
  if (now - plan.mtimeMs < QUIET_MS) return why(`план правят: тишина ${Math.floor((now - plan.mtimeMs) / 60000)} мин из 10`);
  if (Object.keys(holds(now)).some((k) => k.startsWith(`${film}/`))) return why('сцену фильма удерживает сессия');
  if (tickets.some((t) => t.scene === film || String(t.scene || '').startsWith(`${film}/`))) return why('черновик уже в очереди');
  let busy = false;
  try { for (const n of fs.readdirSync(path.join(render, 'pieces-draft'))) { const st = statSafe(path.join(render, 'pieces-draft', n)); if (st && now - st.mtimeMs < 5 * 60000) { busy = true; break; } } } catch { /* кусков нет */ }
  if (busy || now - (statSafe(path.join(render, 'film-draft.json'))?.mtimeMs || 0) < 5 * 60000) return why('черновик сейчас рисуется');
  return { film, why: null, staleScenes };
}

export function logRun(rec) {
  try { fs.mkdirSync(DATA, { recursive: true }); fs.appendFileSync(LOG, JSON.stringify(rec) + '\n'); } catch { /* журнал не обязателен */ }
}
export function runs(since = 0) {
  try { return fs.readFileSync(LOG, 'utf8').trim().split('\n').map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter((x) => x && Date.parse(x.at) >= since); } catch { return []; }
}
