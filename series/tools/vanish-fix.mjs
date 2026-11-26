// Puts back the heroes a shot lost (the engine's rule `vanish`: a hero who stood in sight is not in the cast of a shot
// whose frame holds its place). The engine names every such shot with the hero's point on the ground (render-blocky
// --check --vanish); the tool writes the hero into the shot at that point: standing calm with the face to the hero of
// the shot, or lying and sitting as it did. Every hero it adds is marked `"auto": "vanish"`, so its author sees them and
// a second run takes them out and counts anew.
//
//   node series/tools/vanish-fix.mjs <plan.json> [<plan.json> ...] --lib <library> [--dry] [--jobs 3] [--min 0.167] [--max 1.2] [--logs DIR]
//
// A hero is NOT put back, and its line stays for the animator, when:
//   - the body would be under `--min` of the frame's height (a sixth by default): nobody misses it;
//   - the body would be over `--max` of the frame's height (1.2 by default): it stands at the lens, a back before the frame;
//   - only a strip of the body would be seen at the frame's edge, or the hero would stand before another hero of the shot
//     or half behind one (by the lens and the places of the plan): it would look like a fault of the frame;
//   - the story took the hero away: it ran to its point and is seen next somewhere else, a hero of the shot goes to
//     that very point (a chase would run into it), or the shot has a blow (the lens shakes) and who stands calm through
//     it would be false;
//   - it lies and would be a blot under `--min` of the frame (measured as it lies, not by its height);
//   - it holds a thing and another hero would stand before it within the thing's reach (4.5 studs): a spade would
//     point into that hero;
//   - with the hero in, the engine's check says anything new of that shot (bodies in each other, a body through a thing
//     or a block, the face of the shot's hero covered, another body at the lens, a hero over nothing): the plan with
//     the heroes in is checked, and who brought a new line is taken out again.
// Whom the story took away (a way the plan goes on with past the cut, an entrance, a hero under water) the rule itself
// does not name. A hero put back near who speaks is marked `"aside": true`: the engine does not make it whom the line
// is said to while somebody else is near (an engine that does not know the mark: the hero is left to the animator
// where it would take the talk). --dry counts and writes nothing. MAIZEN_ENGINE: another copy of the engine.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ENGINE = process.env.MAIZEN_ENGINE ? path.resolve(process.env.MAIZEN_ENGINE) : path.resolve(HERE, '..', '..', 'sancho-engine');
export const MARK = 'vanish';

/** a plan without the heroes an earlier run of the tool added */
export function stripAuto(plan) {
  let n = 0;
  for (const s of plan.shots) for (const [id, a] of Object.entries(s.actors ?? {})) if (a && a.auto === MARK) { delete s.actors[id]; n++; }
  return n;
}

/** the last value of `key` (a pose, a face) a hero's record takes within its shot */
export function lastOf(rec, key, dur) {
  let v = rec[key];
  for (const a of [...(rec.act ?? [])].filter((x) => x[key] !== undefined && (x.t ?? 0) <= dur + 1e-6).sort((p, q) => (p.t ?? 0) - (q.t ?? 0))) v = a[key];
  return v;
}

/** the turn of a body at (x, z) that faces the point (tx, tz), degrees of a plan's `place` (a body at 0 looks along -z) */
export const faceTo = (x, z, tx, tz) => { const d = Math.round((Math.atan2(-(tx - x), -(tz - z)) * 1800) / Math.PI) / 10; return d <= -180 ? d + 360 : d === 0 ? 0 : d; };

/** Where a point of the world stands in the frame of a shot's lens as the plan sets it (its start): -1..1 across and
 *  up, how far along the lens's way, and `stud`: how much of the frame's width a stud takes there. Null: behind the
 *  lens, or a lens the plan does not set by an eye and a look. */
export function inLens(cam, p, aspect) {
  if (!Array.isArray(cam?.eye) || !Array.isArray(cam?.look)) return null;
  const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const unit = (a) => { const n = Math.hypot(...a) || 1; return [a[0] / n, a[1] / n, a[2] / n]; };
  const f = unit(sub(cam.look, cam.eye)), right = unit([-f[2], 0, f[0]]), up = [right[1] * f[2] - right[2] * f[1], right[2] * f[0] - right[0] * f[2], right[0] * f[1] - right[1] * f[0]];
  const d = sub(p, cam.eye), depth = dot(d, f), k = 1 / Math.tan(((cam.fov ?? 40) * Math.PI) / 360);
  return depth <= 0.05 ? null : { x: ((dot(d, right) / depth) * k) / aspect, y: (dot(d, up) / depth) * k, depth, stud: k / (depth * aspect) / 2 };
}

/** Why a hero put back at its point would look like a fault of the frame (null: it would not): a strip of a body at
 *  the frame's edge, a body before another hero of the shot, a body half behind one. By the lens and the places the
 *  plan sets at the start of the shot. */
export function looksWrong(plan, f, o = {}) {
  const shot = plan.shots[f.shot - 1], aspect = (plan.width ?? 16) / (plan.height ?? 9), edge = o.edge ?? 0.85, wide = o.wide ?? 1, apart = o.apart ?? 1.5;
  const g = inLens(shot?.cam, f.at, aspect);
  if (!g) return null;
  if (Math.abs(g.x) > edge) return 'у края кадра: была бы видна полоска тела';
  for (const [id, a] of Object.entries(shot.actors ?? {})) {
    if (id === f.id || !Array.isArray(a.place)) continue;
    const q = inLens(shot.cam, [a.place[0], f.at[1] + (a.place[3] ?? 0), a.place[1]], aspect);
    // (two torsos, a stud of half a width each, that lie over each other in the frame with one clearly nearer the lens;
    // who stand side by side at one depth do not hide each other: the engine's `bodies` asks them)
    if (!q || Math.abs(q.depth - g.depth) < apart || Math.abs(q.x - g.x) >= wide * 2 * (g.stud + q.stud)) continue;
    return g.depth < q.depth ? `встанет перед ${id}: закроет его в кадре` : `наполовину за ${id}: была бы видна часть тела`;
  }
  return null;
}

/** the points a hero's record goes through within its shot: its place, then the steps of its walks and moves in time */
function wayOf(rec) {
  const pts = [{ t: 0, p: [rec.place[0], rec.place[1]] }];
  for (const a of [...(rec.act ?? [])].filter((x) => x.walk || x.move).sort((p, q) => (p.t ?? 0) - (q.t ?? 0))) {
    const from = pts.at(-1).p, steps = a.walk ? (Array.isArray(a.walk[0]) ? a.walk : [a.walk]) : [[from[0] + a.move[0], from[1] + a.move[1]]];
    pts.push({ t: a.t ?? 0, p: from });
    steps.forEach((p, i) => pts.push({ t: (a.t ?? 0) + ((a.dur ?? 0) * (i + 1)) / steps.length, p: [p[0], p[1]], run: !!a.run }));
  }
  return pts;
}
/** where a record stands at a moment of its shot */
function whereAt(rec, u) {
  const pts = wayOf(rec);
  for (let i = pts.length - 1; i >= 0; i--) {
    if (u < pts[i].t) continue;
    const n = pts[i + 1];
    if (!n || n.t <= pts[i].t) return pts[i].p;
    const k = Math.min(1, (u - pts[i].t) / (n.t - pts[i].t));
    return [pts[i].p[0] + (n.p[0] - pts[i].p[0]) * k, pts[i].p[1] + (n.p[1] - pts[i].p[1]) * k];
  }
  return pts[0].p;
}
const segDist = (p, a, b) => { const dx = b[0] - a[0], dz = b[1] - a[1], l = dx * dx + dz * dz, k = l ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dz) / l)) : 0; return Math.hypot(p[0] - a[0] - dx * k, p[1] - a[1] - dz * k); };
/** are two shots (indices) of one scene of a film of scenes and of one place */
const together = (plan, i, k) => { const sc = (n) => (plan._scenes ?? []).findIndex((x) => n + 1 >= x.shot0 && n + 1 <= x.shot1); return sc(i) === sc(k) && JSON.stringify(plan.shots[i]?.at ?? null) === JSON.stringify(plan.shots[k]?.at ?? null); };
const real = (plan, k, id) => { const a = plan.shots[k]?.actors?.[id]; return a && a.auto !== MARK && Array.isArray(a.place) ? a : null; };

/** Why the story took a hero away from the point the check names (null: it did not), the coordinator's look of
 *  27.11.2026 at 65 shots the tool had put heroes back into:
 *   - it RAN to that point in the shot it stood in, and where the plan shows it next it is somewhere else (`far` studs
 *     and more): it ran on (x09 shot 7: «Was that... Mikey?» with Mikey put back between the two who ask);
 *   - a hero of the shot goes to that very point (nearer than `into` studs): a chase would run into who stands there
 *     (x08 shot 28: the robbers flee, JJ and the sister run after them);
 *   - the shot has a blow (its lens shakes) and the hero would stand calm through it (part6 shot 22: the tower falls
 *     on the two who stand under it). */
export function leftByStory(plan, f, o = {}) {
  const shot = plan.shots[f.shot - 1], src = f.branch === 'stood' ? real(plan, f.from - 1, f.id) : null, far = o.far ?? 3, into = o.into ?? 2.5, at = [f.at[0], f.at[2]];
  if (src && wayOf(src).at(-1).run) {
    for (let k = f.shot; k < plan.shots.length && together(plan, f.shot - 1, k); k++) {
      const nx = real(plan, k, f.id);
      if (!nx) continue;
      const d = Math.hypot(nx.place[0] - at[0], nx.place[1] - at[1]);
      if (d >= far) return `прибежал сюда в плане ${f.from}, а в плане ${k + 1} он уже в ${d.toFixed(1)} стада отсюда: по сюжету бежит дальше`;
      break;
    }
  }
  for (const [id, a] of Object.entries(shot?.actors ?? {})) {
    if (id === f.id || a.auto === MARK || !Array.isArray(a.place)) continue;
    const way = wayOf(a);
    for (let i = 1; i < way.length; i++) if (segDist(at, way[i - 1].p, way[i].p) < into && Math.hypot(way[i].p[0] - way[i - 1].p[0], way[i].p[1] - way[i - 1].p[1]) > 1) return `в это место в плане идёт ${id}: вбежит в героя (по сюжету он ушёл дальше)`;
  }
  if (f.posture === 'stand' && shot?.cam?.shake) return 'в плане удар (объектив трясётся): спокойно стоящий герой был бы фальшив, поставь его с реакцией';
  return null;
}

/** How much of the frame's height a hero who lies takes as it lies (the check's `tall` is its height as if it stood):
 *  the longer of its length across the frame and its width. Null: a lens the plan does not set by an eye and a look.
 *  (part2v shot 36: the boss lying 28 studs away with his feet to the lens was a dark blot between two faces.) */
export function lyingSize(plan, f) {
  const shot = plan.shots[f.shot - 1], aspect = (plan.width ?? 16) / (plan.height ?? 9), g = inLens(shot?.cam, f.at, aspect);
  if (!g) return null;
  const perStud = g.stud * aspect, long = f.tall / perStud, th = (f.yaw * Math.PI) / 180, dir = [-Math.sin(th), -Math.cos(th)];
  const a = inLens(shot.cam, [f.at[0] + dir[0] * long / 2, f.at[1], f.at[2] + dir[1] * long / 2], aspect), b = inLens(shot.cam, [f.at[0] - dir[0] * long / 2, f.at[1], f.at[2] - dir[1] * long / 2], aspect);
  const along = a && b ? Math.hypot(((a.x - b.x) * aspect) / 2, (a.y - b.y) / 2) : 0;
  return Math.max(along, 0.4 * long * perStud);
}

/** The lines that start in a hero's shot whose speaker it would stand near (`reach` studs: the engine's reach of a talk
 *  with a margin), and whom each line is said to now: the nearest other hero who stands. `takes`: the hero put back
 *  would be nearer than that one, so the engine would turn the speaker to it (x05 shot 34: V1 congratulated V2 put
 *  back 3.4 studs away instead of the sister 7.1 studs away). */
export function talkNear(plan, f, o = {}) {
  const reach = o.reach ?? 14, near = o.near ?? 12, shot = plan.shots[f.shot - 1], t0 = plan.shots.slice(0, f.shot - 1).reduce((n, s) => n + s.dur, 0), out = [];
  if (f.posture === 'lie') return out;
  for (const l of plan.lines ?? []) {
    const u = l.t + 0.05 - t0, sp = l.who !== f.id ? shot?.actors?.[l.who] : null;
    if (u < 0 || u >= shot.dur || !sp || !Array.isArray(sp.place)) continue;
    const me = whereAt(sp, u), mine = Math.hypot(f.at[0] - me[0], f.at[2] - me[1]);
    if (mine > reach) continue;
    let to = null, best = near;
    for (const [id, a] of Object.entries(shot.actors)) {
      if (id === l.who || id === f.id || !Array.isArray(a.place) || /sleep|lying|^lie|fall|flung|faint/.test(lastOf(a, 'pose', u) ?? '')) continue;
      const p = whereAt(a, u), d = Math.hypot(p[0] - me[0], p[1] - me[1]);
      if (d <= best) { best = d; to = id; }
    }
    out.push({ who: l.who, to, takes: !!to && mine < best, text: l.text });
  }
  return out;
}

/** The record of a hero put back into a shot: where the engine saw it, as it was when last seen (`from`: the shot it
 *  stood in, or stands in next). Who stands turns to the hero of the shot in the pose `calm`; who lies or sits stays as
 *  it was. */
export function backRecord(plan, f, calm = null) {
  const src = plan.shots[f.from - 1]?.actors?.[f.id], shot = plan.shots[f.shot - 1];
  if (!src || !shot) return null;
  const dur = plan.shots[f.from - 1].dur, stood = f.branch === 'stood';
  // (who stands is put back standing calm: the pose of its last action, a step or a laugh, held for a whole shot is a
  // figure; the life of the plan breathes and blinks for it)
  const pose = f.posture === 'stand' && calm ? calm : stood ? lastOf(src, 'pose', dur) : src.pose, face = stood ? lastOf(src, 'face', dur) : src.face;
  const on = typeof shot.cam?.on === 'string' ? shot.actors?.[shot.cam.on]?.place : null;
  const x = Math.round(f.at[0] * 100) / 100, z = Math.round(f.at[2] * 100) / 100;
  const yaw = f.posture === 'stand' && on && Math.hypot(on[0] - x, on[1] - z) > 0.5 ? faceTo(x, z, on[0], on[1]) : f.yaw;
  const height = src.place?.[3];
  const rec = { place: height ? [x, z, yaw, height] : [x, z, yaw], pose, ...(face !== undefined ? { face } : {}) };
  // (who lies or sits goes on with what it did lying: a sleeper snores on)
  if (f.posture !== 'stand') { const loops = (src.act ?? []).filter((a) => a.do && a.lying).map((a) => ({ ...a, t: 0, ddur: shot.dur })); if (loops.length) rec.act = loops; }
  const held = (src.props ?? []).filter((p) => p.hand && p.t0 === undefined && p.t1 === undefined);
  if (held.length) rec.props = held.map((p) => ({ ...p }));
  rec.auto = MARK;
  return rec;
}

/** The lines of a check as items of one shot each: `wall JJ: план 3 …; план 5 …` is two items. */
export function itemsOf(text) {
  const out = [];
  for (const raw of text.split(/\r?\n/)) {
    if (!/^ {2}\S/.test(raw)) continue;
    const line = raw.trim(), head = /^(.*?): план \d/.exec(line);
    if (head && line.includes('; план ')) for (const part of line.slice(head[1].length + 2).split('; ')) out.push(`${head[1]}: ${part}`);
    else out.push(line);
  }
  return out;
}
/** the shots an item names */
export const shotsOf = (item) => [...new Set([...item.matchAll(/план(?:ы|ах|е)? (\d+)(?: и (\d+))?/g)].flatMap((m) => [m[1], m[2]]).filter(Boolean).map(Number))];
/** an item without its numbers of seconds and shares: the same miss a little longer is not a new one */
const keyOf = (item) => item.replace(/\d+(\.\d+)?(?= ?(с|%|стада|градус))/g, '#').replace(/\(с # с плана\)/g, '');

function check(planFile, lib) {
  return new Promise((resolve) => {
    const p = spawn(process.execPath, ['--no-warnings', 'packages/backends/own/tools/render-blocky.ts', planFile, path.join(os.tmpdir(), 'vanish-fix.mp4'), '--lib', lib, '--check', '--no-memo', '--vanish'], { cwd: ENGINE, windowsHide: true });
    let out = '';
    p.stdout.on('data', (d) => { out += d; });
    p.stderr.on('data', (d) => { out += d; });
    p.on('close', (code) => {
      const fixes = [...out.matchAll(/^vanish-fix (\{.*\})\s*$/gm)].map((m) => JSON.parse(m[1]));
      resolve({ code, out, items: itemsOf(out), fixes, broken: /Error|ENOENT|Traceback/.test(out) && !/^план /m.test(out) });
    });
  });
}

/** Whom the thing in a hand of a hero put back would point into: another hero of the shot before it (within 60
 *  degrees of where its record faces) nearer than `reach` studs, the length of an arm and a spade. Null: nobody, or
 *  the record holds nothing. `more`: the heroes the same run already puts back into the shot. (x08 shot 5: Mikey put
 *  back 4.1 studs from the sister and turned to her, the blade of his spade at her arm; a hero 4.7 studs away was fine.) */
export function thingPokes(plan, f, rec, o = {}) {
  if (!(rec.props ?? []).length) return null;
  const reach = o.reach ?? 4.5, th = (rec.place[2] * Math.PI) / 180, fwd = [-Math.sin(th), -Math.cos(th)];
  for (const [id, a] of [...Object.entries(plan.shots[f.shot - 1]?.actors ?? {}), ...(o.more ?? []).map((x) => [x.id, x])]) {
    if (id === f.id || !Array.isArray(a.place)) continue;
    const dx = a.place[0] - rec.place[0], dz = a.place[1] - rec.place[1], d = Math.hypot(dx, dz);
    if (d < reach && d > 1e-6 && (dx * fwd[0] + dz * fwd[1]) / d > 0.5) return { id, d, kind: rec.props[0].kind };
  }
  return null;
}

/** One plan: the heroes to put back, those the check takes out again, what is left. Writes the plan unless `dry`. */
export async function fixPlan(file, lib, o = {}) {
  const min = o.min ?? 1 / 6, max = o.max ?? 1.2, plan = JSON.parse(fs.readFileSync(file, 'utf8')), had = stripAuto(plan);
  const tmp = path.join(os.tmpdir(), `vanish-fix-${process.pid}-${path.basename(path.dirname(file))}-${path.basename(file)}`);
  const write = (p) => fs.writeFileSync(tmp, JSON.stringify(p, null, 1));
  write(plan);
  const base = await check(tmp, lib);
  if (base.broken) { fs.rmSync(tmp, { force: true }); return { file, error: base.out.split(/\r?\n/).filter(Boolean).slice(-2).join(' | ').slice(0, 240) }; }
  // (an engine before work/win 6613a8ad names the lines and prints nothing for the tool: that is not «no hero to put back»)
  if (!base.fixes.length && base.items.some((x) => x.startsWith('vanish '))) { fs.rmSync(tmp, { force: true }); return { file, error: `движок ${ENGINE} называет строки vanish, но не печатает их для инструмента: нужен work/win от 6613a8ad (render-blocky --check --vanish)` }; }
  // (--logs DIR: the check of the plan as it was and as it is left, a file each, for a count of the other rules)
  const label = path.basename(file) === 'plan.json' ? path.basename(path.dirname(file)) : path.basename(file, '.json');
  if (o.logs) fs.writeFileSync(path.join(o.logs, `${label}.log`), base.out);
  const lines = base.items.filter((x) => x.startsWith('vanish ')).length, left = [], done = [];
  let ground = base, after = lines;
  // (a pass puts back who the check names; a hero put back into a shot may now be missed in the next one: pass again)
  for (let pass = 0; pass < 4; pass++) {
    const baseKeys = new Set(ground.items.filter((x) => !x.startsWith('vanish ')).map(keyOf));
    let adds = [];
    for (const f of ground.fixes) {
      if (left.some((x) => x.id === f.id && x.shot === f.shot) || plan.shots[f.shot - 1].actors?.[f.id]) continue;
      if (f.tall < min) { left.push({ ...f, why: `мелко: ${Math.round(f.tall * 100)}% высоты кадра` }); continue; }
      if (f.tall > max) { left.push({ ...f, why: `у самого объектива: тело ${Math.round(f.tall * 100)}% высоты кадра, встанет спиной перед кадром` }); continue; }
      const wrong = looksWrong(plan, f);
      if (wrong) { left.push({ ...f, why: wrong }); continue; }
      const gone = leftByStory(plan, f);
      if (gone) { left.push({ ...f, why: gone }); continue; }
      const lies = f.posture === 'lie' ? lyingSize(plan, f) : null;
      if (lies !== null && lies < min) { left.push({ ...f, why: `лежит и мелко: ${Math.round(lies * 100)}% высоты кадра, было бы пятно` }); continue; }
      // (who would stand near a speaker is marked `aside`, so the line is still said to whom the plan staged it with;
      // an engine that does not know the mark would turn the speaker to the hero put back)
      const talk = talkNear(plan, f), takes = talk.find((x) => x.takes);
      if (takes && !(f.v >= 2)) { left.push({ ...f, why: `перехватит взгляд разговора: ${takes.who} говорит с ${takes.to}, а вписанный ближе (движок без метки aside)` }); continue; }
      const rec = backRecord(plan, f, o.calm ?? null);
      if (!rec) { left.push({ ...f, why: 'нет записи героя в плане-источнике' }); continue; }
      const poke = thingPokes(plan, f, rec, { more: adds.filter((x) => x.shot === f.shot).map((x) => ({ id: x.id, place: x.rec.place })) });
      if (poke) { left.push({ ...f, why: `держит предмет ${poke.kind}, а перед ним в ${poke.d.toFixed(1)} стада стоит ${poke.id}: предмет упрётся в него, поставь сам (отодвинь или поверни)` }); continue; }
      if (talk.length && f.v >= 2) rec.aside = true;
      adds.push({ ...f, rec });
    }
    let now = ground, rounds = 0;
    while (adds.length && rounds < 4) {
      rounds++;
      const trial = JSON.parse(JSON.stringify(plan));
      for (const x of adds) trial.shots[x.shot - 1].actors[x.id] = x.rec;
      write(trial);
      now = await check(tmp, lib);
      if (now.broken) { for (const x of adds) left.push({ ...x, why: 'проверка плана с героями упала' }); adds = []; break; }
      const fresh = now.items.filter((x) => !x.startsWith('vanish ') && !baseKeys.has(keyOf(x)));
      const bad = new Map();
      for (const item of fresh) {
        const shots = shotsOf(item), inShot = adds.filter((x) => shots.includes(x.shot));
        const named = inShot.filter((x) => new RegExp(`(^|[^A-Za-z0-9_])${x.id}([^A-Za-z0-9_]|$)`).test(item));
        // (a line of no shot, the share of a rule over the whole plan: who of the added it names; if nobody, it is not theirs)
        const whose = shots.length ? (named.length ? named : inShot) : adds.filter((x) => item.startsWith(`${item.split(' ')[0]} ${x.id}:`));
        for (const x of whose) if (!bad.has(x)) bad.set(x, item);
      }
      if (!bad.size) break;
      for (const [x, item] of bad) left.push({ ...x, why: `с героем проверка говорит: ${item.slice(0, 150)}` });
      adds = adds.filter((x) => !bad.has(x));
    }
    if (rounds >= 4 && adds.length) { for (const x of adds) left.push({ ...x, why: 'четыре круга проверки не сошлись' }); adds = []; }
    if (!adds.length) break;
    for (const x of adds) plan.shots[x.shot - 1].actors[x.id] = x.rec;
    done.push(...adds);
    ground = now;
    after = now.items.filter((x) => x.startsWith('vanish ')).length;
  }
  const adds = done;
  if (o.logs) fs.writeFileSync(path.join(o.logs, `${label}.after.txt`), ground.out);
  if (!o.dry && (adds.length || had)) { const t = `${file}.vanish-fix.tmp`; fs.writeFileSync(t, JSON.stringify(plan, null, 1)); fs.renameSync(t, file); }
  fs.rmSync(tmp, { force: true });
  return { file, lines, had, adds: adds.map(({ rec, ...x }) => ({ ...x, pose: rec.pose, place: rec.place })), shots: new Set(adds.map((x) => x.shot)).size, after, left: left.filter((x) => !plan.shots[x.shot - 1].actors?.[x.id]) };
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2), opt = (k) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : undefined; };
  const files = args.filter((x, i) => x.endsWith('.json') && !['--lib', '--logs'].includes(args[i - 1])), lib = opt('--lib'), dry = args.includes('--dry'), jobs = Number(opt('--jobs') ?? 3), min = opt('--min') ? Number(opt('--min')) : undefined, max = opt('--max') ? Number(opt('--max')) : undefined;
  if (!files.length || !lib) { console.error('node series/tools/vanish-fix.mjs <plan.json> [...] --lib <library> [--dry] [--jobs 3] [--min 0.167] [--max 1.2] [--logs DIR]'); process.exit(2); }
  // (the calm pose of who stands: the library's own, if it has one)
  let calm = null;
  try { const j = JSON.parse(fs.readFileSync(path.join(path.resolve(lib), 'poses', 'poses.json'), 'utf8')); if ((j.poses ?? j).stand_neutral) calm = 'stand_neutral'; } catch { /* a library without the list of poses: the hero keeps its last pose */ }
  const logs = opt('--logs') ? path.resolve(opt('--logs')) : null;
  if (logs) fs.mkdirSync(logs, { recursive: true });
  const name = (f) => (path.basename(f) === 'plan.json' ? path.basename(path.dirname(f)) : path.basename(f, '.json'));
  const results = [], queue = [...files];
  await Promise.all(Array.from({ length: Math.max(1, jobs) }, async () => {
    while (queue.length) {
      const f = queue.shift(), r = await fixPlan(path.resolve(f), path.resolve(lib), { dry, min, max, calm, logs });
      results.push(r);
      if (r.error) { console.log(`${name(f)}: ОШИБКА проверки: ${r.error}`); continue; }
      console.log(`${name(f)}: строк vanish ${r.lines}; ${dry ? 'вернул бы' : 'вернул'} героев ${r.adds.length} в ${r.shots} планах; строк останется ${r.after}${r.had ? `; прежних авто убрано ${r.had}` : ''}`);
      for (const x of r.adds) console.log(`  + план ${x.shot}: ${x.id} на ${x.place.slice(0, 2).join(' ')}, поза ${x.pose} (${x.branch === 'stood' ? `стоял в плане ${x.from}` : `стоит в плане ${x.from}`}, ${Math.round(x.tall * 100)}% кадра)`);
      for (const x of r.left) console.log(`  - план ${x.shot}: ${x.id} оставлен аниматору: ${x.why}`);
    }
  }));
  const ok = results.filter((r) => !r.error), sum = (k) => ok.reduce((n, r) => n + k(r), 0);
  console.log(`итог${dry ? ' (сухой прогон)' : ''}: планов-файлов ${ok.length}, строк vanish ${sum((r) => r.lines)}, героев ${dry ? 'вернул бы' : 'вернул'} ${sum((r) => r.adds.length)} в ${sum((r) => r.shots)} планах, строк останется ${sum((r) => r.after)}, оставлено аниматору ${sum((r) => r.left.length)}${results.length - ok.length ? `, ошибок ${results.length - ok.length}` : ''}`);
  if (results.some((r) => r.error)) process.exitCode = 1;
}
