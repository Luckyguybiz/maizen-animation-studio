// Очередь видеокарты: одна тяжёлая задача на GPU за раз (число мест настраивается), чтобы параллельные сессии
// не забивали 8 ГБ видеопамяти. Всё в файлах studio/data/gpu: config.json (места), tickets/<id>.json (билеты),
// mutex/ (папка-замок на время раздачи мест). Билет живёт, пока жив процесс gpu.mjs, который его взял.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { GPU_DIR, DATA, readJson } from './common.mjs';
import { machineConfig } from './machine.mjs';

export const TICKETS = path.join(GPU_DIR, 'tickets');
export const CONFIG = path.join(GPU_DIR, 'config.json');
const MUTEX = path.join(GPU_DIR, 'mutex');
export const DEFAULT_CONFIG = { slots: 1, foreign: true };

export function ensureGpuDirs() { fs.mkdirSync(TICKETS, { recursive: true }); }

/** потолок мест из studio/machine.json (gpu.maxSlots), читается на каждом вызове: координатор 04.12.2026, регулятор
 *  сервера ночью поднимал места до 3 против правила владельца «одна тяжёлая задача за раз» */
export function slotCap() {
  try { return Math.max(1, Math.min(8, Math.round(Number(machineConfig().gpu.maxSlots) || 8))); } catch { return 8; }
}
export function readConfig() {
  const c = { ...DEFAULT_CONFIG, ...(readJson(CONFIG, {}) || {}) };
  c.slots = Math.max(1, Math.min(8, slotCap(), Math.round(Number(c.slots) || 1)));
  c.foreign = c.foreign !== false;
  return c;
}
export function writeConfig(patch) {
  ensureGpuDirs();
  const c = { ...readConfig(), ...patch };
  c.slots = Math.max(1, Math.min(8, Math.round(Number(c.slots) || 1)));
  fs.writeFileSync(CONFIG, JSON.stringify(c, null, 1) + '\n');
  return readConfig();
}

/** жив ли процесс (сигнал 0 работает и в Windows) */
export function alive(pid) {
  if (!pid || !Number.isInteger(Number(pid))) return false;
  try { process.kill(Number(pid), 0); return true; } catch (e) { return e.code === 'EPERM'; }
}

export function readTickets() {
  let names = [];
  try { names = fs.readdirSync(TICKETS).filter((f) => f.endsWith('.json')); } catch { return []; }
  const out = [];
  for (const n of names) {
    const t = readJson(path.join(TICKETS, n), null);
    if (t && t.id) out.push(t);
  }
  return out;
}

export function ticketFile(id) { return path.join(TICKETS, `${id}.json`); }

/**
 * Прерванные выключением билеты (список инженера 26.11.2026, п. 17, Р12: после выключения машины работа стояла 233
 * минуты). Билет живёт, пока жив его gpu.mjs; после выключения все они мертвы, и первая же сверка очереди их снимала без
 * следа. Мёртвый билет, поставленный до нынешнего включения машины, прерван выключением: он сохраняется в
 * data/gpu/interrupted, и студия поднимает его сама (lib/resume.mjs). Мёртвый билет этого включения (задачу остановили
 * руками или она упала) не сохраняется.
 */
export const INTERRUPTED = path.join(GPU_DIR, 'interrupted');
/** время включения машины, мс */
export const bootTime = () => Date.now() - os.uptime() * 1000;
function keepInterrupted(t) {
  const created = Date.parse(t.created);
  if (!Number.isFinite(created) || created > bootTime() - 60000) return;
  const f = path.join(INTERRUPTED, `${t.id}.json`);
  try { if (fs.existsSync(f)) return; fs.mkdirSync(INTERRUPTED, { recursive: true }); fs.writeFileSync(f, JSON.stringify({ ...t, interrupted: { boot: new Date(bootTime()).toISOString(), at: new Date().toISOString() } }, null, 1)); } catch { /* не сохранился: билет снимается, как раньше */ }
}
const sleepSync = (ms) => Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, ms);
export function writeTicket(t) {
  ensureGpuDirs();
  const f = ticketFile(t.id), tmp = `${f}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(t, null, 1));
  // в Windows файл билета может держать антивирус или читающий его сервер: EPERM/EBUSY на миг, повторяем
  for (let i = 0; ; i++) {
    try { fs.renameSync(tmp, f); return; } catch (e) {
      if (!['EPERM', 'EBUSY', 'EACCES'].includes(e.code) || i >= 12) {
        // крайний случай: пишем прямо в файл, без подмены
        try { fs.writeFileSync(f, JSON.stringify(t, null, 1)); fs.rmSync(tmp, { force: true }); return; } catch { throw e; }
      }
      sleepSync(15 + i * 15);
    }
  }
}
export function removeTicket(id) { try { fs.unlinkSync(ticketFile(id)); return true; } catch { return false; } }

/** локальная модель (этап ai) идёт только при пустой очереди (studio/machine.json, models.onlyWhenQueueEmpty; решение
 *  координатора 26.11.2026 после двух отключений компьютера под пиковой нагрузкой): в ожидании она позади всех задач */
// задачи студии этапа auto (сама перерисовывает устаревшие части, lib/rerender.mjs) тоже: только на пустую машину и после
// всех задач сессий
const yields = (t) => (t.stage === 'auto' || (t.stage === 'ai' && machineConfig().models.onlyWhenQueueEmpty) ? 1 : 0);
/** Короткое раньше долгого (координатор 26.11.2026: за сутки очередь ждала 13,2 ч при 9,2 ч работы; кусок черновика на
 *  52 с ждал за семиминутной сверкой планов): задача с оценкой до 2 минут идёт раньше задачи без оценки, та раньше
 *  длинной. Задача, которая ждёт дольше 15 минут, идёт вперёд всех остальных по старшинству: долгая не ждёт вечно. */
export const SHORT_S = 120, AGE_MS = 15 * 60000;
const lenOf = (t) => { const s = Number(t.estimate?.seconds); return !(s > 0) ? 1 : s <= SHORT_S ? 0 : 2; };
const agedOf = (t, now) => (now - Date.parse(t.created) > AGE_MS ? 0 : 1);
/** порядок ожидания: модели позади всех; ждущие дольше 15 минут вперёд всех по старшинству, даже срочных (сессия,
 *  ставившая каждую задачу с --priority, держала кусок черновика 37 минут); дальше срочные, короткие раньше длинных,
 *  при равенстве кто раньше встал */
/**
 * Ступень конвейера (список инженера 26.11.2026, п. 1: производство ждало в очереди 1152 минуты за сутки):
 * 0 — сцена, к которой есть открытые правки владельца или менеджера, и кусок черновика фильма на одобрение;
 * 1 — остальное производство (рендеры, листы, раскадровки, сборки планов, голоса);
 * 2 — опыты и сверки инженеров: только когда нет задач производства.
 * 1.5 — сверка и слияние движка (слово координатора 26.11.2026, 14:00: во время волны правок они держали место, а задачи
 *       сцен ждали): после задач сцен и производства, раньше опытов; слияние с меткой «слово координатора» — как
 *       производство.
 */
let peopleScenes = { at: 0, mtime: -1, set: new Set() };
function scenesWithNotes() {
  if (Date.now() - peopleScenes.at < 5000) return peopleScenes.set;
  const f = path.join(DATA, 'notes.json');
  let mt = 0; try { mt = fs.statSync(f).mtimeMs; } catch { /* заметок нет */ }
  if (mt !== peopleScenes.mtime) {
    const set = new Set();
    try {
      const raw = JSON.parse(fs.readFileSync(f, 'utf8'));
      for (const n of Array.isArray(raw) ? raw : raw.notes || []) {
        if ((n.author === 'owner' || n.author === 'manager') && (n.status === 'open' || n.status === 'in_progress') && n.scene) { set.add(n.scene); set.add(String(n.scene).split('/')[0]); }
      }
    } catch { /* заметки не прочитались: ступени по этапу */ }
    peopleScenes = { at: Date.now(), mtime: mt, set };
  }
  peopleScenes.at = Date.now();
  return peopleScenes.set;
}
/** Лёгкая полоса (список инженера 26.11.2026, п. 2: 197 коротких задач за сутки ждали за рендерами): задача без
 *  видеокарты с оценкой до 60 с (сборка плана, листы кадров) идёт своей полосой, по одной, и не
 *  занимает места рендеров; ограничение нагрузки (половина ядер, пониженный приоритет) на неё действует как на все. */
export const isLight = (t) => ['plan', 'sheet'].includes(t.stage) && Number(t.estimate?.seconds) > 0 && Number(t.estimate.seconds) <= 60;

export function tierOf(t) {
  const label = String(t.label || ''), session = String(t.session || '');
  if (/слиян/i.test(label)) return /слово координатора/i.test(label) ? 1 : 1.5;
  if ((/^Инженер/.test(session) && ['check', 'gpu'].includes(t.stage)) || /^(опыт|проба)/i.test(label) || /^сверка (планов|ключей)/i.test(label)) return 2;
  if (t.stage === 'draft' || (t.scene && scenesWithNotes().has(t.scene))) return 0;
  return 1;
}
/** порядок ожидания: модели позади всех; ступень конвейера; ждущие дольше 15 минут вперёд по старшинству (даже срочных);
 *  дальше срочные, короткие раньше длинных, при равенстве кто раньше встал */
/** Билет на всю машину (барьер: подмена библиотеки, слияние движка; вес 8) идёт первым. Он ждёт пустую машину, а пока
 *  перед ним встают новые задачи, машина не пустеет: 26.11.2026 подмена библиотеки пляжа стояла с 07:53, а поставленные
 *  позже куски черновика и сборки планов шли (ступень конвейера раньше старшинства). Первым он останавливает запуск
 *  новых задач на те минуты, что дорисовываются идущие, и сразу отдаёт машину. */
const whole = (t) => ((Number(t.weight) || 1) >= 8 ? 0 : 1);
export const byOrder = (a, b, now = Date.now()) => yields(a) - yields(b) || whole(a) - whole(b) || tierOf(a) - tierOf(b) || agedOf(a, now) - agedOf(b, now)
  || (agedOf(a, now) ? (Number(b.priority) || 0) - (Number(a.priority) || 0) || lenOf(a) - lenOf(b) : 0) || String(a.created).localeCompare(String(b.created));

/** очередь как её видит страница и gpu.mjs status: мёртвые билеты убираются */
export function queueState({ clean = true } = {}) {
  const cfg = readConfig();
  const all = readTickets();
  const live = [];
  for (const t of all) {
    if (alive(t.pid)) live.push(t);
    else if (clean) { keepInterrupted(t); removeTicket(t.id); }
  }
  const running = live.filter((t) => t.state === 'running').sort((a, b) => String(a.started).localeCompare(String(b.started)));
  const now = Date.now();
  const waiting = live.filter((t) => t.state !== 'running').sort((x, y) => byOrder(x, y, now));
  waiting.forEach((t, i) => { t.position = i + 1; });
  // лёгкая полоса мест рендеров не занимает
  const used = running.filter((t) => !isLight(t)).reduce((a, t) => a + (Number(t.weight) || 1), 0);
  return { slots: cfg.slots, foreignCounts: cfg.foreign, used, free: Math.max(0, cfg.slots - used), running, waiting };
}

/** замок на раздачу мест: папка создаётся атомарно; в ней pid хозяина. Замок мёртвого хозяина снимается сразу, забытый
 *  замок старше 15 с тоже. Ждать замок можно до 2 минут (ночь 04.12.2026: после рендера, снятого руками, вместе с
 *  которым сняли восемь ждущих задач, сцена v04 ролика 8 упала через 20 с с «замок очереди GPU занят слишком долго»:
 *  замки снятых процессов стояли по 15 с один за другим; сама сверка очереди под замком занимает миллисекунды) */
const MUTEX_OWNER = () => path.join(MUTEX, 'owner');
function mutexOwnerDead() {
  let pid = 0;
  try { pid = Number(fs.readFileSync(MUTEX_OWNER(), 'utf8')); } catch { return false; }  // хозяин ещё не записался
  return pid > 0 && pid !== process.pid && !alive(pid);
}
export async function withMutex(fn, timeoutMs = 120000) {
  ensureGpuDirs();
  const t0 = Date.now();
  for (;;) {
    try { fs.mkdirSync(MUTEX); try { fs.writeFileSync(MUTEX_OWNER(), String(process.pid)); } catch { /* без записи: снимется по возрасту */ } break; } catch (e) {
      // (EPERM, EBUSY: в Windows папку в эту секунду удаляет прошлый хозяин замка; это «занято», а не ошибка:
      // 26.11.2026 билет в ожидании печатал «EPERM: operation not permitted, mkdir ...mutex»)
      if (!['EEXIST', 'EPERM', 'EBUSY', 'EACCES'].includes(e.code)) throw e;
      let stale = false;
      try { stale = Date.now() - fs.statSync(MUTEX).mtimeMs > 15000 || mutexOwnerDead(); } catch { /* папки уже нет: следующий круг её создаст */ }
      if (stale) { try { fs.rmSync(MUTEX, { recursive: true, force: true }); } catch { /* её снимает другой */ } }
      if (Date.now() - t0 > timeoutMs) throw new Error('замок очереди GPU занят слишком долго');
      await new Promise((r) => setTimeout(r, 40 + Math.random() * 60));
    }
  }
  try { return await fn(); } finally { try { fs.rmSync(MUTEX, { recursive: true, force: true }); } catch { /* */ } }
}

/**
 * Попытка занять место для билета id. busyForeign: сколько мест заняли тяжёлые задачи вне очереди (рендер, голос,
 * музыка, запущенные без gpu.mjs). Строго по порядку: первый в ожидании проходит, когда хватает мест.
 */
export async function tryAcquire(id, { busyForeign = 0, vramOk = true, vramWhy = '' } = {}) {
  return withMutex(() => {
    const q = queueState();
    const me = q.waiting.find((t) => t.id === id) || q.running.find((t) => t.id === id);
    if (!me) return { gone: true, why: goneWhy(id) };
    if (me.state === 'running') return { ok: true, q };
    const first = q.waiting[0];
    const need = Number(me.weight) || 1;
    const foreign = q.foreignCounts ? busyForeign : 0;
    const freeNow = q.slots - q.used - foreign;
    // одна задача весом больше всех мест всё равно идёт, когда видеокарта пуста
    // (модель не встаёт рядом с идущей задачей, сколько бы мест ни было: только на пустую машину)
    const fits = (freeNow >= need || (q.used === 0 && foreign === 0 && need > q.slots)) && !(yields(me) && q.running.length > 0);
    // лёгкая задача: своя полоса, по одной; первая лёгкая в порядке ожидания идёт, если в полосе никого
    if (isLight(me) && !q.running.some(isLight) && q.waiting.find(isLight)?.id === id) {
      me.state = 'running'; me.light = true;
      delete me.why; delete me.headWait; delete me.position;
      me.started = new Date().toISOString();
      writeTicket(me);
      return { ok: true, q };
    }
    if (first?.id === id && fits && !vramOk) {
      // место есть, но мало свободной видеопамяти (например, загружена языковая модель): ждём первым, место не берём
      if (me.why !== vramWhy) { me.why = vramWhy; writeTicket(me); }
      return { ok: false, q, position: me.position, foreign, freeNow, why: vramWhy };
    }
    // Голова очереди не берёт свободное место дольше 30 с при пустой машине: её процесс считает порядок иначе (старая
    // версия этого файла после смены порядка: 26.11.2026 очередь стояла пустой, пока старые процессы ждали срочную
    // задачу, а та — их). Тогда место берёт тот, кто это видит (не модель, видеопамяти хватает)
    // (при двух местах — и когда одна задача идёт: свободное место не должно простаивать)
    // голове, которой честно не хватает мест (вес 2 ждёт оба), не мешаем: иначе она не дождётся никогда
    if (first && first.id !== id && fits && vramOk && !yields(me) && (Number(first.weight) || 1) <= freeNow) {
      const since = me.headWait?.id === first.id ? Date.parse(me.headWait.at) : NaN;
      if (!Number.isFinite(since)) { me.headWait = { id: first.id, at: new Date().toISOString() }; writeTicket(me); }
      else if (Date.now() - since > 30000) {
        me.state = 'running'; me.bypassed = first.id;
        delete me.why; delete me.headWait; delete me.position;
        me.started = new Date().toISOString();
        writeTicket(me);
        return { ok: true, q };
      }
    } else if (me.headWait) { delete me.headWait; writeTicket(me); }
    if (first?.id === id && fits) {
      me.state = 'running';
      delete me.why;
      me.started = new Date().toISOString();
      delete me.position;
      writeTicket(me);
      return { ok: true, q };
    }
    return { ok: false, q, position: me.position, foreign, freeNow };
  });
}

// ------------------------------------------------------------------ двойники, снятые билеты, история, оценка
// (решение владельца 25.11.2026: рендер целого фильма шёл часами, в очереди стояли две одинаковые задачи и рендеры планов,
// изменённых, пока они ждали)

/** почему билет снят: studio/data/gpu/gone/<id>.json; его gpu.mjs прочитает и скажет это своему запустившему */
export const GONE = path.join(GPU_DIR, 'gone');
/** прошлые задачи очереди: сколько шли, чтобы сказать «займёт ~N мин» */
export const HISTORY = path.join(GPU_DIR, 'history.jsonl');

export function markGone(id, why, extra = {}) {
  try {
    fs.mkdirSync(GONE, { recursive: true });
    fs.writeFileSync(path.join(GONE, `${id}.json`), JSON.stringify({ id, why, at: new Date().toISOString(), ...extra }, null, 1));
  } catch { /* причина не записалась: билет всё равно снят */ }
}
export function goneWhy(id) { return readJson(path.join(GONE, `${id}.json`), null)?.why || null; }

/** одна и та же задача: та же команда в той же папке (пути без разницы в косых и регистре) */
export function ticketSig(t) {
  const norm = (s) => String(s || '').replace(/\\/g, '/').toLowerCase();
  return `${norm(t.cwd)}|${norm(t.cmd)}`;
}

/**
 * Новый билет встаёт в очередь. Ждущие билеты той же задачи снимаются (второй заменяет первый) и отдают ему своё место:
 * новый билет берёт самое раннее время постановки и самый высокий приоритет из снятых. Возвращает снятые и идущие
 * двойники (идущий не снимается: новый ждёт за ним).
 */
export async function enqueue(ticket) {
  return withMutex(() => {
    const q = queueState();
    const sig = ticketSig(ticket);
    const twins = q.waiting.filter((t) => t.id !== ticket.id && ticketSig(t) === sig);
    const running = q.running.filter((t) => ticketSig(t) === sig);
    let created = ticket.created, priority = Number(ticket.priority) || 0;
    for (const t of twins) {
      if (String(t.created) < String(created)) created = t.created;
      priority = Math.max(priority, Number(t.priority) || 0);
      removeTicket(t.id);
      markGone(t.id, `заменён билетом ${ticket.id} («${ticket.session}»): та же задача поставлена снова, она встала на его место`, { by: ticket.id });
    }
    const t = { ...ticket, created, priority, ...(twins.length ? { replaced: twins.map((x) => x.id) } : {}) };
    writeTicket(t);
    return { ticket: t, replaced: twins, running };
  });
}

/** дописать в свой билет (под замком: снятый другим процессом билет не воскресает); false, если билета уже нет */
export async function updateTicket(id, patch) {
  return withMutex(() => {
    const t = readJson(ticketFile(id), null);
    if (!t) return false;
    writeTicket({ ...t, ...patch });
    return true;
  });
}
/** снять ждущий билет с причиной (под замком); false, если он уже идёт или его нет */
export async function dropTicket(id, why, extra = {}) {
  return withMutex(() => {
    const t = readJson(ticketFile(id), null);
    if (!t || t.state === 'running') return false;
    removeTicket(id);
    markGone(id, why, extra);
    return true;
  });
}

/** планы, которые рисует команда: её аргументы-файлы .json с полем shots (план сцены, план фильма) и --plan */
export function planFilesOf(command, cwd, explicit = []) {
  const out = [];
  const seen = new Set();
  for (const a of [...explicit, ...command]) {
    if (typeof a !== 'string' || !/\.json$/i.test(a)) continue;
    const f = path.resolve(cwd || process.cwd(), a);
    if (seen.has(f.toLowerCase())) continue;
    seen.add(f.toLowerCase());
    try {
      const text = fs.readFileSync(f);
      const j = JSON.parse(text.toString('utf8'));
      if (!explicit.includes(a) && !Array.isArray(j?.shots)) continue;
      const st = fs.statSync(f);
      out.push({ file: f, sha: createHash('sha256').update(text).digest('hex').slice(0, 16), mtime: st.mtimeMs, size: st.size });
    } catch { /* не файл плана */ }
  }
  return out;
}
/** первый план из списка, который изменился с постановки билета: { file, now } или null */
export function changedPlan(plans) {
  for (const p of plans || []) {
    // (the bytes are read only when the file's time or size moved: a film's plan is large and a wait is long)
    try { const st = fs.statSync(p.file); if (p.mtime !== undefined && st.mtimeMs === p.mtime && st.size === p.size) continue; } catch { /* gone: told below */ }
    let now = null;
    try { now = createHash('sha256').update(fs.readFileSync(p.file)).digest('hex').slice(0, 16); } catch { now = 'нет файла'; }
    if (now !== p.sha) return { file: p.file, now };
    // the same bytes written again: remember the new time, so the next look reads nothing
    try { const st = fs.statSync(p.file); p.mtime = st.mtimeMs; p.size = st.size; } catch { /* */ }
  }
  return null;
}

/** семейство задачи для оценки: подпись без цифр (кусок 3 и кусок 7 одного фильма одно семейство) */
const FAMILY = new Map();   // подпись -> семейство: оценка спрашивает одни и те же 3000 подписей истории снова и снова
export const labelFamily = (label) => {
  const k = String(label || '');
  let f = FAMILY.get(k);
  if (f === undefined) { f = k.replace(/\d+/g, '#').replace(/\s+/g, ' ').trim().toLowerCase(); if (FAMILY.size > 20000) FAMILY.clear(); FAMILY.set(k, f); }
  return f;
};

export function appendHistory(rec) {
  try { ensureGpuDirs(); fs.appendFileSync(HISTORY, JSON.stringify(rec) + '\n'); } catch { /* */ }
}
export function readHistory(limit = 3000) {
  let lines = [];
  try { lines = fs.readFileSync(HISTORY, 'utf8').trim().split('\n'); } catch { return []; }
  const out = [];
  for (const l of lines.slice(-limit)) { try { out.push(JSON.parse(l)); } catch { /* */ } }
  return out;
}
const median = (xs) => { const s = [...xs].sort((a, b) => a - b); return s.length ? s[Math.floor((s.length - 1) / 2)] : null; };
/** секунд на нарисованный кадр по размеру кадра, пока своей истории нет (журналы рендеров 25.11: 1280x720 0.03-0.08,
 *  3840x2160 0.30-0.36 с на кадр при шести страницах) */
const RATE_GUESS = (pixels) => (pixels <= 920000 ? 0.05 : pixels <= 2100000 ? 0.12 : 0.34);

/**
 * Сколько займёт задача по прошлым: та же команда (последние три удачных), то же семейство подписи (последние пять),
 * а для рендера с раскладкой кэша (render-blocky --cache-plan: сколько кадров рисовать) кадры к рисованию на прошлую
 * скорость этого размера кадра плюс подготовка. { seconds, how } или null.
 */
export function estimate(t, history = readHistory()) {
  // раскадровка (lib/board.mjs): несколько кадров без ролика, короткая задача; без оценки она ждала 14 минут за рендерами,
  // а смысл её — лист через минуту-две после правки плана
  if (t.stage === 'board') return { seconds: 30, how: 'раскадровка: несколько кадров без ролика' };
  if (t.stage === 'cache') return { seconds: 20, how: 'кэш: докопировать и переключить (секунды)' };
  const ok = history.filter((h) => h.code === 0 && h.seconds > 0);
  if (t.plan?.todoFrames !== undefined) {
    const [w, h] = String(t.plan.size || '').split('x').map(Number), px = (w || 1280) * (h || 720);
    const same = ok.filter((x) => x.plan?.size === t.plan.size && x.plan.todoFrames > 200);
    const rates = same.map((x) => (x.seconds - x.plan.frames * 0.012) / x.plan.todoFrames).filter((r) => r > 0).slice(-8);
    const rate = median(rates) ?? RATE_GUESS(px);
    const seconds = 8 + t.plan.frames * 0.012 + t.plan.todoFrames * rate;
    return { seconds, how: `нарисовать ${t.plan.todoFrames} кадров из ${t.plan.frames} (${t.plan.todo} планов, остальное из кэша), ${rate.toFixed(3)} с на кадр ${t.plan.size}${rates.length ? ` по ${rates.length} прошлым` : ' (прикидка: своих замеров ещё нет)'}` };
  }
  const sig = ticketSig(t);
  const exact = ok.filter((h) => h.sig === sig).slice(-3);
  if (exact.length) return { seconds: median(exact.map((h) => h.seconds)), how: `по ${exact.length} прошлым таким же` };
  const fam = labelFamily(t.label);
  const kin = ok.filter((h) => labelFamily(h.label) === fam).slice(-5);
  if (kin.length) return { seconds: median(kin.map((h) => h.seconds)), how: `по ${kin.length} прошлым похожим («${kin[kin.length - 1].label}»)` };
  return null;
}
export const minutesText = (s) => (s == null ? '?' : s < 90 ? `~${Math.max(1, Math.round(s))} с` : `~${Math.round(s / 60)} мин`);

/** короткий номер билета: время и случайный хвост */
export function newTicketId() {
  const d = new Date(), p = (n) => String(n).padStart(2, '0');
  return `g${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}-${Math.random().toString(36).slice(2, 6)}`;
}
