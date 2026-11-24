// Одобрение черновика: порядок «черновик -> одобрение (владелец или менеджер) -> чистовой 4K».
//
// Черновик фильма рисуется в 1280x720 из того же плана (series/<эп>/render/film.json): render-film.py --quality draft
// пишет render/film-draft.mp4 и render/film-draft.src (отпечаток того, что показывает черновик: filmPrint ниже).
// Владелец (в студии) или менеджер (на сайте проверки) смотрит черновик и жмёт «Всё готово: запустить финальный рендер 4K»
// или пишет заметки. Сразу после одобрения сервер сам запускает чистовой (lib/finalrun.mjs). Одобрение помнит отпечаток плана:
// план поменялся после одобрения, и оно устарело (нужен новый черновик изменённых планов и новое одобрение).
// Чистовой 4K (render-film.py --quality final) без одобрения текущего плана не начинается.
//
// Хранится в studio/data/review.json: { "<эп>": { film: { status, source, draft, time, by, quote?, history: [...] } } }
// by: 'owner' (кнопка в студии), 'owner-chat' (слова владельца в чате, с цитатой), 'manager:<имя>' (кнопка на сайте проверки).
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { DATA, SERIES, readJson, writeJsonAtomic, fileInfo, statSafe } from './common.mjs';
import { queueState } from './gpuq.mjs';

export const REVIEW_FILE = path.join(DATA, 'review.json');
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

function paths(ep) {
  const render = path.join(SERIES, ep, 'render');
  return { render, plan: path.join(render, 'film.json'), draft: path.join(render, 'film-draft.mp4'), draftSrc: path.join(render, 'film-draft.src'), final: path.join(render, 'film-4k.mp4'), pieces: path.join(render, 'pieces-draft') };
}

/** состояние проверки фильма эпизода: что нарисовано, по какому плану, что решили и кто (владелец или менеджер) */
export function filmReview(ep) {
  const p = paths(ep);
  if (!statSafe(p.plan)) return null;
  const print = filmPrint(p.plan);
  const draft = fileInfo(p.draft);
  let draftSrc = null; try { draftSrc = fs.readFileSync(p.draftSrc, 'utf8').trim() || null; } catch { /* */ }
  const pieces = (() => { try { return fs.readdirSync(p.pieces).filter((f) => /^piece-\d+\.mp4$/i.test(f)).sort().map((f) => fileInfo(path.join(p.pieces, f))).filter(Boolean); } catch { return []; } })();
  const rec = loadReview()[ep]?.film || null;
  const draftFresh = !!(draft && draftSrc && draftSrc === print);
  const approved = !!(rec && rec.status === 'approved' && rec.source === print);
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
    ep, print, state, stateRu: stalled ? 'черновик не дорисован: рендер остановлен, фильм не склеен' : REVIEW_RU[state], approved, draftFresh, stalled,
    draft: draft ? { ...draft, source: draftSrc } : null, pieces,
    final: fileInfo(p.final),
    record: rec, by: rec ? byRu(rec.by) : null, staleApproval: !!(rec && rec.status === 'approved' && rec.source !== print),
  };
}

/** решение владельца или менеджера (by: 'owner', 'owner-chat', 'manager:<имя>'): approve (одобрить черновик текущего
 *  плана) или changes (нужны правки) */
export function decide(ep, action, { by = 'owner', quote, note } = {}) {
  if (!/^episode\d+$/i.test(ep)) throw Object.assign(new Error('ep: episodeN'), { status: 400 });
  if (!['approve', 'changes'].includes(action)) throw Object.assign(new Error('action: approve или changes'), { status: 400 });
  by = String(by || 'owner').slice(0, 100);
  const cur = filmReview(ep);
  if (!cur) throw Object.assign(new Error(`нет плана фильма series/${ep}/render/film.json`), { status: 404 });
  if (action === 'approve' && !cur.draftFresh) throw Object.assign(new Error('одобрять нечего: черновика по текущему плану ещё нет'), { status: 409 });
  const all = loadReview();
  const prev = all[ep]?.film || {};
  const time = new Date().toISOString();
  const status = action === 'approve' ? 'approved' : 'changes';
  const entry = { time, status, by, source: cur.print, ...(quote ? { quote: String(quote).slice(0, 500) } : {}), ...(note ? { note: String(note).slice(0, 1000) } : {}) };
  all[ep] = { ...(all[ep] || {}), film: { status, source: cur.print, draft: cur.draft?.name || null, time, by, ...(quote ? { quote: entry.quote } : {}), history: [...(prev.history || []), entry].slice(-50) } };
  fs.mkdirSync(DATA, { recursive: true });
  writeJsonAtomic(REVIEW_FILE, all);
  return filmReview(ep);
}
