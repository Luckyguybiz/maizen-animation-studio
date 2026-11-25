// Порядок фильма (правило владельца 25.11.2026: «монтаж делается только после принятого финального рендера анимации»):
//   сценарий -> голоса -> анимация (черновик) -> ОДОБРЕНИЕ АНИМАЦИИ -> финальный рендер анимации -> монтаж и звук ->
//   ОДОБРЕНИЕ МОНТАЖА -> выпуск.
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

function paths(ep) {
  const render = path.join(SERIES, ep, 'render');
  return { render, plan: path.join(render, 'film.json'), draft: path.join(render, 'film-draft.mp4'), draftSrc: path.join(render, 'film-draft.src'), final: path.join(render, 'film-4k.mp4'), pieces: path.join(render, 'pieces-draft') };
}

/** части фильма без общего плана: порядок из scenes/film-list.txt, план и ролик каждой части */
function partsOf(film) {
  let text; try { text = fs.readFileSync(path.join(SERIES, film, 'scenes', 'film-list.txt'), 'utf8'); } catch { return []; }
  const out = [];
  for (const l of text.split(/\r?\n/)) {
    const m = /scenes[\\/]([^\\/]+)[\\/]([^\\/']+\.mp4)/i.exec(l);
    if (m) out.push({ name: m[1], plan: path.join(SERIES, film, 'scenes', m[1], 'plan.json'), video: path.join(SERIES, film, 'scenes', m[1], m[2]) });
  }
  return out;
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
  const draft = fileInfo(path.join(SERIES, film, 'film', `${film}.mp4`));
  const newer = draft ? parts.filter((x) => { const st = statSafe(x.video); return !st || st.mtimeMs > Date.parse(draft.mtime) + 2000; }).map((x) => x.name) : [];
  const draftFresh = !!draft && !newer.length;
  const rec = loadReview()[film]?.film || null;
  const approved = !!(rec && rec.status === 'approved' && rec.source === print);
  let state;
  if (approved) state = 'approved';
  else if (rec && rec.status === 'changes' && rec.source === print && !(draftFresh && Date.parse(draft.mtime) > Date.parse(rec.time))) state = 'changes';
  else if (draftFresh) state = 'waiting';
  else if (draft) state = 'stale';
  else state = 'none';
  const stateRu = state === 'stale' ? `сборка частей устарела: после неё перерисованы ${newer.slice(0, 6).join(', ')}${newer.length > 6 ? ` и ещё ${newer.length - 6}` : ''}; аниматору собрать заново`
    : state === 'none' ? 'сборки частей ещё нет' : state === 'waiting' ? 'анимация ждёт решения' : state === 'approved' ? 'анимация одобрена' : REVIEW_RU[state];
  return {
    ep: film, kind: 'parts', what: 'animation', print, state, stateRu, approved, draftFresh, stalled: false,
    draft: draft ? { ...draft, source: print } : null, pieces: [], parts: parts.length, newer,
    final: approved ? draft : null,
    record: rec, by: rec ? byRu(rec.by) : null, staleApproval: !!(rec && rec.status === 'approved' && rec.source !== print),
  };
}

/** состояние проверки анимации фильма: что нарисовано, по какому плану, что решили и кто (владелец или менеджер) */
export function filmReview(ep) {
  const p = paths(ep);
  if (!statSafe(p.plan)) return partsReview(ep);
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
    ep, kind: 'plan', what: 'animation', print, state, stateRu: stalled ? 'черновик не дорисован: рендер остановлен, фильм не склеен' : REVIEW_RU[state], approved, draftFresh, stalled,
    draft: draft ? { ...draft, source: draftSrc } : null, pieces,
    final: fileInfo(p.final),
    record: rec, by: rec ? byRu(rec.by) : null, staleApproval: !!(rec && rec.status === 'approved' && rec.source !== print),
  };
}

/** Принят ли финал анимации фильма: ворота монтажа. Фильм с планом: анимация одобрена и финальный рендер готов
 *  (файл новее одобрения). Фильм из частей: анимация одобрена (части нарисованы в финальном размере). */
export function animationFinal(ep) {
  const r = filmReview(ep);
  if (!r) return { accepted: false, why: 'нет ни плана фильма (render/film.json), ни списка частей (scenes/film-list.txt)' };
  if (!r.approved) return { accepted: false, why: `анимация не одобрена: ${r.stateRu}`, state: r.state };
  if (r.kind === 'parts') return { accepted: true, at: r.record.time, why: `анимация одобрена ${byRu(r.record.by, true)}; части нарисованы в финальном размере` };
  if (!r.final || Date.parse(r.final.mtime) < Date.parse(r.record.time)) return { accepted: false, why: 'анимация одобрена, финальный рендер ещё не готов', state: 'final' };
  return { accepted: true, at: r.final.mtime, why: `анимация одобрена ${byRu(r.record.by, true)}, финальный рендер готов` };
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

/** решение владельца или менеджера (by: 'owner', 'owner-chat', 'manager:<имя>'): approve (одобрить) или changes (нужны
 *  правки). what: 'animation' (по умолчанию: черновик анимации текущего плана или сборка частей) или 'montage'. */
export function decide(ep, action, { by = 'owner', quote, note, what = 'animation' } = {}) {
  if (!FILM_ID.test(String(ep))) throw Object.assign(new Error('ep: папка фильма (episode1, ep2-beach)'), { status: 400 });
  if (!['approve', 'changes'].includes(action)) throw Object.assign(new Error('action: approve или changes'), { status: 400 });
  by = String(by || 'owner').slice(0, 100);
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
  writeJsonAtomic(REVIEW_FILE, all);
  return filmReview(ep);
}
