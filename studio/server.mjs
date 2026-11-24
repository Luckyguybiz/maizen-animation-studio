// Maizen Animation Studio: локальный сервер (только 127.0.0.1). Страница студии, файлы серии на чтение,
// события агента (data/events.jsonl) и заметки (data/notes.json) с живой лентой через Server-Sent Events.
//
//   node studio/server.mjs            (порт 4747, переменная STUDIO_PORT меняет порт)
import http from 'node:http';
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import { execFile } from 'node:child_process';
import path from 'node:path';
import {
  STUDIO, PROJECT, SERIES, SCENES, VOICE_WORK, DATA, UI, EVENTS_FILE, NOTES_FILE, HOST, PORT, ROOTS, GPU_DIR, KNOWN_SESSIONS, NO_SESSION,
  ensureDirs, normalizeEvent, appendEventLine, resolveFileUrl, fileUrl, kindOf, statSafe, isInside,
} from './lib/common.mjs';
import { buildState, episodeToScene, shotAt } from './lib/state.mjs';
import * as N from './lib/notes.mjs';
import { createStage, serveEngine } from './lib/stage.mjs';
import { createResources } from './lib/resources.mjs';
import { makePidIndex, buildLanes } from './lib/sessions.mjs';
import { deadlinesForLanes } from './lib/deadlines.mjs';
import { queueState, readTickets, writeConfig, removeTicket, ensureGpuDirs, TICKETS } from './lib/gpuq.mjs';
import { productionState, publishState, episodeDirs } from './lib/production.mjs';
import { modelsState } from './lib/models.mjs';
import { filmReview, decide } from './lib/review.mjs';

const VERSION = '2.0.0';
const STARTED = new Date().toISOString();
const log = (...a) => console.log(new Date().toLocaleTimeString('ru-RU'), ...a);

ensureDirs();

// ------------------------------------------------------------------ заметки
let notes = N.loadNotes();
let notesStamp = '';
function writeNotes() { N.saveNotes(notes); notesStamp = fs.readFileSync(NOTES_FILE, 'utf8'); }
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
  broadcast('notes', { op: 'reload', notes: notes.map(N.decorate) });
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
  const msg = `${id != null ? `id: ${id}\n` : ''}event: ${type}\ndata: ${JSON.stringify(data)}\n\n`;
  for (const res of clients) { try { res.write(msg); } catch { clients.delete(res); } }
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
  });
} catch (e) { log(`не могу следить за ${DATA}: ${e.message}`); }
setInterval(() => pumpEvents(), 1000).unref();   // запасной путь: fs.watch бывает неточен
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
  '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.gif': 'image/gif', '.svg': 'image/svg+xml', '.ico': 'image/x-icon',
  '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.flac': 'audio/flac', '.m4a': 'audio/mp4',
};
const ALLOWED_HOSTS = new Set([`127.0.0.1:${PORT}`, `localhost:${PORT}`, `[::1]:${PORT}`]);
const ALLOWED_ORIGINS = new Set([...ALLOWED_HOSTS].map((h) => `http://${h}`));

function json(res, code, data) {
  const body = JSON.stringify(data);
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

async function sendFile(req, res, abs) {
  let st;
  try { st = await fsp.stat(abs); } catch { return fail(res, 404, 'нет файла'); }
  if (!st.isFile()) return fail(res, 404, 'нет файла');
  const type = MIME[path.extname(abs).toLowerCase()] || 'application/octet-stream';
  const etag = `W/"${st.size.toString(16)}-${Math.floor(st.mtimeMs).toString(16)}"`;
  const head = { 'content-type': type, 'accept-ranges': 'bytes', etag, 'last-modified': st.mtime.toUTCString(), 'cache-control': 'no-cache', 'x-content-type-options': 'nosniff' };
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
    return pipe(fs.createReadStream(abs, { start, end }), res);
  }
  if (req.headers['if-none-match'] === etag) { res.writeHead(304, head); return res.end(); }
  res.writeHead(200, { ...head, 'content-length': size });
  if (req.method === 'HEAD') return res.end();
  pipe(fs.createReadStream(abs), res);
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
  if (Number.isFinite(since) && since > 0) for (const ev of recent) if (ev.id > since) res.write(`id: ${ev.id}\nevent: activity\ndata: ${JSON.stringify({ event: ev, running: runningList(), replay: true })}\n\n`);
  clients.add(res);
  req.on('close', () => clients.delete(res));
}

async function stateBody() {
  const st = await buildState();
  const decorated = notes.map(N.decorate);
  return {
    name: 'maizen-studio', version: VERSION, started: STARTED, now: new Date().toISOString(),
    paths: { project: PROJECT, series: SERIES, scenes: SCENES, voiceWork: VOICE_WORK, studio: STUDIO, data: DATA, events: EVENTS_FILE, notes: NOTES_FILE },
    ...st,
    notes: decorated, noteCounts: N.countNotes(notes),
    sceneNotes: Object.fromEntries(st.scenes.map((s) => [s.id, N.countNotes(notes.filter((n) => n.scene === s.id))])),
    running: runningList(),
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
    message: entry.msg ? `${head}. ${entry.author === 'agent' ? 'Агент' : 'Владелец'}: ${entry.msg}` : `${head} (${entry.author === 'agent' ? 'агент' : 'владелец'})`,
    note: note.id, source: entry.author,
  });
  appendEventLine(ev);
  pumpEvents();
}

async function handleApi(req, res, url) {
  const p = url.pathname;
  const m = req.method;
  if (p === '/api/ping') return json(res, 200, { ok: true, name: 'maizen-studio', version: VERSION, started: STARTED, pid: process.pid, port: PORT });
  if (p === '/api/state' && m === 'GET') return json(res, 200, await stateBody());
  if (p === '/api/events' && m === 'GET') return sse(req, res, url);
  if (p === '/api/events' && m === 'POST') {
    const body = await readBody(req);
    let ev;
    try { ev = normalizeEvent(body); } catch (e) { return fail(res, 400, e.message); }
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
  if (p === '/api/notes' || p.startsWith('/api/notes/')) {
    const idInPath = p.startsWith('/api/notes/') ? decodeURIComponent(p.slice('/api/notes/'.length)) : null;
    if (m === 'GET') {
      if (idInPath) { const n = notes.find((x) => String(x.id) === idInPath); return n ? json(res, 200, N.decorate(n)) : fail(res, 404, 'нет заметки'); }
      const q = Object.fromEntries(url.searchParams);
      if (q.open != null) q.open = q.open !== '0' && q.open !== 'false';
      const list = N.filterNotes(notes, q).map(N.decorate);
      return json(res, 200, { notes: list, counts: N.countNotes(notes) });
    }
    if (m === 'POST' && !idInPath) {
      const body = await readBody(req);
      let note;
      try { note = N.createNote(notes, await prepareNoteInput(body)); } catch (e) { return fail(res, 400, e.message); }
      writeNotes();
      const d = N.decorate(note);
      broadcast('notes', { op: 'create', note: d });
      appendEventLine(normalizeEvent({ stage: 'notes', scene: note.scene, status: 'progress', message: `новая заметка #${note.id} (${note.author === 'agent' ? 'агент' : 'владелец'}): ${note.text}`, note: note.id, source: note.author, image: d.imagePath }));
      pumpEvents();
      return json(res, 201, { ok: true, note: d });
    }
    if (m === 'PATCH') {
      const body = await readBody(req);
      const id = idInPath ?? body.id;
      if (id == null) return fail(res, 400, 'нужен id');
      let r;
      try { r = N.patchNote(notes, id, body); } catch (e) { return fail(res, e.status || 400, e.message); }
      writeNotes();
      const d = N.decorate(r.note);
      broadcast('notes', { op: 'update', note: d });
      if (r.entry.status || r.entry.msg) statusEvent(r.note, r.entry);
      return json(res, 200, { ok: true, note: d });
    }
    if (m === 'DELETE' && idInPath) {
      let n;
      try { n = N.deleteNote(notes, idInPath); } catch (e) { return fail(res, e.status || 400, e.message); }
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
  if (p === '/api/models' && m === 'GET') return json(res, 200, modelsState());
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
  const epParam = () => { const e = url.searchParams.get('ep'); if (e) return /^episode\d+$/i.test(e) ? e : null; const all = episodeDirs(); return all.includes('episode1') ? 'episode1' : all[0] || 'episode1'; };
  if (p === '/api/production' && m === 'GET') {
    const ep = epParam();
    if (!ep) return fail(res, 400, 'ep: episodeN');
    const body = await productionState(ep, { events: recent, running: runningList() });
    body.sceneNotes = Object.fromEntries(body.scenes.map((s) => [s.noteScene, N.countNotes(notes.filter((n) => n.scene === s.noteScene))]));
    // открытые заметки владельца по фильму эпизода (сцены episodeN/...): пока они есть, одобрять рано
    body.openOwnerNotes = notes.filter((n) => n.author === 'owner' && (n.status === 'open' || n.status === 'in_progress') && String(n.scene || '').startsWith(`${ep}/`)).length;
    return json(res, 200, body);
  }
  // одобрение черновика владельцем (lib/review.mjs): без него чистовой 4K не начинается
  if (p === '/api/review' && m === 'GET') {
    const ep = epParam();
    if (!ep) return fail(res, 400, 'ep: episodeN');
    return json(res, 200, { review: filmReview(ep) });
  }
  if (p === '/api/review' && m === 'POST') {
    const body = await readBody(req);
    const ep = /^episode\d+$/i.test(String(body.ep || '')) ? String(body.ep) : null;
    if (!ep) return fail(res, 400, 'ep: episodeN');
    const by = body.by === 'owner-chat' ? 'owner-chat' : 'owner';
    if (by === 'owner-chat' && !(typeof body.quote === 'string' && body.quote.trim().length >= 3)) return fail(res, 400, 'одобрение из чата: нужна цитата владельца (quote)');
    let review;
    try { review = decide(ep, body.action, { by, quote: body.quote, note: body.note }); } catch (e) { return fail(res, e.status || 400, e.message); }
    const what = body.action === 'approve' ? `черновик одобрен${by === 'owner-chat' ? ` словами в чате: «${String(body.quote).slice(0, 120)}»` : ' в студии'}, можно чистовой 4K` : 'по черновику нужны правки: заметки владельца';
    appendEventLine(normalizeEvent({ stage: 'review', scene: ep, status: body.action === 'approve' ? 'done' : 'progress', message: `${ep}: ${what}`, source: 'owner' }));
    pumpEvents();
    productionChanged(ep);
    return json(res, 200, { ok: true, review });
  }
  if (p === '/api/publish' && m === 'GET') {
    const ep = epParam();
    if (!ep) return fail(res, 400, 'ep: episodeN');
    return json(res, 200, publishState(ep));
  }
  return fail(res, 404, 'нет такого пути API');
}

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
server.on('error', (e) => {
  if (e.code === 'EADDRINUSE') { log(`порт ${PORT} занят: студия, видимо, уже запущена`); process.exit(3); }
  log('ошибка сервера', e); process.exit(1);
});
server.listen(PORT, HOST, () => {
  log(`Maizen Animation Studio: http://${HOST}:${PORT}/  (pid ${process.pid})`);
  log(`события: ${EVENTS_FILE}`);
  log(`заметки: ${NOTES_FILE} (${notes.length})`);
});
