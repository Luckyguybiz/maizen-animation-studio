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
// Одна и та же задача (та же команда в той же папке), поставленная снова, пока прежняя ждёт, заменяет прежнюю и встаёт
// на её место: прежний gpu.mjs выходит с кодом 3 и говорит, кем заменён. План, который рисует ждущая задача (аргумент
// .json с полем shots или --plan ФАЙЛ[,ФАЙЛ]), изменился, пока она ждала: билет снимается сам, gpu.mjs выходит с кодом 8
// и называет план (рисовать его прежнюю версию незачем, поставь заново). Перед постановкой gpu.mjs говорит, сколько
// займёт задача по прошлым таким же (studio/data/gpu/history.jsonl) и сколько ждать впереди; рендер render-blocky,
// пока ждёт, раскладывает план по кэшу (--cache-plan) и уточняет: сколько кадров рисовать, остальное из кэша.
//
// Ключи run: --session ИМЯ (по умолчанию MAIZEN_SESSION, иначе «без имени»), --label ТЕКСТ (что это, видно в очереди),
// --stage (по умолчанию gpu), --scene, --weight N (сколько мест занимает, по умолчанию 1), --priority (вперёд очереди),
// --need-vram ГБ (ждать ещё и свободной видеопамяти не меньше стольких ГБ по nvidia-smi), --max-wait МИН (не дождался:
// выход с кодом 4), --ignore-foreign (не ждать чужих тяжёлых задач). Остальные ключи до -- уходят в run.mjs:
// --cwd, --out, --watch, --image, --video, --audio, --msg, --done-msg, --shot, --rate, --no-progress, --progress-re, --shell, --quiet.
import { spawn, execFile } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgv, sessionName, sendEvent, api, serverUp, readJson, DATA } from '../lib/common.mjs';
import { queueState, readConfig, writeConfig, writeTicket, removeTicket, tryAcquire, newTicketId, ensureGpuDirs, readTickets, alive,
  enqueue, ticketSig, planFilesOf, changedPlan, markGone, appendHistory, estimate, minutesText, readHistory, updateTicket, dropTicket } from '../lib/gpuq.mjs';

import { limitSelf, limitTree, heavyOutside, cpuCores } from '../lib/machine.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const argv = process.argv.slice(2);
const sub = argv[0];
const say = (s) => process.stderr.write(`[gpu] ${s}\n`);
const mm = (ms) => { const s = Math.round(ms / 1000); return s >= 60 ? `${Math.floor(s / 60)} мин ${s % 60} с` : `${s} с`; };
const USAGE = `node studio/bin/gpu.mjs run --session NAME --label TEXT [--stage S] [--scene ID] [--weight N] [--priority] [--need-vram GB] [--max-wait MIN] [--ignore-foreign] [ключи run.mjs] -- COMMAND [ARGS...]
node studio/bin/gpu.mjs status [--json] | limit [--outside] | slots N | foreign on|off | cancel ID | clean | history [--seed] | interrupted | resume`;
const tasks = (n) => (n % 10 === 1 && n % 100 !== 11 ? 'задача' : [2, 3, 4].includes(n % 10) && ![12, 13, 14].includes(n % 100) ? 'задачи' : 'задач');

function describe(t) { return `${t.label || t.cmd || t.id} («${t.session}»${t.scene ? ', ' + t.scene : ''})`; }

// process.exit сразу после fetch роняет Node в Windows (UV_HANDLE_CLOSING): код выхода ставится, процесс выходит сам
async function main() {
if (!sub || sub === '--help' || sub === 'help') { console.log(USAGE); return sub ? 0 : 2; }

if (sub === 'status') {
  const q = queueState();
  if (argv.includes('--json')) { console.log(JSON.stringify(q, null, 1)); return 0; }
  console.log(`мест на видеокарте: ${q.slots}, занято очередью: ${q.used}${q.foreignCounts ? ', чужие тяжёлые задачи считаются' : ', чужие задачи не считаются'}`);
  const est = (t) => (t.estimate?.seconds != null ? `, займёт ${minutesText(t.estimate.seconds)}` : '');
  for (const t of q.running) console.log(`  идёт   ${t.id}  ${describe(t)}  с ${new Date(t.started).toLocaleTimeString('ru-RU')}${est(t)}${t.childPid ? `  pid ${t.childPid}` : ''}`);
  for (const t of q.waiting) console.log(`  ждёт ${String(t.position).padStart(2)} ${t.id}  ${describe(t)}  с ${new Date(t.created).toLocaleTimeString('ru-RU')}${est(t)}`);
  if (!q.running.length && !q.waiting.length) console.log('  очередь пуста');
  if (await serverUp()) {
    try { const g = await api('GET', '/api/gpu'); for (const j of g.foreign || []) console.log(`  вне очереди: ${j.title} (pid ${j.pid}${j.session ? ', «' + j.session + '»' : ''})`); } catch { /* */ }
  }
  // тяжёлое мимо очереди (studio/machine.json, outside): одна тяжёлая задача на машину, и та через очередь
  if (!argv.includes('--fast')) {
    const managed = new Set([...q.running, ...q.waiting].flatMap((t) => [t.pid, t.runPid, t.childPid]).filter(Boolean).map(Number));
    for (const h of heavyOutside(managed)) console.log(`  МИМО ОЧЕРЕДИ, ${h.percent}% процессора: ${h.name} pid ${h.pid} (${h.procs} проц.): ${h.cmd.slice(-120)}`);
  }
  return 0;
}
if (sub === 'limit') {
  // ограничить уже идущие задачи очереди (стартовали до ограничения) и, с --outside, тяжёлое мимо очереди: те же ядра
  // и приоритет, что получает каждая новая задача (studio/machine.json)
  const q = queueState(), cores = cpuCores();
  const roots = q.running.flatMap((t) => [t.pid, t.runPid, t.childPid]).filter(Boolean).map(Number);
  const managed = new Set([...q.running, ...q.waiting].flatMap((t) => [t.pid, t.runPid, t.childPid]).filter(Boolean).map(Number));
  const outside = argv.includes('--outside') ? heavyOutside(managed) : [];
  const n = limitTree([...roots, ...outside.map((h) => h.pid)]);
  console.log(`ограничено процессов: ${n} (ядра ${cores[0]}-${cores[cores.length - 1]}, ${cores.length} шт.); задач очереди ${q.running.length}${outside.length ? `, мимо очереди ${outside.length}: ${outside.map((h) => `${h.name} pid ${h.pid} ${h.percent}%`).join(', ')}` : ''}`);
  return 0;
}
if (sub === 'slots') {
  const n = Number(argv[1]);
  if (!(n >= 1 && n <= 8)) { console.error('нужно число мест от 1 до 8'); return 2; }
  const c = writeConfig({ slots: n });
  console.log(`мест на видеокарте: ${c.slots}`);
  return 0;
}
// задачи, прерванные выключением машины (lib/resume.mjs): список и «поднимать» после двух включений за 2 часа
if (sub === 'interrupted' || sub === 'resume') {
  const R = await import('../lib/resume.mjs');
  if (sub === 'resume') { const b = R.allowThisBoot(); console.log(`прерванные задачи этого включения (${new Date(b).toLocaleString('ru-RU')}) студия поднимет сама по одной, через минуту`); }
  const st = R.resumeState();
  console.log(`включение машины: ${st.boot ? new Date(st.boot).toLocaleString('ru-RU') : 'студия его не видела'}${st.twice ? `; прошлое: ${new Date(st.prevBoot).toLocaleString('ru-RU')} (два включения за 2 часа${st.allowed ? ', поднимать разрешено' : ': сама не поднимает'})` : ''}`);
  console.log(`поднимет: ${st.todo.length}${st.running ? `; идёт поднятая (pid ${st.running})` : ''}`);
  for (const t of st.todo) console.log(`  ${t.id} «${t.session}» ${t.stage}: ${t.label}`);
  for (const x of st.skipped) console.log(`  не поднимет ${x.id}: ${x.label} — ${x.why}`);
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
  markGone(id, `снят командой gpu.mjs cancel${process.env.MAIZEN_SESSION ? ` («${process.env.MAIZEN_SESSION}»)` : ''}`);
  console.log(`билет ${id} снят с очереди`);
  return 0;
}
if (sub === 'clean') {
  let n = 0;
  for (const t of readTickets()) if (!alive(t.pid)) { removeTicket(t.id); n++; }
  console.log(`убрано билетов: ${n}`);
  return 0;
}
if (sub === 'history') {
  // --seed: прошлые рендеры render-blocky из журналов студии (studio/data/logs: папка, команда, секунды, отчёт рендера) в
  // историю очереди, чтобы оценка «займёт ~N мин» была с первого дня; уже засеянные журналы не повторяются
  const { HISTORY } = await import('../lib/gpuq.mjs');
  const { DATA } = await import('../lib/common.mjs');
  if (argv.includes('--seed')) {
    const have = new Set(readHistory(100000).map((h) => h.log).filter(Boolean));
    const dir = path.join(DATA, 'logs');
    let n = 0;
    for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.log')).sort()) {
      if (have.has(f)) continue;
      let text = '';
      try { text = fs.readFileSync(path.join(dir, f), 'utf8'); } catch { continue; }
      const cmd = /^# cmd: (.*)$/m.exec(text)?.[1] || '', cwd = /^# cwd: (.*)$/m.exec(text)?.[1] || '';
      const end = /^# exit: (\d+)\s+seconds: ([\d.]+)\s+end: (\S+)/m.exec(text);
      if (!end || !/render-blocky\.ts/.test(cmd) || /--(check|stills|sizes|frame|cache-plan)\b/.test(cmd)) continue;
      let rep = null;
      for (let i = text.indexOf('{\n'); i >= 0; i = text.indexOf('{\n', i + 1)) {
        const j = text.indexOf('\n}', i);
        try { const x = JSON.parse(text.slice(i, j + 2)); if (x && x.cached !== undefined && x.frames) rep = x; } catch { /* */ }
      }
      if (!rep) continue;
      const todoFrames = Math.round(rep.frames * (rep.drawn / Math.max(1, rep.shots)));
      appendHistory({
        at: end[3], id: f.replace(/\.log$/, ''), log: f, session: /^# session: (.*)$/m.exec(text)?.[1] || '', label: path.basename(f, '.log'), stage: /^# stage: (\S+)/m.exec(text)?.[1] || '',
        sig: ticketSig({ cwd, cmd: cmd.replace(/"/g, '') }), seconds: Number(end[2]), code: Number(end[1]), seeded: true,
        plan: { size: rep.size, frames: rep.frames, shots: rep.shots, todo: rep.drawn, todoFrames },
      });
      n++;
    }
    console.log(`в историю очереди добавлено прошлых рендеров: ${n} (${HISTORY})`);
    return 0;
  }
  const h = readHistory();
  const bySize = new Map();
  for (const x of h.filter((x) => x.code === 0 && x.plan?.todoFrames > 200)) {
    const r = (x.seconds - x.plan.frames * 0.012) / x.plan.todoFrames;
    if (r > 0) bySize.set(x.plan.size, [...(bySize.get(x.plan.size) || []), r]);
  }
  console.log(`задач в истории очереди: ${h.length}`);
  for (const [size, rs] of bySize) { rs.sort((a, b) => a - b); console.log(`  ${size}: ${rs[Math.floor((rs.length - 1) / 2)].toFixed(3)} с на нарисованный кадр (медиана ${rs.length} рендеров)`); }
  for (const x of h.slice(-8)) console.log(`  ${x.at?.slice(0, 16)} ${x.label} («${x.session}»): ${minutesText(x.seconds)}, код ${x.code}${x.estimate ? `, оценка была ${minutesText(x.estimate)}` : ''}`);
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
// переданные сессии правки печатаются здесь же: сессия зовёт очередь и так (Р16)
try { await (await import('../lib/noteflow.mjs')).tellHanded(session); } catch { /* правки не прочитались */ }
// ворота монтажа открыты (lib/montagegate.mjs, п. 23): монтажёру один раз, в его же команде
try { const { sessionRole } = await import('../lib/roles.mjs'); (await import('../lib/montagegate.mjs')).tellEditor(session, sessionRole(session)?.role || null); } catch { /* */ }
// MAIZEN_GPU_STAGE: этап для всех задач процесса и его детей (студия запускает так перерисовку черновика эпизода сама:
// render-film.py ставит куски этапом auto, и они идут после всех задач сессий; lib/rerender.mjs)
const stage = process.env.MAIZEN_GPU_STAGE || (typeof o.stage === 'string' ? o.stage : 'gpu');
const scene = typeof o.scene === 'string' ? o.scene : undefined;
const label = typeof o.label === 'string' ? o.label : command.map((x) => path.basename(x)).join(' ').slice(0, 120);
const weight = Math.max(1, Math.min(8, Number(o.weight) || 1));
const needVram = Number(o['need-vram']) > 0 ? Number(o['need-vram']) : 0;
const maxWait = Number(o['max-wait']) > 0 ? Number(o['max-wait']) * 60000 : 0;

ensureGpuDirs();
// переменные, с которыми задача поднимется после выключения (белый список: никаких токенов и ключей)
const RESUME_ENV = ['SANCHO_SEGMENTS', 'SANCHO_STILLS', 'SANCHO_NO_TALK', 'MAIZEN_GPU_STAGE', 'MAIZEN_FIX_DIR', 'MAIZEN_SCENES_DIR', 'MAIZEN_ENGINE', 'STUDIO_SERIES_DIR', 'STUDIO_DATA_DIR', 'STUDIO_VOICE_DIR'];
const id = newTicketId();
const cwd = typeof o.cwd === 'string' ? path.resolve(o.cwd) : process.cwd();
const explicitPlans = typeof o.plan === 'string' ? o.plan.split(',').filter(Boolean) : [];
let ticket = {
  id, session, label, stage, scene, weight, priority: o.priority ? 1 : 0, needVram: needVram || undefined,
  cmd: command.join(' ').slice(0, 600), cwd,
  // команда массивом и переменные движка и студии: по ним студия поднимет задачу, прерванную выключением (lib/resume.mjs)
  argv: command.length <= 80 && command.every((x) => String(x).length <= 1000) ? command : undefined,
  // (только известные переменные рендера: в окружении сессий бывают токены, им в файлах билетов не место)
  env: Object.fromEntries(RESUME_ENV.filter((k) => process.env[k] != null && process.env[k] !== '').map((k) => [k, String(process.env[k]).slice(0, 500)])),
  pid: process.pid, created: new Date().toISOString(), state: 'waiting',
  plans: planFilesOf(command, cwd, explicitPlans),
};
const history = readHistory();
{
  const e = estimate(ticket, history);
  if (e) ticket.estimate = { seconds: Math.round(e.seconds), how: e.how };
}
const put = await enqueue(ticket);
ticket = put.ticket;
for (const t of put.replaced) say(`заменил ждавший билет ${t.id} той же задачи («${t.session}», с ${new Date(t.created).toLocaleTimeString('ru-RU')}): встал на его место`);
for (const t of put.running) say(`такая же задача уже идёт: билет ${t.id} («${t.session}») с ${new Date(t.started).toLocaleTimeString('ru-RU')}; эта встанет после неё`);
{
  // сколько займёт эта и сколько ждать: идущие (их оценка минус прошедшее) и ждущие впереди
  const q = queueState();
  const left = (t) => Math.max(0, (t.estimate?.seconds ?? 0) - (t.started ? (Date.now() - Date.parse(t.started)) / 1000 : 0));
  const before = [...q.running, ...q.waiting.filter((t) => t.position < (q.waiting.find((x) => x.id === id)?.position ?? Infinity))];
  const unknown = before.filter((t) => t.estimate?.seconds == null).length;
  const wait = before.reduce((s, t) => s + left(t), 0);
  say(`${ticket.estimate ? `займёт ${minutesText(ticket.estimate.seconds)} (${ticket.estimate.how})` : 'сколько займёт, неизвестно: такой задачи в истории очереди ещё не было'}` +
    `${before.length ? `; впереди ${before.length} ${tasks(before.length)}${wait ? `, ~${minutesText(wait).replace('~', '')}` : ''}${unknown ? ` (у ${unknown} без оценки)` : ''}` : '; очередь свободна'}`);
}
if (ticket.plans.length) say(`план${ticket.plans.length > 1 ? 'ы' : ''} под присмотром: ${ticket.plans.map((p) => path.basename(path.dirname(p.file)) + '/' + path.basename(p.file)).join(', ')} (изменится, пока ждёт: билет снимется сам)`);
// рендер render-blocky, пока ждёт: раскладка плана по кэшу (что рисовать, что взять готовым) уточняет оценку
const blocky = command.findIndex((x) => /render-blocky\.ts$/i.test(x));
// (only an engine that knows --cache-plan: an older one takes the key for nothing and would draw the video outside the
// queue into the very file the ticket is to write)
const knowsPlan = (tool) => { try { return fs.readFileSync(path.resolve(cwd, tool), 'utf8').includes("'--cache-plan'"); } catch { return false; } };
if (blocky >= 0 && !command.some((x) => ['--check', '--stills', '--sizes', '--frame', '--cache-plan'].includes(x)) && knowsPlan(command[blocky])) {
  const cp = spawn(process.execPath, [...command.slice(blocky), '--cache-plan'], { cwd, windowsHide: true, stdio: ['ignore', 'pipe', 'ignore'] });
  let text = '';
  cp.stdout.on('data', (d) => { text += d; });
  cp.on('close', async (code) => {
    if (code !== 0) return;
    try {
      const j = JSON.parse(text.slice(text.indexOf('{'), text.lastIndexOf('}') + 1));
      const plan = { size: j.size, frames: j.frames, shots: j.shots, todo: j.todo, todoFrames: j.todoFrames };
      const e = estimate({ ...ticket, plan }, history);
      ticket = { ...ticket, plan, estimate: { seconds: Math.round(e.seconds), how: e.how } };
      if (await updateTicket(id, { plan, estimate: ticket.estimate })) say(`уточнено по кэшу: займёт ${minutesText(e.seconds)} (${e.how})`);
    } catch { /* старый движок без --cache-plan: оценка остаётся по истории */ }
  });
  process.on('exit', () => { try { cp.kill(); } catch { /* */ } });
}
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
let lastNote = 0, lastPos = null, announced = false, lastPlanCheck = Date.now(), lastIdleCheck = 0;
for (;;) {
  if (cancelled) return 130;
  const busy = await foreignBusy();
  // свободная видеопамять проверяется до раздачи мест: задача не берёт место, пока памяти мало
  const free = needVram ? await freeVramGb() : null;
  const vramOk = free == null || free >= needVram;
  let r;
  try { r = await tryAcquire(id, { busyForeign: busy, vramOk, vramWhy: vramOk ? '' : `свободно ${free.toFixed(1)} ГБ видеопамяти, нужно ${needVram}` }); } catch (e) { say(e.message); r = { ok: false }; }
  if (r.gone) { say(`билет ${id} снят с очереди${r.why ? `: ${r.why}` : ''}`); process.off('exit', cleanup); await ev('error', `снято с очереди: ${label}${r.why ? ` (${r.why})` : ''}`); return 3; }
  if (r.ok) break;
  // первый в очереди ждёт видеопамяти, задач очереди на карте нет, а её держит языковая модель, оставленная в памяти
  // (ai.mjs up или --keep) и не спрошенная дольше 3 минут: модель выгружается (25.11.2026: модель с --keep держала
  // 5,8 ГБ, и очередь стояла 17 минут при свободном месте)
  if (!vramOk && r.why && !(r.q?.running || []).length && Date.now() - lastIdleCheck > 15000) {
    lastIdleCheck = Date.now();
    const s = readJson(path.join(DATA, 'ai-server.json'), null);
    const idleMs = s ? Date.now() - Date.parse(s.lastUsed || s.started) : 0;
    if (s && alive(s.pid) && idleMs > 3 * 60000) {
      say(`видеопамять держит модель ${s.id}${s.owner ? ` («${s.owner}»)` : ''}, без запросов ${mm(idleMs)}: выгружаю её для задач очереди`);
      await new Promise((res) => execFile(process.execPath, [path.join(HERE, 'ai.mjs'), 'down'], { windowsHide: true, timeout: 60000 }, () => res()));
      await ev('progress', `${label}: выгружена простаивающая модель ${s.id}, держала видеопамять`);
    }
  }
  // план, который эта задача нарисует, изменился, пока она ждала: её прежняя версия никому не нужна
  if (ticket.plans.length && Date.now() - lastPlanCheck > 5000) {
    lastPlanCheck = Date.now();
    const ch = changedPlan(ticket.plans);
    if (ch) {
      const why = `план ${path.basename(path.dirname(ch.file))}/${path.basename(ch.file)} изменён после постановки в очередь (${new Date(ticket.created).toLocaleTimeString('ru-RU')}): эта задача нарисовала бы его прежнюю версию, поставь её заново`;
      if (await dropTicket(id, why, { plan: ch.file })) {
        process.off('exit', cleanup);
        say(`билет ${id} снят: ${why}`);
        await ev('error', `${label}: снято с очереди, ${why}`);
        return 8;
      }
    }
  }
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
const OWN = new Set(['session', 'label', 'stage', 'scene', 'weight', 'priority', 'need-vram', 'max-wait', 'ignore-foreign', 'plan', '_']);
const runArgs = [path.join(HERE, 'run.mjs'), '--session', session, '--stage', stage];
if (scene) runArgs.push('--scene', scene);
if (typeof o.msg !== 'string') runArgs.push('--msg', `${label} (видеокарта, билет ${id})`);
for (const [k, v] of Object.entries(o)) {
  if (OWN.has(k)) continue;
  if (v === true) runArgs.push(`--${k}`); else runArgs.push(`--${k}`, String(v));
}
runArgs.push('--', ...command);
// ограничение нагрузки (studio/machine.json): задача и всё, что она запустит (рендер, Chrome, ffmpeg, модель), идут на
// части ядер с пониженным приоритетом; потомки наследуют это от этого процесса (26.11.2026: компьютер дважды резко
// выключился под пиковой нагрузкой)
say(limitSelf());
const tRun = Date.now();
// (SANCHO_HEAVY_SLOTS: замок тяжёлой задачи в самом движке пускает столько рендеров, сколько мест у очереди сейчас.
// Без этого второй рендер, которому очередь дала место, ждал замка движка и только держал место: 26.11.2026, два
// места, а рисовался один ролик)
const heavySlots = (() => { try { return Math.max(1, Number(readConfig().slots) || 1); } catch { return 1; } })();
child = spawn(process.execPath, runArgs, { stdio: 'inherit', windowsHide: true, env: { ...process.env, MAIZEN_GPU_TICKET: id, MAIZEN_SESSION: session, SANCHO_HEAVY_SLOTS: String(heavySlots) } });
await updateTicket(id, { state: 'running', started: new Date().toISOString(), runPid: child.pid });
return new Promise((resolve) => {
  child.on('error', (e) => { say(`не запустился run.mjs: ${e.message}`); cleanup(); resolve(127); });
  child.on('close', (code, signal) => {
    cleanup();
    appendHistory({
      at: new Date().toISOString(), id, session, label, stage, scene, sig: ticketSig(ticket),
      seconds: Math.round((Date.now() - tRun) / 100) / 10, waited: Math.round(waited / 1000), code: code ?? -1,
      ...(ticket.plan ? { plan: ticket.plan } : {}), ...(ticket.estimate ? { estimate: ticket.estimate.seconds } : {}),
    });
    say(`готово: ${label}, код ${code ?? signal}`);
    resolve(code ?? 1);
  });
});
}

process.exitCode = await main();
