// The fixer of episode 1: builds a scene (stagekit.mjs), runs the engine's checks on it (render-blocky --check) and
// changes the lens of every beat whose shot has a gap of the lens (a lens in a block, a hero out of sight, a hero
// behind another body, a hand over a face): another side round the hero, then a wider recipe. Round after round until
// the lens gaps are gone or the tries run out. Gaps of the actors themselves (a body in a wall, under the ground, feet
// that slide, an idle hero) are printed for the author: they need the script changed.
//
//   node series/tools/fix.mjs [s01,s02] [--rounds 5] [--jobs 3]
//   node series/tools/fix.mjs [s01,s02] --crowd     после обычных кругов: проход «чужое тело у объектива»
//
// --crowd (аниматор эпизода 1, 26.11.2026: около 25 планов двоих-троих, где спина или рука другого героя закрывает от
// четверти до половины кадра; поворот камеры руками в 13 планах не помог). Единого рецепта нет: на улице помогает
// подъём камеры (31% кадра → 8%), в комнате она упирается в потолок (100%), где-то помогает другая сторона. Поэтому
// проход меряет: движок печатает долю кадра под чужим телом по каждому плану (render-blocky --check --crowd), проход
// собирает сцену с каждым объективом из CROWD_TRIES и каждому биту берёт тот, где доля меньше всего и нет пропусков
// камеры. Меняет только биты, где доля от 20% кадра и стала заметно меньше.
// MAIZEN_FIX_DIR, MAIZEN_SCENES_DIR, MAIZEN_ENGINE: другие папки правок, планов и движка (пробы не пишут в фильм).
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseScript, buildScene } from './stagekit.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SERIES = path.resolve(HERE, '..');
const ENGINE = process.env.MAIZEN_ENGINE ? path.resolve(process.env.MAIZEN_ENGINE) : path.resolve(SERIES, '..', 'sancho-engine');
const EP = path.join(SERIES, 'episode1');
const LIB = path.join(SERIES, 'tests', 'town', 'lib');
const FIX_DIR = process.env.MAIZEN_FIX_DIR ? path.resolve(process.env.MAIZEN_FIX_DIR) : path.join(EP, 'fix');
const SCENES_DIR = process.env.MAIZEN_SCENES_DIR ? path.resolve(process.env.MAIZEN_SCENES_DIR) : path.join(EP, 'scenes');
/** объективы прохода --crowd: выше камера, сверху, другая сторона, крупнее, шире; выбирает замер, а не порядок */
// (no 'top' and no 'high': from above the heroes are tiny and their faces are crowns, the owner's taste 1 and 3, sheets of 26.11)
const CROWD_TRIES = [{ az: 60 }, { az: -60 }, { az: 120 }, { az: -120 }, { lens: 'face' }, { lens: 'close', az: 15 }, { lens: 'medium', az: 40 }, { lens: 'full', az: -40 }];
/** от какой доли кадра под чужим телом бит перебирается и на сколько она должна упасть, чтобы объектив сменился, % */
const CROWD_FROM = 20, CROWD_GAIN = 8;
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const only = args[0] && !args[0].startsWith('--') ? new Set(args[0].split(',')) : null;
const ROUNDS = Number(opt('--rounds', 5)), JOBS = Number(opt('--jobs', 3));
const CROWD = args.includes('--crowd');
const LENS_KINDS = new Set(['lens', 'sight', 'blocked', 'hand']);
const TRIES = [{ az: 60 }, { az: -60 }, { az: 120 }, { az: -120 }, { az: 30 }, { az: -30 }, { az: 160 }, { az: 90 }, { az: -90 }, { az: -160 }, { lens: 'medium', az: 40 }, { lens: 'full', az: -40 }, { lens: 'full', az: 100 }, { lens: 'medium', az: -100 }, { lens: 'close', az: 0 }, { lens: 'high', az: 30 }];

const takes = (() => { const f = path.join(EP, 'voice', 'takes.json'); return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {}; })();
const scenes = fs.readdirSync(path.join(EP, 'script')).filter((f) => f.endsWith('.txt')).sort()
  .flatMap((f) => parseScript(fs.readFileSync(path.join(EP, 'script', f), 'utf8'), path.join(EP, 'script', f)))
  .filter((sc) => !only || only.has(sc.id));

function check(planFile, crowd = false) {
  return new Promise((resolve) => {
    const p = spawn(process.execPath, ['packages/backends/own/tools/render-blocky.ts', planFile, 'x.mp4', '--lib', LIB, '--check', ...(crowd ? ['--crowd'] : [])], { cwd: ENGINE, windowsHide: true });
    let out = '';
    p.stdout.on('data', (d) => (out += d)); p.stderr.on('data', (d) => (out += d));
    p.on('close', () => resolve(out));
  });
}
/** доля кадра под чужим телом по планам (строки crowd-share проверки с --crowd): Map(план -> { share, by }) */
function sharesOf(out) {
  const m = new Map();
  for (const line of out.split(/\r?\n/)) { const x = /^crowd-share (\d+) \S+ (\d+) (\S+)/.exec(line); if (x) m.set(Number(x[1]), { share: Number(x[2]), by: x[3] }); }
  return m;
}
/** the gaps of a check: kind, who, the shots (1-based) */
function gapsOf(out) {
  const gaps = [];
  let inGaps = false;
  for (const line of out.split(/\r?\n/)) {
    if (/пропуски \(/.test(line)) { inGaps = true; continue; }
    if (/^ступни:|^стандарт:/.test(line)) inGaps = false;
    if (!inGaps) continue;
    const m = /^\s+([a-z]+) ([^:]*):(.*)$/.exec(line);
    if (!m) continue;
    const shots = [...m[3].matchAll(/план (\d+)/g)].map((x) => Number(x[1]));
    gaps.push({ kind: m[1], who: m[2].trim(), shots, text: line.trim() });
  }
  return gaps;
}

/** the misses of the standard of a check: kind (one or two words), who, the shots (1-based), the text */
const TWO = new Set(['face pair', 'fx source', 'face art', 'empty black', 'wpm minute', 'held prop', 'music loop', 'music quiet']);
function normsOf(out) {
  const res = [];
  let inN = false;
  for (const line of out.split(/\r?\n/)) {
    if (/^стандарт: промахи/.test(line)) { inN = true; continue; }
    if (!inN) continue;
    if (!/^\s+\S/.test(line)) { inN = false; continue; }
    const m = /^\s+([^:]+):(.*)$/.exec(line);
    if (!m) continue;
    const words = m[1].trim().split(/\s+/);
    const kind = TWO.has(`${words[0]} ${words[1]}`) ? `${words[0]} ${words[1]}` : words[0];
    const who = words.slice(kind.split(' ').length).join(' ');
    res.push({ kind, who, shots: [...m[2].matchAll(/план (\d+)/g)].map((x) => Number(x[1])), text: line.trim() });
  }
  return res;
}
// the misses the fixer mends by itself: a frozen hero is woken, a hand over a face or the eyes over the top of the
// frame is a lens to change (never accepted: the owner's rule about hands over faces)
const NORM_LENS = new Set(['hand', 'headroom', 'fore', 'veil']);

async function fixScene(sc) {
  const fixFile = path.join(FIX_DIR, `${sc.id}.json`);
  const fixes = fs.existsSync(fixFile) ? JSON.parse(fs.readFileSync(fixFile, 'utf8')) : {};
  const out = path.join(SCENES_DIR, sc.id, 'plan.json');
  let last = [];
  for (let round = 1; round <= ROUNDS; round++) {
    const { plan } = buildScene(sc, takes);
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, JSON.stringify(plan, null, 1));
    const said = await check(out);
    const gaps = gapsOf(said), norms = normsOf(said);
    last = [...gaps, ...norms.filter((n) => NORM_LENS.has(n.kind) || n.kind === 'frozen').map((n) => ({ ...n, norm: true }))];
    let changedBody = false;
    // a hero frozen in a shot: asleep, it is let be; awake, it moves at the start of the stillness and every 1.4 s of it
    for (const g of norms.filter((n) => n.kind === 'frozen')) {
      const m = /план (\d+), ([\d.]+) с подряд неподвижен \(с ([\d.]+) с плана\)/.exec(g.text);
      if (!m) continue;
      const shot = Number(m[1]), len = Number(m[2]), from = Number(m[3]), b = plan._beatOf[shot - 1];
      const actor = plan.shots[shot - 1]?.actors?.[g.who];
      if (actor && (actor.pose === 'sleep_back' || actor.eyes === 'closed')) {
        const f = (fixes._accept ??= []), gap = `frozen ${g.who}@${shot}`;
        if (!f.some((x) => x.gap === gap)) { f.push({ gap, why: 'спит: лежит в кровати с закрытыми глазами' }); changedBody = true; }
        continue;
      }
      // a body on the ground (sitting, fallen) does not bob: the pose it has at the moment of the stillness tells
      const poseAt = actor ? [actor.pose, ...(actor.act ?? []).filter((x) => x.pose && (x.t ?? 0) <= from + 0.05).map((x) => x.pose)].filter(Boolean).pop() : null;
      if (poseAt && /^(sit|fall|lie|kneel)/.test(poseAt)) {
        const f = (fixes._accept ??= []), gap = `frozen ${g.who}@${shot}`;
        if (!f.some((x) => x.gap === gap)) { f.push({ gap, why: `тело на земле (${poseAt}): сидит или лежит, живут голова, взгляд и лицо` }); changedBody = true; }
        continue;
      }
      const first = plan._beatOf.indexOf(b), offset = plan.shots.slice(first, shot - 1).reduce((t, x) => t + x.dur, 0);
      const f = (fixes[b] ??= { _try: -1 }), wake = (f.wake ??= {});
      const have = [wake[g.who] ?? []].flat();
      for (let t = from + 0.3; t < from + len - 0.2; t += 1.4) {
        const at = Math.round((offset + t) * 100) / 100;
        if (!have.some((x) => Math.abs(x - at) < 0.5)) { have.push(at); changedBody = true; }
      }
      wake[g.who] = have.sort((x, y) => x - y);
    }
    for (const g of gaps.filter((g) => g.kind === 'idle')) {
      const m = /план (\d+), [\d.]+ с стоит в кадре без дела \(с ([\d.]+) с плана\)/.exec(g.text);
      if (!m) continue;
      const shot = Number(m[1]), b = plan._beatOf[shot - 1];
      const first = plan._beatOf.indexOf(b), offset = plan.shots.slice(first, shot - 1).reduce((t, x) => t + x.dur, 0);
      const t = Math.round((offset + Number(m[2]) + 0.25) * 100) / 100;
      const f = (fixes[b] ??= { _try: -1 }), wake = (f.wake ??= {});
      const have = [wake[g.who] ?? []].flat();
      if (!have.some((x) => Math.abs(x - t) < 0.5)) { wake[g.who] = [...have, t].sort((x, y) => x - y); changedBody = true; }
    }
    for (const g of gaps.filter((g) => g.kind === 'slide')) {
      const m = /план (\d+), ступни проехали по земле ([\d.]+)/.exec(g.text);
      if (!m || Number(m[2]) > 0.6) continue;
      const f = (fixes._accept ??= []);
      const gap = `slide ${g.who}@${m[1]}`;
      if (!f.some((x) => x.gap === gap)) { f.push({ gap, why: 'резкая смена позы (испуг, прыжок, рывок): ступни сдвигаются на долю шага' }); changedBody = true; }
    }
    const lensGaps = [...gaps.filter((g) => LENS_KINDS.has(g.kind)), ...norms.filter((n) => NORM_LENS.has(n.kind))];
    if (!lensGaps.length && !changedBody) break;
    if (!lensGaps.length) { fs.writeFileSync(fixFile, JSON.stringify(fixes, null, 1)); continue; }
    // a gap on a second angle of a beat (the engine cuts a long line by itself): first that beat without the cut
    const second = new Set(lensGaps.flatMap((g) => g.shots.filter((s) => s > 1 && plan._beatOf[s - 2] === plan._beatOf[s - 1]).map((s) => plan._beatOf[s - 1])));
    const beats = new Set(lensGaps.flatMap((g) => g.shots.map((s) => plan._beatOf[s - 1])).filter((b) => b !== undefined));
    let changed = false;
    for (const b of second) if (!fixes[b] || fixes[b].cut !== false) { fixes[b] = { ...(fixes[b] ?? { _try: -1 }), cut: false }; beats.delete(b); changed = true; }
    for (const b of beats) {
      const f = fixes[b] ?? { _try: -1 };
      const next = f._try + 1;
      if (next >= TRIES.length) continue;
      fixes[b] = { ...TRIES[next], _try: next, ...(f.cut === false ? { cut: false } : {}), ...(f.wake ? { wake: f.wake } : {}) };
      changed = true;
    }
    fs.mkdirSync(path.dirname(fixFile), { recursive: true });
    fs.writeFileSync(fixFile, JSON.stringify(fixes, null, 1));
    if (!changed) break;
  }
  const lens = last.filter((g) => LENS_KINDS.has(g.kind) || NORM_LENS.has(g.kind)), body = last.filter((g) => !LENS_KINDS.has(g.kind) && !NORM_LENS.has(g.kind) && g.kind !== 'sound');
  console.log(`${sc.id}: ${last.length ? `пропуски: камера ${lens.length}, тела ${body.length}` : 'чисто'}`);
  for (const g of body) console.log(`   ${g.text.slice(0, 200)}`);
  for (const g of lens) console.log(`   (камера) ${g.text.slice(0, 160)}`);
  if (CROWD) await crowdPass(sc, fixFile, out);
  return { id: sc.id, gaps: last };
}

/** Проход «чужое тело у объектива»: каждому биту, где чужое тело закрывает от CROWD_FROM % кадра, объектив, с которым
 *  доля меньше всего и у плана нет пропусков камеры. Сцена собирается по разу на объектив: биты друг другу не мешают
 *  (объектив героев не двигает). */
async function crowdPass(sc, fixFile, out) {
  const read = () => (fs.existsSync(fixFile) ? JSON.parse(fs.readFileSync(fixFile, 'utf8')) : {});
  const write = (fixes) => { fs.mkdirSync(path.dirname(fixFile), { recursive: true }); fs.writeFileSync(fixFile, JSON.stringify(fixes, null, 1)); };
  const tmp = path.join(path.dirname(out), 'plan.crowd.json');
  const measure = async (file) => {
    const { plan } = buildScene(sc, takes);
    fs.mkdirSync(path.dirname(file), { recursive: true });
    fs.writeFileSync(file, JSON.stringify(plan, null, 1));
    const said = await check(file, true);
    const bad = new Set([...gapsOf(said).filter((g) => LENS_KINDS.has(g.kind)), ...normsOf(said).filter((n) => NORM_LENS.has(n.kind) || n.kind === 'back')].flatMap((g) => g.shots));
    return { plan, shares: sharesOf(said), bad };
  };
  const base = read();
  const now = await measure(out);
  if (!now.shares.size) { console.log(`${sc.id}: --crowd: движок не печатает доли (нужен движок с render-blocky --check --crowd)`); return; }
  // биты, у которых хоть один план закрыт чужим телом (объектив бита меняет все его планы: мера по худшему из них)
  const first = (plan, b) => plan._beatOf.indexOf(b) + 1;
  const shotsOf = (plan, b) => plan._beatOf.flatMap((x, i) => (x === b ? [i + 1] : []));
  const worst = (m, b) => shotsOf(m.plan, b).map((n) => ({ n, ...(m.shares.get(n) ?? { share: 0, by: '-' }) })).sort((p, q) => q.share - p.share)[0] ?? { n: 0, share: 0, by: '-' };
  const beats = [...new Set(now.plan._beatOf)].filter((b) => b !== undefined && worst(now, b).share >= CROWD_FROM);
  const over = (m) => [...m.shares.values()].filter((v) => v.share >= CROWD_FROM).length;
  const before = over(now);
  if (!beats.length) { console.log(`${sc.id}: --crowd: планов с чужим телом от ${CROWD_FROM}% кадра ${before} (не первые планы своих битов: объектив бита их не меняет)`); return; }
  const best = new Map(beats.map((b) => [b, { share: worst(now, b).share, cand: null }]));
  const was = new Map(beats.map((b) => [b, { ...best.get(b), shot: worst(now, b).n, by: worst(now, b).by }]));
  for (const cand of CROWD_TRIES) {
    const fixes = structuredClone(base);
    for (const b of beats) fixes[b] = { ...cand, _try: fixes[b]?._try ?? -1, ...(fixes[b]?.cut === false ? { cut: false } : {}), ...(fixes[b]?.wake ? { wake: fixes[b].wake } : {}) };
    write(fixes);
    let m;
    try { m = await measure(tmp); } catch { continue; }   // (объектив, которым этот бит снимать нельзя: постановщик отказал)
    for (const b of beats) {
      const ns = shotsOf(m.plan, b), sh = worst(m, b);
      if (!ns.length || ns.some((n) => m.bad.has(n) || !m.shares.has(n))) continue;
      if (sh.share < best.get(b).share) best.set(b, { share: sh.share, cand });
    }
  }
  try { fs.rmSync(tmp, { force: true }); } catch { /* */ }
  // взять объектив, только если доля упала заметно
  const fixes = structuredClone(base);
  let changed = 0;
  for (const b of beats) {
    const x = best.get(b), w = was.get(b);
    if (!x.cand || w.share - x.share < CROWD_GAIN) { console.log(`${sc.id}: план ${w.shot}: тело ${w.by} закрывает ${w.share}% кадра, объектива лучше не нашлось (лучший ${x.share}%)`); continue; }
    fixes[b] = { ...x.cand, _try: fixes[b]?._try ?? -1, crowd: `${w.share}% -> ${x.share}%`, ...(fixes[b]?.cut === false ? { cut: false } : {}), ...(fixes[b]?.wake ? { wake: fixes[b].wake } : {}) };
    console.log(`${sc.id}: план ${w.shot}: тело ${w.by} закрывало ${w.share}% кадра, объектив ${x.cand.lens ?? 'тот же'}${x.cand.az !== undefined ? ` az ${x.cand.az}` : ''}: ${x.share}%`);
    changed++;
  }
  write(fixes);
  let end = await measure(out);
  if (changed && over(end) >= before) {
    // (объектив одного бита двигает соседние: сцене не стало лучше, значит правки прохода не берутся)
    console.log(`${sc.id}: --crowd: после смены объективов планов с чужим телом ${over(end)} (было ${before}): сцене не лучше, правки прохода сняты`);
    write(base); changed = 0; end = await measure(out);
  }
  const left = over(end);
  console.log(`${sc.id}: --crowd: планов с чужим телом от ${CROWD_FROM}% кадра было ${before}, объектив сменён у ${changed}, осталось ${left}`);
}

const queue = [...scenes], results = [];
await Promise.all(Array.from({ length: Math.min(JOBS, queue.length) }, async () => { while (queue.length) results.push(await fixScene(queue.shift())); }));
// the report keeps the scenes of earlier runs (a run over a few scenes replaces only theirs)
const repFile = path.join(FIX_DIR, 'report.json');
let prev = [];
try { prev = JSON.parse(fs.readFileSync(repFile, 'utf8')); } catch { /* */ }
const ran = new Set(results.map((r) => r.id));
fs.writeFileSync(repFile, JSON.stringify([...prev.filter((r) => !ran.has(r.id)), ...results], null, 1));
