#!/usr/bin/env node
// Проверка движка на всех нынешних планах: render-blocky --check по каждому плану, который сейчас идёт в ролики, и сравнение
// промахов до и после правки движка (studio/ENGINEER.md, шаг 5). Видеокарту не берёт: --check кадров не рисует.
//
//   node studio/tools/engine-check.mjs [--engine sancho-engine] [--out FILE.json] [--only part3,x05,episode1] [--jobs 1]
//   node studio/tools/engine-check.mjs --engine sancho-engine --out ДО.json --pair sancho-engine-<тема> --out-b ПОСЛЕ.json
//        оба движка одной задачей: каждый план проверяется сначала первым движком, сразу за ним вторым (между ними
//        секунды, план за это время не меняется); так сравнивают ветку с рабочим движком перед слиянием.
//        Заодно сверяются ключи кусков каждого плана на обоих движках (lib/enginekeys.mjs): в каких планах изменится
//        картинка. Итог пишется в ПОСЛЕ.json (picture), его спрашивает engine-merge.mjs; --no-keys пропускает
//   node studio/tools/engine-check.mjs --diff BEFORE.json AFTER.json [--all]
//
// Какие планы: фильм эпизода 1 (series/episode1/render/film.json, библиотека series/tests/town/lib) и части пляжа по порядку
// фильма (series/ep2-beach/scenes/film-list.txt, библиотека series/ep2-beach/lib); --plans A.json,B.json:LIB добавляет свои.
// Итог: по каждому плану пропуски и промахи стандарта (по нормам, с героем и планом), код выхода движка; --diff печатает,
// Тяжёлая задача (процессор на минуты): сама встаёт в очередь studio/bin/gpu.mjs (одна тяжёлая задача на машину,
// studio/machine.json; 26.11.2026 компьютер дважды выключился под нагрузкой, в том числе от двух таких прогонов сразу).
// что появилось и что ушло по каждой норме. Новый промах на плане, где этой нормы раньше не было, это поломка: разберись до слияния.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { spawn, execFileSync } from 'node:child_process';
import { PROJECT, SERIES, DATA, parseArgv, writeJsonAtomic, readJson } from '../lib/common.mjs';
import { ownPackages, tellOwn } from '../lib/enginecopy.mjs';
import { viaQueue } from '../lib/heavy.mjs';
import { pictureOf, pictureSum, pictureLines } from '../lib/enginekeys.mjs';

const a = parseArgv(process.argv.slice(2), ['all', 'help', 'quiet', 'no-keys']);
if (a.help) { console.log(fs.readFileSync(new URL(import.meta.url), 'utf8').split('\n').filter((l) => l.startsWith('//')).map((l) => l.slice(3)).join('\n')); process.exit(0); }

// ------------------------------------------------------------------ разбор вывода --check
/** вывод render-blocky --check -> { gaps: [{shot, text}], misses: [{rule, who, shot, text}], counts: {rule: n}, head,
 *  warns: [{rule, who, shot, text}], warnCounts: {rule: n} }; warns это правила на пробе (standard.ts, advisory): они ничего не останавливают */
export function parseCheck(out) {
  const res = { head: '', gaps: [], misses: [], counts: {}, warns: [], warnCounts: {}, feet: '' };
  let mode = null, rules = [];
  for (const raw of String(out).split(/\r?\n/)) {
    const line = raw.replace(/\s+$/, '');
    let m;
    if ((m = /^план (\S+): (.*)$/.exec(line))) { res.head = line; mode = /пропуск/.test(m[2]) && !/пропусков нет/.test(m[2]) ? 'gap' : null; continue; }
    if ((m = /^стандарт: промахи \((\d+): (.*)\):?$/.exec(line))) {
      mode = 'norm';
      for (const part of m[2].split(/,\s*/)) { const mm = /^(.*\S)\s+(\d+)$/.exec(part); if (mm) { res.counts[mm[1]] = Number(mm[2]); rules.push(mm[1]); } }
      rules.sort((x, y) => y.length - x.length);
      continue;
    }
    if (/^стандарт: предупреждения \(/.test(line)) { mode = 'warn'; continue; }
    if (line.startsWith('ступни:')) { res.feet = line; continue; }
    if (!line.startsWith('  ')) { if (line.trim()) mode = null; continue; }
    const body = line.trim();
    if (mode === 'gap') { const g = /план\s+(\d+)/.exec(body); res.gaps.push({ shot: g ? Number(g[1]) : null, text: body }); }
    else if (mode === 'warn') {
      const rule = body.startsWith('minecraft hold') ? 'minecraft hold' : body.split(/[\s:]/)[0];
      const rest = body.slice(rule.length);
      const who = /^\s+([^\s:]+):/.exec(rest)?.[1] || null;
      const sh = /план\s+(\d+)/.exec(rest);
      res.warns.push({ rule, who, shot: sh ? Number(sh[1]) : null, text: body });
      res.warnCounts[rule] = (res.warnCounts[rule] || 0) + 1;
    }
    else if (mode === 'norm') {
      const rule = rules.find((r) => body === r || body.startsWith(r + ' ') || body.startsWith(r + ':')) || body.split(/[\s:]/)[0];
      const rest = body.slice(rule.length);
      const who = /^\s+([^\s:]+):/.exec(rest)?.[1] || null;
      const sh = /план\s+(\d+)/.exec(rest);
      res.misses.push({ rule, who, shot: sh ? Number(sh[1]) : null, text: body });
    }
  }
  return res;
}

// ------------------------------------------------------------------ сравнение
function diff(before, after) {
  const key = (x) => `${x.rule}|${x.who || ''}|${x.shot ?? ''}`;
  const plans = new Set([...Object.keys(before.plans || {}), ...Object.keys(after.plans || {})]);
  const report = [];
  let added = 0, gone = 0, broke = 0, warned = 0, stops = 0;
  for (const id of [...plans].sort()) {
    const b = before.plans?.[id], f = after.plans?.[id];
    if (!b || !f) { report.push(`${id}: ${!b ? 'нет в первом прогоне' : 'нет во втором прогоне'}`); continue; }
    const bk = new Map(b.misses.map((x) => [key(x), x])), fk = new Map(f.misses.map((x) => [key(x), x]));
    const plus = f.misses.filter((x) => !bk.has(key(x))), minus = b.misses.filter((x) => !fk.has(key(x)));
    const newRules = [...new Set(plus.map((x) => x.rule))].filter((r) => !b.counts[r]);
    const gapPlus = f.gaps.length - b.gaps.length;
    const codeChanged = b.code !== f.code;
    const bw = b.warns || [], fw = f.warns || [];
    const warnPlus = fw.length - bw.length;
    if (!plus.length && !minus.length && !gapPlus && !codeChanged && !warnPlus && !a.all) continue;
    added += plus.length; gone += minus.length; if (newRules.length) broke++;
    report.push(`${id}: промахов ${b.misses.length} -> ${f.misses.length}${gapPlus ? `, пропусков ${b.gaps.length} -> ${f.gaps.length}` : ''}${codeChanged ? `, код ${b.code} -> ${f.code}` : ''}${newRules.length ? `   НОВЫЕ НОРМЫ: ${newRules.join(', ')}` : ''}${fw.length || bw.length ? `   предупреждений ${bw.length} -> ${fw.length}${fw.length ? ` (${Object.entries(f.warnCounts || {}).map(([k, v]) => `${k} ${v}`).join(', ')})` : ''}` : ''}`);
    warned += fw.length; stops += (f.code !== 0 && b.code === 0) ? 1 : 0;
    const byRule = (list) => { const m = {}; for (const x of list) (m[x.rule] ||= []).push(x); return m; };
    for (const [r, list] of Object.entries(byRule(plus))) { report.push(`  + ${r} ${list.length}`); for (const x of list.slice(0, 6)) report.push(`      ${x.text}`); if (list.length > 6) report.push(`      ... ещё ${list.length - 6}`); }
    for (const [r, list] of Object.entries(byRule(minus))) report.push(`  - ${r} ${list.length}${list.length <= 3 ? ': ' + list.map((x) => `${x.who || ''} план ${x.shot ?? '?'}`).join(', ') : ''}`);
  }
  report.unshift(`сравнение: ${before.engine?.head || '?'} -> ${after.engine?.head || '?'}; промахов прибавилось ${added}, ушло ${gone}; планов с новыми нормами ${broke}; предупреждений правил на пробе ${warned}; планов, которые проходили и перестали: ${stops}`);
  // картинка: в каких планах сменились ключи кусков (снято парой, --pair)
  report.push(...(after.picture ? pictureLines(after.picture) : ['картинка не сверена: второй прогон снят без ключей кадров (их снимает --pair)']));
  return report.join('\n');
}

if (typeof a.diff === 'string') {
  const before = readJson(path.resolve(a.diff), null), after = readJson(path.resolve(a._[0] || ''), null);
  if (!before || !after) { console.error('нужно два файла прогона: --diff BEFORE.json AFTER.json'); process.exit(2); }
  console.log(diff(before, after));
  process.exit(0);
}

// ------------------------------------------------------------------ прогон
const ENGINE = path.resolve(PROJECT, typeof a.engine === 'string' ? a.engine : 'sancho-engine');
const toolOf = (engine) => path.join(engine, 'packages/backends/own/tools/render-blocky.ts');
const TOOL = toolOf(ENGINE);
if (!fs.existsSync(TOOL)) { console.error(`нет движка: ${TOOL}`); process.exit(2); }
// второй движок той же задачей (--pair): план за планом, первый движок и сразу второй
const ENGINE_B = typeof a.pair === 'string' ? path.resolve(PROJECT, a.pair) : null;
// (копия ветки работает своими пакетами движка, а не пакетами рабочего: lib/enginecopy.mjs, 30.11.2026)
for (const dir of [ENGINE, ENGINE_B]) if (dir && fs.existsSync(path.join(dir, 'packages'))) { const line = tellOwn(dir, ownPackages(dir, path.join(PROJECT, 'sancho-engine'))); if (line) console.error(line); }
if (ENGINE_B && !fs.existsSync(toolOf(ENGINE_B))) { console.error(`нет движка: ${toolOf(ENGINE_B)}`); process.exit(2); }
if (ENGINE_B && typeof a['out-b'] !== 'string') { console.error('--pair: назови файл второго прогона --out-b ПОСЛЕ.json'); process.exit(2); }
// только через очередь: одна тяжёлая задача на машину
if (viaQueue({ label: `сверка планов: ${path.basename(ENGINE)}${ENGINE_B ? ` и ${path.basename(ENGINE_B)}` : ''}`, stage: 'check' })) await new Promise(() => {});

function currentPlans() {
  const out = [];
  const film = path.join(SERIES, 'episode1', 'render', 'film.json');
  if (fs.existsSync(film)) out.push({ id: 'episode1', plan: film, lib: path.join(SERIES, 'tests', 'town', 'lib') });
  const list = path.join(SERIES, 'ep2-beach', 'scenes', 'film-list.txt');
  if (fs.existsSync(list)) {
    for (const l of fs.readFileSync(list, 'utf8').split(/\r?\n/)) {
      const m = /scenes[\\/]([^\\/]+)[\\/][^\\/']+\.mp4/.exec(l);
      if (!m) continue;
      const plan = path.join(SERIES, 'ep2-beach', 'scenes', m[1], 'plan.json');
      if (fs.existsSync(plan)) out.push({ id: `ep2-beach/${m[1]}`, plan, lib: path.join(SERIES, 'ep2-beach', 'lib') });
    }
  }
  if (typeof a.plans === 'string') for (const spec of a.plans.split(',')) {
    const [p, lib] = spec.split(':').length > 2 ? [spec.slice(0, spec.lastIndexOf(':')), spec.slice(spec.lastIndexOf(':') + 1)] : spec.split(':');
    out.push({ id: path.relative(SERIES, path.dirname(path.resolve(p))).split(path.sep).join('/'), plan: path.resolve(p), lib: path.resolve(lib || path.join(path.dirname(path.resolve(p)), '..', '..', 'lib')) });
  }
  const only = typeof a.only === 'string' ? a.only.split(',').map((x) => x.trim()).filter(Boolean) : null;
  return only ? out.filter((p) => only.some((o) => p.id === o || p.id.endsWith('/' + o))) : out;
}

function runCheck(p, engine = ENGINE) {
  return new Promise((resolve) => {
    const t0 = Date.now();
    let out = '';
    const child = spawn(process.execPath, [toolOf(engine), p.plan, path.join(os.tmpdir(), `engine-check-${process.pid}.mp4`), '--lib', p.lib, '--check'], { cwd: engine, windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] });
    child.stdout.on('data', (c) => { out += c; });
    child.stderr.on('data', (c) => { const t = String(c); if (!/ExperimentalWarning|trace-warnings/.test(t)) out += t; });
    child.on('close', (code) => resolve({ ...p, code, sec: Math.round((Date.now() - t0) / 100) / 10, out }));
    child.on('error', (e) => resolve({ ...p, code: 127, sec: 0, out: String(e.message) }));
  });
}

const gitOf = (engine) => (args) => { try { return execFileSync('git', ['-C', engine, ...args], { encoding: 'utf8', windowsHide: true }).trim(); } catch { return ''; } };
const gitOut = gitOf(ENGINE);
const infoOf = (engine) => { const g = gitOf(engine); return { dir: engine, branch: g(['rev-parse', '--abbrev-ref', 'HEAD']), head: g(['rev-parse', '--short', 'HEAD']), dirty: !!g(['status', '--porcelain', '--untracked-files=no']) }; };

const plans = currentPlans();
// (по одному плану сразу; больше двух не даётся: проверка плана грузит ядро целиком, а задача идёт на половине ядер)
const jobs = Math.max(1, Math.min(2, Number(a.jobs) || 1));
const engineInfo = { dir: ENGINE, branch: gitOut(['rev-parse', '--abbrev-ref', 'HEAD']), head: gitOut(['rev-parse', '--short', 'HEAD']), dirty: !!gitOut(['status', '--porcelain', '--untracked-files=no']) };
console.log(`движок ${engineInfo.branch} ${engineInfo.head}${engineInfo.dirty ? ' (есть незакоммиченные правки)' : ''}: ${plans.length} планов, по ${jobs} сразу`);
const results = {}, resultsB = {}, pictures = {};
const record = (p, r) => { const parsed = parseCheck(r.out); return { plan: path.relative(PROJECT, p.plan).split(path.sep).join('/'), lib: path.relative(PROJECT, p.lib).split(path.sep).join('/'), code: r.code, sec: r.sec, ...parsed, ...(r.code && !parsed.head ? { error: r.out.split(/\r?\n/).filter(Boolean).slice(-6).join('\n') } : {}) }; };
let next = 0;
// не больше jobs процессов движка сразу, чьи бы они ни были: проверка первым движком, вторым, ключи. При --jobs 2 оба
// движка идут по плану одновременно (фильм эпизода 1 это половина всего прогона: его два движка больше не ждут друг
// друга); при --jobs 1 всё по очереди, как раньше
let free = jobs;
const waiters = [];
const slot = async (fn) => {
  if (free > 0) free--; else await new Promise((r) => waiters.push(r));
  try { return await fn(); } finally { const w = waiters.shift(); if (w) w(); else free++; }
};
async function worker() {
  while (next < plans.length) {
    const p = plans[next++];
    const [r, rb] = await Promise.all([slot(() => runCheck(p)), ENGINE_B ? slot(() => runCheck(p, ENGINE_B)) : null]);
    if (ENGINE_B) resultsB[p.id] = record(p, rb);
    if (ENGINE_B && !a['no-keys']) pictures[p.id] = await pictureOf(ENGINE, ENGINE_B, p, slot);
    const parsed = parseCheck(r.out);
    results[p.id] = { plan: path.relative(PROJECT, p.plan).split(path.sep).join('/'), lib: path.relative(PROJECT, p.lib).split(path.sep).join('/'), code: r.code, sec: r.sec, ...parsed, ...(r.code && !parsed.head ? { error: r.out.split(/\r?\n/).filter(Boolean).slice(-6).join('\n') } : {}) };
    if (!a.quiet) console.log(`  ${p.id.padEnd(18)} ${String(r.sec).padStart(5)} с  код ${r.code}  пропусков ${parsed.gaps.length}, промахов ${parsed.misses.length}${parsed.warns.length ? `, предупреждений ${parsed.warns.length}` : ''}${Object.keys(parsed.counts).length ? ` (${Object.entries(parsed.counts).map(([k, v]) => `${k} ${v}`).join(', ')})` : ''}${results[p.id].error ? `\n      ошибка: ${results[p.id].error.split('\n').at(-1)}` : ''}`);
  }
}
await Promise.all(Array.from({ length: jobs }, worker));
const ordered = Object.fromEntries(plans.map((p) => [p.id, results[p.id]]));
const outFile = path.resolve(typeof a.out === 'string' ? a.out : path.join(DATA, 'engine-check', `${engineInfo.head || 'engine'}.json`));
fs.mkdirSync(path.dirname(outFile), { recursive: true });
writeJsonAtomic(outFile, { time: new Date().toISOString(), engine: engineInfo, plans: ordered });
const total = Object.values(ordered).reduce((s, r) => s + r.misses.length, 0);
console.log(`итог: промахов ${total}, планов с ошибкой движка ${Object.values(ordered).filter((r) => r.error).length}; записано ${outFile}`);
if (ENGINE_B) {
  const infoB = infoOf(ENGINE_B), orderedB = Object.fromEntries(plans.map((p) => [p.id, resultsB[p.id]])), outB = path.resolve(a['out-b']);
  fs.mkdirSync(path.dirname(outB), { recursive: true });
  // (picture.base: с каким коммитом рабочего движка сверены ключи; engine-merge сверяет его с вершиной work/win)
  const picture = a['no-keys'] ? null : { base: engineInfo.head, ...pictureSum(Object.fromEntries(plans.map((p) => [p.id, pictures[p.id]]))) };
  writeJsonAtomic(outB, { time: new Date().toISOString(), engine: infoB, plans: orderedB, ...(picture ? { picture } : {}) });
  if (picture) console.log(pictureLines(picture).join('\n'));
  console.log(`второй движок ${infoB.branch} ${infoB.head}${infoB.dirty ? ' (есть незакоммиченные правки)' : ''}: промахов ${Object.values(orderedB).reduce((s, r) => s + r.misses.length, 0)}, планов с ошибкой движка ${Object.values(orderedB).filter((r) => r.error).length}; записано ${outB}`);
  console.log(`сравнить: node studio/tools/engine-check.mjs --diff "${outFile}" "${outB}"`);
}
