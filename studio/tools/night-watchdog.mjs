// Ночной будильник координатора: молчит, пока всё идёт, и выходит со строкой причины, когда нужно вмешаться.
// Координатор запускает его в фоне; выход скрипта будит координатора.
//
//   node studio/tools/night-watchdog.mjs --sessions "Ночь: эпизод 1,Ночь: пляж" [--minutes 50] [--min-c-gb 4] [--stuck 90]
//
// Причины выхода:
//   срок: у сессии вышел срок задачи (deadline.mjs check, код 5)
//   диск: на C: осталось меньше --min-c-gb
//   заметка: владелец или менеджер оставил новую заметку после запуска будильника
//   очередь: задача на видеокарте идёт дольше --stuck минут
//   студия: сервер студии не отвечает (127.0.0.1:4747/api/ping) две проверки подряд
//   сайт: сайт проверки снаружи не открывается (tunnel.mjs status) две проверки подряд
//   время: прошло --minutes минут (плановая проверка)
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const STUDIO = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const a = process.argv.slice(2);
const arg = (k, d) => (a.includes(k) ? a[a.indexOf(k) + 1] : d);
const sessions = String(arg('--sessions', '')).split(',').map((s) => s.trim()).filter(Boolean);
const minutes = Number(arg('--minutes', 50)), minC = Number(arg('--min-c-gb', 4)), stuck = Number(arg('--stuck', 90));
const started = Date.now();
const node = (...args) => spawnSync(process.execPath, args, { encoding: 'utf8', windowsHide: true });
let pingFails = 0, siteFails = 0;
const out = (why) => { console.log(`${new Date().toTimeString().slice(0, 5)} ${why}`); process.exit(0); };

function check() {
  for (const s of sessions) {
    const r = node(path.join(STUDIO, 'bin', 'deadline.mjs'), 'check', '--session', s);
    if (r.status === 5) return `срок: у сессии «${s}» вышел срок задачи: ${String(r.stdout || '').trim().split('\n').pop().slice(0, 160)}`;
  }
  try { const s = fs.statfsSync('C:/'); const gb = s.bavail * s.bsize / 2 ** 30; if (gb < minC) return `диск: на C: осталось ${gb.toFixed(1)} ГБ`; } catch { /* не Windows или нет диска */ }
  try {
    const raw = JSON.parse(fs.readFileSync(path.join(STUDIO, 'data', 'notes.json'), 'utf8'));
    const notes = Array.isArray(raw) ? raw : raw.notes || [];
    const fresh = notes.filter((n) => (n.author === 'owner' || n.author === 'manager') && Date.parse(n.created) > started);
    // --quiet N: менеджер пишет правки подряд — будить один раз, когда он N минут ничего не добавлял
    const quiet = Number(arg('--quiet', 0)) * 60000;
    const lastAt = Math.max(0, ...fresh.map((n) => Date.parse(n.created) || 0));
    if (fresh.length && quiet && Date.now() - lastAt < quiet) { /* ждём паузы */ } else
    if (fresh.length) return `заметка: новых заметок владельца или менеджера ${fresh.length}: ${fresh.slice(0, 6).map((n) => `#${n.id} (${n.author === 'manager' ? n.by || 'менеджер' : 'владелец'}, ${n.scene || 'без ролика'})`).join(', ')}`;
  } catch { /* файл заметок пишется */ }
  try {
    const q = JSON.parse(node(path.join(STUDIO, 'bin', 'gpu.mjs'), 'status', '--json').stdout || '{}');
    for (const t of q.running || []) {
      const min = (Date.now() - Date.parse(t.started || t.since || 0)) / 60000;
      if (Number.isFinite(min) && min > stuck) return `очередь: «${String(t.label).slice(0, 80)}» (${t.session}) идёт ${Math.round(min)} мин`;
    }
  } catch { /* очередь занята */ }
  try {
    const r = spawnSync('curl', ['-s', '-m', '25', 'http://127.0.0.1:4747/api/ping'], { encoding: 'utf8', windowsHide: true });
    pingFails = /"ok":true/.test(r.stdout || '') ? 0 : pingFails + 1;
    if (pingFails >= 3) return 'студия: сервер студии не отвечает (node studio/bin/open.mjs --restart --no-window)';
  } catch { /* curl нет */ }
  try {
    const t = String(node(path.join(STUDIO, 'bin', 'tunnel.mjs'), 'status').stdout || '');
    siteFails = /снаружи открывается/.test(t) ? 0 : siteFails + 1;
    if (siteFails >= 2) return `сайт: сайт проверки снаружи не открывается: ${t.trim().split(/\r?\n/).slice(0, 2).join('; ').slice(0, 160)}`;
  } catch { /* нет туннеля */ }
  if (Date.now() - started > minutes * 60000) return `время: прошло ${minutes} мин, плановая проверка`;
  return '';
}

for (;;) {
  const why = check();
  if (why) out(why);
  await new Promise((r) => setTimeout(r, 60000));
}
