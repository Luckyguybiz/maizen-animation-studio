#!/usr/bin/env node
// Очередь видеокарты для параллельных сессий: тяжёлая задача ждёт свободного места на GPU, потом идёт через run.mjs
// (живой ход в студии, журнал, код выхода тот же). По умолчанию одно место: одна тяжёлая задача на 8 ГБ за раз.
//
//   node studio/bin/gpu.mjs run --session "Minecraft Maizen видео генератор" --label "рендер s03 черновик" [--stage render] [--scene s03]
//        [--weight 1] [--priority] [--need-vram 6] [--max-wait 120] [--ignore-foreign] [ключи run.mjs] -- <команда и её аргументы...>
//   node studio/bin/gpu.mjs status [--json]      кто идёт, кто ждёт, сколько мест
//   node studio/bin/gpu.mjs slots 2              сколько тяжёлых задач пускать сразу (по умолчанию 1)
//   node studio/bin/gpu.mjs foreign on|off       считать ли тяжёлые задачи вне очереди (рендер, голос, музыка без gpu.mjs) занятыми местами
//   node studio/bin/gpu.mjs cancel ID            снять ждущий билет (его gpu.mjs выйдет с кодом 3)
//   node studio/bin/gpu.mjs clean                убрать билеты умерших процессов
//
// Ключи run: --session ИМЯ (по умолчанию MAIZEN_SESSION, иначе «без имени»), --label ТЕКСТ (что это, видно в очереди),
// --stage (по умолчанию gpu), --scene, --weight N (сколько мест занимает, по умолчанию 1), --priority (вперёд очереди),
// --need-vram ГБ (ждать ещё и свободной видеопамяти не меньше стольких ГБ по nvidia-smi), --max-wait МИН (не дождался:
// выход с кодом 4), --ignore-foreign (не ждать чужих тяжёлых задач). Остальные ключи до -- уходят в run.mjs:
// --cwd, --out, --watch, --image, --video, --audio, --msg, --done-msg, --shot, --rate, --no-progress, --progress-re, --shell, --quiet.
import { spawn, execFile } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgv, sessionName, sendEvent, api, serverUp } from '../lib/common.mjs';
import { queueState, readConfig, writeConfig, writeTicket, removeTicket, tryAcquire, newTicketId, ensureGpuDirs, readTickets, alive } from '../lib/gpuq.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const sub = argv[0];
const say = (s) => process.stderr.write(`[gpu] ${s}\n`);
const mm = (ms) => { const s = Math.round(ms / 1000); return s >= 60 ? `${Math.floor(s / 60)} мин ${s % 60} с` : `${s} с`; };
const USAGE = `node studio/bin/gpu.mjs run --session NAME --label TEXT [--stage S] [--scene ID] [--weight N] [--priority] [--need-vram GB] [--max-wait MIN] [--ignore-foreign] [ключи run.mjs] -- COMMAND [ARGS...]
node studio/bin/gpu.mjs status [--json] | slots N | foreign on|off | cancel ID | clean`;

function describe(t) { return `${t.label || t.cmd || t.id} («${t.session}»${t.scene ? ', ' + t.scene : ''})`; }

// process.exit сразу после fetch роняет Node в Windows (UV_HANDLE_CLOSING): код выхода ставится, процесс выходит сам
async function main() {
if (!sub || sub === '--help' || sub === 'help') { console.log(USAGE); return sub ? 0 : 2; }

if (sub === 'status') {
  const q = queueState();
  if (argv.includes('--json')) { console.log(JSON.stringify(q, null, 1)); return 0; }
  console.log(`мест на видеокарте: ${q.slots}, занято очередью: ${q.used}${q.foreignCounts ? ', чужие тяжёлые задачи считаются' : ', чужие задачи не считаются'}`);
  for (const t of q.running) console.log(`  идёт   ${t.id}  ${describe(t)}  с ${new Date(t.started).toLocaleTimeString('ru-RU')}${t.childPid ? `  pid ${t.childPid}` : ''}`);
  for (const t of q.waiting) console.log(`  ждёт ${String(t.position).padStart(2)} ${t.id}  ${describe(t)}  с ${new Date(t.created).toLocaleTimeString('ru-RU')}`);
  if (!q.running.length && !q.waiting.length) console.log('  очередь пуста');
  if (await serverUp()) {
    try { const g = await api('GET', '/api/gpu'); for (const j of g.foreign || []) console.log(`  вне очереди: ${j.title} (pid ${j.pid}${j.session ? ', «' + j.session + '»' : ''})`); } catch { /* */ }
  }
  return 0;
}
if (sub === 'slots') {
  const n = Number(argv[1]);
  if (!(n >= 1 && n <= 8)) { console.error('нужно число мест от 1 до 8'); return 2; }
  const c = writeConfig({ slots: n });
  console.log(`мест на видеокарте: ${c.slots}`);
  return 0;
}
if (sub === 'foreign') {
  const v = String(argv[1] || '').toLowerCase();
  if (!['on', 'off'].includes(v)) { console.error('foreign on или foreign off'); return 2; }
  const c = writeConfig({ foreign: v === 'on' });
  console.log(c.foreign ? 'тяжёлые задачи вне очереди считаются занятыми местами' : 'задачи вне очереди не учитываются');
  return 0;
}
if (sub === 'cancel') {
  const id = argv[1];
  const t = readTickets().find((x) => x.id === id);
  if (!t) { console.error(`нет билета ${id}`); return 1; }
  if (t.state === 'running') { console.error(`${id} уже идёт: его останавливает тот, кто запустил (Ctrl+C в его окне)`); return 1; }
  removeTicket(id);
  console.log(`билет ${id} снят с очереди`);
  return 0;
}
if (sub === 'clean') {
  let n = 0;
  for (const t of readTickets()) if (!alive(t.pid)) { removeTicket(t.id); n++; }
  console.log(`убрано билетов: ${n}`);
  return 0;
}
if (sub !== 'run') { console.error(USAGE); return 2; }
return runQueued();
}

// ------------------------------------------------------------------ run
async function runQueued() {

const rest = argv.slice(1);
const sep = rest.indexOf('--');
if (sep < 0 || sep === rest.length - 1) { console.error(USAGE); return 2; }
const RUN_FLAGS = ['no-progress', 'shell', 'quiet'];
const o = parseArgv(rest.slice(0, sep), ['priority', 'ignore-foreign', ...RUN_FLAGS]);
const command = rest.slice(sep + 1);
const session = sessionName(o.session);
const stage = typeof o.stage === 'string' ? o.stage : 'gpu';
const scene = typeof o.scene === 'string' ? o.scene : undefined;
const label = typeof o.label === 'string' ? o.label : command.map((x) => path.basename(x)).join(' ').slice(0, 120);
const weight = Math.max(1, Math.min(8, Number(o.weight) || 1));
const needVram = Number(o['need-vram']) > 0 ? Number(o['need-vram']) : 0;
const maxWait = Number(o['max-wait']) > 0 ? Number(o['max-wait']) * 60000 : 0;

ensureGpuDirs();
const id = newTicketId();
const ticket = {
  id, session, label, stage, scene, weight, priority: o.priority ? 1 : 0, needVram: needVram || undefined,
  cmd: command.join(' ').slice(0, 600), cwd: typeof o.cwd === 'string' ? path.resolve(o.cwd) : process.cwd(),
  pid: process.pid, created: new Date().toISOString(), state: 'waiting',
};
writeTicket(ticket);
const waitRun = `${id}-wait`;
// ожидание идёт этапом gpu, а kind говорит, какой этап ждёт (страница эпизода относит ожидание к своему шагу)
const ev = (status, message, extra = {}) => sendEvent({ stage: 'gpu', kind: stage, session, scene, status, message, run: waitRun, label, ticket: id, source: 'agent', ...extra }).catch(() => {});

let child = null, cancelled = false;
function cleanup() { removeTicket(id); }
process.on('exit', cleanup);
const onSignal = () => {
  if (child) return;   // команда идёт: Ctrl+C получит и она (run.mjs остановит её дерево), дождёмся её выхода
  cancelled = true;
  cleanup();
  say('снято с очереди');
  process.exitCode = 130;
  ev('error', `снято с очереди: ${label}`);
};
process.on('SIGINT', onSignal);
process.on('SIGTERM', onSignal);
process.on('SIGHUP', onSignal);

/** сколько мест заняли тяжёлые задачи вне очереди (по списку процессов студии); сервер не отвечает: 0 */
async function foreignBusy() {
  if (o['ignore-foreign']) return 0;
  try { const g = await api('GET', '/api/gpu', undefined, 1500); return Number(g.foreignBusy) || 0; } catch { return 0; }
}
function freeVramGb() {
  return new Promise((resolve) => execFile('nvidia-smi', ['--query-gpu=memory.used,memory.total', '--format=csv,noheader,nounits'], { timeout: 5000, windowsHide: true }, (err, out) => {
    const m = /(\d+)\s*,\s*(\d+)/.exec(String(out || ''));
    resolve(!err && m ? (Number(m[2]) - Number(m[1])) / 1024 : null);
  }));
}

const t0 = Date.now();
let lastNote = 0, lastPos = null, announced = false;
for (;;) {
  if (cancelled) return 130;
  const busy = await foreignBusy();
  // свободная видеопамять проверяется до раздачи мест: задача не берёт место, пока памяти мало
  const free = needVram ? await freeVramGb() : null;
  const vramOk = free == null || free >= needVram;
  let r;
  try { r = await tryAcquire(id, { busyForeign: busy, vramOk, vramWhy: vramOk ? '' : `свободно ${free.toFixed(1)} ГБ видеопамяти, нужно ${needVram}` }); } catch (e) { say(e.message); r = { ok: false }; }
  if (r.gone) { say(`билет ${id} снят с очереди`); process.off('exit', cleanup); await ev('error', `снято с очереди: ${label}`); return 3; }
  if (r.ok) break;
  const ahead = (r.q?.running || []).map(describe);
  const why = r.why || (r.foreign ? `заняты задачами вне очереди: ${r.foreign}` : ahead.length ? `идёт: ${ahead.join('; ')}` : 'впереди другие задачи');
  // в консоль и в ленту: при смене места в очереди и раз в минуту, а не на каждый круг
  if (!announced || Date.now() - lastNote > 60000 || r.position !== lastPos) {
    const msg = `ждёт видеокарту: место ${r.position ?? '?'} в очереди, ${why}`;
    say(`${msg} (ждёт ${mm(Date.now() - t0)})`);
    await ev(announced ? 'progress' : 'start', `${label}: ${msg}`);
    announced = true; lastNote = Date.now(); lastPos = r.position;
  }
  if (maxWait && Date.now() - t0 > maxWait) {
    say(`не дождался места за ${mm(maxWait)}`);
    await ev('error', `${label}: не дождался видеокарты за ${mm(maxWait)}`);
    return 4;
  }
  await new Promise((res) => setTimeout(res, 1000));
  if (cancelled) return 130;
}

const waited = Date.now() - t0;
if (announced || waited > 1500) await ev('done', `${label}: место на видеокарте получено, ждал ${mm(waited)}`, { progress: 1 });
say(`место получено${waited > 1500 ? ` (ждал ${mm(waited)})` : ''}: ${label}`);

// ключи для run.mjs: всё, кроме своих
const OWN = new Set(['session', 'label', 'stage', 'scene', 'weight', 'priority', 'need-vram', 'max-wait', 'ignore-foreign', '_']);
const runArgs = [path.join(HERE, 'run.mjs'), '--session', session, '--stage', stage];
if (scene) runArgs.push('--scene', scene);
if (typeof o.msg !== 'string') runArgs.push('--msg', `${label} (видеокарта, билет ${id})`);
for (const [k, v] of Object.entries(o)) {
  if (OWN.has(k)) continue;
  if (v === true) runArgs.push(`--${k}`); else runArgs.push(`--${k}`, String(v));
}
runArgs.push('--', ...command);
child = spawn(process.execPath, runArgs, { stdio: 'inherit', env: { ...process.env, MAIZEN_GPU_TICKET: id, MAIZEN_SESSION: session } });
writeTicket({ ...ticket, state: 'running', started: new Date().toISOString(), runPid: child.pid });
return new Promise((resolve) => {
  child.on('error', (e) => { say(`не запустился run.mjs: ${e.message}`); cleanup(); resolve(127); });
  child.on('close', (code, signal) => {
    cleanup();
    say(`готово: ${label}, код ${code ?? signal}`);
    resolve(code ?? 1);
  });
});
}

process.exitCode = await main();
