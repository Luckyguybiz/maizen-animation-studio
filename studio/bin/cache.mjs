#!/usr/bin/env node
// Кэш кадров движка: каждый нарисованный план лежит в sancho-engine/.cache/segments под ключом того, что он показывает,
// и не рисуется второй раз (задача владельца, ночь 26.11.2026: кэш на D:, не меньше 300 ГБ, без вытеснения во время
// производства; видно, сколько фильма уже в кэше).
//
//   node studio/bin/cache.mjs                              где кэш, сколько занято, сколько свободно на его диске
//   node studio/bin/cache.mjs film --ep episode1 [--quality draft|final] [--json]
//        сколько фильма уже в кэше: планы и кадры, которые рисовать не надо. Считает ключи всех кадров фильма без
//        видеокарты (render-blocky --cache-plan), это минута-другая процессора, поэтому идёт через очередь. Итог в
//        studio/data/cache/<фильм>-<качество>.json, его показывает студия («Готовое», строка «В кэше» под фильмом).
//   node studio/bin/cache.mjs show [--ep episode1] [--json]   последний подсчёт, без нового
//   node studio/bin/cache.mjs move --to D:/maizen-cache/segments
//        перенести кэш на другой диск. Идёт через очередь: пока кэш едет, ни один рендер очереди в него не пишет.
//        Сначала копия, потом старая папка меняется на ссылку (junction) на новую: движок и все инструменты находят кэш
//        по прежнему пути; файлы, дописанные за время копии, докопируются; старая копия удаляется, только когда каждый
//        её файл есть на новом месте того же размера.
//
// Вытеснения нет: ни движок, ни студия файлы кэша не удаляют; старые ключи (прежняя версия движка, прежний план)
// остаются и находятся снова, если план или движок вернут как было.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync, spawn } from 'node:child_process';
import os from 'node:os';
import { fileURLToPath } from 'node:url';
import { parseArgv, sendEvent, sessionName } from '../lib/common.mjs';
import { viaQueue } from '../lib/heavy.mjs';
import { SEGMENTS, SERIES, OUT, NEED_GB, gb, usage, diskFree, realOf, isLink, where, runsOf, laidOut, films, words } from '../lib/segcache.mjs';

const a = parseArgv(process.argv.slice(2), ['json', 'help', 'swap']);
const STUDIO_BIN = path.dirname(fileURLToPath(import.meta.url));
const cmd = a._[0] || 'where';
const say = (s) => process.stdout.write(`${s}\n`);

async function main() {
  if (a.help) { say(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\nimport ')[0].replace(/^\/\/ ?/gm, '')); return 0; }
  if (cmd === 'where') {
    const w = where();
    if (a.json) { say(JSON.stringify(w, null, 1)); return 0; }
    say(`кэш кадров: ${w.path}${w.link ? ` -> ${w.real}` : ''}`);
    say(`  занято ${gb(w.bytes)}: планов ${w.segments}, кадров ${w.frames}; звук ${gb(w.sound.bytes)} (${w.sound.files} файлов)`);
    if (w.disk) say(`  диск кэша: свободно ${gb(w.disk.free)} из ${gb(w.disk.size)}${w.okFree ? '' : `: МЕНЬШЕ НОРМЫ ${NEED_GB} ГБ (перенос: cache.mjs move --to D:/maizen-cache/segments)`}`);
    say('  вытеснения нет: файлы кэша никто не удаляет, старые ключи остаются');
    for (const r of films()) say(`  ${words(r)}`);
    return 0;
  }
  if (cmd === 'show') {
    const list = films().filter((r) => typeof a.ep !== 'string' || r.ep === a.ep);
    if (a.json) { say(JSON.stringify(list, null, 1)); return 0; }
    if (!list.length) say(`ещё не считали: node studio/bin/cache.mjs film --ep ${typeof a.ep === 'string' ? a.ep : '<фильм>'}`);
    for (const r of list) say(words(r));
    return 0;
  }
  if (cmd === 'film') {
    const ep = typeof a.ep === 'string' ? a.ep : '';
    // у фильма из частей качество одно: части рисуются сразу в размере фильма
    const quality = a.quality === 'final' && fs.existsSync(path.join(SERIES, ep, 'render', 'film.json')) ? 'final' : 'draft';
    if (!/^[\w-]+$/.test(ep) || !fs.existsSync(path.join(SERIES, ep))) { console.error('--ep: папка фильма в series (episode1, ep2-beach)'); return 2; }
    if (viaQueue({ label: `кэш: сколько фильма ${ep} уже нарисовано`, stage: 'check', scene: ep, session: typeof a.session === 'string' ? a.session : undefined })) return new Promise(() => {});
    const what = runsOf(ep, quality);
    if (!what || !what.runs.length) { console.error(`${ep}: нет ни плана фильма (render/film.json), ни списка частей (scenes/film-list.txt)`); return 2; }
    const t = Date.now();
    const r = { ep, quality, kind: what.kind, at: null, frames: 0, cachedFrames: 0, shots: 0, cachedShots: 0, parts: [], errors: [], cache: SEGMENTS };
    for (const run of what.runs) {
      const l = laidOut(run.args);
      if (l.error) { r.errors.push({ id: run.id, error: l.error }); say(`${run.id}: не посчитано: ${l.error}`); continue; }
      r.frames += l.frames; r.cachedFrames += l.frames - l.todoFrames; r.shots += l.shots; r.cachedShots += l.cached;
      r.parts.push({ id: run.id, frames: l.frames, todoFrames: l.todoFrames, shots: l.shots, todo: l.todo });
      if (what.kind === 'parts') say(`  ${run.id.padEnd(8)} ${l.todo ? `рисовать ${l.todo} из ${l.shots} планов` : 'весь в кэше'}`);
    }
    r.at = new Date().toISOString(); r.seconds = Math.round((Date.now() - t) / 1000);
    fs.mkdirSync(OUT, { recursive: true });
    fs.writeFileSync(path.join(OUT, `${ep}-${quality}.json`), JSON.stringify(r, null, 1));
    if (a.json) say(JSON.stringify(r, null, 1)); else say(`${words(r)}; считал ${r.seconds} с`);
    await sendEvent({ stage: 'check', status: r.errors.length ? 'error' : 'done', scene: ep, session: sessionName(a.session), message: `кэш: ${words(r)}`, source: 'agent' }).catch(() => {});
    return r.errors.length && !r.parts.length ? 1 : 0;
  }
  if (cmd === 'home') {
    // кэш обратно на диск проекта (настоящая папка sancho-engine/.cache/segments вместо ссылки). 26.11.2026: D: оказался
    // жёстким диском (TOSHIBA): 150 случайных сегментов за 7 с, маленький файл .frames ~23 мс, а --cache-plan читает его
    // на каждый план (эпизод 1 — ~700 планов); E: — SSD. Две фазы (координатор: барьер на всю копию ждал бы до утра):
    // 1) копия D: -> E: в фоне, вне очереди, с низким приоритетом (рендеры не держит); 2) короткая задача в очереди
    // (секунды, ступень производства): докопировать новое, переключить ссылку на настоящую папку, удалить копию на D:.
    if (!isLink(SEGMENTS)) { say(`кэш и так на месте: ${SEGMENTS}`); return 0; }
    const real = realOf(SEGMENTS), u = usage(real), d = diskFree(path.parse(SEGMENTS).root);
    const tmp = `${SEGMENTS}.home`;
    // robocopy: код до 8 — всё скопировано; 8-15 — часть файлов не скопировалась (в фоновой фазе это файлы, которые
    // рендеры как раз пишут: их докопирует фаза 2 при остановленных рендерах); 16 — копия не шла вовсе
    const robo = async (from, dest, { low = false, mt = 8, tolerate = false } = {}) => {
      const r = await new Promise((res) => {
        const cp = spawn('robocopy', [from, dest, '/E', '/R:2', '/W:2', '/NFL', '/NDL', '/NP', '/NJH', `/MT:${mt}`], { windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] });
        let out = '';
        cp.stdout.on('data', (x) => { out += x; });
        if (low) try { os.setPriority(cp.pid, os.constants.priority.PRIORITY_LOW); } catch { /* приоритет не поставился: копия всё равно идёт */ }
        cp.on('close', (code) => res({ code, out }));
        cp.on('error', (e) => res({ code: null, out: e.message }));
      });
      if (r.code === null || r.code >= (tolerate ? 16 : 8)) throw new Error(`robocopy ${from} -> ${dest}: код ${r.code}: ${String(r.out).trim().split('\n').slice(-6).join(' ')}`);
    };
    if (!a.swap) {
      if (d && d.free < u.bytes + 10 * 1024 ** 3) { console.error(`на ${path.parse(SEGMENTS).root} свободно ${gb(d.free)}, кэшу нужно ${gb(u.bytes)} и запас`); return 2; }
      const t = Date.now();
      say(`фаза 1: копирую в фоне ${gb(u.bytes)} (${u.files} файлов) из ${real} в ${tmp}, низкий приоритет, без очереди`);
      await robo(real, tmp, { low: true, mt: 4, tolerate: true });
      say(`фаза 1 готова за ${Math.round((Date.now() - t) / 60000)} мин; фаза 2 — короткое переключение через очередь`);
      // фаза 2 ставится в очередь отдельной задачей: этап cache, сессия студии (ступень производства), оценка в секунды;
      // вес 2 — оба места: переключать папку, пока рендер пишет сегменты, нельзя (запись попала бы между папками)
      const r = spawnSync(process.execPath, [path.join(STUDIO_BIN, 'gpu.mjs'), 'run', '--session', 'Студия: кэш', '--label', 'кэш кадров: переключение на SSD проекта (секунды)', '--stage', 'cache', '--weight', '2', '--no-progress', '--', process.execPath, fileURLToPath(import.meta.url), 'home', '--swap'], { encoding: 'utf8', windowsHide: true, stdio: 'inherit' });
      return r.status ?? 1;
    }
    // фаза 2 (внутри задачи очереди): новое с D:, ссылка -> настоящая папка, ещё раз новое, сверка, удаление копии на D:
    if (!fs.existsSync(tmp)) { console.error(`нет фоновой копии ${tmp}: сначала cache.mjs home без --swap`); return 2; }
    const t = Date.now();
    await robo(real, tmp);
    try { fs.rmdirSync(SEGMENTS); } catch { try { fs.unlinkSync(SEGMENTS); } catch (e) { console.error(`ссылку не убрать (${e.code}): кэш остался на ${real}`); return 1; } }
    try { fs.renameSync(tmp, SEGMENTS); } catch (e) { fs.symlinkSync(real, SEGMENTS, 'junction'); console.error(`копия не встала на место (${e.code}): ссылка на ${real} возвращена`); return 1; }
    await robo(real, SEGMENTS);
    const missing = [];
    for (const e of fs.readdirSync(real, { withFileTypes: true })) {
      if (!e.isFile()) continue;
      let a1, b1; try { a1 = fs.statSync(path.join(real, e.name)).size; b1 = fs.statSync(path.join(SEGMENTS, e.name)).size; } catch { b1 = -1; }
      if (a1 !== b1) missing.push(e.name);
    }
    if (missing.length) say(`копия на D: оставлена (${real}): ${missing.length} файлов не совпали`);
    else { fs.rmSync(real, { recursive: true, force: true }); say(`копия на D: удалена: все файлы на месте`); }
    const w = where();
    say(`кэш снова ${w.path} (${gb(w.bytes)}), свободно на диске ${w.disk ? gb(w.disk.free) : '?'}; переключение за ${Math.round((Date.now() - t) / 1000)} с`);
    await sendEvent({ stage: 'check', status: 'done', session: 'Студия: кэш', message: `кэш кадров снова на SSD проекта: ${w.path} (${gb(w.bytes)}); переключение заняло ${Math.round((Date.now() - t) / 1000)} с`, source: 'agent' }).catch(() => {});
    return 0;
  }
  if (cmd === 'move') {
    const to = typeof a.to === 'string' ? path.resolve(a.to) : '';
    if (!to) { console.error('--to: новая папка кэша, например D:/maizen-cache/segments'); return 2; }
    if (isLink(SEGMENTS)) { say(`кэш уже ссылка: ${SEGMENTS} -> ${realOf(SEGMENTS)}`); return 0; }
    if (!fs.existsSync(SEGMENTS)) { console.error(`нет папки кэша ${SEGMENTS}`); return 2; }
    const u = usage(SEGMENTS), d = diskFree(path.parse(to).root);
    if (d && d.free < u.bytes + 5 * 1024 ** 3) { console.error(`на ${path.parse(to).root} свободно ${gb(d.free)}, кэшу нужно ${gb(u.bytes)} и запас`); return 2; }
    if (viaQueue({ label: `кэш кадров на другой диск (${gb(u.bytes)})`, stage: 'check', session: typeof a.session === 'string' ? a.session : undefined })) return new Promise(() => {});
    const robo = (from, dest) => {
      // robocopy: код меньше 8 = всё скопировано (1: были новые файлы, 0: нечего копировать)
      const r = spawnSync('robocopy', [from, dest, '/E', '/R:2', '/W:2', '/NFL', '/NDL', '/NP', '/NJH', '/MT:8'], { encoding: 'utf8', windowsHide: true, timeout: 3 * 3600 * 1000 });
      if (r.status === null || r.status >= 8) throw new Error(`robocopy ${from} -> ${dest}: код ${r.status}: ${(r.stdout || '').trim().split('\n').slice(-6).join(' ')}`);
    };
    const t = Date.now();
    fs.mkdirSync(to, { recursive: true });
    say(`копирую ${gb(u.bytes)} (${u.files} файлов) в ${to}`);
    robo(SEGMENTS, to);
    // старая папка в сторону одним переименованием, на её месте ссылка; занятая кем-то папка не переименуется:
    // тогда ничего не меняется (копия на новом месте останется, следующий перенос её докопирует)
    const old = `${SEGMENTS}.old-${process.pid}`;
    try { fs.renameSync(SEGMENTS, old); } catch (e) { console.error(`папку кэша занял другой процесс (${e.code}): кэш остался на месте, копия в ${to}; повтори позже`); return 1; }
    try { fs.symlinkSync(to, SEGMENTS, 'junction'); } catch (e) { fs.renameSync(old, SEGMENTS); console.error(`ссылка не создалась (${e.code}): кэш возвращён на место`); return 1; }
    robo(old, to);   // дописанное за время копии
    // старая копия удаляется, только если каждый её файл есть на новом месте того же размера
    const missing = [];
    for (const e of fs.readdirSync(old, { withFileTypes: true })) {
      if (!e.isFile()) continue;
      let a1, b1; try { a1 = fs.statSync(path.join(old, e.name)).size; b1 = fs.statSync(path.join(to, e.name)).size; } catch { b1 = -1; }
      if (a1 !== b1) missing.push(e.name);
    }
    if (missing.length) { say(`старая копия оставлена (${old}): ${missing.length} файлов не совпали, например ${missing.slice(0, 3).join(', ')}`); }
    else { fs.rmSync(old, { recursive: true, force: true }); say(`старая копия удалена: все ${u.files} файлов на новом месте`); }
    const w = where();
    say(`кэш теперь ${w.path} -> ${w.real}: ${gb(w.bytes)}, свободно на диске ${w.disk ? gb(w.disk.free) : '?'}; за ${Math.round((Date.now() - t) / 60000)} мин`);
    await sendEvent({ stage: 'check', status: 'done', session: sessionName(a.session), message: `кэш кадров перенесён: ${w.path} -> ${w.real} (${gb(w.bytes)})`, source: 'agent' }).catch(() => {});
    return 0;
  }
  console.error(`нет команды ${cmd}: where | film --ep F | show | move --to DIR`);
  return 2;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) process.exitCode = await main();
