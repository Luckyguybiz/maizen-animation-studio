#!/usr/bin/env node
// Внешний адрес сайта проверки (ворота, порт 4760): постоянный, через сервер владельца в OVH (Host lucky-vps в
// ~/.ssh/config). На сервере Caddy отдаёт https://maizen.57-128-254-111.nip.io (блок в /etc/caddy/Caddyfile, сертификат
// он получает сам) и передаёт запросы на свой порт 47600; компьютер держит на этот порт SSH-проброс своих ворот.
// На компьютер ничего не ставится. Проброс упал (перезагрузка, обрыв связи): сайт отвечает 502, пока его не поднять.
//   node studio/bin/tunnel.mjs start     поднять проброс (уже работает: не трогает) и сторожа, напечатать адрес
//   node studio/bin/tunnel.mjs status    адрес, жив ли проброс и сторож, что на сервере, последние записи журнала
//   node studio/bin/tunnel.mjs log [N]   журнал сторожа (последние N записей, по умолчанию 30)
//   node studio/bin/tunnel.mjs watch     держать сайт открытым (его запускает студия; руками не нужно)
//   node studio/bin/tunnel.mjs rewatch   перезапустить сторожа (после правки этого файла), проброс не трогает
//   node studio/bin/tunnel.mjs stop      закрыть сайт снаружи (проброс снят, сторож остановлен)
// Сайт включён, пока есть studio/data/tunnel.json: студия при запуске (bin/open.mjs) сама запускает start.
//
// Сторож (урок 25.11.2026: сайт снаружи упал около 19:25, сторож был жив и ничего не записал; он проверял раз в минуту,
// журнала не вёл и не отличал упавший проброс от остановленной студии) раз в 20 секунд открывает сайт СНАРУЖИ, по его
// внешнему адресу. Не открылся:
//   ворота на этом компьютере отвечают -> упал проброс: снимает его, освобождает порт на сервере от зависшей сессии и
//     поднимает заново (сайт возвращается меньше чем за минуту);
//   ворота не отвечают -> студия остановлена: проброс не трогает. Молчат оба порта (ворота и студия 4747) дольше
//     30 секунд -> сам запускает студию (open.mjs --no-window); пока ворота молчат, проверка раз в 5 секунд. Процесс
//     прежнего сервера жив, но не отвечает (завис 26.11.2026 16:54–16:59, порт держал, новые запуски выходили на «порт
//     занят») -> open.mjs поднимает новый процесс, и тот забирает порт силой.
// Каждая перемена пишется в журнал studio/data/logs/tunnel-watch.log; что сказал ssh текущего проброса, лежит в
// studio/data/logs/tunnel-ssh.log (файл начинается заново с каждым пробросом).
import { spawn, execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { DATA, STUDIO, PORT as STUDIO_PORT } from '../lib/common.mjs';
import { GATE_PORT } from '../lib/gate.mjs';

const HOST = process.env.STUDIO_TUNNEL_HOST || 'lucky-vps';
const REMOTE_PORT = Number(process.env.STUDIO_TUNNEL_PORT) || 47600;
export const SITE_URL = process.env.STUDIO_SITE_URL || 'https://maizen.57-128-254-111.nip.io';
const STATE = path.join(DATA, 'tunnel.json');
const LOGS = path.join(DATA, 'logs');
const JOURNAL = path.join(LOGS, 'tunnel-watch.log');
const SSH_LOG = path.join(LOGS, 'tunnel-ssh.log');
/** версия сторожа: start перезапускает сторожа старой версии (после правки этого файла подними число) */
const WATCH_VERSION = 3;
/** как часто сторож открывает сайт снаружи, сколько ждёт студию перед её запуском, как часто её запускает */
const EVERY = 20000, STUDIO_AFTER = 30000, STUDIO_EVERY = 90000, GATE_EVERY = 5000;
/** имя, под которым сессия проброса видна на сервере: по нему находится зависшая (у сессии -N имени нет) */
const TAG = `maizen-forward-${REMOTE_PORT}`;
const SELF = fileURLToPath(import.meta.url);
const cmd = process.argv[2];
const saved = () => { try { return JSON.parse(fs.readFileSync(STATE, 'utf8')); } catch { return {}; } };
const save = (o) => { fs.mkdirSync(DATA, { recursive: true }); fs.writeFileSync(STATE, JSON.stringify({ ...saved(), ...o }, null, 1)); };
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const clock = (d = new Date()) => d.toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit' });
/** запись в журнал сторожа; журнал не растёт без конца: больше 300 КБ остаётся последняя половина */
function note(text) {
  try {
    fs.mkdirSync(LOGS, { recursive: true });
    if (fs.existsSync(JOURNAL) && fs.statSync(JOURNAL).size > 300000) { const all = fs.readFileSync(JOURNAL, 'utf8').split('\n'); fs.writeFileSync(JOURNAL, all.slice(Math.floor(all.length / 2)).join('\n')); }
    fs.appendFileSync(JOURNAL, `${clock()} | ${text}\n`);
  } catch { /* журнал не должен ронять сторожа */ }
}
const journal = (n = 30) => { try { return fs.readFileSync(JOURNAL, 'utf8').trim().split('\n').slice(-n); } catch { return []; } };

/** процессы этого компьютера, чья строка запуска подходит (номер процесса из файла не годится: Windows отдаёт
 *  освободившийся номер другому процессу, и «сторож жив» оказывался чужим процессом) */
function pidsLike(name, like) {
  try {
    if (process.platform === 'win32') {
      const out = execFileSync('powershell', ['-NoProfile', '-Command', `Get-CimInstance Win32_Process -Filter "Name='${name}'" | Where-Object { ${like.map((x) => `$_.CommandLine -like '*${x}*'`).join(' -and ')} } | ForEach-Object { $_.ProcessId }`], { encoding: 'utf8', windowsHide: true, timeout: 20000 });
      return out.split(/\s+/).map(Number).filter((n) => n > 0);
    }
    return execFileSync('pgrep', ['-f', like.join('.*')], { encoding: 'utf8', timeout: 20000, windowsHide: true }).split(/\s+/).map(Number).filter((n) => n > 0);
  } catch { return []; }
}
/** процессы ssh этого проброса (у ssh из Git номер процесса не тот, что вернул запуск) */
const forwardPids = () => pidsLike('ssh.exe', [`${REMOTE_PORT}:127.0.0.1:${GATE_PORT}`]);
/** сторожа этого проброса (порт сервера в строке запуска: сторож пробного сайта на другом порту не в счёт), кроме
 *  этого процесса */
const watchPids = () => pidsLike('node.exe', ['tunnel.mjs', `watch --port ${REMOTE_PORT}`]).filter((p) => p !== process.pid);
const kill = (pids) => { for (const pid of pids) { try { process.kill(pid); } catch { /* уже нет */ } } };

/** сайт отвечает снаружи страницей входа ворот? (502: сервер жив, проброса нет) */
async function siteUp() {
  try { const r = await fetch(`${SITE_URL}/login`, { redirect: 'manual', signal: AbortSignal.timeout(12000) }); return r.status === 200; } catch { return false; }
}
/** ворота отвечают на этом компьютере? (нет: студия остановлена или перезапускается, проброс тут ни при чём) */
async function gateUp() {
  try { const r = await fetch(`http://127.0.0.1:${GATE_PORT}/login`, { redirect: 'manual', signal: AbortSignal.timeout(5000) }); return r.status === 200; } catch { return false; }
}
/** студия (порт 4747) отвечает? */
async function studioUp() {
  try { const r = await fetch(`http://127.0.0.1:${STUDIO_PORT}/api/ping`, { signal: AbortSignal.timeout(5000) }); return r.ok; } catch { return false; }
}
/** команда на сервере (коротко, без вопросов); null: сервер не ответил */
function remote(script, ms = 20000) {
  try { return execFileSync('ssh', ['-o', 'BatchMode=yes', '-o', 'ConnectTimeout=12', HOST, script], { encoding: 'utf8', windowsHide: true, timeout: ms, stdio: ['ignore', 'pipe', 'pipe'] }); } catch { return null; }
}
/** что на сервере: слушает ли порт проброса и какие сессии проброса там живут (номер и время начала по часам сервера) */
function remoteState() {
  const out = remote(`ss -Hltn 'sport = :${REMOTE_PORT}' | wc -l; ps -o pid=,lstart=,cmd= -u "$(id -un)" | grep -E '[s]shd: |[${TAG[0]}]${TAG.slice(1)}' || true`);
  if (out === null) return null;
  const lines = out.trim().split('\n'), listens = Number(lines[0]) > 0;
  return { listens, sessions: lines.slice(1).map((l) => l.trim()).filter(Boolean) };
}
/** Освободить порт на сервере от зависшей сессии проброса: связь оборвалась, а сервер ещё держит старую сессию и её
 *  порт, новый проброс тогда отказывает («remote port forwarding failed»). Снимаются только сессии с именем этого
 *  проброса (TAG): чужие сессии владельца на сервере не трогаются. */
function freeRemote() {
  const out = remote(`n=0; for p in $(pgrep -u "$(id -u)" -f '[${TAG[0]}]${TAG.slice(1)}'); do kill "$(ps -o ppid= -p "$p" | tr -d ' ')" 2>/dev/null; kill "$p" 2>/dev/null; n=$((n+1)); done; echo $n`);
  return out === null ? null : Number(out.trim()) || 0;
}
function startForward() {
  fs.mkdirSync(LOGS, { recursive: true });
  // (журнал текущего проброса: начинается заново с каждым пробросом)
  const log = fs.openSync(SSH_LOG, 'w');
  // на сервере сессия держит процесс с именем TAG: по нему её видно и, если зависнет, по нему она снимается
  const child = spawn('ssh', ['-o', 'BatchMode=yes', '-o', 'ConnectTimeout=15', '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=2', '-o', 'ExitOnForwardFailure=yes',
    '-R', `127.0.0.1:${REMOTE_PORT}:127.0.0.1:${GATE_PORT}`, HOST, `exec -a ${TAG} sleep infinity`], { detached: true, stdio: ['ignore', log, log], windowsHide: true });
  child.on('error', (e) => note(`ssh не запустился: ${e.message}`));
  child.unref();
  save({ pid: child.pid, started: new Date().toISOString() });
  return child.pid;
}
const sshSaid = () => { try { return fs.readFileSync(SSH_LOG, 'utf8').trim().split('\n').slice(-2).join(' / ').slice(0, 240); } catch { return ''; } };
/** Поднять проброс заново и дождаться сайта (до 25 с). Возвращает, открылся ли сайт. */
async function raise() {
  kill(forwardPids());
  const freed = freeRemote();
  if (freed) note(`на сервере снята зависшая сессия проброса (${freed})`);
  await wait(1000);
  startForward();
  for (let i = 0; i < 10; i++) { await wait(2500); if (await siteUp()) return true; }
  return false;
}
/** сайт открыт? Нет, а ворота работают: поднять проброс. Для start. */
async function ensure() {
  if (await siteUp()) return true;
  if (!(await gateUp())) return false;
  return raise();
}
function startWatch() {
  const w = spawn(process.execPath, [SELF, 'watch', '--port', String(REMOTE_PORT)], { detached: true, stdio: 'ignore', windowsHide: true });
  w.unref();
  save({ watch: w.pid, watchVersion: WATCH_VERSION });
  return w.pid;
}

if (cmd === 'status') {
  const s = saved(), up = await siteUp(), gate = await gateUp();
  console.log(`сайт: ${SITE_URL}`);
  console.log(up ? 'снаружи открывается' : !fs.existsSync(STATE) ? 'снаружи закрыт (включить: node studio/bin/tunnel.mjs start)' : gate ? 'снаружи НЕ открывается: ворота работают, упал проброс (сторож поднимет за минуту; руками: node studio/bin/tunnel.mjs start)' : `снаружи НЕ открывается: ворота на порту ${GATE_PORT} не отвечают, студия остановлена (node studio/bin/open.mjs --no-window)`);
  const fp = forwardPids(), wp = watchPids();
  console.log(`проброс: ${fp.length ? `pid ${fp.join(', ')}${s.started ? `, поднят ${clock(new Date(s.started))}` : ''}` : 'нет'}; сторож: ${wp.length ? `pid ${wp.join(', ')}${s.beat ? `, проверял ${clock(new Date(s.beat))}` : ''}${(s.watchVersion ?? 1) < WATCH_VERSION ? ' (старой версии: node studio/bin/tunnel.mjs rewatch)' : ''}` : 'НЕТ'}`);
  const r = remoteState();
  console.log(r === null ? 'сервер: не ответил по ssh' : `сервер: порт ${REMOTE_PORT} ${r.listens ? 'слушает' : 'НЕ слушает'}; сессии: ${r.sessions.length ? r.sessions.join(' | ') : 'нет'}`);
  const said = sshSaid();
  if (said) console.log(`ssh проброса сказал: ${said}`);
  const j = journal(6);
  if (j.length) console.log(`журнал сторожа (последние ${j.length}; весь: node studio/bin/tunnel.mjs log):\n  ${j.join('\n  ')}`);
} else if (cmd === 'log') {
  const j = journal(Number(process.argv[3]) || 30);
  console.log(j.length ? j.join('\n') : 'журнал пуст');
} else if (cmd === 'start') {
  if (!fs.existsSync(STATE)) save({ on: new Date().toISOString() });
  const ok = await ensure();
  // сторож: один и нынешней версии
  const wp = watchPids(), old = (saved().watchVersion ?? 1) < WATCH_VERSION;
  if (wp.length > 1 || (wp.length && old)) { kill(wp); await wait(500); }
  if (!watchPids().length) startWatch();
  console.log(ok ? `сайт: ${SITE_URL}` : (await gateUp()) ? `проброс не поднялся: есть ли связь с сервером? ssh сказал: ${sshSaid() || 'ничего'}; журнал: node studio/bin/tunnel.mjs log` : `ворота на порту ${GATE_PORT} не отвечают: студия не запущена (node studio/bin/open.mjs --no-window); сторож поднимет сайт сам, когда она заработает`);
  if (!ok) process.exitCode = 1;
} else if (cmd === 'rewatch') {
  kill(watchPids()); await wait(500);
  console.log(`сторож перезапущен: pid ${startWatch()}; проброс не тронут`);
} else if (cmd === 'watch') {
  save({ watch: process.pid, watchVersion: WATCH_VERSION });
  note(`сторож запущен (pid ${process.pid}, версия ${WATCH_VERSION}): проверка снаружи раз в ${EVERY / 1000} с`);
  let state = 'up', since = Date.now(), studioTried = 0, bothSince = 0;
  const turn = (to, text) => { if (state !== to) { note(text); state = to; since = Date.now(); } };
  for (;;) {
    if (!fs.existsSync(STATE)) { note('сайт выключен (stop): сторож остановлен'); break; }
    if (saved().watch !== process.pid) { note('запущен другой сторож: этот остановлен'); break; }
    try {
      if (await siteUp()) {
        bothSince = 0;
        if (state !== 'up') turn('up', `сайт снова открывается снаружи (не открывался ${Math.round((Date.now() - since) / 1000)} с)`);
      } else if (!(await gateUp())) {
        // студия остановлена, перезапускается или зависла: проброс ни при чём, его не трогаем
        const main = await studioUp();
        bothSince = main ? 0 : bothSince || Date.now();
        turn('gate', `сайт снаружи не открывается: ворота на порту ${GATE_PORT} не отвечают${main ? ', студия отвечает' : `, студия (${STUDIO_PORT}) тоже молчит: остановлена, перезапускается или зависла`}`);
        if (bothSince && Date.now() - bothSince >= STUDIO_AFTER && Date.now() - studioTried >= STUDIO_EVERY) {
          studioTried = Date.now();
          note(`оба порта молчат ${Math.round((Date.now() - bothSince) / 1000)} с: запускаю студию (open.mjs --no-window; завис прежний процесс — новый заберёт порт силой)`);
          spawn(process.execPath, [path.join(STUDIO, 'bin', 'open.mjs'), '--no-window'], { cwd: path.dirname(STUDIO), detached: true, windowsHide: true, stdio: 'ignore' }).unref();
        }
      } else {
        bothSince = 0;
        turn('forward', 'сайт снаружи не открывается, ворота работают: упал проброс, поднимаю заново');
        const ok = await raise();
        if (ok) turn('up', `проброс поднят, сайт открывается (не открывался ${Math.round((Date.now() - since) / 1000)} с)`);
        else note(`проброс не поднялся: ssh сказал: ${sshSaid() || 'ничего'}; попробую снова через ${EVERY / 1000} с`);
      }
      save({ beat: new Date().toISOString(), state });
    } catch (e) { note(`ошибка сторожа: ${String(e.message).split('\n')[0]}`); }
    await wait(state === 'gate' ? GATE_EVERY : EVERY);
  }
} else if (cmd === 'stop') {
  try { fs.unlinkSync(STATE); } catch { /* */ }
  kill(watchPids());
  kill(forwardPids());
  freeRemote();
  note('сайт закрыт снаружи (stop)');
  console.log(`сайт снаружи закрыт: ${SITE_URL} отвечает ошибкой 502. На этом компьютере он остаётся: http://127.0.0.1:4747/review`);
} else { console.log('node studio/bin/tunnel.mjs start | status | log [N] | watch | rewatch | stop'); process.exitCode = 2; }
