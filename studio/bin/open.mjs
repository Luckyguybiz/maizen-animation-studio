#!/usr/bin/env node
// Запуск студии как приложения: поднимает сервер в фоне, если порт 4747 молчит, и открывает окно Edge в режиме приложения.
//   node studio/bin/open.mjs [--no-window] [--restart] [--cpu]   (--cpu: the window draws without the graphics card)
// Сервер пишет журнал в studio/data/server.log. Окно Edge живёт со своим профилем в studio/data/edge-profile (на диске E:).
import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { STUDIO, DATA, BASE_URL, serverUp, api, ensureDirs, parseArgv } from '../lib/common.mjs';

const a = parseArgv(process.argv.slice(2), ['no-window', 'restart', 'cpu']);
ensureDirs();
const logFile = path.join(DATA, 'server.log');
const say = (s) => { try { fs.appendFileSync(path.join(DATA, 'open.log'), `${new Date().toLocaleString('ru-RU')} ${s}\n`); } catch { /* */ } console.log(s); };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

if (a.restart && await serverUp()) {
  try { const { pid } = await api('GET', '/api/ping'); process.kill(pid); say(`сервер ${pid} остановлен`); await wait(600); } catch (e) { say(`не остановил сервер: ${e.message}`); }
}

if (!(await serverUp())) {
  const out = fs.openSync(logFile, 'a');
  const child = spawn(process.execPath, [path.join(STUDIO, 'server.mjs')], { cwd: STUDIO, detached: true, windowsHide: true, stdio: ['ignore', out, out] });
  child.unref();
  say(`сервер запущен, pid ${child.pid}`);
  let up = false;
  for (let i = 0; i < 60 && !up; i++) { await wait(250); up = await serverUp(); }
  if (!up) say(`сервер не ответил за 15 с, смотрите ${logFile}`);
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
