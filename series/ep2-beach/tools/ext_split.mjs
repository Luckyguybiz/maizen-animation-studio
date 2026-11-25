// A second angle for a long shot with two lines (the editor, 25.11: «разрезать план на стыке реплик, вторую реплику
// снять встречным ракурсом на её говорящего»): a shot of a plan longer than `--min` seconds whose second line starts
// well inside it is cut just before that line by the engine's own splitShot (sancho-engine split.ts: everybody goes
// on where and how he was), and the second part is seen by a lens in front of that line's speaker, turned to whom he
// speaks to. The accepted gaps of the shots after it are renumbered.
//
//   node ext_split.mjs <plan.json> [--min 4.0]
import fs from 'node:fs';
import path from 'node:path';
import url from 'node:url';

const here = path.dirname(url.fileURLToPath(import.meta.url));
const { splitShot, cutBreaks } = await import(url.pathToFileURL(path.join(here, '..', '..', '..', 'sancho-engine', 'packages', 'backends', 'own', 'src', 'split.ts')).href);

const file = process.argv[2];
const min = Number(process.argv[process.argv.indexOf('--min') + 1] || 4.0) || 4.0;
const plan = JSON.parse(fs.readFileSync(file, 'utf8'));
const FPS = plan.fps || 30, EDGE = 1.0, D = 7.6, SIDE = 34, H = 4.7, LH = 4.15;   // SIDE 34 (#250: faces, not profiles)
// the scene's own side for a lens (ext_lib.prefer): zlow, zhigh, or none (the side away from the other speaker)
const PREF = process.argv.includes('--prefer') ? process.argv[process.argv.indexOf('--prefer') + 1] : 'none';

function lensOn(shot, who, to) {
  const a = shot.actors[who], b = shot.actors[to];
  const [x, z, yaw = 0, dy = 0] = a.place;
  // in front of the face: the way the body faces (the engine's yaw: 0 faces -z, 90 faces -x), not the line to the
  // listener (a body turned by its staging showed its back to a lens put on that line: x08 «Ladies first»)
  const base = Math.atan2(-Math.cos((yaw * Math.PI) / 180), -Math.sin((yaw * Math.PI) / 180));
  const cands = [SIDE, -SIDE].map((s) => {
    const ang = base + (s * Math.PI) / 180;
    return [x + D * Math.cos(ang), H + Math.max(0, dy), z + D * Math.sin(ang)];
  });
  // the side away from the other speaker's body: the farther from him
  const far = (e) => (b ? Math.hypot(e[0] - b.place[0], e[2] - b.place[1]) : 0);
  const score = (e) => (PREF === 'zlow' ? e[2] : PREF === 'zhigh' ? -e[2] : -far(e));
  const eye = cands.sort((p, q) => score(p) - score(q))[0].map((v) => Math.round(v * 1000) / 1000);
  return { on: who, eye, look: [x, LH + Math.max(0, dy), z], fov: 40 };
}

const out = [], moved = [];
let t0 = 0;
for (const shot of plan.shots) {
  const lines = plan.lines.filter((l) => l.t >= t0 - 1e-6 && l.t < t0 + shot.dur - 1e-6).sort((p, q) => p.t - q.t);
  let done = false;
  // a scene may keep a shot whole (`nosplit: true`): its own lens shows all, a second one has nowhere to stand
  if (shot.dur > min && lines.length >= 2 && !shot.nosplit) {
    const second = lines[1], at = Math.round((second.t - t0 - 0.12) * FPS) / FPS;
    const speaker = second.who, to = lines[0].who !== speaker ? lines[0].who : Object.keys(shot.actors).find((k) => k !== speaker);
    if (at >= EDGE && shot.dur - at >= EDGE && shot.actors[speaker] && !cutBreaks(shot, at)) {
      const [a, b] = splitShot(shot, at, lensOn(shot, speaker, to));
      // the lens of the second part is ours: the plan's own `back`/`side` of the first does not hold for it
      delete b.back; delete b.side; delete b.establish;
      out.push(a, b);
      moved.push(out.length - 1);   // the index (0-based) of the new second part
      done = true;
    }
  }
  if (!done) out.push(shot);
  t0 += shot.dur;
}
if (moved.length) {
  // accepted gaps by shot number: a shot after a cut has a number one higher per cut before it; the cut shot's own
  // gaps hold for both of its parts
  const newIdx = [];   // old 1-based number -> new 1-based numbers
  let k = 0;
  for (let i = 0; i < plan.shots.length; i++) {
    const parts = moved.includes(k + 1) ? [k + 1, k + 2] : [k + 1];
    newIdx.push(parts);
    k += parts.length;
  }
  const acc = [];
  for (const a of plan.accept ?? []) {
    const m = /^(.*)@(\d+)$/.exec(a.gap);
    if (!m) { acc.push(a); continue; }
    for (const n of newIdx[Number(m[2]) - 1] ?? [Number(m[2])]) acc.push({ ...a, gap: `${m[1]}@${n}` });
  }
  plan.accept = acc;
  plan.shots = out;
  fs.writeFileSync(file, JSON.stringify(plan, null, 1));
}
console.log(`${path.basename(path.dirname(file))}: ${moved.length} long shots of two lines cut for a second angle`);
