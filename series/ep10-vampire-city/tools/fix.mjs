// Automatic lens/crowd/frozen fixer for ep10-vampire-city: a copy of series/ep6-prison/tools/fix.mjs on this video's stager.
//   node series/ep10-vampire-city/tools/fix.mjs [s01,s02] [--rounds 6] [--jobs 3] [--crowd] [--fresh]
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseScript, buildScene } from './stage.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const EP = path.resolve(HERE, '..');
const ENGINE = process.env.MAIZEN_ENGINE ? path.resolve(process.env.MAIZEN_ENGINE) : path.resolve(EP, '..', '..', 'sancho-engine');
const LIB = path.join(EP, 'lib');
const FIX_DIR = path.join(EP, 'fix');
const SCENES_DIR = path.join(EP, 'scenes');
const loadFixes = (id) => { const f = path.join(FIX_DIR, `${id}.json`); return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {}; };

const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const only = args[0] && !args[0].startsWith('--') ? new Set(args[0].split(',')) : null;
const ROUNDS = Number(opt('--rounds', 6)), JOBS = Number(opt('--jobs', 3));
const CROWD = args.includes('--crowd');
const FRESH = args.includes('--fresh');

const LENS_GAPS = new Set(['lens', 'sight', 'blocked', 'hand', 'back']);
const LENS_NORMS = new Set(['hand', 'headroom', 'fore', 'veil', 'lost', 'cut', 'screen', 'back']);
const TRIES = [
  { az: 55 }, { az: -55 }, { az: 28 }, { az: -28 },
  { lens: 'medium', az: 40 }, { lens: 'medium', az: -40 },
  { lens: 'full', az: 25 }, { lens: 'full', az: -55 },
  { az: 85 }, { az: -85 },
  { lens: 'medium', az: 85 }, { lens: 'medium', az: -85 },
  { lens: 'full', az: 90 }, { lens: 'full', az: -90 },
  { lens: 'wide', az: 25 }, { lens: 'wide', az: -65 },
  { az: 125 }, { az: -125 }, { az: 165 }, { az: -165 },
  { lens: 'close', az: 0 },
];
const CROWD_TRIES = [
  { az: 55 }, { az: -55 }, { az: 110 }, { az: -110 },
  { lens: 'face' }, { lens: 'close', az: 15 }, { lens: 'medium', az: 40 }, { lens: 'full', az: -40 },
];
const CROWD_FROM = 20, CROWD_GAIN = 8;

const takes = (() => { const f = path.join(EP, 'voice', 'takes.json'); return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {}; })();
const SCRIPT = opt('--script', 'script');   // --script script-8min: the 8-minute cut (01.12.2026)
const scenes = fs.readdirSync(path.join(EP, SCRIPT)).filter((f) => f.endsWith('.txt') && !f.startsWith('_')).sort()
  .flatMap((f) => parseScript(fs.readFileSync(path.join(EP, SCRIPT, f), 'utf8'), path.join(EP, SCRIPT, f)))
  .filter((sc) => !only || only.has(sc.id));

function check(planFile, crowd = false) {
  return new Promise((resolve) => {
    const tmp = path.join(os.tmpdir(), `ep10-fix-${process.pid}-${Math.random().toString(36).slice(2, 8)}.mp4`);
    const p = spawn(process.execPath, ['--no-warnings', 'packages/backends/own/tools/render-blocky.ts', planFile, tmp, '--lib', LIB, '--check', ...(crowd ? ['--crowd'] : [])], { cwd: ENGINE, windowsHide: true });
    let out = '';
    p.stdout.on('data', (d) => (out += d)); p.stderr.on('data', (d) => (out += d));
    p.on('close', () => resolve(out));
  });
}

function parseOut(out) {
  const gaps = [], norms = [], warns = [];
  let part = null;
  for (const line of out.split(/\r?\n/)) {
    if (/пропуски \(/.test(line)) { part = 'gap'; continue; }
    if (/^стандарт: промахи/.test(line)) { part = 'norm'; continue; }
    if (/^стандарт: предупреждения/.test(line)) { part = 'warn'; continue; }
    if (/^ступни:|^стандарт: чисто/.test(line)) { part = null; continue; }
    if (!part || !/^\s+\S/.test(line)) continue;
    const m = /^\s+([a-z]+(?: [a-z]+)?)( [^:]*)?:(.*)$/.exec(line);
    if (!m) continue;
    const words = line.trim().split(':')[0].trim().split(/\s+/);
    const kind = words[0];
    const who = words.slice(1).join(' ');
    const shots = [...new Set([...line.split(':').slice(1).join(':').matchAll(/план (\d+)/g)].map((x) => Number(x[1])))];
    const rec = { kind, who, shots, text: line.trim() };
    if (part === 'gap') gaps.push(rec);
    else if (part === 'norm') norms.push(rec);
    else warns.push(rec);
  }
  return { gaps, norms, warns };
}

function sharesOf(out) {
  const m = new Map();
  for (const line of out.split(/\r?\n/)) {
    const x = /^crowd-share (\d+) \S+ (\d+) (\S+)/.exec(line);
    if (x) m.set(Number(x[1]), { share: Number(x[2]), by: x[3] });
  }
  return m;
}

async function fixScene(sc) {
  const fixFile = path.join(FIX_DIR, `${sc.id}.json`);
  const fixes = FRESH ? {} : loadFixes(sc.id);
  const out = path.join(SCENES_DIR, sc.id, 'plan.json');
  let lastGaps = [], lastNorms = [];

  for (let round = 1; round <= ROUNDS; round++) {
    const { plan } = buildScene(sc, takes, { fixes });
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, JSON.stringify(plan, null, 1));
    const said = await check(out);
    const { gaps, norms, warns } = parseOut(said);
    lastGaps = gaps; lastNorms = norms;

    let changed = false;
    // Wake frozen / idle actors
    for (const g of [...norms.filter((n) => n.kind === 'frozen'), ...gaps.filter((n) => n.kind === 'idle')]) {
      const m = /план (\d+), ([\d.]+) с (?:подряд неподвижен|стоит в кадре без дела) \(с ([\d.]+) с плана\)/.exec(g.text);
      if (!m) continue;
      const shot = Number(m[1]), len = Number(m[2]), from = Number(m[3]), b = plan._beatOf[shot - 1];
      if (b === undefined) continue;
      const actor = plan.shots[shot - 1]?.actors?.[g.who];
      const poseAt = actor ? [actor.pose, ...(actor.act ?? []).filter((x) => x.pose && (x.t ?? 0) <= from + 0.05).map((x) => x.pose)].filter(Boolean).pop() : null;
      if (actor && (actor.eyes === 'closed' || (poseAt && /^(sit|fall|lie|kneel)/.test(poseAt)))) {
        const gap = `frozen ${g.who}@${shot}`;
        fixes._accept ??= [];
        if (!fixes._accept.some((x) => x.gap === gap)) {
          fixes._accept.push({ gap, why: actor.eyes === 'closed' ? 'глаза закрыты (спит/притворяется)' : `поза на месте (${poseAt})` });
          changed = true;
        }
        continue;
      }
      const first = plan._beatOf.indexOf(b);
      const offset = plan.shots.slice(first, shot - 1).reduce((t, x) => t + x.dur, 0);
      const f = (fixes[b] ??= { _try: -1 });
      const wake = (f.wake ??= {});
      const have = [wake[g.who] ?? []].flat();
      for (let t = from + 0.35; t < from + len - 0.25; t += 1.85) {
        const at = Math.round((offset + t) * 100) / 100;
        if (!have.some((x) => Math.abs(x - at) < 0.9)) { have.push(at); changed = true; }
      }
      wake[g.who] = have.sort((x, y) => x - y);
    }

    // Small foot slide on pose snap (<= 0.6 studs)
    for (const g of gaps.filter((n) => n.kind === 'slide')) {
      const m = /план (\d+), ступни проехали по земле ([\d.]+)/.exec(g.text);
      if (!m || Number(m[2]) > 0.65) continue;
      const gap = `slide ${g.who}@${m[1]}`;
      fixes._accept ??= [];
      if (!fixes._accept.some((x) => x.gap === gap)) {
        fixes._accept.push({ gap, why: 'резкая смена позы: ступни сдвигаются на долю шага' });
        changed = true;
      }
    }

    // Lens faults (including screen prop occlusion warning!)
    const lensFaults = [
      ...gaps.filter((g) => LENS_GAPS.has(g.kind)),
      ...norms.filter((n) => LENS_NORMS.has(n.kind)),
      // (the near-lens checks of the engine, 01.12: a lens in a block or a prop, a body at the lens, a crowd at the lens)
      ...warns.filter((w) => w.kind === 'screen' || w.kind === 'lens' || w.kind === 'crowd' || w.kind === 'block' || w.kind === 'edge'),
    ];
    if (!lensFaults.length && !changed) break;

    if (lensFaults.length) {
      const firstOf = {};
      plan._beatOf.forEach((b, k) => { if (firstOf[b] === undefined) firstOf[b] = k + 1; });
      const second = new Set(), first = new Set();
      for (const f of lensFaults) {
        for (const s of f.shots) {
          const b = plan._beatOf[s - 1];
          if (b === undefined) continue;
          (s === firstOf[b] ? first : second).add(b);
        }
      }
      for (const b of second) {
        if (sc.beats[b]?.lens === 'point') continue;
        const f = (fixes[b] ??= { _try: -1 });
        if (f.cut !== false) { f.cut = false; changed = true; }
      }
      for (const b of first) {
        if (sc.beats[b]?.lens === 'point') continue;   // the script's own lens: the animator moves it
        const f = (fixes[b] ??= { _try: -1 });
        f._try = (f._try ?? -1) + 1;
        if (f._try >= TRIES.length) continue;
        const t = TRIES[f._try];
        if (t.az !== undefined) f.az = t.az;
        if (t.lens) f.lens = t.lens;
        changed = true;
      }
    }

    if (changed) {
      fs.mkdirSync(FIX_DIR, { recursive: true });
      fs.writeFileSync(fixFile, JSON.stringify(fixes, null, 1));
    } else break;
  }

  if (CROWD) await crowdPass(sc, fixFile, out);

  const { plan } = buildScene(sc, takes, { fixes: loadFixes(sc.id) });
  fs.writeFileSync(out, JSON.stringify(plan, null, 1));
  const finalSaid = await check(out);
  const fin = parseOut(finalSaid);
  console.log(`${sc.id}: gaps=${fin.gaps.length} norms=${fin.norms.length} warns=${fin.warns.length}`);
  for (const g of fin.gaps) console.log(`  [GAP]  ${g.text.slice(0, 170)}`);
  for (const n of fin.norms) console.log(`  [NORM] ${n.text.slice(0, 170)}`);
  return { id: sc.id, gaps: fin.gaps.length, norms: fin.norms.length, warns: fin.warns.length };
}

async function crowdPass(sc, fixFile, out) {
  const read = () => (fs.existsSync(fixFile) ? JSON.parse(fs.readFileSync(fixFile, 'utf8')) : {});
  const write = (f) => { fs.mkdirSync(FIX_DIR, { recursive: true }); fs.writeFileSync(fixFile, JSON.stringify(f, null, 1)); };
  const tmp = path.join(path.dirname(out), 'plan.crowd.json');
  const measure = async (file, fx) => {
    const { plan } = buildScene(sc, takes, { fixes: fx });
    fs.writeFileSync(file, JSON.stringify(plan, null, 1));
    const said = await check(file, true);
    const p = parseOut(said);
    const bad = new Set([...p.gaps.filter((g) => LENS_GAPS.has(g.kind)), ...p.norms.filter((n) => LENS_NORMS.has(n.kind) || n.kind === 'back')].flatMap((g) => g.shots));
    return { plan, shares: sharesOf(said), bad };
  };
  const base = read();
  const now = await measure(out, base);
  if (!now.shares.size) return;
  const shotsOf = (plan, b) => plan._beatOf.flatMap((x, i) => (x === b ? [i + 1] : []));
  const worst = (m, b) => shotsOf(m.plan, b).map((n) => ({ n, ...(m.shares.get(n) ?? { share: 0, by: '-' }) })).sort((p, q) => q.share - p.share)[0] ?? { n: 0, share: 0, by: '-' };
  const beats = [...new Set(now.plan._beatOf)].filter((b) => b !== undefined && worst(now, b).share >= CROWD_FROM);
  if (!beats.length) return;
  const best = new Map(beats.map((b) => [b, { share: worst(now, b).share, cand: null }]));
  for (const cand of CROWD_TRIES) {
    const fx = structuredClone(base);
    for (const b of beats) fx[b] = { ...(fx[b] ?? { _try: -1 }), ...cand };
    let m;
    try { m = await measure(tmp, fx); } catch { continue; }
    for (const b of beats) {
      const ns = shotsOf(m.plan, b), sh = worst(m, b);
      if (!ns.length || ns.some((n) => m.bad.has(n) || !m.shares.has(n))) continue;
      if (sh.share < best.get(b).share) best.set(b, { share: sh.share, cand });
    }
  }
  try { fs.rmSync(tmp, { force: true }); } catch {}
  const fx = structuredClone(base);
  let changed = 0;
  for (const b of beats) {
    const x = best.get(b), orig = worst(now, b).share;
    if (x.cand && orig - x.share >= CROWD_GAIN) {
      fx[b] = { ...(fx[b] ?? { _try: -1 }), ...x.cand, crowd: `${orig}% -> ${x.share}%` };
      changed++;
    }
  }
  if (changed) write(fx);
}

const queue = [...scenes], results = [];
await Promise.all(Array.from({ length: Math.min(JOBS, queue.length) }, async () => {
  while (queue.length) results.push(await fixScene(queue.shift()));
}));
const totG = results.reduce((s, r) => s + r.gaps, 0);
const totN = results.reduce((s, r) => s + r.norms, 0);
console.log(`TOTAL across ${results.length} scenes: gaps=${totG}, norms=${totN}`);
