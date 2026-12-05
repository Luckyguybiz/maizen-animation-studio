// Maizen Animation Studio: локальный сервер (только 127.0.0.1). Страница студии, файлы серии на чтение,
// события агента (data/events.jsonl) и заметки (data/notes.json) с живой лентой через Server-Sent Events.
//
//   node studio/server.mjs            (порт 4747, переменная STUDIO_PORT меняет порт)
//
// Второй порт, «ворота» (4760, STUDIO_GATE_PORT): сайт проверки для менеджера. Он стоит за HTTPS-туннелем, поэтому
// каждый запрос на нём считается запросом из интернета: вход по коду (lib/gate.mjs), короткий список адресов, остальное 404.
import http from 'node:http';
import fs from 'node:fs';
import crypto from 'node:crypto';
import fsp from 'node:fs/promises';
import { execFile, spawn } from 'node:child_process';
import path from 'node:path';
import os from 'node:os';
import {
  STUDIO, PROJECT, SERIES, SCENES, VOICE_WORK, DATA, FRAMES, MEDIA, UI, EVENTS_FILE, NOTES_FILE, HOST, PORT, ROOTS, GPU_DIR, KNOWN_SESSIONS, NO_SESSION, EXT,
  ensureDirs, normalizeEvent, appendEventLine, resolveFileUrl, fileUrl, kindOf, statSafe, isInside, sendEvent, readJson, writeJsonAtomic,
} from './lib/common.mjs';
import { buildState, episodeToScene, shotAt } from './lib/state.mjs';
import * as N from './lib/notes.mjs';
import * as Sheets from './lib/sheets.mjs';
import * as Seg from './lib/segcache.mjs';
import * as Join from './lib/join.mjs';
import * as Rerender from './lib/rerender.mjs';
import * as SceneFit from './lib/scenefit.mjs';
import * as Resume from './lib/resume.mjs';
import * as FinalPieces from './lib/finalpieces.mjs';
import * as MontageGate from './lib/montagegate.mjs';
import * as Releases from './lib/releases.mjs';
import * as Board from './lib/board.mjs';
import * as OAI from './lib/oaicheck.mjs';
import { speedReport } from './lib/speed.mjs';
import * as Flow from './lib/noteflow.mjs';
import * as Soft from './lib/soft.mjs';
import { lastEval as lastLearnEval } from './lib/learn.mjs';
import { pipelineState } from './lib/pipeline.mjs';
import { budgetState } from './lib/budget.mjs';
import { createStage, serveEngine } from './lib/stage.mjs';
import { createResources } from './lib/resources.mjs';
import { makePidIndex, buildLanes } from './lib/sessions.mjs';
import { deadlinesForLanes } from './lib/deadlines.mjs';
import { queueState, readTickets, writeConfig, removeTicket, ensureGpuDirs, TICKETS, estimate, readHistory } from './lib/gpuq.mjs';
import { slotCeiling } from './lib/gpuhealth.mjs';
import { machineConfig, heavyOutsideAsync, limitTreeAsync } from './lib/machine.mjs';
import { productionState, publishState, episodeDirs } from './lib/production.mjs';
import { modelsState } from './lib/models.mjs';
import { filmReview, decide, byRu, animationFinal, montageReview, assetsReview, FILM_ID, voicesState, fit as fitReview, sceneReviews, decideScene, loadReview } from './lib/review.mjs';
import { sheetState, loadSheet, filmPaths } from './lib/assets.mjs';
import { startFinal, finalState } from './lib/finalrun.mjs';
import * as G from './lib/gate.mjs';
import { loadAgents } from './lib/agents.mjs';
import * as Seen from './lib/seen.mjs';
import * as Styles from './lib/styles.mjs';

// Автоматика студии (перерисовка, листы, склейка, раскадровка, подгонка, подъём задач после выключения, ограничение
// чужих тяжёлых задач, голоса сцены и финал по решению) работает только у настоящей студии. Проба с другой папкой данных
// или серии (STUDIO_DATA_DIR, STUDIO_SERIES_DIR) её не запускает: 26.11.2026 пробный сервер «Инженера рендера» (своя папка
// данных, настоящая серия) три часа сам ставил перерисовки настоящих частей пляжа и раскадровки через свою отдельную
// очередь мимо живой: 26 рендеров и 37 раскадровок, 65 минут видеокарты. Включить у пробы: STUDIO_AUTO=1; выключить у
// настоящей: STUDIO_AUTO=0.
const AUTO = process.env.STUDIO_AUTO === '1' || (process.env.STUDIO_AUTO !== '0' && !process.env.STUDIO_DATA_DIR && !process.env.STUDIO_SERIES_DIR);
// Перезапуск без обрыва (координатор 26.11.2026: студия и ворота лежали 16:54–16:59, владелец смотрел черновик). Сервер
// «живой», пока слушает свой порт и не отдал его новому процессу (POST /api/handoff): новый процесс, ещё не взявший порт,
// и старый, уже отдавший его, автоматику не крутят — два процесса не ставят одни задачи дважды и не раздают правки дважды.
let SERVING = false, HANDING = false;
const live = () => SERVING && !HANDING;
const every = (fn, ms) => { if (AUTO) setInterval(() => runJob(fn), ms).unref(); };
/** запросы, ответ на которые ещё пишется (поток событий не в счёт), и недавно законченные: кто занимал сервер */
const INFLIGHT = new Map(), DONE = [];
/** медленное (запрос дольше 1,5 с или задача, державшая сервер дольше 1,5 с): в журнал раз в 5 минут на одно и то же */
const SLOW = [], slowSaid = new Map();
function slowNote(what, ms) {
  if (ms < 1500) return;
  SLOW.push({ what, ms: Math.round(ms), at: new Date().toISOString() });
  if (SLOW.length > 40) SLOW.shift();
  if (Date.now() - (slowSaid.get(what) || 0) > 300000) { slowSaid.set(what, Date.now()); log(`медленно: ${what} ${(ms / 1000).toFixed(1)} с`); }
}
/** периодическая задача: только у живого сервера; время, которое она держит сервер сама (до первого await), и её падение — в журнал, а не обрушение студии */
function runJob(fn) {
  if (!live()) return;
  const name = `задача ${fn.name || 'без имени'}`, t0 = performance.now();
  const fellOver = (e) => log(`${name} упала: ${String(e?.message || e).split('\n')[0]}`);
  let r;
  try { r = fn(); } catch (e) { fellOver(e); }
  slowNote(name, performance.now() - t0);
  if (r && typeof r.then === 'function') r.then(null, fellOver);
}
/** стоянка сервера: раз в секунду таймер; опоздал больше чем на 2 с — сервер стоял, и в журнал идёт, что шло в это время */
const LAG = { max: 0, last: null };
{
  let prev = performance.now();
  setInterval(() => {
    const now = performance.now(), lag = now - prev - 1000;
    prev = now;
    if (lag < 2000) return;
    const recentDone = DONE.filter((d) => Date.now() - d.at < lag + 1500).map((d) => d.what);
    const what = [...new Set([...INFLIGHT.values(), ...recentDone, ...SLOW.filter((x) => Date.now() - Date.parse(x.at) < lag + 1500).map((x) => x.what)])].slice(0, 8).join('; ') || 'ни запросов, ни задач (таймер, наблюдение за файлами)';
    LAG.last = { ms: Math.round(lag), at: new Date().toISOString(), what };
    LAG.max = Math.max(LAG.max, Math.round(lag));
    log(`сервер стоял ${(lag / 1000).toFixed(1)} с: шло ${what}`);
  }, 1000).unref();
}

const VERSION = '2.0.0';
const STARTED = new Date().toISOString();
const log = (...a) => console.log(new Date().toLocaleTimeString('ru-RU'), ...a);

ensureDirs();

// ------------------------------------------------------------------ заметки
let notes = N.loadNotes();
let notesStamp = '';
/** номера заметок, удалённых этим сервером: слияние с диском их не возвращает */
const notesGone = new Set();
function writeNotes() {
  // Файл мог записать кто-то ещё с прошлой записи сервера (команда notes.mjs без сервера, другая программа): раньше
  // сервер писал свой список поверх и чужая запись пропадала. Теперь перед записью он берёт с диска то, чего у него
  // нет или что правлено позже (N.mergeNotes).
  try {
    const text = fs.readFileSync(NOTES_FILE, 'utf8');
    if (notesStamp && text !== notesStamp) { const taken = N.mergeNotes(notes, N.loadNotes(), notesGone); if (taken) log(`заметки: перед записью взято с диска ${taken} (файл писал кто-то ещё)`); }
  } catch { /* файла ещё нет */ }
  N.saveNotes(notes);
  notesStamp = fs.readFileSync(NOTES_FILE, 'utf8');
}
{
  const added = N.importReviewFiles(notes);
  if (added.length || !fs.existsSync(NOTES_FILE)) { writeNotes(); log(`заметки: добавлено из обзоров ${added.length}`); }
  else notesStamp = fs.readFileSync(NOTES_FILE, 'utf8');
}
function reloadNotesFromDisk() {
  let text; try { text = fs.readFileSync(NOTES_FILE, 'utf8'); } catch { return; }
  if (text === notesStamp) return;
  notesStamp = text;
  notes = N.loadNotes();
  broadcast('notes', { op: 'reload', notes: outNotes() });
  log('заметки: файл изменён снаружи, перечитан');
}
function reimportReviews() {
  const added = N.importReviewFiles(notes);
  if (!added.length) return;
  writeNotes();
  for (const n of added) broadcast('notes', { op: 'create', note: N.decorate(n) });
  log(`заметки: добавлено из обзоров ${added.length}`);
}

// ------------------------------------------------------------------ события
const recent = [];            // последние события (самое новое в конце)
const RECENT_MAX = 600;
let evOffset = 0;             // сколько байт events.jsonl уже прочитано
const running = new Map();    // ход этапов: ключ run или stage|scene
const STALE_MS = 10 * 60 * 1000;

function runKey(ev) { return ev.run || `${ev.session || ''}|${ev.stage}|${ev.scene || ''}`; }
const pidIndex = makePidIndex();
function track(ev) {
  if (ev.stage === 'notes') return;   // заметки идут в ленту, но не являются ходом работы
  const key = runKey(ev);
  const t = Date.parse(ev.time) || Date.now();
  let r = running.get(key);
  if (ev.status === 'start' || !r || (r.ended && ev.status !== 'done' && ev.status !== 'error')) {
    r = { key, run: ev.run, stage: ev.stage, scene: ev.scene, session: ev.session || NO_SESSION, started: ev.time, startId: ev.id };
    running.set(key, r);
  }
  Object.assign(r, { status: ev.status, updated: ev.time, lastId: ev.id });
  if (ev.shot != null) r.shot = ev.shot;
  if (ev.message) r.message = ev.message;
  if (ev.label) r.label = ev.label;
  if (ev.kind) r.kind = ev.kind;
  if (ev.progress != null) r.progress = ev.progress;
  for (const k of ['imageUrl', 'videoUrl', 'audioUrl']) if (ev[k]) r[k] = ev[k];
  if (ev.status === 'done' || ev.status === 'error') { r.ended = ev.time; if (ev.status === 'done') r.progress = 1; if (ev.exitCode != null) r.exitCode = ev.exitCode; }
  else delete r.ended;
  // старое забываем
  for (const [k, x] of running) if (t - Date.parse(x.updated) > 6 * 3600 * 1000) running.delete(k);
}
function runningList() {
  const now = Date.now();
  return [...running.values()]
    .filter((r) => !r.ended || now - Date.parse(r.ended) < 90 * 1000)
    .map((r) => ({ ...r, stale: !r.ended && now - Date.parse(r.updated) > STALE_MS }))
    .sort((a, b) => b.updated.localeCompare(a.updated));
}

/** buf начинается с байта base файла и кончается переводом строки; id события = байт конца его строки */
function ingest(buf, base) {
  const out = [];
  let pos = 0;
  while (pos < buf.length) {
    let nl = buf.indexOf(10, pos);
    if (nl < 0) nl = buf.length - 1;
    const s = buf.subarray(pos, nl).toString('utf8').trim();
    pos = nl + 1;
    if (!s) continue;
    let ev; try { ev = JSON.parse(s); } catch { continue; }
    if (!ev || typeof ev !== 'object') continue;
    ev.id = base + pos;
    out.push(ev);
  }
  return out;
}

function pumpEvents(initial = false) {
  const st = statSafe(EVENTS_FILE);
  if (!st) return;
  if (st.size < evOffset) evOffset = 0;   // файл начат заново
  if (st.size === evOffset) return;
  let start = evOffset;
  if (initial && st.size > 4 * 1024 * 1024) start = st.size - 4 * 1024 * 1024;
  const fd = fs.openSync(EVENTS_FILE, 'r');
  let buf = Buffer.alloc(st.size - start);
  fs.readSync(fd, buf, 0, buf.length, start);
  fs.closeSync(fd);
  let base = start;
  if (initial && start > 0) { const nl = buf.indexOf(10); base += nl + 1; buf = buf.subarray(nl + 1); }
  const last = buf.lastIndexOf(10);          // недописанную строку прочтём в следующий раз
  if (last < 0) { evOffset = base; return; }
  buf = buf.subarray(0, last + 1);
  evOffset = base + buf.length;
  const evs = ingest(buf, base);
  for (const ev of evs) {
    recent.push(ev);
    if (recent.length > RECENT_MAX) recent.shift();
    track(ev);
    pidIndex.add(ev);
    if (!initial) broadcast('activity', { event: ev, running: runningList() }, ev.id);
  }
}

// ------------------------------------------------------------------ живые клиенты (SSE)
const clients = new Set();
function broadcast(type, data, id) {
  const text = (d) => `${id != null ? `id: ${id}\n` : ''}event: ${type}\ndata: ${JSON.stringify(d)}\n\n`;
  const msg = text(data);
  let guestMsg = null, managerMsg = null;   // гостям сайта проверки: то же без путей диска, менеджеру ещё и без названий моделей (считается один раз и только если гости есть)
  for (const res of clients) { try { res.write(!res.guest ? msg : res.guest.role === 'owner' ? (guestMsg ??= text(deepScrub(data))) : (managerMsg ??= text(guestView(data, res.guest)))); } catch { clients.delete(res); } }
}
setInterval(() => { for (const res of clients) { try { res.write(': ping\n\n'); } catch { clients.delete(res); } } }, 20000).unref();

// ------------------------------------------------------------------ живая сцена, ресурсы машины, сессии, очередь GPU
const stage = createStage({ broadcast, log });
ensureGpuDirs();
let lastSample = null;
const ticketPids = () => { const out = new Set(); for (const t of readTickets()) for (const k of ['pid', 'runPid', 'childPid']) if (t[k]) out.add(Number(t[k])); return out; };
function gpuBody() {
  const q = queueState();
  const foreign = (lastSample?.jobs || []).filter((j) => j.busyGpu);
  return {
    ...q,
    foreign: foreign.map((j) => ({ pid: j.pid, title: j.title, kind: j.kind, session: j.session, vram: j.vram, gpuUtil: j.gpuUtil, started: j.started })),
    foreignBusy: q.foreignCounts ? foreign.length : 0,
    gpu: lastSample?.gpu || null,
  };
}
let gpuSig = '';
function pushGpu(force = false) {
  const b = gpuBody();
  const sig = JSON.stringify([b.slots, b.foreignCounts, b.running.map((t) => [t.id, t.childPid]), b.waiting.map((t) => [t.id, t.position, t.why]), b.foreign.map((f) => f.pid)]);
  if (force || sig !== gpuSig) { gpuSig = sig; broadcast('gpu', b); }
}
try { fs.watch(TICKETS, () => { clearTimeout(pushGpu.t); pushGpu.t = setTimeout(() => pushGpu(), 150); }).on('error', () => {}); } catch (e) { log(`не могу следить за ${TICKETS}: ${e.message}`); }
setInterval(() => { if (clients.size) pushGpu(); }, 1000).unref();

function lanesBody() {
  const q = queueState({ clean: false });
  const jobs = lastSample?.jobs || [];
  return { lanes: buildLanes({ events: recent, running: runningList(), jobs, queue: q, deadlines: deadlinesForLanes() }), jobs, known: KNOWN_SESSIONS, procsAt: lastSample?.procsAt || null, now: new Date().toISOString() };
}
let lanesSig = '';
function pushLanes(force = false) {
  const lb = lanesBody();
  const sig = JSON.stringify(lb.lanes.map((l) => [l.name, l.state, l.current?.progress, l.current?.message, l.last, l.jobs.map((j) => [j.pid, Math.round(j.cpu), Math.round(j.vram / 1e8)]), l.tickets.map((t) => [t.id, t.state, t.position]), l.deadline && [l.deadline.state, l.deadline.deadline, Math.round(l.deadline.left), l.deadline.done]]).concat(lb.jobs.map((j) => [j.pid, j.session])));
  if (force || sig !== lanesSig) { lanesSig = sig; broadcast('sessions', lb); }
}
const resources = createResources({
  log,
  clients: () => clients.size,
  pidInfo: () => pidIndex.withTickets(readTickets()),
  managedPids: ticketPids,
  onSample: (smp) => {
    lastSample = smp;
    if (!clients.size) return;
    broadcast('res', smp);
    pushLanes();
  },
});
// ---- загрузки моделей (studio/tools/pause-downloads.ps1 другой сессии): пауза без потери скачанного
const PAUSE_TOOL = path.join(STUDIO, 'tools', 'pause-downloads.ps1');
const PAUSE_STATE = 'D:\\maizen-models\\logs\\paused-pids.json';
function downloadsBody() {
  const st = statSafe(PAUSE_STATE);
  let saved = null;
  if (st) { try { saved = JSON.parse(fs.readFileSync(PAUSE_STATE, 'utf8').replace(/^\uFEFF/, '')); } catch { saved = null; } }
  return { tool: !!statSafe(PAUSE_TOOL), paused: !!st, since: saved?.since || (st ? new Date(st.mtimeMs).toISOString() : null), pids: Array.isArray(saved?.pids) ? saved.pids : saved?.pids != null ? [saved.pids] : [], jobs: (lastSample?.jobs || []).filter((j) => j.kind === 'download') };
}
function runPauseTool(action) {
  const pwsh = path.join(process.env.LOCALAPPDATA || '', 'Microsoft', 'WindowsApps', 'pwsh.exe');
  const ps5 = path.join(process.env.SystemRoot || 'C:\\Windows', 'System32', 'WindowsPowerShell', 'v1.0', 'powershell.exe');
  const exe = statSafe(pwsh) ? pwsh : ps5;
  return new Promise((resolve) => {
    execFile(exe, ['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', PAUSE_TOOL, action], { timeout: 60000, windowsHide: true, encoding: 'utf8' }, (err, stdout, stderr) => {
      resolve({ code: err ? (err.code ?? 1) : 0, text: `${stdout || ''}${stderr || ''}${err && !stdout && !stderr ? err.message : ''}` });
    });
  });
}

// при выходе сервера помощники (замерщик PowerShell, nvidia-smi, поток живой сцены) закрываются вместе с ним
process.on('exit', () => { try { resources.stop(); } catch { /* */ } try { stage.close(); } catch { /* */ } });
for (const sig of ['SIGINT', 'SIGTERM', 'SIGBREAK']) process.on(sig, () => process.exit(0));

/** файл эпизода изменился: страница перечитает производство (не чаще раза в 1,5 с) */
let prodTimer = null;
function productionChanged(ep) { if (prodTimer) return; prodTimer = setTimeout(() => { prodTimer = null; broadcast('production', { episode: ep, time: new Date().toISOString() }); }, 1500); }

// ------------------------------------------------------------------ наблюдение за файлами
const recentFiles = [];
let fileSeq = 0;
const pending = new Map();
const known = new Map();   // путь -> mtime (чтобы отличать новый файл от изменённого)

function fileEvent(rootKey, abs) {
  const st = statSafe(abs);
  if (st && !st.isFile()) return;
  const rel = path.relative(ROOTS[rootKey], abs).split(path.sep).join('/');
  const prev = known.get(abs);
  if (st && prev === st.mtimeMs) return;   // ничего не поменялось
  const change = !st ? 'remove' : prev == null ? 'add' : 'change';
  if (st) known.set(abs, st.mtimeMs); else known.delete(abs);
  const parts = rel.split('/');
  let scene;
  if (rootKey === 'series' && parts[0] === 'scenes') scene = parts.length > 2 ? parts[1] : /^episode/i.test(parts[1] || '') ? 'episode' : undefined;
  else if (rootKey === 'series' && parts[1] === 'scenes' && parts.length > 3) scene = `${parts[0]}/${parts[2]}`;
  const ev = {
    fid: `f${++fileSeq}`, type: 'file', time: new Date().toISOString(), change, root: rootKey, rel, name: path.basename(abs), path: abs,
    kind: kindOf(abs), scene, size: st?.size, mtime: st ? new Date(st.mtimeMs).toISOString() : undefined, url: st ? fileUrl(abs, st.mtimeMs) : undefined,
  };
  recentFiles.push(ev);
  if (recentFiles.length > 150) recentFiles.shift();
  broadcast('file', ev);
  if (rootKey === 'series' && /^notes-review-.*\.md$/i.test(rel)) reimportReviews();
  if (rootKey === 'series' && /^episode\d+$/i.test(parts[0])) productionChanged(parts[0]);
}

function schedule(rootKey, abs, delay = 1200) {
  clearTimeout(pending.get(abs));
  pending.set(abs, setTimeout(() => { pending.delete(abs); fileEvent(rootKey, abs); }, delay));
}

const WATCH_EXT = new Set(['.mp4', '.webm', '.mov', '.jpg', '.jpeg', '.png', '.webp', '.log', '.txt', '.wav', '.mp3', '.ogg', '.flac', '.json', '.md']);
function seriesFilter(rel) {
  const parts = rel.split(/[\\/]/);
  const ext = path.extname(rel).toLowerCase();
  if (!WATCH_EXT.has(ext) || /\.tmp$|~$|\.part$/i.test(rel)) return false;
  if (parts.length === 1) return /^notes-review-.*\.md$/i.test(parts[0]);
  if (parts.includes('lib') || parts.includes('base-lib')) return false;   // библиотеки мира пересобираются тысячами файлов
  // эпизоды (episode1: сценарий, голоса, сцены, мастер, публикация) и сцены других видео (ep2-beach/scenes)
  if (/^episode\d+$/i.test(parts[0])) return true;
  if (parts[1] === 'scenes' && parts[0] !== 'tests') return true;
  return parts[0] === 'scenes' || parts[0] === 'voice' || parts[0] === 'checks';
}
function voiceFilter(rel) {
  const parts = rel.split(/[\\/]/);
  const ext = path.extname(rel).toLowerCase();
  return (parts[0] === 'takes' || parts[0] === 'ref') && WATCH_EXT.has(ext) && ext !== '.md';
}

/** папки, где тысячи файлов и нет ничего для ленты: при запуске их не обходим */
const SEED_SKIP = new Set(['lib', 'base-lib', 'tests', '.cache', 'node_modules', '.git', 'skins', 'images', 'meshes']);
function seedKnown(dir, filter, depth = 4, base = dir) {
  let list; try { list = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
  for (const d of list) {
    const full = path.join(dir, d.name);
    if (d.isDirectory()) { if (depth > 0 && !SEED_SKIP.has(d.name)) seedKnown(full, filter, depth - 1, base); }
    else if (filter(path.relative(base, full))) { const st = statSafe(full); if (st) known.set(full, st.mtimeMs); }
  }
}

function watchTree(rootKey, dir, filter) {
  const start = () => {
    if (!statSafe(dir)) { setTimeout(start, 15000).unref(); return; }
    seedKnown(dir, filter);
    try {
      const w = fs.watch(dir, { recursive: true }, (_type, name) => {
        if (!name) return;
        const rel = String(name);
        if (!filter(rel)) return;
        schedule(rootKey, path.join(dir, rel));
      });
      w.on('error', (e) => { log(`наблюдение ${dir}: ${e.message}`); try { w.close(); } catch { /* */ } setTimeout(start, 5000).unref(); });
      log(`слежу: ${dir}`);
    } catch (e) { log(`не могу следить за ${dir}: ${e.message}`); setTimeout(start, 15000).unref(); }
  };
  start();
}

watchTree('series', SERIES, seriesFilter);
watchTree('voice', VOICE_WORK, voiceFilter);
try {
  fs.watch(DATA, (_t, name) => {
    if (name === 'events.jsonl') setImmediate(pumpEvents);
    else if (name === 'notes.json') { clearTimeout(reloadNotesFromDisk.t); reloadNotesFromDisk.t = setTimeout(reloadNotesFromDisk, 250); }
    else if (name === 'soft.json') { clearTimeout(softChanged.t); softChanged.t = setTimeout(softChanged, 250); }
  });
} catch (e) { log(`не могу следить за ${DATA}: ${e.message}`); }
setInterval(() => pumpEvents(), 1000).unref();   // запасной путь: fs.watch бывает неточен
// Тяжёлое мимо очереди (studio/machine.json, outside; решение координатора 26.11.2026 после двух отключений компьютера
// под пиковой нагрузкой; владелец: «распредели по очереди, а не всё сразу», настройки мощности не меняются, так что
// защита только в софте). Раз в минуту сверяется список процессов: дерево node, python или ffmpeg вне очереди тяжелее
// порога получает то же ограничение, что задачи очереди (те же ядра, пониженный приоритет: сколько бы тяжёлого ни шло
// мимо, всё оно вместе с задачей очереди делит половину ядер), и в ленту идёт предупреждение, не чаще раза в
// everyMinutes на задачу.
const outsideSaid = new Map();
let outsideBusy = false;
every(async () => {
  if (outsideBusy) return;
  outsideBusy = true;
  try {
    const q = queueState({ clean: false });
    const cfg = machineConfig();
    for (const h of await heavyOutsideAsync(ticketPids(), cfg)) {
      if (Date.now() - (outsideSaid.get(h.pid) || 0) < cfg.outside.everyMinutes * 60000) continue;
      outsideSaid.set(h.pid, Date.now());
      const n = await limitTreeAsync([h.pid]);
      const msg = `мимо очереди идёт тяжёлая задача: ${h.name} pid ${h.pid} берёт ${h.percent}% процессора (${h.procs} проц.): ${h.cmd.slice(-140)}. ${n ? `Ей поставлено ограничение очереди (процессов ${n})` : 'Ограничить не удалось'}.${q.running.length ? ` В очереди сейчас: ${q.running.map((t) => t.label).join('; ').slice(0, 160)}.` : ''} Тяжёлое запускается только через node studio/bin/gpu.mjs run`;
      log(msg);
      sendEvent({ stage: 'machine', status: 'error', message: msg, session: 'Студия: нагрузка', source: 'agent' }).catch(() => {});
    }
    for (const [pid, at] of outsideSaid) if (Date.now() - at > 3600000) outsideSaid.delete(pid);
  } catch (e) { log(`нагрузка мимо очереди: ${e.message}`); } finally { outsideBusy = false; }
}, 60000);
// Сторож места на дисках (цель ночи 26.11.2026: работа не встаёт): раз в 5 минут свободное место C:, D:, E:; меньше
// порога — ошибка в ленте студии (не чаще раза в час на диск), чтобы рендер не упал посреди ночи от полного диска.
// Пороги: C: системный и почти полный (Windows и временные файлы растут сами), E: проект, D: кэш кадров и модели.
const DISK_MIN_GB = { 'C:': 8, 'E:': 25, 'D:': 50 };
const diskSaid = new Map();
setInterval(() => {
  for (const [d, min] of Object.entries(DISK_MIN_GB)) {
    let gb;
    try { const st = fs.statfsSync(`${d}\\`); gb = (st.bavail * st.bsize) / 2 ** 30; } catch { continue; }
    if (gb >= min || Date.now() - (diskSaid.get(d) || 0) < 3600000) continue;
    diskSaid.set(d, Date.now());
    const msg = `мало места на ${d} свободно ${gb.toFixed(1)} ГБ (порог ${min} ГБ). Тяжёлое (кэш, модели, ролики) держим на D:; удалять только по списку, одобренному владельцем`;
    log(msg);
    sendEvent({ stage: 'machine', status: 'error', message: msg, session: 'Студия: место на дисках', source: 'agent' }).catch(() => {});
  }
}, 5 * 60000).unref();
// правка страницы студии: открытые окна перезагружаются сами
try {
  let t = null;
  fs.watch(UI, () => { clearTimeout(t); t = setTimeout(() => { broadcast('reload', { time: new Date().toISOString() }); log('страница изменена: окна перезагружаются'); }, 600); });
} catch (e) { log(`не могу следить за ${UI}: ${e.message}`); }

// ------------------------------------------------------------------ HTTP
const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.jsonl': 'text/plain; charset=utf-8', '.log': 'text/plain; charset=utf-8', '.txt': 'text/plain; charset=utf-8',
  '.md': 'text/plain; charset=utf-8', '.py': 'text/plain; charset=utf-8', '.ts': 'text/plain; charset=utf-8',
  '.mp4': 'video/mp4', '.webm': 'video/webm', '.mov': 'video/quicktime', '.mkv': 'video/x-matroska',
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.gif': 'image/gif', '.svg': 'image/svg+xml', '.ico': 'image/x-icon', '.woff2': 'font/woff2',
  '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.flac': 'audio/flac', '.m4a': 'audio/mp4',
};
const ALLOWED_HOSTS = new Set([`127.0.0.1:${PORT}`, `localhost:${PORT}`, `[::1]:${PORT}`]);
const ALLOWED_ORIGINS = new Set([...ALLOWED_HOSTS].map((h) => `http://${h}`));

function json(res, code, data) {
  const body = JSON.stringify(res.guest ? guestView(data, res.guest) : data);   // гость с сайта проверки: без путей диска
  res.writeHead(code, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'content-length': Buffer.byteLength(body) });
  res.end(body);
}
function fail(res, code, message) { json(res, code, { error: message }); }

async function readBody(req, limit = 40 * 1024 * 1024) {
  const chunks = []; let size = 0;
  for await (const c of req) { size += c.length; if (size > limit) { const e = new Error('слишком большой запрос'); e.status = 413; throw e; } chunks.push(c); }
  const text = Buffer.concat(chunks).toString('utf8');
  if (!text.trim()) return {};
  try { return JSON.parse(text); } catch { const e = new Error('тело запроса: нужен JSON'); e.status = 400; throw e; }
}

/** ролик смотрят: открытые потоки роликов и время последнего запроса ролика (перезапуск ждёт, пока никто не смотрит) */
const VIDEO_STREAMS = new Set();
let lastVideoAt = 0;
function watchVideo(res) {
  lastVideoAt = Date.now();
  VIDEO_STREAMS.add(res);
  // соединение ролика прежний процесс при передаче порта не закрывает сам, пока клиент не дочитал (см. handOff)
  if (res.socket) res.socket.hadVideo = true;
  if (HANDING) res.removeHeader('connection');
  res.on('close', () => { VIDEO_STREAMS.delete(res); lastVideoAt = Date.now(); });
}
/** какие ролики смотрят: файл -> { open: открытых потоков, last: последний запрос или конец потока }. По нему сервер
 *  убирает прежние версии фильма (каждая сборка пишет новый файл, lib/join.mjs), только когда их никто не смотрит */
const VIDEO_USE = new Map();
const useKey = (abs) => path.resolve(abs).toLowerCase();
function useVideo(abs, res) {
  const k = useKey(abs), u = VIDEO_USE.get(k) || { open: 0, last: 0 };
  u.open++; u.last = Date.now(); VIDEO_USE.set(k, u);
  res.on('close', () => { u.open = Math.max(0, u.open - 1); u.last = Date.now(); });
}
const watchState = () => ({ watching: VIDEO_STREAMS.size > 0 || (!!lastVideoAt && Date.now() - lastVideoAt < 60000), streams: VIDEO_STREAMS.size, lastVideoSec: lastVideoAt ? Math.round((Date.now() - lastVideoAt) / 1000) : null });

async function sendFile(req, res, abs, extra = null) {
  let st;
  try { st = await fsp.stat(abs); } catch { return fail(res, 404, 'нет файла'); }
  if (!st.isFile()) return fail(res, 404, 'нет файла');
  const video = EXT.video.has(path.extname(abs).toLowerCase());
  if (req.method !== 'HEAD' && video) { watchVideo(res); useVideo(abs, res); }
  const type = MIME[path.extname(abs).toLowerCase()] || 'application/octet-stream';
  const etag = `W/"${st.size.toString(16)}-${Math.floor(st.mtimeMs).toString(16)}"`;
  const head = { 'content-type': type, 'accept-ranges': 'bytes', etag, 'last-modified': st.mtime.toUTCString(), 'cache-control': 'no-cache', 'x-content-type-options': 'nosniff', ...(extra || {}) };
  const size = st.size;
  const range = req.headers.range;
  if (range && (!req.headers['if-range'] || req.headers['if-range'] === etag)) {
    const m = /^bytes=(\d*)-(\d*)$/.exec(range.trim());
    let start, end;
    if (m && (m[1] !== '' || m[2] !== '')) {
      if (m[1] === '') { start = Math.max(0, size - Number(m[2])); end = size - 1; }
      else { start = Number(m[1]); end = m[2] === '' ? size - 1 : Math.min(Number(m[2]), size - 1); }
    }
    if (start == null || start > end || start >= size) { res.writeHead(416, { 'content-range': `bytes */${size}` }); return res.end(); }
    res.writeHead(206, { ...head, 'content-range': `bytes ${start}-${end}/${size}`, 'content-length': end - start + 1 });
    if (req.method === 'HEAD') return res.end();
    if (video) return sendVideo(res, abs, start, end, st);
    return pipe(fs.createReadStream(abs, { start, end }), res);
  }
  if (req.headers['if-none-match'] === etag) { res.writeHead(304, head); return res.end(); }
  res.writeHead(200, { ...head, 'content-length': size });
  if (req.method === 'HEAD') return res.end();
  if (video && size > 0) return sendVideo(res, abs, 0, size - 1, st);
  pipe(fs.createReadStream(abs), res);
}
/**
 * Ролик отдаётся кусками, и между кусками файл закрыт (28.11.2026). Раньше ответ держал файл открытым, пока плеер не
 * дочитает его до конца, а плеер на паузе не дочитывает никогда: Windows не даёт подменить открытый файл, и новая
 * сборка монтажа свадьбы почти 4 часа ждала в .tmp.mp4 (os.replace: WinError 5), пока в чьей-то вкладке стоял на
 * паузе прежний ролик; владелец всё это время видел старый. Теперь файл открыт только на время чтения куска
 * (миллисекунды), пока сервер ждёт клиента, он свободен. Файл подменили посреди ответа: этот ответ обещал байты
 * прежнего файла, поэтому он обрывается; плеер спросит снова и получит новый ролик (страница видит новый адрес с ?v=).
 */
const VIDEO_CHUNK = 1 << 20;
async function sendVideo(res, abs, start, end, st) {
  let pos = start, closed = false;
  res.on('close', () => { closed = true; });
  try {
    while (pos <= end && !closed) {
      const want = Math.min(VIDEO_CHUNK, end - pos + 1), buf = Buffer.allocUnsafe(want);
      let got = 0, fh = null;
      try {
        fh = await fsp.open(abs, 'r');
        const now = await fh.stat();
        if (now.size !== st.size || Math.floor(now.mtimeMs) !== Math.floor(st.mtimeMs)) { res.destroy(); return; }
        got = (await fh.read(buf, 0, want, pos)).bytesRead;
      } finally { if (fh) await fh.close().catch(() => {}); }
      if (!got) { res.destroy(); return; }
      pos += got;
      if (closed) return;
      if (!res.write(got === want ? buf : buf.subarray(0, got))) await new Promise((done) => { const go = () => { res.off('drain', go); res.off('close', go); done(); }; res.on('drain', go); res.on('close', go); });
    }
    if (!closed) res.end();
  } catch { try { res.destroy(); } catch { /* */ } }
}
function pipe(stream, res) {
  stream.on('error', () => { try { res.destroy(); } catch { /* */ } });
  res.on('close', () => stream.destroy());
  stream.pipe(res);
}

function sse(req, res, url) {
  res.writeHead(200, { 'content-type': 'text/event-stream; charset=utf-8', 'cache-control': 'no-store', connection: 'keep-alive', 'x-accel-buffering': 'no' });
  res.write(`retry: 3000\n\n`);
  res.write(`event: hello\ndata: ${JSON.stringify({ name: 'maizen-studio', version: VERSION, started: STARTED, lastId: recent.at(-1)?.id ?? 0 })}\n\n`);
  const since = Number(req.headers['last-event-id'] ?? url.searchParams.get('since'));
  if (Number.isFinite(since) && since > 0) for (const ev of recent) if (ev.id > since) res.write(`id: ${ev.id}\nevent: activity\ndata: ${JSON.stringify(res.guest ? guestView({ event: ev, running: runningList(), replay: true }, res.guest) : { event: ev, running: runningList(), replay: true })}\n\n`);
  clients.add(res);
  req.on('close', () => clients.delete(res));
}

/** очередь «Софт»: классы ошибок, помеченные общими заметки, предложения ИИ, частота классов (lib/soft.mjs) */
function softBody() {
  const classes = Soft.loadClasses();
  return {
    items: Soft.queue(notes, { all: true }), stats: Soft.stats(notes), statuses: Soft.SOFT_STATUS_RU,
    learn: learnSummary(),
    classes: Object.fromEntries(Object.entries(classes).map(([id, c]) => [id, { name: c.name, rule: c.rule || '', lesson: c.lesson || '' }])),
  };
}
/**
 * Темп фильмов против эталона конкурентов (монтажёр: studio/bin/tempo.mjs, studio/tempo/): цель из benchmark.json и два
 * последних замера каждого фильма из history (замеры по плану; замер детектором по ролику идёт, только если других нет).
 */
function tempoBody() {
  const dir = path.join(STUDIO, 'tempo');
  const bench = (() => { try { return JSON.parse(fs.readFileSync(path.join(dir, 'benchmark.json'), 'utf8')); } catch { return null; } })();
  const t = bench?.target || null;
  const KIND = { d: 'диалог', a: 'действие', c: 'погоня', g: 'шутка', r: 'реакция', e: 'место' };
  const films = {};
  let files = []; try { files = fs.readdirSync(path.join(dir, 'history')).filter((f) => f.endsWith('.json')).sort(); } catch { /* замеров нет */ }
  for (const f of files) {
    let h; try { h = JSON.parse(fs.readFileSync(path.join(dir, 'history', f), 'utf8')); } catch { continue; }
    const film = /series[\\/]+([^\\/]+)[\\/]/.exec(String(h.source || ''))?.[1];
    if (!film || !Array.isArray(h.minutes)) continue;
    const kinds = h.by_kind || {}, total = Object.values(kinds).reduce((s, x) => s + (x.n || 0), 0);
    (films[film] ||= []).push({
      name: f.replace(/^\d{8}-\d{4}-/, '').replace(/\.json$/, ''), measured: h.measured || null, detector: !!h.detector, seconds: h.seconds ?? null, shots: h.shots ?? null,
      cutsPerMin: h.cuts_per_min ?? null, median: h.median ?? null, p90: h.p90 ?? null, wpm: h.wpm ?? null, hookShots: h.hook_30s?.shots ?? null,
      minutes: h.minutes.map((m) => ({ m: m.m, cuts: m.cuts, words: m.words ?? null, scenes: (m.scenes || []).map((x) => String(x)).slice(0, 8) })),
      kinds: total ? Object.fromEntries(Object.entries(kinds).filter(([, x]) => x.n).map(([k, x]) => [k, Math.round((100 * x.n) / total)])) : null,
    });
  }
  for (const k of Object.keys(films)) {
    const plan = films[k].filter((x) => !x.detector);
    films[k] = (plan.length ? plan : films[k]).slice(-2);
  }
  return {
    target: t ? { minuteCuts: t.minute_cuts?.median ?? null, hookShots: t.hook_30s_shots ?? null, cutsPerMin: t.cuts_per_min?.median ?? null, median: t.median_shot ?? null, p90: t.p90_shot ?? null, wpm: t.wpm?.median ?? null, kinds: Object.fromEntries(Object.entries(t.by_kind || {}).filter(([, x]) => x.share).map(([k, x]) => [k, x.share])) } : null,
    kindNames: KIND, made: bench?.made || null, films,
  };
}
/** последний замер локальных моделей (bin/learn.mjs eval, AI-MODELS.md «Как модели учатся»): коротко, для блока «Софт» */
function learnSummary() {
  const e = lastLearnEval();
  if (!e) return null;
  const n = e.notes || {}, c = e.critic || {};
  return {
    time: e.time, gold: n.gold ?? 0,
    words: n.words ? { cls: n.words.cls, n: n.words.n, pct: n.words.clsPct } : null,
    model: n.model && n.model.n ? { cls: n.model.cls, n: n.model.n, pct: n.model.clsPct } : null,
    fewShot: !!e.config?.notesFewShot, hints: !!e.config?.criticHints,
    critic: { notes: c.notes ?? 0, caught: c.caught ?? 0, finds: c.finds ?? 0, real: c.real ?? 0, false: c.false ?? 0, open: c.open ?? 0, run: c.run ? { hit: c.run.plain.hit, pos: c.run.plain.pos, falseAlarm: c.run.plain.falseAlarm, neg: c.run.plain.neg } : null },
  };
}
/** инженер поменял статус класса (notes.mjs engine set пишет data/soft.json): окна обновляют блок */
function softChanged() { broadcast('soft', { time: new Date().toISOString() }); }


// ---------------------------------------------------------------- путь правки (lib/noteflow.mjs)
// Раздача правок хозяевам после закрытия пачки и статус правки словами для человека. Что знает студия о роликах и
// очереди, собирается в один раз на проход (flowCtx): когда перерисован ролик сцены, когда очередь дорисует его,
// какая сессия работала последней.
let lastSt = null, lastStAt = 0, flowSig = '', flowCache = null, flowCacheAt = 0, titlesCache = null, titlesAt = 0;
function filmTitles() {
  if (!titlesCache || Date.now() - titlesAt > 300000) {
    try { titlesCache = Object.fromEntries(pipelineState().films.map((f) => [f.id, f.title])); titlesAt = Date.now(); } catch { titlesCache = titlesCache || {}; }
  }
  return titlesCache;
}
function flowCtx(now = Date.now()) {
  if (flowCache && now - flowCacheAt < 2000) return flowCache;
  const st = lastSt, lastSeen = {}, videos = new Map(), wholes = new Map();
  for (const e of recent) if (e.session) { const t = Date.parse(e.time) || 0; if (t > (lastSeen[e.session] || 0)) lastSeen[e.session] = t; }
  if (st) {
    for (const s of st.scenes) if (s.video?.mtime) videos.set(s.id, { id: s.id, mtime: Date.parse(s.video.mtime) });
    // ролик фильма целиком: у эпизода 1 черновик фильма, у пляжа сборка частей (монтаж и куски не в счёт)
    for (const e of st.episodes) if (e.video?.mtime && !e.piece && !e.montage) { const film = e.film || e.id.replace(/-film$/, ''); if (/-film$/.test(e.id) || e.film) wholes.set(film, { id: e.id, mtime: Date.parse(e.video.mtime), parts: e.parts || [] }); }
  }
  let tickets = [], hist = [];
  try { const q = queueState({ clean: false }); tickets = [...q.running.map((t) => ({ ...t, running: true })), ...q.waiting]; hist = readHistory(); } catch { /* очередь не прочиталась: без оценки */ }
  // время конца каждой задачи очереди считается один раз на снимок, а не для каждой правки заново: раньше оценка шла
  // правки × задачи × 3000 строк истории, и сервер был занят половину времени (зависание студии 26.11.2026 16:54–16:59)
  const ends = [];
  { let at = now; for (const t of tickets) { if (t.stage === 'ai') continue; const sec = estimate(t, hist)?.seconds ?? 180; at += t.running ? Math.max(20, sec - (now - (Date.parse(t.started) || now)) / 1000) * 1000 : sec * 1000; if (t.scene) ends.push({ scene: t.scene, at }); } }
  const etaOf = (scene) => {
    const film = N.filmOfNote({ scene });
    let eta = null;
    for (const t of ends) if (t.scene === scene || t.scene === film || String(scene).startsWith(`${t.scene}/`)) eta = t.at;
    return eta ? Math.ceil(eta / 60000) * 60000 : null;
  };
  const videoOf = (scene) => {
    const film = N.filmOfNote({ scene }), own = videos.get(scene), whole = wholes.get(film);
    return own ? { ...own, t: 'scene' } : whole ? { id: whole.id, mtime: whole.mtime, t: 'film' } : null;
  };
  const partAt = (film, time) => { const p = (wholes.get(film)?.parts || []).find((x) => time >= x.start && time < x.start + x.dur); return p ? String(p.scene).split('/')[1] || null : null; };
  const titles = filmTitles();
  flowCache = { notes, batches: N.settling(notes, now), lastSeen, filmTitle: (f) => titles[f] || f, partAt, videoOf, etaOf, fixMs: Flow.typicalFix(notes) };
  flowCacheAt = now;
  return flowCache;
}
/** правка для страниц: адрес кадра и статус словами для человека (human: { kind, text с %T, time, link }) */
function humanOf(n, c = flowCtx()) {
  const hs = Flow.humanStatus(n, c);
  if (!hs) return null;
  if (hs.link) { const v = c.videoOf(n.scene); hs.link = v ? { id: v.id, time: v.t === 'film' ? (n.episodeTime ?? n.time ?? null) : (n.time ?? null) } : null; }
  return hs;
}
const outNote = (n, c = flowCtx()) => { const d = N.decorate(n), hs = humanOf(n, c); return hs ? { ...d, human: hs } : d; };
const outNotes = (list = notes) => { const c = flowCtx(); return list.map((n) => outNote(n, c)); };
/** раз в 15 секунд: раздать правки закрытых пачек, обновить окна, если статус какой-то правки для человека сменился */
async function flowTick() {
  if (!live()) return;
  try {
    if (!lastSt || Date.now() - lastStAt > 60000) { lastSt = await buildState(); lastStAt = Date.now(); }
    flowCache = null;
    const c = flowCtx();
    const sent = Flow.dispatch(notes, c);
    if (sent.length) {
      writeNotes();
      const by = new Map();
      for (const x of sent) (by.get(x.to.session) || by.set(x.to.session, []).get(x.to.session)).push(x);
      for (const [session, list] of by) appendEventLine(normalizeEvent({ stage: 'notes', status: 'progress', scene: N.filmOfNote(list[0].note), message: `правки переданы: «${session}» (${list[0].to.roleRu}): ${list.map((x) => `#${x.note.id}`).join(' ')}`, source: 'studio' }));
      pumpEvents();
      flowCache = null;
    }
    const sig = JSON.stringify(notes.map((n) => { const hs = Flow.humanStatus(n, flowCtx()); return hs ? [n.id, hs.kind, hs.time] : 0; }));
    if (sent.length || sig !== flowSig) { const first = !flowSig; flowSig = sig; if (!first || sent.length) broadcast('notes', { op: 'reload', notes: outNotes() }); }
    return sent;
  } catch (e) { log('путь правки:', e.message); return []; }
}
setInterval(flowTick, 15000).unref();
/** автор закончил писать правки: его пачка закрывается сразу и раздаётся (кнопка «Я закончил правки») */
async function settleNow(who, film) {
  const ids = N.settleBatch(notes, who, film || null);
  if (ids.length) { writeNotes(); log(`заметки: пачка закрыта автором (${N.authorRu(who)}), правок ${ids.length}`); }
  const sent = await flowTick();
  return { ok: true, closed: ids.map(Number), sent: sent.map((x) => ({ id: x.note.id, what: x.to.what, role: x.to.roleRu })) };
}

async function stateBody() {
  const st = await buildState();
  lastSt = st; lastStAt = Date.now();
  const decorated = outNotes();
  return {
    name: 'maizen-studio', version: VERSION, started: STARTED, now: new Date().toISOString(),
    paths: { project: PROJECT, series: SERIES, scenes: SCENES, voiceWork: VOICE_WORK, studio: STUDIO, data: DATA, events: EVENTS_FILE, notes: NOTES_FILE },
    ...st,
    notes: decorated, noteCounts: N.countNotes(notes),
    sceneNotes: Object.fromEntries(st.scenes.map((s) => [s.id, N.countNotes(notes.filter((n) => n.scene === s.id))])),
    running: runningList(),
    // (несданные подмены библиотек: шапка показывает, с какого времени лежит lib-new и чья; lib/rerender.mjs)
    libSwaps: (() => { try { return Rerender.pendingSwaps(); } catch { return []; } })(),
    events: recent.slice(-300),
    files: recentFiles.slice(-60),
  };
}

/** заметка с места в эпизоде: переводим во время сцены, если можно */
async function prepareNoteInput(body) {
  const input = { ...body };
  if (input.scene === 'episode' || (input.episodeTime != null && !input.scene)) {
    const st = await buildState();
    const ep = st.episodes.at(-1);
    const t = Number(input.episodeTime ?? input.time);
    const at = Number.isFinite(t) ? episodeToScene(ep, t) : null;
    if (at) { input.scene = at.scene; input.time = at.time; input.episodeTime = t; input.shot ??= shotAt(st.scenes.find((s) => s.id === at.scene), at.time); }
    else { input.scene = 'episode'; if (Number.isFinite(t)) input.time = t; }
  } else if (input.scene && input.time != null && input.shot == null) {
    const st = await buildState();
    input.shot = shotAt(st.scenes.find((s) => s.id === input.scene), Number(input.time)) ?? undefined;
  }
  return input;
}

function statusEvent(note, entry) {
  const parts = [`заметка #${note.id}`];
  if (entry.status) parts.push(`${N.STATUS_RU[entry.from] || entry.from} → ${N.STATUS_RU[entry.status]}`);
  const head = parts.join(': ');
  const ev = normalizeEvent({
    stage: 'notes', scene: note.scene, status: entry.status === 'fixed' || entry.status === 'verified' ? 'done' : 'progress',
    message: entry.msg ? `${head}. ${N.authorRu(entry).replace(/^./, (c) => c.toUpperCase())}: ${entry.msg}` : `${head} (${N.authorRu(entry)})`,
    note: note.id, source: entry.author,
  });
  appendEventLine(ev);
  pumpEvents();
}

/** новая заметка: файл, живая лента, событие. Один путь для страницы студии и для сайта проверки. */
async function addNote(input) {
  // Та же заметка второй раз подряд (двойной щелчок, Ctrl+Enter, пока сохраняется кадр, или повтор запроса страницей,
  // пока сервер перезапускался: 25.11.2026 одна правка владельца записалась шесть раз): тот же автор, текст, сцена и
  // место за последние 2 минуты. Новая не создаётся, отдаётся уже записанная. Список заметок читается с диска при
  // запуске, поэтому повтор после перезапуска сервера тоже находит записанную.
  const text0 = String(input.text ?? '').trim(), now0 = Date.now();
  const same = text0 && notes.findLast((n) => n.text === text0 && (n.scene || '') === (input.scene || '') && (n.author || 'owner') === (input.author || 'owner') && (n.by || '') === (input.by || '')
    && now0 - Date.parse(n.created) < 120000 && Math.abs((Number(n.episodeTime ?? n.time) || 0) - (Number(input.episodeTime ?? input.time) || 0)) < 0.5);
  if (same) return N.decorate(same);
  const prepared = await prepareNoteInput(input);
  // что смотрел автор (сайт проверки шлёт ролик и его версию): правка к прежней версии помнит это, и студия отвечает
  // автору под правкой «посмотрите новую версию» (lib/seen.mjs, список инженера п. 15)
  let seen = null;
  if (prepared.seen) { try { seen = Seen.seenCheck({ seen: prepared.seen, scene: prepared.scene, videos: (await siteHeavy()).videos, notes }); } catch { seen = null; } }
  prepared.seen = seen || undefined;
  const note = N.createNote(notes, prepared);
  const reply = Seen.seenReply(note.seen, notes);
  if (reply) { try { N.patchNote(notes, note.id, { author: 'agent', by: 'студия', msg: reply }); } catch { /* ответ не обязателен */ } }
  writeNotes();
  flowCache = null;
  const d = outNote(note);
  broadcast('notes', { op: 'create', note: d });
  appendEventLine(normalizeEvent({ stage: 'notes', scene: note.scene, status: 'progress', message: `новая заметка #${note.id} (${N.authorRu(note)}): ${note.text}${Seen.seenTag(note)}`, note: note.id, source: note.author, image: d.imagePath }));
  pumpEvents();
  return d;
}
/** правка заметки: файл, живая лента, событие о статусе или ответе */
function changeNote(id, patch) {
  const r = N.patchNote(notes, id, patch);
  writeNotes();
  flowCache = null;
  const d = outNote(r.note);
  flowSig = '';   // (the next tick sends the whole list again: the marks of the timeline change colour at once)
  broadcast('notes', { op: 'update', note: d });
  if (r.entry.status || r.entry.msg) statusEvent(r.note, r.entry);
  return d;
}
/** со страницы студии пишут владелец и агент; «менеджер» бывает только с сайта проверки (ворота) */
const localAuthor = (body) => ({ ...body, author: body.author === 'agent' ? 'agent' : body.author === 'owner' ? 'owner' : undefined, by: undefined });

async function handleApi(req, res, url) {
  const p = url.pathname;
  const m = req.method;
  if (p === '/api/ping') return json(res, 200, { ok: true, name: 'maizen-studio', version: VERSION, started: STARTED, pid: process.pid, port: PORT, auto: AUTO, serving: SERVING, handing: HANDING, watch: watchState(), lag: LAG, slow: SLOW.slice(-5) });
  // передача порта новому процессу (bin/open.mjs --restart): только с этого компьютера и только со знаком из data/server.json
  if (p === '/api/handoff' && m === 'POST') {
    if (res.guest) return fail(res, 403, 'только на этом компьютере');
    const body = await readBody(req);
    if (!body?.token || body.token !== HANDOFF_TOKEN) return fail(res, 403, 'нет знака передачи');
    json(res, 200, { ok: true, pid: process.pid, watch: watchState() });
    setImmediate(() => handOff(String(body.why || 'перезапуск').slice(0, 120)));
    return;
  }
  if (p === '/api/state' && m === 'GET') {
    const b = await stateBody();
    if (res.guest) b.guest = { name: res.guest.name, role: res.guest.role };   // страница открыта с сайта проверки: только просмотр и правки
    return json(res, 200, b);
  }
  if (p === '/api/site' && m === 'GET') return json(res, 200, await siteBody({ name: 'владелец', role: 'owner', local: true }));   // сайт проверки для владельца, без входа
  if (p === '/api/events' && m === 'GET') return sse(req, res, url);
  if (p === '/api/events' && m === 'POST') {
    const body = await readBody(req);
    let ev;
    try { ev = normalizeEvent(body); } catch (e) { return fail(res, 400, e.message); }
    // сдача анимации только с проверенными листами кадров всех сцен (lib/sheets.mjs; задача владельца 26.11.2026)
    if (ev.stage === 'animation' && ev.status === 'done' && ev.scene) {
      const g = sheetGate(ev.scene);
      if (!g.ok) return fail(res, 409, `сдача анимации не принята: ${g.why}. Листы: node studio/bin/sheet.mjs status --film ${String(ev.scene).split('/')[0]}`);
    }
    appendEventLine(ev);
    pumpEvents();
    const stored = recent.findLast((x) => x.time === ev.time && x.stage === ev.stage && x.message === ev.message) || ev;
    return json(res, 201, { ok: true, event: stored });
  }
  if (p === '/api/feed' && m === 'GET') {
    const since = Number(url.searchParams.get('since')) || 0;
    const limit = Math.min(600, Number(url.searchParams.get('limit')) || 100);
    const list = recent.filter((e) => e.id > since);
    return json(res, 200, { events: list.slice(-limit), running: runningList(), files: recentFiles.slice(-limit) });
  }
  // классы заметок пачкой от сторожа ai-watch (очередь «Софт»): одна запись файла и одно обновление окон на пачку
  if (p === '/api/notes/soft' && m === 'POST') {
    const body = await readBody(req, 2 * 1024 * 1024);
    if (!Array.isArray(body?.items) || body.items.length > 1000) return fail(res, 400, 'items: [{id, guess}] (до 1000)');
    const ok = [], errors = [];
    for (const it of body.items) {
      try { N.patchNote(notes, it.id, { soft: { guess: it.guess }, author: 'agent' }); ok.push(it.id); }
      catch (e) { errors.push(`#${it?.id}: ${e.message}`); }
    }
    if (ok.length) { writeNotes(); broadcast('notes', { op: 'reload', notes: outNotes() }); }
    return json(res, 200, { ok, errors });
  }
  // автор закончил писать правки: пачка закрывается сразу и раздаётся (кнопка «Я закончил правки»)
  if (p === '/api/notes/settle' && m === 'POST') {
    const body = await readBody(req);
    return json(res, 200, await settleNow({ author: 'owner' }, typeof body?.film === 'string' ? body.film : null));
  }
  // сессия забрала переданные ей правки (notes.mjs wait): второй раз о них не будят
  if (p === '/api/notes/told' && m === 'POST') {
    const body = await readBody(req);
    if (typeof body?.session !== 'string' || !body.session.trim()) return fail(res, 400, 'session: имя сессии');
    const list = Flow.untold(notes, body.session.trim());
    if (list.length && body.mark !== false) { const at = new Date().toISOString(); for (const n of list) n.assigned.told = at; writeNotes(); }
    return json(res, 200, { notes: outNotes(list) });
  }
  if (p === '/api/notes/flow' && m === 'GET') return json(res, 200, { summary: Flow.summary(notes), batches: N.settling(notes) });
  if (p === '/api/notes' || p.startsWith('/api/notes/')) {
    const idInPath = p.startsWith('/api/notes/') ? decodeURIComponent(p.slice('/api/notes/'.length)) : null;
    if (m === 'GET') {
      if (idInPath) { const n = notes.find((x) => String(x.id) === idInPath); return n ? json(res, 200, outNote(n)) : fail(res, 404, 'нет заметки'); }
      const q = Object.fromEntries(url.searchParams);
      if (q.open != null) q.open = q.open !== '0' && q.open !== 'false';
      const list = outNotes(N.filterNotes(notes, q));
      return json(res, 200, { notes: list, counts: N.countNotes(notes) });
    }
    if (m === 'POST' && !idInPath) {
      const body = await readBody(req);
      let d;
      try { d = await addNote(localAuthor(body)); } catch (e) { return fail(res, 400, e.message); }
      return json(res, 201, { ok: true, note: d });
    }
    if (m === 'PATCH') {
      const body = await readBody(req);
      const id = idInPath ?? body.id;
      if (id == null) return fail(res, 400, 'нужен id');
      let d;
      try { d = changeNote(id, localAuthor(body)); } catch (e) { return fail(res, e.status || 400, e.message); }
      return json(res, 200, { ok: true, note: d });
    }
    if (m === 'DELETE' && idInPath) {
      let n;
      try { n = N.deleteNote(notes, idInPath); } catch (e) { return fail(res, e.status || 400, e.message); }
      notesGone.add(String(n.id));
      writeNotes();
      broadcast('notes', { op: 'delete', id: n.id });
      return json(res, 200, { ok: true, deleted: n.id });
    }
    return fail(res, 405, 'метод не поддерживается');
  }
  // ---- живая сцена
  if (p === '/api/stage/plans' && m === 'GET') return json(res, 200, { plans: stage.listPlans(), status: stage.status() });
  if (p === '/api/stage/meta' && m === 'GET') {
    try { return json(res, 200, await stage.meta(url.searchParams.get('plan') || '')); }
    catch (e) { return json(res, e.status || 500, { error: e.message, errors: e.errors }); }
  }
  if (p === '/api/stage/frames' && m === 'GET') {
    const q = url.searchParams;
    try {
      const body = await stage.frames(q.get('plan') || '', q.get('v') || null, Math.max(0, Number(q.get('from')) || 0), Math.max(1, Math.min(240, Number(q.get('count')) || 30)));
      res.writeHead(200, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store', 'content-length': Buffer.byteLength(body) });
      return res.end(body);
    } catch (e) { return fail(res, e.status || 500, e.message); }
  }
  // ---- машина, сессии, очередь видеокарты
  if (p === '/api/resources' && m === 'GET') return json(res, 200, resources.snapshot());
  if (p === '/api/sessions' && m === 'GET') return json(res, 200, lanesBody());
  if (p === '/api/deadlines' && m === 'GET') return json(res, 200, deadlinesForLanes());
  if (p === '/api/pipeline' && m === 'GET') return json(res, 200, pipelineState());
  if (p === '/api/releases' && m === 'GET') { const rel = (await siteHeavy()).releases || []; return json(res, 200, { releases: rel, waiting: Releases.waitingFor(rel, { owner: true }) }); }   // выпуски и «Ждёт тебя»: «Готовое» и сайт   // конвейер фильма (lib/pipeline.mjs, ROLES.md)
  if (p === '/api/tempo' && m === 'GET') return json(res, 200, tempoBody());   // темп против эталона (studio/tempo, монтажёр)
  if (p === '/api/budget' && m === 'GET') return json(res, 200, budgetState());   // бюджет: заказы ElevenLabs (lib/budget.mjs, tools/eleven_gate.py)
  if (p === '/api/soft' && m === 'GET') return json(res, 200, softBody());   // очередь «Софт» (lib/soft.mjs, ENGINEER.md)
  if (p === '/api/models' && m === 'GET') return json(res, 200, modelsState());
  if (p === '/api/styles' && m === 'GET') return json(res, 200, Styles.stylesState());
  if (p.startsWith('/api/styles/preview/') && m === 'GET') {
    const parts = p.slice('/api/styles/preview/'.length).split('/');
    const fp = parts.length === 2 ? Styles.previewTilePath(decodeURIComponent(parts[0]), decodeURIComponent(parts[1])) : null;
    if (!fp) return fail(res, 404, 'нет плитки превью');
    res.writeHead(200, { 'Content-Type': 'image/png', 'Cache-Control': 'public, max-age=60' });
    return fs.createReadStream(fp).pipe(res);
  }
  if (p === '/api/styles' && m === 'POST') {
    const b = await readBody(req);
    const ep = typeof b.ep === 'string' && FILM_ID.test(b.ep) ? b.ep : null;
    if (!ep) return fail(res, 400, 'ep: папка эпизода');
    const cfg = Styles.loadStylesConfig();
    const cur = cfg.episodes[ep] || { engine: cfg.defaultEngine || 'v1', pack: cfg.defaultPack || 'vanilla-16' };
    const nextEngine = b.engine === 'v1' || b.engine === 'v2' ? b.engine : cur.engine;
    const nextPack = typeof b.pack === 'string' && /^[a-zA-Z0-9_-]+$/.test(b.pack) ? b.pack : cur.pack;
    cfg.episodes[ep] = { engine: nextEngine, pack: nextPack };
    Styles.saveStylesConfig(cfg);
    try {
      if (b.rebuild) {
        await Styles.rebuildEpisodeLibrary(ep, nextEngine, nextPack);
      } else {
        Styles.patchLibraryTune(ep, nextEngine);
      }
      appendEventLine(normalizeEvent({ stage: 'style', scene: ep, status: 'done', message: `стиль ${ep}: движок ${nextEngine}, текстуры ${nextPack}${b.rebuild ? ' (мир пересобран)' : ''}`, source: 'owner' }));
      pumpEvents();
      return json(res, 200, { ok: true, applied: { ep, engine: nextEngine, pack: nextPack }, styles: Styles.stylesState() });
    } catch (e) {
      return fail(res, 500, e.message);
    }
  }
  if (p === '/api/downloads' && m === 'GET') return json(res, 200, downloadsBody());
  if (p === '/api/downloads' && m === 'POST') {
    const b = await readBody(req);
    if (!['suspend', 'resume'].includes(b.action)) return fail(res, 400, 'action: suspend или resume');
    if (!statSafe(PAUSE_TOOL)) return fail(res, 404, 'нет studio/tools/pause-downloads.ps1');
    const out = await runPauseTool(b.action);
    log(`загрузки моделей: ${b.action}: ${out.text.split(/\r?\n/).filter(Boolean).slice(-3).join(' | ')}`);
    appendEventLine(normalizeEvent({ stage: 'download', status: out.code === 0 ? 'done' : 'error', message: `владелец: ${b.action === 'suspend' ? 'загрузки моделей на паузе' : 'загрузки моделей продолжены'}${out.code === 0 ? '' : ', ошибка: ' + out.text.slice(-200)}`, source: 'owner' }));
    pumpEvents();
    return json(res, out.code === 0 ? 200 : 500, { ok: out.code === 0, output: out.text.slice(-2000), ...downloadsBody() });
  }
  if (p === '/api/gpu' && m === 'GET') return json(res, 200, gpuBody());
  if (p === '/api/gpu' && m === 'POST') {
    const b = await readBody(req);
    const patch = {};
    if (b.slots != null) { const n = Number(b.slots); if (!(n >= 1 && n <= 8)) return fail(res, 400, 'slots: от 1 до 8'); patch.slots = n; }
    if (b.foreign != null) patch.foreign = !!b.foreign;
    writeConfig(patch);
    log(`очередь GPU: ${JSON.stringify(patch)}`);
    pushGpu(true);
    return json(res, 200, gpuBody());
  }
  if (p === '/api/gpu/cancel' && m === 'POST') {
    const b = await readBody(req);
    const t = readTickets().find((x) => x.id === b.id);
    if (!t) return fail(res, 404, 'нет такого билета');
    if (t.state === 'running') return fail(res, 409, 'задача уже идёт: её останавливает тот, кто запустил');
    removeTicket(t.id);
    appendEventLine(normalizeEvent({ stage: 'gpu', session: t.session, status: 'error', message: `владелец снял с очереди: ${t.label}`, run: `${t.id}-wait`, source: 'owner' }));
    pumpEvents();
    pushGpu(true);
    return json(res, 200, { ok: true });
  }
  // ---- производство эпизода и публикация
  const epParam = () => { const e = url.searchParams.get('ep'); if (e) return FILM_ID.test(e) ? e : null; const all = episodeDirs(); return all.includes('episode1') ? 'episode1' : all[0] || 'episode1'; };
  if (p === '/api/production' && m === 'GET') {
    const ep = epParam();
    if (!ep) return fail(res, 400, 'ep: папка фильма (episode1, ep2-beach)');
    const body = await productionState(ep, { events: recent, running: runningList() });
    body.sceneNotes = Object.fromEntries(body.scenes.map((s) => [s.noteScene, N.countNotes(notes.filter((n) => n.scene === s.noteScene))]));
    // открытые заметки владельца и менеджера по фильму эпизода (сцены episodeN/...): пока они есть, одобрять рано
    body.openOwnerNotes = notes.filter((n) => (n.author === 'owner' || n.author === 'manager') && (n.status === 'open' || n.status === 'in_progress') && String(n.scene || '').startsWith(`${ep}/`)).length;
    return json(res, 200, body);
  }
  // одобрение черновика (lib/review.mjs): без него чистовой 4K не начинается; после него сервер сам запускает чистовой
  // лист героев и реквизита фильма (lib/assets.mjs; правило владельца 26.11.2026: герои, костюмы и предметы готовятся
  // до анимации): состав, карточки, чего планы используют мимо листа, решение владельца
  if (p === '/api/assets' && m === 'GET') {
    const asked = url.searchParams.get('ep');
    const ep = asked && FILM_ID.test(asked) ? asked : null;
    if (!ep) return fail(res, 400, 'ep: папка фильма (episode1, ep2-beach)');
    const sheet = loadSheet(ep), dir = filmPaths(ep).dir;
    const withUrl = (list) => (list || []).map((x) => ({ ...x, cardUrl: x.card && statSafe(path.join(dir, x.card)) ? `${fileUrl(path.join(dir, x.card))}?v=${Math.round(statSafe(path.join(dir, x.card)).mtimeMs)}` : null }));
    return json(res, 200, { ep, state: sheetState(ep), review: assetsReview(ep), sheet: sheet ? { ...sheet, heroes: withUrl(sheet.heroes), items: withUrl(sheet.items), mobs: withUrl(sheet.mobs), places: withUrl(sheet.places) } : null });
  }
  // листы кадров и самопроверка аниматоров (lib/sheets.mjs): по фильмам, сцена -> лист, проверка, открытые ошибки
  if (p === '/api/sheets' && m === 'GET') {
    if (!sheetsCache || Date.now() - sheetsCache.at > 8000) sheetsCache = { at: Date.now(), body: { films: Sheets.sheetFilms().map((f) => Sheets.filmSheets(f)), checks: Sheets.CHECKS } };
    return json(res, 200, sheetsCache.body);
  }
  // кэш кадров движка (lib/segcache.mjs, studio/bin/cache.mjs): где он, сколько занято и сколько каждого фильма уже
  // нарисовано (последний подсчёт); подсчёт заново: POST /api/cache/film {ep}, он сам встаёт в очередь
  // «Скорость» (lib/speed.mjs): правки, очередь, решения за последние часы
  if (p === '/api/speed' && m === 'GET') {
    const hours = Math.min(24 * 14, Math.max(1, Number(url.searchParams.get('hours')) || 24));
    return json(res, 200, speedReport({ hours }));
  }
  if (p === '/api/cache' && m === 'GET') {
    if (!segCache || Date.now() - segCache.at > 5 * 60 * 1000) segCache = { at: Date.now(), where: Seg.where() };
    return json(res, 200, { where: segCache.where, films: Seg.films(), counting: [...cacheRuns.entries()].filter(([, pid]) => pidAlive(pid)).map(([ep]) => ep) });
  }
  if (p === '/api/cache/film' && m === 'POST') {
    const body = await readBody(req);
    const ep = typeof body.ep === 'string' && FILM_ID.test(body.ep) ? body.ep : null;
    if (!ep) return fail(res, 400, 'ep: папка фильма (episode1, ep2-beach)');
    const quality = body.quality === 'final' ? 'final' : 'draft';
    const was = cacheRuns.get(ep);
    if (was && pidAlive(was)) return json(res, 200, { ok: true, already: true, pid: was });
    const child = spawn(process.execPath, [path.join(STUDIO, 'bin', 'cache.mjs'), 'film', '--ep', ep, '--quality', quality, '--session', 'Студия: кэш'], {
      cwd: PROJECT, detached: true, windowsHide: true, stdio: 'ignore',
    });
    child.on('error', () => cacheRuns.delete(ep));
    child.unref();
    cacheRuns.set(ep, child.pid);
    return json(res, 200, { ok: true, pid: child.pid });
  }
  if (p === '/api/review/scenes' && m === 'GET') {
    const ep = url.searchParams.get('ep') || '';
    if (!FILM_ID.test(ep)) return fail(res, 400, 'ep: папка фильма');
    // сцены с решениями и где их смотреть (watch: кусок черновика и секунда в нём), без отпечатков
    const r = sceneReviews(ep);
    return json(res, 200, { ...r, scenes: siteScenes(ep) || r.scenes });
  }
  if (p === '/api/review' && m === 'GET') {
    const asked = url.searchParams.get('ep');
    const ep = asked ? (FILM_ID.test(asked) ? asked : null) : epParam();
    if (!ep) return fail(res, 400, 'ep: папка фильма (episode1, ep2-beach)');
    const review = filmReview(ep);
    return json(res, 200, { review, final: finalFor(ep, review), animationFinal: animationFinal(ep), montage: montageReview(ep) });
  }
  if (p === '/api/review' && m === 'POST') {
    const body = await readBody(req);
    const ep = FILM_ID.test(String(body.ep || '')) ? String(body.ep) : null;
    if (!ep) return fail(res, 400, 'ep: папка фильма (episode1, ep2-beach)');
    // подгонка по дублям (сессия после пересборки планов под длины дублей): одобрение переносится на новый план, если
    // постановка та же и у всех реплик дубли; после этого студия сама начинает финальный рендер
    if (body.action === 'fit') {
      let review;
      try { review = fitReview(ep, { by: typeof body.by === 'string' ? body.by : 'agent' }); } catch (e) { return fail(res, e.status || 400, e.message); }
      siteCache = null;
      const started = review.kind === 'plan' ? (!AUTO ? { started: false, reason: 'trial', why: 'проба: автоматика выключена' } : finalByHand(ep) ? { started: false, reason: 'running', why: 'финальный рендер уже рисует сессия' } : startFinal(ep, { print: review.print, by: review.record?.by })) : { started: false, reason: 'parts', why: 'фильм из частей: части перерисовывает аниматор по подогнанным планам' };
      appendEventLine(normalizeEvent({ stage: 'review', scene: ep, status: 'done', message: `${ep}: планы подогнаны по дублям, одобрение анимации перенесено на них${started.started ? '; финальный рендер запущен' : ''}`, source: 'agent' }));
      pumpEvents();
      return json(res, 200, { ok: true, review, final: finalFor(ep, review), finalStart: started });
    }
    const by = body.by === 'owner-chat' ? 'owner-chat' : 'owner';   // на этом порту решает владелец; менеджер решает на воротах
    if (by === 'owner-chat' && !(typeof body.quote === 'string' && body.quote.trim().length >= 3)) return fail(res, 400, 'одобрение из чата: нужна цитата владельца (quote)');
    if (body.action === 'approve_draft' || body.action === 'approve_draft_notes') {
      try { const r = approveDraft(ep, body.action === 'approve_draft_notes', { by, sinceOpen: Number(body.sinceOpen) }); siteCache = null; return json(res, 200, { ok: true, ...r }); } catch (e) { return fail(res, e.status || 400, e.message); }
    }
    if (typeof body.scene === 'string' && body.scene) {
      let r;
      try { r = sceneDecision(ep, body.scene.slice(0, 80), body.action, { by, note: by === 'owner-chat' ? `«${body.quote.trim().slice(0, 300)}»` : body.note, sinceOpen: Number(body.sinceOpen) }); } catch (e) { return fail(res, e.status || 400, e.message); }
      return json(res, 200, { ok: true, scenes: r.scenes, review: r.film?.review || null, final: r.film?.final || null });
    }
    let r;
    try { r = reviewDecision(ep, body.action, { by, quote: body.quote, note: body.note, what: body.what === 'montage' ? 'montage' : body.what === 'assets' ? 'assets' : 'animation' }); } catch (e) { return fail(res, e.status || 400, e.message); }
    return json(res, 200, { ok: true, review: r.review, final: r.final, finalStart: r.started });
  }
  if (p === '/api/publish' && m === 'GET') {
    const ep = epParam();
    if (!ep) return fail(res, 400, 'ep: папка фильма (episode1, ep2-beach)');
    return json(res, 200, publishState(ep));
  }
  return fail(res, 404, 'нет такого пути API');
}

// ------------------------------------------------------------------ сайт проверки: что видит менеджер (GET /api/site)
// Один ответ на всю страницу ui/review: ролики, заметки, кто работает, очередь, шаги эпизода. Наружу не уходят полные
// пути диска, списки файлов и журналы: поля берутся по списку, из текста пути вырезаются.
const REVIEW_UI = path.join(UI, 'review');
const scrub = G.makeScrubber([PROJECT, SERIES, DATA, VOICE_WORK, STUDIO, 'D:\\maizen-models', os.homedir()]);
/** всё дерево ответа без путей диска; адреса файлов страницы (/files/..., /engine/...) остаются как есть */
function deepScrub(v) {
  if (typeof v === 'string') return v.startsWith('/files/') || v.startsWith('/engine/') ? v : scrub(v);
  if (Array.isArray(v)) return v.map(deepScrub);
  if (v && typeof v === 'object') { const o = {}; for (const k of Object.keys(v)) o[k] = deepScrub(v[k]); return o; }
  return v;
}
/** менеджеру не показываем, какие модели, сервисы и подписки делают ролик (владелец, 25.11.2026: «менеджеру не обязательно
 *  знать, что за модели делают видос»): названия в текстах заменяются на «ИИ», почта, подписка и компьютер убираются */
const MODEL_WORDS = /(?<![A-Za-z])(?:claude(?:[ -]code)?(?:[ -][\w.]+)*|anthropic|openai|chatgpt|gpt[-\w.]*|fable[ -]?\d[\d.]*|opus[ -]?\d[\d.]*|sonnet[ -]?\d[\d.]*|haiku[ -]?\d[\d.]*|qwen[\w.-]*|mistral[\w.-]*|molmo[\w.-]*|whisper[\w.-]*|eleven(?:labs)?(?:[-_.]\w+)*|llama[\w.-]*|kimodo|hy-motion|ace-step[\w.-]*|voxcpm\w*|espeech|moss-[\w-]+|real-esrgan|wan ?\d[\d.]*)/gi;
const HIDE_KEYS = new Set(['account', 'plan', 'profile', 'host', 'os', 'app']);
function hideModels(v, key) {
  if (typeof v === 'string') return HIDE_KEYS.has(key) ? '' : v.startsWith('/files/') || v.startsWith('/engine/') ? v : v.replace(MODEL_WORDS, 'ИИ');
  if (Array.isArray(v)) return v.map((x) => hideModels(x, key));
  if (v && typeof v === 'object') { const o = {}; for (const k of Object.keys(v)) o[k] = hideModels(v[k], k); return o; }
  return v;
}
function guestView(data, guest) { const d = deepScrub(data); return guest && guest.role !== 'owner' ? hideModels(d) : d; }
const pick = (o, keys) => { const out = {}; for (const k of keys) if (o[k] !== undefined && o[k] !== null) out[k] = o[k]; return out; };

function siteNote(n) {
  const d = N.decorate(n);
  const out = pick(d, ['id', 'created', 'updated', 'author', 'by', 'scene', 'time', 'shot', 'episodeTime', 'group', 'status']);
  out.text = scrub(d.text);
  if (d.imageUrl && d.imageUrl.startsWith('/files/data/frames/')) out.imageUrl = d.imageUrl;
  const hs = humanOf(n);
  if (hs) out.human = { ...hs, text: scrub(hs.text) };
  if (Array.isArray(d.history)) out.history = d.history.map((h) => ({ ...pick(h, ['time', 'author', 'by', 'from', 'status', 'edited']), ...(h.msg ? { msg: scrub(h.msg) } : {}) }));
  return out;
}

/** решение по черновику для страницы проверки: состояние, кто решил и когда */
const siteReview = (rv) => ({ ...pick(rv, ['state', 'stateRu', 'approved', 'draftFresh', 'by', 'kind', 'what', 'ep', 'early', 'allowed']), ...(rv.stateRu ? { stateRu: scrub(rv.stateRu) } : {}), ...(rv.record?.time ? { time: rv.record.time } : {}) });

/** финальный рендер эпизода для страниц: состояние из lib/finalrun.mjs, ждёт ли он сейчас видеокарту, текст без путей диска */
const isFinalOf = (ep) => (x) => String(x.stage === 'gpu' && x.kind ? x.kind : x.stage).toLowerCase() === 'final' && x.scene === ep;
const finalByHand = (ep) => runningList().some((r) => !r.ended && !r.stale && isFinalOf(ep)(r));
function finalFor(ep, rv = filmReview(ep)) {
  if (!rv) return null;
  const f = finalState(ep, { print: rv.print });
  if (f.state === 'running') {
    const q = queueState({ clean: false });
    if (!q.running.some(isFinalOf(ep)) && q.waiting.some(isFinalOf(ep))) f.waiting = true;
  } else if (f.state === 'none' && rv.approved && finalByHand(ep)) {
    f.state = 'running'; f.external = true;   // чистовой запустила сессия своей командой, не студия
  }
  if (f.message) f.message = scrub(f.message);
  if (f.by) f.by = byRu(f.by);
  return f;
}

/** решение по черновику фильма (оба порта): запись, событие в ленту, а после одобрения сам запуск финального рендера 4K.
 *  by: 'owner', 'owner-chat' или 'manager:<имя>'. Ошибки decide (нет плана, нет черновика) летят наружу со status. */
/** сцены куска черновика (lib/sheets.mjs, куски по нынешнему film-draft.json): [{ scene, start, dur, at, title }] в
 *  секундах куска; at: секунда сцены в начале куска (сцена на стыке начинается в прошлом куске). Кэш на 10 с */
let piecePartsCache = { at: 0, by: new Map() };
function pieceParts(ep, name) {
  if (Date.now() - piecePartsCache.at > 10000) piecePartsCache = { at: Date.now(), by: new Map() };
  if (!piecePartsCache.by.has(ep)) {
    const m = new Map();
    try {
      for (const sc of Sheets.filmScenes(ep)) {
        if (!sc.pieces) continue;
        for (const s of sc.shots) {
          const piece = path.basename(s.video, '.mp4');
          if (!m.has(piece)) m.set(piece, new Map());
          const cur = m.get(piece).get(sc.key);
          if (!cur) m.get(piece).set(sc.key, { scene: sc.key, start: s.vt0, end: s.vt1, at: s.t0 - sc.t0, title: sc.title });
          else { cur.start = Math.min(cur.start, s.vt0); cur.end = Math.max(cur.end, s.vt1); }
        }
      }
    } catch { /* кусков нет */ }
    piecePartsCache.by.set(ep, m);
  }
  const r2 = (x) => Math.round(x * 100) / 100;
  return [...(piecePartsCache.by.get(ep).get(name)?.values() || [])].sort((a, b) => a.start - b.start)
    .map((x) => ({ scene: x.scene, start: r2(x.start), dur: r2(x.end - x.start), ...(x.at > 0.01 ? { at: r2(x.at) } : {}), title: x.title }));
}

/** сцены фильма с решениями для сайта (без отпечатков); название сцены из реестра студии, если там есть */
function siteScenes(ep, sceneById) {
  // сцена фильма с планом, нарисованная кусками: где её смотреть (кусок черновика и секунда в нём)
  const watch = new Map();
  try { for (const x of Sheets.filmScenes(ep)) if (x.pieces && x.video) watch.set(x.key, { id: `${ep}-draft-${path.basename(x.video, '.mp4')}`, t: Math.round((x.shots[0]?.vt0 || 0) * 100) / 100 }); } catch { /* кусков нет */ }
  try { return sceneReviews(ep).scenes.map(({ print: _p, ...x }) => ({ ...x, title: sceneById?.get(x.key)?.title || x.title, ...(watch.has(x.key) ? { watch: watch.get(x.key) } : {}) })); } catch { return undefined; }
}

/** решение по одной сцене; одобрены все сцены и черновик (сборка) свежий: фильм одобряется сам тем же путём, что кнопкой */
const voiceRuns = new Map();   // фильм/сцена -> pid заказа голосов
/** голоса сцены сами после её одобрения (решение владельца 26.11.2026, CLAUDE.md ea59a23): заказ монтажёра для реплик
 *  этой сцены (studio/bin/scene-voices.mjs: ворота, бюджет, v4), потом событие аниматору «голоса готовы, подгони» */
const voiceQueue = [];   // сцены, чьи голоса ждут своей очереди (по одному заказу за раз: одобрение всего черновика)
// очередь заказов голосов и идущий заказ пишутся на диск: перезапуск сервера их не теряет (новый процесс продолжает с файла)
const VOICE_Q = path.join(DATA, 'voice-queue.json');
const saveVoiceQueue = () => { try { const run = [...voiceRuns].find(([, pid]) => pidAlive(pid)); writeJsonAtomic(VOICE_Q, { running: run ? { key: run[0], pid: run[1] } : null, queue: voiceQueue }); } catch { /* */ } };
function loadVoiceQueue() {
  const q = readJson(VOICE_Q, null);
  if (!q) return;
  if (q.running?.pid && pidAlive(q.running.pid)) voiceRuns.set(q.running.key, q.running.pid);
  for (const k of q.queue || []) if (!voiceQueue.includes(k)) voiceQueue.push(k);
  if (q.running || voiceQueue.length) log(`голоса: с прошлого запуска ${q.running && voiceRuns.has(q.running.key) ? `идёт заказ ${q.running.key}, ` : ''}в очереди ${voiceQueue.length}`);
}
/** раз в 30 с: заказ кончился, а следующий не пошёл (его процесс запустил прежний сервер) — запустить следующий */
function voiceQueueTick() {
  if (!voiceQueue.length || [...voiceRuns.values()].some((pid) => pidAlive(pid))) return;
  const nx = voiceQueue.shift(); saveVoiceQueue();
  const [e2, ...rest] = nx.split('/'); startSceneVoices(e2, rest.join('/'));
}
every(voiceQueueTick, 30000);
function startSceneVoices(ep, id) {
  const key = `${ep}/${id}`;
  if (!AUTO) { log(`голоса сцены ${key}: проба (автоматика выключена), не заказываются`); return; }
  if (!fs.existsSync(path.join(SERIES, ep, 'voice', 'order-v4-isolated.py'))) return;
  const was = voiceRuns.get(key);
  if (was && pidAlive(was)) return;
  if ([...voiceRuns.values()].some((pid) => pidAlive(pid))) { if (!voiceQueue.includes(key)) voiceQueue.push(key); saveVoiceQueue(); log(`голоса сцены ${key}: в очереди заказов (${voiceQueue.length})`); return; }
  try {
    const child = spawn(process.execPath, [path.join(STUDIO, 'bin', 'scene-voices.mjs'), '--ep', ep, '--scene', id], { cwd: PROJECT, detached: true, windowsHide: true, stdio: 'ignore' });
    child.on('error', () => voiceRuns.delete(key));
    // следующая сцена очереди заказов — когда этот кончился
    child.on('exit', () => { voiceRuns.delete(key); if (!live()) return; const nx = voiceQueue.shift(); saveVoiceQueue(); if (nx) { const [e2, ...rest] = nx.split('/'); startSceneVoices(e2, rest.join('/')); } });
    child.unref();
    voiceRuns.set(key, child.pid);
    saveVoiceQueue();
    log(`голоса сцены ${key}: сцена одобрена, заказ пошёл сам (pid ${child.pid})`);
  } catch (e) { log(`голоса сцены ${key}: заказ не запустился: ${e.message}`); }
}

/**
 * Одобрение закрывает правки (список инженера 26.11.2026, п. 22, Р18: исправленные правки висели «исправлено, проверьте»
 * после того, как сцену одобрили, — 281 штука): исправленные правки одобренной сцены становятся «проверено» от имени
 * решившего, кроме тех, где автор хоть раз написал «не исправлено» (вернул правку из «исправлено»): их проверяет сам автор.
 */
function closeFixedOnApproval(ep, sceneId, title, by) {
  const key = `${ep}/${sceneId}`, who = String(by || 'owner');
  const author = who.startsWith('manager:') ? 'manager' : 'owner', name = author === 'manager' ? who.slice('manager:'.length) : undefined;
  const disputed = (n) => (n.history || []).some((e) => (e.author === 'owner' || e.author === 'manager') && ((e.from === 'fixed' && (e.status === 'open' || e.status === 'in_progress')) || /не\s+исправлен/i.test(e.msg || '')));
  let closed = 0, kept = 0;
  for (const n of [...notes]) {
    if (n.scene !== key || n.status !== 'fixed') continue;
    if (disputed(n)) { kept++; continue; }
    try { changeNote(n.id, { status: 'verified', author, by: name, msg: `проверено одобрением сцены «${title}»` }); closed++; } catch { /* правка не закрылась */ }
  }
  if (closed || kept) log(`${key}: одобрение закрыло исправленных правок ${closed}${kept ? `, оставило автору ${kept} (он писал «не исправлено»)` : ''}`);
  return { closed, kept };
}

/**
 * Одобрить весь черновик (дополнение владельца 26.11.2026: «ждёт вас» — только черновик выпуска целиком, в конце
 * «Одобрить весь черновик» / «Одобрить с правками»): все сцены на решении одобряются разом, каждая своим отпечатком;
 * сцена, к которой есть открытые правки людей, — «с правками»; notesAll — все сцены «с правками». Голоса сцен
 * заказываются по очереди, фильм одобряется сам, как и при последнем решении по сцене.
 */
function approveDraft(ep, notesAll, { by, sinceOpen }) {
  const sr = sceneReviews(ep);
  const open = new Set(notes.filter((n) => (n.author === 'owner' || n.author === 'manager') && (n.status === 'open' || n.status === 'in_progress') && n.scene).map((n) => n.scene));
  const out = { approved: 0, withNotes: 0, skipped: [] };
  let first = true;
  for (const s of sr.scenes) {
    if (s.state === 'approved') continue;
    if (s.state !== 'waiting' && s.state !== 'changes') { out.skipped.push(`${s.id}: ${s.stateRu}`); continue; }
    const action = notesAll || open.has(s.key) ? 'approve_notes' : 'approve';
    try { sceneDecision(ep, s.id, action, { by, note: 'черновик целиком', sinceOpen: first ? sinceOpen : undefined }); first = false; out.approved++; if (action === 'approve_notes') out.withNotes++; }
    catch (e) { out.skipped.push(`${s.id}: ${e.message}`); }
  }
  log(`${ep}: черновик целиком одобрен (${byRu(by)}): сцен ${out.approved}, из них с правками ${out.withNotes}${out.skipped.length ? `; не одобрены ${out.skipped.length}` : ''}`);
  return out;
}

function sceneDecision(ep, scene, action, { by, note, sinceOpen }) {
  let was = null;
  try { was = sceneReviews(ep).scenes.find((x) => x.id === String(scene))?.state || null; } catch { /* решится ниже */ }
  const r = decideScene(ep, scene, action, { by, note, sinceOpen });
  try { Releases.releasesTouched(); } catch { /* */ }
  if (action !== 'changes' && was !== 'approved') startSceneVoices(ep, r.scene.id);
  if (action !== 'changes') { try { closeFixedOnApproval(ep, r.scene.id, r.scene.title, by); } catch (e) { log(`закрытие правок одобрением: ${e.message}`); } }
  siteCache = null;
  const who = byRu(by);
  const what = `${ep}: сцена ${r.scene.title} ${action === 'approve' ? 'одобрена' : action === 'approve_notes' ? 'одобрена с правками (голоса сразу, правки картинки без нового одобрения)' : '— нужны правки'} (${who}); одобрено сцен ${r.approved} из ${r.total}`;
  log(what);
  appendEventLine(normalizeEvent({ stage: 'review', scene: `${ep}/${r.scene.id}`, status: action !== 'changes' ? 'done' : 'progress', message: what, source: String(by).startsWith('manager') ? 'manager' : 'owner' }));
  pumpEvents();
  let film = null;
  if (r.allApproved) {
    const fr = filmReview(ep);
    if (fr && !fr.approved && fr.draftFresh) film = reviewDecision(ep, 'approve', { by, note: 'все сцены одобрены по одной', start: false });
    else if (fr && !fr.approved) log(`${ep}: все сцены одобрены, фильм одобрится, когда сборка (черновик) будет свежей: ${fr.stateRu}`);
  }
  return { scenes: r, film };
}

function reviewDecision(ep, action, { by, quote, note, what: kind = 'animation', start = true }) {
  const review = decide(ep, action, { by, quote, note, what: kind });
  siteCache = null;   // страница проверки сразу видит новое решение, а не память трёхсекундной давности
  const who = byRu(by);
  let started = null, what;
  // лист героев и реквизита: отдельное решение владельца, ничего не запускает
  if (kind === 'assets') {
    what = action === 'approve' ? `лист героев и реквизита одобрен (${who}${by === 'owner-chat' ? `: «${String(quote).slice(0, 120)}»` : ''}): в планах можно использовать только то, что в листе` : `по листу героев и реквизита нужны правки (${who})`;
    log(`${ep}: ${what}`);
    appendEventLine(normalizeEvent({ stage: 'review', scene: ep, status: action === 'approve' ? 'done' : 'progress', message: `${ep}: ${what}`, source: 'owner' }));
    pumpEvents();
    return { review, started: null, final: null };
  }
  // одобрение монтажа и одобрение анимации фильма из частей финальный рендер не запускают: монтаж уже финальный материал,
  // а части фильма из частей нарисованы в финальном размере (после одобрения анимации фильм можно монтировать)
  if (kind === 'montage' || review.kind === 'parts') {
    const subject = kind === 'montage' ? 'монтаж' : 'анимация';
    what = action === 'approve' ? `${subject} ${kind === 'montage' ? 'одобрен' : 'одобрена'} (${who}${by === 'owner-chat' ? `: «${String(quote).slice(0, 120)}»` : ''})${kind === 'montage' ? '' : ': части в финальном размере, фильм можно монтировать'}` : `${kind === 'montage' ? 'по монтажу' : 'по анимации'} нужны правки (${who})`;
    log(`${ep}: ${what}`);
    appendEventLine(normalizeEvent({ stage: 'review', scene: ep, status: action === 'approve' ? 'done' : 'progress', message: `${ep}: ${what}`, source: String(by).startsWith('manager') ? 'manager' : 'owner' }));
    pumpEvents();
    return { review, started: null, final: null };
  }
  if (action === 'approve' && !voicesState(ep).complete) {
    // решение владельца 25.11.2026: голос после одобрения черновика анимации и до финального рендера. Дублей ещё нет:
    // финал не начинается; монтажёр делает голоса, планы подгоняются (review.mjs fit), и тогда студия рисует финал
    const v = voicesState(ep);
    what = `анимация одобрена (${who}${by === 'owner-chat' ? `: «${String(quote).slice(0, 120)}»` : ''}); дальше голоса: дублей нет у ${v.lines - v.voiced} реплик из ${v.lines}, потом подгонка и финальный рендер`;
    log(`${ep}: ${what}`);
    appendEventLine(normalizeEvent({ stage: 'review', scene: ep, status: 'done', message: `${ep}: ${what}`, source: String(by).startsWith('manager') ? 'manager' : 'owner' }));
    pumpEvents();
    return { review, started: { started: false, reason: 'voices', why: 'сначала голоса' }, final: finalFor(ep, review) };
  }
  if (action === 'approve') {
    // одобрение по сценам (start: false) финал не запускает: многочасовой рендер начинают кнопкой с подтверждением
    started = !start ? { started: false, reason: 'scenes', why: 'одобрено по сценам' } : !AUTO ? { started: false, reason: 'trial', why: 'проба: автоматика выключена' } : finalByHand(ep) ? { started: false, reason: 'running', why: 'чистовой уже рисует сессия' } : startFinal(ep, { print: review.print, by });
    const fin = started.started ? 'финальный рендер 4K запущен' : started.reason === 'scenes' ? 'финальный рендер запускается кнопкой «Запустить финальный рендер»' : started.reason === 'running' ? 'финальный рендер 4K уже идёт' : `финальный рендер 4K не запустился: ${started.why}`;
    what = `черновик одобрен (${who}${by === 'owner-chat' ? `: «${String(quote).slice(0, 120)}»` : ''}), ${fin}`;
    log(`${ep}: черновик одобрен (${who}); ${fin}${started.pid ? `, pid ${started.pid}` : ''}`);
  } else {
    what = `по черновику нужны правки (${who})`;
  }
  appendEventLine(normalizeEvent({ stage: 'review', scene: ep, status: action === 'approve' ? (started.started || started.reason === 'running' ? 'done' : 'error') : 'progress', message: `${ep}: ${what}`, source: String(by).startsWith('manager:') ? 'manager' : 'owner' }));
  pumpEvents();
  productionChanged(ep);
  return { review, final: finalFor(ep, review), started };
}

const PIECE_GROUP = { draft: 'куски черновика', '4k': 'куски финала', preview: 'превью' };
/** ролики и шаги эпизода читаются с диска: одно чтение на 3 секунды, сколько бы страниц ни спрашивало */
let siteCache = null;
function siteHeavy() {
  const now = Date.now();
  if (siteCache && now - siteCache.at < 3000) return siteCache.p;
  const p = (async () => {
    const st = await buildState();
    const sceneById = new Map(st.scenes.map((s) => [s.id, s]));
    const videoUrl = (v) => (v?.url && v.url.startsWith('/files/series/') && EXT.video.has(path.extname(v.name).toLowerCase()) ? v.url : null);
    const newest = (a, b) => String(b.updated || '').localeCompare(String(a.updated || ''));
    // файл ролика ещё пишется: ffprobe не прочитал его длину или файл менялся в последние 15 секунд. Страница такой не грузит.
    const isPending = (video) => video.duration == null || now - Date.parse(video.mtime) < 15000;
    const films = [];
    // куски фильма (lib/state.mjs filmPieces): черновик, 4K и превью, в том числе кусок, который рисуется прямо сейчас (файла ещё нет)
    const pieces = [];
    const approvedEp = new Map();
    const isApproved = (ep) => { if (!approvedEp.has(ep)) { let ok = false; try { ok = !!filmReview(ep)?.approved; } catch { /* нет плана фильма */ } approvedEp.set(ep, ok); } return approvedEp.get(ep); };
    // у эпизода есть план фильма (series/<эп>/render/film.json): ролик из отдельных сцен (episodeN) и его сцены это прежняя
    // версия, менеджеру она не нужна среди фильмов (25.11.2026: в «Фильмах» стоял двухминутный ролик вместо черновика)
    const hasFilmPlan = (ep) => fs.existsSync(path.join(SERIES, ep, 'render', 'film.json'));
    const oldScenes = new Set();
    for (const e of st.episodes) {
      if (e.piece) {
        const url = e.video ? videoUrl(e.video) : null;
        if (!url && !e.rendering) continue;
        const en = /^episode(\d+)$/i.exec(e.piece.episode);
        // склейка кусков черновика одним видео (render/preview/<эп>-draft-whole.mp4): пока движок не собрал свой черновик
        // (episodeN-film, у него кнопка одобрения), она стоит среди фильмов; собрал: склейка больше не показывается
        if (e.piece.kind === 'preview' && /draft-whole/i.test(e.piece.name)) {
          if (!url || st.episodes.some((x) => x.id === `${e.piece.episode}-film` && x.video)) continue;
          const wv = { id: e.id, title: `${en ? `Эпизод ${en[1]}` : e.piece.episode}: весь черновик одним видео`, kind: 'film', group: en ? `Эпизод ${en[1]}` : e.piece.episode,
            url, name: e.video.name, duration: e.video.duration ?? null, updated: e.video.mtime, parts: [], mine: new Set([e.id]) };
          if (isPending(e.video)) wv.pending = true;
          films.push(wv);
          continue;
        }
        const pv = {
          id: e.id, title: String(e.title || e.id).replace(/\s*\(рисуется\)$/, ''), kind: 'piece', group: `${en ? `Эпизод ${en[1]}` : e.piece.episode}: ${PIECE_GROUP[e.piece.kind] || e.piece.kind}`,
          url, name: e.video?.name || null, duration: e.video?.duration ?? null, updated: e.video?.mtime || e.updated || null, shots: [], mine: new Set([e.id]),
        };
        // кусок черновика по нынешнему плану: какие сцены в нём (как части у фильма; сцена на стыке: at = её секунда
        // в начале куска). Правка к куску ложится на сцену и время внутри неё, аниматор не ищет план по кадру
        if (e.piece.kind === 'draft' && e.video) {
          const pp = pieceParts(e.piece.episode, e.piece.name);
          if (pp.length) { pv.parts = pp; for (const x of pp) pv.mine.add(x.scene); }
        }
        if (e.rendering) { pv.rendering = true; pv.pending = true; }
        else if (isPending(e.video)) pv.pending = true;
        // 4K рисуется только после одобрения черновика: кусок 4K без одобрения остался от прежней версии фильма
        if (e.piece.kind === '4k' && !isApproved(e.piece.episode)) pv.old = true;
        pieces.push(pv);
        continue;
      }
      const url = videoUrl(e.video);
      if (!url) continue;
      const m = /^(episode(\d+))(?:-film(4k)?)?$/i.exec(e.id);
      const parts = (e.parts || []).map((x) => ({ scene: x.scene, start: x.start, dur: x.dur, ...(x.at ? { at: x.at } : {}), title: x.title || sceneById.get(x.scene)?.title || x.scene }));
      const v = {
        id: e.id, title: e.title, kind: 'film', group: m ? `Эпизод ${m[2]}` : e.title, url, name: e.video.name, duration: e.video.duration ?? e.duration ?? null, updated: e.video.mtime,
        parts,
        mine: new Set([e.id, ...parts.map((x) => x.scene)]),   // чьи заметки считать за этим фильмом (наружу не уходит)
      };
      if (isPending(e.video)) v.pending = true;
      if (e.montage) v.montage = true;
      // монтаж, собранный до принятого финала анимации (правило владельца 25.11.2026: монтаж только после него): не на
      // одобрение, в свёрнутой группе
      if (e.early) { pieces.push({ ...v, kind: 'piece', group: 'Монтаж до принятия анимации (не на одобрение)', old: true, parts: undefined, shots: [] }); continue; }
      // сборка частей аниматорами после принятого финала анимации: уже одобрена, осталась для сверки, в свёрнутой группе
      if (e.join) { pieces.push({ ...v, kind: 'piece', group: 'Сборка анимации (уже принята)', old: true, parts: undefined, shots: [] }); continue; }
      // два решения по фильму: одобрение анимации (по сборке аниматора) и одобрение монтажа (после финала анимации)
      if (e.film && e.montage) { const mr = montageReview(e.film); v.review = siteReview(mr); v.review.ep = e.film; }
      else if (e.film) {
        const ar = filmReview(e.film);
        if (ar) { v.review = siteReview(ar); v.review.ep = e.film; }
        // одобрение по сценам (решение владельца 26.11.2026): каждая сцена со своим решением
        v.scenes = siteScenes(e.film, sceneById);
      }
      // Части перерисованы после склейки фильма: их нынешние длины уже не те, из которых он склеен, и место в ролике попало
      // бы не в ту сцену. Признаки: сумма длин частей расходится с длиной ролика больше чем на 0,5 с или ролик какой-нибудь
      // части новее файла фильма. Тогда части не отдаём: правка ляжет на сам фильм и время в нём.
      const filmMs = Date.parse(e.video.mtime);
      const sum = parts.reduce((a, x) => a + (Number(x.dur) || 0), 0);
      // у монтажа место считается по его карте (клип -> часть и время в ней): карта остаётся верной, пока монтаж не
      // пересобран, даже если часть потом перерисована; правку внутри части монтажёр передаёт её аниматору
      // (карта сборки lib/join.mjs точна для своего ролика: перерисовка части после сборки её не портит)
      const stale = !e.exactMap && parts.length > 0 && ((e.video.duration != null && Math.abs(sum - e.video.duration) > 0.5)
        || (!e.montage && parts.some((x) => { const pv = sceneById.get(x.scene)?.video; return !!pv && Date.parse(pv.mtime) > filmMs; })));
      if (stale) { v.parts = []; v.partsStale = true; v.partScenes = parts.map((x) => ({ scene: x.scene, title: x.title })); }
      // решение и финальный рендер есть только у черновика фильма эпизода (план series/<эп>/render/film.json)
      if (m && /-film$/i.test(e.id)) { const rv = filmReview(m[1]); if (rv) { v.review = siteReview(rv); v.final = finalFor(m[1], rv); } v.scenes = siteScenes(m[1], sceneById); }
      if (m && !/-film/i.test(e.id) && hasFilmPlan(m[1])) {
        for (const x of parts) oldScenes.add(x.scene);
        pieces.push({ ...v, kind: 'piece', group: 'Старые версии', old: true, title: `${e.title}: ранняя проба из отдельных сцен`, shots: [] });
        continue;
      }
      films.push(v);
    }
    const scenes = [];
    for (const s of st.scenes) {
      const url = videoUrl(s.video);
      if (!url) continue;
      const film = films.find((f) => f.id === s.id.split('/')[0]) || films.find((f) => f.mine.has(s.id));
      scenes.push({
        id: s.id, title: s.title, kind: 'scene', group: oldScenes.has(s.id) ? 'Старые версии' : film ? film.group : s.id.includes('/') ? s.id.split('/')[0] : 'Сцены', ...(oldScenes.has(s.id) ? { old: true } : {}), url, name: s.video.name, duration: s.video.duration ?? s.duration ?? null, updated: s.video.mtime,
        ...(isPending(s.video) ? { pending: true } : {}),
        ...pick(s, ['width', 'height']),
        shots: s.shots.map((x) => ({ n: x.n, start: x.start, dur: x.dur })),
        mine: new Set([s.id]),
      });
    }
    let steps = [];
    try { steps = (await productionState('episode1', { events: recent, running: runningList() })).steps.map((x) => ({ key: x.key, title: x.title, status: x.status, summary: scrub(x.summary || '') })); }
    catch (e) { log(`сайт проверки: шаги эпизода не прочитаны: ${e.message}`); }
    // выпуски для первого экрана (lib/releases.mjs): сцены фильмов с их роликами, по порядку сюжета
    let releases = [];
    try {
      const all = [...films, ...scenes, ...pieces];
      const urlOf = (id) => all.find((v) => v.id === id && !v.pending)?.url || null;
      const byFilm = {};
      for (const v of all) if (Array.isArray(v.scenes) && !v.montage && !v.old) byFilm[String(v.id).replace(/-film$/, '')] ||= v.scenes;
      releases = Releases.releasesBody({ films: byFilm, videoUrl: urlOf });
    } catch (e) { log(`выпуски: ${e.message}`); }
    return { videos: [...films.sort(newest), ...scenes.sort(newest), ...pieces], steps, releases };
  })();
  siteCache = { at: now, p };
  p.catch(() => { if (siteCache && siteCache.p === p) siteCache = null; });
  return p;
}

function siteWorkers() {
  const agents = loadAgents();
  return lanesBody().lanes.map((l) => {
    const cur = l.current && !l.current.ended ? l.current : null;
    const dl = l.deadline;
    const w = {
      name: l.name, role: l.role || '', state: l.state, stateText: l.stateText,
      doing: scrub(cur ? (cur.message || cur.label || [cur.stage, cur.scene].filter(Boolean).join(' ')) : dl && !dl.done ? dl.task || '' : '') || '',
      progress: cur && cur.progress != null ? cur.progress : null,
      updated: l.last || cur?.updated || null,
    };
    if (dl) w.deadline = { task: scrub(dl.task || ''), left: dl.left, deadline: dl.deadline, state: dl.state };
    const a = agents[l.name];
    if (a && typeof a === 'object') w.agent = pick(a, ['tool', 'app', 'model', 'account', 'plan', 'os', 'host', 'profile', 'updated']);
    return w;
  });
}

async function siteBody(me) {
  const { videos, steps, releases } = await siteHeavy();
  const counts = (pred) => { const c = N.countNotes(notes.filter(pred)); return { open: c.open || 0, in_progress: c.in_progress || 0, fixed: c.fixed || 0, verified: c.verified || 0, total: c.total }; };
  const q = queueState({ clean: false });
  const forOwner = me.role === 'owner';
  // менеджеру: без названий моделей, сервисов и подписок; о работнике сказано только «ИИ-агент»
  // И без техники (менеджер 25.11.2026: «начинает генерить моментально… дублируется действие»: он читал в блоке «кто
  // работает» сырые строки агентов «ставлю part3: изменены планы 2, 3…», «== render part3», билеты замеров в очереди).
  // Менеджеру показаны только те, кто делает фильмы, одной понятной строкой, и очередь только с их роликами.
  const filmRole = (w) => /^(Аниматор|Монтажёр|Сценарист)/.test(w.role || '');
  const plain = (w) => {
    const d = String(w.doing || '');
    let m;
    if (w.state === 'waiting' || /ждёт видеокарту/i.test(d)) return 'ждёт своей очереди на отрисовку';
    if ((m = /^ставлю ([\w-]+)/i.exec(d))) return `правит сцену ${m[1]}`;
    if ((m = /render\s+([\w-]+)/i.exec(d)) || (m = /перерисовк[а-я]*\s+([\w-]+)/i.exec(d))) return `рисует ${m[1]}`;
    if (/рендер|рису|кадр|черновик/i.test(d)) return 'рисует ролик';
    if ((m = /срок \d+ мин[^:]*:\s*(.+)$/i.exec(d))) return m[1].slice(0, 90);
    return d.replace(/\s*\(движок [^)]*\)/g, '').slice(0, 90);
  };
  const forManager = (body) => {
    const names = new Set(body.workers.filter(filmRole).map((w) => w.name));
    const ticket = (t) => ({ ...t, label: String(t.label || '').replace(/\s*\(движок [^)]*\)/g, '') });
    return {
      ...body,
      workers: body.workers.filter(filmRole).map(({ deadline: _d, ...w }) => ({ ...w, doing: plain(w), agent: { tool: 'ИИ-агент' } })),
      queue: { running: body.queue.running.filter((t) => names.has(t.session)).map(ticket), waiting: body.queue.waiting.filter((t) => names.has(t.session)).map(ticket) },
    };
  };
  const shape = (body) => (forOwner ? body : forManager({ ...hideModels(body), me: body.me, workers: hideModels(body.workers) }));
  return shape({
    me: { name: me.name, role: me.role, ...(me.local ? { local: true } : {}) }, now: new Date().toISOString(),
    videos: videos.map(({ mine, ...v }) => ({ ...v, notes: counts((n) => mine.has(n.scene)) })),
    notes: notes.map(siteNote),
    workers: siteWorkers(),
    queue: {
      running: q.running.map((t) => ({ label: scrub(t.label || ''), session: t.session || NO_SESSION, started: t.started || null })),
      waiting: q.waiting.map((t) => ({ label: scrub(t.label || ''), session: t.session || NO_SESSION, position: t.position })),
    },
    steps,
    releases: releases || [],
    // «Ждёт тебя» (просьба владельца 26.11.2026): черновик целиком, монтаж и (владельцу) его собственные дела
    waiting: Releases.waitingFor(releases || [], { owner: me.role === 'owner' }),
  });
}

// ------------------------------------------------------------------ ворота: порт сайта проверки, за HTTPS-туннелем
// Любой Host, любой адрес клиента: это интернет. Без входа открыты только страница входа и её файлы. Со входом: страница,
// /api/site, видео и картинки серии, кадры заметок, новая заметка, ответ на заметку и решение по черновику фильма
// («всё готово: финальный рендер» или «нужны правки»). Всё остальное: 404.
/** ворота сдачи анимации: фильм целиком (у каждой сцены проверенный лист) или одна сцена FILM/SCENE */
let segCache = null;
const cacheRuns = new Map();   // фильм -> pid подсчёта «сколько в кэше» (он ждёт своей очереди)
const pidAlive = (pid) => { try { process.kill(pid, 0); return true; } catch { return false; } };
let sheetsCache = null;
// Лист кадров снимается сам (цель ночи 26.11.2026: у аниматора ни одного ручного шага сверх постановки): раз в минуту
// сцена, у которой ролик новее листа (или листа нет) и ролик не меняется уже 90 с, отдаётся sheet.mjs make; у фильма
// таких сцен три и больше (перерисован черновик): sheet.mjs make --film, он сам встаёт в очередь. Один запуск за раз;
// сцена, чей лист не снялся дважды с одного и того же ролика, больше сама не пробуется (снимет make руками).
let sheetRun = null;
const sheetFails = new Map();   // ключ сцены + источник -> сколько раз не снялся
function autoSheets() {
  if (sheetRun && pidAlive(sheetRun.pid)) return;
  if (sheetRun) {
    for (const k of sheetRun.keys) {
      try {
        const sc = Sheets.sceneOf(k.key), st = sc ? Sheets.sceneState(sc) : null, fk = `${k.key}|${k.src}${k.ai ? '|ai' : ''}`;
        if (st && (k.ai ? !st.ai : st.state === 'nosheet') && Sheets.sourceOf(sc) === k.src) sheetFails.set(fk, (sheetFails.get(fk) || 0) + 1);
      } catch { /* */ }
    }
    sheetRun = null;
  }
  let pick = null;
  try {
    for (const film of Sheets.sheetFilms()) {
      const planFilm = fs.existsSync(path.join(SERIES, film, 'render', 'film.json'));
      const list = Sheets.filmScenes(film);
      // черновик фильма с планом устарел (план ушёл вперёд, черновик перерисовывается): листы с собранного черновика
      // пропали бы зря; с готовых кусков по нынешнему плану (sc.pieces) снимаются сразу
      if (planFilm && !list.some((x) => x.pieces) && !filmReview(film)?.draftFresh) continue;
      const due = [];
      for (const sc of list) {
        if (!sc.video) continue;
        // часть, чей план новее ролика, сейчас перерисуют: лист снимется с нового ролика
        const pl = planFilm ? null : statSafe(path.join(SERIES, film, 'scenes', sc.id, 'plan.json')), vv = statSafe(sc.video);
        if (pl && vv && pl.mtimeMs > vv.mtimeMs + 2000) continue;
        const st = Sheets.sceneState(sc);
        if (st.state !== 'nosheet') continue;
        const v = statSafe(sc.video);
        if (!v || Date.now() - v.mtimeMs < 90000) continue;
        const src = Sheets.sourceOf(sc);
        if ((sheetFails.get(`${sc.key}|${src}`) || 0) >= 2) continue;
        due.push({ key: sc.key, src });
      }
      // лист есть, аниматор его ещё не проверил, а модель его не смотрела (лист снят до проверки моделью): переснять
      // с кадрами для модели и проверить (lib/oaicheck.mjs), пока аниматор не взялся за проверку
      for (const sc of list) {
        if (!sc.video || due.some((x) => x.key === sc.key)) continue;
        let st; try { st = Sheets.sceneState(sc); } catch { continue; }
        // OpenAI отказал совсем (кредиты): модель не зовём, пока не пройдёт отметка
        // проверка моделью выключена флагом (решение владельца 26.11.2026, oaicheck.mjs openaiEnabled): модель не зовём совсем
        if (st.state !== 'unchecked' || st.ai || !OAI.openaiEnabled() || OAI.openaiDown()) continue;
        const src = Sheets.sourceOf(sc);
        if ((sheetFails.get(`${sc.key}|${src}|ai`) || 0) >= 2) continue;
        due.push({ key: sc.key, src, ai: true });
      }
      if (due.length) { pick = { film, due }; break; }
    }
  } catch (e) { log(`листы кадров: ${e.message}`); return; }
  if (!pick) return;
  // до 12 сцен одним запуском (лист ~2 с и проверка моделью ~15 с на сцену; через очередь видеокарты они не идут)
  const keys = pick.due.slice(0, 12);
  const args = [path.join(STUDIO, 'bin', 'sheet.mjs'), 'make', '--scenes', keys.map((x) => x.key).join(','), ...(keys.some((x) => x.ai) ? ['--force'] : []), '--session', 'Студия: листы кадров'];
  try {
    const child = spawn(process.execPath, args, { cwd: PROJECT, detached: true, windowsHide: true, stdio: 'ignore' });
    child.on('error', () => { sheetRun = null; });
    child.unref();
    sheetRun = { pid: child.pid, keys };
    log(`листы кадров: снимаю ${keys.map((x) => x.key).join(', ')}${keys.some((x) => x.ai) ? ' (и проверка моделью)' : ''}`);
  } catch (e) { log(`листы кадров: не запустилось: ${e.message}`); }
}
every(autoSheets, 60000);

// Фильм из частей собирается сам (цель ночи 26.11.2026: сборка после перерисовки была ручным шагом аниматора и
// отставала: после неё перерисовали x11, x07, x09): ролик какой-нибудь части новее фильма и все ролики частей не
// меняются уже 2 минуты — join.mjs склеивает без перекодирования (секунды) в новый файл с версией в имени и пишет карту
// сборки (она же указатель на нынешний ролик). Не чаще раза в 5 минут.
// Координатор 26.11.2026: сборка пляжа с 19:58 падала каждые 5 минут на EPERM (прежний ролик держал открытым этот же
// сервер, отдавая смотрящим), а журнал писал только «собираю сам». Теперь итог сборки пишется в журнал; упавшая сборка
// с теми же частями не повторяется чаще раза в 30 минут; падение видно у фильма в «Ждёт тебя» и передано хозяину фильма.
let joinRun = null, joinAt = 0;
function autoJoin() {
  let films = [];
  try { films = fs.readdirSync(SERIES).filter((f) => fs.existsSync(path.join(SERIES, f, 'scenes', 'film-list.txt')) && !fs.existsSync(path.join(SERIES, f, 'render', 'film.json'))); } catch { return; }
  cleanOldFilms(films);
  if (joinRun && pidAlive(joinRun)) return;
  joinRun = null;
  if (Date.now() - joinAt < 5 * 60000) return;
  for (const film of films) {
    let d; try { d = Join.joinDue(film); } catch { continue; }
    if (!d?.due || Date.now() - d.newest < 120000) continue;
    const last = Join.joinState(film);
    if (last && !last.ok && Math.floor(last.newest) === Math.floor(d.newest) && Date.now() - Date.parse(last.at) < 30 * 60000) continue;
    try {
      const child = spawn(process.execPath, [path.join(STUDIO, 'bin', 'join.mjs'), '--film', film], { cwd: PROJECT, detached: true, windowsHide: true, stdio: 'ignore' });
      child.on('error', () => { joinRun = null; });
      child.on('exit', (code) => {
        const st = Join.joinState(film);
        if (code === 0 && st?.ok) log(`сборка фильма ${film}: собран film/${st.video} за ${st.sec} с`);
        else if (code !== 0) log(`сборка фильма ${film}: не вышла: ${st && !st.ok ? st.error : `код ${code}`}${st?.session ? ` (передано ${st.session})` : ''}`);
      });
      child.unref();
      joinRun = child.pid; joinAt = Date.now();
      log(`сборка фильма ${film}: часть новее фильма, собираю сам`);
    } catch (e) { log(`сборка фильма ${film}: не запустилась: ${e.message}`); }
    return;
  }
}
every(autoJoin, 60000);

// Прежние версии ролика фильма (каждая сборка — новый файл, lib/join.mjs) убираются, когда их никто не смотрит: новая
// версия есть 30 минут, поток этого ролика не открыт и его не спрашивали 30 минут. Первые 30 минут после запуска
// сервера не убирается ничего: смотрящих прежним процессом этот не видит. Файл держит другой процесс (ffmpeg,
// антивирус): Windows не даст удалить, повтор через минуту.
const OLD_FILM_MS = 30 * 60000, oldFilmSaid = new Set();
function cleanOldFilms(films) {
  if (Date.now() - BOOT_AT < OLD_FILM_MS) return;
  for (const film of films) {
    let olds = []; try { olds = Join.oldVersions(film); } catch { continue; }
    for (const x of olds) {
      const u = VIDEO_USE.get(useKey(x.file));
      if (Date.now() - x.since < OLD_FILM_MS || (u && (u.open > 0 || Date.now() - u.last < OLD_FILM_MS))) continue;
      try { fs.unlinkSync(x.file); log(`сборка фильма ${film}: прежний ролик ${x.name} убран (нынешний ${x.current}, прежний не смотрят 30 мин)`); }
      catch (e) { if (!oldFilmSaid.has(x.file)) { oldFilmSaid.add(x.file); log(`сборка фильма ${film}: прежний ролик ${x.name} пока не убрать (${e.code || e.message}): держит другой процесс, повторю`); } }
    }
  }
}

// Студия сама перерисовывает устаревшие части (координатор 26.11.2026; lib/rerender.mjs): обычными задачами рендера сразу
// после 10 минут тишины плана (сначала было «только при пустой очереди», и перерисовка голодала: очередь не пустела).
// Каждая устаревшая часть своей задачей, не больше 8 ждущих разом; часть, у которой уже есть задача в очереди (своя
// или сессии), не ставится; правило старшинства и «короткие раньше» в очереди их продвигают. После рендера лист,
// проверка моделью и сборка идут сами.
const rerenderRuns = new Map();   // фильм/часть -> pid процесса rerender.mjs run (или render-film.py для фильма)
function autoRerender() {
  for (const [k, pid] of rerenderRuns) if (!pidAlive(pid)) rerenderRuns.delete(k);
  let q;
  try { q = queueState({ clean: false }); } catch { return; }
  const tickets = [...q.running, ...q.waiting];
  let list = [];
  try { list = Rerender.staleParts(Date.now(), new Set(tickets.map((t) => t.scene))).filter((x) => !x.why && !rerenderRuns.has(x.key)); } catch { return; }
  for (const x of list) {
    if (rerenderRuns.size >= 8) break;
    try {
      const child = spawn(process.execPath, [path.join(STUDIO, 'bin', 'rerender.mjs'), 'run', '--scene', x.key], { cwd: PROJECT, detached: true, windowsHide: true, stdio: 'ignore' });
      child.on('error', () => rerenderRuns.delete(x.key));
      child.unref();
      rerenderRuns.set(x.key, child.pid);
      log(`перерисовка сама: ${x.key} (${x.reason}, тишина плана ${x.quietMin} мин): задача в очереди`);
    } catch (e) { log(`перерисовка сама: ${x.key} не запустилась: ${e.message}`); }
  }
  // эпизод с планом: перерисовка черновика (render-film.py сам пропускает неизменные куски), обычными задачами
  for (const film of Sheets.sheetFilms()) {
    if (rerenderRuns.has(film) || !fs.existsSync(path.join(SERIES, film, 'render', 'film.json'))) continue;
    let stale = 0;
    try { stale = Sheets.filmScenes(film).filter((x) => /изменена после черновика|ещё нет в нарисованном черновике/.test(x.waiting || '')).length; } catch { continue; }
    const due = Rerender.planFilmDue(film, { tickets, staleScenes: stale });
    if (!due || due.why) continue;
    const tool = path.join(SERIES, 'tools', 'render-film.py');
    if (!fs.existsSync(tool)) continue;
    try {
      const child = spawn('python', [tool], { cwd: PROJECT, detached: true, windowsHide: true, stdio: 'ignore', env: { ...process.env, PYTHONIOENCODING: 'utf-8' } });
      child.on('error', () => rerenderRuns.delete(film));
      child.unref();
      rerenderRuns.set(film, child.pid);
      Rerender.logRun({ at: new Date().toISOString(), key: film, film: true, stale });
      log(`перерисовка сама: черновик ${film} (сцен изменено после черновика: ${stale}, план тих 10 мин)`);
      appendEventLine(normalizeEvent({ stage: 'draft', scene: film, status: 'start', message: `${film}: студия сама перерисовывает черновик (сцен изменено после черновика: ${stale}); неизменные куски пропускаются`, source: 'agent', session: 'Студия: перерисовка' }));
      pumpEvents();
    } catch (e) { log(`перерисовка сама: черновик ${film} не запустился: ${e.message}`); }
  }
}
every(autoRerender, 60000);
// ключи частей, у которых ролик старше библиотеки (lib/rerender.mjs checkLibOne): по одной части за раз, в фоне
let libChecking = false;
every(async () => {
  if (libChecking) return;
  libChecking = true;
  try { const r = await Rerender.checkLibOne(); if (r && !r.error) log(`библиотека новее ролика ${r.key}: ${r.todo ? `по ключам рисовать ${r.todo} планов — перерисуется` : 'по ключам всё в кэше — ролик годен'}`); }
  catch (e) { log(`ключи частей: ${e.message}`); } finally { libChecking = false; }
}, 20000);

// Раскадровка сама после правки плана (координатор 26.11.2026: лист раскадровки не позже 2 минут после правки плана,
// аниматор правит план до полного рендера; lib/board.mjs): часть фильма из частей с планом новее ролика или сцена
// фильма с планом, изменённая после черновика, план 60 с не менялся, раскадровки по нынешнему плану нет. Сначала
// самая свежая правка; одна за раз; не вышла дважды по одному и тому же плану — сама больше не пробует.
let boardRun = null;
const boardFails = new Map();
function autoBoard() {
  if (boardRun && pidAlive(boardRun.pid)) return;
  // (проверка моделью выключена: раскадровка без отчёта модели — удача, а не провал)
  if (boardRun) { try { const bs = Board.boardState(boardRun.key); if (bs.state !== 'fresh' || (OAI.openaiEnabled() && !bs.ai)) boardFails.set(`${boardRun.key}|${boardRun.sig}`, (boardFails.get(`${boardRun.key}|${boardRun.sig}`) || 0) + 1); } catch { /* */ } boardRun = null; }
  const now = Date.now(), cand = [];
  try {
    for (const x of Rerender.staleParts(now)) {
      if (x.reason !== 'план новее ролика') continue;
      const ms = statSafe(x.plan)?.mtimeMs || 0;
      if (now - ms < 60000 || now - ms > 6 * 3600000) continue;
      cand.push({ key: x.key, at: ms });
    }
    for (const film of Sheets.sheetFilms()) {
      const fp = path.join(SERIES, film, 'render', 'film.json'), st = statSafe(fp);
      if (!st || now - st.mtimeMs < 60000) continue;
      for (const sc of Sheets.filmScenes(film)) if (/изменена после черновика/.test(sc.waiting || '')) cand.push({ key: sc.key, at: st.mtimeMs });
    }
  } catch (e) { log(`раскадровка: ${e.message}`); return; }
  cand.sort((a, b) => b.at - a.at);
  for (const c of cand) {
    let st; try { st = Board.boardState(c.key); } catch { continue; }
    // свежая раскадровка без отчёта модели (шаг модели оборвался): только модель
    const onlyAi = st.state === 'fresh' && !st.ai;
    if (onlyAi && (!OAI.openaiEnabled() || OAI.openaiDown())) continue;
    if (st.state === 'fresh' && !onlyAi) continue;
    let sig = null; try { sig = Board.boardTarget(c.key)?.sig; } catch { /* */ }
    if (!sig || (boardFails.get(`${c.key}|${sig}`) || 0) >= 2) continue;
    try {
      const child = spawn(process.execPath, [path.join(STUDIO, 'bin', 'board.mjs'), onlyAi ? 'ai' : 'make', '--scene', c.key, '--session', 'Студия: раскадровка'], { cwd: PROJECT, detached: true, windowsHide: true, stdio: 'ignore' });
      child.on('error', () => { boardRun = null; });
      child.unref();
      boardRun = { pid: child.pid, key: c.key, sig };
      log(`раскадровка сама: ${c.key} (план правили ${Math.round((now - c.at) / 60000)} мин назад)`);
    } catch (e) { log(`раскадровка: не запустилась: ${e.message}`); }
    return;
  }
}
every(autoBoard, 30000);

// Подгонка сцены по дублям (lib/scenefit.mjs, список инженера, п. 11): отложенная (сцена была удержана сессией)
// повторяется сама, когда удержания нет, по одной. И одобрение фильма из одобренных сцен: все сцены одобрены, а сборка
// тогда была несвежей (сцены подогнаны по дублям после черновика) — фильм одобряется сам, как только черновик свежий,
// тем же путём, что при последнем решении по сцене (sceneDecision), без запуска финала.
let fitRun = null;
const filmAutoNo = new Map(), filmAutoMemo = new Map();
function autoSceneFit() {
  if (!(fitRun && pidAlive(fitRun))) {
    fitRun = null;
    let p = null; try { p = SceneFit.duePending(); } catch { /* */ }
    if (p) {
      try {
        const child = spawn(process.execPath, [path.join(STUDIO, 'bin', 'scenefit.mjs'), '--ep', p.ep, '--scene', p.scene], { cwd: PROJECT, detached: true, windowsHide: true, stdio: 'ignore' });
        child.on('error', () => { fitRun = null; });
        child.unref();
        fitRun = child.pid;
        log(`подгонка сцены сама: ${p.key} (была отложена: ${p.why})`);
      } catch (e) { log(`подгонка сцены ${p.key} не запустилась: ${e.message}`); }
    }
  }
  for (const film of Sheets.sheetFilms()) {
    let key = film;
    try {
      // дёшево сначала: решений по сценам нет или их меньше, чем сцен в плане фильма, — сверять нечего
      const recs = Object.values(loadReview()[film]?.scenes || {}).filter((x) => x.status === 'approved').sort((x, y) => Date.parse(y.time) - Date.parse(x.time));
      if (!recs.length) continue;
      const fp = path.join(SERIES, film, 'render', 'film.json');
      const total = fs.existsSync(fp) ? (readJson(fp, null)?._scenes?.length || 0) : 0;
      if (total && recs.length < total) continue;
      // сверка уже отказала по тем же решениям, плану и сборке: не повторять её каждую минуту (раз в 10 минут всё же)
      const memo = [Math.floor(Date.now() / 600000), statSafe(path.join(DATA, 'review.json'))?.mtimeMs, statSafe(fp)?.mtimeMs, statSafe(path.join(SERIES, film, 'render', 'film-draft.src'))?.mtimeMs, statSafe(Join.filmVideo(film))?.mtimeMs].join('|');
      if (filmAutoMemo.get(film) === memo) continue;
      filmAutoMemo.set(film, memo);
      const sr = sceneReviews(film);
      if (!sr.total || sr.approved !== sr.total) continue;
      const fr = filmReview(film);
      if (!fr || fr.approved || !fr.draftFresh) continue;
      key = `${film}|${fr.print}`;
      if (filmAutoNo.has(key)) continue;
      const by = recs[0]?.by || 'owner';
      reviewDecision(film, 'approve', { by, note: 'все сцены одобрены по одной; фильм одобрен, когда сборка стала свежей', start: false });
      log(`${film}: все сцены одобрены, сборка свежая: фильм одобрен сам (${byRu(by)})`);
    } catch (e) { filmAutoNo.set(key, Date.now()); log(`одобрение фильма из сцен ${film}: ${e.message}`); }
  }
}
every(autoSceneFit, 60000);

// Работа не встаёт (lib/resume.mjs, список инженера п. 17): включение машины записывается при старте студии; через
// 5 минут после старта прерванные выключением задачи (рендер, куски черновика) поднимаются сами по одной через очередь.
// Два включения за 2 часа: сами не поднимаются, владельцу сигнал (поднять: node studio/bin/gpu.mjs resume).
// И чужая видеопамять: игра держит видеокарту, а задачи ждут — владельцу «закройте игру, ждут N задач».
const SERVER_STARTED = Date.now();
try {
  const bs = Resume.noteBoot();
  log(`включение машины: ${bs.boot ? new Date(bs.boot).toLocaleString('ru-RU') : '?'}${bs.twice ? ` (прошлое ${new Date(bs.prevBoot).toLocaleString('ru-RU')}: два за 2 часа)` : ''}; прерванных выключением задач поднять: ${bs.todo.length}`);
} catch (e) { log(`включение машины не записано: ${e.message}`); }
let resumeTold = null, gameTold = 0;
function autoResume() {
  if (Date.now() - SERVER_STARTED < Resume.WAIT_MS) return;
  let st; try { st = Resume.resumeState(); } catch { return; }
  if (!st.todo.length || st.running) return;
  if (st.twice && !st.allowed) {
    if (resumeTold === st.boot) return;
    resumeTold = st.boot;
    const msg = `Машина включалась дважды за 2 часа (${new Date(st.prevBoot).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })} и ${new Date(st.boot).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}): ${st.todo.length} прерванных задач сами не поднимаются. Проверьте питание и нагрев (25.11 и 26.11 машина выключалась под нагрузкой). Поднять: node studio/bin/gpu.mjs resume`;
    log(msg);
    appendEventLine(normalizeEvent({ stage: 'gpu', status: 'error', session: 'Студия: работа не встаёт', message: msg, source: 'agent' }));
    pumpEvents();
    return;
  }
  try {
    const r = Resume.resumeOne(st.todo[0]);
    const msg = `задача, прерванная выключением, поднята через очередь: ${r.label} («${st.todo[0].session}»)${st.todo.length > 1 ? `; ещё ждут ${st.todo.length - 1}` : ''}`;
    log(msg);
    appendEventLine(normalizeEvent({ stage: 'gpu', status: 'progress', session: 'Студия: работа не встаёт', message: msg, source: 'agent' }));
    pumpEvents();
  } catch (e) { log(`прерванная задача не поднялась: ${e.message}`); }
}
function gameHoldsGpu() {
  let q; try { q = queueState({ clean: false }); } catch { return; }
  const game = (lastSample?.jobs || []).filter((j) => j.kind === 'game' && (Number(j.vram) || 0) > 5e8).sort((a, b) => b.vram - a.vram)[0];
  if (!game || !q.waiting.length || Date.now() - gameTold < 30 * 60000) return;
  gameTold = Date.now();
  const msg = `Видеокарту занимает ${game.title} (${(game.vram / 1024 ** 3).toFixed(1)} ГБ видеопамяти): ждут ${q.waiting.length} задач очереди${q.running.length ? `, идут ${q.running.length}` : ''}. Закройте игру, и они пойдут быстрее.`;
  log(msg);
  appendEventLine(normalizeEvent({ stage: 'gpu', status: 'error', session: 'Студия: работа не встаёт', message: msg, source: 'agent' }));
  pumpEvents();
}
every(() => { autoResume(); gameHoldsGpu(); }, 60000);

// Финал эпизода по кускам (lib/finalpieces.mjs, список инженера п. 12, слово координатора 26.11.2026): кусок, все сцены
// которого одобрены (и «с правками», и подогнанные) и у всех реплик которого есть дубли, рисуется финалом сам:
// render-film.py --quality final --only K обычной задачей очереди, по одному куску за раз (ворота куска проверяет сам
// render-film.py). Финал фильма целиком — прежним путём, с воротами всего фильма; руками финал не запускается.
let finalPieceRun = null;
const finalPieceMemo = new Map();
function autoFinalPieces() {
  for (const ep of Sheets.sheetFilms()) {
    const fp = path.join(SERIES, ep, 'render', 'film.json');
    if (!fs.existsSync(fp) || !fs.existsSync(path.join(SERIES, 'tools', 'render-film.py'))) continue;
    try { const s = FinalPieces.settle(ep, pidAlive); if (s) log(`финал куска ${s.k} ${ep}: ${s.ok ? 'нарисован' : 'не вышел'} (запущен до перезапуска студии)`); } catch { /* */ }
    if (finalPieceRun && pidAlive(finalPieceRun.pid)) return;
    // дёшево сначала: одобренных сцен нет — сверять нечего; то же состояние решений и плана — та же сверка
    const recs = Object.values(loadReview()[ep]?.scenes || {});
    if (!recs.some((r) => r.status === 'approved')) continue;
    const memo = [Math.floor(Date.now() / 600000), statSafe(path.join(DATA, 'review.json'))?.mtimeMs, statSafe(fp)?.mtimeMs, statSafe(FinalPieces.STATE)?.mtimeMs].join('|');
    if (finalPieceMemo.get(ep) === memo) continue;
    let q; try { q = queueState({ clean: false }); } catch { return; }
    // финал этого фильма уже в очереди или его рисует сессия: ждать
    if ([...q.running, ...q.waiting].some((t) => t.stage === 'final' && (t.scene === ep || String(t.scene || '').startsWith(`${ep}/`))) || finalByHand(ep)) continue;
    let p = null;
    try { p = FinalPieces.nextPiece(ep); } catch (e) { log(`финал по кускам ${ep}: ${e.message}`); }
    if (!p) { finalPieceMemo.set(ep, memo); continue; }
    try {
      // вывод render-film.py в журнал куска: причина отказа ворот (стандарт, дубли) идёт в событие
      const runLog = path.join(SERIES, ep, 'render', 'pieces', `piece-${String(p.k).padStart(2, '0')}.final-run.log`);
      fs.mkdirSync(path.dirname(runLog), { recursive: true });
      const fd = fs.openSync(runLog, 'w');
      const child = spawn('python', [path.join(SERIES, 'tools', 'render-film.py'), '--quality', 'final', '--only', String(p.k)], { cwd: PROJECT, detached: true, windowsHide: true, stdio: ['ignore', fd, fd], env: { ...process.env, PYTHONIOENCODING: 'utf-8' } });
      fs.closeSync(fd);
      child.on('error', (e) => { FinalPieces.finish(ep, p.k, false); log(`финал куска ${p.k} ${ep} не запустился: ${e.message}`); });
      child.on('exit', (code) => {
        FinalPieces.finish(ep, p.k, code === 0);
        let tail = '';
        try { const t = fs.readFileSync(runLog, 'utf8').split(/\r?\n/).filter(Boolean); tail = (t.find((l) => /финал куска не начат|ОШИБКА|не начат/.test(l)) || t.at(-1) || '').replace(/^\d\d:\d\d:\d\d\s+/, '').slice(0, 400); } catch { /* журнала нет */ }
        const msg = `${ep}: финал куска ${p.k} (сцены ${p.scenes.join(', ')}) ${code === 0 ? 'нарисован' : code === 6 ? `не начат: ${tail || 'ворота куска не пустили'}` : `не вышел (код ${code})${tail ? `: ${tail}` : ''}`}`;
        log(msg);
        appendEventLine(normalizeEvent({ stage: 'final', scene: ep, status: code === 0 ? 'done' : 'error', message: msg, source: 'agent', session: 'Студия: финал по кускам' }));
        pumpEvents();
      });
      child.unref();
      finalPieceRun = { ep, k: p.k, pid: child.pid };
      FinalPieces.markStarted(ep, p, child.pid);
      const msg = `${ep}: финал куска ${p.k} (сцены ${p.scenes.join(', ')}) поставлен сам: все сцены куска одобрены, у реплик есть дубли`;
      log(msg);
      appendEventLine(normalizeEvent({ stage: 'final', scene: ep, status: 'start', message: msg, source: 'agent', session: 'Студия: финал по кускам' }));
      pumpEvents();
    } catch (e) { log(`финал куска ${p.k} ${ep} не запустился: ${e.message}`); }
    return;
  }
}
every(autoFinalPieces, 60000);

// Ворота монтажа открылись (lib/montagegate.mjs, список инженера п. 23): финал анимации фильма принят — событие в ленте;
// монтажёру строка в его командах (deadline.mjs check, gpu.mjs run), сессия сама не запускается. Сверка не чаще раза в
// 5 минут, если решения не менялись.
let gateMemo = '';
every(() => {
  const memo = `${Math.floor(Date.now() / 300000)}|${statSafe(path.join(DATA, 'review.json'))?.mtimeMs}`;
  if (memo === gateMemo) return;
  gateMemo = memo;
  try {
    for (const g of MontageGate.checkGates(Sheets.sheetFilms())) {
      const msg = `ворота монтажа открыты: ${g.ep} — ${g.why}. Монтажёру сказано в его командах (deadline.mjs check, gpu.mjs); сессия сама не запускается. Главы по карте монтажа: node studio/bin/chapters.mjs --film ${g.ep}`;
      log(msg);
      // (этап review, не montage: событие montage done конвейер (lib/pipeline.mjs) считает сдачей фильма аниматором в монтаж)
      appendEventLine(normalizeEvent({ stage: 'review', scene: g.ep, status: 'done', message: msg, source: 'agent', session: 'Студия: ворота монтажа' }));
      pumpEvents();
    }
  } catch (e) { log(`ворота монтажа: ${e.message}`); }
}, 60000);

// Регулятор мест очереди видеокарты (координатор 26.11.2026: при одной задаче машина простаивала на ~70%: видеокарта
// 0-8% и 55 Вт, процессор 25-31%). Два места, пока весь процессор занят не больше чем на 70% (задачи очереди и так идут на половине потоков,
// machine.json cpu.share), видеокарта берёт не больше
// 120 Вт и греется не больше 75°C; перешло за предел — сразу одно место (идущие задачи доигрывают), обратно на два —
// после трёх спокойных замеров подряд. Модели по-прежнему только при пустой очереди (machine.json). Выключение
// регулятора: STUDIO_GPU_GOVERNOR=0 (места тогда как в config.json).
// Третье место (слово координатора 26.11.2026, 14:00: эп.1 правят пять рук, их задачи ждали за сверкой движка, а
// машина простаивала: видеокарта 0-12%, 16-48 Вт, процессор 30-36%): до трёх мест; за пределом регулятор снимает по
// одному месту за замер (3 -> 2 -> 1), спокойно три замера подряд — добавляет по одному. STUDIO_GPU_MAX_SLOTS меняет
// верх (1-4). Замок тяжёлой задачи движка (heavySlot) следует за числом мест: gpu.mjs передаёт его задаче.
const GOV = { maxCpu: 0.7, maxW: 120, maxC: 75, calm: 3, every: 20000, max: Math.max(1, Math.min(4, Number(process.env.STUDIO_GPU_MAX_SLOTS) || 3)) };
let govPrev = null, govCalm = 0, govLast = null;
const cpuTimes = () => os.cpus().reduce((a, c) => { a.idle += c.times.idle; a.total += c.times.user + c.times.nice + c.times.sys + c.times.idle + c.times.irq; return a; }, { idle: 0, total: 0 });
async function governor() {
  if (!live()) return;
  if (process.env.STUDIO_GPU_GOVERNOR === '0') return;
  const now = cpuTimes();
  const cpu = govPrev && now.total > govPrev.total ? 1 - (now.idle - govPrev.idle) / (now.total - govPrev.total) : null;
  govPrev = now;
  if (cpu == null) return;
  const gpu = await new Promise((res) => execFile('nvidia-smi', ['--query-gpu=power.draw,temperature.gpu', '--format=csv,noheader,nounits'], { windowsHide: true, timeout: 10000 }, (e, out) => {
    if (e) return res(null);
    const [w, c] = String(out).trim().split('\n')[0].split(',').map((x) => Number(x));
    res(Number.isFinite(w) && Number.isFinite(c) ? { w, c } : null);
  }));
  // (03.12.2026: молчание nvidia-smi регулятор считал покоем и поднял места до 3 во время ночного рендера, когда
  // видеокарта уже падала. Теперь молчание — «видеокарты нет»; ночью и после сбоев в журнале System потолок 1, lib/gpuhealth.mjs)
  const cap = await slotCeiling(gpu, GOV.max);
  const hot = !gpu || cpu > GOV.maxCpu || (gpu.w > GOV.maxW || gpu.c > GOV.maxC);
  govCalm = hot ? 0 : govCalm + 1;
  let cur;
  try { cur = queueState({ clean: false }).slots; } catch { return; }
  // выше потолка — сразу до потолка; за пределом — на одно место меньше (до одного); спокойно три замера подряд — на одно больше (до потолка)
  const want = cur > cap.max ? cap.max : hot ? Math.max(1, cur - 1) : govCalm >= GOV.calm ? Math.min(cap.max, cur + 1) : null;
  govLast = { at: new Date().toISOString(), cpu: Math.round(cpu * 100), w: gpu?.w ?? null, c: gpu?.c ?? null, want, max: cap.max, cap: cap.why || null };
  if (want == null || cur === want) return;
  if (!hot) govCalm = 0;   // следующее место — снова после трёх спокойных замеров
  writeConfig({ slots: want });
  const why = cap.why && want <= cap.max && cur > want ? cap.why : hot ? `процессор ${Math.round(cpu * 100)}%${gpu ? `, видеокарта ${gpu.w} Вт, ${gpu.c}°C` : ''} — за пределом (70%, 120 Вт, 75°C)` : `спокойно ${GOV.calm} замера подряд: процессор ${Math.round(cpu * 100)}%${gpu ? `, видеокарта ${gpu.w} Вт, ${gpu.c}°C` : ''}`;
  log(`регулятор очереди: мест ${cur} -> ${want} (${why})`);
  sendEvent({ stage: 'machine', status: hot ? 'progress' : 'done', message: `очередь видеокарты: мест ${want} (${why})`, session: 'Студия: регулятор очереди', source: 'agent' }).catch(() => {});
}
setInterval(() => { governor().catch(() => {}); }, GOV.every).unref();

function sheetGate(scene) {
  const key = String(scene);
  if (!key.includes('/')) return Sheets.gate(key);
  const sc = Sheets.sceneOf(key);
  if (!sc) return { ok: false, why: `нет сцены ${key}` };
  const st = Sheets.sceneState(sc);
  return { ok: st.state === 'checked', why: st.state === 'checked' ? 'лист проверен' : `${key}: ${st.stateRu}` };
}

const gate = G.createGate({ log });
const loginLimiter = G.createLimiter();
const loginTurns = G.createTurns({ delayMs: 2000, max: 60 });        // при подборе кода: одна проверка раз в две секунды
const userRate = G.createRate({ max: 30, windowMs: 10 * 60 * 1000 }); // правки, ответы и решения одного человека
const GATE_NOTE_BODY = 6 * 1024 * 1024, GATE_IMAGE_BYTES = 4 * 1024 * 1024;
const FRAMES_LIMIT = (Number(process.env.STUDIO_FRAMES_LIMIT_MB) || 2048) * 1024 * 1024;   // кадры заметок, data/frames: 2 ГБ

/** сколько места заняли кадры заметок (data/frames): считается не чаще раза в минуту */
let framesSize = { at: 0, bytes: 0 };
function framesBytes() {
  if (Date.now() - framesSize.at < 60000) return framesSize.bytes;
  let bytes = 0;
  const walk = (dir, depth) => {
    let list; try { list = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
    for (const d of list) {
      if (d.isDirectory()) { if (depth > 0) walk(path.join(dir, d.name), depth - 1); }
      else bytes += statSafe(path.join(dir, d.name))?.size || 0;
    }
  };
  walk(FRAMES, 2);
  framesSize = { at: Date.now(), bytes };
  return bytes;
}

/** предел на человека: 30 правок, ответов и решений за 10 минут. true: ответ 429 уже отправлен. */
function gateBusy(res, me) {
  const wait = userRate.take(String(me.name).toLowerCase());
  if (!wait) return false;
  res.setHeader('retry-after', String(wait));
  fail(res, 429, `Слишком много правок за короткое время. Подождите ${Math.max(1, Math.ceil(wait / 60))} мин и попробуйте снова.`);
  return true;
}
const GATE_JSON = new Set(['.json']);
// студия вживую на сайте проверки: та же страница студии, только чтение. Что вошедший может запросить:
// каждый модуль, который грузит ui/app.js: без ready.js (25.11) страница у вошедшего не открывалась вовсе
// (speed.js — вкладка «Скорость», wait.js — «Ждёт тебя»: без них страница у вошедшего не грузит модули)
const GUEST_UI = new Map(['style.css', 'app.js', 'panels.js', 'stage.js', 'util.js', 'ready.js', 'soft.js', 'speed.js', 'wait.js'].map((f) => [`/${f}`, f]));
const GUEST_API = new Set(['/api/state', '/api/events', '/api/feed', '/api/stage/plans', '/api/stage/meta', '/api/stage/frames', '/api/resources', '/api/sessions',
  '/api/deadlines', '/api/models', '/api/downloads', '/api/gpu', '/api/production', '/api/review', '/api/publish', '/api/soft', '/api/pipeline', '/api/tempo', '/api/assets', '/api/releases']);
let studioPage = null;   // { mtime, csp }: страница студии несёт встроенную карту модулей, её отпечаток идёт в защиту страницы
function studioCsp() {
  const file = path.join(UI, 'index.html');
  const st = statSafe(file);
  if (!st) return null;
  if (studioPage?.mtime === st.mtimeMs) return studioPage.csp;
  const html = fs.readFileSync(file, 'utf8');
  const hashes = [...html.matchAll(/<script type="importmap">([\s\S]*?)<\/script>/g)].map((x) => `'sha256-${crypto.createHash('sha256').update(x[1].replace(/\r\n?/g, '\n')).digest('base64')}'`);
  const csp = `default-src 'self'; img-src 'self' data: blob:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; script-src 'self' ${hashes.join(' ')}; worker-src 'self' blob:; frame-ancestors 'none'`;
  studioPage = { mtime: st.mtimeMs, csp };
  return csp;
}
const GATE_PRIVATE = { 'cache-control': 'private, no-cache' };
const REVIEW_ASSET = new Set(['.html', '.js', '.mjs', '.css', '.json', '.png', '.jpg', '.jpeg', '.webp', '.gif', '.svg', '.ico', '.woff2']);
const SCENE_ID = /^[\p{L}\p{N}_-]{1,60}(?:\/[\p{L}\p{N}_-]{1,60})?$/u;
const PNG_HEAD = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const gateError = (status, message) => Object.assign(new Error(message), { status });

async function gateBody(req, limit) {
  if (Number(req.headers['content-length']) > limit) throw gateError(413, 'слишком большой запрос');
  const body = await readBody(req, limit);
  if (!body || typeof body !== 'object' || Array.isArray(body)) throw gateError(400, 'тело запроса: нужен объект JSON');
  return body;
}

/** кадр заметки с сайта: только data:image/jpeg или png, до 4 МБ, и это действительно картинка (путь к файлу не пройдёт) */
function gateImage(v) {
  const m = typeof v === 'string' ? /^data:image\/(jpeg|png);base64,([A-Za-z0-9+/]+={0,2})$/.exec(v) : null;
  if (!m) throw gateError(400, 'image: нужен data:image/jpeg или data:image/png в base64');
  const buf = Buffer.from(m[2], 'base64');
  if (buf.length > GATE_IMAGE_BYTES) throw gateError(413, 'image: кадр больше 4 МБ');
  const isJpeg = buf.length > 3 && buf[0] === 0xff && buf[1] === 0xd8 && buf[2] === 0xff;
  const isPng = buf.length > 8 && buf.subarray(0, 8).equals(PNG_HEAD);
  if (m[1] === 'jpeg' ? !isJpeg : !isPng) throw gateError(400, 'image: это не картинка jpeg или png');
  return v;
}

/** поля заметки менеджера: только названные в списке, автор и имя ставит сервер */
function gateNoteInput(body, me) {
  const text = typeof body.text === 'string' ? body.text.trim() : '';
  if (!text) throw gateError(400, 'нужен текст заметки');
  if (text.length > 4000) throw gateError(400, 'текст заметки: не больше 4000 знаков');
  const out = me.role === 'owner' ? { text, author: 'owner' } : { text, author: 'manager', by: me.name };
  if (body.scene != null && body.scene !== '') {
    if (typeof body.scene !== 'string' || !SCENE_ID.test(body.scene)) throw gateError(400, 'scene: имя ролика или сцены');
    out.scene = body.scene;
  }
  for (const k of ['time', 'shot', 'episodeTime']) {
    if (body[k] == null || body[k] === '') continue;
    const v = typeof body[k] === 'number' || typeof body[k] === 'string' ? Number(body[k]) : NaN;
    if (!Number.isFinite(v) || v < 0 || v > 1e6) throw gateError(400, `${k}: число секунд или номер плана`);
    out[k] = v;
  }
  if (body.image != null && body.image !== '') out.image = gateImage(body.image);
  // какую версию ролика смотрел автор (lib/seen.mjs): id ролика и адрес загруженной версии
  if (body.seen && typeof body.seen === 'object' && typeof body.seen.video === 'string' && typeof body.seen.url === 'string') out.seen = { video: body.seen.video.slice(0, 160), url: body.seen.url.slice(0, 500) };
  return out;
}

/** настоящий путь файла (после ссылок и коротких имён) внутри корня, иначе null */
async function realInside(abs, root) {
  try { const [a, r] = await Promise.all([fsp.realpath(abs), fsp.realpath(root)]); return isInside(a, r) ? a : null; } catch { return null; }
}
function gateParts(rest) {
  let parts;
  try { parts = rest.split('/').map(decodeURIComponent); } catch { return null; }
  return parts.length && parts.every(G.safeSegment) ? parts : null;
}

/** /files/series/<путь>: видео и картинки серии; /files/data/frames/<путь>: кадры заметок. Больше ничего. */
async function gateFiles(req, res, pathname) {
  const rest = pathname.slice('/files/'.length);
  const slash = rest.indexOf('/');
  let parts = slash > 0 ? gateParts(rest.slice(slash + 1)) : null;
  if (!parts) return fail(res, 404, 'нет файла');
  let root, kinds;
  // .json и звук: живая сцена берёт библиотеку мира (картинки и описания) и дубли голоса
  if (rest.slice(0, slash) === 'series') { root = SERIES; kinds = [EXT.video, EXT.image, EXT.audio, GATE_JSON]; }
  else if (rest.slice(0, slash) === 'voice') { root = VOICE_WORK; kinds = [EXT.audio]; }
  else if (rest.slice(0, slash) === 'data' && parts[0] === 'frames' && parts.length > 1) { root = FRAMES; kinds = [EXT.image]; parts = parts.slice(1); }
  else if (rest.slice(0, slash) === 'data' && parts[0] === 'media' && parts.length > 1) { root = MEDIA; kinds = [EXT.image, EXT.video, EXT.audio]; parts = parts.slice(1); }   // кадры и ролики из ленты событий
  else return fail(res, 404, 'нет файла');
  const allowed = (f) => kinds.some((set) => set.has(path.extname(f).toLowerCase()));
  const abs = path.join(root, ...parts);
  if (!isInside(abs, root) || !allowed(abs)) return fail(res, 404, 'нет файла');
  const real = await realInside(abs, root);
  if (!real || !allowed(real)) return fail(res, 404, 'нет файла');
  return sendFile(req, res, real, GATE_PRIVATE);
}

/** /review/<файл>: только файлы страницы из ui/review */
async function gateStatic(req, res, pathname) {
  const parts = gateParts(pathname.slice('/review/'.length));
  if (!parts || !REVIEW_ASSET.has(path.extname(parts.at(-1)).toLowerCase())) return fail(res, 404, 'нет файла');
  const abs = path.join(REVIEW_UI, ...parts);
  if (!isInside(abs, REVIEW_UI)) return fail(res, 404, 'нет файла');
  return sendFile(req, res, abs);
}

async function gateLogin(req, res) {
  const addr = G.clientAddr(req);
  const wait = loginLimiter.blocked(addr);
  if (wait) {
    res.setHeader('retry-after', String(wait));
    return fail(res, 429, `слишком много попыток входа: попробуйте через ${Math.ceil(wait / 60)} мин`);
  }
  const stamp = loginLimiter.hit(addr);   // попытка считается неудачной, пока код не подошёл
  const body = await gateBody(req, 8 * 1024);
  const check = async () => (typeof body.code === 'string' ? gate.verifyCode(body.code) : null);
  let user;
  if (loginLimiter.slow()) {
    // неудач со всех адресов много: идёт подбор. Никому не отказываем (верный код должен войти), а проверяем по одной
    // попытке раз в две секунды. Очередь не бесконечна: когда в ней уже 60 попыток, просим зайти через минуту.
    const turn = loginTurns.run(check);
    if (!turn) {
      res.setHeader('retry-after', '60');
      return fail(res, 429, 'сейчас слишком много попыток входа: попробуйте через минуту');
    }
    user = await turn;
  } else user = await check();
  // пока код проверялся, его могли сменить или человека убрать (access.mjs): login перечитывает файл и тогда не пускает
  const token = user ? gate.login(user) : null;
  if (!token) {
    log(`ворота: неверный код входа, адрес ${addr}`);
    return fail(res, 401, 'код не подошёл');
  }
  loginLimiter.forgive(addr, stamp);
  res.setHeader('set-cookie', G.sessionCookie(req, token));
  log(`ворота: вошёл ${user.name}, адрес ${addr}`);
  return json(res, 200, { ok: true, me: gate.me(user) });
}

const gateServer = http.createServer(async (req, res) => {
  G.secureHeaders(res);
  try {
    if (!String(req.url || '').startsWith('/') || String(req.url).startsWith('//')) return fail(res, 404, 'нет такой страницы');
    const url = new URL(req.url, 'http://gate.invalid');
    const p = url.pathname, m = req.method;
    const read = m === 'GET' || m === 'HEAD';
    // туннель говорит, как пришёл клиент (x-forwarded-proto). По https: браузер запоминает, что сайт только по https.
    // По http: страницу переводим на https, а запрос с телом (код входа, правка) не принимаем и тело не читаем.
    const proto = G.forwardedProto(req);
    if (proto === 'https') res.setHeader('Strict-Transport-Security', G.HSTS);
    else if (proto) {
      const host = G.safeHost(req);
      if (read && host) { res.writeHead(308, { location: `https://${host}${url.pathname}${url.search}`, 'cache-control': 'no-store' }); return res.end(); }
      return fail(res, read ? 400 : 403, 'только по https');
    }
    if (!read) {
      if (m !== 'POST' && m !== 'PATCH') return fail(res, 405, 'метод не поддерживается');
      if (!G.sameOrigin(req)) return fail(res, 403, 'чужая страница');
      if (!G.isJsonType(req)) return fail(res, 415, 'нужен content-type: application/json');
    }
    // ---- без входа: страница входа, её файлы, значок, сам вход
    if (read && p === '/login') return await sendFile(req, res, path.join(REVIEW_UI, 'login.html'));
    if (read && p.startsWith('/review/')) return await gateStatic(req, res, p);
    if (read && p === '/icon.png') return await sendFile(req, res, path.join(STUDIO, 'icon.png'));
    if (read && p === '/favicon.ico') return await sendFile(req, res, path.join(STUDIO, 'icon.ico'));
    if (m === 'POST' && p === '/api/login') return await gateLogin(req, res);
    if (m === 'POST' && p === '/api/logout') {
      gate.logout(req);
      res.setHeader('set-cookie', G.clearCookie(req));
      return json(res, 200, { ok: true });
    }
    // ---- дальше только со входом
    const me = gate.auth(req);
    if (read && p === '/') {
      if (!me) { res.writeHead(302, { location: '/login', 'cache-control': 'no-store' }); return res.end(); }
      return await sendFile(req, res, path.join(REVIEW_UI, 'index.html'));
    }
    if (read && p === '/api/site') return me ? json(res, 200, await siteBody(me)) : fail(res, 401, 'нужен вход');
    if (read && p.startsWith('/files/')) return me ? await gateFiles(req, res, p) : fail(res, 401, 'нужен вход');
    // ---- студия вживую: процессы, лента, живая сцена. Вошедшему, только чтение, пути диска из ответов убраны.
    if (read && (p === '/studio' || p === '/studio/')) {
      if (!me) { res.writeHead(302, { location: '/login', 'cache-control': 'no-store' }); return res.end(); }
      const csp = studioCsp();
      if (csp) res.setHeader('Content-Security-Policy', csp);
      return await sendFile(req, res, path.join(UI, 'index.html'), GATE_PRIVATE);
    }
    if (read && me && GUEST_UI.has(p)) return await sendFile(req, res, path.join(UI, GUEST_UI.get(p)), GATE_PRIVATE);
    if (read && me && p.startsWith('/engine/') && serveEngine(req, res, p)) return;
    if (read && GUEST_API.has(p)) {
      if (!me) return fail(res, 401, 'нужен вход');
      res.guest = me;
      return await handleApi(req, res, url);
    }
    if (m === 'POST' && p === '/api/notes') {
      if (!me) return fail(res, 401, 'нужен вход');
      if (gateBusy(res, me)) return;
      const input = gateNoteInput(await gateBody(req, GATE_NOTE_BODY), me);
      // место под кадры кончилось (2 ГБ в data/frames): правка сохраняется без кадра, время и сцена остаются
      const imageDropped = !!input.image && framesBytes() > FRAMES_LIMIT;
      if (imageDropped) delete input.image;
      const d = await addNote(input);
      if (input.image) framesSize.bytes += Math.floor(input.image.length * 0.75);
      log(`ворота: заметка #${d.id} от ${me.name}${imageDropped ? ' (без кадра: data/frames больше предела)' : ''}`);
      return json(res, 201, { ok: true, note: siteNote(d), ...(imageDropped ? { imageDropped: true } : {}) });
    }
    // «Я закончил правки»: пачка этого человека закрывается сразу и раздаётся исполнителям
    if (m === 'POST' && p === '/api/notes/settle') {
      if (!me) return fail(res, 401, 'нужен вход');
      if (gateBusy(res, me)) return;
      const body = await gateBody(req, 8 * 1024);
      const film = typeof body.film === 'string' && FILM_ID.test(body.film) ? body.film : null;
      const r = await settleNow(me.role === 'owner' ? { author: 'owner' } : { author: 'manager', by: me.name }, film);
      log(`ворота: ${me.name} закончил правки: закрыто ${r.closed.length}, передано ${r.sent.length}`);
      return json(res, 200, { ok: true, closed: r.closed.length, sent: r.sent.length });
    }
    // решение по черновику фильма: менеджер говорит «всё готово» (и финальный рендер 4K начинается сам) или «нужны правки»
    if (m === 'POST' && p === '/api/review') {
      if (!me) return fail(res, 401, 'нужен вход');
      if (gateBusy(res, me)) return;
      const body = await gateBody(req, 8 * 1024);
      const ep = typeof body.ep === 'string' && FILM_ID.test(body.ep) ? body.ep : null;
      if (!ep) return fail(res, 400, 'ep: папка фильма (episode1, ep2-beach)');
      const what = body.what === 'montage' ? 'montage' : 'animation';
      if (!(body.action === 'approve' || body.action === 'changes' || body.action === 'approve_draft' || body.action === 'approve_draft_notes' || (body.action === 'approve_notes' && typeof body.scene === 'string'))) return fail(res, 400, 'action: approve (всё готово) или changes (нужны правки)');
      if (body.action === 'approve_draft' || body.action === 'approve_draft_notes') {
        try { const r = approveDraft(ep, body.action === 'approve_draft_notes', { by: me.role === 'owner' ? 'owner' : `manager:${me.name}`, sinceOpen: Number(body.sinceOpen) }); siteCache = null; log(`ворота: ${me.name}: ${ep}: черновик целиком одобрен (сцен ${r.approved})`); return json(res, 200, { ok: true, ...r }); } catch (e) { return fail(res, e.status || 400, e.message); }
      }
      if (typeof body.scene === 'string' && body.scene) {
        let r;
        try { r = sceneDecision(ep, body.scene.slice(0, 80), body.action, { by: me.role === 'owner' ? 'owner' : `manager:${me.name}`, sinceOpen: Number(body.sinceOpen) }); } catch (e) { return fail(res, e.status || 400, e.message); }
        log(`ворота: ${me.name}: ${ep}, сцена ${body.scene}: ${body.action === 'approve' ? 'одобрена' : 'нужны правки'}`);
        return json(res, 200, { ok: true, scenes: { ...r.scenes, scenes: r.scenes.scenes.map(({ print: _p, ...x }) => x), scene: (({ print: _p, ...x }) => x)(r.scenes.scene) }, review: r.film ? siteReview(r.film.review) : null });
      }
      const r = reviewDecision(ep, body.action, { by: me.role === 'owner' ? 'owner' : `manager:${me.name}`, what });
      log(`ворота: ${me.name}: ${ep}, ${what === 'montage' ? 'монтаж' : 'анимация'}: ${body.action === 'approve' ? 'всё готово' : 'нужны правки'}`);
      return json(res, 200, { ok: true, review: siteReview(r.review), final: r.final });
    }
    const pm = m === 'PATCH' ? /^\/api\/notes\/(\d{1,9})$/.exec(p) : null;
    if (pm) {
      if (!me) return fail(res, 401, 'нужен вход');
      if (gateBusy(res, me)) return;
      // менеджер может вернуть заметку в работу, отметить проверенной или ответить; текст и удаление не для него
      const body = await gateBody(req, 64 * 1024);
      const patch = me.role === 'owner' ? { author: 'owner' } : { author: 'manager', by: me.name };
      if (body.status !== undefined && body.status !== null) {
        if (body.status !== 'open' && body.status !== 'verified') return fail(res, 400, 'status: open (вернуть в работу) или verified (проверено)');
        patch.status = body.status;
      }
      if (body.msg !== undefined && body.msg !== null) {
        if (typeof body.msg !== 'string') return fail(res, 400, 'msg: текст ответа');
        if (body.msg.trim()) patch.msg = body.msg.trim().slice(0, 4000);
      }
      if (patch.status === undefined && !patch.msg) return fail(res, 400, 'нужен status (open или verified) или msg (ответ)');
      return json(res, 200, { ok: true, note: siteNote(changeNote(pm[1], patch)) });
    }
    return fail(res, 404, 'нет такой страницы');
  } catch (e) {
    // текст внутренней ошибки наружу не уходит: в нём бывают пути диска
    if (!e.status) log('ворота: ошибка запроса', req.method, req.url, e.stack || e);
    if (!res.headersSent) fail(res, e.status || 500, e.status ? e.message : 'ошибка сервера');
    else try { res.end(); } catch { /* */ }
  }
});

const server = http.createServer(async (req, res) => {
  try {
    const host = String(req.headers.host || '').toLowerCase();
    if (!ALLOWED_HOSTS.has(host)) return fail(res, 403, 'только для 127.0.0.1');
    const url = new URL(req.url, `http://${host}`);
    if (req.method !== 'GET' && req.method !== 'HEAD') {
      const origin = req.headers.origin;
      if (origin && !ALLOWED_ORIGINS.has(origin)) return fail(res, 403, 'чужая страница');
      const ct = String(req.headers['content-type'] || '');
      if (req.method !== 'DELETE' && !ct.includes('application/json')) return fail(res, 415, 'нужен content-type: application/json');
    }
    if (url.pathname.startsWith('/api/')) return await handleApi(req, res, url);
    if (req.method !== 'GET' && req.method !== 'HEAD') return fail(res, 405, 'только чтение');
    if (url.pathname.startsWith('/engine/') && serveEngine(req, res, url.pathname)) return;
    if (url.pathname.startsWith('/files/')) {
      const rest = url.pathname.slice('/files/'.length);
      const slash = rest.indexOf('/');
      const abs = slash > 0 ? resolveFileUrl(rest.slice(0, slash), rest.slice(slash + 1)) : null;
      if (!abs) return fail(res, 404, 'нет файла');
      return await sendFile(req, res, abs);
    }
    if (url.pathname === '/' || url.pathname === '/index.html') return await sendFile(req, res, path.join(UI, 'index.html'));
    if (url.pathname === '/review' || url.pathname === '/review/') return await sendFile(req, res, path.join(REVIEW_UI, 'index.html'));   // сайт проверки для владельца, без входа
    if (url.pathname === '/favicon.ico' || url.pathname === '/icon.ico') return await sendFile(req, res, path.join(STUDIO, 'icon.ico'));
    if (url.pathname === '/icon.png') return await sendFile(req, res, path.join(STUDIO, 'icon.png'));
    const abs = path.join(UI, ...url.pathname.split('/').filter(Boolean).map(decodeURIComponent));
    if (!isInside(abs, UI)) return fail(res, 404, 'нет файла');
    return await sendFile(req, res, abs);
  } catch (e) {
    log('ошибка запроса', req.method, req.url, e.stack || e);
    if (!res.headersSent) fail(res, e.status || 500, e.message || 'ошибка сервера');
    else try { res.end(); } catch { /* */ }
  }
});

pumpEvents(true);
// Кто занимал сервер: каждый запрос (кроме потока событий) от начала до конца ответа; медленный ответ — в журнал.
const SOCKETS = new Set();   // открытые соединения обоих портов: прежний процесс выходит, когда они закрыты мягко
function trackRequests(srv, name) {
  srv.on('connection', (sock) => { SOCKETS.add(sock); sock.on('close', () => SOCKETS.delete(sock)); });
  srv.prependListener('request', (req, res) => {
    if (HANDING) res.setHeader('connection', 'close');   // порт отдан: после этого ответа соединение закрывается
    const p = String(req.url || '').split('?')[0];
    if (p === '/api/events' && req.method === 'GET') return;   // поток событий открыт, пока открыто окно
    const what = `${name}${req.method} ${p.slice(0, 70)}`, t0 = performance.now();
    INFLIGHT.set(res, what);
    if (req.socket) req.socket.idleSince = 0;
    const done = () => {
      if (req.socket) req.socket.idleSince = Date.now();
      if (!INFLIGHT.delete(res)) return;
      DONE.push({ what, at: Date.now() }); if (DONE.length > 40) DONE.shift();
      if (!p.startsWith('/files/')) slowNote(what, performance.now() - t0);   // файлы по сети идут долго сами по себе
    };
    res.on('finish', done); res.on('close', done);
  });
}
trackRequests(server, '');
trackRequests(gateServer, 'ворота: ');

/**
 * Перезапуск без обрыва. Новый процесс (STUDIO_TAKEOVER=1, его запускает bin/open.mjs --restart) поднимается целиком,
 * потом просит прежний отдать порт (POST /api/handoff со знаком из data/server.json) и сразу его берёт. Прежний перестаёт
 * слушать оба порта, останавливает автоматику, закрывает потоки событий (окна переподключаются к новому сами) и дописывает
 * начатые ответы — ролик, который смотрят, доигрывается из прежнего процесса; потом выходит. STUDIO_TAKEOVER=force
 * (сторож: оба порта молчат дольше 30 с): прежний не ответил на просьбу за 8 с — он завис, его процесс останавливается.
 */
const TAKEOVER = String(process.env.STUDIO_TAKEOVER || '');
const BOOT_AT = Date.now();
const SERVER_FILE = path.join(DATA, 'server.json');
const HANDOFF_TOKEN = crypto.randomBytes(16).toString('hex');
let askedOld = false;
async function askOldToGo() {
  if (askedOld) return;
  askedOld = true;
  const old = readJson(SERVER_FILE, null);
  const t0 = Date.now();
  try {
    const r = await fetch(`http://${HOST}:${PORT}/api/handoff`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ token: old?.token, why: process.env.STUDIO_RESTART_WHY || 'перезапуск' }), signal: AbortSignal.timeout(8000) });
    const x = await r.json().catch(() => ({}));
    if (r.ok) { log(`прежний сервер pid ${x.pid} отдаёт порт (${Date.now() - t0} мс)${x.watch?.streams ? `; ролик смотрят: ${x.watch.streams} — доиграет прежний` : ''}`); return; }
    log(`прежний сервер не отдал порт: ${x.error || r.status}`);
  } catch (e) { log(`прежний сервер не ответил на просьбу отдать порт за ${Math.round((Date.now() - t0) / 1000)} с: ${String(e.message).split('\n')[0]}`); }
  if (TAKEOVER === 'force' && old?.pid && old.pid !== process.pid && pidAlive(old.pid)) {
    try { process.kill(old.pid); log(`прежний сервер pid ${old.pid} завис (порт держит, не отвечает): остановлен`); } catch (e) { log(`прежний сервер pid ${old.pid} не остановлен: ${e.message}`); }
  }
}
function retryListen(srv, port, label) {
  if (!TAKEOVER || Date.now() - BOOT_AT > 30000) return false;
  askOldToGo();
  setTimeout(() => { try { srv.close(); } catch { /* */ } srv.listen(port, HOST); }, 150);
  if (!retryListen[label]) { retryListen[label] = true; log(`${label}: порт ${port} занят прежним процессом, забираю`); }
  return true;
}
let handedAt = 0;
function handOff(why) {
  if (HANDING) return;
  HANDING = true; handedAt = Date.now();
  log(`передаю порт новому процессу (${why}): перестаю слушать, автоматика стоит, начатые ответы допишу`);
  try { saveVoiceQueue(); } catch { /* */ }
  server.close(); gateServer.close();
  // соединения ролика сервер сам не рвёт по простою (keepAliveTimeout 0): их закрывает handOff, когда клиент дочитал
  server.keepAliveTimeout = 0; gateServer.keepAliveTimeout = 0;
  for (const res of clients) { try { res.end(); } catch { /* */ } }
  clients.clear();
  let quietAt = 0;
  const tick = setInterval(() => {
    const s = Math.round((Date.now() - handedAt) / 1000);
    const rest = INFLIGHT.size, videos = VIDEO_STREAMS.size;
    // соединения без начатого ответа закрываются мягко (end: досылается всё, потом FIN). Не destroy: так обрывался хвост
    // дописанного ролика (проба 26.11.2026: клиент получил весь файл и «terminated»)
    // Ответ «дописан», когда данные отданы системе, а клиент дочитывает их ещё секунды (поток ролика — десятки секунд):
    // выход процесса в это время рвёт хвост (проба 26.11.2026: весь файл и «terminated»). Поэтому соединение ролика
    // закрывается, только когда по нему минуту ничего не идёт (данные дошли); прочие — сразу после ответа.
    const busy = new Set([...INFLIGHT.keys()].map((r) => r.socket).filter(Boolean));
    for (const sk of SOCKETS) {
      if (busy.has(sk) || sk.endedByHandoff) continue;
      if (sk.hadVideo && !(sk.idleSince && Date.now() - sk.idleSince > 60000)) continue;
      sk.endedByHandoff = true; try { sk.end(); } catch { /* */ }
    }
    const videoSocks = [...SOCKETS].filter((sk) => sk.hadVideo).length;
    if (!rest && !SOCKETS.size) quietAt ||= Date.now(); else quietAt = 0;
    // всё дописано и закрыто (секунда сверху); остались только не ролики дольше 30 с; ролик дольше 20 минут
    if ((quietAt && Date.now() - quietAt > 1000) || (!videos && !videoSocks && s > 30) || s > 1200) {
      clearInterval(tick);
      log(`порт передан, выхожу: ${rest ? `обрываю ${rest} (${[...INFLIGHT.values()].slice(0, 3).join(', ')})` : 'всё дописано'} за ${s} с`);
      setTimeout(() => process.exit(0), 100);
    }
  }, 500);
}
function onServing() {
  SERVING = true;
  try { writeJsonAtomic(SERVER_FILE, { pid: process.pid, port: PORT, gate: G.GATE_PORT, started: STARTED, token: HANDOFF_TOKEN }); } catch (e) { log(`data/server.json не записан: ${e.message}`); }
  log(`Maizen Animation Studio: http://${HOST}:${PORT}/  (pid ${process.pid}${TAKEOVER ? `, порт взят за ${Date.now() - BOOT_AT} мс от запуска` : ''})`);
  log(`события: ${EVENTS_FILE}`);
  log(`заметки: ${NOTES_FILE} (${notes.length})`);
  if (AUTO) loadVoiceQueue();
}
server.on('error', (e) => {
  if (e.code === 'EADDRINUSE') {
    if (retryListen(server, PORT, 'студия')) return;
    log(`порт ${PORT} занят: студия, видимо, уже запущена${TAKEOVER ? ' (прежний процесс порт так и не отдал за 30 с)' : ''}`); process.exit(3);
  }
  log('ошибка сервера', e); process.exit(1);
});
server.once('listening', onServing);
server.listen(PORT, HOST);
gateServer.on('error', (e) => {
  if (e.code === 'EADDRINUSE' && retryListen(gateServer, G.GATE_PORT, 'ворота')) return;
  log(e.code === 'EADDRINUSE' ? `ворота: порт ${G.GATE_PORT} занят, сайт проверки не поднят` : `ворота: ошибка ${e.message}`);
});
gateServer.listen(G.GATE_PORT, HOST);
gateServer.once('listening', () => {
  log(`сайт проверки (ворота): http://${HOST}:${G.GATE_PORT}/  пользователей: ${gate.userCount()}${gate.userCount() ? '' : ' (добавить: node studio/bin/access.mjs add --name ИМЯ)'}`);
  const asked = String(process.env.STUDIO_GATE_PROXY || '').trim().toLowerCase();
  log(`ворота: адрес клиента берётся ${G.PROXY_MODE === 'cloudflare' ? 'из cf-connecting-ip (Cloudflare)' : G.PROXY_MODE === 'xff' ? 'из x-forwarded-for' : 'из сокета'}${asked && asked !== G.PROXY_MODE ? `; STUDIO_GATE_PROXY=${asked} не понят (cloudflare, xff или none)` : ''}`);
});
