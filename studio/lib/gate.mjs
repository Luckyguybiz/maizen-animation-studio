// Сайт проверки для менеджера: кто может войти и кто уже вошёл.
// Отдельный порт сервера («ворота», STUDIO_GATE_PORT, по умолчанию 4760) стоит за HTTPS-туннелем, поэтому каждый
// запрос на нём считается запросом из интернета: вход по коду, сессия в cookie, жёсткий список разрешённых адресов.
//
// Пользователи: studio/data/access.json { users: [{ name, role: 'manager' | 'owner', salt, hash, created, disabled? }] }.
//   Код входа (24 знака) в файле не хранится: только scrypt от него. Сам код один раз пишется в
//   data/access-codes/<имя>.txt (эта папка наружу не отдаётся) и печатается командой bin/access.mjs.
// Сессии: studio/data/access-sessions.json { sessions: { "<sha256 от значения cookie>": { name, fp, created, expires } } },
//   живут 30 дней и переживают перезапуск сервера. Само значение cookie на диск не пишется. fp: отпечаток кода, под
//   который сессия выдана (соль и scrypt пользователя): код сменили или человека убрали, и сессия больше не годится.
// Адрес клиента для предела подбора кода: STUDIO_GATE_PROXY=cloudflare|xff|none (см. clientAddr).
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { DATA, readJson, writeJsonAtomic, statSafe } from './common.mjs';

export const ACCESS_FILE = path.join(DATA, 'access.json');
export const SESSIONS_FILE = path.join(DATA, 'access-sessions.json');
export const CODES_DIR = path.join(DATA, 'access-codes');
export const GATE_PORT = Number(process.env.STUDIO_GATE_PORT) || 4760;
export const SESSION_SECONDS = 30 * 24 * 3600;
export const COOKIE = 'ms';

/** знаки кода без похожих друг на друга: нет I, L, O, 0, 1 */
const ALPHABET = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789';
export const CODE_LENGTH = 24;
const MAX_SESSIONS_PER_USER = 20;

// ------------------------------------------------------------------ пользователи (файл)
export function loadUsers() {
  const v = readJson(ACCESS_FILE, null);
  return v && Array.isArray(v.users) ? v.users.filter((u) => u && typeof u.name === 'string') : [];
}
function saveUsers(users) {
  fs.mkdirSync(DATA, { recursive: true });
  writeJsonAtomic(ACCESS_FILE, { users });
}
function loadSessionsFile() {
  const v = readJson(SESSIONS_FILE, null);
  return v && v.sessions && typeof v.sessions === 'object' && !Array.isArray(v.sessions) ? v.sessions : {};
}
function saveSessionsFile(sessions) {
  fs.mkdirSync(DATA, { recursive: true });
  writeJsonAtomic(SESSIONS_FILE, { sessions });
}

const sameName = (a, b) => String(a).trim().toLowerCase() === String(b).trim().toLowerCase();

/** имя: буквы, цифры, пробел, точка, дефис, подчёркивание; до 40 знаков (оно же имя файла с кодом) */
export function checkName(name) {
  const s = String(name ?? '').trim();
  if (!s || s.length > 40 || !/^[\p{L}\p{N}][\p{L}\p{N} ._-]*$/u.test(s) || s.endsWith('.')) throw new Error('имя: буквы, цифры, пробел, точка, дефис; до 40 знаков');
  return s;
}

export function makeCode() {
  let s = '';
  for (let i = 0; i < CODE_LENGTH; i++) s += ALPHABET[crypto.randomInt(ALPHABET.length)];
  return s;
}
/** код, как его набрали: без пробелов и дефисов, большими буквами */
export function normalizeCode(code) {
  return String(code ?? '').replace(/[\s-]+/g, '').toUpperCase();
}
function hashCode(code, salt) {
  return crypto.scryptSync(normalizeCode(code), Buffer.from(salt, 'hex'), 32).toString('hex');
}
function codeFile(name) { return path.join(CODES_DIR, `${name}.txt`); }
function writeCode(name, code) {
  fs.mkdirSync(CODES_DIR, { recursive: true });
  const file = codeFile(name);
  fs.writeFileSync(file, `${code}\n`);
  return file;
}
function freshSecret() {
  const code = makeCode();
  const salt = crypto.randomBytes(16).toString('hex');
  return { code, salt, hash: hashCode(code, salt) };
}
function dropSessionsOf(name) {
  const all = loadSessionsFile();
  let n = 0;
  for (const [k, s] of Object.entries(all)) if (sameName(s?.name, name)) { delete all[k]; n++; }
  if (n) saveSessionsFile(all);
  return n;
}

/** новый пользователь: возвращает код (он больше нигде не появится) и путь файла с ним */
export function addUser(name, role = 'manager') {
  if (role !== 'manager' && role !== 'owner') throw new Error('роль: manager (менеджер) или owner (владелец)');
  const clean = checkName(name);
  const users = loadUsers();
  if (users.some((u) => sameName(u.name, clean))) throw new Error(`пользователь «${clean}» уже есть: reset --name выдаст новый код`);
  const { code, salt, hash } = freshSecret();
  users.push({ name: clean, role, salt, hash, created: new Date().toISOString() });
  saveUsers(users);
  return { name: clean, code, file: writeCode(clean, code) };
}

/** новый код тому же пользователю: старый код и все его входы перестают работать */
export function resetUser(name) {
  const users = loadUsers();
  const u = users.find((x) => sameName(x.name, name));
  if (!u) throw new Error(`нет пользователя «${name}»`);
  const { code, salt, hash } = freshSecret();
  Object.assign(u, { salt, hash, reset: new Date().toISOString() });
  delete u.disabled;
  saveUsers(users);
  const dropped = dropSessionsOf(u.name);
  return { name: u.name, code, file: writeCode(u.name, code), dropped };
}

export function removeUser(name) {
  const users = loadUsers();
  const i = users.findIndex((x) => sameName(x.name, name));
  if (i < 0) throw new Error(`нет пользователя «${name}»`);
  const [u] = users.splice(i, 1);
  saveUsers(users);
  const dropped = dropSessionsOf(u.name);
  try { fs.unlinkSync(codeFile(u.name)); } catch { /* файла с кодом уже нет */ }
  return { name: u.name, dropped };
}

export function listUsers(now = Date.now()) {
  const sessions = Object.values(loadSessionsFile()).filter((s) => s && Date.parse(s.expires) > now);
  return loadUsers().map((u) => {
    const mine = sessions.filter((s) => sameName(s.name, u.name));
    return { name: u.name, role: u.role || 'manager', created: u.created, reset: u.reset || null, disabled: !!u.disabled, sessions: mine.length, lastLogin: mine.map((s) => s.created).sort().at(-1) || null, codeFile: statSafe(codeFile(u.name)) ? codeFile(u.name) : null };
  });
}

// ------------------------------------------------------------------ запрос из интернета: адрес, cookie, заголовки
const firstOf = (v) => String(Array.isArray(v) ? v[0] : v || '').split(',')[0].trim();
/**
 * Кому верить про адрес клиента: STUDIO_GATE_PROXY.
 *   cloudflare (по умолчанию): только заголовку cf-connecting-ip, его ставит сам Cloudflare и клиент подделать не может;
 *   xff: первому адресу из x-forwarded-for (только если туннель сам пишет этот заголовок и стирает присланный клиентом);
 *   none: никаким заголовкам, адрес сокета (ворота открыты напрямую, без туннеля).
 * Заголовка нет: адрес сокета. Заголовок, который не назван режимом, не читается: по нему считается предел подбора кода.
 */
export const PROXY_MODES = ['cloudflare', 'xff', 'none'];
export const PROXY_MODE = PROXY_MODES.includes(String(process.env.STUDIO_GATE_PROXY || '').trim().toLowerCase()) ? String(process.env.STUDIO_GATE_PROXY).trim().toLowerCase() : 'cloudflare';
export function clientAddr(req, mode = PROXY_MODE) {
  const socket = req.socket?.remoteAddress || 'unknown';
  if (mode === 'cloudflare') return firstOf(req.headers['cf-connecting-ip']).slice(0, 64) || socket;
  if (mode === 'xff') return firstOf(req.headers['x-forwarded-for']).slice(0, 64) || socket;
  return socket;
}

export function readCookie(req, name = COOKIE) {
  for (const part of String(req.headers.cookie || '').split(';')) {
    const eq = part.indexOf('=');
    if (eq > 0 && part.slice(0, eq).trim() === name) return part.slice(eq + 1).trim();
  }
  return null;
}
/** что туннель говорит о соединении клиента: 'https', 'http' или null, если заголовка x-forwarded-proto нет (прямой запрос) */
export function forwardedProto(req) { return firstOf(req.headers['x-forwarded-proto']).toLowerCase() || null; }
const isHttps = (req) => forwardedProto(req) === 'https';
export const HSTS = 'max-age=15552000';
/** имя хоста из заголовка Host для адреса перехода на https: только буквы, цифры, точки, дефисы и порт; иначе null */
export function safeHost(req) {
  const h = String(req.headers.host || '').trim().toLowerCase();
  return /^[a-z0-9]([a-z0-9.-]{0,251}[a-z0-9])?(:\d{1,5})?$/.test(h) ? h : null;
}
export function sessionCookie(req, token) {
  return `${COOKIE}=${token}; HttpOnly; SameSite=Lax; Path=/; Max-Age=${SESSION_SECONDS}${isHttps(req) ? '; Secure' : ''}`;
}
export function clearCookie(req) {
  return `${COOKIE}=; HttpOnly; SameSite=Lax; Path=/; Max-Age=0${isHttps(req) ? '; Secure' : ''}`;
}

/** заголовок Origin, если он есть, должен называть тот же хост, что и Host или первый x-forwarded-host (туннель, который
 *  меняет Host на свой, пишет настоящее имя сайта туда); страница другого сайта не пройдёт */
export function sameOrigin(req) {
  if (String(req.headers['sec-fetch-site'] || '').toLowerCase() === 'cross-site') return false;
  const origin = req.headers.origin;
  if (origin == null || origin === '') return true;
  let host;
  try { host = new URL(String(origin)).host.toLowerCase(); } catch { return false; }
  if (!host) return false;
  return host === String(req.headers.host || '').trim().toLowerCase() || host === firstOf(req.headers['x-forwarded-host']).toLowerCase();
}

/** тело запроса принимается только как JSON: сверяется сам тип, а не слово где-нибудь в заголовке */
export function isJsonType(req) { return /^application\/json\s*(;|$)/i.test(String(req.headers['content-type'] || '').trim()); }

export const CSP = "default-src 'self'; img-src 'self' data: blob:; media-src 'self' blob:; style-src 'self'; script-src 'self'; frame-ancestors 'none'";
/** заголовки каждого ответа ворот */
export function secureHeaders(res) {
  res.setHeader('X-Content-Type-Options', 'nosniff');
  res.setHeader('X-Frame-Options', 'DENY');
  res.setHeader('Referrer-Policy', 'no-referrer');
  res.setHeader('Content-Security-Policy', CSP);
}

/** часть адреса, которую можно без опаски искать на диске: без «..», скрытых имён, двоеточий и имён устройств Windows */
export function safeSegment(s) {
  return typeof s === 'string' && s.length > 0 && s.length <= 200 && !/[\\/:*?"<>|\0-\x1f]/.test(s) && !s.startsWith('.') && !/[. ]$/.test(s)
    && !/^(con|prn|aux|nul|com\d|lpt\d)(\..*)?$/i.test(s);
}

/**
 * Подбор кода: не больше perAddr неудач с одного адреса за окно (дальше отказ). Когда неудач со всех адресов набралось
 * total, никому не отказываем (иначе любой прохожий закрыл бы вход всем, и верному коду тоже): slow() говорит, что
 * попытки пора проверять по одной с задержкой (createTurns). Попытка записывается ДО проверки кода (hit) и снимается
 * при удаче (forgive): пачка одновременных запросов не обходит предел.
 */
export function createLimiter({ perAddr = 8, total = 60, windowMs = 10 * 60 * 1000 } = {}) {
  const byAddr = new Map();   // адрес -> времена неудач
  let all = [];
  const prune = (now) => {
    all = all.filter((t) => now - t < windowMs);
    for (const [k, list] of byAddr) { const live = list.filter((t) => now - t < windowMs); if (live.length) byAddr.set(k, live); else byAddr.delete(k); }
  };
  return {
    /** 0: можно пробовать; иначе через сколько секунд */
    blocked(addr, now = Date.now()) {
      prune(now);
      const mine = byAddr.get(addr) || [];
      const until = mine.length >= perAddr ? mine[mine.length - perAddr] + windowMs : 0;
      return until ? Math.max(1, Math.ceil((until - now) / 1000)) : 0;
    },
    /** неудач со всех адресов уже много: идёт подбор, проверять по одной и не спеша */
    slow(now = Date.now()) { prune(now); return all.length >= total; },
    hit(addr, now = Date.now()) {
      all.push(now);
      const list = byAddr.get(addr) || [];
      list.push(now);
      byAddr.set(addr, list);
      return now;
    },
    forgive(addr, stamp) {
      const i = all.lastIndexOf(stamp);
      if (i >= 0) all.splice(i, 1);
      const list = byAddr.get(addr);
      if (list) { const j = list.lastIndexOf(stamp); if (j >= 0) list.splice(j, 1); if (!list.length) byAddr.delete(addr); }
    },
    counts(now = Date.now()) { prune(now); return { total: all.length, addrs: byAddr.size }; },
  };
}

/** очередь «по одному»: каждая работа ждёт delayMs после предыдущей и идёт одна. Мест в очереди max: сверх того run
 *  возвращает null (ждать пришлось бы дольше, чем живёт запрос). */
export function createTurns({ delayMs = 2000, max = 60 } = {}) {
  let tail = Promise.resolve(), waiting = 0;
  return {
    waiting: () => waiting,
    run(fn) {
      if (waiting >= max) return null;
      waiting++;
      const p = tail.then(() => new Promise((r) => setTimeout(r, delayMs))).then(fn);
      tail = p.then(() => {}, () => {}).finally(() => { waiting--; });
      return p;
    },
  };
}

/** не больше max действий за окно на один ключ (имя пользователя): take вернёт 0 и запишет действие, иначе сколько секунд ждать */
export function createRate({ max = 30, windowMs = 10 * 60 * 1000 } = {}) {
  const byKey = new Map();
  return {
    take(key, now = Date.now()) {
      for (const [k, list] of byKey) { const live = list.filter((t) => now - t < windowMs); if (live.length) byKey.set(k, live); else byKey.delete(k); }
      const list = byKey.get(key) || [];
      if (list.length >= max) return Math.max(1, Math.ceil((list[list.length - max] + windowMs - now) / 1000));
      list.push(now);
      byKey.set(key, list);
      return 0;
    },
  };
}

// ------------------------------------------------------------------ вход и сессии (в сервере)
/** отпечаток кода пользователя (соль и scrypt): сессия помнит его и живёт, только пока код тот же */
const userPrint = (u) => crypto.createHash('sha256').update(`${u.salt}:${u.hash}`).digest('hex').slice(0, 16);
const fileStamp = (f) => { const st = statSafe(f); return st ? `${st.mtimeMs}:${st.size}` : ''; };
const tokenKey = (token) => crypto.createHash('sha256').update(String(token)).digest('hex');
const scrypt = (code, salt) => new Promise((resolve, reject) => crypto.scrypt(code, Buffer.from(salt, 'hex'), 32, (e, key) => (e ? reject(e) : resolve(key))));

export function createGate({ log = () => {} } = {}) {
  let users = [], usersStamp = null;
  let sessions = new Map(), sessionsStamp = null;
  let checkedAt = 0;

  /** файлы правит и команда bin/access.mjs: перечитываем, когда они изменились (не чаще раза в секунду) */
  function refresh(force = false) {
    const now = Date.now();
    if (!force && now - checkedAt < 1000) return;
    checkedAt = now;
    const us = fileStamp(ACCESS_FILE);
    if (us !== usersStamp) { usersStamp = us; users = loadUsers(); }
    const ss = fileStamp(SESSIONS_FILE);
    if (ss !== sessionsStamp) { sessionsStamp = ss; sessions = new Map(Object.entries(loadSessionsFile()).filter(([, s]) => s && typeof s.name === 'string')); }
  }
  function persist() {
    try { saveSessionsFile(Object.fromEntries(sessions)); sessionsStamp = fileStamp(SESSIONS_FILE); }
    catch (e) { log(`ворота: не могу записать ${path.basename(SESSIONS_FILE)}: ${e.message}`); }
  }
  const activeUser = (name) => users.find((u) => sameName(u.name, name) && !u.disabled && u.salt && u.hash) || null;
  const me = (u) => ({ name: u.name, role: u.role === 'owner' ? 'owner' : 'manager' });

  /** код -> пользователь или null. Сверяется со всеми пользователями, без раннего выхода, через timingSafeEqual. */
  async function verifyCode(code) {
    refresh(true);
    const c = normalizeCode(code);
    if (!c || c.length > 64) return null;
    let found = null;
    for (const u of users) {
      if (!u.salt || !u.hash) continue;
      let ok = false;
      try {
        const got = await scrypt(c, u.salt);
        const want = Buffer.from(u.hash, 'hex');
        ok = want.length === got.length && crypto.timingSafeEqual(got, want);
      } catch { ok = false; }
      if (ok && !u.disabled && !found) found = u;
    }
    return found;
  }

  /** новая сессия: возвращает значение cookie (32 случайных байта). Пока шла проверка кода, access.mjs мог выдать
   *  человеку новый код или убрать его: файл читается заново, и если соль или отпечаток уже другие, входа нет (null). */
  function login(user) {
    refresh(true);
    const fresh = activeUser(user.name);
    if (!fresh || fresh.salt !== user.salt || fresh.hash !== user.hash) return null;
    const now = Date.now();
    for (const [k, s] of sessions) if (!(Date.parse(s.expires) > now)) sessions.delete(k);
    const mine = [...sessions].filter(([, s]) => sameName(s.name, user.name)).sort((a, b) => String(a[1].created).localeCompare(String(b[1].created)));
    while (mine.length >= MAX_SESSIONS_PER_USER) sessions.delete(mine.shift()[0]);
    const token = crypto.randomBytes(32).toString('hex');
    sessions.set(tokenKey(token), { name: fresh.name, fp: userPrint(fresh), created: new Date(now).toISOString(), expires: new Date(now + SESSION_SECONDS * 1000).toISOString() });
    persist();
    return token;
  }

  /** кто пришёл с этим запросом: { name, role } или null */
  function auth(req) {
    const token = readCookie(req);
    if (!token || !/^[0-9a-f]{64}$/.test(token)) return null;
    refresh();
    const key = tokenKey(token);
    let s = sessions.get(key);
    if (!s || !(Date.parse(s.expires) > Date.now())) return null;
    let u = activeUser(s.name);
    if (u && s.fp === userPrint(u)) return me(u);
    // сессия выдана под другой код (его сменили: access.mjs reset) или без отпечатка кода: перечитываем файлы и,
    // если так и есть, убираем её
    refresh(true);
    s = sessions.get(key);
    if (!s) return null;
    u = activeUser(s.name);
    if (u && s.fp === userPrint(u)) return me(u);
    if (u) { sessions.delete(key); persist(); log(`ворота: вход ${s.name} закрыт: код с тех пор сменили`); }
    return null;
  }

  function logout(req) {
    const token = readCookie(req);
    if (!token) return false;
    refresh(true);
    const gone = sessions.delete(tokenKey(token));
    if (gone) persist();
    return gone;
  }

  refresh(true);
  return { verifyCode, login, auth, logout, me, userCount: () => { refresh(); return users.filter((u) => !u.disabled).length; } };
}

// ------------------------------------------------------------------ текст наружу без путей диска
/** делает из корней проекта шаблон поиска в обоих видах косой черты; диск и в виде Git Bash и WSL: E:\..., /e/..., /mnt/e/... */
function rootPattern(roots) {
  const esc = (seg) => seg.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const alts = roots.filter(Boolean).map((r) => path.resolve(r)).sort((a, b) => b.length - a.length).map((r) => {
    const segs = r.split(/[\\/]+/).filter(Boolean);
    const drive = /^([A-Za-z]):$/.exec(segs[0] || '');
    const head = drive ? `(?:${drive[1]}:|/(?:mnt/|cygdrive/)?${drive[1]})` : esc(segs[0] || '');
    return [head, ...segs.slice(1).map(esc)].join('[\\\\/]+');
  });
  // после корня не должно идти продолжение имени (studio и studio-old: разные папки)
  return alts.length ? new RegExp(`(?:${alts.join('|')})(?![\\p{L}\\p{N}_-])[\\\\/]*`, 'giu') : null;
}
const lastSegment = (p) => String(p).replace(/[\\/]+$/, '').split(/[\\/]/).pop();
/** убирает из текста для сайта полные пути диска: известные корни вырезаются, от прочих (диск, сетевая папка, вид Git Bash,
 *  путь с пробелами в кавычках) остаётся имя файла */
export function makeScrubber(roots) {
  const known = rootPattern(roots);
  return (text) => {
    if (text == null) return text;
    let s = String(text);
    if (known) s = s.replace(known, '');
    // путь в кавычках: в нём бывают пробелы (диск, сетевая папка или вид Git Bash)
    s = s.replace(/(["'«`])((?:[A-Za-z]:[\\/]|\\\\|\/(?:mnt\/|cygdrive\/)?[A-Za-z]\/)[^"'«»`<>|\r\n]*)(["'»`])/g, (m, q1, p, q2) => q1 + lastSegment(p) + q2);
    // сетевая папка: \\сервер\папка\...
    s = s.replace(/(?<![\\\p{L}\p{N}])\\\\[^\s\\/"'«»<>|]+[\\/](?:[^\s"'«»<>|]*[\\/])?([^\s"'«»<>|\\/]*)/gu, '$1');
    // диск: C:\... и C:/...
    s = s.replace(/(?<![\p{L}\p{N}])[A-Za-z]:[\\/](?:[^\s"'«»<>|]*[\\/])?([^\s"'«»<>|\\/]*)/gu, '$1');
    // вид Git Bash и WSL: /e/..., /c/Users/..., /mnt/e/...
    return s.replace(/(?<![\p{L}\p{N}\/.:~_-])\/(?:mnt\/|cygdrive\/)?[A-Za-z]\/(?:[^\s"'«»<>|]*\/)?([^\s"'«»<>|\/]*)/gu, '$1');
  };
}
