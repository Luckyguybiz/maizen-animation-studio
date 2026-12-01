// A chase through the places of the town: the lines of a scene of a stage script (series/tools/stagekit.mjs format,
// the stage.mjs of every film reads it) where a hero runs from place to place and one pursuer or a whole crowd runs
// after him. For the videos of events (9 and 10, the owner of 1 Dec 2026: «локаций почти нет, сплошной диалог»;
// brief studio/night/2026-12-01-videos-9-10.md): a chase is written in one line of the command, not by hand with
// numbers (the chase of the vampires' v05 was five runs set point by point).
//
//   node series/tools/chase.mjs --id c01 --route market,river --runner JJ --chasers VIL,VIL2,VIL3 [--crowd 8]
//        [--legs 6] [--light blocky-day] [--title "..."] [--runner-pose run_scared] [--chaser-pose run_happy]
//        [--places series/world/town9-places.json] [--out file.txt]
//
// The way: from the door of the first place along the streets of the town (a graph of the streets of make-town.py)
// to the way in of each next place (its `route`) and its door. The way is cut into legs of about 2 s of a run; --legs
// keeps that many of them spread along the whole way (the cut jumps between them: a chase through five places in
// 12-15 s), each beat starting with every runner set at the start of its leg. The lenses go round: wide, side, low
// on the lead pursuer (the crowd runs at the lens), close on the runner, high over the crowd. A crowd (--crowd N)
// runs in rows of three behind the named pursuers; its bodies are the cast ids VIL..VIL<N> unless --chasers names them.
// Every scene so made is checked by render-blocky --check like any other; `node series/tools/chase.mjs --test` runs the
// tests of the way (no buildings crossed, legs within reach).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { spawnSync } from 'node:child_process';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SERIES = path.resolve(HERE, '..');
const S = 2.5;                 // studs a block
const RUN = 11;                // studs a second of a run (the vampires' v05: 13.4 studs in 1.2 s)
const LEG = 22;                // studs of a leg: about 2 s of a run, one beat

// ---------------------------------------------------------------- the streets of the town (make-town.py), in blocks
// a main street east to west (z = 0), two along (z = -45, 45), two across (x = -45, 45, from z = -88 to 88). The square
// (x -60..-30, z -14..14) stands on the crossing of the main street and the western street across: its fountain,
// benches, trees and lamp posts are in their way, so a run goes round the fountain on a ring of lanes (z = -6, 6 between
// the benches and the stalls, x = -55, -35 inside the trees) and the western street is run at x = -44 (its lamps at -45)
const NODES = {};
const EDGES = [];
function node(x, z) { const k = `${x},${z}`; NODES[k] = [x, z]; return k; }
function edge(a, b) { EDGES.push([node(...a), node(...b)]); }
function chain(...pts) { for (let i = 0; i + 1 < pts.length; i++) edge(pts[i], pts[i + 1]); }
const W = -44;
chain([-118, 0], [-62, 0]); chain([-28, 0], [45, 0], [118, 0], [140, 0]);
edge([-62, 0], [-55, -6.5]); edge([-62, 0], [-55, 6.5]); edge([-28, 0], [-35, -6.5]); edge([-28, 0], [-35, 6.5]);
chain([-55, -6.5], [W, -6.5], [-35, -6.5]); chain([-55, 6.5], [W, 6.5], [-35, 6.5]); edge([-55, -6.5], [-55, 6.5]); edge([-35, -6.5], [-35, 6.5]);
for (const z of [-45, 45]) chain([-118, z], [W, z], [45, z], [118, z]);
chain([W, -88], [W, -45], [W, -6.5]); chain([W, 6.5], [W, 45], [W, 88]);
chain([45, -88], [45, -45], [45, 0], [45, 45], [45, 88]);

const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
/** the nearest point on the streets to p (blocks): [point, edge index, share along the edge] */
function onStreets(p) {
  let best = null;
  EDGES.forEach(([a, b], i) => {
    const A = NODES[a], B = NODES[b], dx = B[0] - A[0], dz = B[1] - A[1], L2 = dx * dx + dz * dz;
    const t = Math.max(0, Math.min(1, ((p[0] - A[0]) * dx + (p[1] - A[1]) * dz) / L2)), q = [A[0] + dx * t, A[1] + dz * t];
    if (!best || dist(p, q) < dist(p, best[0])) best = [q, i, t];
  });
  return best;
}
/** the way along the streets from p to q (blocks): p, onto the street, along it by the shortest way, off it, q */
export function streetWay(p, q) {
  const [pa, ei] = onStreets(p), [qa, ej] = onStreets(q);
  if (ei === ej) return [p, pa, qa, q];
  const g = new Map();
  const link = (a, b, w) => { if (!g.has(a)) g.set(a, []); g.get(a).push([b, w]); };
  for (const [a, b] of EDGES) { const w = dist(NODES[a], NODES[b]); link(a, b, w); link(b, a, w); }
  for (const [k, pt, e] of [['P', pa, ei], ['Q', qa, ej]]) { const [a, b] = EDGES[e]; NODES[k] = pt; link(k, a, dist(pt, NODES[a])); link(a, k, dist(pt, NODES[a])); link(k, b, dist(pt, NODES[b])); link(b, k, dist(pt, NODES[b])); }
  const d = new Map([['P', 0]]), prev = new Map(), todo = new Set(['P']), seen = new Set();
  while (todo.size) {
    const u = [...todo].sort((x, y) => d.get(x) - d.get(y))[0];
    todo.delete(u); seen.add(u);
    if (u === 'Q') break;
    for (const [v, w] of g.get(u) ?? []) if (!seen.has(v) && (d.get(v) ?? Infinity) > d.get(u) + w) { d.set(v, d.get(u) + w); prev.set(v, u); todo.add(v); }
  }
  const way = [];
  for (let u = 'Q'; u; u = prev.get(u)) way.unshift(NODES[u]);
  delete NODES.P; delete NODES.Q;
  return [p, ...way, q];
}
/** drops points nearer than 0.5 block to the one before and points on the straight line between their neighbours */
function tidy(pts) {
  const out = [];
  for (const p of pts) if (!out.length || dist(out[out.length - 1], p) > 0.5) out.push(p);
  return out.filter((p, i) => i === 0 || i === out.length - 1 || Math.abs((p[0] - out[i - 1][0]) * (out[i + 1][1] - p[1]) - (p[1] - out[i - 1][1]) * (out[i + 1][0] - p[0])) > 1e-6);
}

/** The ways of a chase through the places (studs), one for each stretch in one zone of the library: the town (its
 *  streets) or the outskirts (the paths from their crossroads, series/tools/make-town9.py). In the town a way goes from
 *  a door along the streets to the next place's way in and door; in the outskirts back along the paths to the crossroads
 *  and out to the next place; from one zone to the other the run leaves its zone by the hub (the town: the east end of
 *  the main street, the way to the outskirts) and the cut picks it up at the hub of the other. */
const TOWN_HUB = [100, 0];
export function chaseWays(places, route, hubs = {}) {
  const byId = new Map(places.map((p) => [p.id, p]));
  const toB = (s) => [s[0] / S - 0.5, s[1] / S - 0.5];
  const hubOf = (zone) => (zone === 'town' || !zone ? TOWN_HUB : toB(hubs[zone]));
  const comeBy = (zone, from) => [...byId.values()].find((p) => (p.zone ?? 'town') === zone && p.door && dist(toB(p.door), from) < 0.6);
  const ways = [];
  let pts = [], zone = null;
  const close = () => { const w = tidy(pts); if (w.length > 1) ways.push(w.map(([x, z]) => [round((x + 0.5) * S), round((z + 0.5) * S)])); pts = []; };
  route.forEach((id, i) => {
    const pl = byId.get(id);
    if (!pl) throw new Error(`места «${id}» нет (есть: ${[...byId.keys()].join(', ')})`);
    if (!pl.door) throw new Error(`у места «${id}» нет входа для погони (${pl.what})`);
    const z = pl.zone ?? 'town', inn = (pl.route ?? []).map(toB), door = toB(pl.door);
    if (i === 0) { pts.push(door); zone = z; return; }
    if (z !== zone) {
      // out of this zone by its hub, a cut, in by the hub of the next
      const from = pts[pts.length - 1], hub = hubOf(zone);
      if (zone === 'town') pts.push(...streetWay(from, hub).slice(1));
      else pts.push(...(comeBy(zone, from)?.route ?? []).map(toB).reverse(), hub);
      close();
      zone = z;
      pts.push(hubOf(z));
    }
    const from = pts[pts.length - 1];
    if (z === 'town') {
      const to = inn.length ? inn[0] : door;
      pts.push(...streetWay(from, to).slice(1), ...inn.slice(1), ...(inn.length ? [door] : []));
    } else {
      // back to the crossroads the way the last place was come in by, then out along this one's
      pts.push(...(comeBy(z, from)?.route ?? []).map(toB).reverse(), ...inn, door);
    }
  });
  close();
  return ways;
}
/** one way through places all in one zone */
export function chaseWay(places, route, hubs) { return chaseWays(places, route, hubs).flat(); }
const round = (v) => Math.round(v * 10) / 10;

/** a way measured along its length: the point and the direction at s studs from its start, the corners between two */
export function measure(way) {
  const at = [0];
  for (let i = 1; i < way.length; i++) at.push(at[i - 1] + dist(way[i - 1], way[i]));
  const total = at[at.length - 1];
  const seg = (s) => { let i = 1; while (i < way.length - 1 && at[i] < s) i++; return i; };
  const pos = (s0) => {
    const s = Math.max(0, Math.min(total, s0)), i = seg(s), a = way[i - 1], b = way[i], l = at[i] - at[i - 1] || 1, t = (s - at[i - 1]) / l;
    return { p: [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t], d: [(b[0] - a[0]) / l, (b[1] - a[1]) / l] };
  };
  const corners = (s0, s1) => way.filter((_, i) => at[i] > s0 + 0.3 && at[i] < s1 - 0.3);
  /** the corners between two lengths with their lengths: a row of a crowd turns each at its own side */
  const cornersAt = (s0, s1) => way.flatMap((p, i) => (at[i] > s0 + 0.3 && at[i] < s1 - 0.3 ? [{ p, s: at[i] }] : []));
  return { total, pos, corners, cornersAt };
}
/** the way cut into legs of about LEG studs, each [s0, s1] along it (a leg turns the corners of the streets with them) */
export function legsOf(way) {
  const { total } = measure(way), n = Math.max(1, Math.round(total / LEG)), legs = [];
  for (let k = 0; k < n; k++) legs.push([(total * k) / n, (total * (k + 1)) / n]);
  return legs;
}
const yawTo = (from, to) => round((Math.atan2(-(to[0] - from[0]), -(to[1] - from[1])) * 180) / Math.PI);
const pt = (p) => `${round(p[0])},${round(p[1])}`;

/** where a body stands `back` studs behind s on the way and `side` studs to its right (a row of the crowd) */
function along(m, s, back, side) {
  const { p, d } = m.pos(s - back);
  return [round(p[0] - d[1] * side), round(p[1] + d[0] * side)];
}
/** a corner of the way `side` studs to its right: along the mean of the ways in and out, so the rows of a crowd
 *  turn it side by side (all of a row walked to the corner itself and met there: the trial of 1 Dec 2026, Head in Head) */
function cornerAt(m, s, side) {
  const d1 = m.pos(s - 0.5).d, d2 = m.pos(s + 0.5).d, d = [d1[0] + d2[0], d1[1] + d2[1]], l = Math.hypot(d[0], d[1]) || 1;
  const cos = Math.max(0.5, (d[0] * d2[0] + d[1] * d2[1]) / l), { p } = m.pos(s);
  return [round(p[0] - (d[1] / l) * (side / cos)), round(p[1] + (d[0] / l) * (side / cos))];
}
/** the place of pursuer i of n in the crowd: rows of up to three, `lag` studs behind the runner, 2.8 studs apart and
 *  rows 3.5 behind each other (2 and 3 put the arms of a row in each other, the trial of 1 Dec 2026: the rule bodies) */
const rowOf = (i, lag, n) => { const cols = Math.min(3, n); return { back: lag + Math.floor(i / cols) * 3.5, side: ((i % cols) - (cols - 1) / 2) * 2.8 }; };

/** the lines of the scene */
export function chaseScene(o) {
  const ways = chaseWays(o.places, o.route, o.hubs), ms = ways.map(measure), lag = o.lag ?? 7;
  const all = ways.flatMap((w, wi) => legsOf(w).map(([s0, s1]) => ({ wi, s0, s1 })));
  let keep = all;
  if (o.legs && o.legs < all.length) {
    // the first leg of every way is kept (a cut to the outskirts is seen arriving there), the rest spread evenly
    const firsts = ways.map((_, wi) => all.find((l) => l.wi === wi));
    const rest = Math.max(0, o.legs - firsts.length), others = all.filter((l) => !firsts.includes(l));
    const picked = Array.from({ length: Math.min(rest, others.length) }, (_, k) => others[Math.round(((k + 1) * (others.length - 1)) / Math.max(1, rest))]);
    keep = all.filter((l) => firsts.includes(l) || picked.includes(l));
  }
  const chasers = o.chasers, lead = chasers[0], R = o.runner, n = chasers.length;
  const out = [`=== ${o.id} | ${o.title ?? `Погоня: ${o.route.join(' → ')}`} | light=${o.light ?? 'blocky-day'}`, `cast ${[R, ...chasers].join(' ')}`];
  // (the pursuers start where they stand behind the runner; at a way's start that is lag studs down the way, so the
  // start is pushed on by the lag of the last row: nobody stands off the way before the door)
  const back0 = rowOf(n - 1, lag, n).back;
  const startOf = (l) => Math.min(l.s0 + (l.s0 < 1 ? back0 : 0), l.s1 - 4);
  const yawAt = (m, s) => { const { d } = m.pos(s + 0.01); return round((Math.atan2(-d[0], -d[1]) * 180) / Math.PI); };
  const m0 = ms[keep[0].wi], s0 = startOf(keep[0]);
  out.push(`put ${R} ${pt(m0.pos(s0).p)},${yawAt(m0, s0)} ${o.runnerPose ?? 'run_scared'} fear`);
  chasers.forEach((c, i) => { const { back, side } = rowOf(i, lag, n); out.push(`put ${c} ${pt(along(m0, s0, back, side))},${yawAt(m0, s0 - back)} ${o.chaserPose ?? 'run_happy'} ${o.chaserFace ?? 'love'}`); });
  const CYCLE = ['wide', 'side', 'low', 'close', 'high'];
  let total = 0;
  keep.forEach((l, k) => {
    const m = ms[l.wi], prev = keep[k - 1], newWay = !prev || prev.wi !== l.wi;
    const a = newWay ? startOf(l) : l.s0, b = l.s1;
    // a new zone opens on a wide shot (where are we now)
    const lens = o.lenses?.[k] ?? (newWay ? 'wide' : CYCLE[k % CYCLE.length]), secs = round(Math.max(1.2, (b - a) / RUN)), dur = round(secs + 0.4);
    total += dur;
    const parts = [`beat ${lens} ${lens === 'low' ? lead : R} dur=${dur}`];
    // a cut that jumps along the way (or to the other zone) stands everyone at the start of the leg, facing its way
    if (k > 0 && (newWay || Math.abs(prev.s1 - a) > 0.5)) {
      parts.push(`set ${R} at=${pt(m.pos(a).p)},${yawAt(m, a)}`);
      chasers.forEach((c, i) => { const { back, side } = rowOf(i, lag, n); parts.push(`set ${c} at=${pt(along(m, a, back, side))},${yawAt(m, a - back)}`); });
    }
    parts.push(`${R} walk ${[...m.corners(a, b), m.pos(b).p].map(pt).join(' ')} run @0.0 dur=${secs}`);
    chasers.forEach((c, i) => {
      const { back, side } = rowOf(i, lag, n), pts = [...m.cornersAt(a - back, b - back).map((c) => cornerAt(m, c.s, side)), along(m, b, back, side)];
      parts.push(`${c} walk ${pts.map(pt).join(' ')} run @${round(0.1 + 0.05 * (i % 3))} dur=${secs}`);
    });
    if (lens === 'close') parts.push(`${R} face fear @0.1`);
    if (lens === 'wide') parts.push(`fx dust ${R} @0.3`);
    out.push(parts.join(' | '));
  });
  return { text: out.join('\n') + '\n', ways, legs: keep.length, of: all.length, seconds: round(total) };
}
function norm2(a, b) { const l = dist(a, b) || 1; return [(b[0] - a[0]) / l, (b[1] - a[1]) / l]; }

// ---------------------------------------------------------------- fit: stage, check, change the lens of a bad beat
// The lenses of the recipe do not see the town: a wide in a narrow street stands in a house, a side shot behind a
// tree. --fit stages the scene with a film's stage script, checks it (render-blocky --check, as the studio does) and
// gives every beat whose shot has the lens in a block, the hero hidden (sight, veil), the frame closed (fore, black)
// the next lens of ALT, until the check finds none of these or the lenses run out. Bodies in walls, the ground or
// each other are told, not fitted (the way or the crowd is wrong there, not the lens).
const ALT = ['high', 'side', 'wide', 'full', 'low', 'medium', 'top'];
const LENSY = /^\s+(lens в блоке|sight \S+|veil \S+|fore \S+|empty black): (.*)$/;
const BODY = /^\s+(wall \S+|ground \S+|bodies \S+): (.*)$/;
export async function fit(o, { stage, lib, engine, rounds = 8 }) {
  const { parseScript, buildScene } = await import(pathToFileURL(path.resolve(stage)).href);
  const tmp = fs.mkdtempSync(path.join(process.env.TEMP || process.env.TMP || '.', 'chase-'));
  const lenses = {}, tried = {};
  let s, bad = [], body = [];
  for (let r = 0; r <= rounds; r++) {
    s = chaseScene({ ...o, lenses });
    const [sc] = parseScript(s.text, path.join(tmp, `${o.id}.txt`));
    const { plan } = buildScene(sc, {});
    const planFile = path.join(tmp, 'plan.json');
    fs.writeFileSync(planFile, JSON.stringify(plan));
    const run = spawnSync(process.execPath, ['--no-warnings', path.join(engine, 'packages/backends/own/tools/render-blocky.ts'), planFile, 'nul', '--lib', path.resolve(lib), '--check'], { cwd: engine, encoding: 'utf8', maxBuffer: 1 << 26 });
    const lines = `${run.stdout}\n${run.stderr}`.split(/\r?\n/);
    const shots = (re) => [...new Set(lines.flatMap((l) => { const m = re.exec(l); return m ? [...m[2].matchAll(/план (\d+)/g)].map((x) => Number(x[1])) : []; }))];
    bad = [...new Set(shots(LENSY).map((n) => plan._beatOf?.[n - 1]).filter((b) => b !== undefined))];
    body = lines.filter((l) => BODY.test(l)).map((l) => l.trim());
    if (!bad.length) break;
    let changed = false;
    for (const b of bad) {
      const was = s.text.split('\n').filter((l) => l.startsWith('beat '))[b]?.split(' ')[1];
      (tried[b] ??= new Set()).add(was);
      const next = ALT.find((x) => !tried[b].has(x));
      if (next) { lenses[b] = next; changed = true; }
    }
    if (!changed) break;
  }
  fs.rmSync(tmp, { recursive: true, force: true });
  return { ...s, bad, body, lenses };
}

// ---------------------------------------------------------------- tests: the way stays on the streets and the paths
function tests() {
  const data = JSON.parse(fs.readFileSync(path.join(SERIES, 'world', 'town9-places.json'), 'utf8')), places = data.places;
  let bad = 0;
  const ok = (c, what) => { if (!c) { bad++; console.error('НЕТ: ' + what); } };
  const ids = places.filter((p) => p.door).map((p) => p.id);
  for (const a of ids) for (const b of ids) {
    if (a === b) continue;
    const ways = chaseWays(places, [a, b], data.hub);
    ok(ways.length >= 1 && ways.every((w) => w.length >= 2), `${a}→${b}: пути из ${ways.map((w) => w.length)} точек`);
    for (const way of ways) {
    const legs = legsOf(way);
    ok(legs.every(([p, q]) => q - p <= LEG * 1.5 + 1e-6 && q - p >= LEG / 2 - 1e-6 || legs.length === 1), `${a}→${b}: ноги от ${LEG / 2} до ${LEG * 1.5} studs`);
    // every corner of the way between the first and the last place is a node of the streets or a point of a way in
    const known = new Set([...Object.values(NODES).map(([x, z]) => `${round((x + 0.5) * S)},${round((z + 0.5) * S)}`), ...places.filter((p) => p.door).flatMap((p) => [...(p.route ?? []), p.door].map((s) => `${round(s[0])},${round(s[1])}`))]);
    const inTown = (p) => p[0] < 600;
    ok(way.slice(1, -1).every((p) => known.has(`${p[0]},${p[1]}`) || (inTown(p) && onStreetsStuds(p) < 1)), `${a}→${b}: углы пути на улицах и тропах`);
    }
  }
  const s = chaseScene({ id: 't', places, hubs: data.hub, route: ['market', 'shop'], runner: 'JJ', chasers: ['VIL', 'VIL2', 'VIL3', 'VIL4'], legs: 6 });
  ok(s.legs === 6 && /^=== t /.test(s.text) && (s.text.match(/^beat /gm) ?? []).length === 6, 'сцена: 6 битов');
  const s2 = chaseScene({ id: 't2', places, hubs: data.hub, route: ['square', 'witch', 'mine'], runner: 'JJ', chasers: ['MIK'], legs: 5 });
  ok(s2.ways.length === 2 && s2.legs === 5 && (s2.text.match(/^beat wide/gm) ?? []).length >= 2, 'из города на окраину: два пути, второй открывается общим планом');
  console.log(bad ? `тесты: ошибок ${bad}` : `тесты: ок (${ids.length * (ids.length - 1)} путей между местами)`);
  process.exit(bad ? 1 : 0);
}
function onStreetsStuds(p) { const b = [p[0] / S - 0.5, p[1] / S - 0.5]; return dist(b, onStreets(b)[0]); }

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const a = process.argv.slice(2);
  if (a.includes('--test')) tests();
  const opt = (k, d) => { const i = a.indexOf(`--${k}`); return i >= 0 ? a[i + 1] : d; };
  if (!opt('route') || !opt('runner') || !opt('id')) {
    console.error('node series/tools/chase.mjs --id c01 --route market,river --runner JJ --chasers VIL,VIL2 [--crowd 8] [--legs 6] [--light blocky-day] [--out file]');
    process.exit(2);
  }
  const data = JSON.parse(fs.readFileSync(opt('places', path.join(SERIES, 'world', 'town9-places.json')), 'utf8')), places = data.places;
  let chasers = (opt('chasers', '') || '').split(',').filter(Boolean);
  const crowd = Number(opt('crowd', '0'));
  for (let i = chasers.length; i < crowd; i++) chasers.push(i === 0 ? 'VIL' : `VIL${i + 1}`);
  if (!chasers.length) { console.error('нужен хотя бы один гонитель: --chasers или --crowd'); process.exit(2); }
  const s = chaseScene({ id: opt('id'), title: opt('title'), places, hubs: data.hub, route: opt('route').split(','), runner: opt('runner'), chasers, legs: Number(opt('legs', '0')) || 0, light: opt('light'), runnerPose: opt('runner-pose'), chaserPose: opt('chaser-pose'), chaserFace: opt('chaser-face'), lag: Number(opt('lag', '7')) });
  if (a.includes('--fit')) {
    const ROOT = path.resolve(SERIES, '..');
    const f = await fit({ id: opt('id'), title: opt('title'), places, hubs: data.hub, route: opt('route').split(','), runner: opt('runner'), chasers, legs: Number(opt('legs', '0')) || 0, light: opt('light'), runnerPose: opt('runner-pose'), chaserPose: opt('chaser-pose'), chaserFace: opt('chaser-face'), lag: Number(opt('lag', '7')) },
      { stage: opt('stage', path.join(SERIES, 'ep8-vampire', 'tools', 'stage.mjs')), lib: opt('lib') ?? '', engine: path.resolve(opt('engine', path.join(ROOT, 'sancho-engine'))) });
    if (opt('out')) fs.writeFileSync(opt('out'), f.text); else process.stdout.write(f.text);
    const changed = Object.entries(f.lenses).map(([b, l]) => `бит ${Number(b) + 1} → ${l}`).join(', ');
    console.error(`погоня ${opt('id')}: ${opt('route')}, ног ${f.legs} из ${f.of}, около ${f.seconds} с; объективы ${changed || 'как в рецепте'}; ${f.bad.length ? `НЕ подобран объектив битов ${f.bad.map((b) => b + 1).join(', ')}` : 'объективы чистые'}`);
    for (const l of f.body) console.error(`  тела: ${l}`);
    process.exit(f.bad.length ? 1 : 0);
  }
  if (opt('out')) fs.writeFileSync(opt('out'), s.text); else process.stdout.write(s.text);
  console.error(`погоня ${opt('id')}: ${opt('route')}, ног ${s.legs} из ${s.of}, около ${s.seconds} с, гонителей ${chasers.length}`);
}
