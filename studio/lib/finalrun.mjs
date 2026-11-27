// Финальный рендер 4K запускается сам, как только черновик одобрен (владельцем или менеджером): сервер зовёт startFinal(ep)
// сразу после удачного «approve» (server.mjs, оба порта).
//
// Запуск: отдельный процесс без окна, который переживает перезапуск сервера:
//   node studio/bin/run.mjs --session "Студия: чистовой рендер" --stage final --scene <эп> --msg "чистовой 4K: <эп>"
//        -- python series/tools/render-film.py --quality final
// из корня проекта; его вывод дописывается в series/<эп>/render/render-final.log. render-film.py сам спрашивает
// одобрение (bin/review.mjs gate) и ставит каждый кусок в очередь видеокарты (bin/gpu.mjs).
// Замок: studio/data/final-<эп>.json { pid, started, print, by, logOffset }. Пока процесс из замка жив, второе одобрение
// второй рендер не начинает. Для проб команду заменяет переменная STUDIO_FINAL_CMD (массив JSON: программа и аргументы).
// Только для эпизодов с планом фильма series/<эп>/render/film.json (у пляжного фильма свой путь, для него рендера здесь нет).
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { DATA, PROJECT, SERIES, readJson, writeJsonAtomic, statSafe } from './common.mjs';
import { alive } from './gpuq.mjs';

export const FINAL_SESSION = 'Студия: чистовой рендер';
const EP = /^episode\d+$/i;
const lockFile = (ep) => path.join(DATA, `final-${ep}.json`);
function paths(ep) {
  const render = path.join(SERIES, ep, 'render');
  return { render, plan: path.join(render, 'film.json'), final: path.join(render, 'film-4k.mp4'), log: path.join(render, 'render-final.log') };
}

/** команда рендера: программа и аргументы. null: для этого эпизода её нет. */
function command(ep) {
  const test = process.env.STUDIO_FINAL_CMD;
  if (test) {
    let v; try { v = JSON.parse(test); } catch { v = null; }
    if (!Array.isArray(v) || !v.length || !v.every((x) => typeof x === 'string' && x)) throw new Error('STUDIO_FINAL_CMD: нужен массив JSON из строк, например ["node","-e","setTimeout(()=>{},3000)"]');
    return v;
  }
  // render-film.py рисует фильм эпизода 1 (папка в нём записана): другой эпизод этой командой не запускаем
  if (ep.toLowerCase() !== 'episode1') return null;
  // (final-go.mjs: сначала весь план проверяется теми же ключами, что у финала, и при отказе называются сразу все
  // места; потом тот же render-film.py --quality final. 27.11.2026: финал дважды вставал на куске 1 из 13)
  return [process.execPath, path.join('studio', 'bin', 'run.mjs'), '--session', FINAL_SESSION, '--stage', 'final', '--scene', ep, '--msg', `чистовой 4K: ${ep}`,
    '--', process.execPath, path.join('studio', 'bin', 'final-go.mjs'), '--ep', ep];
}

/**
 * Запустить финальный рендер эпизода. Возвращает { started: true, pid } или { started: false, reason, why }:
 * reason 'running' (уже идёт, второй не нужен), 'noplan' (нет render/film.json), 'nocommand', 'spawn' (не запустился).
 */
export function startFinal(ep, { print = null, by = null } = {}) {
  if (!EP.test(String(ep))) return { started: false, reason: 'noplan', why: 'ep: episodeN' };
  const p = paths(ep);
  if (!statSafe(p.plan)) return { started: false, reason: 'noplan', why: `нет плана фильма series/${ep}/render/film.json` };
  const lock = readJson(lockFile(ep), null);
  if (lock && alive(lock.pid)) return { started: false, reason: 'running', why: 'финальный рендер уже идёт', pid: lock.pid };
  let cmd;
  try { cmd = command(ep); } catch (e) { return { started: false, reason: 'nocommand', why: e.message }; }
  if (!cmd) return { started: false, reason: 'nocommand', why: `для ${ep} команды финального рендера нет (render-film.py рисует episode1)` };
  const started = new Date().toISOString();
  let fd = null, child;
  try {
    fs.mkdirSync(p.render, { recursive: true });
    fs.appendFileSync(p.log, `\n==== ${started} финальный рендер 4K: ${ep}${by ? `, одобрил: ${by}` : ''}${print ? `, план ${print}` : ''} ====\n`);
    const logOffset = statSafe(p.log)?.size || 0;
    fd = fs.openSync(p.log, 'a');
    child = spawn(cmd[0], cmd.slice(1), {
      cwd: PROJECT, detached: true, windowsHide: true, stdio: ['ignore', fd, fd],
      env: { ...process.env, PYTHONUNBUFFERED: '1', PYTHONIOENCODING: 'utf-8', MAIZEN_SESSION: FINAL_SESSION },
    });
    child.on('error', (e) => { try { fs.appendFileSync(p.log, `ОШИБКА запуска: ${e.message}\n`); } catch { /* */ } });
    if (!child.pid) return { started: false, reason: 'spawn', why: `команда не запустилась: ${cmd[0]}` };
    child.unref();
    fs.mkdirSync(DATA, { recursive: true });
    writeJsonAtomic(lockFile(ep), { ep, pid: child.pid, started, print, by, logOffset });
    return { started: true, pid: child.pid };
  } catch (e) {
    return { started: false, reason: 'spawn', why: e.message };
  } finally {
    if (fd != null) try { fs.closeSync(fd); } catch { /* */ }
  }
}

/** хвост журнала с места, где начался этот запуск (не больше 256 КБ с конца) */
function readTail(file, from = 0) {
  const st = statSafe(file);
  if (!st) return '';
  let start = Math.max(0, Math.min(Number(from) || 0, st.size));
  if (st.size - start > 256 * 1024) start = st.size - 256 * 1024;
  let fd = null;
  try {
    fd = fs.openSync(file, 'r');
    const buf = Buffer.alloc(st.size - start);
    fs.readSync(fd, buf, 0, buf.length, start);
    return buf.toString('utf8');
  } catch { return ''; } finally { if (fd != null) try { fs.closeSync(fd); } catch { /* */ } }
}

/** что видно в журнале render-film.py: сколько кусков, какой готов последним, готов ли весь фильм, строка ошибки */
export function parseFinalLog(text) {
  const out = { pieces: null, done: 0, whole: false, error: null, last: null };
  for (const raw of String(text || '').split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith('====')) continue;
    out.last = line;
    let m;
    if ((m = /кусков (\d+)/.exec(line))) out.pieces = Number(m[1]);
    if ((m = /кусок (\d+)\/(\d+)[^:]*: (готово|ОШИБКА)/.exec(line))) { out.pieces = Number(m[2]); if (m[3] === 'готово') out.done = Math.max(out.done, Number(m[1])); }
    if (/весь фильм: готово/.test(line)) out.whole = true;
    if (/ОШИБКА|чистовой 4K не начат|чистовой остановлен|не переименовал/.test(line)) out.error = line;
  }
  const clean = (s) => (s ? s.replace(/^\d{1,2}:\d{2}:\d{2}\s+/, '').slice(0, 300) : s);
  out.error = clean(out.error); out.last = clean(out.last);
  return out;
}

/**
 * Состояние финального рендера: { state: 'none' | 'running' | 'done' | 'error', started?, by?, piece?, pieces?, phase?, message? }.
 * Читается из замка, по тому, жив ли его процесс, и по журналу render-final.log. 'done': render/film-4k.mp4 новее начала
 * запуска. print: отпечаток текущего плана; замок от другого плана (прошлое одобрение) не считается.
 */
export function finalState(ep, { print = null } = {}) {
  const lock = EP.test(String(ep)) ? readJson(lockFile(ep), null) : null;
  if (!lock || !lock.started) return { state: 'none' };
  if (print && lock.print && lock.print !== print) return { state: 'none' };
  const p = paths(ep);
  const log = parseFinalLog(readTail(p.log, lock.logOffset));
  const out = { state: 'none', started: lock.started, ...(lock.by ? { by: lock.by } : {}) };
  if (log.pieces) out.pieces = log.pieces;
  const final = statSafe(p.final);
  const fresh = !!final && final.mtimeMs > Date.parse(lock.started);   // готов: файл фильма новее начала запуска
  if (alive(lock.pid) && !(fresh && log.whole)) {
    out.state = 'running';
    if (log.pieces) {
      if (log.done >= log.pieces) out.phase = 'join';          // все куски готовы: идёт сборка всего фильма и звук
      else out.piece = log.done + 1;
    }
  } else if (fresh) {
    out.state = 'done';
  } else {
    out.state = 'error';
    out.message = log.error || log.last || 'рендер остановился, файла фильма 4K нет';
  }
  return out;
}

/** то же простыми словами: для шага «Чистовой 4K» и команды review.mjs */
export function finalWords(f) {
  if (!f || f.state === 'none') return 'финальный рендер не запущен';
  if (f.state === 'running') {
    const where = f.phase === 'join' ? ': сборка всего фильма' : f.piece ? `: кусок ${f.piece} из ${f.pieces}` : '';
    return f.waiting ? `финальный рендер ждёт видеокарту${where}` : `финальный рендер идёт${where}`;
  }
  if (f.state === 'done') return 'финальный рендер готов';
  return `финальный рендер: ошибка: ${f.message || 'причина не записана'}`;
}
