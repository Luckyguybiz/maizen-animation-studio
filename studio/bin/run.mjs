#!/usr/bin/env node
// Долгая команда с живым ходом в студии.
//   node studio/bin/run.mjs --session "Minecraft Maizen видео генератор" --stage render --scene scene1 [ключи] -- <команда и её аргументы...>
// Ключи: --session ИМЯ (сессия Claude; по умолчанию переменная MAIZEN_SESSION, иначе «без имени»), --scene ID, --shot N, --msg TEXT (сообщение запуска), --done-msg TEXT, --cwd DIR (папка команды),
//   --out FILE (копия вывода, например series/scenes/scene1/check.log), --watch DIR[;DIR] (новые картинки и звук
//   оттуда идут в ленту; папка после --stills берётся сама), --image/--video/--audio PATH (к итогу),
//   --rate N (событий в секунду, по умолчанию 4), --no-progress, --progress-re REGEX, --shell, --quiet.
// Вывод команды идёт и в консоль, и в studio/data/logs/<время>-<stage>[-<scene>].log; код выхода тот же, что у команды.
import { spawn, execFile } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { StringDecoder } from 'node:string_decoder';
import { sendEvent, parseArgv, LOGS, stamp, EXT, statSafe, sessionName, GPU_DIR } from '../lib/common.mjs';

const argv = process.argv.slice(2);
const sep = argv.indexOf('--');
const o = parseArgv(sep >= 0 ? argv.slice(0, sep) : argv, ['no-progress', 'shell', 'quiet', 'help']);
if (o.help || sep < 0 || sep === argv.length - 1 || !o.stage || o.stage === true) {
  console.log('node studio/bin/run.mjs --stage STAGE [--session NAME] [--scene ID] [--shot N] [--msg TEXT] [--cwd DIR] [--out FILE] [--watch DIR] [--image|--video|--audio PATH] [--rate 4] [--no-progress] [--progress-re REGEX] [--shell] [--quiet] -- COMMAND [ARGS...]');
  process.exit(o.help ? 0 : 2);
}
const [cmd, ...args] = argv.slice(sep + 1);
const stage = String(o.stage);
const session = sessionName(o.session);
const scene = typeof o.scene === 'string' ? o.scene : undefined;
const shot = typeof o.shot === 'string' ? o.shot : undefined;
const here = process.cwd();
const cwd = typeof o.cwd === 'string' ? path.resolve(here, o.cwd) : here;
const rate = Math.max(0.2, Math.min(20, Number(o.rate) || 4));
const started = Date.now();
const run = `${stage}${scene ? '-' + scene : ''}-${started.toString(36)}`;
const safe = (s) => String(s).replace(/[^\p{L}\p{N}._-]+/gu, '_');
const quote = (s) => (/[\s"&|<>^()%!]/.test(s) || s === '' ? `"${String(s).replace(/"/g, '""')}"` : s);
const cmdline = [cmd, ...args].map(quote).join(' ');

// Тяжёлая команда мимо очереди (список инженера 26.11.2026, п. 17): рендер и кадры движка, видео, апскейл, движения и
// музыка на видеокарте сами встают в очередь (gpu.mjs) и идут внутри билета: одна тяжёлая задача на машину и та на
// половине ядер (studio/machine.json; 25.11 и 26.11 машина выключалась под пиковой нагрузкой). Голоса и распознавание
// сюда не входят: голоса ElevenLabs идут по сети тем же Python, за рендерами им ждать нечего. Уже в билете
// (MAIZEN_GPU_TICKET) или MAIZEN_NO_QUEUE=1: как раньше.
if (!process.env.MAIZEN_GPU_TICKET && process.env.MAIZEN_NO_QUEUE !== '1') {
  const QUEUE_KINDS = new Set(['render', 'videogen', 'upscale', 'motion', 'music']);
  let c = null;
  try { c = (await import('../lib/resources.mjs')).classify({ name: path.basename(String(cmd)).replace(/\.(exe|cmd|bat)$/i, ''), cmd: o.shell ? String(cmd) : cmdline, exe: String(cmd) }); } catch { c = null; }
  if (c && c.heavy && QUEUE_KINDS.has(c.kind)) {
    const gpuArgs = [path.join(path.dirname((await import('node:url')).fileURLToPath(import.meta.url)), 'gpu.mjs'), 'run', '--session', session, '--stage', stage, '--label', typeof o.msg === 'string' ? o.msg : c.title, ...(scene ? ['--scene', scene] : [])];
    for (const [k, v] of Object.entries(o)) { if (['_', 'session', 'stage', 'scene', 'msg', 'help'].includes(k)) continue; if (v === true) gpuArgs.push(`--${k}`); else gpuArgs.push(`--${k}`, String(v)); }
    gpuArgs.push('--', cmd, ...args);
    process.stderr.write(`run.mjs: ${c.title} — тяжёлая задача, встаёт в очередь видеокарты (gpu.mjs)\n`);
    const child = spawn(process.execPath, gpuArgs, { stdio: 'inherit', windowsHide: true, cwd: here });
    child.on('close', (code) => process.exit(code ?? 1));
    child.on('error', () => process.exit(127));
    await new Promise(() => {});
  }
}

fs.mkdirSync(LOGS, { recursive: true });
const logFile = path.join(LOGS, `${stamp(new Date(started))}-${safe(stage)}${scene ? '-' + safe(scene) : ''}.log`);
const logStream = fs.createWriteStream(logFile);
logStream.write(`# session: ${session}
# stage: ${stage}${scene ? `  scene: ${scene}` : ''}${shot ? `  shot: ${shot}` : ''}  run: ${run}\n# cwd: ${cwd}\n# cmd: ${cmdline}\n# start: ${new Date(started).toISOString()}\n`);
const outFile = typeof o.out === 'string' ? path.resolve(here, o.out) : null;
const outStream = outFile ? fs.createWriteStream(outFile) : null;

// ------------------------------------------------------------------ отправка событий
let inflight = null;
let lastSent = 0;
async function send(ev) {
  lastSent = Date.now();
  try { await sendEvent({ stage, session, scene, shot, run, source: 'agent', ...ev }); }
  catch (e) { process.stderr.write(`[studio] событие не принято: ${e.message}\n`); }
}

// ------------------------------------------------------------------ разбор вывода
const customRe = typeof o['progress-re'] === 'string' ? new RegExp(o['progress-re']) : null;
function lineProgress(line) {
  if (customRe) {
    const m = customRe.exec(line);
    if (!m) return null;
    const g = m.groups || {};
    if (g.pct ?? (m[1] != null && m[2] == null)) { const v = Number(String(g.pct ?? m[1]).replace(',', '.')); return Number.isFinite(v) ? { value: v / 100, counter: `${v}%` } : null; }
    const a = Number(g.n ?? m[1]), b = Number(g.m ?? m[2]);
    return b > 0 ? { value: a / b, counter: `${a}/${b}` } : null;
  }
  const nm = [...line.matchAll(/(?<![\d./:\\])(\d+)\s*\/\s*(\d+)(?![\d./:\\])/g)].map((m) => [Number(m[1]), Number(m[2])]).filter(([a, b]) => b > 1 && a <= b);
  if (nm.length) { const [a, b] = nm.at(-1); return { value: a / b, counter: `${a}/${b}` }; }
  const pc = [...line.matchAll(/(?<![\d.,(])(\d{1,3}(?:[.,]\d+)?)\s?%(?!\))/g)].map((m) => Number(m[1].replace(',', '.'))).filter((x) => x >= 0 && x <= 100);
  if (pc.length) return { value: pc.at(-1) / 100, counter: `${pc.at(-1)}%` };
  return null;
}
const isNoise = (l) => /ExperimentalWarning|--trace-warnings|^Node\.js v\d/.test(l);
const isText = (l) => (l.match(/\p{L}/gu) || []).length >= 3 && !/^"[^"]+":/.test(l) && !/^\s*at\s/.test(l);
const stripAnsi = (s) => s.replace(/\u001b\[[0-9;?]*[ -/]*[@-~]/g, '').replace(/\u001b\][^\u0007]*\u0007/g, '');

let progress = 0, counter, lastLine = '', lastText = '', lastErr = '', dirty = false;
const mentioned = { image: null, video: null, audio: null };
let pendingImage = null, pendingAudio = null;

function mediaKind(f) { const e = path.extname(f).toLowerCase(); return EXT.image.has(e) ? 'image' : EXT.video.has(e) ? 'video' : EXT.audio.has(e) ? 'audio' : null; }
function freshFile(f) { const st = statSafe(f); return st && st.isFile() && st.mtimeMs >= started - 2000 ? st : null; }

function onLine(raw, stream) {
  const line = stripAnsi(raw).trim();
  if (!line || isNoise(line)) return;
  lastLine = line;
  if (isText(line)) lastText = line;
  if (stream === 'err' && !/^\s*at\s/.test(line) && !/^\^+$/.test(line)) lastErr = line;
  if (!o['no-progress']) { const p = lineProgress(line); if (p) { progress = Math.max(0, Math.min(1, p.value)); counter = p.counter; } }
  for (const m of line.matchAll(/[A-Za-z]:(?:\\\\|\\|\/)[^"'<>|?*\r\n]*?\.(?:mp4|webm|mov|png|jpe?g|webp|wav|mp3|ogg|flac)\b/gi)) {
    const f = path.normalize(m[0].replace(/\\\\/g, '\\'));
    const k = mediaKind(f);
    if (k && freshFile(f)) { mentioned[k] = f; if (k === 'image') pendingImage = f; if (k === 'audio') pendingAudio = f; }
  }
  dirty = true;
}

const buffers = { out: '', err: '' };
const decoders = { out: new StringDecoder('utf8'), err: new StringDecoder('utf8') };
function onChunk(stream, chunk) {
  if (!o.quiet) (stream === 'out' ? process.stdout : process.stderr).write(chunk);
  logStream.write(chunk);
  outStream?.write(chunk);
  buffers[stream] += decoders[stream].write(chunk);
  const parts = buffers[stream].split(/\r\n|\n|\r/);
  buffers[stream] = parts.pop();
  for (const p of parts) onLine(p, stream);
}

// ------------------------------------------------------------------ новые файлы в папках наблюдения
const watchDirs = [];
if (typeof o.watch === 'string') watchDirs.push(...o.watch.split(';').filter(Boolean).map((d) => path.resolve(here, d)));
if (typeof o['watch-images'] === 'string') watchDirs.push(...o['watch-images'].split(';').filter(Boolean).map((d) => path.resolve(here, d)));
for (let i = 0; i < args.length - 1; i++) if (args[i] === '--stills') watchDirs.push(path.resolve(cwd, args[i + 1]));
// что лежало в папках до запуска, не новое; новый или изменённый файл берём, когда его размер перестал расти
const seen = new Map();
const growing = new Map();
const sig = (st) => `${st.size}|${st.mtimeMs}`;
for (const dir of watchDirs) { try { for (const n of fs.readdirSync(dir)) { const st = statSafe(path.join(dir, n)); if (st) seen.set(path.join(dir, n), sig(st)); } } catch { /* папки ещё нет */ } }
const watched = { image: null, video: null, audio: null };
function scanWatched() {
  for (const dir of watchDirs) {
    let names; try { names = fs.readdirSync(dir); } catch { continue; }
    const best = { image: null, audio: null, video: null };
    for (const n of names) {
      const f = path.join(dir, n);
      const k = mediaKind(f);
      if (!k) continue;
      const st = statSafe(f);
      if (!st || !st.isFile() || seen.get(f) === sig(st)) continue;
      if (growing.get(f) !== sig(st)) { growing.set(f, sig(st)); continue; }   // ещё пишется: подождём следующего круга
      growing.delete(f);
      seen.set(f, sig(st));
      const t = Math.max(st.mtimeMs, st.birthtimeMs || 0);
      if (!best[k] || t > best[k].t) best[k] = { f, t };
    }
    if (best.image) { pendingImage = best.image.f; watched.image = best.image.f; dirty = true; }
    if (best.audio) { pendingAudio = best.audio.f; watched.audio = best.audio.f; dirty = true; }
    if (best.video) watched.video = best.video.f;
  }
}

function flush(force = false) {
  if (watchDirs.length) scanWatched();
  const beat = Date.now() - lastSent > 60000;
  if ((!dirty && !beat && !force) || inflight) return;
  dirty = false;
  const ev = { status: 'progress', message: (lastText || lastLine || 'работает').slice(0, 300) };
  if (!o['no-progress']) ev.progress = progress;
  if (counter) ev.counter = counter;
  if (pendingImage) { ev.image = pendingImage; pendingImage = null; }
  if (pendingAudio) { ev.audio = pendingAudio; pendingAudio = null; }
  if (beat) ev.heartbeat = true;
  if (!childPidSent && child?.pid) { ev.pid = process.pid; ev.childPid = child.pid; childPidSent = true; }
  inflight = send(ev).finally(() => { inflight = null; });
}

// ------------------------------------------------------------------ запуск
const env = { ...process.env, PYTHONUNBUFFERED: '1', PYTHONIOENCODING: 'utf-8', NO_COLOR: '1', FORCE_COLOR: '0' };
const useShell = o.shell || /\.(cmd|bat)$/i.test(cmd);
await send({ status: 'start', progress: 0, message: typeof o.msg === 'string' ? o.msg : `запуск: ${cmdline.slice(0, 240)}`, log: logFile, cmd: cmdline.slice(0, 500), pid: process.pid, ...(process.env.MAIZEN_GPU_TICKET ? { ticket: process.env.MAIZEN_GPU_TICKET } : {}) });

let child;
try {
  child = useShell
    ? spawn(process.env.ComSpec || 'cmd.exe', ['/d', '/s', '/c', `"${cmdline}"`], { cwd, env, stdio: ['ignore', 'pipe', 'pipe'], windowsVerbatimArguments: true, windowsHide: true })
    : spawn(cmd, args, { cwd, env, stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true });
} catch (e) { child = null; await finish(127, null, `не удалось запустить: ${e.message}`); }

let interrupted = false;
let childPidSent = false;
if (child?.pid) {
  // очередь видеокарты (bin/gpu.mjs): в билет пишется номер процесса самой команды
  const ticket = process.env.MAIZEN_GPU_TICKET;
  if (ticket && /^[\w-]+$/.test(ticket)) {
    const f = path.join(GPU_DIR, 'tickets', `${ticket}.json`);
    try { const t = JSON.parse(fs.readFileSync(f, 'utf8')); t.childPid = child.pid; t.runPid = process.pid; fs.writeFileSync(f, JSON.stringify(t, null, 1)); } catch { /* билета нет: очередь его уже убрала */ }
  }
}
if (child) {
  const timer = setInterval(flush, 1000 / rate);
  child.stdout.on('data', (c) => onChunk('out', c));
  child.stderr.on('data', (c) => onChunk('err', c));
  const stop = () => {
    if (interrupted) return;
    interrupted = true;
    if (process.platform === 'win32') execFile('taskkill', ['/pid', String(child.pid), '/T', '/F'], { windowsHide: true }, () => {});
    else child.kill('SIGTERM');
  };
  process.on('SIGINT', stop);
  process.on('SIGTERM', stop);
  process.on('SIGHUP', stop);
  child.on('error', async (e) => { clearInterval(timer); await finish(127, null, `не удалось запустить ${cmd}: ${e.message}`); });
  child.on('close', async (code, signal) => {
    clearInterval(timer);
    for (const s of ['out', 'err']) { const rest = buffers[s] + decoders[s].end(); if (rest) onLine(rest, s); }
    await finish(code, signal);
  });
}

let finished = false;
async function finish(code, signal, why) {
  if (finished) return;
  finished = true;
  if (inflight) await inflight;
  if (watchDirs.length) { scanWatched(); scanWatched(); }
  const seconds = Math.round((Date.now() - started) / 100) / 10;
  const ok = code === 0 && !interrupted && !why;
  // итог: явные пути, затем файлы из аргументов команды, изменённые за время работы, затем упомянутые в выводе
  const fromArgs = { image: null, video: null, audio: null };
  for (const x of args) {
    if (!/\.\w{2,5}$/.test(x) || x.startsWith('-')) continue;
    const f = path.resolve(cwd, x);
    const k = mediaKind(f);
    if (k && !fromArgs[k] && freshFile(f)) fromArgs[k] = f;
  }
  const pick = (k) => (typeof o[k] === 'string' ? path.resolve(here, o[k]) : fromArgs[k] || mentioned[k] || watched[k] || undefined);
  const mm = (s) => (s >= 60 ? `${Math.floor(s / 60)} мин ${Math.round(s % 60)} с` : `${s} с`);
  const message = why || (ok
    ? (typeof o['done-msg'] === 'string' ? o['done-msg'] : `готово за ${mm(seconds)}${lastText ? ': ' + lastText.slice(0, 240) : ''}`)
    : `${interrupted ? 'прервано' : `ошибка, код ${code ?? '?'}${signal ? ` (${signal})` : ''}`} через ${mm(seconds)}${(lastErr || lastText) ? ': ' + (lastErr || lastText).slice(0, 300) : ''}`);
  const ev = { status: ok ? 'done' : 'error', message, exitCode: code ?? (signal ? -1 : 127), seconds, log: logFile };
  if (ok) ev.progress = 1; else if (!o['no-progress']) ev.progress = progress;
  if (counter) ev.counter = counter;
  for (const k of ['image', 'video', 'audio']) { const f = pick(k); if (f) ev[k] = f; }
  logStream.write(`\n# exit: ${code ?? signal}  seconds: ${seconds}  end: ${new Date().toISOString()}\n`);
  await new Promise((r) => logStream.end(r));
  if (outStream) await new Promise((r) => outStream.end(r));
  await send(ev);
  if (!o.quiet) process.stderr.write(`[studio] «${session}» ${stage}${scene ? ' ' + scene : ''}: ${message}\n[studio] журнал: ${logFile}\n`);
  // без process.exit: сразу после fetch он роняет Node в Windows (UV_HANDLE_CLOSING); процесс выйдет сам
  process.exitCode = ok ? 0 : (code || 1);
}
