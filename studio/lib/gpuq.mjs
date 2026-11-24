// Очередь видеокарты: одна тяжёлая задача на GPU за раз (число мест настраивается), чтобы параллельные сессии
// не забивали 8 ГБ видеопамяти. Всё в файлах studio/data/gpu: config.json (места), tickets/<id>.json (билеты),
// mutex/ (папка-замок на время раздачи мест). Билет живёт, пока жив процесс gpu.mjs, который его взял.
import fs from 'node:fs';
import path from 'node:path';
import { GPU_DIR, readJson } from './common.mjs';

export const TICKETS = path.join(GPU_DIR, 'tickets');
export const CONFIG = path.join(GPU_DIR, 'config.json');
const MUTEX = path.join(GPU_DIR, 'mutex');
export const DEFAULT_CONFIG = { slots: 1, foreign: true };

export function ensureGpuDirs() { fs.mkdirSync(TICKETS, { recursive: true }); }

export function readConfig() {
  const c = { ...DEFAULT_CONFIG, ...(readJson(CONFIG, {}) || {}) };
  c.slots = Math.max(1, Math.min(8, Math.round(Number(c.slots) || 1)));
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

/** порядок ожидания: срочные вперёд, дальше кто раньше встал */
export const byOrder = (a, b) => (Number(b.priority) || 0) - (Number(a.priority) || 0) || String(a.created).localeCompare(String(b.created));

/** очередь как её видит страница и gpu.mjs status: мёртвые билеты убираются */
export function queueState({ clean = true } = {}) {
  const cfg = readConfig();
  const all = readTickets();
  const live = [];
  for (const t of all) {
    if (alive(t.pid)) live.push(t);
    else if (clean) removeTicket(t.id);
  }
  const running = live.filter((t) => t.state === 'running').sort((a, b) => String(a.started).localeCompare(String(b.started)));
  const waiting = live.filter((t) => t.state !== 'running').sort(byOrder);
  waiting.forEach((t, i) => { t.position = i + 1; });
  const used = running.reduce((a, t) => a + (Number(t.weight) || 1), 0);
  return { slots: cfg.slots, foreignCounts: cfg.foreign, used, free: Math.max(0, cfg.slots - used), running, waiting };
}

/** замок на раздачу мест: папка создаётся атомарно; забытый замок старше 15 с снимается */
export async function withMutex(fn, timeoutMs = 20000) {
  ensureGpuDirs();
  const t0 = Date.now();
  for (;;) {
    try { fs.mkdirSync(MUTEX); break; } catch (e) {
      if (e.code !== 'EEXIST') throw e;
      try { const st = fs.statSync(MUTEX); if (Date.now() - st.mtimeMs > 15000) { fs.rmSync(MUTEX, { recursive: true, force: true }); continue; } } catch { continue; }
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
    if (!me) return { gone: true };
    if (me.state === 'running') return { ok: true, q };
    const first = q.waiting[0];
    const need = Number(me.weight) || 1;
    const foreign = q.foreignCounts ? busyForeign : 0;
    const freeNow = q.slots - q.used - foreign;
    // одна задача весом больше всех мест всё равно идёт, когда видеокарта пуста
    const fits = freeNow >= need || (q.used === 0 && foreign === 0 && need > q.slots);
    if (first?.id === id && fits && !vramOk) {
      // место есть, но мало свободной видеопамяти (например, загружена языковая модель): ждём первым, место не берём
      if (me.why !== vramWhy) { me.why = vramWhy; writeTicket(me); }
      return { ok: false, q, position: me.position, foreign, freeNow, why: vramWhy };
    }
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

/** короткий номер билета: время и случайный хвост */
export function newTicketId() {
  const d = new Date(), p = (n) => String(n).padStart(2, '0');
  return `g${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}-${Math.random().toString(36).slice(2, 6)}`;
}
