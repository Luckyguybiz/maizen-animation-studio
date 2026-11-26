// Студия сама перерисовывает устаревшие части, когда очередь видеокарты пуста (координатор 26.11.2026, слово за обе
// сессии пляжа и эпизода 1: «исправлено -> ролик» у пляжа 212-296 минут, видеокарта простаивает между задачами сессий).
// Часть фильма из частей перерисовывается сама, если: её план новее ролика; план не менялся 10 минут (аниматор его
// сейчас не правит); сессия её не удерживает (метка «не перерисовывать сам», снимается сама через 60 минут); у
// библиотеки серии нет ожидающей подмены (папка lib-new рядом: lib-swap ещё не прошёл). Задача ставится в очередь
// видеокарты этапом auto: она идёт только на пустую машину и после всех задач сессий. После рендера лист кадров, его
// проверка моделью и сборка фильма идут сами (сервер студии).
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { DATA, SERIES, readJson, writeJsonAtomic, statSafe } from './common.mjs';

/**
 * Падение перерисовки (координатор 26.11.2026: part2v с 16:20 падала на проверке плана каждую минуту, а хозяин сцены
 * думал, что она ждёт очереди): запись { plan: отпечаток плана, why, code, at }. Пока отпечаток плана тот же, студия
 * часть снова не ставит (staleParts: why «перерисовка падает»), сцена показывает причину; план изменился — запись
 * больше не действует. Удачная перерисовка запись снимает.
 */
export const FAILS = path.join(DATA, 'rerender-fails.json');
const planSha = (file) => { try { return createHash('sha256').update(fs.readFileSync(file)).digest('hex').slice(0, 16); } catch { return null; } };
export function failOf(key, planFile) {
  const r = (readJson(FAILS, {}) || {})[key];
  return r && r.plan && r.plan === planSha(planFile) ? r : null;
}
export function markFailed(key, planFile, { why, code }) {
  const all = readJson(FAILS, {}) || {};
  all[key] = { plan: planSha(planFile), why: String(why || '').slice(0, 400), code, at: new Date().toISOString() };
  fs.mkdirSync(DATA, { recursive: true });
  writeJsonAtomic(FAILS, all);
  return all[key];
}
export function clearFailed(key) {
  const all = readJson(FAILS, {}) || {};
  if (!all[key]) return;
  delete all[key];
  writeJsonAtomic(FAILS, all);
}
/** причина падения из вывода рендера: строка «не начат …» и пропуски под ней, иначе последние строки */
export function failWhy(out) {
  // (без времени в начале строк журнала, без «Node.js vNN» и строк трассы)
  const L = String(out || '').split(/\r?\n/).map((x) => x.trim().replace(/^\d\d:\d\d:\d\d\s+/, '').replace(/^\[[^\]]+\]\s*/, '')).filter((x) => x && !/^Node\.js v\d|^at\s|^(готово|журнал|место|ждёт)\b/.test(x));
  const i = L.findIndex((x) => /не начат|стандарт не выполнен|Error:|ошибк/i.test(x));
  return (i >= 0 ? L.slice(i, i + 4) : L.slice(-2)).join(' / ').slice(0, 400);
}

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

/**
 * Ролик части старше библиотеки — это ещё не значит, что его картинка устарела: подмена библиотеки меняет только то, что
 * в ней поменяли (инженер студии, 26.11.2026: после подмены студия перерисовала все сцены пляжа, хотя по ключам устарели
 * 3 плана, и сданные сцены потеряли проверку листа). Устаревшей часть считается, только если по нынешней библиотеке ей
 * есть что рисовать (render-blocky --cache-plan: todo > 0; ключи кусков сменились). Ответ хранится по времени
 * библиотеки, плана и ролика; пока его нет — null (часть не перерисовывается, лист и решение не снимаются).
 */
export const LIBCHECK = path.join(DATA, 'rerender-libcheck.json');
const ENGINE = path.join(path.dirname(SERIES), 'sancho-engine');
const libKey = (lt, vm, pm) => `${Math.round(lt / 1000)}|${Math.round(vm / 1000)}|${Math.round(pm / 1000)}`;
export function libStale(film, id, { lt = libTime(film), vm, pm } = {}) {
  const all = readJson(LIBCHECK, {}) || {};
  const r = all[`${film}/${id}`];
  return r && r.k === libKey(lt, vm, pm) ? r.todo > 0 : null;
}
/** проверить ключи одной части, у которой ролик старше библиотеки и ответа ещё нет (сервер зовёт по одной) */
export async function checkLibOne() {
  const { execFile } = await import('node:child_process');
  for (const film of partFilms()) {
    const lt = libTime(film);
    let text = '';
    try { text = fs.readFileSync(path.join(SERIES, film, 'scenes', 'film-list.txt'), 'utf8'); } catch { continue; }
    for (const l of text.split(/\r?\n/)) {
      const m = /scenes[\\/]([^\\/]+)[\\/]([^\\/']+\.mp4)/i.exec(l);
      if (!m) continue;
      const id = m[1], plan = path.join(SERIES, film, 'scenes', id, 'plan.json'), video = path.join(SERIES, film, 'scenes', id, m[2]);
      const ps = statSafe(plan), vs = statSafe(video);
      if (!ps || !vs || lt <= vs.mtimeMs + 2000 || ps.mtimeMs > vs.mtimeMs + 2000) continue;
      if (libStale(film, id, { lt, vm: vs.mtimeMs, pm: ps.mtimeMs }) !== null) continue;
      const out = await new Promise((res) => execFile(process.execPath, ['--no-warnings', 'packages/backends/own/tools/render-blocky.ts', plan, path.join(path.dirname(video), '.libcheck.mp4'), '--lib', path.join(SERIES, film, 'lib'), '--cache-plan'],
        { cwd: ENGINE, encoding: 'utf8', windowsHide: true, timeout: 600000, maxBuffer: 1 << 26 }, (err, so) => res(err ? null : so)));
      let todo = null;
      try { const j = JSON.parse(out.slice(out.indexOf('{'), out.lastIndexOf('}') + 1)); todo = Number(j.todo); } catch { /* не разобран */ }
      if (todo === null || !Number.isFinite(todo)) return { key: `${film}/${id}`, error: true };
      const all = readJson(LIBCHECK, {}) || {};
      all[`${film}/${id}`] = { k: libKey(lt, vs.mtimeMs, ps.mtimeMs), todo, at: new Date().toISOString() };
      fs.mkdirSync(DATA, { recursive: true });
      writeJsonAtomic(LIBCHECK, all);
      return { key: `${film}/${id}`, todo };
    }
  }
  return null;
}

/** фильмы из частей: есть scenes/film-list.txt и нет общего плана render/film.json */
export function partFilms() {
  try { return fs.readdirSync(SERIES).filter((f) => fs.existsSync(path.join(SERIES, f, 'scenes', 'film-list.txt')) && !fs.existsSync(path.join(SERIES, f, 'render', 'film.json'))); } catch { return []; }
}

/** Библиотеки, рядом с которыми лежит несданная подмена (папка lib-new): пока она лежит, сцены фильма из частей на
 *  этой библиотеке студия сама не перерисовывает (staleParts ниже). Шапка студии показывает, с какого времени она
 *  лежит и чья (метка lib-new.owner.json от lib-swap.mjs; без метки: неизвестно). `series`: корень серий (пробы).
 *  [{ lib, film, since, minutes, who, held }]: held это число частей, которые ждут из-за неё. */
export function pendingSwaps(now = Date.now(), series = SERIES) {
  const out = [];
  let films = [];
  try { films = fs.readdirSync(series).filter((f) => fs.existsSync(path.join(series, f, 'scenes', 'film-list.txt')) && !fs.existsSync(path.join(series, f, 'render', 'film.json'))); } catch { /* серий нет */ }
  const libs = [...films.map((film) => ({ film, lib: path.join(series, film, 'lib') })), { film: null, lib: path.join(series, 'tests', 'town', 'lib') }];
  let stale = null;
  for (const { film, lib } of libs) {
    const dir = `${lib}-new`;
    let st;
    try { st = fs.statSync(dir); } catch { continue; }
    if (!st.isDirectory()) continue;
    const since = Math.min(st.birthtimeMs || st.mtimeMs, st.mtimeMs), owner = readJson(`${dir}.owner.json`, null);
    let held = 0;
    if (film && series === SERIES) { try { stale ??= staleParts(now); held = stale.filter((x) => x.film === film && x.libPending).length; } catch { /* */ } }
    out.push({ lib: path.relative(series, lib).split(path.sep).join('/'), film, since: new Date(since).toISOString(), minutes: Math.max(0, Math.round((now - since) / 60000)), who: typeof owner?.session === 'string' && owner.session !== 'без имени' && Date.parse(owner.at) >= since - 60000 ? owner.session : null, held });
  }
  return out;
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
      // ролик старше библиотеки: устарел, только если по ключам есть что рисовать (null — ключи ещё не проверены)
      const oldLib = !!vs && lt > vs.mtimeMs + 2000 && libStale(film, id, { lt, vm: vs.mtimeMs, pm: ps?.mtimeMs || 0 }) === true;
      if (!ps || (vs && ps.mtimeMs <= vs.mtimeMs + 2000 && !oldLib)) continue;
      const quietMin = Math.floor((now - ps.mtimeMs) / 60000);
      const held = hs[key] || null;
      const failed = failOf(key, plan);
      const why = failed ? `перерисовка падает: ${failed.why}` : held ? `удержана сессией «${held.session || '?'}» до ${new Date(held.until).toLocaleTimeString('ru-RU')}`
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
  // план фильма записала подгонка сцены по дублям (lib/scenefit.mjs, п. 11): его не правят руками, ждать тишины незачем
  const fit = readJson(path.join(DATA, 'scenefit.json'), null)?.films?.[film];
  const byFit = !!fit && Math.abs((Number(fit.filmMtime) || 0) - plan.mtimeMs) < 1500;
  if (!byFit && now - plan.mtimeMs < QUIET_MS) return why(`план правят: тишина ${Math.floor((now - plan.mtimeMs) / 60000)} мин из 10`);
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
