// «Скорость» (цель ночи 26.11.2026: каждая доработка ускоряет работу; по журналу видно, что ускоряет и что тормозит).
// Считается из того, что студия уже пишет, отдельный журнал не нужен:
//   заметки (data/notes.json): у каждой время создания, кому и когда передана (assigned.at), история статусов со
//     временем (в работе, исправлена, проверена), возвраты в работу;
//   очередь видеокарты (data/gpu/history.jsonl): у каждой задачи ожидание в очереди и время работы, код выхода;
//   решения по сценам (data/review.json: scenes.*.history): одобрения и «нужны правки» по сценам.
// Итог: сколько минут правка идёт от «написана» до «исправлена» и до ролика, где ждём дольше всего (очередь, решения,
// правки без исполнителя), сколько переделок и в каких сценах.
import fs from 'node:fs';
import path from 'node:path';
import { DATA, readJson } from './common.mjs';
import { loadNotes } from './notes.mjs';
import { readHistory } from './gpuq.mjs';
import { aiPrecision, SHEETS } from './sheets.mjs';
import { idleAfterBoots } from './resume.mjs';
import { limitState } from './limit.mjs';
import { handedSince } from './handed.mjs';
import { execFileSync } from 'node:child_process';
import { PROJECT } from './common.mjs';

/** строка «до/после» правки софта (список инженера п. 18; studio/ENGINEER.md: «у каждой правки замер до и после, строкой
 *  в studio/data/work-log.jsonl»): тот же журнал инженеров, поля at, session, kind, what, commit, measure (+ before, after) */
export const MARKS = path.join(DATA, 'work-log.jsonl');
export function addMark({ what, before, after, commit, session, kind = 'studio' }) {
  const rec = { at: new Date().toISOString(), session: String(session || '').slice(0, 100) || undefined, kind, what: String(what || '').slice(0, 300), ...(commit ? { commit: String(commit).slice(0, 60) } : {}), before: String(before || '').slice(0, 500), after: String(after || '').slice(0, 500) };
  if (!rec.what || !rec.before || !rec.after) throw new Error('нужны --what, --before и --after');
  rec.measure = `до: ${rec.before}; после: ${rec.after}`;
  fs.mkdirSync(DATA, { recursive: true });
  fs.appendFileSync(MARKS, JSON.stringify(rec) + '\n');
  return rec;
}
function readMarks(since) {
  try { return fs.readFileSync(MARKS, 'utf8').trim().split('\n').map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter((x) => x && Date.parse(x.at) >= since && (x.measure || (x.before && x.after))); } catch { return []; }
}
/** коммит в поле записи журнала («9c0f1007», «sancho-engine work/faceitem 4ba16d82»): любые 7+ шестнадцатеричных знаков */
const commitsOf = (m) => String(m.commit || '').match(/\b[0-9a-f]{7,40}\b/gi) || [];
const hasMark = (c, list) => list.some((m) => commitsOf(m).some((h) => c.commit.startsWith(h.slice(0, 7)) || h.startsWith(c.commit.slice(0, 7))));
/** коммиты софта студии за окно (студия, её инструменты, общие инструменты серии): у каждого должна быть строка до/после */
function softCommits(since) {
  try {
    const out = execFileSync('git', ['log', `--since=${new Date(since).toISOString()}`, '--format=%h|%s', '--', 'studio/lib', 'studio/bin', 'studio/server.mjs', 'studio/ui', 'studio/tools', 'series/tools'], { cwd: PROJECT, encoding: 'utf8', windowsHide: true, timeout: 10000, maxBuffer: 1 << 24 });
    return out.trim().split('\n').filter(Boolean).map((l) => { const i = l.indexOf('|'); return { commit: l.slice(0, i), subject: l.slice(i + 1).slice(0, 160) }; });
  } catch { return null; }
}

const MIN = 60000;
const median = (xs) => { const s = xs.filter((x) => Number.isFinite(x)).sort((a, b) => a - b); return s.length ? s[Math.floor((s.length - 1) / 2)] : null; };
const p90 = (xs) => { const s = xs.filter((x) => Number.isFinite(x)).sort((a, b) => a - b); return s.length ? s[Math.min(s.length - 1, Math.floor(s.length * 0.9))] : null; };
const r1 = (x) => (x == null ? null : Math.round(x * 10) / 10);
const fromPeople = (n) => n.author === 'owner' || n.author === 'manager';
const firstAfter = (n, status, after) => (n.history || []).map((e) => ({ s: e.status, t: Date.parse(e.time) })).find((e) => e.s === status && e.t >= after)?.t || null;

/** первый рендер сцены после времени t (из истории очереди: рендер этой сцены или черновик её фильма, успешный):
 *  «правка в ролике» */
function renderIndex(hist) {
  const by = new Map();
  for (const x of hist) {
    if (x.code !== 0 || !x.scene || !['render', 'draft', 'gpu', 'final'].includes(x.stage)) continue;
    const t = Date.parse(x.at);
    if (!by.has(x.scene)) by.set(x.scene, []);
    by.get(x.scene).push(t);
  }
  for (const l of by.values()) l.sort((a, b) => a - b);
  return (scene, t) => {
    if (!scene || !t) return null;
    const film = String(scene).split('/')[0];
    const cand = [...(by.get(scene) || []), ...(scene !== film ? by.get(film) || [] : [])].filter((x) => x >= t).sort((a, b) => a - b);
    return cand[0] || null;
  };
}

export function speedReport({ hours = 24, now = Date.now() } = {}) {
  const since = now - hours * 3600 * 1000;
  // ---- правки людей
  const all = loadNotes().filter(fromPeople);
  const histAll = readHistory(20000);
  const renderedAfter = renderIndex(histAll);
  const fresh = all.filter((n) => Date.parse(n.created) >= since);
  const rows = fresh.map((n) => {
    const t0 = Date.parse(n.created);
    const handed = n.assigned?.at ? Date.parse(n.assigned.at) : firstAfter(n, 'in_progress', t0);
    const fixed = firstAfter(n, 'fixed', t0);
    const inVideo = fixed ? renderedAfter(n.scene, fixed) : null;
    const verified = firstAfter(n, 'verified', t0);
    const back = (n.history || []).filter((e, i, h) => i > 0 && (e.status === 'open' || e.status === 'in_progress') && (h[i - 1].status === 'fixed' || h[i - 1].status === 'verified')).length;
    return { id: n.id, scene: n.scene, by: n.author, status: n.status, t0, handed, fixed, inVideo, verified, back };
  });
  const mins = (a, b) => (a && b && b >= a ? (b - a) / MIN : null);
  const notes = {
    count: rows.length,
    owner: rows.filter((r) => r.by === 'owner').length, manager: rows.filter((r) => r.by === 'manager').length,
    fixed: rows.filter((r) => r.fixed).length,
    toHanded: r1(median(rows.map((r) => mins(r.t0, r.handed)))),
    toFixed: r1(median(rows.map((r) => mins(r.handed || r.t0, r.fixed)))),
    total: r1(median(rows.map((r) => mins(r.t0, r.fixed)))),
    totalP90: r1(p90(rows.map((r) => mins(r.t0, r.fixed)))),
    toVideo: r1(median(rows.map((r) => mins(r.t0, r.inVideo)))),
    reopened: rows.filter((r) => r.back > 0).length,
    // сейчас ждут: правки без исполнителя и правки в работе дольше всего
    waitingHand: all.filter((n) => n.status === 'open' && !n.assigned).map((n) => ({ id: n.id, scene: n.scene, min: Math.round((now - Date.parse(n.created)) / MIN) })).sort((a, b) => b.min - a.min).slice(0, 5),
    longWork: all.filter((n) => n.status === 'in_progress').map((n) => { const t = (n.history || []).filter((e) => e.status === 'in_progress').map((e) => Date.parse(e.time)).pop() || Date.parse(n.updated || n.created); return { id: n.id, scene: n.scene, min: Math.round((now - t) / MIN), who: n.assigned?.what || n.assigned?.session || '' }; }).sort((a, b) => b.min - a.min).slice(0, 5),
  };
  // правки по сценам: где больше всего (сцена, к которой пишут много правок, ставится хуже всего)
  const byScene = new Map();
  for (const r of rows) byScene.set(r.scene || '—', (byScene.get(r.scene || '—') || 0) + 1);
  notes.scenes = [...byScene.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8).map(([scene, n]) => ({ scene, n }));

  // ---- очередь видеокарты
  const hist = histAll.filter((x) => Date.parse(x.at) >= since);
  const stages = new Map();
  for (const x of hist) {
    const k = x.stage || 'другое';
    const s = stages.get(k) || { stage: k, count: 0, runMin: 0, waitMin: 0, waits: [], fails: 0 };
    s.count++; s.runMin += (Number(x.seconds) || 0) / 60; s.waitMin += (Number(x.waited) || 0) / 60; s.waits.push((Number(x.waited) || 0) / 60);
    if (x.code !== 0 && x.code != null) s.fails++;
    stages.set(k, s);
  }
  const queue = {
    count: hist.length,
    runMin: Math.round(hist.reduce((a, x) => a + (Number(x.seconds) || 0), 0) / 60),
    waitMin: Math.round(hist.reduce((a, x) => a + (Number(x.waited) || 0), 0) / 60),
    medianWait: r1(median(hist.map((x) => (Number(x.waited) || 0) / 60))),
    fails: hist.filter((x) => x.code !== 0 && x.code != null).length,
    stages: [...stages.values()].map((s) => ({ stage: s.stage, count: s.count, runMin: Math.round(s.runMin), waitMin: Math.round(s.waitMin), medianWait: r1(median(s.waits)), fails: s.fails })).sort((a, b) => b.runMin - a.runMin),
    longestWaits: hist.map((x) => ({ label: x.label, session: x.session, min: Math.round((Number(x.waited) || 0) / 60), at: x.at })).sort((a, b) => b.min - a.min).slice(0, 5),
  };

  // ---- сам рендер (журналы studio/data/logs/*.log: итог render-blocky с фазами, кэшем и скоростью кадра)
  const renders = renderStats(since);

  // ---- решения по сценам: одобрения, «нужны правки» (переделка: сцена вернулась от владельца или менеджера)
  const review = readJson(path.join(DATA, 'review.json'), {}) || {};
  const decisions = { approved: 0, changes: 0, scenes: [] };
  for (const [ep, r] of Object.entries(review)) {
    for (const [id, rec] of Object.entries(r?.scenes || {})) {
      const h = (rec.history || []).filter((e) => Date.parse(e.time) >= since);
      const ch = h.filter((e) => e.status === 'changes').length, ap = h.filter((e) => e.status === 'approved').length;
      decisions.approved += ap; decisions.changes += ch;
      if (ch) decisions.scenes.push({ scene: `${ep}/${id}`, changes: ch });
    }
  }
  decisions.scenes.sort((a, b) => b.changes - a.changes);
  // первый экран «Выпуски» (просьба владельца 26.11.2026): секунд от открытия сайта до первого решения в этот приход
  const opens = [];
  for (const r of Object.values(review)) for (const rec of Object.values(r?.scenes || {})) for (const e of rec.history || []) if (Date.parse(e.time) >= since && Number(e.sinceOpen) > 0) opens.push(Number(e.sinceOpen));
  decisions.firstDecisionSec = opens.length ? Math.round(median(opens)) : null;
  decisions.firstDecisionN = opens.length;
  // подгонка сцен по дублям (lib/scenefit.mjs, список инженера, п. 11): сколько раз студия сама пересобрала план сцены
  // и сохранила одобрение; повторное одобрение после дублей — одобрение сцены, у которой уже было одобрение той же
  // постановки (его не должно быть: цель 0)
  const fits = { runs: 0, carried: 0, refused: 0, failed: 0, pending: 0, sec: null, reapproved: 0 };
  try {
    const secs = [];
    for (const l of fs.readFileSync(path.join(DATA, 'scenefit.jsonl'), 'utf8').trim().split('\n')) {
      let x; try { x = JSON.parse(l); } catch { continue; }
      if (!x || Date.parse(x.at) < since || x.skip) continue;
      if (x.pending) { fits.pending++; continue; }
      if (!x.ok) { fits.failed++; continue; }
      if (!x.changed) continue;
      fits.runs++;
      if (x.carried) fits.carried++; else if (x.approvedBefore) fits.refused++;
      if (x.ms > 0) secs.push(x.ms / 1000);
    }
    fits.sec = secs.length ? Math.round(median(secs)) : null;
  } catch { /* подгонок не было */ }
  for (const r of Object.values(review)) for (const rec of Object.values(r?.scenes || {})) {
    const h = (rec.history || []).filter((e) => e.status === 'approved');
    for (let i = 1; i < h.length; i++) if (Date.parse(h[i].time) >= since && h[i].staging && h.slice(0, i).some((e) => e.staging === h[i].staging)) fits.reapproved++;
  }
  // замер проверки кадров моделью (studio/tools/oai-measure.mjs): доля правок владельца, которые модель поймала бы
  let ai = [];
  try { const dir = path.join(DATA, 'ai-measure'); ai = fs.readdirSync(dir).filter((f) => f.endsWith('.json')).map((f) => readJson(path.join(dir, f), null)).filter(Boolean).sort((a, b) => (b.recall ?? 0) - (a.recall ?? 0)); } catch { /* замера нет */ }
  // точность модели по отметкам аниматоров (--issue верно, --false ложно) и минуты от отчёта модели до записанной проверки
  // листа (сколько аниматор размечает лист, с ожиданием вместе)
  let marks = null;
  try {
    const p = aiPrecision(), mins = [];
    for (const film of fs.readdirSync(SHEETS)) {
      for (const n of fs.readdirSync(path.join(SHEETS, film)).filter((x) => x.endsWith('.check.json'))) {
        const id = n.slice(0, -'.check.json'.length), rec = readJson(path.join(SHEETS, film, n), null), a = readJson(path.join(SHEETS, film, `${id}.ai.json`), null);
        if (!rec || !a || a.source !== rec.source || Date.parse(rec.time) < since) continue;
        const m = (Date.parse(rec.time) - Date.parse(a.at)) / 60000;
        if (m >= 0 && m < 600) mins.push(m);
      }
    }
    marks = { byClass: p.byClass, marks: p.marks, markMin: r1(median(mins)), checks: mins.length };
  } catch { /* листов нет */ }
  // правки к прежней версии ролика (lib/seen.mjs, список инженера п. 15): сайт шлёт, что смотрел автор; цель 0
  const seen = { known: 0, old: 0, pending: 0 };
  for (const n of loadNotes()) {
    if (!n?.seen || Date.parse(n.created) < since) continue;
    seen.known++;
    if (n.seen.old) seen.old++; else if (n.seen.pending) seen.pending++;
  }
  // ---- п. 18: правок владельца на сцену, ручных шагов аниматора, ожидание решений, мерки до/после у правок софта
  // правок людей на нарисованную сцену: правки окна на сцены, нарисованные в окне (успешный рендер или черновик)
  const drawn = new Set(hist.filter((x) => x.code === 0 && x.scene && ['render', 'draft', 'final', 'gpu'].includes(x.stage)).map((x) => x.scene));
  const noted = new Set(rows.map((r) => r.scene).filter(Boolean));
  const perScene = { notes: rows.length, drawn: drawn.size, noted: noted.size, perDrawn: drawn.size ? r1(rows.filter((r) => drawn.has(r.scene)).length / drawn.size) : null, perNoted: noted.size ? r1(rows.length / noted.size) : null };
  // ручные задачи аниматоров в очереди (не студия сама): рендер, черновик, раскадровка, проверки; и сами студией
  const auto = (x) => /^Студия/.test(String(x.session || ''));
  const work = hist.filter((x) => ['render', 'draft', 'board', 'plan', 'check', 'sheet', 'final'].includes(x.stage));
  const bySession = new Map();
  for (const x of work.filter((y) => !auto(y))) bySession.set(x.session || '—', (bySession.get(x.session || '—') || 0) + 1);
  const manual = { byHand: work.filter((x) => !auto(x)).length, renderByHand: work.filter((x) => !auto(x) && x.stage === 'render').length, auto: work.filter(auto).length, sessions: [...bySession.entries()].sort((a, b) => b[1] - a[1]).slice(0, 5).map(([session, n]) => ({ session, n })) };
  // ожидание решения: от проверенного листа сцены (сдана владельцу) до решения по ней
  const waits = [];
  for (const [ep, r] of Object.entries(review)) {
    for (const [id, rec] of Object.entries(r?.scenes || {})) {
      const chk = readJson(path.join(SHEETS, ep, `${id}.check.json`), null);
      const ready = chk ? Date.parse(chk.time) : NaN;
      for (const e of rec.history || []) {
        const t = Date.parse(e.time);
        if (t >= since && Number.isFinite(ready) && ready <= t) waits.push((t - ready) / MIN);
      }
    }
  }
  const decisionWait = { n: waits.length, median: r1(median(waits)), p90: r1(p90(waits)) };
  const marksList = readMarks(since), commits = softCommits(since);
  const marked = commits ? commits.filter((c) => hasMark(c, marksList)).length : null;
  // (запись журнала: before/after этой правки или measure старых записей инженеров)
  const softMarks = { marks: marksList.slice(-12).reverse().map((x) => ({ what: x.what, before: x.before || '', after: x.after || x.measure || '', commit: commitsOf(x)[0] || '', session: x.session || '' })), commits: commits ? commits.length : null, marked, unmarked: commits ? commits.filter((c) => !hasMark(c, marksList)).slice(0, 8) : [] };
  // простой после включения машины (lib/resume.mjs, п. 17): от включения до старта студии и до первой задачи; цель ≤5 мин
  let boots = [];
  try { boots = idleAfterBoots(since); } catch { /* журнала включений нет */ }
  // падения перерисовки, переданные хозяину сцены (lib/handed.mjs): минут от падения до того, как хозяин узнал
  let fails = null;
  try {
    const h = handedSince(since).filter((x) => x.kind === 'rerender-fail');
    const told = h.filter((x) => x.told).map((x) => (Date.parse(x.told) - Date.parse(x.at)) / MIN);
    fails = { n: h.length, told: told.length, waiting: h.length - told.length, toldMin: r1(median(told)), oldestUntoldMin: h.filter((x) => !x.told).map((x) => Math.round((now - Date.parse(x.at)) / MIN)).sort((a, b) => b - a)[0] ?? null };
  } catch { /* передач нет */ }
  // лимит подписки (lib/limit.mjs, п. 19): доля недели против доли лимита
  let limit = null;
  try { limit = limitState(now); } catch { /* показания нет */ }
  return { hours, since: new Date(since).toISOString(), now: new Date(now).toISOString(), notes, queue, renders, decisions, fits, seen, boots, perScene, manual, decisionWait, softMarks, limit, fails, ai, marks };
}

/** итоги рендеров по журналам очереди (studio/data/logs): где уходит время рендера */
function renderStats(since) {
  const dir = path.join(DATA, 'logs');
  let files = [];
  try { files = fs.readdirSync(dir).filter((f) => f.endsWith('.log')); } catch { return null; }
  const out = { runs: 0, wall: 0, phases: {}, shots: 0, cachedShots: 0, drawnFrames: 0, msPerFrame: [], soundMixed: 0, soundCached: 0 };
  for (const f of files) {
    const full = path.join(dir, f);
    let st; try { st = fs.statSync(full); } catch { continue; }
    if (st.mtimeMs < since || st.size > 8 * 1024 * 1024) continue;
    let text; try { text = fs.readFileSync(full, 'utf8'); } catch { continue; }
    const i = text.indexOf('\n{\n'); if (i < 0) continue;
    const j = text.indexOf('\n}\n', i); if (j < 0) continue;
    let r; try { r = JSON.parse(text.slice(i + 1, j + 2)); } catch { continue; }
    if (!r.phases || typeof r.wallSeconds !== 'number') continue;
    out.runs++; out.wall += r.wallSeconds;
    for (const [k, v] of Object.entries(r.phases)) out.phases[k] = (out.phases[k] || 0) + (Number(v) || 0);
    out.shots += Number(r.shots) || 0; out.cachedShots += Number(r.cached) || 0;
    const drawn = (Number(r.frames) || 0) * ((Number(r.drawn) || 0) / Math.max(1, Number(r.shots) || 1));
    out.drawnFrames += Math.round(drawn);
    if (r.msPerDrawnFrame > 0) out.msPerFrame.push(r.msPerDrawnFrame);
    if (r.sound === 'сведён') out.soundMixed++; else if (r.sound) out.soundCached++;
  }
  out.totalMin = Math.round(Object.values(out.phases).reduce((x, v) => x + v, 0) / 60);   // wallSeconds итога: только картинка
  out.cacheShare = out.shots ? Math.round((100 * out.cachedShots) / out.shots) : null;
  out.msPerFrame = out.msPerFrame.length ? Math.round(median(out.msPerFrame)) : null;
  out.phases = Object.entries(out.phases).map(([k, v]) => ({ phase: k, min: Math.round(v / 6) / 10 })).sort((a, b) => b.min - a.min);
  return out;
}

/** то же словами (bin/speed.mjs и итог координатору) */
export function speedText(r) {
  const m = (x) => (x == null ? '—' : x < 90 ? `${Math.round(x)} мин` : `${(x / 60).toFixed(1)} ч`);
  const n = r.notes, q = r.queue;
  const out = [`Скорость за ${r.hours} ч (с ${new Date(r.since).toLocaleString('ru-RU')}):`,
    `  правки: ${n.count} (владелец ${n.owner}, менеджер ${n.manager}), исправлено ${n.fixed}, вернулись в работу ${n.reopened}`,
    `  от правки: до передачи ${m(n.toHanded)}, от передачи до «исправлено» ${m(n.toFixed)}, всего до «исправлено» ${m(n.total)} (у 90% не дольше ${m(n.totalP90)}), до перерисованного ролика ${m(n.toVideo)}`,
    `  очередь: задач ${q.count}, работы ${m(q.runMin)}, ожидания ${m(q.waitMin)} (медиана ${m(q.medianWait)}), сбоев ${q.fails}`,
    ...q.stages.slice(0, 6).map((s) => `    ${s.stage.padEnd(8)} ${String(s.count).padStart(3)} задач, работа ${m(s.runMin)}, ожидание ${m(s.waitMin)}${s.fails ? `, сбоев ${s.fails}` : ''}`),
    q.longestWaits.length ? `  дольше всего ждали в очереди: ${q.longestWaits.slice(0, 3).map((x) => `${x.label} (${m(x.min)})`).join('; ')}` : null,
    n.waitingHand.length ? `  правки без исполнителя: ${n.waitingHand.map((x) => `#${x.id} ${m(x.min)}`).join(', ')}` : '  правок без исполнителя нет',
    n.longWork.length ? `  дольше всего в работе: ${n.longWork.slice(0, 3).map((x) => `#${x.id} ${x.scene || ''} ${m(x.min)}`).join('; ')}` : null,
    r.renders ? `  рендер (по журналам с итогом): прогонов ${r.renders.runs}, всего ${m(r.renders.totalMin)}; планы из кэша ${r.renders.cacheShare ?? '—'}%; нарисовано кадров ${r.renders.drawnFrames} (медиана ${r.renders.msPerFrame ?? '—'} мс на кадр); звук сведён заново ${r.renders.soundMixed}, из кэша ${r.renders.soundCached}; фазы: ${r.renders.phases.slice(0, 5).map((x) => `${x.phase} ${m(x.min)}`).join(', ')}` : null,
    r.ai?.length ? `  проверка кадров моделью: ${r.ai.map((x) => `${x.model} ловит ${x.recall}% правок (${x.caught} из ${x.answered}), находок на кадр ${x.issuesPerFrame}`).join('; ')}` : null,
    r.marks?.marks ? `  точность модели по отметкам аниматоров: ${Object.entries(r.marks.byClass).filter(([, v]) => v.n).map(([k, v]) => `${k} ${Math.round(v.precision * 100)}% из ${v.n}${v.muted ? ' (приглушён)' : ''}`).join(', ')}; разметка листа ${m(r.marks.markMin)} (листов ${r.marks.checks})` : null,
    r.decisions.firstDecisionN ? `  от открытия сайта до первого решения: медиана ${r.decisions.firstDecisionSec} с (приходов ${r.decisions.firstDecisionN})` : null,
    `  решения по сценам: одобрено ${r.decisions.approved}, «нужны правки» ${r.decisions.changes}${r.decisions.scenes.length ? ` (${r.decisions.scenes.slice(0, 4).map((x) => `${x.scene} ×${x.changes}`).join(', ')})` : ''}`,
    r.fails?.n ? `  падения перерисовки хозяину сцены: ${r.fails.n}, узнал ${r.fails.told} (медиана ${r.fails.toldMin ?? '—'} мин от падения)${r.fails.waiting ? `, ещё не узнал ${r.fails.waiting} (дольше всего ${r.fails.oldestUntoldMin} мин)` : ''}` : null,
    r.limit ? `  ${r.limit.line}${r.limit.mode === 'production' ? ' — ТОЛЬКО ПРОИЗВОДСТВО' : r.limit.mode === 'tight' ? ' — тесно' : ''}` : '  лимит подписки: показания нет (node studio/bin/limit.mjs set --used N --resets ISO)',
    r.perScene ? `  правок людей на нарисованную сцену: ${r.perScene.perDrawn ?? '—'} (нарисовано сцен ${r.perScene.drawn}, правок к ним ${Math.round((r.perScene.perDrawn || 0) * r.perScene.drawn)}; на сцену с правками ${r.perScene.perNoted ?? '—'}; цель ≤0,5)` : null,
    r.manual ? `  ручных задач аниматоров в очереди: ${r.manual.byHand} (рендеров ${r.manual.renderByHand}), сами студией: ${r.manual.auto}${r.manual.sessions.length ? `; больше всего: ${r.manual.sessions.map((x) => `${x.session} ${x.n}`).join(', ')}` : ''}` : null,
    r.decisionWait?.n ? `  ожидание решения по сцене (от проверенного листа): медиана ${m(r.decisionWait.median)}, у 90% не дольше ${m(r.decisionWait.p90)} (решений ${r.decisionWait.n})` : null,
    r.softMarks ? `  правки софта: коммитов ${r.softMarks.commits ?? '—'}, со строкой до/после ${r.softMarks.marked ?? '—'} (цель — все)${r.softMarks.marks.length ? `; последние: ${r.softMarks.marks.slice(0, 3).map((x) => `${x.what}: ${x.before ? `${x.before} → ` : ''}${x.after}`).join('; ')}` : ''}` : null,
    r.boots?.length ? `  после включения машины: ${r.boots.map((b) => `${new Date(b.boot).toLocaleString('ru-RU')}: студия через ${b.studioMin} мин, первая задача через ${b.firstTaskMin ?? '—'} мин`).join('; ')} (цель ≤5)` : null,
    r.seen?.known ? `  правки с сайта, где известно, что смотрел автор: ${r.seen.known}; к прежней версии ${r.seen.old} (цель 0), «уже исправлено, ролик рисуется» ${r.seen.pending}` : null,
    r.fits && (r.fits.runs || r.fits.failed || r.fits.pending || r.fits.reapproved) ? `  подгонка сцен по дублям (студия сама): ${r.fits.runs}, одобрение сохранено ${r.fits.carried}, постановка изменилась ${r.fits.refused}, не собралось ${r.fits.failed}, отложено ${r.fits.pending}; медиана ${r.fits.sec ?? '—'} с; повторных одобрений после дублей ${r.fits.reapproved} (цель 0)` : null,
    n.scenes.length ? `  больше всего правок: ${n.scenes.slice(0, 5).map((x) => `${x.scene} ${x.n}`).join(', ')}` : null];
  return out.filter(Boolean).join('\n');
}
