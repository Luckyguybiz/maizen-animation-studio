#!/usr/bin/env node
// Запуск студии как приложения: поднимает сервер в фоне, если порт 4747 молчит, и открывает окно Edge в режиме приложения.
//   node studio/bin/open.mjs [--no-window] [--cpu]   (--cpu: the window draws without the graphics card)
//   node studio/bin/open.mjs --restart --no-window [--why "что поменялось"] [--now] [--wait-min 15]
// Перезапуск без обрыва (координатор 26.11.2026): ждёт, пока никто не смотрит ролик (до --wait-min минут, --now: не ждать),
// поднимает новый процесс целиком, и тот забирает порт у прежнего (server.mjs: STUDIO_TAKEOVER, POST /api/handoff);
// прежний дописывает начатые ответы и выходит. Сервер не отвечает, но его процесс жив (завис): новый забирает порт силой.
// Перезапускать редко, пачкой правок: каждый перезапуск с причиной пишется в studio/data/open.log.
// Сервер пишет журнал в studio/data/server.log. Окно Edge живёт со своим профилем в studio/data/edge-profile (на диске E:).
import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { STUDIO, DATA, BASE_URL, serverUp, api, ensureDirs, parseArgv, readJson } from '../lib/common.mjs';

const a = parseArgv(process.argv.slice(2), ['no-window', 'restart', 'cpu', 'now']);
ensureDirs();
const logFile = path.join(DATA, 'server.log');
const say = (s) => { try { fs.appendFileSync(path.join(DATA, 'open.log'), `${new Date().toLocaleString('ru-RU')} ${s}\n`); } catch { /* */ } console.log(s); };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const ping = async (ms = 3000) => { try { const r = await api('GET', '/api/ping', undefined, ms); return r?.name === 'maizen-studio' ? r : null; } catch { return null; } };
const alive = (pid) => { try { process.kill(pid, 0); return true; } catch { return false; } };

/** новый процесс сервера; takeover: забрать порт у прежнего ('1' — попросить, 'force' — и остановить зависший) */
function startServer(takeover = '') {
  const out = fs.openSync(logFile, 'a');
  const env = { ...process.env };
  if (takeover) env.STUDIO_TAKEOVER = takeover; else delete env.STUDIO_TAKEOVER;
  if (a.why) env.STUDIO_RESTART_WHY = String(a.why).slice(0, 120);
  const child = spawn(process.execPath, [path.join(STUDIO, 'server.mjs')], { cwd: STUDIO, detached: true, windowsHide: true, stdio: ['ignore', out, out], env });
  child.unref();
  return child.pid;
}
/** ждать, пока порт отвечает новым процессом (не прежним) */
async function waitNew(oldPid, ms = 40000) {
  const t0 = Date.now();
  for (;;) {
    const r = await ping(1500);
    if (r && r.pid !== oldPid && r.serving !== false) return { r, ms: Date.now() - t0 };
    if (Date.now() - t0 > ms) return { r: null, ms: Date.now() - t0 };
    await wait(250);
  }
}

let cur = await ping(3000);
if (a.restart && cur) {
  // никто не смотрит ролик: ни открытого потока ролика, ни запроса ролика за минуту
  const cap = (Number(a['wait-min']) || 15) * 60000, t0 = Date.now();
  let told = false;
  while (!a.now && cur?.watch?.watching && Date.now() - t0 < cap) {
    if (!told) { say(`перезапуск ждёт: смотрят ролик (потоков ${cur.watch.streams}, последний запрос ${cur.watch.lastVideoSec ?? '?'} с назад); не дольше ${cap < 60000 ? `${Math.round(cap / 1000)} с` : `${Math.round(cap / 60000)} мин`}, без ожидания: --now`); told = true; }
    await wait(3000);
    cur = (await ping(3000)) || cur;
  }
  if (told) say(`дождался ${Math.round((Date.now() - t0) / 1000)} с${cur?.watch?.watching ? ': всё ещё смотрят, прежний процесс доиграет начатый ролик' : ''}`);
  const pid = startServer('1');
  say(`перезапуск${a.why ? ` (${a.why})` : ''}: новый процесс ${pid} забирает порт у ${cur.pid}`);
  const { r, ms } = await waitNew(cur.pid);
  if (r) say(`сервер ${r.pid} отвечает через ${(ms / 1000).toFixed(1)} с; прежний ${cur.pid} дописывает начатое и выходит`);
  else say(`новый сервер не ответил за ${Math.round(ms / 1000)} с, смотрите ${logFile}`);
} else if (!cur) {
  // порт молчит. Процесс прежнего сервера жив (data/server.json) — он завис или занят: новый забирает порт силой
  const was = readJson(path.join(DATA, 'server.json'), null);
  const hung = was?.pid && alive(was.pid);
  const pid = startServer(hung ? 'force' : '');
  say(hung ? `сервер ${was.pid} жив, но не отвечает: новый процесс ${pid} забирает порт (попросит, не отдаст за 8 с — остановит)` : `сервер запущен, pid ${pid}`);
  const { r, ms } = await waitNew(hung ? was.pid : -1, 45000);
  if (!r) say(`сервер не ответил за ${Math.round(ms / 1000)} с, смотрите ${logFile}`);
  else if (hung) say(`сервер ${r.pid} отвечает через ${(ms / 1000).toFixed(1)} с`);
} else say(`сервер уже работает: ${BASE_URL}`);

// без process.exit: после fetch он роняет Node в Windows (UV_HANDLE_CLOSING)
if (!a['no-window']) openWindow();

function openWindow() {

function findEdge() {
  const c = [
    path.join(process.env['ProgramFiles(x86)'] || 'C:\\Program Files (x86)', 'Microsoft\\Edge\\Application\\msedge.exe'),
    path.join(process.env.ProgramFiles || 'C:\\Program Files', 'Microsoft\\Edge\\Application\\msedge.exe'),
    path.join(process.env.LOCALAPPDATA || '', 'Microsoft\\Edge\\Application\\msedge.exe'),
  ];
  for (const f of c) if (fs.existsSync(f)) return f;
  try {
    const r = execFileSync('reg', ['query', 'HKLM\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\App Paths\\msedge.exe', '/ve'], { encoding: 'utf8', windowsHide: true });
    const m = /REG_SZ\s+(.+msedge\.exe)/i.exec(r);
    if (m && fs.existsSync(m[1].trim())) return m[1].trim();
  } catch { /* */ }
  return null;
}

// the watch of the local models (studio/bin/ai-watch.mjs): the critic on every new video of a scene or piece of the
// film, the reading of changed lines; `start` does nothing when it already runs
try {
  const w = path.join(STUDIO, 'bin', 'ai-watch.mjs');
  if (fs.existsSync(w)) spawn(process.execPath, [w, 'start'], { cwd: path.dirname(STUDIO), detached: true, windowsHide: true, stdio: 'ignore' }).unref();
} catch { /* the studio works without it */ }
// the outside address of the review site (studio/bin/tunnel.mjs): while the owner has it on (data/tunnel.json), its
// forward to the owner's server is kept up; `start` does nothing when it already runs
try {
  const t = path.join(STUDIO, 'bin', 'tunnel.mjs');
  if (fs.existsSync(t) && fs.existsSync(path.join(DATA, 'tunnel.json'))) spawn(process.execPath, [t, 'start'], { cwd: path.dirname(STUDIO), detached: true, windowsHide: true, stdio: 'ignore' }).unref();
} catch { /* the studio works without it */ }

const url = `${BASE_URL}/`;
const edge = findEdge();
if (edge) {
  const profile = path.join(DATA, 'edge-profile');
  // --cpu: the window draws without the graphics card (a long render holds the card at full load, and a window that
  // draws through it stands still; the panels need no card, the live stage then draws slower in software)
  const cpu = a.cpu ? ['--disable-gpu', '--disable-gpu-compositing'] : [];
  spawn(edge, [`--app=${url}`, '--window-size=1600,1000', `--user-data-dir=${profile}`, '--no-first-run', '--no-default-browser-check', '--disable-sync', ...cpu], { detached: true, stdio: 'ignore', windowsHide: false /* это и есть окно студии: его прятать нельзя */ }).unref();
  say(`окно студии: ${url}`);
} else {
  spawn('cmd.exe', ['/c', 'start', '', url], { detached: true, stdio: 'ignore', windowsHide: true }).unref();
  say(`Edge не найден, открываю браузер по умолчанию: ${url}`);
}
}
