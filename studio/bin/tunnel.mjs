#!/usr/bin/env node
// Внешний адрес сайта проверки (ворота, порт 4760): постоянный, через сервер владельца в OVH (Host lucky-vps в
// ~/.ssh/config). На сервере Caddy отдаёт https://maizen.57-128-254-111.nip.io (блок в /etc/caddy/Caddyfile, сертификат
// он получает сам) и передаёт запросы на свой порт 47600; компьютер держит на этот порт SSH-проброс своих ворот.
// На компьютер ничего не ставится. Проброс упал (перезагрузка, обрыв связи): сайт отвечает 502, пока его не поднять.
//   node studio/bin/tunnel.mjs start     поднять проброс (уже работает: не трогает), напечатать адрес
//   node studio/bin/tunnel.mjs status    адрес и жив ли проброс
//   node studio/bin/tunnel.mjs watch     держать проброс: проверять раз в минуту и поднимать заново (его запускает студия)
//   node studio/bin/tunnel.mjs stop      закрыть сайт снаружи (проброс снят, сторож остановлен)
// Сайт включён, пока есть studio/data/tunnel.json: студия при запуске (bin/open.mjs) сама запускает watch.
import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { DATA } from '../lib/common.mjs';
import { GATE_PORT } from '../lib/gate.mjs';

const HOST = process.env.STUDIO_TUNNEL_HOST || 'lucky-vps';
const REMOTE_PORT = Number(process.env.STUDIO_TUNNEL_PORT) || 47600;
export const SITE_URL = process.env.STUDIO_SITE_URL || 'https://maizen.57-128-254-111.nip.io';
const STATE = path.join(DATA, 'tunnel.json');
const cmd = process.argv[2];
const alive = (pid) => { if (!pid) return false; try { process.kill(pid, 0); return true; } catch { return false; } };
const saved = () => { try { return JSON.parse(fs.readFileSync(STATE, 'utf8')); } catch { return {}; } };
const save = (o) => { fs.mkdirSync(DATA, { recursive: true }); fs.writeFileSync(STATE, JSON.stringify({ ...saved(), ...o }, null, 1)); };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
/** процессы ssh этого проброса (по их строке запуска: у ssh из Git номер процесса не тот, что вернул запуск) */
function forwardPids() {
  const mark = `${REMOTE_PORT}:127.0.0.1:${GATE_PORT}`;
  try {
    if (process.platform === 'win32') {
      const out = execFileSync('powershell', ['-NoProfile', '-Command', `Get-CimInstance Win32_Process -Filter "Name='ssh.exe'" | Where-Object { $_.CommandLine -like '*${mark}*' } | ForEach-Object { $_.ProcessId }`], { encoding: 'utf8', windowsHide: true });
      return out.split(/\s+/).map(Number).filter((n) => n > 0);
    }
    return execFileSync('pgrep', ['-f', mark], { encoding: 'utf8' }).split(/\s+/).map(Number).filter((n) => n > 0);
  } catch { return []; }
}
const killForward = () => { for (const pid of forwardPids()) { try { process.kill(pid); } catch { /* */ } } };

/** сайт отвечает снаружи страницей входа ворот? (502: сервер жив, проброса нет) */
async function siteUp() {
  try { const r = await fetch(`${SITE_URL}/login`, { redirect: 'manual', signal: AbortSignal.timeout(12000) }); return r.status === 200; } catch { return false; }
}
function startForward() {
  fs.mkdirSync(path.join(DATA, 'logs'), { recursive: true });
  const log = fs.openSync(path.join(DATA, 'logs', 'tunnel-ssh.log'), 'a');
  const child = spawn('ssh', ['-N', '-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15', '-o', 'ServerAliveInterval=30', '-o', 'ServerAliveCountMax=3', '-o', 'ExitOnForwardFailure=yes',
    '-R', `127.0.0.1:${REMOTE_PORT}:127.0.0.1:${GATE_PORT}`, HOST], { detached: true, stdio: ['ignore', log, log], windowsHide: true });
  child.unref();
  save({ pid: child.pid, started: new Date().toISOString() });
  return child.pid;
}
async function ensure() {
  if (await siteUp()) return true;
  killForward(); await wait(1500);   // проброс висит, а сайт не отвечает: заново
  startForward();
  for (let i = 0; i < 8; i++) { await wait(2500); if (await siteUp()) return true; }
  return false;
}

if (cmd === 'status') {
  const s = saved(), up = await siteUp();
  console.log(`сайт: ${SITE_URL}`);
  console.log(up ? 'снаружи открывается' : s.pid ? 'снаружи НЕ открывается: проброс упал или студия не запущена (node studio/bin/tunnel.mjs start)' : 'снаружи закрыт (включить: node studio/bin/tunnel.mjs start)');
  const fp = forwardPids();
  console.log(`проброс: ${fp.length ? `pid ${fp.join(', ')}` : 'нет'}, сторож: ${alive(s.watch) ? `pid ${s.watch}` : 'нет'}`);
} else if (cmd === 'start') {
  const ok = await ensure();
  if (!alive(saved().watch)) {
    const w = spawn(process.execPath, [process.argv[1], 'watch'], { detached: true, stdio: 'ignore', windowsHide: true });
    w.unref();
    save({ watch: w.pid });
  }
  console.log(ok ? `сайт: ${SITE_URL}` : `проброс не поднялся: работает ли студия (ворота на порту ${GATE_PORT}) и есть ли связь с сервером? журнал: studio/data/logs/tunnel-ssh.log`);
  if (!ok) process.exitCode = 1;
} else if (cmd === 'watch') {
  save({ watch: process.pid });
  for (;;) {
    if (!fs.existsSync(STATE)) break;                 // stop убрал файл: сайт выключен
    if (saved().watch !== process.pid) break;         // запущен другой сторож
    try { await ensure(); } catch { /* в следующий раз */ }
    await wait(60000);
  }
} else if (cmd === 'stop') {
  const s = saved();
  try { fs.unlinkSync(STATE); } catch { /* */ }
  if (alive(s.watch)) { try { process.kill(s.watch); } catch { /* */ } }
  killForward();
  try { execFileSync('ssh', ['-o', 'BatchMode=yes', '-o', 'ConnectTimeout=12', HOST, `pkill -f "cloudflared tunnel .*127.0.0.1:${REMOTE_PORT}" || true`], { windowsHide: true }); } catch { /* */ }
  console.log(`сайт снаружи закрыт: ${SITE_URL} отвечает ошибкой 502. На этом компьютере он остаётся: http://127.0.0.1:4747/review`);
} else { console.log('node studio/bin/tunnel.mjs start | status | watch | stop'); process.exitCode = 2; }
