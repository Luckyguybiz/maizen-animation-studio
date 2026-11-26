// Финал эпизода по кускам (список инженера 26.11.2026, п. 12, Р14: финальный проход после последнего одобрения шёл
// около 37 минут). Кусок черновика (те же куски, что у series/tools/render-film.py: целые планы, около 3600 кадров)
// рисуется финалом сам, как только все его сцены одобрены (и «с правками», и подогнанные по дублям) и у всех их реплик
// есть дубли: студия ставит render-film.py --quality final --only K обычной задачей очереди (этап final), по одному куску
// за раз (ворота куска проверяет сам render-film.py: review.mjs gate --for piece). Кусок, чья часть плана, голоса, tune и
// библиотека не менялись после удачного финала, снова не ставится; render-film.py и сам пропускает уже нарисованный тот
// же кусок по ключам движка. Финал фильма целиком — прежним путём и с прежними воротами всего фильма.
//   data/final-pieces.json  { <фильм>: { <K>: { print, scenes, at, pid, ok, failedAt } } }
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { DATA, SERIES, readJson, writeJsonAtomic, statSafe } from './common.mjs';
import { sceneReviews } from './review.mjs';
import { finalMisses } from './sheets.mjs';

export const STATE = path.join(DATA, 'final-pieces.json');
const PIECE = 3600;
const sha = (s) => createHash('sha256').update(s).digest('hex').slice(0, 16);
// round() Питона (к чётному на ровной половине): куски те же, что у render-film.py
const pyRound = (x) => { const f = Math.floor(x), d = x - f; return d === 0.5 ? (f % 2 === 0 ? f : f + 1) : d < 0.5 ? f : f + 1; };

/** куски фильма, как их режет render-film.py: [{ k, s0, s1, frames, t0, t1 }] */
export function filmPieces(film, piece = PIECE) {
  const fps = Number(film?.fps) || 30, out = [];
  let start = 1, frames = 0, t = 0, t0 = 0;
  (film?.shots || []).forEach((s, i) => {
    frames += pyRound((Number(s.dur) || 0) * fps);
    t += Number(s.dur) || 0;
    if (frames >= piece || i === film.shots.length - 1) { out.push({ k: out.length + 1, s0: start, s1: i + 1, frames, t0, t1: t }); start = i + 2; frames = 0; t0 = t; }
  });
  return out;
}

/** отпечаток того, что показывает кусок: его планы, реплики, подписи, звуки и музыка в его секундах, размер, tune,
 *  время библиотеки и файлы голосов его реплик */
function piecePrint(ep, film, p) {
  const inside = (x) => x >= p.t0 - 1e-6 && x < p.t1 - 1e-6;
  const lines = (film.lines || []).filter((l) => inside(l.t));
  const render = path.join(SERIES, ep, 'render');
  const body = {
    shots: film.shots.slice(p.s0 - 1, p.s1), lines, caps: (film.captions || []).filter((c) => inside(c.t0)),
    cues: (film.audio?.cues || []).filter((c) => inside(c.t)), music: (film.audio?.music || []).filter((m) => (m.t1 ?? Infinity) > p.t0 && (m.t0 ?? m.t ?? 0) < p.t1),
    size: [film.width, film.height, film.fps], tune: (() => { try { return fs.readFileSync(path.join(render, 'tune.json'), 'utf8'); } catch { return null; } })(),
    lib: Math.floor((statSafe(path.join(SERIES, 'tests', 'town', 'lib', 'manifest.json'))?.mtimeMs || 0) / 1000),
    voices: lines.map((l) => (l.voice ? Math.floor((statSafe(l.voice)?.mtimeMs || 0) / 1000) : 0)),
  };
  return sha(JSON.stringify(body));
}

const load = () => readJson(STATE, {}) || {};
function save(all) { fs.mkdirSync(DATA, { recursive: true }); writeJsonAtomic(STATE, all); }

/** куски фильма и их готовность к финалу: [{ k, s0, s1, scenes, ready, why, print, drawn }] */
export function piecesState(ep) {
  const film = readJson(path.join(SERIES, ep, 'render', 'film.json'), null);
  if (!film?._scenes) return [];
  const byId = new Map(sceneReviews(ep).scenes.map((s) => [s.id, s]));
  const st = load()[ep] || {};
  return filmPieces(film).map((p) => {
    const scenes = film._scenes.filter((s) => s.shot0 <= p.s1 && s.shot1 >= p.s0).map((s) => s.id);
    const bad = scenes.map((id) => byId.get(id)).filter((s) => !s || !s.approved || (s.voiced && s.voiced.voiced < s.voiced.lines));
    const print = piecePrint(ep, film, p), rec = st[p.k] || null;
    // промахи стандарта в планах куска по кэшу проверки фильма: финал с --final их не пропустит — не ставить (null: кэш
    // не по нынешнему плану, решат ворота render-film.py)
    let std = null; try { std = finalMisses(ep, p.s0, p.s1); } catch { std = null; }
    const why = bad.length ? `${bad.length} из ${scenes.length} сцен не готовы` : std?.length ? `стандарт: ${std.length} промахов без accept в плане` : null;
    return { ...p, scenes, ready: !bad.length && !std?.length, why, std: std ? std.length : null, print, drawn: !!(rec?.ok && rec.print === print), rec };
  });
}

/** сколько кусков фильма уже нарисовано финалом по нынешним отпечаткам (без сверки решений: для процента готовности) */
export function finalDrawn(ep) {
  const film = readJson(path.join(SERIES, ep, 'render', 'film.json'), null);
  if (!film?.shots) return null;
  const st = load()[ep] || {}, list = filmPieces(film);
  const done = list.filter((p) => st[p.k]?.ok && st[p.k].print === piecePrint(ep, film, p));
  // кадры, которые финалу ещё рисовать, и размер финала: по ним оценка финала из замеров очереди (releases.mjs finalEstimate)
  return { total: list.length, drawn: done.length, leftFrames: list.filter((p) => !done.includes(p)).reduce((a, p) => a + p.frames, 0), size: film.width && film.height ? `${film.width}x${film.height}` : null, pieceFrames: list.map((p) => p.frames) };
}

/** что поставить следующим: кусок готов, по нынешнему отпечатку финала нет, не падал последние 30 минут */
export function nextPiece(ep, now = Date.now()) {
  return piecesState(ep).find((p) => p.ready && !p.drawn && !(p.rec?.print === p.print && p.rec?.failedAt && now - Date.parse(p.rec.failedAt) < 30 * 60000)) || null;
}
export function markStarted(ep, p, pid) {
  const all = load();
  all[ep] = { ...(all[ep] || {}), [p.k]: { print: p.print, scenes: p.scenes, at: new Date().toISOString(), pid } };
  save(all);
}
/** финал куска кончился (код выхода render-film.py известен серверу, что его запустил) */
export function finish(ep, k, ok) {
  const all = load(), r = all[ep]?.[k];
  if (!r) return;
  all[ep][k] = { ...r, ...(ok ? { ok: true, done: new Date().toISOString() } : { failedAt: new Date().toISOString() }) };
  save(all);
}
/** финал куска, запущенный до перезапуска сервера (кода выхода нет): по подписи куска (render/pieces/piece-KK.sig.json,
 *  поле final — отпечаток байтов film.json, по которым он нарисован; или подпись записана после запуска) */
export function settle(ep, alive) {
  const all = load(), st = all[ep] || {};
  let changed = null, stamp = null;
  try { stamp = sha(fs.readFileSync(path.join(SERIES, ep, 'render', 'film.json'))); } catch { /* */ }
  for (const [k, r] of Object.entries(st)) {
    if (!r.pid || r.ok || r.failedAt || alive(r.pid)) continue;
    const out = path.join(SERIES, ep, 'render', 'pieces', `piece-${String(k).padStart(2, '0')}.mp4`), sigFile = out.replace('.mp4', '.sig.json');
    const sig = readJson(sigFile, null), ss = statSafe(sigFile);
    const ok = !!statSafe(out) && !!sig?.final && (sig.final === stamp || (!!ss && ss.mtimeMs >= Date.parse(r.at) - 2000));
    st[k] = { ...r, ...(ok ? { ok: true, done: new Date().toISOString() } : { failedAt: new Date().toISOString() }) };
    changed = { k: Number(k), ok };
  }
  if (changed) { all[ep] = st; save(all); }
  return changed;
}
