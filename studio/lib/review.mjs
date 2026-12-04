// Порядок фильма (решения владельца 25.11.2026: «монтаж делается только после принятого финального рендера анимации»;
// голос после одобрения черновика анимации и до финального рендера):
//   сценарий -> анимация (черновик по расчётной длине реплик, без новых дублей) -> ОДОБРЕНИЕ АНИМАЦИИ -> голоса
//   (только одобренные реплики) -> подгонка планов по дублям и финальный рендер анимации -> монтаж и звук ->
//   ОДОБРЕНИЕ МОНТАЖА -> выпуск.
// Подгонка по дублям меняет план (длины планов и время реплик), и отпечаток одобренного черновика к нему уже не
// подходит. Поэтому при одобрении снимается копия одобренных планов (data/review-snap), а после подгонки записывается
// `fit`: одобрение переносится на новый план, только если постановка та же (те же планы, герои, реплики; другие лишь
// длины, время и дубли) и у всех реплик есть дубли. Это проверяет sameStaging, а не слово сессии.
// Здесь два разных решения владельца или менеджера по каждому фильму:
//   film     одобрение анимации по сборке аниматора: у фильма с планом (series/<эп>/render/film.json) это черновик
//            film-draft.mp4, после одобрения сервер сам рисует финал; у фильма из частей (scenes/film-list.txt, части
//            уже нарисованы в финальном размере) это склейка film/<фильм>.mp4, и одобренная анимация и есть финал
//   montage  одобрение монтажа (series/<фильм>/edit/<фильм>-montage.mp4): возможно только для монтажа, собранного
//            после принятого финала анимации
// animationFinal(ep) отвечает, принят ли финал анимации: это ворота монтажа (bin/review.mjs gate --for montage).
//
// Одобрение черновика фильма с планом: порядок «черновик -> одобрение (владелец или менеджер) -> чистовой».
//
// Черновик фильма рисуется в 1280x720 из того же плана (series/<эп>/render/film.json): render-film.py --quality draft
// пишет render/film-draft.mp4 и render/film-draft.src (отпечаток того, что показывает черновик: filmPrint ниже).
// Владелец (в студии) или менеджер (на сайте проверки) смотрит черновик и жмёт «Всё готово: запустить финальный рендер 4K»
// или пишет заметки. Сразу после одобрения сервер сам запускает чистовой (lib/finalrun.mjs). Одобрение помнит отпечаток плана:
// план поменялся после одобрения, и оно устарело (нужен новый черновик изменённых планов и новое одобрение).
// Чистовой 4K (render-film.py --quality final) без одобрения текущего плана не начинается.
//
// Хранится в studio/data/review.json: { "<фильм>": { film: { status, source, draft, time, by, quote?, history: [...] }, montage: { то же } } }
// by: 'owner' (кнопка в студии), 'owner-chat' (слова владельца в чате, с цитатой), 'manager:<имя>' (кнопка на сайте проверки).
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { DATA, SERIES, readJson, writeJsonAtomic, fileInfo, statSafe } from './common.mjs';
import { queueState } from './gpuq.mjs';

import { loadSheet, sheetPrint, filmPaths } from './assets.mjs';
import * as Sheets from './sheets.mjs';
import * as Rer from './rerender.mjs';
import { filmVideo } from './join.mjs';
import { filmParts, blenderFilm } from './filmparts.mjs';
export const REVIEW_FILE = path.join(DATA, 'review.json');
/** папка фильма в series: episode1, ep2-beach */
export const FILM_ID = /^(episode\d+|ep\d+-[\w-]+)$/i;
export const REVIEW_RU = { none: 'черновика нет', drawing: 'черновик рисуется', waiting: 'ждёт решения', approved: 'одобрено', changes: 'нужны правки', stale: 'план изменён после черновика' };

/** отпечаток того, что показывает фильм: план, render/tune.json, все файлы библиотеки, все медиафайлы, названные в плане.
 *  Тот же считает series/tools/film_print.py (render-film.py): строки по порядку, sha256, 12 знаков. Поменялся голос,
 *  скин или настройка, и отпечаток другой: старое одобрение к новому фильму не подходит. */
const LIB = path.join(SERIES, 'tests', 'town', 'lib');
const MEDIA = ['.wav', '.ogg', '.mp3', '.flac', '.png', '.jpg', '.json'];
const sha = (b) => createHash('sha256').update(b).digest('hex');
function refsOf(x, out) {
  if (Array.isArray(x)) for (const v of x) refsOf(v, out);
  else if (x && typeof x === 'object') for (const v of Object.values(x)) refsOf(v, out);
  else if (typeof x === 'string' && x.length < 400 && MEDIA.some((e) => x.toLowerCase().endsWith(e))) out.add(x);
}
function walkLib(dir, rel, lines) {
  let list; try { list = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
  for (const d of list) {
    const full = path.join(dir, d.name), r = rel ? `${rel}/${d.name}` : d.name;
    if (d.isDirectory()) walkLib(full, r, lines);
    else { const st = statSafe(full); if (st) lines.push(`lib ${r} ${st.size} ${Math.floor(st.mtimeMs / 1000)}`); }
  }
}
const printCache = new Map();
export function filmPrint(planFile) {
  let raw; try { raw = fs.readFileSync(planFile); } catch { return null; }
  const st = statSafe(planFile);
  const hit = printCache.get(planFile);
  if (hit && hit.mtimeMs === st?.mtimeMs && Date.now() - hit.at < 3000) return hit.print;
  const dir = path.dirname(planFile);
  const lines = [`plan ${sha(raw)}`];
  try { lines.push(`tune ${sha(fs.readFileSync(path.join(dir, 'tune.json')))}`); } catch { lines.push('tune -'); }
  walkLib(LIB, '', lines);
  const refs = new Set();
  try { refsOf(JSON.parse(raw.toString('utf8')), refs); } catch { /* */ }
  for (const r of refs) {
    const full = path.isAbsolute(r) ? r : path.join(dir, r);
    const s = statSafe(full);
    if (s && s.isFile()) lines.push(`ref ${r} ${s.size} ${Math.floor(s.mtimeMs / 1000)}`);
  }
  const print = sha(Buffer.from(lines.sort().join('\n'), 'utf8')).slice(0, 12);
  printCache.set(planFile, { mtimeMs: st?.mtimeMs, at: Date.now(), print });
  return print;
}

/** кто решил, словами: byRu('manager:Аня') -> «менеджер Аня»; byRu(by, true) -> «менеджером Аня» (одобрено кем) */
export function byRu(by, instrumental = false) {
  const m = /^manager:(.+)$/s.exec(String(by || ''));
  if (m) return `${instrumental ? 'менеджером' : 'менеджер'} ${m[1]}`;
  if (by === 'owner-chat') return instrumental ? 'владельцем словами в чате' : 'владелец словами в чате';
  return instrumental ? 'владельцем' : 'владелец';
}

export function loadReview() { const v = readJson(REVIEW_FILE, null); return v && typeof v === 'object' && !Array.isArray(v) ? v : {}; }

// ------------------------------------------------------------------ копия одобренных планов и подгонка по дублям
const SNAP = path.join(DATA, 'review-snap');
/** планы фильма: общий план (render/film.json) или план каждой части по порядку списка */
function planFiles(ep) {
  const film = path.join(SERIES, ep, 'render', 'film.json');
  if (statSafe(film)) return [{ name: 'film', file: film }];
  return partsOf(ep).map((x) => ({ name: x.name, file: x.plan }));
}
/** реплики фильма и сколько из них с дублем (у реплики с дублем есть поле voice и файл на месте) */
export function voicesState(ep) {
  let lines = 0, voiced = 0; const missing = [];
  for (const pf of planFiles(ep)) {
    const pl = readJson(pf.file, null);
    for (const l of pl?.lines || []) {
      if (!l || typeof l.text !== 'string' || !l.text.trim()) continue;
      lines++;
      if (l.voice && statSafe(l.voice)) voiced++; else if (missing.length < 12) missing.push(`${pf.name === 'film' ? '' : pf.name + ': '}${l.who}: ${String(l.text).slice(0, 50)}`);
    }
  }
  return { lines, voiced, complete: lines > 0 && voiced === lines, missing };
}
/** постановка плана без длин: по ней видно, что после подгонки по дублям снято то же самое */
function stagingOf(pl) {
  return {
    shots: (pl?.shots || []).map((s) => ({ on: s.cam?.on ?? null, actors: Object.entries(s.actors || {}).map(([id, a]) => `${id}:${a.pose || ''}`).sort() })),
    lines: (pl?.lines || []).filter((l) => l && typeof l.text === 'string' && l.text.trim()).map((l) => `${l.who}|${l.text.trim()}`),
  };
}
/** чем нынешние планы отличаются от одобренных по постановке: пустой список = та же постановка */
export function sameStaging(ep) {
  const diffs = [];
  for (const pf of planFiles(ep)) {
    const was = readJson(path.join(SNAP, ep, `${pf.name}.json`), null), now = readJson(pf.file, null);
    if (!was) { diffs.push(`${pf.name}: нет копии одобренного плана`); continue; }
    // фильм с планом (эпизод 1): по сценам и битам сценария, как сцена (beatStaging ниже): дубли делят длинную реплику
    // вторым ракурсом, и число планов меняется, а постановка та же (список инженера, п. 11)
    if (pf.name === 'film' && Array.isArray(was._scenes) && Array.isArray(now?._scenes)) {
      const ids = (p) => p._scenes.map((s) => s.id).join(',');
      if (ids(was) !== ids(now)) { diffs.push(`сцены фильма другие (было ${was._scenes.length}, стало ${now._scenes.length})`); continue; }
      for (const s of now._scenes) diffs.push(...stagingDiff(beatStaging(was, was._scenes.find((x) => x.id === s.id)), beatStaging(now, s), `${s.id}: `));
      continue;
    }
    const a = stagingOf(was), b = stagingOf(now), tag = pf.name === 'film' ? '' : `${pf.name}: `;
    if (a.shots.length !== b.shots.length) { diffs.push(`${tag}планов было ${a.shots.length}, стало ${b.shots.length}`); continue; }
    const shot = a.shots.findIndex((s, i) => s.on !== b.shots[i].on || s.actors.join(',') !== b.shots[i].actors.join(','));
    if (shot >= 0) diffs.push(`${tag}план ${shot + 1}: другие герои, позы или камера`);
    if (a.lines.length !== b.lines.length) diffs.push(`${tag}реплик было ${a.lines.length}, стало ${b.lines.length}`);
    else { const li = a.lines.findIndex((l, i) => l !== b.lines[i]); if (li >= 0) diffs.push(`${tag}реплика ${li + 1} другая: «${b.lines[li].split('|')[1].slice(0, 40)}»`); }
  }
  return diffs;
}
function saveSnap(ep) {
  const dir = path.join(SNAP, ep);
  fs.rmSync(dir, { recursive: true, force: true });
  fs.mkdirSync(dir, { recursive: true });
  for (const pf of planFiles(ep)) { try { fs.copyFileSync(pf.file, path.join(dir, `${pf.name}.json`)); } catch { /* плана нет */ } }
}
/** одобрение держится за нынешний план: прямо (тот же отпечаток) или через записанную подгонку по дублям */
const holds = (rec, print) => !!rec && rec.status === 'approved' && (rec.source === print || rec.fit?.to === print);
/**
 * Подгонка по дублям без команды (просьба монтажёра 25.11.2026): анимация одобрена, отпечаток плана стал другим, а
 * постановка та же (те же планы, герои, позы, камера и реплики; изменились длины и дубли) и у всех реплик есть дубли.
 * Тогда одобрение переносится само, как по `review.mjs fit`. Изменилась постановка: одобрение устарело, как и было.
 * Отказ помнится минуту на отпечаток: сверка читает планы, а спрашивают состояние часто.
 */
const autoFitNo = new Map();
function autoFit(ep, rec, print) {
  if (!rec || rec.status !== 'approved' || !print || rec.source === print || rec.fit?.to === print) return rec;
  const key = `${ep}|${print}`;
  if (Date.now() - (autoFitNo.get(key) || 0) < 60000) return rec;
  let ok = false;
  try { ok = voicesState(ep).complete && sameStaging(ep).length === 0; } catch { ok = false; }
  if (!ok) { autoFitNo.set(key, Date.now()); return rec; }
  const all = loadReview(), r = all[ep]?.film;
  if (!r || r.status !== 'approved') return rec;
  const time = new Date().toISOString();
  r.fit = { from: r.source, to: print, time, by: 'студия: постановка та же, длины по дублям' };
  r.history = [...(r.history || []), { time, status: 'fit', by: r.fit.by, source: print, note: `подгонка по дублям (сама): отпечаток ${r.source} -> ${print}` }].slice(-50);
  writeJsonAtomic(REVIEW_FILE, all);
  return r;
}
/**
 * Подгонка по дублям после одобрения анимации: планы пересобраны под длины дублей, одобрение переносится на них.
 * Условия: анимация одобрена, постановка та же (sameStaging пуст), у всех реплик есть дубли.
 */
export function fit(ep, { by = 'agent' } = {}) {
  if (!FILM_ID.test(String(ep))) throw Object.assign(new Error('ep: папка фильма (episode1, ep2-beach)'), { status: 400 });
  const all = loadReview(), rec = all[ep]?.film;
  const cur = filmReview(ep);
  if (!cur) throw Object.assign(new Error('нет ни плана фильма, ни списка частей'), { status: 404 });
  if (!rec || rec.status !== 'approved') throw Object.assign(new Error('подгонять нечего: анимация ещё не одобрена'), { status: 409 });
  if (cur.approved && rec.source === cur.print) return cur;   // план не менялся: одобрение и так на нём
  const v = voicesState(ep);
  if (!v.complete) throw Object.assign(new Error(`подгонка по дублям рано: дублей нет у ${v.lines - v.voiced} реплик из ${v.lines} (${v.missing.slice(0, 3).join('; ')})`), { status: 409 });
  const diffs = sameStaging(ep);
  if (diffs.length) throw Object.assign(new Error(`это не подгонка по дублям, постановка изменилась: ${diffs.slice(0, 4).join('; ')}. Нужен новый черновик и новое одобрение анимации.`), { status: 409 });
  const time = new Date().toISOString();
  rec.fit = { from: rec.source, to: cur.print, time, by: String(by).slice(0, 100) };
  rec.history = [...(rec.history || []), { time, status: 'fit', by: rec.fit.by, source: cur.print, note: `подгонка по дублям: отпечаток ${rec.source} -> ${cur.print}` }].slice(-50);
  writeJsonAtomic(REVIEW_FILE, all);
  return filmReview(ep);
}

function paths(ep) {
  const render = path.join(SERIES, ep, 'render');
  return { render, plan: path.join(render, 'film.json'), draft: path.join(render, 'film-draft.mp4'), draftSrc: path.join(render, 'film-draft.src'), final: path.join(render, 'film-4k.mp4'), pieces: path.join(render, 'pieces-draft') };
}

/** части фильма без общего плана: порядок из scenes/film-list.txt, план и ролик каждой части */
function partsOf(film) {
  // (оба вида списка частей: lib/filmparts.mjs)
  return filmParts(film).map((x) => ({ name: x.id, plan: x.plan, video: x.video }));
}
/**
 * Одобрение анимации фильма из частей (пляж): аниматор собирает части в film/<фильм>.mp4, владелец или менеджер
 * смотрит сборку и одобряет. Отпечаток: планы частей по порядку; план части изменился после одобрения, и оно устарело.
 * Сборка годится для решения, пока ни одна часть не перерисована после неё. Части рисуются сразу в финальном размере,
 * поэтому одобренная анимация и есть финал анимации (отдельного финального рендера нет).
 */
function partsReview(film) {
  const parts = partsOf(film);
  if (!parts.length) return null;
  const lines = parts.map((x) => { let h = '-'; try { h = sha(fs.readFileSync(x.plan)); } catch { /* плана нет */ } return `part ${x.name} ${h}`; });
  const print = sha(Buffer.from(lines.join('\n'), 'utf8')).slice(0, 12);
  // нынешний ролик сборки: каждая сборка пишет новый файл с версией в имени, карта сборки указывает на него (lib/join.mjs)
  // Фильм, нарисованный в Blender (film-blender/<фильм>-blender*.mp4, lib/filmparts.mjs), новее склейки частей: сборка
  // это он. Он рисуется из планов сцен, поэтому устаревает, когда план сцены изменён после него (координатор
  // 04.12.2026). Финальный рендер sancho такое одобрение не запускает (kind 'parts', server.mjs) и голоса само не заказывает.
  const joined = fileInfo(filmVideo(film)), bl = fileInfo(blenderFilm(film));
  const blender = !!bl && (!joined || Date.parse(bl.mtime) >= Date.parse(joined.mtime));
  const draft = blender ? bl : joined;
  const newer = !draft ? [] : blender
    ? parts.filter((x) => planChanged(film, x, Date.parse(draft.mtime))).map((x) => x.name)
    : parts.filter((x) => { const st = statSafe(x.video); return !st || st.mtimeMs > Date.parse(draft.mtime) + 2000; }).map((x) => x.name);
  const draftFresh = !!draft && !newer.length;
  const rec = autoFit(film, loadReview()[film]?.film || null, print);
  const approved = holds(rec, print);
  let state;
  if (approved) state = 'approved';
  else if (rec && rec.status === 'changes' && rec.source === print && !(draftFresh && Date.parse(draft.mtime) > Date.parse(rec.time))) state = 'changes';
  else if (draftFresh) state = 'waiting';
  else if (draft) state = 'stale';
  else state = 'none';
  const stateRu = state === 'stale' ? (blender ? `фильм Blender устарел: после него изменены планы ${newer.slice(0, 6).join(', ')}${newer.length > 6 ? ` и ещё ${newer.length - 6}` : ''}; нарисовать заново` : `сборка частей устарела: после неё перерисованы ${newer.slice(0, 6).join(', ')}${newer.length > 6 ? ` и ещё ${newer.length - 6}` : ''}; аниматору собрать заново`)
    : state === 'none' ? 'сборки частей ещё нет' : state === 'waiting' ? 'анимация ждёт решения' : state === 'approved' ? 'анимация одобрена' : REVIEW_RU[state];
  return {
    ep: film, kind: 'parts', blender, what: 'animation', print, state, stateRu, approved, draftFresh, stalled: false,
    draft: draft ? { ...draft, source: print } : null, pieces: [], parts: parts.length, newer,
    final: approved ? draft : null, partFiles: parts,
    record: rec, by: rec ? byRu(rec.by) : null, staleApproval: !!(rec && rec.status === 'approved' && !approved),
  };
}

/**
 * План сцены изменён после фильма Blender (время draftT): по содержимому, не по времени файла (координатор 04.12.2026:
 * 28 планов ролика 4 тронуты ради перерисовки без правки). blender_film.py пишет в film-blender/render-log.jsonl хеш
 * плана, по которому нарисована сцена (plan_sha); последняя удачная запись сцены до сборки с тем же хешем, что у плана
 * сейчас: план не менялся. Сцены без такой записи (рендеры до 04.12.2026 18:00): по времени файла, как раньше.
 */
const blenderLogs = new Map();
function blenderShas(film) {
  const file = path.join(SERIES, film, 'film-blender', 'render-log.jsonl'), st = statSafe(file);
  if (!st) return [];
  const c = blenderLogs.get(file);
  if (c && c.mtime === st.mtimeMs) return c.rows;
  const rows = [];
  try {
    for (const l of fs.readFileSync(file, 'utf8').split('\n')) {
      if (!l.includes('"plan_sha"')) continue;
      try { const r = JSON.parse(l); if (r.ok && r.plan_sha) rows.push({ scene: r.scene, sha: r.plan_sha, at: Date.parse(String(r.at).replace(' ', 'T')) }); } catch { /* строка обрезана */ }
    }
  } catch { /* лог занят */ }
  blenderLogs.set(file, { mtime: st.mtimeMs, rows });
  return rows;
}
function planChanged(film, part, draftT) {
  const st = statSafe(part.plan);
  if (!st || st.mtimeMs <= draftT + 2000) return false;
  const last = blenderShas(film).filter((r) => r.scene === part.name && r.at <= draftT + 2000).pop();
  if (!last) return true;
  try { return sha(fs.readFileSync(part.plan)) !== last.sha; } catch { return true; }
}

/** состояние проверки анимации фильма: что нарисовано, по какому плану, что решили и кто (владелец или менеджер) */
export function filmReview(ep) {
  const p = paths(ep);
  if (!statSafe(p.plan)) return partsReview(ep);
  const print = filmPrint(p.plan);
  const draft = fileInfo(p.draft);
  let draftSrc = null; try { draftSrc = fs.readFileSync(p.draftSrc, 'utf8').trim() || null; } catch { /* */ }
  const pieces = (() => { try { return fs.readdirSync(p.pieces).filter((f) => /^piece-\d+\.mp4$/i.test(f)).sort().map((f) => fileInfo(path.join(p.pieces, f))).filter(Boolean); } catch { return []; } })();
  const rec = autoFit(ep, loadReview()[ep]?.film || null, print);
  const draftFresh = !!(draft && draftSrc && draftSrc === print);
  const approved = holds(rec, print);
  let state;
  if (approved) state = 'approved';
  // «нужны правки» по этому же отпечатку, пока после решения не нарисован новый черновик
  else if (rec && rec.status === 'changes' && rec.source === print && !(draftFresh && Date.parse(draft.mtime) > Date.parse(rec.time))) state = 'changes';
  else if (draftFresh) state = 'waiting';
  else if (pieces.some((x) => Date.parse(x.mtime) >= (statSafe(p.plan)?.mtimeMs || 0) - 2000)) state = 'drawing';
  else if (draft) state = 'stale';
  else state = 'none';
  // рисуется ли он на самом деле: билет черновика в очереди видеокарты (идёт или ждёт) или кусок менялся за последние
  // 15 минут. Иначе рендер оборван (25.11.2026: склейку прервали в 01:12, а студия часами писала «рисуется»)
  let stalled = false;
  if (state === 'drawing') {
    let queued = false;
    try { const q = queueState({ clean: false }); queued = [...q.running, ...q.waiting].some((t) => t.stage === 'draft' && (!t.scene || t.scene === ep)); } catch { /* очередь занята */ }
    const last = pieces.reduce((a, x) => Math.max(a, Date.parse(x.mtime) || 0), 0);
    stalled = !queued && Date.now() - last > 15 * 60000;
  }
  return {
    ep, kind: 'plan', what: 'animation', print, state, stateRu: stalled ? 'черновик не дорисован: рендер остановлен, фильм не склеен' : REVIEW_RU[state], approved, draftFresh, stalled,
    draft: draft ? { ...draft, source: draftSrc } : null, pieces,
    final: fileInfo(p.final),
    record: rec, by: rec ? byRu(rec.by) : null, staleApproval: !!(rec && rec.status === 'approved' && !approved),
  };
}

/** Принят ли финал анимации фильма: ворота монтажа. Фильм с планом: анимация одобрена и финальный рендер готов
 *  (файл новее одобрения). Фильм из частей: анимация одобрена (части нарисованы в финальном размере). */
export function animationFinal(ep) {
  const r = filmReview(ep);
  if (!r) return { accepted: false, why: 'нет ни плана фильма (render/film.json), ни списка частей (scenes/film-list.txt)' };
  if (!r.approved) return { accepted: false, why: r.staleApproval ? `анимация одобрена, но план после этого изменился: если это подгонка по дублям, запиши её (review.mjs fit --ep ${ep}), иначе нужен новый черновик и новое одобрение` : `анимация не одобрена: ${r.stateRu}`, state: r.state };
  // голоса делаются после одобрения анимации и до финала: без дублей у всех реплик финала нет
  const v = voicesState(ep);
  if (!v.complete) return { accepted: false, why: `анимация одобрена, дублей нет у ${v.lines - v.voiced} реплик из ${v.lines}: дальше голоса (монтажёр), потом подгонка и финальный рендер`, state: 'voices', voices: v };
  const since = Date.parse(r.record.fit?.time || r.record.time);
  if (r.kind === 'parts') {
    // части рисуются сразу в финальном размере: финал это части, нарисованные по нынешним (подогнанным) планам
    // фильм Blender: финал это фильм Blender, нарисованный после подгонки по нынешним планам
    const bv = r.blender && r.draft ? Date.parse(r.draft.mtime) : 0;
    const old = (r.partFiles || []).filter((x) => { const pv = statSafe(x.video), pp = statSafe(x.plan); return r.blender ? planChanged(ep, x, bv) || bv < since : !pv || (pp && pv.mtimeMs < pp.mtimeMs - 2000); }).map((x) => x.name);
    if (old.length) return { accepted: false, why: r.blender ? `анимация одобрена, дубли есть; фильм Blender не перерисован после подгонки по нынешним планам${bv >= since ? `: ${old.slice(0, 6).join(', ')}${old.length > 6 ? ` и ещё ${old.length - 6}` : ''}` : ''}` : `анимация одобрена, дубли есть; части не перерисованы по нынешним планам: ${old.slice(0, 6).join(', ')}${old.length > 6 ? ` и ещё ${old.length - 6}` : ''}`, state: 'final' };
    return { accepted: true, at: new Date(since).toISOString(), why: `анимация одобрена ${byRu(r.record.by, true)}, у всех реплик дубли, ${r.blender ? 'фильм Blender нарисован по подогнанным планам' : 'части нарисованы в финальном размере'}` };
  }
  if (!r.final || Date.parse(r.final.mtime) < since) return { accepted: false, why: 'анимация одобрена, дубли есть, финальный рендер ещё не готов', state: 'final' };
  return { accepted: true, at: r.final.mtime, why: `анимация одобрена ${byRu(r.record.by, true)}, у всех реплик дубли, финальный рендер готов` };
}

/** Одобрение монтажа: series/<фильм>/edit/<фильм>-montage.mp4. Монтаж, собранный до принятого финала анимации, не в
 *  счёт (early): его нельзя одобрить, он не идёт на одобрение. Отпечаток: размер и время файла монтажа. */
export function montageReview(ep) {
  const fin = animationFinal(ep);
  const video = fileInfo(path.join(SERIES, ep, 'edit', `${ep}-montage.mp4`));
  if (!video) return { ep, what: 'montage', kind: 'montage', state: 'none', stateRu: fin.accepted ? 'монтажа ещё нет' : 'монтаж начнётся после принятого финала анимации', approved: false, draftFresh: false, allowed: fin.accepted, why: fin.why, record: null, by: null };
  const print = `${video.size}:${Math.floor(Date.parse(video.mtime) / 1000)}`;
  const early = !fin.accepted || Date.parse(video.mtime) < Date.parse(fin.at);
  const rec = loadReview()[ep]?.montage || null;
  const approved = !early && !!rec && rec.status === 'approved' && rec.source === print;
  const state = early ? 'early' : approved ? 'approved' : rec && rec.status === 'changes' && rec.source === print ? 'changes' : 'waiting';
  const stateRu = { early: `монтаж собран до принятого финала анимации: не на одобрение (${fin.why})`, approved: 'монтаж одобрен', changes: 'по монтажу нужны правки', waiting: 'монтаж ждёт решения' }[state];
  return { ep, what: 'montage', kind: 'montage', print, state, stateRu, approved, draftFresh: !early, early, allowed: fin.accepted, why: fin.why, draft: video, record: rec, by: rec ? byRu(rec.by) : null };
}

/** Одобрение листа героев и реквизита (series/<фильм>/assets.json; правило владельца 26.11.2026: герои, костюмы и
 *  предметы готовятся до анимации). Отпечаток: состав листа (lib/assets.mjs sheetPrint): лист, в который добавили
 *  костюм или предмет, ждёт решения заново (stale). */
export function assetsReview(ep) {
  const sheet = loadSheet(ep);
  if (!sheet) return { ep, what: 'assets', kind: 'assets', state: 'none', stateRu: 'листа героев и реквизита ещё нет', approved: false, print: null, record: null, by: null };
  const print = sheetPrint(sheet), rec = loadReview()[ep]?.assets || null;
  const approved = !!rec && rec.status === 'approved' && rec.source === print;
  const state = approved ? 'approved' : rec && rec.status === 'changes' && rec.source === print ? 'changes' : rec && rec.status === 'approved' ? 'stale' : 'waiting';
  const stateRu = { approved: 'лист героев и реквизита одобрен', changes: 'по листу героев и реквизита нужны правки', stale: 'лист героев и реквизита изменился после одобрения: ждёт решения заново', waiting: 'лист героев и реквизита ждёт решения' }[state];
  return { ep, what: 'assets', kind: 'assets', print, state, stateRu, approved, record: rec, by: rec ? byRu(rec.by) : null };
}

// ------------------------------------------------------------------ одобрение по сценам
// Решение владельца 26.11.2026: владелец и менеджер одобряют каждую сцену (часть), как только она готова, а не весь фильм
// в конце (24 минуты подряд). Отпечаток сцены: у части фильма из частей её plan.json; у сцены фильма с планом её кусок
// плана (планы, реплики и подписи в её секундах), тот, по которому нарисован черновик (film-draft.shown.json). Сцена
// в плане изменилась: её одобрение устарело, она ждёт перерисовки. Все сцены одобрены и сборка (черновик) свежая: фильм
// одобряется сам тем же путём, что кнопкой (сервер, reviewDecision), с отметкой «все сцены одобрены».
const r3 = (x) => Math.round(x * 1000) / 1000;
function sliceOf(plan, sc) {
  const inside = (t) => t >= sc.t0 - 1e-6 && t < sc.t1 - 1e-6;
  const shots = (plan.shots || []).slice((sc.shot0 || 1) - 1, sc.shot1 || 0);
  const lines = (plan.lines || []).filter((l) => inside(l.t)).map((l) => ({ ...l, t: r3(l.t - sc.t0) }));
  const caps = (plan.captions || []).filter((c) => inside(c.t0)).map((c) => ({ ...c, t0: r3(c.t0 - sc.t0), t1: r3(c.t1 - sc.t0) }));
  return sha(Buffer.from(JSON.stringify({ shots, lines, caps }), 'utf8')).slice(0, 12);
}
/**
 * Постановка сцены фильма с планом по битам сценария (список инженера 26.11.2026, п. 11: подгонка одной сцены): по первому
 * плану каждого бита камера (на ком, рецепт), свет и герои (поза, лицо, место, реквизит); реплики (кто и что) и подписи.
 * Дубли меняют длины планов, время реплик, жесты, эффекты и орбиту камеры и делят длинную реплику вторым ракурсом (число
 * планов бита), но не это: замер 26.11.2026, сцены s04, s10, s21, s30, s35 собраны stagekit с дублями и без (у s21 16
 * планов без дублей и 14 с ними, у s30 8 и 9), у всех битов эти поля те же. Сцена ручной постановки (нет beatOf): по
 * каждому плану. Одобрение сцены держится, пока её постановка та же, что при решении (sceneReviews: «подогнана сама»).
 */
export function beatStaging(plan, sc) {
  const shots = (plan?.shots || []).slice((sc?.shot0 || 1) - 1, sc?.shot1 || 0);
  const bo = Array.isArray(sc?.beatOf) && sc.beatOf.length === shots.length ? sc.beatOf : null;
  const r2 = (v) => (typeof v === 'number' ? Math.round(v * 100) / 100 : v);
  const beats = [];
  shots.forEach((s, i) => {
    if (bo && i > 0 && bo[i] === bo[i - 1]) return;
    beats.push([s.cam?.on ?? null, s.cam?.rig ?? null, s.light ?? null,
      ...Object.entries(s.actors || {}).map(([id, a]) => [id, a.pose ?? '', a.face ?? '', (a.place || []).map(r2).join(','), (a.props || []).map((p) => p?.kind || '').join('+')].join('|')).sort()]);
  });
  const inside = (t) => !!sc && t >= sc.t0 - 1e-6 && t < sc.t1 - 1e-6;
  const lines = (plan?.lines || []).filter((l) => l && inside(l.t) && typeof l.text === 'string' && l.text.trim()).map((l) => `${l.who}|${l.text.trim()}`);
  const caps = (plan?.captions || []).filter((c) => c && inside(c.t0)).map((c) => String(c.text ?? ''));
  return { beats, lines, caps };
}
const stagingPrint = (plan, sc) => sha(Buffer.from(JSON.stringify(beatStaging(plan, sc)), 'utf8')).slice(0, 12);
/** чем постановка b отличается от a: пустой список — та же */
export function stagingDiff(a, b, tag = '') {
  const out = [];
  if (a.beats.length !== b.beats.length) out.push(`${tag}битов было ${a.beats.length}, стало ${b.beats.length}`);
  else { const bi = a.beats.findIndex((x, i) => JSON.stringify(x) !== JSON.stringify(b.beats[i])); if (bi >= 0) out.push(`${tag}бит ${bi + 1}: другие камера, свет, герои, позы, лица, места или реквизит`); }
  if (a.lines.length !== b.lines.length) out.push(`${tag}реплик было ${a.lines.length}, стало ${b.lines.length}`);
  else { const li = a.lines.findIndex((l, i) => l !== b.lines[i]); if (li >= 0) out.push(`${tag}реплика ${li + 1} другая: «${b.lines[li].split('|').slice(1).join('|').slice(0, 40)}»`); }
  if (JSON.stringify(a.caps) !== JSON.stringify(b.caps)) out.push(`${tag}подписи другие`);
  return out;
}
/** сколько реплик сцены с дублем (поле voice и файл на месте) */
function voicedOf(plan, sc) {
  const inside = (t) => t >= sc.t0 - 1e-6 && t < sc.t1 - 1e-6;
  let lines = 0, voiced = 0;
  for (const l of plan?.lines || []) { if (!l || !inside(l.t) || typeof l.text !== 'string' || !l.text.trim()) continue; lines++; if (l.voice && statSafe(l.voice)) voiced++; }
  return { lines, voiced };
}
/** отпечаток реплик сцены (кто и что говорит, по порядку): «одобрено с правками» держится за него, а не за картинку */
const linesPrint = (lines) => sha(JSON.stringify((lines || []).map((l) => [l.who || l.speaker || '', String(l.text || '')]))).slice(0, 12);
const SCENE_RU = { approved: 'одобрена', waiting: 'ждёт решения', unchecked: 'ждёт проверки листа кадров аниматором', changes: 'нужны правки', drawing: 'план новее ролика, ждёт перерисовки', stale: 'изменена после черновика, ждёт перерисовки', none: 'ещё не нарисована' };

/** сцены фильма на одобрение: { ep, kind, scenes: [{ id, key, title, t0, t1, print, state, stateRu, approved, by, time, note }], approved, total } */
export function sceneReviews(ep) {
  const recs = loadReview()[ep]?.scenes || {};
  const scenes = [];
  // лист кадров сцены (lib/sheets.mjs): к владельцу на решение сцена идёт только с листом, который аниматор проверил
  // (цель ночи 26.11.2026); листы фильма читаются один раз
  let sheetOf = () => null;
  try { const m = new Map(Sheets.filmScenes(ep).map((s) => [s.key, s])); sheetOf = (key) => { const sc = m.get(key); try { return sc ? Sheets.sceneState(sc) : null; } catch { return null; } }; } catch { /* листов нет */ }
  const item = (id, title, print, drawn, t0, t1, lp = null, stg = null, voiced = null) => {
    const rec = recs[id] || null;
    let state, sheet = null;
    // подгонка по дублям (п. 11): план сцены другой, а постановка по битам та же, что при решении: одобрение держится
    const fitted = !!(rec && rec.status === 'approved' && rec.source !== print && rec.staging && stg && rec.staging === stg);
    // «одобрить с правками» (список инженера, п. 10): реплики утверждены, голоса заказаны; правки картинки вносятся без
    // нового одобрения, пока реплики сцены те же
    if (rec && rec.status === 'approved' && (rec.source === print || fitted || (rec.withNotes && lp && rec.lines === lp))) state = 'approved';
    else if (!drawn) state = drawn === null ? 'none' : 'drawing';
    else {
      state = rec && rec.status === 'changes' && rec.source === print ? 'changes' : 'waiting';
      sheet = sheetOf(`${ep}/${id}`);
      if (sheet && sheet.state !== 'checked') state = 'unchecked';
    }
    const fitRu = state === 'approved' && fitted ? `одобрена; план подогнан по дублям, постановка та же${voiced && voiced.lines ? ` (дубли ${voiced.voiced} из ${voiced.lines})` : ''}` : null;
    return { id, key: `${ep}/${id}`, title: title || id, t0, t1, print, lines: lp, staging: stg, voiced, fitted: state === 'approved' && fitted, withNotes: !!(state === 'approved' && rec?.withNotes), state, stateRu: fitRu || (state === 'approved' && rec?.withNotes ? 'одобрена с правками: правки картинки вносятся без нового одобрения' : state === 'unchecked' && sheet ? `${SCENE_RU.unchecked} (${sheet.stateRu})` : SCENE_RU[state]), approved: state === 'approved', by: rec ? byRu(rec.by) : null, time: rec?.time || null, note: rec?.note || null };
  };
  const p = paths(ep);
  if (statSafe(p.plan)) {
    // фильм с планом: сцена видна в черновике, если её кусок плана тот же, что в нынешнем film.json
    const shown = readJson(path.join(p.render, 'film-draft.shown.json'), null), now = readJson(p.plan, null);
    const drawnBy = new Map((statSafe(p.draft) && shown?._scenes ? shown._scenes : []).map((s) => [s.id, sliceOf(shown, s)]));
    // кусками (render/pieces-draft, lib/sheets.mjs): сцена нарисована, как только готовы её куски по нынешнему
    // film-draft.json, не дожидаясь сборки всего черновика
    try {
      const dplan = readJson(path.join(p.render, 'film-draft.json'), null);
      const ready = new Set(Sheets.filmScenes(ep).filter((x) => x.pieces && x.video).map((x) => x.id));
      if (dplan?._scenes && ready.size) for (const s of dplan._scenes) if (ready.has(s.id)) drawnBy.set(s.id, sliceOf(dplan, s));
    } catch { /* кусков нет */ }
    for (const s of now?._scenes || []) {
      const print = sliceOf(now, s), was = drawnBy.get(s.id);
      const it = item(s.id, s.title, print, was === undefined ? null : was === print, s.t0, s.t1, linesPrint((now.lines || []).filter((l) => l.t >= s.t0 - 1e-6 && l.t < s.t1 - 1e-6)), stagingPrint(now, s), voicedOf(now, s));
      if (it.state === 'drawing') { it.state = 'stale'; it.stateRu = SCENE_RU.stale; }
      scenes.push(it);
    }
    return { ep, kind: 'plan', scenes, approved: scenes.filter((x) => x.approved).length, total: scenes.length };
  }
  // фильм из частей: часть видна, если её ролик нарисован не раньше её плана и не на прежней библиотеке
  let t = 0;
  const lt = Sheets.libTime(ep);
  for (const x of partsOf(ep)) {
    let print = null, title = x.name;
    try { const raw = fs.readFileSync(x.plan); print = sha(raw).slice(0, 12); title = JSON.parse(raw.toString('utf8')).title || x.name; } catch { /* плана нет */ }
    const pv = statSafe(x.video), pp = statSafe(x.plan);
    const drawn = !pv ? null : (!pp || pv.mtimeMs >= pp.mtimeMs - 2000) && (pv.mtimeMs >= lt - 2000 || Sheets.libStale(ep, x.name, { lt, vm: pv.mtimeMs, pm: pp?.mtimeMs || 0 }) !== true);
    const dur = Number(readJson(x.plan, null)?.shots?.reduce((a, s) => a + (Number(s.dur) || 0), 0)) || 0;
    const it = item(x.name, title, print, drawn, t, t + dur, linesPrint(readJson(x.plan, null)?.lines));
    // перерисовка этой части падает (lib/rerender.mjs FAILS): не «ждёт перерисовки», а причина
    if (it.state === 'drawing') { try { const f = Rer.failOf(`${ep}/${x.name}`, x.plan); if (f) { it.stateRu = `перерисовка падает: ${f.why}`; it.renderFail = { why: f.why, at: f.at }; } } catch { /* */ } }
    scenes.push(it);
    t += dur;
  }
  return { ep, kind: 'parts', scenes, approved: scenes.filter((x) => x.approved).length, total: scenes.length };
}

/** решение по одной сцене: approve или changes. allApproved: после него одобрены все сцены фильма (сервер тогда одобряет
 *  фильм, если сборка свежая) */
export function decideScene(ep, sceneId, action, { by = 'owner', note, sinceOpen } = {}) {
  if (!FILM_ID.test(String(ep))) throw Object.assign(new Error('ep: папка фильма (episode1, ep2-beach)'), { status: 400 });
  if (!['approve', 'approve_notes', 'changes'].includes(action)) throw Object.assign(new Error('action: approve, approve_notes (одобрить с правками) или changes'), { status: 400 });
  const cur = sceneReviews(ep), s = cur.scenes.find((x) => x.id === String(sceneId));
  if (!s) throw Object.assign(new Error(`у фильма ${ep} нет сцены ${sceneId}`), { status: 404 });
  if (action !== 'changes' && !['waiting', 'changes', 'approved'].includes(s.state)) throw Object.assign(new Error(`сцену ${sceneId} одобрять нельзя: ${s.stateRu}`), { status: 409 });
  by = String(by || 'owner').slice(0, 100);
  const all = loadReview(), prev = all[ep]?.scenes?.[s.id] || {}, time = new Date().toISOString(), status = action === 'changes' ? 'changes' : 'approved';
  const withNotes = action === 'approve_notes';
  // постановка сцены по битам (п. 11): по ней одобрение держится после подгонки плана по дублям
  const stg = s.staging ? { staging: s.staging } : {};
  // (мерка первого экрана «Выпуски»: секунд от открытия сайта до первого решения в этот приход)
  const open = Number(sinceOpen) > 0 && Number(sinceOpen) < 86400 ? { sinceOpen: Math.round(Number(sinceOpen)) } : {};
  const entry = { time, status, by, source: s.print, ...stg, ...open, ...(withNotes ? { withNotes: true, lines: s.lines } : {}), ...(note ? { note: String(note).slice(0, 1000) } : {}) };
  all[ep] = { ...(all[ep] || {}), scenes: { ...(all[ep]?.scenes || {}), [s.id]: { status, source: s.print, time, by, ...stg, ...(withNotes ? { withNotes: true, lines: s.lines } : {}), ...(note ? { note: entry.note } : {}), history: [...(prev.history || []), entry].slice(-20) } } };
  fs.mkdirSync(DATA, { recursive: true });
  writeJsonAtomic(REVIEW_FILE, all);
  const after = sceneReviews(ep);
  return { ...after, scene: after.scenes.find((x) => x.id === s.id), allApproved: after.total > 0 && after.approved === after.total };
}

/** решение владельца или менеджера (by: 'owner', 'owner-chat', 'manager:<имя>'): approve (одобрить) или changes (нужны
 *  правки). what: 'animation' (по умолчанию: черновик анимации текущего плана или сборка частей), 'montage' или 'assets'
 *  (лист героев и реквизита). */
export function decide(ep, action, { by = 'owner', quote, note, what = 'animation' } = {}) {
  if (!FILM_ID.test(String(ep))) throw Object.assign(new Error('ep: папка фильма (episode1, ep2-beach)'), { status: 400 });
  if (!['approve', 'changes'].includes(action)) throw Object.assign(new Error('action: approve или changes'), { status: 400 });
  by = String(by || 'owner').slice(0, 100);
  if (what === 'assets') {
    const m = assetsReview(ep);
    if (m.state === 'none') throw Object.assign(new Error(`листа героев и реквизита ещё нет: node studio/tools/assets.mjs collect --film ${ep}`), { status: 404 });
    const all = loadReview(), prev = all[ep]?.assets || {}, time = new Date().toISOString(), status = action === 'approve' ? 'approved' : 'changes';
    const entry = { time, status, by, source: m.print, ...(quote ? { quote: String(quote).slice(0, 500) } : {}), ...(note ? { note: String(note).slice(0, 1000) } : {}) };
    all[ep] = { ...(all[ep] || {}), assets: { status, source: m.print, time, by, ...(quote ? { quote: entry.quote } : {}), history: [...(prev.history || []), entry].slice(-50) } };
    fs.mkdirSync(DATA, { recursive: true });
    writeJsonAtomic(REVIEW_FILE, all);
    // отметка в самом листе: по ней проверка плана движка (правило asset) знает, что лист одобрен и не менялся
    try { const file = filmPaths(ep).sheet, sheet = loadSheet(ep); if (status === 'approved') sheet.approved = { print: m.print, by, time }; else delete sheet.approved; writeJsonAtomic(file, sheet); } catch { /* лист только что убрали */ }
    return assetsReview(ep);
  }
  if (what === 'montage') {
    const m = montageReview(ep);
    if (m.state === 'none') throw Object.assign(new Error('монтажа ещё нет'), { status: 404 });
    if (m.early) throw Object.assign(new Error(`решать по этому монтажу нельзя: ${m.stateRu}`), { status: 409 });
    const all = loadReview(), prev = all[ep]?.montage || {}, time = new Date().toISOString(), status = action === 'approve' ? 'approved' : 'changes';
    const entry = { time, status, by, source: m.print, ...(quote ? { quote: String(quote).slice(0, 500) } : {}), ...(note ? { note: String(note).slice(0, 1000) } : {}) };
    all[ep] = { ...(all[ep] || {}), montage: { status, source: m.print, draft: m.draft.name, time, by, ...(quote ? { quote: entry.quote } : {}), history: [...(prev.history || []), entry].slice(-50) } };
    fs.mkdirSync(DATA, { recursive: true });
    writeJsonAtomic(REVIEW_FILE, all);
    return montageReview(ep);
  }
  const cur = filmReview(ep);
  if (!cur) throw Object.assign(new Error(`нет ни плана фильма series/${ep}/render/film.json, ни списка частей series/${ep}/scenes/film-list.txt`), { status: 404 });
  if (action === 'approve' && !cur.draftFresh) throw Object.assign(new Error(cur.kind === 'parts' ? `одобрять нечего: ${cur.stateRu}` : 'одобрять нечего: черновика по текущему плану ещё нет'), { status: 409 });
  const all = loadReview();
  const prev = all[ep]?.film || {};
  const time = new Date().toISOString();
  const status = action === 'approve' ? 'approved' : 'changes';
  const entry = { time, status, by, source: cur.print, ...(quote ? { quote: String(quote).slice(0, 500) } : {}), ...(note ? { note: String(note).slice(0, 1000) } : {}) };
  all[ep] = { ...(all[ep] || {}), film: { status, source: cur.print, draft: cur.draft?.name || null, time, by, ...(quote ? { quote: entry.quote } : {}), history: [...(prev.history || []), entry].slice(-50) } };
  fs.mkdirSync(DATA, { recursive: true });
  if (action === 'approve') saveSnap(ep);   // копия одобренных планов: по ней потом сверяется подгонка по дублям
  writeJsonAtomic(REVIEW_FILE, all);
  return filmReview(ep);
}
