// The fixer of the film as a whole: what the engine finds only in the film (a shot held at a change of the music, the
// scenes joined one after another) is mended in the fixes of its scene, the same way fix.mjs mends a scene alone:
// a lens gap or a hand/headroom miss turns the beat's lens (another side round the hero, then a wider recipe), a
// frozen hero bobs (one on the ground or asleep is accepted with its reason), a short slide (up to 0.6 studs) is
// accepted as the jolt of a pose. Round after round: the scenes are built (stagekit.mjs), the film is joined
// (film.py), checked (film-check.py), mended, until nothing is left that it can mend.
//
//   node series/tools/film-fix.mjs [--rounds 6]
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SERIES = path.resolve(HERE, '..');
const ROOT = path.resolve(SERIES, '..');
const EP = path.join(SERIES, 'episode1');
const args = process.argv.slice(2);
const ROUNDS = Number(args[args.indexOf('--rounds') + 1] || 6) || 6;
const LENS = new Set(['lens', 'sight', 'blocked', 'hand', 'headroom', 'fore', 'empty black']);
const TRIES = [{ az: 60 }, { az: -60 }, { az: 120 }, { az: -120 }, { az: 30 }, { az: -30 }, { az: 160 }, { az: 90 }, { az: -90 }, { az: -160 }, { lens: 'medium', az: 40 }, { lens: 'full', az: -40 }, { lens: 'full', az: 100 }, { lens: 'medium', az: -100 }, { lens: 'close', az: 0 }, { lens: 'high', az: 30 }];
const GROUND = /^(sit|fall|lie|lying|sleep|kneel)/;

const run = (cmd, a) => {
  const r = spawnSync(cmd, a, { cwd: ROOT, encoding: 'utf8', maxBuffer: 1 << 26 });
  return (r.stdout ?? '') + (r.stderr ?? '');
};
const readJson = (f, d) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return d; } };

for (let round = 1; round <= ROUNDS; round++) {
  run(process.execPath, [path.join(HERE, 'stagekit.mjs')]);
  run('python', [path.join(HERE, 'film.py'), '--size', '3840x2160']);
  const said = run('python', [path.join(HERE, 'film-check.py')]);
  const film = readJson(path.join(EP, 'render', 'film.json'), null);
  const report = readJson(path.join(EP, 'render', 'film-report.json'), []);
  const head = said.split(/\r?\n/).slice(0, 2).join(' | ');
  console.log(`круг ${round}: ${head}`);
  const touched = new Map();   // scene -> fixes
  const fixesOf = (id) => { if (!touched.has(id)) touched.set(id, readJson(path.join(EP, 'fix', `${id}.json`), {})); return touched.get(id); };
  const planOf = (id) => readJson(path.join(EP, 'scenes', id, 'plan.json'), null);
  let changed = 0, left = [];
  for (const it of report) {
    const at = (it.at ?? []).find(Boolean);
    if (!at || !at.beat === undefined || at.beat === null) { if (LENS.has(it.kind) || it.kind === 'frozen') left.push(it.text); continue; }
    const id = at.scene, b = at.beat, local = at.shot;
    const plan = planOf(id);
    if (!plan) continue;
    const fixes = fixesOf(id);
    if (LENS.has(it.kind)) {
      const f = fixes[b] ?? { _try: -1 };
      // a miss on the second angle of a beat (the stager cuts a long line by itself, its lens not the beat's): that
      // beat without the cut first
      if (local > 1 && plan._beatOf[local - 2] === b && f.cut !== false) { fixes[b] = { ...f, cut: false }; changed++; continue; }
      const next = (f._try ?? -1) + 1;
      if (next >= TRIES.length) { left.push(it.text); continue; }
      fixes[b] = { ...TRIES[next], _try: next, ...(f.cut === false ? { cut: false } : {}), ...(f.wake ? { wake: f.wake } : {}) };
      changed++;
      continue;
    }
    if (it.kind === 'frozen') {
      const m = /([\d.]+) с подряд неподвижен \(с ([\d.]+) с плана\)/.exec(it.text);
      if (!m) continue;
      const len = Number(m[1]), from = Number(m[2]);
      const actor = plan.shots[local - 1]?.actors?.[it.who];
      const poseAt = actor ? [actor.pose, ...(actor.act ?? []).filter((x) => x.pose && (x.t ?? 0) <= from + 0.05).map((x) => x.pose)].filter(Boolean).pop() : null;
      if (actor && (actor.eyes === 'closed' || (poseAt && GROUND.test(poseAt)))) {
        const acc = (fixes._accept ??= []), gap = `frozen ${it.who}@${local}`;
        if (!acc.some((x) => x.gap === gap)) { acc.push({ gap, why: `тело на земле или спит (${poseAt}): живут голова, взгляд и лицо` }); changed++; }
        continue;
      }
      const first = plan._beatOf.indexOf(b), offset = plan.shots.slice(first, local - 1).reduce((t, x) => t + x.dur, 0);
      const f = (fixes[b] ??= { _try: -1 }), wake = (f.wake ??= {});
      const have = [wake[it.who] ?? []].flat();
      // a shot held at the end of a scene is longer in the film than in the scene: the bob goes to the stillness
      const shotDur = plan.shots[local - 1].dur;
      for (let t = from + 0.3; t < Math.min(from + len, shotDur) - 0.2; t += 1.2) {
        const tt = Math.round((offset + t) * 100) / 100;
        if (!have.some((x) => Math.abs(x - tt) < 0.5)) { have.push(tt); changed++; }
      }
      wake[it.who] = have.sort((x, y) => x - y);
      continue;
    }
    if (it.kind === 'slide') {
      const m = /ступни проехали по земле ([\d.]+)/.exec(it.text);
      if (m && Number(m[1]) <= 0.6) {
        const acc = (fixes._accept ??= []), gap = `slide ${it.who}@${local}`;
        if (!acc.some((x) => x.gap === gap)) { acc.push({ gap, why: 'резкая смена позы (испуг, рывок, удар): ступни сдвигаются на долю шага' }); changed++; }
      } else left.push(it.text);
    }
  }
  for (const [id, fixes] of touched) fs.writeFileSync(path.join(EP, 'fix', `${id}.json`), JSON.stringify(fixes, null, 1));
  console.log(`  правок ${changed}; не берусь: ${left.length}`);
  for (const t of left) console.log(`    ${t.slice(0, 200)}`);
  if (!changed) break;
}
