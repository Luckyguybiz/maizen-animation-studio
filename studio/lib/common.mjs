// Общее для сервера и команд агента: пути, адреса файлов, запись событий.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

export const STUDIO = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const PROJECT = path.dirname(STUDIO);
export const SERIES = process.env.STUDIO_SERIES_DIR || path.join(PROJECT, 'series');
export const SCENES = path.join(SERIES, 'scenes');
export const ENGINE = path.join(PROJECT, 'sancho-engine');
export const VOICE_WORK = process.env.STUDIO_VOICE_DIR || 'E:\\ai-voice\\work';
export const TAKES = path.join(VOICE_WORK, 'takes');
export const DATA = process.env.STUDIO_DATA_DIR || path.join(STUDIO, 'data');
export const UI = path.join(STUDIO, 'ui');
export const EVENTS_FILE = path.join(DATA, 'events.jsonl');
export const NOTES_FILE = path.join(DATA, 'notes.json');
export const NOTES_TRASH = path.join(DATA, 'notes-trash.jsonl');
export const FRAMES = path.join(DATA, 'frames');
export const MEDIA = path.join(DATA, 'media');
export const LOGS = path.join(DATA, 'logs');
export const GPU_DIR = path.join(DATA, 'gpu');
export const HOST = '127.0.0.1';
export const PORT = Number(process.env.STUDIO_PORT) || 4747;
export const BASE_URL = `http://${HOST}:${PORT}`;

/** корни, которые сервер отдаёт только на чтение: ключ в адресе /files/<ключ>/... */
export const ROOTS = { data: DATA, series: SERIES, voice: VOICE_WORK, project: PROJECT };
const ROOT_ORDER = ['data', 'series', 'voice', 'project'];

export const STATUSES = ['open', 'in_progress', 'fixed', 'verified'];
export const EVENT_STATUSES = ['start', 'progress', 'done', 'error'];

export const EXT = {
  video: new Set(['.mp4', '.webm', '.mov', '.mkv']),
  image: new Set(['.jpg', '.jpeg', '.png', '.webp', '.gif']),
  audio: new Set(['.wav', '.mp3', '.ogg', '.flac', '.m4a']),
  log: new Set(['.log', '.txt']),
};
export function kindOf(file) {
  const e = path.extname(file).toLowerCase();
  for (const [k, set] of Object.entries(EXT)) if (set.has(e)) return k;
  if (e === '.json' || e === '.jsonl') return 'data';
  if (e === '.md') return 'doc';
  return 'other';
}

export function ensureDirs() {
  for (const d of [DATA, FRAMES, MEDIA, LOGS]) fs.mkdirSync(d, { recursive: true });
  if (!fs.existsSync(EVENTS_FILE)) fs.writeFileSync(EVENTS_FILE, '');
}

const norm = (p) => path.resolve(p).toLowerCase();
/** путь внутри корня? (без учёта регистра, как в Windows) */
export function isInside(file, root) {
  const f = norm(file), r = norm(root);
  return f === r || f.startsWith(r.endsWith(path.sep) ? r : r + path.sep);
}

/** адрес файла для страницы: /files/<корень>/<путь>?v=<время изменения> */
export function fileUrl(file, mtimeMs) {
  if (!file) return null;
  const abs = path.resolve(file);
  for (const key of ROOT_ORDER) {
    const root = ROOTS[key];
    if (!isInside(abs, root)) continue;
    const rel = path.relative(root, abs).split(path.sep).map(encodeURIComponent).join('/');
    return `/files/${key}/${rel}${mtimeMs ? `?v=${Math.floor(mtimeMs)}` : ''}`;
  }
  return null;
}

/** обратное: /files/<корень>/<путь> -> абсолютный путь внутри корня или null */
export function resolveFileUrl(key, relEncoded) {
  const root = ROOTS[key];
  if (!root) return null;
  let parts;
  try { parts = relEncoded.split('/').filter(Boolean).map(decodeURIComponent); } catch { return null; }
  if (parts.some((p) => p === '..' || p.includes('\\') || p.includes(':') || p.includes('\0'))) return null;
  const abs = path.join(root, ...parts);
  return isInside(abs, root) ? abs : null;
}

export function statSafe(file) {
  try { return fs.statSync(file); } catch { return null; }
}

export function fileInfo(file) {
  const st = statSafe(file);
  if (!st || !st.isFile()) return null;
  return { name: path.basename(file), path: file, url: fileUrl(file, st.mtimeMs), mtime: new Date(st.mtimeMs).toISOString(), size: st.size };
}

export function readJson(file, fallback = null) {
  try { return JSON.parse(fs.readFileSync(file, 'utf8').replace(/^\uFEFF/, '')); } catch { return fallback; }
}

export function writeJsonAtomic(file, value) {
  const tmp = `${file}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(value, null, 1) + '\n');
  // Windows отказывает в переименовании (EPERM, EBUSY, EACCES), пока другой процесс держит файл открытым (читает его
  // сторож, антивирус, вторая команда): сервер 25.11.2026 в 18:36 не записал так notes.json. Повтор до полусекунды.
  for (let attempt = 0; ; attempt++) {
    try { fs.renameSync(tmp, file); return; }
    catch (e) {
      if (attempt >= 8 || !['EPERM', 'EBUSY', 'EACCES'].includes(e.code)) { try { fs.rmSync(tmp, { force: true }); } catch { /* */ } throw e; }
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 30 + attempt * 25);
    }
  }
}

export function stamp(d = new Date()) {
  const p = (n) => String(n).padStart(2, '0');
  return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}`;
}

const safeName = (s) => String(s).replace(/[^\p{L}\p{N}._-]+/gu, '_').slice(0, 80);

/** картинка из data:URL в файл; возвращает путь */
export function saveDataUrl(dataUrl, dir, base) {
  const m = /^data:image\/(png|jpe?g|webp);base64,(.+)$/s.exec(dataUrl || '');
  if (!m) throw new Error('картинка должна быть data:image/png|jpeg|webp;base64');
  const ext = m[1] === 'png' ? '.png' : m[1] === 'webp' ? '.webp' : '.jpg';
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, safeName(base) + ext);
  fs.writeFileSync(file, Buffer.from(m[2], 'base64'));
  return file;
}

/** копия файла в папку студии (снимок: тот же кадр позже перерисуют) */
export function copyInto(src, dir, prefix) {
  fs.mkdirSync(dir, { recursive: true });
  const file = path.join(dir, safeName(`${prefix}-${path.basename(src)}`));
  fs.copyFileSync(src, file);
  return file;
}

/** "0.42", "42%", "500/1170" -> доля 0..1 */
export function parseProgress(v) {
  if (v == null || v === '') return undefined;
  if (typeof v === 'number') return clamp01(v > 1 && v <= 100 ? v / 100 : v);
  const s = String(v).trim();
  let m;
  if ((m = /^(\d+(?:[.,]\d+)?)\s*\/\s*(\d+(?:[.,]\d+)?)$/.exec(s))) { const d = num(m[2]); return d > 0 ? clamp01(num(m[1]) / d) : undefined; }
  if ((m = /^(\d+(?:[.,]\d+)?)\s*%$/.exec(s))) return clamp01(num(m[1]) / 100);
  const n = num(s);
  return Number.isFinite(n) ? clamp01(n > 1 && n <= 100 ? n / 100 : n) : undefined;
}
const num = (s) => Number(String(s).replace(',', '.'));
const clamp01 = (x) => (Number.isFinite(x) ? Math.max(0, Math.min(1, x)) : undefined);

const EXTRA_KEYS = ['run', 'exitCode', 'seconds', 'log', 'cmd', 'counter', 'note', 'source', 'heartbeat', 'kind', 'pid', 'childPid', 'label', 'ticket'];

/** имя сессии Claude, от которой событие: ключ --session, иначе переменная MAIZEN_SESSION, иначе «без имени» */
export const NO_SESSION = 'без имени';
export function sessionName(opt) {
  const v = typeof opt === 'string' && opt.trim() ? opt : process.env.MAIZEN_SESSION;
  return (v && String(v).trim().slice(0, 80)) || NO_SESSION;
}
/** три сессии, которые владелец видит в своём окне Claude (полосы студии показываются всегда) */
export const KNOWN_SESSIONS = [
  { name: 'Minecraft Maizen видео генератор', role: 'производство эпизода 1' },
  { name: 'Анимация параллельно с сессией', role: 'второе видео, параллельно' },
  { name: 'Поиск LLM моделей для анимации', role: 'поиск и проверка моделей' },
];

/**
 * Приводит событие к виду строки events.jsonl. Картинку копирует в data/media (снимок),
 * видео и звук отдаёт по месту, если они внутри известных папок, иначе тоже копирует.
 */
export function normalizeEvent(input, { cwd = PROJECT } = {}) {
  const ev = {};
  const stage = String(input.stage ?? '').trim();
  if (!stage) throw new Error('нужно поле stage');
  ev.time = new Date().toISOString();
  ev.stage = stage.slice(0, 40);
  const status = String(input.status ?? 'progress').trim();
  if (!EVENT_STATUSES.includes(status)) throw new Error(`status: одно из ${EVENT_STATUSES.join(', ')}`);
  ev.status = status;
  if (input.session != null && String(input.session).trim()) ev.session = String(input.session).trim().slice(0, 80);
  if (input.scene != null && input.scene !== '') ev.scene = String(input.scene).slice(0, 60);
  if (input.shot != null && input.shot !== '') ev.shot = Number.isFinite(Number(input.shot)) ? Number(input.shot) : String(input.shot).slice(0, 20);
  const pr = parseProgress(input.progress);
  if (pr !== undefined) ev.progress = Math.round(pr * 10000) / 10000;
  const message = input.message ?? input.msg;
  if (message != null) ev.message = String(message).slice(0, 2000);
  for (const k of EXTRA_KEYS) if (input[k] != null && input[k] !== '') ev[k] = typeof input[k] === 'object' ? JSON.stringify(input[k]).slice(0, 500) : input[k];
  if (typeof ev.log === 'string') { const u = fileUrl(path.resolve(cwd, ev.log)); if (u) ev.logUrl = u; }
  const tag = stamp();
  for (const kind of ['image', 'video', 'audio']) {
    const v = input[kind];
    if (!v) continue;
    if (kind === 'image' && String(v).startsWith('data:')) {
      const f = saveDataUrl(String(v), MEDIA, `${tag}-${ev.stage}${ev.scene ? '-' + ev.scene : ''}-${Math.random().toString(36).slice(2, 6)}`);
      ev.image = f; ev.imageUrl = fileUrl(f);
      continue;
    }
    const abs = path.resolve(cwd, String(v));
    ev[kind] = abs;
    const st = statSafe(abs);
    if (!st || !st.isFile()) { ev[`${kind}Missing`] = true; continue; }
    try {
      if (kind === 'image' && st.size < 40e6) { const c = copyInto(abs, MEDIA, tag); ev[`${kind}Url`] = fileUrl(c); }
      else if (fileUrl(abs)) ev[`${kind}Url`] = fileUrl(abs, st.mtimeMs);
      else if (st.size < 400e6) { const c = copyInto(abs, MEDIA, tag); ev[`${kind}Url`] = fileUrl(c); }
    } catch (e) { ev[`${kind}Error`] = String(e.message || e); }
  }
  return ev;
}

export function appendEventLine(ev) {
  ensureDirs();
  fs.appendFileSync(EVENTS_FILE, JSON.stringify(ev) + '\n');
}

/** запрос к серверу студии; бросает ошибку, если сервер не отвечает */
export async function api(method, route, body, timeoutMs = 2500) {
  const res = await fetch(BASE_URL + route, {
    method,
    headers: body !== undefined ? { 'content-type': 'application/json' } : {},
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(timeoutMs),
  });
  const text = await res.text();
  let data; try { data = JSON.parse(text); } catch { data = text; }
  if (!res.ok) { const e = new Error(data?.error || `HTTP ${res.status}`); e.status = res.status; e.http = true; throw e; }
  return data;
}

export async function serverUp(timeoutMs = 800) {
  try { const r = await api('GET', '/api/ping', undefined, timeoutMs); return r?.name === 'maizen-studio'; } catch { return false; }
}

/** событие: через сервер, а если он не отвечает, прямо в events.jsonl (сервер прочтёт его при запуске) */
export async function sendEvent(input, { cwd = process.cwd(), preferFile = false } = {}) {
  const body = { ...input };
  for (const k of ['image', 'video', 'audio']) if (body[k] && !String(body[k]).startsWith('data:')) body[k] = path.resolve(cwd, String(body[k]));
  if (!preferFile) {
    try { const r = await api('POST', '/api/events', body); return { via: 'api', event: r.event }; }
    catch (e) { if (e.http) throw e; }
  }
  const ev = normalizeEvent(body, { cwd });
  appendEventLine(ev);
  return { via: 'file', event: ev };
}

/** простой разбор аргументов: --key value, --flag, позиционные */
export function parseArgv(argv, flags = []) {
  const out = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const eq = a.indexOf('=');
      const key = (eq > 0 ? a.slice(2, eq) : a.slice(2));
      if (eq > 0) out[key] = a.slice(eq + 1);
      else if (flags.includes(key) || i + 1 >= argv.length || argv[i + 1].startsWith('--')) out[key] = true;
      else out[key] = argv[++i];
    } else out._.push(a);
  }
  return out;
}

export function fmtTime(sec) {
  if (sec == null || !Number.isFinite(sec)) return '';
  const m = Math.floor(sec / 60), s = sec - m * 60;
  return `${String(m).padStart(2, '0')}:${s.toFixed(1).padStart(4, '0')}`;
}
