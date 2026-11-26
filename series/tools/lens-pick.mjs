#!/usr/bin/env node
// Автоподбор ракурса на план (эпизод 1): биту, чей план проверка называет по камере, подбирается объектив рядом с
// исходным, где лица героя плана и говорящего видны, перед ними нет тел и предметов места, фигура не мелкая.
//
//   node series/tools/lens-pick.mjs [s04,s05] [--dry] [--jobs 2]
//   --dry   только замер и отчёт «было / стало»: правки объективов и планы сцен не пишутся
//
// Зачем (координатор, 26.11.2026): ручная перестановка 55 сцен эпизода 1 оценена в 3-5 часов, ошибки однотипные: спины
// и тела у объектива, столбы и листва перед героями, мелкие фигуры на общих планах, затылки. Проход fix.mjs --crowd
// подбирает объектив по одной мерке (чужое тело); здесь мерка вся камера плана.
//
// Что считается ошибкой плана (вес): back, blocked, sight, lens, lost «герой плана вне кадра» (3); crowd, screen, fore, veil, hand, small (2);
// headroom (1); camera (2): склейка с соседним планом почти той же камерой (скачок на месте) лечится азимутом.
// crowd: чужое тело закрывает от 20% кадра дольше 0,4 с (правило crowd движка); small: лицо героя плана ниже
// 5% высоты кадра не на первом плане сцены (hero-face той же проверки).
//
// Что пробуется у бита с ошибкой: тот же объектив с азимутом рядом с исходным (±15, ±30, ±45 градусов), и на шаг
// крупнее (wide -> full -> medium), если фигура мелкая или кадр закрыт, пока крупных планов в сцене не больше нормы
// faces; затылок с объективом за спиной героя ещё и спереди с той же стороны оси (az -100 -> -65; s17b план 8).
// Средний план крупным (medium -> close) не лечит: проба 26.11 на 4 битах, 0 из 4. Чего не делает: не переходит ось (знак азимута исходного плана остаётся), не снимает сверху (вкус владельца: сверху герои
// мелкие, лица это макушки), не меняет героя плана, его длину и склейки. Берётся объектив с наименьшим весом ошибок,
// при равенстве ближайший к исходному; сцене в целом не стало лучше: правки прохода снимаются.
//
// Правки пишутся туда же, куда их пишет fix.mjs (series/episode1/fix/<сцена>.json, поле lensPick говорит, что было и
// что стало), план сцены пересобирается. MAIZEN_FIX_DIR, MAIZEN_SCENES_DIR, MAIZEN_ENGINE: другие папки (пробы).
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseScript, buildScene } from './stagekit.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SERIES = path.resolve(HERE, '..');
const ENGINE = process.env.MAIZEN_ENGINE ? path.resolve(process.env.MAIZEN_ENGINE) : path.resolve(SERIES, '..', 'sancho-engine');
const EP = path.join(SERIES, 'episode1');
const LIB = path.join(SERIES, 'tests', 'town', 'lib');
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const only = args[0] && !args[0].startsWith('--') ? new Set(args[0].split(',')) : null;
const DRY = args.includes('--dry'), JOBS = Number(opt('--jobs', 2));
const REAL_FIX = process.env.MAIZEN_FIX_DIR ? path.resolve(process.env.MAIZEN_FIX_DIR) : path.join(EP, 'fix');
const WORK = fs.mkdtempSync(path.join(os.tmpdir(), 'lens-pick-'));
// (проба: правки читаются из копии во временной папке и остаются в ней)
if (DRY) { fs.mkdirSync(path.join(WORK, 'fix'), { recursive: true }); for (const f of fs.existsSync(REAL_FIX) ? fs.readdirSync(REAL_FIX) : []) fs.copyFileSync(path.join(REAL_FIX, f), path.join(WORK, 'fix', f)); process.env.MAIZEN_FIX_DIR = path.join(WORK, 'fix'); }
const FIX_DIR = process.env.MAIZEN_FIX_DIR ? path.resolve(process.env.MAIZEN_FIX_DIR) : REAL_FIX;
const SCENES_DIR = DRY ? path.join(WORK, 'scenes') : process.env.MAIZEN_SCENES_DIR ? path.resolve(process.env.MAIZEN_SCENES_DIR) : path.join(EP, 'scenes');

/** вес ошибки камеры по виду строки проверки */
const WEIGHT = { back: 3, blocked: 3, sight: 3, lens: 3, lost: 3, camera: 2, crowd: 2, screen: 2, fore: 2, veil: 2, hand: 2, small: 2, headroom: 1 };
const SMALL = 50;
/** азимут рецепта объектива, когда бит его не называет (sancho-engine, stager.ts) */
const RECIPE_AZ = { face: 8, close: 14, medium: 20, full: 24, wide: 28, low: 16, worm: 10, high: 20, top: 0, side: 80, behind: 158 };
const CLOSER = { wide: 'full', full: 'medium' };
const STEPS = [15, -15, 30, -30, 45, -45];

const takes = (() => { const f = path.join(EP, 'voice', 'takes.json'); return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {}; })();
const scenes = fs.readdirSync(path.join(EP, 'script')).filter((f) => f.endsWith('.txt')).sort()
  .flatMap((f) => parseScript(fs.readFileSync(path.join(EP, 'script', f), 'utf8'), path.join(EP, 'script', f)))
  .filter((sc) => !only || only.has(sc.id));

function check(planFile) {
  return new Promise((resolve) => {
    const p = spawn(process.execPath, ['--no-warnings', 'packages/backends/own/tools/render-blocky.ts', planFile, 'x.mp4', '--lib', LIB, '--check', '--crowd'], { cwd: ENGINE, windowsHide: true });
    let out = '';
    p.stdout.on('data', (d) => { out += d; });
    p.stderr.on('data', (d) => { out += d; });
    p.on('close', () => resolve(out));
  });
}

/** ошибки камеры по планам из ответа проверки: Map(план -> Map(вид -> пояснение)) */
function camErrors(said, firstShot = 1) {
  const by = new Map();
  const add = (shot, kind, note) => { const m = by.get(shot) ?? new Map(); if (!m.has(kind)) m.set(kind, note); by.set(shot, m); };
  for (const raw of said.split(/\r?\n/)) {
    const line = raw.trim();
    // (crowd: по строке правила движка, оно знает срок 0,4 с и принятое в плане (accept). Доля кадра в любой миг
    // (crowd-share) ошибкой не считается: 26.11 по кадрам s36 план 6, s31c план 9, s08b план 8 чужое тело мелькает
    // у края кадра меньше 0,4 с, лицо героя открыто, переставлять там нечего)
    if (/^crowd-share /.test(line)) continue;
    let m = /^crowd \S+: план (\d+), тело (\S+) у объектива [\d.]+ с закрывает до (\d+)% кадра/.exec(line);
    if (m) { add(Number(m[1]), 'crowd', `${m[3]}% ${m[2]}`); continue; }
    m = /^hero-face (\d+) \S+ (\d+)/.exec(line);
    if (m) { const tall = Number(m[2]); if (tall > 0 && tall < SMALL && Number(m[1]) !== firstShot) add(Number(m[1]), 'small', `лицо ${(tall / 10).toFixed(1)}% кадра`); continue; }
    // (faces: доля крупных планов сцены выше нормы; строка о сцене, не о плане: в счёт ошибок камеры не идёт)
    if (/^faces:/.test(line)) { by.faces = true; continue; }
    m = /^([a-z]+)\b[^:]*:/.exec(line);
    if (!m || WEIGHT[m[1]] === undefined || m[1] === 'crowd' || m[1] === 'small') continue;
    // (lost: только «герой плана вне кадра»; предмет, что двоится или мигает, объективом не лечится)
    if (m[1] === 'lost' && !line.includes('герой плана вне кадра')) continue;
    for (const x of line.matchAll(/план (\d+)/g)) add(Number(x[1]), m[1], '');
  }
  return by;
}
const weightOf = (kinds) => [...(kinds?.keys() ?? [])].reduce((t, k) => t + WEIGHT[k], 0);
const say = (kinds) => (kinds?.size ? [...kinds].map(([k, note]) => (note ? `${k} ${note}` : k)).join(', ') : 'чисто');

async function pickScene(sc) {
  const fixFile = path.join(FIX_DIR, `${sc.id}.json`), out = path.join(SCENES_DIR, sc.id, 'plan.json');
  const read = () => (fs.existsSync(fixFile) ? JSON.parse(fs.readFileSync(fixFile, 'utf8')) : {});
  const write = (fixes) => { fs.mkdirSync(path.dirname(fixFile), { recursive: true }); fs.writeFileSync(fixFile, JSON.stringify(fixes, null, 1)); };
  const tmp = path.join(WORK, `${sc.id}.plan.json`);
  const measure = async (file) => {
    const { plan } = buildScene(sc, takes);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    const text = JSON.stringify(plan, null, 1);
    if (!fs.existsSync(file) || fs.readFileSync(file, 'utf8') !== text) fs.writeFileSync(file, text);
    return { plan, err: camErrors(await check(file)) };
  };
  const shotsOf = (plan, b) => plan._beatOf.flatMap((x, i) => (x === b ? [i + 1] : []));
  /** ошибки бита: объединение по его планам */
  const ofBeat = (m, b) => { const all = new Map(); for (const n of shotsOf(m.plan, b)) for (const [k, note] of m.err.get(n) ?? []) if (!all.has(k)) all.set(k, note); return all; };
  const total = (m) => [...m.err.values()].reduce((t, kinds) => t + weightOf(kinds), 0);
  const count = (m) => { const c = {}; for (const kinds of m.err.values()) for (const k of kinds.keys()) c[k] = (c[k] ?? 0) + 1; return c; };
  const sayCount = (c) => (Object.keys(c).length ? Object.entries(c).sort((p, q) => q[1] - p[1]).map(([k, n]) => `${k} ${n}`).join(', ') : 'нет');

  const base = read();
  const now = await measure(DRY ? tmp : out);
  const beats = [...new Set(now.plan._beatOf)].filter((b) => b !== undefined && weightOf(ofBeat(now, b)) > 0);
  const before = { total: total(now), count: count(now) };
  if (!beats.length) { console.log(`${sc.id}: ошибок камеры нет`); return { id: sc.id, before: 0, after: 0, lines0: 0, lines1: 0, changed: 0 }; }
  // объективы на пробу каждому биту
  const was = new Map(), cands = new Map();
  for (const b of beats) {
    const beat = { ...sc.beats[b], ...(base[b] ?? {}) }, lens = beat.lens, az = beat.az ?? RECIPE_AZ[lens] ?? 20, kinds = ofBeat(now, b);
    was.set(b, { lens, az, kinds, shots: shotsOf(now.plan, b) });
    const list = [];
    // (ось: знак азимута остаётся; спереди остаётся спереди, сзади сзади)
    const sign = az < 0 ? -1 : 1, front = Math.abs(az) <= 90;
    const near = (v) => { const a = Math.abs(v); return Math.sign(v || sign) === sign && (front ? a >= 4 && a <= 85 : a >= 95 && a <= 176); };
    for (const d of STEPS) if (near(az + d)) list.push({ az: az + d });
    const closer = CLOSER[lens];
    const shut = kinds.has('crowd') || kinds.has('fore') || kinds.has('screen') || kinds.has('veil') || kinds.has('blocked');
    if (closer && (kinds.has('small') || shut)) { list.push({ lens: closer, az }); if (near(az + 20 * sign)) list.push({ lens: closer, az: az + 20 * sign }); }
    // (затылок с объективом за спиной героя, поставленным не рецептом behind: та же сторона оси, но спереди)
    if (kinds.has('back') && !front && lens !== 'behind') { const m = 180 - Math.abs(az); for (const d of [0, 15, -15]) if (m + d >= 20 && m + d <= 85) list.push({ az: sign * (m + d) }); }
    cands.set(b, list);
  }
  // по одной сборке сцены на номер пробы: биты друг другу почти не мешают (объектив героев не двигает), итог сверяется
  const best = new Map(beats.map((b) => [b, { w: weightOf(was.get(b).kinds), cand: null, kinds: was.get(b).kinds }]));
  const most = Math.max(...beats.map((b) => cands.get(b).length));
  for (let k = 0; k < most; k++) {
    const fixes = structuredClone(base);
    const tried = beats.filter((b) => cands.get(b)[k]);
    for (const b of tried) fixes[b] = { ...(fixes[b] ?? {}), ...cands.get(b)[k] };
    write(fixes);
    let m;
    try { m = await measure(tmp); } catch { continue; }   // (объектив, которым этот бит снимать нельзя: постановщик отказал)
    for (const b of tried) {
      const kinds = ofBeat(m, b), w = weightOf(kinds), c = cands.get(b)[k], x = best.get(b), w0 = was.get(b);
      if (!shotsOf(m.plan, b).length) continue;
      const far = (cand) => (cand ? Math.abs((cand.az ?? w0.az) - w0.az) + (cand.lens && cand.lens !== w0.lens ? 20 : 0) : 0);
      if (w < x.w || (w === x.w && x.cand && far(c) < far(x.cand))) best.set(b, { w, cand: c, kinds });
    }
  }
  // взять лучшее, собрать сцену, сверить итог
  const fixes = structuredClone(base);
  const rows = [];
  let changed = 0;
  for (const b of beats) {
    const x = best.get(b), w0 = was.get(b), where = `план ${w0.shots.join(', ')}`;
    if (!x.cand) { rows.push(`${sc.id}: ${where}: ${say(w0.kinds)}: объектива лучше рядом не нашлось (${w0.lens} az ${w0.az}): переставить героев`); continue; }
    const lens = x.cand.lens ?? w0.lens, az = x.cand.az ?? w0.az;
    fixes[b] = { ...(fixes[b] ?? {}), ...x.cand, lensPick: `${w0.lens} az ${w0.az}: ${say(w0.kinds)} -> ${lens} az ${az}: ${say(x.kinds)}` };
    rows.push(`${sc.id}: ${where}: было ${say(w0.kinds)} (${w0.lens} az ${w0.az}) -> стало ${say(x.kinds)} (${lens} az ${az})`);
    changed++;
  }
  write(fixes);
  let end = await measure(DRY ? tmp : out);
  // (крупных планов стало больше нормы сцены: подборы объектива крупнее сняты, остальные остаются)
  if (end.err.faces && !now.err.faces) {
    for (let i = 0; i < beats.length; i++) {
      const b = beats[i], w0 = was.get(b);
      if (!best.get(b).cand?.lens) continue;
      if (base[b]) fixes[b] = structuredClone(base[b]); else delete fixes[b];
      best.get(b).cand = null; changed--;
      rows[i] = `${sc.id}: план ${w0.shots.join(', ')}: ${say(w0.kinds)}: объектив крупнее лечит, но крупных в сцене стало бы больше нормы (faces): переставить героев`;
    }
    write(fixes); end = await measure(DRY ? tmp : out);
  }
  if (changed && total(end) >= before.total) {
    console.log(`${sc.id}: после смены объективов вес ошибок камеры ${total(end)} (было ${before.total}): сцене не лучше, правки прохода сняты`);
    write(base); changed = 0; end = await measure(DRY ? tmp : out);
  } else for (const r of rows) console.log(r);
  const lines0 = Object.values(before.count).reduce((t, n) => t + n, 0), c1 = count(end), lines1 = Object.values(c1).reduce((t, n) => t + n, 0);
  console.log(`${sc.id}: ошибок камеры было ${lines0} (${sayCount(before.count)}), стало ${lines1} (${sayCount(c1)}); объектив сменён у ${changed} из ${beats.length} битов${DRY ? ' (проба: ничего не записано)' : ''}`);
  return { id: sc.id, before: before.total, after: total(end), lines0, lines1, changed };
}

const results = [];
let next = 0;
const t0 = Date.now();
await Promise.all(Array.from({ length: Math.max(1, Math.min(JOBS, scenes.length)) }, async () => {
  while (next < scenes.length) {
    const sc = scenes[next++];
    try { results.push(await pickScene(sc)); } catch (e) { console.log(`${sc.id}: ошибка: ${String(e.message).slice(0, 200)}`); }
  }
}));
try { fs.rmSync(WORK, { recursive: true, force: true }); } catch { /* */ }
const sum = (k) => results.reduce((t, r) => t + r[k], 0);
console.log(`итого: сцен ${results.length}, ошибок камеры было ${sum('lines0')}, стало ${sum('lines1')}; объектив сменён у ${sum('changed')} битов; ${Math.round((Date.now() - t0) / 1000)} с${DRY ? '; проба: ничего не записано' : ''}`);
