// Автоматика локальных моделей: общие пути и чтение отчётов. Пишет отчёты bin/ai-watch.mjs, читают bin/ai.mjs report,
// страница студии (файлы лежат в studio/data/ai и отдаются как /files/data/ai/...) и агенты.
//
// За чем следит сторож («цель»):
//   сцена: папка с plan.json, ролики лежат прямо в ней. Ключ как в студии: "scene1", "ep2-beach/part3", "episode1/s04".
//   фильм: папка с film.json (общий план фильма), ролики в ней и в подпапках (pieces, preview). Ключ: "episode1/film".
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { DATA, SERIES, LOGS, readJson } from './common.mjs';

export const AI_DIR = path.join(DATA, 'ai');
export const CRITIC_DIR = path.join(AI_DIR, 'critic');   // critic/<цель>/<имя ролика>.json и кадры с замечаниями в critic/<цель>/frames
export const LINES_DIR = path.join(AI_DIR, 'lines');     // lines/<сцена>.json
export const STATE_FILE = path.join(AI_DIR, 'watch-state.json');
export const STATUS_FILE = path.join(AI_DIR, 'status.json');   // что делает сторож сейчас: для страницы студии
export const FORCED_FILE = path.join(AI_DIR, 'forced.jsonl');  // заявки «проверь это»
export const PID_FILE = path.join(AI_DIR, 'watch.pid');
export const WATCH_LOG = path.join(LOGS, 'ai-watch.log');

export const safeKey = (key) => key.replace(/[\\/]/g, '__');

/** папка сцены -> ключ сцены: series/scenes/scene1 -> "scene1", series/ep2-beach/scenes/part3 -> "ep2-beach/part3" */
export function sceneKeyOf(dir) {
  const parts = path.relative(SERIES, dir).split(path.sep).filter(Boolean);
  if (fs.existsSync(path.join(dir, 'film.json')) && !fs.existsSync(path.join(dir, 'plan.json'))) return `${parts[0] || path.basename(dir)}/film`;
  if (parts.length === 2 && parts[0] === 'scenes') return parts[1];
  if (parts.length === 3 && parts[1] === 'scenes') return `${parts[0]}/${parts[2]}`;
  return parts.join('/');
}

function walkDirs(root, depth, out) {
  let list; try { list = fs.readdirSync(root, { withFileTypes: true }); } catch { return out; }
  const has = (n) => list.some((d) => d.isFile() && d.name === n);
  if (has('plan.json')) out.push({ dir: root, kind: 'scene', planFile: path.join(root, 'plan.json') });
  else if (has('film.json')) out.push({ dir: root, kind: 'film', planFile: path.join(root, 'film.json') });
  if (depth > 0) for (const d of list) if (d.isDirectory() && !d.name.startsWith('.') && d.name !== 'node_modules') walkDirs(path.join(root, d.name), depth - 1, out);
  return out;
}

/** все цели: сцены и фильмы (до 4 уровней от series) */
export function targets() {
  return walkDirs(SERIES, 4, []).map((t) => ({ ...t, key: sceneKeyOf(t.dir) }));
}
export const sceneDirs = () => targets().map((t) => t.dir);

/** ключ -> цель (или null) */
export function targetOf(key) {
  const all = targets();
  return all.find((t) => t.key === key) || all.find((t) => path.basename(t.dir) === key) || null;
}
export const sceneDirOf = (key) => targetOf(key)?.dir || null;

/** цель, которой принадлежит ролик (сцена: ролик в её папке; фильм: в папке фильма или её подпапке) */
export function targetOfVideo(file) {
  const dir = path.dirname(path.resolve(file));
  const all = targets();
  return all.find((t) => t.dir === dir) || all.find((t) => t.kind === 'film' && path.dirname(dir) === t.dir) || null;
}

function mp4In(dir) {
  let list; try { list = fs.readdirSync(dir, { withFileTypes: true }); } catch { return []; }
  return list.filter((d) => d.isFile() && /\.mp4$/i.test(d.name)).map((d) => {
    const file = path.join(dir, d.name); const st = fs.statSync(file);
    return { file, name: d.name, mtimeMs: st.mtimeMs, size: st.size };
  });
}

/** ролики цели, новые первыми: у сцены прямо в папке, у фильма ещё и в подпапках (pieces, preview) */
export function sceneVideos(dir) {
  let out = mp4In(dir);
  if (fs.existsSync(path.join(dir, 'film.json')) && !fs.existsSync(path.join(dir, 'plan.json'))) {
    let list = []; try { list = fs.readdirSync(dir, { withFileTypes: true }); } catch { /* */ }
    for (const d of list) if (d.isDirectory() && !d.name.startsWith('.')) out = out.concat(mp4In(path.join(dir, d.name)));
  }
  return out.sort((a, b) => b.mtimeMs - a.mtimeMs);
}

/**
 * имя ролика для отчёта: у фильма ролики лежат в подпапках (pieces, pieces-draft, preview) с одинаковыми именами,
 * поэтому к имени добавляется подпапка: pieces-draft__piece-01
 */
export function videoStem(video) {
  const dir = path.dirname(path.resolve(video)); const stem = path.basename(video, path.extname(video));
  const top = fs.existsSync(path.join(dir, 'film.json')) || fs.existsSync(path.join(dir, 'plan.json'));
  return top ? stem : `${path.basename(dir)}__${stem}`;
}
export function criticReportFile(key, video) { return path.join(CRITIC_DIR, safeKey(key), `${videoStem(video)}.json`); }
export function linesReportFile(key) { return path.join(LINES_DIR, `${safeKey(key)}.json`); }

/** отчёт критика по ролику; fresh: сделан именно для этой версии файла */
export function criticReportFor(key, v) {
  const r = readJson(criticReportFile(key, v.file), null);
  if (!r) return null;
  return { ...r, fresh: r.videoSize === v.size && Math.abs(Date.parse(r.videoMtime) - v.mtimeMs) < 2000 };
}

/** Движение ролика против референсов (studio/tools/motion-ref.py --check; эталон studio/motion-ref, решение владельца
 *  25.11.2026 «делать как у референсов»): профиль считается процессором, без видеокарты, и лежит рядом с отчётом
 *  критика (<ролик>.motion.json) для этой версии файла. Возвращает отчёт или null, если посчитать не удалось. */
export function motionReportFile(key, video) { return path.join(CRITIC_DIR, safeKey(key), `${videoStem(video)}.motion.json`); }
export function motionReport(key, v, { compute = true } = {}) {
  const file = motionReportFile(key, v.file);
  const r = readJson(file, null);
  if (r && r.videoSize === v.size && Math.abs(Date.parse(r.videoMtime) - v.mtimeMs) < 2000) return r;
  if (!compute) return null;
  const tool = path.join(path.dirname(path.dirname(fileURLToPath(import.meta.url))), 'tools', 'motion-ref.py');
  const tmp = `${file}.${process.pid}.tmp`;
  try {
    fs.mkdirSync(path.dirname(file), { recursive: true });
    execFileSync('python', [tool, v.file, '--check', '--out', tmp], { stdio: 'ignore', windowsHide: true, timeout: 15 * 60000 });
    const j = readJson(tmp, null);
    fs.rmSync(tmp, { force: true });
    if (!j?.check) return null;
    const out = { video: v.file, videoSize: v.size, videoMtime: new Date(v.mtimeMs).toISOString(), at: new Date().toISOString(), check: j.check,
      profile: Object.fromEntries(Object.entries(j).filter(([k]) => !['perShot', 'check'].includes(k))) };
    fs.writeFileSync(tmp, JSON.stringify(out, null, 1)); fs.renameSync(tmp, file);
    return out;
  } catch { try { fs.rmSync(tmp, { force: true }); } catch { /* */ } return null; }
}
/** строки отчёта о движении: что вне полосы референсов */
export function motionText(m) {
  if (!m) return 'движение против референсов: не посчитано (python studio/tools/motion-ref.py РОЛИК --check)';
  const off = m.check.off;
  if (!off.length) return `движение против референсов (${m.check.refs.join(', ')}): в полосе по всем мерам`;
  return `движение против референсов (${m.check.refs.join(', ')}; разбор studio/motion-ref/README.md):` +
    off.map((r) => `\n- ${r.what}: ${r.value} ${r.unit}, у референсов ${r.refMin}-${r.refMax} (${r.verdict})`).join('');
}

/** сводка по цели: ролики с отчётами критика (новые первыми), отчёт вычитки реплик (только у сцен) */
export function sceneReport(key) {
  const t = targetOf(key);
  if (!t) return null;
  const videos = sceneVideos(t.dir).map((v) => ({ ...v, critic: criticReportFor(t.key, v) }));
  const newest = videos[0] || null;
  const lines = t.kind === 'scene' ? readJson(linesReportFile(t.key), null) : null;
  let planMtime = 0; try { planMtime = fs.statSync(t.planFile).mtimeMs; } catch { /* */ }
  return { key: t.key, kind: t.kind, dir: t.dir, planFile: t.planFile, videos, newest, critic: newest?.critic || null, lines: lines ? { ...lines, fresh: Math.abs(Date.parse(lines.planMtime) - planMtime) < 2000 } : null };
}

// Пауза работы моделей (решение владельца 25.11.2026: во время перерисовок видеокарта нужна рендеру).
// data/ai/pause.json: { critic: true, lines: true, classify: true, until: ISO | null, why, by, at }.
//   critic    проверка кадров роликов (и по заявке тоже); ai.mjs report отвечает «на паузе»
//   lines     вычитка реплик текстовой моделью
//   classify  разметка заметок текстовой моделью (класс по словам ставится и на паузе: он без модели)
// Чего в файле нет, то не на паузе. Истёкшая пауза (until в прошлом) не действует.
// Урок 25.11.2026, 22:31: на паузе стоял только критик, вычитка реплик пошла посреди перерисовок, висела 7 минут при
// оценке 53 с, держала видеокарту и память; студия отвечала по 19 с, сайт упал, машина перезагрузилась.
export const PAUSE_FILE = path.join(AI_DIR, 'pause.json');
// data/ai/focus.json: { critic: ["ep6-prison", "ep8-vampire"], why, by, at }: the critic looks only at the films in work
// (the coordinator, 1 Dec 2026: two new films in 12 hours; the released films' parts waited in its queue since 25.11)
export const FOCUS_FILE = path.join(AI_DIR, 'focus.json');
export function focus() { try { const f = JSON.parse(fs.readFileSync(FOCUS_FILE, 'utf8')); return Array.isArray(f.critic) && f.critic.length ? f : null; } catch { return null; } }
/** is a target (its key, ep6-prison/m03) one the critic looks at now */
export function inFocus(key) { const f = focus(); return !f || f.critic.some((x) => key === x || String(key).startsWith(`${x}/`)); }
export function setFocus(list, o = {}) {
  if (!list.length) { try { fs.unlinkSync(FOCUS_FILE); } catch { /* */ } return null; }
  const f = { critic: list, why: o.why || '', by: o.by || '', at: new Date().toISOString() };
  fs.mkdirSync(AI_DIR, { recursive: true }); fs.writeFileSync(FOCUS_FILE, JSON.stringify(f, null, 1)); return f;
}
export const PAUSE_KINDS = { critic: 'критик кадров', lines: 'вычитка реплик', classify: 'разметка заметок' };
function pauseFile() {
  try {
    const p = JSON.parse(fs.readFileSync(PAUSE_FILE, 'utf8'));
    if (!p || (p.until && Date.parse(p.until) <= Date.now())) return null;
    return p;
  } catch { return null; }
}
/** что сейчас на паузе: { critic, lines, classify } (запись паузы или null у каждого), any: запись, если на паузе хоть что-то,
 *  all: на паузе всё, что делает модель */
export function pauses() {
  const p = pauseFile(), on = (k) => (p && p[k] === true ? p : null);
  const out = { critic: on('critic'), lines: on('lines'), classify: on('classify') };
  return { ...out, any: out.critic || out.lines || out.classify, all: !!(out.critic && out.lines && out.classify) };
}
export const criticPause = () => pauses().critic;
/** «на паузе: критик кадров, вычитка реплик до 26.11, 08:00: причина (поставил «…»)» */
export function pauseText(p) {
  if (!p) return '';
  const kinds = Object.keys(PAUSE_KINDS).filter((k) => p[k] === true).map((k) => PAUSE_KINDS[k]);
  return `на паузе: ${kinds.join(', ') || 'ничего'}${p.until ? ` до ${new Date(p.until).toLocaleString('ru-RU', { hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit' })}` : ''}: ${p.why || 'причина не названа'}${p.by ? ` (поставил «${p.by}»)` : ''}`;
}
/** поставить на паузу названное (kinds: ['critic', 'lines', 'classify']); уже стоящее остаётся */
export function setPause(kinds, { until = null, why = '', by = '' } = {}) {
  fs.mkdirSync(AI_DIR, { recursive: true });
  const cur = pauseFile() || {};
  const p = { ...Object.fromEntries(Object.keys(PAUSE_KINDS).filter((k) => cur[k] === true || kinds.includes(k)).map((k) => [k, true])), until: until || null, why: String(why || '').slice(0, 300), by: String(by || '').slice(0, 80), at: new Date().toISOString() };
  fs.writeFileSync(PAUSE_FILE, JSON.stringify(p, null, 1));
  return p;
}
/** снять паузу с названного (без списка: со всего); ничего не осталось: файла нет */
export function clearPause(kinds = Object.keys(PAUSE_KINDS)) {
  const cur = pauseFile();
  if (!cur) { try { fs.rmSync(PAUSE_FILE); } catch { /* не было */ } return null; }
  for (const k of kinds) delete cur[k];
  if (!Object.keys(PAUSE_KINDS).some((k) => cur[k] === true)) { try { fs.rmSync(PAUSE_FILE); } catch { /* не было */ } return null; }
  fs.writeFileSync(PAUSE_FILE, JSON.stringify(cur, null, 1));
  return cur;
}
export const setCriticPause = (on, o = {}) => (on ? setPause(['critic'], o) : clearPause(['critic']));

// Предохранитель задач модели (ai.mjs ask, look): задача, которая идёт дольше трёх своих оценок (оценка из истории
// очереди видеокарты; не меньше FUSE_FLOOR), снимается сама: модель выгружается, видеокарта и память свободны, в
// data/ai/fuse.jsonl остаётся запись. Причина та же ночь 25.11.2026: вычитка шла 7 минут при оценке 53 с.
export const FUSE_FILE = path.join(AI_DIR, 'fuse.jsonl');
export const FUSE_TIMES = 3, FUSE_FLOOR = 180, FUSE_DEFAULT = 20 * 60;
/** сколько секунд дать задаче: три оценки, но не меньше FUSE_FLOOR; оценки нет: FUSE_DEFAULT */
export const fuseLimit = (estimateSec) => (estimateSec > 0 ? Math.max(FUSE_TIMES * estimateSec, FUSE_FLOOR) : FUSE_DEFAULT);
export function fuseRecord(rec) {
  try { fs.mkdirSync(AI_DIR, { recursive: true }); fs.appendFileSync(FUSE_FILE, JSON.stringify({ at: new Date().toISOString(), ...rec }) + '\n'); } catch { /* запись не должна ронять задачу */ }
}
export function fuseLast(n = 5) {
  try { return fs.readFileSync(FUSE_FILE, 'utf8').trim().split('\n').filter(Boolean).slice(-n).map((l) => JSON.parse(l)); } catch { return []; }
}

export function watcherPid() {
  try { const pid = Number(fs.readFileSync(PID_FILE, 'utf8').trim()); if (!pid) return 0; process.kill(pid, 0); return pid; } catch (e) { return e.code === 'EPERM' ? -1 : 0; }
}
