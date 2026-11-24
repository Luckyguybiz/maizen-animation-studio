#!/usr/bin/env node
// Внешняя ссылка на сайт проверки (ворота, порт 4760) через сервер владельца в OVH (в ~/.ssh/config: Host lucky-vps).
// Компьютер держит SSH-проброс ворот на сервер (там порт 47600, только для самого сервера), на сервере Cloudflare
// даёт адрес https://<слова>.trycloudflare.com. На компьютер ничего не ставится. Адрес живёт, пока на сервере жив
// процесс cloudflared: проброс с компьютера можно поднимать заново, адрес тот же.
//   node studio/bin/tunnel.mjs start     поднять проброс и туннель (что уже работает, не трогает), напечатать адрес
//   node studio/bin/tunnel.mjs status    адрес и что живо
//   node studio/bin/tunnel.mjs stop      закрыть сайт снаружи (туннель на сервере и проброс)
import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { DATA } from '../lib/common.mjs';
import { GATE_PORT } from '../lib/gate.mjs';

const HOST = process.env.STUDIO_TUNNEL_HOST || 'lucky-vps';
const REMOTE_PORT = Number(process.env.STUDIO_TUNNEL_PORT) || 47600;
const PID_FILE = path.join(DATA, 'tunnel.json');
const cmd = process.argv[2];
const ssh = (script) => execFileSync('ssh', ['-o', 'BatchMode=yes', '-o', 'ConnectTimeout=12', HOST, script], { encoding: 'utf8', windowsHide: true }).trim();
const alive = (pid) => { try { process.kill(pid, 0); return true; } catch { return false; } };
const saved = () => { try { return JSON.parse(fs.readFileSync(PID_FILE, 'utf8')); } catch { return {}; } };

function remote() {
  // проброс жив, если сервер достаёт страницу входа ворот; адрес из журнала cloudflared
  const out = ssh(`code=$(curl -s -m 6 -o /dev/null -w "%{http_code}" http://127.0.0.1:${REMOTE_PORT}/login); pid=$(pgrep -f "cloudflared tunnel .*127.0.0.1:${REMOTE_PORT}" | head -1); url=$(grep -o "https://[a-z0-9-]*\\.trycloudflare\\.com" ~/maizen-studio/tunnel.log 2>/dev/null | tail -1); echo "$code|$pid|$url"`);
  const [code, pid, url] = out.split('|');
  return { forward: code === '200', cloudflared: pid || null, url: pid && url ? url : null };
}

function startForward() {
  const log = fs.openSync(path.join(DATA, 'logs', 'tunnel-ssh.log'), 'a');
  const child = spawn('ssh', ['-N', '-o', 'BatchMode=yes', '-o', 'ServerAliveInterval=30', '-o', 'ServerAliveCountMax=4', '-o', 'ExitOnForwardFailure=yes',
    '-R', `127.0.0.1:${REMOTE_PORT}:127.0.0.1:${GATE_PORT}`, HOST], { detached: true, stdio: ['ignore', log, log], windowsHide: true });
  child.unref();
  fs.writeFileSync(PID_FILE, JSON.stringify({ pid: child.pid, started: new Date().toISOString() }));
  return child.pid;
}

if (cmd === 'status') {
  const r = remote(), s = saved();
  console.log(`проброс с компьютера: ${r.forward ? 'работает' : 'нет'}${s.pid ? ` (pid ${s.pid}${alive(s.pid) ? '' : ', процесс умер'})` : ''}`);
  console.log(`туннель на сервере: ${r.cloudflared ? 'работает' : 'нет'}`);
  console.log(r.url && r.forward ? `сайт: ${r.url}` : 'сайт снаружи закрыт');
} else if (cmd === 'start') {
  fs.mkdirSync(path.join(DATA, 'logs'), { recursive: true });
  let r = remote();
  if (!r.forward) { startForward(); await new Promise((res) => setTimeout(res, 5000)); r = remote(); }
  if (!r.forward) { console.error('проброс не поднялся: работает ли студия (ворота на порту ' + GATE_PORT + ')? журнал: studio/data/logs/tunnel-ssh.log'); process.exitCode = 1; }
  else {
    if (!r.cloudflared) {
      ssh(`mkdir -p ~/maizen-studio; nohup cloudflared tunnel --no-autoupdate --url http://127.0.0.1:${REMOTE_PORT} > ~/maizen-studio/tunnel.log 2>&1 & sleep 9`);
      r = remote();
    }
    console.log(r.url ? `сайт: ${r.url}` : 'туннель на сервере не дал адрес: ~/maizen-studio/tunnel.log на сервере');
    if (!r.url) process.exitCode = 1;
  }
} else if (cmd === 'stop') {
  ssh(`pkill -f "cloudflared tunnel .*127.0.0.1:${REMOTE_PORT}" || true`);
  const s = saved();
  if (s.pid && alive(s.pid)) { try { process.kill(s.pid); } catch { /* */ } }
  try { fs.unlinkSync(PID_FILE); } catch { /* */ }
  console.log('сайт снаружи закрыт (на этом компьютере он остаётся: http://127.0.0.1:4747/review)');
} else { console.log('node studio/bin/tunnel.mjs start | status | stop'); process.exitCode = 2; }
