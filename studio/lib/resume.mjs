// Работа не встаёт (список инженера 26.11.2026, п. 17, Р12: после выключения машины видеокарта стояла 233 минуты).
// Студия помнит включения машины (data/boots.jsonl) и задачи очереди, прерванные выключением (lib/gpuq.mjs,
// data/gpu/interrupted). Через 5 минут после старта студии она сама поднимает их по одной (рендер и куски черновика:
// stage render и draft; голоса, модели, слияния и опыты сама не поднимает), через ту же очередь, то есть на половине ядер
// (studio/machine.json). Машина включалась дважды за 2 часа (25.11 и 26.11 она выключалась под пиковой нагрузкой): сама
// не поднимает, сигнал владельцу; поднять после проверки: node studio/bin/gpu.mjs resume.
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { DATA, STUDIO, readJson, writeJsonAtomic } from './common.mjs';
import { INTERRUPTED, bootTime, queueState, ticketSig, changedPlan, readHistory, alive } from './gpuq.mjs';

export const BOOTS = path.join(DATA, 'boots.jsonl');
const OK_FILE = path.join(DATA, 'gpu', 'resume-ok.json');
export const RESUME_STAGES = new Set(['render', 'draft']);
export const WAIT_MS = 5 * 60000;
const TWICE_MS = 2 * 3600000;

/** включения машины, которые видела студия: [{ boot, studio }] по порядку */
export function boots() {
  try { return fs.readFileSync(BOOTS, 'utf8').trim().split('\n').map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter((x) => x && x.boot); } catch { return []; }
}
/** записать нынешнее включение машины (один раз на включение; студия зовёт при старте) */
export function noteBoot(now = Date.now()) {
  const b = bootTime(), all = boots(), last = all.at(-1);
  if (!last || Math.abs(Date.parse(last.boot) - b) > 120000) {
    // (первое включение, которое видит студия: когда она стартовала после него впервые, не известно — в замер простоя
    // оно не идёт)
    try { fs.mkdirSync(DATA, { recursive: true }); fs.appendFileSync(BOOTS, JSON.stringify({ boot: new Date(b).toISOString(), studio: new Date(now).toISOString(), ...(all.length ? {} : { known: false }) }) + '\n'); } catch { /* журнал не обязателен */ }
  }
  return resumeState(now);
}

function interrupted() {
  let names = [];
  try { names = fs.readdirSync(INTERRUPTED).filter((f) => f.endsWith('.json')); } catch { return []; }
  return names.map((n) => readJson(path.join(INTERRUPTED, n), null)).filter((t) => t && t.id).sort((a, b) => String(a.created).localeCompare(String(b.created)));
}

/** почему прерванную задачу сама не поднимает (null — поднимет) */
function whyNot(t, cur, live) {
  if (t.resumed) return 'уже поднята';
  if (!cur || Math.abs(Date.parse(t.interrupted?.boot) - Date.parse(cur.boot)) > 120000) return 'прервана при прошлых включениях';
  if (!RESUME_STAGES.has(t.stage)) return `этап ${t.stage}: сама не поднимается`;
  if (!Array.isArray(t.argv) || !t.argv.length) return 'команда не записана массивом (билет старше этой правки)';
  if (live.some((x) => ticketSig(x) === ticketSig(t))) return 'такая задача уже в очереди';
  if (t.stage === 'draft' && changedPlan(t.plans)) return 'план фильма изменился: черновик перерисует студия';
  if (t.cwd && !fs.existsSync(t.cwd)) return 'нет папки задачи';
  return null;
}

/** состояние: { boot, prevBoot, twice, allowed, due, todo: [билеты], skipped: [{ id, why }], running: pid|null } */
export function resumeState(now = Date.now()) {
  const list = boots(), cur = list.at(-1) || null, prev = list.at(-2) || null;
  const twice = !!(cur && prev && Date.parse(cur.boot) - Date.parse(prev.boot) < TWICE_MS);
  const allowed = !!cur && readJson(OK_FILE, null)?.boot === cur.boot;
  let live = [];
  try { const q = queueState({ clean: false }); live = [...q.running, ...q.waiting]; } catch { /* */ }
  const todo = [], skipped = [];
  let running = null;
  for (const t of interrupted()) {
    if (t.resumed?.pid && alive(t.resumed.pid)) running = t.resumed.pid;
    const why = whyNot(t, cur, live);
    if (why) { if (why !== 'уже поднята' && why !== 'прервана при прошлых включениях') skipped.push({ id: t.id, label: t.label, why }); } else todo.push(t);
  }
  return { boot: cur?.boot || null, prevBoot: prev?.boot || null, studioAt: cur?.studio || null, twice, allowed, todo, skipped, running };
}

/** владелец разрешил поднимать после двух включений за 2 часа (gpu.mjs resume) */
export function allowThisBoot() {
  const cur = boots().at(-1) || { boot: new Date(bootTime()).toISOString() };
  fs.mkdirSync(path.dirname(OK_FILE), { recursive: true });
  writeJsonAtomic(OK_FILE, { boot: cur.boot, at: new Date().toISOString() });
  return cur.boot;
}

/** поднять одну прерванную задачу через очередь; { id, label, pid } или null */
export function resumeOne(t) {
  const args = [path.join(STUDIO, 'bin', 'gpu.mjs'), 'run', '--session', t.session || 'Студия: после выключения', '--label', `${String(t.label || t.id).slice(0, 160)} (поднята после выключения)`,
    '--stage', t.stage, ...(t.scene ? ['--scene', t.scene] : []), ...(Number(t.weight) > 1 ? ['--weight', String(t.weight)] : []), '--', ...t.argv];
  const child = spawn(process.execPath, args, { cwd: t.cwd || process.cwd(), detached: true, windowsHide: true, stdio: 'ignore', env: { ...process.env, ...(t.env || {}) } });
  child.on('error', () => { /* не запустилась: отметка ниже уже стоит, повтора не будет */ });
  child.unref();
  const f = path.join(INTERRUPTED, `${t.id}.json`);
  try { writeJsonAtomic(f, { ...t, resumed: { at: new Date().toISOString(), pid: child.pid } }); } catch { /* */ }
  return { id: t.id, label: t.label, pid: child.pid };
}

/** простой после включения: сколько минут от включения машины до старта студии и до первой задачи очереди */
export function idleAfterBoots(since = 0) {
  // (запись истории очереди: at — конец задачи, seconds — сколько она шла)
  const hist = readHistory(5000).map((h) => Date.parse(h.at) - (Number(h.seconds) || 0) * 1000).filter(Number.isFinite).sort((a, b) => a - b);
  return boots().filter((b) => Date.parse(b.boot) >= since && b.known !== false).map((b) => {
    const boot = Date.parse(b.boot), first = hist.find((x) => x >= boot) ?? null;
    return { boot: b.boot, studioMin: Math.round((Date.parse(b.studio) - boot) / 6000) / 10, firstTaskMin: first ? Math.round((first - boot) / 6000) / 10 : null };
  });
}
