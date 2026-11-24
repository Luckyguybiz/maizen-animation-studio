// The fixer of episode 1: builds a scene (stagekit.mjs), runs the engine's checks on it (render-blocky --check) and
// changes the lens of every beat whose shot has a gap of the lens (a lens in a block, a hero out of sight, a hero
// behind another body, a hand over a face): another side round the hero, then a wider recipe. Round after round until
// the lens gaps are gone or the tries run out. Gaps of the actors themselves (a body in a wall, under the ground, feet
// that slide, an idle hero) are printed for the author: they need the script changed.
//
//   node series/tools/fix.mjs [s01,s02] [--rounds 5] [--jobs 3]
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseScript, buildScene } from './stagekit.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SERIES = path.resolve(HERE, '..');
const ENGINE = path.resolve(SERIES, '..', 'sancho-engine');
const EP = path.join(SERIES, 'episode1');
const LIB = path.join(SERIES, 'tests', 'town', 'lib');
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const only = args[0] && !args[0].startsWith('--') ? new Set(args[0].split(',')) : null;
const ROUNDS = Number(opt('--rounds', 5)), JOBS = Number(opt('--jobs', 3));
const LENS_KINDS = new Set(['lens', 'sight', 'blocked', 'hand']);
const TRIES = [{ az: 60 }, { az: -60 }, { az: 120 }, { az: -120 }, { az: 30 }, { az: -30 }, { az: 160 }, { az: 90 }, { az: -90 }, { az: -160 }, { lens: 'medium', az: 40 }, { lens: 'full', az: -40 }, { lens: 'full', az: 100 }, { lens: 'medium', az: -100 }, { lens: 'close', az: 0 }, { lens: 'high', az: 30 }];

const takes = (() => { const f = path.join(EP, 'voice', 'takes.json'); return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {}; })();
const scenes = fs.readdirSync(path.join(EP, 'script')).filter((f) => f.endsWith('.txt')).sort()
  .flatMap((f) => parseScript(fs.readFileSync(path.join(EP, 'script', f), 'utf8'), path.join(EP, 'script', f)))
  .filter((sc) => !only || only.has(sc.id));

function check(planFile) {
  return new Promise((resolve) => {
    const p = spawn(process.execPath, ['packages/backends/own/tools/render-blocky.ts', planFile, 'x.mp4', '--lib', LIB, '--check'], { cwd: ENGINE });
    let out = '';
    p.stdout.on('data', (d) => (out += d)); p.stderr.on('data', (d) => (out += d));
    p.on('close', () => resolve(out));
  });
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
const NORM_LENS = new Set(['hand', 'headroom']);

async function fixScene(sc) {
  const fixFile = path.join(EP, 'fix', `${sc.id}.json`);
  const fixes = fs.existsSync(fixFile) ? JSON.parse(fs.readFileSync(fixFile, 'utf8')) : {};
  const out = path.join(EP, 'scenes', sc.id, 'plan.json');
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
  return { id: sc.id, gaps: last };
}

const queue = [...scenes], results = [];
await Promise.all(Array.from({ length: Math.min(JOBS, queue.length) }, async () => { while (queue.length) results.push(await fixScene(queue.shift())); }));
// the report keeps the scenes of earlier runs (a run over a few scenes replaces only theirs)
const repFile = path.join(EP, 'fix', 'report.json');
let prev = [];
try { prev = JSON.parse(fs.readFileSync(repFile, 'utf8')); } catch { /* */ }
const ran = new Set(results.map((r) => r.id));
fs.writeFileSync(repFile, JSON.stringify([...prev.filter((r) => !ran.has(r.id)), ...results], null, 1));
