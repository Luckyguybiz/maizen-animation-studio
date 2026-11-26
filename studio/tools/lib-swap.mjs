#!/usr/bin/env node
// Безопасная подмена библиотеки мира одной командой (урок «Пересборка библиотеки ломает идущий рендер», studio/LESSONS.md).
// Библиотеку собирают в соседнюю папку (cli-blocky --out .../lib-new), а эта команда:
//   1) проверяет новую библиотеку: manifest.json есть, каждый файл из него на месте и того же размера и отпечатка;
//   2) сравнивает со старой: что добавлено, убрано, изменено по видам (меши, картинки и атлас, позы, герои...);
//   3) встаёт в очередь видеокарты барьером (билет весом во всю очередь): в свой черёд никто не рисует, и папка
//      подменяется. Раньше команда ждала, пока у серии не останется ни одного билета, и голодала часами, пока аниматор
//      ставил рендеры (26.11.2026: подмена ждала с 05:43). Прежний способ: --wait-idle (ждать пустой очереди серии
//      до --max-wait минут; не дождалась: код 4, ничего не тронуто);
//   4) подменяет папку двумя переименованиями: lib -> lib-old-<время>, lib-new -> lib (второе не вышло: первое откатывается);
//   5) старые копии хранит (--keep, по умолчанию 2), пишет событие в студию.
//
//   node studio/tools/lib-swap.mjs --lib series/ep2-beach/lib [--new series/ep2-beach/lib-new] [--max-wait 60] [--session ИМЯ]
//   node studio/tools/lib-swap.mjs --lib series/ep2-beach/lib --check        только проверить и сравнить, без подмены;
//        считает, сколько планов (кусков кэша) нынешних фильмов устареет после подмены: ключи кусков с прежней и с новой
//        библиотекой (через очередь, около минуты; --no-stale пропускает)
//   node studio/tools/lib-swap.mjs --lib series/ep2-beach/lib --rollback     вернуть последнюю старую копию (с той же проверкой рендеров)
//   node studio/tools/lib-swap.mjs --lib series/ep2-beach/lib --users        кто сейчас рисует на этой библиотеке
// Коды выхода: 0 подменено (или --check без ошибок), 2 ошибка в новой библиотеке или в ключах, 4 библиотека занята рендером.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { PROJECT, SERIES, parseArgv, sendEvent, sessionName, stamp } from '../lib/common.mjs';
import { queueState } from '../lib/gpuq.mjs';
import { viaQueue } from '../lib/heavy.mjs';
import { filmPlans, keysOf, changedShots } from '../lib/enginekeys.mjs';

const a = parseArgv(process.argv.slice(2), ['check', 'rollback', 'users', 'help', 'no-wait', 'wait-idle', 'no-stale']);
if (a.help || typeof a.lib !== 'string') {
  console.log(fs.readFileSync(new URL(import.meta.url), 'utf8').split('\n').filter((l) => l.startsWith('//')).map((l) => l.slice(3)).join('\n'));
  process.exit(a.help ? 0 : 2);
}
const LIB = path.resolve(PROJECT, a.lib);
const NEW = path.resolve(PROJECT, typeof a.new === 'string' ? a.new : `${LIB}-new`);
const PARENT = path.dirname(LIB), BASE = path.basename(LIB);
const SESSION = sessionName(typeof a.session === 'string' ? a.session : undefined);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const rel = (p) => path.relative(PROJECT, p).split(path.sep).join('/');
const norm = (p) => path.resolve(p).toLowerCase().replace(/[\\/]+$/, '');

// ------------------------------------------------------------------ проверка и сравнение
function readManifest(dir) {
  try { const m = JSON.parse(fs.readFileSync(path.join(dir, 'manifest.json'), 'utf8')); return Array.isArray(m.entries) ? m : null; } catch { return null; }
}
const sha = (file) => crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');

/** новая библиотека целая: каждый файл манифеста на месте, тот же размер и отпечаток */
function verify(dir) {
  const m = readManifest(dir);
  if (!m) return { ok: false, errors: [`нет manifest.json в ${rel(dir)}`] };
  const errors = [];
  for (const e of m.entries) {
    const f = path.join(dir, e.path);
    let st; try { st = fs.statSync(f); } catch { errors.push(`нет файла ${e.path}`); continue; }
    if (e.bytes != null && st.size !== e.bytes) { errors.push(`${e.path}: ${st.size} байт, в манифесте ${e.bytes}`); continue; }
    if (e.sha256 && sha(f) !== e.sha256) errors.push(`${e.path}: отпечаток не совпал с манифестом`);
  }
  return { ok: !errors.length, errors, entries: m.entries.length };
}

function compare(oldDir, newDir) {
  const om = readManifest(oldDir), nm = readManifest(newDir);
  if (!om || !nm) return null;
  const o = new Map(om.entries.map((e) => [e.path, e])), n = new Map(nm.entries.map((e) => [e.path, e]));
  const out = { added: [], removed: [], changed: [] };
  for (const [p, e] of n) { if (!o.has(p)) out.added.push(e); else if (o.get(p).sha256 !== e.sha256) out.changed.push(e); }
  for (const [p, e] of o) if (!n.has(p)) out.removed.push(e);
  return out;
}
const kindOf = (e) => e.kind || e.path.split('/')[0];
function sayCompare(c) {
  if (!c) return ['сравнить нельзя: у старой библиотеки нет manifest.json'];
  const by = (list) => { const m = {}; for (const e of list) m[kindOf(e)] = (m[kindOf(e)] || 0) + 1; return Object.entries(m).map(([k, v]) => `${k} ${v}`).join(', ') || 'нет'; };
  const lines = [`добавлено: ${by(c.added)}`, `убрано: ${by(c.removed)}`, `изменено: ${by(c.changed)}`];
  const atlas = [...c.added, ...c.changed].filter((e) => /atlas|images\//i.test(e.path));
  if (atlas.length) lines.push(`картинки и атлас изменились (${atlas.slice(0, 4).map((e) => e.path).join(', ')}${atlas.length > 4 ? '...' : ''}): меши старой и новой библиотеки не смешивать, рендер на ней сейчас дал бы чужие цвета`);
  for (const e of c.removed.slice(0, 8)) lines.push(`  убрано: ${e.path}`);
  return lines;
}

// ------------------------------------------------------------------ кто рисует на библиотеке
function renderProcesses() {
  // командные строки node: рендер, проверка, кадры (render-blocky и всё, что передаёт --lib)
  // вывод PowerShell в UTF-8: иначе кириллица пути проекта приходит в кодовой странице консоли и пути не совпадают
  const ps = '[Console]::OutputEncoding = [Text.Encoding]::UTF8; Get-CimInstance Win32_Process -Filter "Name=\'node.exe\'" | Select-Object ProcessId,CommandLine | ConvertTo-Json -Compress';
  let list = [];
  try {
    const out = execFileSync('powershell', ['-NoProfile', '-NonInteractive', '-Command', ps], { encoding: 'utf8', windowsHide: true, timeout: 20000 });
    const v = JSON.parse(out || '[]'); list = Array.isArray(v) ? v : [v];
  } catch { return null; }
  return list.filter((p) => p && p.CommandLine).map((p) => ({ pid: p.ProcessId, cmd: String(p.CommandLine) }));
}
/** --lib из командной строки (в кавычках или без), путь от папки движка или проекта */
function libsOf(cmd) {
  const out = [];
  const re = /--lib(?:=|\s+)(?:"([^"]+)"|'([^']+)'|(\S+))/g;
  let m;
  while ((m = re.exec(cmd))) {
    let v = m[1] || m[2] || m[3];
    const msys = /^\/(?:mnt\/)?([a-zA-Z])(\/.*)?$/.exec(v);   // путь Git Bash или WSL: /e/... -> E:/...
    if (msys) v = `${msys[1].toUpperCase()}:${msys[2] || '/'}`;
    for (const base of [path.join(PROJECT, 'sancho-engine'), PROJECT]) out.push(norm(path.resolve(base, v)));
  }
  return out;
}
/** barrier: команда держит очередь целиком. Тогда рисовать может только задача мимо очереди: билеты в ожидании (их
 *  gpu.mjs и run.mjs держат команду рендера в своей строке) и раскладка по кэшу ждущего билета библиотеку не держат */
function users(barrier = false) {
  const who = [];
  const procs = renderProcesses();
  const idle = (cmd) => barrier && (/[\\/]bin[\\/](gpu|run)\.mjs/.test(cmd) || /--cache-plan(\s|$|")/.test(cmd) || /lib-swap\.mjs/.test(cmd));
  if (procs) for (const p of procs) if (libsOf(p.cmd).includes(norm(LIB)) && p.pid !== process.pid && !idle(p.cmd)) who.push(`процесс ${p.pid}: ${p.cmd.replace(/\s+/g, ' ').slice(0, 160)}`);
  if (barrier) {
    try { for (const t of queueState({ clean: false }).running) if (t.id !== process.env.MAIZEN_GPU_TICKET && t.stage !== 'ai') who.push(`билет ${t.id} (идёт): ${t.label || t.cmd} («${t.session || '?'}»)`); } catch { /* очереди нет */ }
    return { who, procsKnown: !!procs };
  }
  // билеты очереди этой серии: рендер серии может запустить процесс на этой библиотеке позже (куски фильма, части по очереди)
  // папка серии библиотеки (ep2-beach), только если библиотека лежит внутри series
  const fromSeries = path.relative(SERIES, PARENT);
  const series = fromSeries && !fromSeries.startsWith('..') && !path.isAbsolute(fromSeries) ? fromSeries.split(path.sep)[0] : '';
  try {
    const q = queueState({ clean: false });
    for (const t of [...q.running, ...q.waiting]) {
      if (String(t.session || '').startsWith('Студия:')) continue;   // проверки моделей библиотеку не читают
      const text = `${t.scene || ''} ${t.cmd || ''} ${t.label || ''}`;
      if ((series && text.includes(series)) || libsOf(String(t.cmd || '')).includes(norm(LIB))) who.push(`билет ${t.id} (${t.state === 'running' ? 'идёт' : 'ждёт'}): ${t.label || t.cmd} («${t.session || '?'}»)`);
    }
  } catch { /* очереди нет */ }
  return { who, procsKnown: !!procs };
}

async function waitFree(barrier = false) {
  // (барьером ждать почти нечего: только задачу мимо очереди, две минуты)
  const maxMs = barrier ? 120000 : (Number(a['max-wait']) || 60) * 60000, t0 = Date.now();
  let told = '';
  for (;;) {
    const u = users(barrier);
    if (!u.procsKnown) console.log('список процессов не прочитан: проверяю только очередь видеокарты');
    if (!u.who.length) return true;
    const now = u.who.join('\n  ');
    if (now !== told) { console.log(`на ${rel(LIB)} сейчас рисуют:\n  ${now}`); told = now; }
    if (a['no-wait'] || Date.now() - t0 > maxMs) return false;
    await sleep(barrier ? 5000 : 20000);
  }
}

// ------------------------------------------------------------------ подмена
function rename2(from1, to1, from2, to2) {
  fs.renameSync(from1, to1);
  try { fs.renameSync(from2, to2); }
  catch (e) { try { fs.renameSync(to1, from1); } catch { /* */ } throw new Error(`вторая подмена не вышла (${e.code || e.message}), первая отменена: ${rel(from1)} на месте`); }
}
function olds() {
  return fs.readdirSync(PARENT).filter((d) => d.startsWith(`${BASE}-old-`)).sort().map((d) => path.join(PARENT, d));
}
function prune() {
  const keep = Math.max(1, Number(a.keep) || 2);
  const list = olds();
  for (const d of list.slice(0, Math.max(0, list.length - keep))) { try { fs.rmSync(d, { recursive: true, force: true }); console.log(`убрана старая копия ${rel(d)}`); } catch (e) { console.log(`старую копию ${rel(d)} убрать не вышло: ${e.message}`); } }
}
const event = (status, msg) => sendEvent({ stage: 'studio', status, session: SESSION, scene: path.relative(SERIES, PARENT).split(path.sep).join('/').slice(0, 60), message: msg }).catch(() => {});

if (a.users) {
  const u = users();
  console.log(u.who.length ? `на ${rel(LIB)} рисуют:\n  ${u.who.join('\n  ')}` : `на ${rel(LIB)} сейчас никто не рисует${u.procsKnown ? '' : ' (процессы не прочитаны, смотрел только очередь)'}`);
  process.exit(u.who.length ? 4 : 0);
}

if (a.rollback) {
  const last = olds().at(-1);
  if (!last) { console.error(`нет старых копий ${BASE}-old-* рядом с ${rel(LIB)}`); process.exit(2); }
  if (!(await waitFree())) { console.error('библиотека занята рендером: откат не сделан'); process.exit(4); }
  const aside = path.join(PARENT, `${BASE}-rolledback-${stamp()}`);
  rename2(LIB, aside, last, LIB);
  console.log(`откат: ${rel(last)} -> ${rel(LIB)}; та, что была, лежит в ${rel(aside)}`);
  await event('done', `библиотека ${rel(LIB)}: откат на ${path.basename(last)}`);
  process.exit(0);
}

if (!fs.existsSync(NEW)) { console.error(`нет новой библиотеки ${rel(NEW)}: собери её туда (cli-blocky --out ${rel(NEW)})`); process.exit(2); }
console.log(`новая библиотека ${rel(NEW)}: проверяю файлы по манифесту`);
const v = verify(NEW);
if (!v.ok) { console.error(`новая библиотека неполная (${v.errors.length}):\n  ${v.errors.slice(0, 20).join('\n  ')}`); process.exit(2); }
console.log(`файлов ${v.entries}, все на месте`);
for (const l of sayCompare(fs.existsSync(LIB) ? compare(LIB, NEW) : null)) console.log(l);
// чья ожидающая подмена: метка рядом с новой библиотекой (не внутри неё), её читает шапка студии (lib/rerender.mjs,
// pendingSwaps). Пока папка lib-new лежит, студия сама не перерисовывает сцены этой библиотеки (26.11.2026: пробная
// копия пролежала 39 минут, и пляж стоял): в шапке видно, с какого времени она лежит и чья.
const OWNER = `${NEW}.owner.json`;
// (метка старше самой папки осталась от прежней подмены: пишется заново)
try { const born = fs.statSync(NEW).birthtimeMs || fs.statSync(NEW).mtimeMs; if (!fs.existsSync(OWNER) || fs.statSync(OWNER).mtimeMs < born - 60000) fs.writeFileSync(OWNER, JSON.stringify({ session: SESSION, at: new Date().toISOString() })); } catch { /* метка не обязательна */ }
if (a.check) {
  // сколько кусков кэша устареет: ключи кусков каждого нынешнего плана на этой библиотеке и на новой (кадров не рисует)
  const plans = filmPlans(SERIES).filter((p) => norm(p.lib) === norm(LIB));
  if (a['no-stale'] || !fs.existsSync(LIB) || !plans.length) process.exit(0);
  if (viaQueue({ label: `подмена библиотеки ${rel(LIB)}: сколько кусков кэша устареет`, stage: 'check' })) await new Promise(() => {});
  const ENGINE = path.join(PROJECT, 'sancho-engine');
  let stale = 0, total = 0, frames = 0;
  const rows = [];
  let next = 0;
  const worker = async () => {
    while (next < plans.length) {
      const p = plans[next++];
      try {
        const [was, now] = await Promise.all([keysOf(ENGINE, p), keysOf(ENGINE, { ...p, lib: NEW })]);
        const ch = changedShots(was, now);
        stale += ch.length; total += was.size;
        for (const n of ch) frames += (now.get(n) ?? now.get(String(n)) ?? was.get(n) ?? was.get(String(n)))?.count ?? 0;
        if (ch.length) rows.push(`  ${p.id}: ${ch.length} из ${was.size}${ch.length < was.size ? `: ${ch.slice(0, 30).join(', ')}${ch.length > 30 ? ', ...' : ''}` : ' (все)'}`);
      } catch (e) { rows.push(`  ${p.id}: ключи не сняты: ${String(e.message).slice(0, 120)}`); }
    }
  };
  await worker();
  // (цена: кадры устаревших планов на скорость рендера двух мест, 600 кадров в минуту по замеру 26.11.2026)
  console.log(`после подмены устареет ${stale} планов из ${total} (их куски кэша рисуются заново, остальные берутся готовыми)${stale ? `, ${frames} кадров, около ${Math.max(1, Math.round(frames / 600))} мин рендера:` : ''}`);
  for (const r of rows.sort()) console.log(r);
  process.exit(0);
}
if (!fs.existsSync(LIB)) { fs.renameSync(NEW, LIB); console.log(`старой не было: ${rel(NEW)} -> ${rel(LIB)}`); await event('done', `библиотека ${rel(LIB)} поставлена`); process.exit(0); }
// барьер: билет весом во всю очередь; в свой черёд никто не рисует (--wait-idle: прежнее ожидание пустой очереди серии)
const barrier = !a['wait-idle'];
if (barrier && viaQueue({ label: `подмена библиотеки ${rel(LIB)} (барьер)`, stage: 'studio', weight: 8 })) await new Promise(() => {});
// Перед подменой: раскладка каждого нынешнего плана этой библиотеки по кэшу рабочим движком. Движок с ключом по
// используемым записям при этом подхватывает готовые куски под новым ключом (жёсткая ссылка); без этого прохода куски,
// нарисованные на прежней библиотеке и ещё не подхваченные, после подмены не нашлись бы и рисовались заново
if (barrier && fs.existsSync(LIB)) {
  const plans = filmPlans(SERIES).filter((p) => norm(p.lib) === norm(LIB)), ENGINE = path.join(PROJECT, 'sancho-engine');
  let taken = 0, t0 = Date.now(), next = 0, on = true;
  const worker = async () => {
    while (on && next < plans.length) {
      const p = plans[next++];
      try { const keys = await keysOf(ENGINE, p); if (![...keys.values()].some((k) => k.legacy)) { on = false; break; } taken++; } catch { /* план не раскладывается: его куски рисуются как раньше */ }
    }
  };
  await Promise.all([worker(), worker()]);
  console.log(taken ? `кэш подхвачен под ключом по записям библиотеки: планов ${taken} из ${plans.length}, ${Math.round((Date.now() - t0) / 1000)} с` : 'движок держит ключ по всему манифесту: после подмены куски кэша этой библиотеки устареют (lib-swap --check скажет сколько)');
}
if (!(await waitFree(barrier))) { console.error(barrier ? `на ${rel(LIB)} рисуют мимо очереди: подмена не сделана, ${rel(NEW)} ждёт` : `библиотека занята рендером дольше ${Number(a['max-wait']) || 60} мин: подмена не сделана, ${rel(NEW)} ждёт`); process.exit(4); }
const old = path.join(PARENT, `${BASE}-old-${stamp()}`);
try { rename2(LIB, old, NEW, LIB); }
catch (e) {
  // Windows не даёт переименовать папку, в которой кто-то держит открытый файл: значит, на ней всё-таки рисуют
  console.error(`подмена не сделана: ${e.code === 'EPERM' || e.code === 'EBUSY' ? 'файлы библиотеки открыты другим процессом (рендер или живая сцена студии)' : e.message}`);
  process.exit(4);
}
console.log(`подменено: ${rel(LIB)} новая, прежняя в ${rel(old)} (откат: --rollback)`);
try { fs.rmSync(OWNER, { force: true }); } catch { /* */ }
prune();
await event('done', `библиотека ${rel(LIB)} подменена новой (${v.entries} файлов), прежняя: ${path.basename(old)}`);
