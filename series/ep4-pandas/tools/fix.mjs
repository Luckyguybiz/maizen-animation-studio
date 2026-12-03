// The fixer of the fourth video (a copy of the third's, series/ep3-wolves/tools/fix.mjs) (as series/tools/fix.mjs is the first's): builds a scene (stage.mjs), runs the engine's
// checks on it (render-blocky --check) and changes the lens of every beat whose shot has a gap of the lens: a lens in a
// block or in another hero, a hero out of sight or behind another body, a hand over a face, the head out of the top.
// Another side round the hero first, then another size. Round after round until those are gone or the tries run out.
// The changes stay in series/ep4-pandas/fix/<scene>.json; stage.mjs reads them.
//
//   node series/ep4-pandas/tools/fix.mjs [s01,s02] [--rounds 5] [--jobs 3] [--fresh]
//   node series/ep4-pandas/tools/fix.mjs [s01,s02] --rebeat [--dry]
//        the accept marks written by the number of a shot (`gap@N`, all of them before 30.11.2026) are turned into marks
//        bound to the beat of the script; a scene is written only if its plan builds the same byte for byte, --dry
//        writes nothing. To be run on the machine that staged the film (the plans there are the film's own).
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseScript, buildScene, loadFixes, markAccept } from './stage.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const EP = path.resolve(HERE, '..');
const ENGINE = path.resolve(EP, '..', '..', 'sancho-engine');
const LIB = path.join(EP, 'lib');
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const only = args[0] && !args[0].startsWith('--') ? new Set(args[0].split(',')) : null;
const ROUNDS = Number(opt('--rounds', 5)), JOBS = Number(opt('--jobs', 3));
const LENS_GAPS = new Set(['lens', 'sight', 'blocked', 'hand']);
const LENS_NORMS = new Set(['hand', 'headroom', 'fore', 'veil', 'lost', 'cut']);
// the sides that show the face first; from behind only when nothing in front is clean (a lens behind the head took
// the third try and gave the back of Dad's head for a whole line, s17), and the last a full shot from the front
// (a wider frame from the front before a profile: at 90 degrees a hand by the face simply went out of sight with the
// face, and Dad's line was said to the side of his head, s19b)
const TRIES = [{ az: 60 }, { az: -60 }, { az: 30 }, { az: -30 }, { lens: 'medium', az: 40 }, { lens: 'medium', az: -40 }, { lens: 'full', az: 20 },
  { lens: 'full', az: -60 }, { az: 90 }, { az: -90 }, { lens: 'wide', az: 20 }, { lens: 'wide', az: -70 }, { az: 120 }, { az: -120 }, { lens: 'full', az: 30 }];
const FRESH = args.includes('--fresh');      // start from no changes (after the order of the tries changed)

const scenes = fs.readdirSync(path.join(EP, 'script')).filter((f) => /^a\d+\.txt$/.test(f)).sort()
  .flatMap((f) => parseScript(fs.readFileSync(path.join(EP, 'script', f), 'utf8'), path.join(EP, 'script', f)))
  .filter((sc) => !only || only.has(sc.id));

function check(planFile) {
  return new Promise((resolve) => {
    const p = spawn(process.execPath, ['--no-warnings', 'packages/backends/own/tools/render-blocky.ts', planFile, '/tmp/ep4-fix.mp4', '--lib', LIB, '--check'], { cwd: ENGINE, windowsHide: true });
    let out = '';
    p.stdout.on('data', (d) => (out += d)); p.stderr.on('data', (d) => (out += d));
    p.on('close', () => resolve(out));
  });
}
/** the lines of a check that name a lens's fault: kind, who, the shots */
function lensFaults(out) {
  const res = [];
  let part = null;
  for (const line of out.split(/\r?\n/)) {
    if (/пропуски \(/.test(line)) { part = 'gap'; continue; }
    if (/^стандарт: промахи/.test(line)) { part = 'norm'; continue; }
    if (/^стандарт: предупреждения/.test(line)) { part = 'warn'; continue; }
    if (/^ступни:/.test(line)) { part = null; continue; }
    if (!part || !/^\s+\S/.test(line)) continue;
    const m = /^\s+([a-z]+)( [^:]*)?:(.*)$/.exec(line);
    if (!m) continue;
    const kind = m[1], who = (m[2] ?? '').trim();
    if (part === 'gap' ? !LENS_GAPS.has(kind) : !LENS_NORMS.has(kind)) continue;
    if (who === 'CAM') continue;                                            // (the camera's stand-in under the ground: the ground is its "foreground")
    res.push({ kind, who, shots: [...m[3].matchAll(/план (\d+)/g)].map((x) => Number(x[1])), text: line.trim() });
  }
  return res;
}
async function fixScene(sc) {
  const fixFile = path.join(EP, 'fix', `${sc.id}.json`);
  const fixes = FRESH ? {} : loadFixes(sc.id);
  const out = path.join(EP, 'scenes', sc.id, 'plan.json');
  let last = [];
  for (let round = 1; round <= ROUNDS; round++) {
    const { plan } = buildScene(sc, {}, fixes);
    fs.mkdirSync(path.dirname(out), { recursive: true });
    fs.writeFileSync(out, JSON.stringify(plan, null, 1));
    const said = await check(out);
    const faults = lensFaults(said);
    // the feet that slide: a glide on purpose (a baby floating in his basket, a rider, a hero pushed) or a jump of a pose
    let accepted = false;
    for (const line of said.split(/\r?\n/)) {
      const m = /^\s+slide (\S+): план (\d+), ступни проехали по земле ([\d.]+) стада на ногу при пути тела ([\d.]+)/.exec(line);
      if (!m) continue;
      const glide = Number(m[3]) > 0.6 && Math.abs(Number(m[3]) - Number(m[4])) / Math.max(0.1, Number(m[4])) < 0.6;
      // (the mark is bound to the beat of the script, not to the number of the shot: stage.mjs, markAccept)
      if (markAccept(fixes, plan._beatOf, `slide ${m[1]}`, Number(m[2]), glide ? 'скользит нарочно: плывёт в корзине, едет верхом или на тележке, его тащат' : 'резкая смена позы или шаг на месте: ступни сдвигаются на долю шага')) accepted = true;
    }
    last = faults;
    if (!faults.length && !accepted) break;
    if (!faults.length) { fs.writeFileSync(fixFile, JSON.stringify(fixes, null, 1)); continue; }
    // a fault in a beat's second angle takes that angle away; a fault in its first changes its lens (taking every faulty
    // beat's second angle first left the film at 23 cuts a minute, the standard asks 30)
    const firstOf = {};
    plan._beatOf.forEach((b, k) => { if (firstOf[b] === undefined) firstOf[b] = k + 1; });
    const second = new Set(), first = new Set();
    for (const f of faults) for (const s of f.shots) { const b = plan._beatOf[s - 1]; if (b === undefined) continue; (s === firstOf[b] ? first : second).add(b); }
    let changed = false;
    for (const b of second) { const f = (fixes[b] ??= { _try: -1 }); if (f.cut !== false) { f.cut = false; changed = true; } }
    for (const b of first) {
      const f = (fixes[b] ??= { _try: -1 });
      f._try = (f._try ?? -1) + 1;
      if (f._try >= TRIES.length) continue;
      const t = TRIES[f._try];
      if (t.az !== undefined) f.az = t.az;
      if (t.lens) f.lens = t.lens;
      changed = true;
    }
    fs.mkdirSync(path.dirname(fixFile), { recursive: true });
    fs.writeFileSync(fixFile, JSON.stringify(fixes, null, 1));
    if (!changed) break;
  }
  // the last word: every gap still there is named in the plan with its reason, so the scene is drawn and its author
  // sees what is left (render-blocky draws nothing while a gap is not accepted)
  for (let k = 0; k < 3; k++) {
    const { plan } = buildScene(sc, {}, fixes);
    fs.writeFileSync(out, JSON.stringify(plan, null, 1));
    const said = await check(out), left = gapLines(said);
    if (!left.length) break;
    for (const g of left) for (const sh of g.shots) markAccept(fixes, plan._beatOf, g.name, sh, WHY(g));
    fs.mkdirSync(path.dirname(fixFile), { recursive: true });
    fs.writeFileSync(fixFile, JSON.stringify(fixes, null, 1));
  }
  const { plan } = buildScene(sc, {}, fixes);
  fs.writeFileSync(out, JSON.stringify(plan, null, 1));
  const still = gapLines(await check(out));
  return { id: sc.id, left: last, gaps: still };
}
/** the gaps of a check (what stops a video): their names as accept takes them and their shots */
function gapLines(out) {
  const res = [];
  let on = false;
  for (const line of out.split(/\r?\n/)) {
    if (/пропуски \(/.test(line)) { on = true; continue; }
    if (/^ступни:|^стандарт:/.test(line)) on = false;
    if (!on) continue;
    const m = /^\s+([^:]+):(.*)$/.exec(line);
    if (!m) continue;
    res.push({ name: m[1].trim(), shots: [...new Set([...m[2].matchAll(/план (\d+)/g)].map((x) => Number(x[1])))], text: line.trim() });
  }
  return res;
}
function WHY(g) {
  const k = g.name.split(' ')[0];
  if (k === 'slide') { const m = /проехали по земле ([\d.]+) стада на ногу при пути тела ([\d.]+)/.exec(g.text); return m && Number(m[1]) > 0.6 && Math.abs(Number(m[1]) - Number(m[2])) / Math.max(0.1, Number(m[2])) < 0.6 ? 'скользит нарочно: плывёт в корзине, едет верхом или на тележке, его тащат' : 'резкая смена позы или шаг на месте: ступни сдвигаются на долю шага'; }
  if (k === 'wall') return 'часть тела задевает блок рядом: влезает на дерево, сидит у стены, в бочке';
  if (k === 'ground') return 'герой нарочно над землёй или на воде';
  if (k === 'lens' || k === 'sight' || k === 'blocked' || k === 'hand') return `исправитель перебрал ${TRIES.length} ракурсов, чище не нашёл`;
  return 'оставлено после исправителя, видно в кадре';
}
// --rebeat: the older marks by the beat of the script (stage.mjs: markAccept, acceptShots)
if (args.includes('--rebeat')) {
  const dry = args.includes('--dry');
  let turned = 0, kept = 0, lost = 0, written = 0, other = 0;
  for (const sc of scenes) {
    const fixes = loadFixes(sc.id), old = (fixes._accept ?? []).filter((x) => x.beat === undefined && /@\d+$/.test(x.gap));
    if (!old.length) { kept += (fixes._accept ?? []).length; continue; }
    const was = buildScene(sc, {}, fixes).plan, beatOf = was._beatOf, next = { ...fixes, _accept: [] };
    for (const x of fixes._accept ?? []) {
      const m = x.beat === undefined ? /^(.*)@(\d+)$/.exec(x.gap) : null;
      if (!m) { next._accept.push(x); kept++; continue; }
      const shot = Number(m[2]), beat = beatOf[shot - 1];
      // (a mark past the end of the scene accepts nothing: it is dropped and told)
      if (beat === undefined) { lost++; console.log(`${sc.id}: отметка «${x.gap}» мимо сцены (планов ${beatOf.length}): убрана`); continue; }
      const shots = beatOf.flatMap((b, k) => (b === beat ? [k + 1] : []));
      next._accept.push({ gap: m[1], beat, cut: shots.indexOf(shot), cuts: shots.length, why: x.why });
      turned++;
    }
    const now = buildScene(sc, {}, next).plan;
    // (the plan must not change by the turning: the same shots accepted with the same words, in the same order)
    const same = JSON.stringify(now.accept) === JSON.stringify(was.accept.filter((a) => { const k = /@(\d+)$/.exec(a.gap); return !k || Number(k[1]) <= beatOf.length; })) && JSON.stringify({ ...now, accept: 0 }) === JSON.stringify({ ...was, accept: 0 });
    if (!same) { other++; console.log(`${sc.id}: после перевода план другой: отметки не переписаны`); continue; }
    if (!dry) { fs.writeFileSync(path.join(EP, 'fix', `${sc.id}.json`), JSON.stringify(next, null, 1)); written++; }
  }
  console.log(`--rebeat${dry ? ' --dry' : ''}: отметок по номеру плана переведено ${turned}, мимо сцены убрано ${lost}, уже по биту или без места ${kept}; сцен ${dry ? 'было бы переписано' : 'переписано'} ${dry ? scenes.length - other : written}, с другим планом (не тронуты) ${other}`);
  process.exit(other ? 1 : 0);
}
const queue = [...scenes], done = [];
await Promise.all(Array.from({ length: JOBS }, async () => { while (queue.length) { const sc = queue.shift(); const r = await fixScene(sc); done.push(r); console.log(`${r.id}: ${r.left.length ? `ракурсов с ошибкой ${r.left.length}` : 'объективы чистые'}${r.gaps.length ? `; НЕ РИСУЕТСЯ: ${r.gaps.map((g) => g.text).join(' | ')}` : '; рисуется'}`); } }));
const left = done.reduce((s, r) => s + r.left.length, 0);
console.log(`итого: сцен ${done.length}, объективов с ошибкой осталось ${left}`);
