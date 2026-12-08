// Builds the scenes of the third video («Baby JJ Adopted by a Wolf Pack») from its script with the engine's stager,
// the way series/tools/stagekit.mjs builds the first video's (the same script format, read by the same rules).
//   node series/ep3-wolves/tools/stage.mjs [s01,s02]      -> series/ep3-wolves/scenes/<id>/plan.json
//
// What is this video's own:
// - the babies are heroes at 0.6 of a grown hero's height (the cast's `scale`, core evaluate.ts);
// - the wolves, the chicken and Mikey in his shell are not heroes of the engine (it has no wolf of the game yet): they
//   are models of cells with a frame for each pose (wolf_props.py), moved as props of the shot. Their lines are the
//   game's sounds, shown as captions; a beat whose hero is one of them is shot by a lens computed here (lens `point`);
// - the script's props take the size of this video's models (wolf_props.SCALE), not the script's scale numbers;
// - rain (no rain in the engine) is drops of light blue glass falling round the hero;
// - the lines show as words on the screen (no voice takes yet) without the tags of the voices ([whispers]).
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { withFix } from '../../tools/fixmerge.mjs';
import { takeFromPlace } from '../../tools/takefromplace.mjs';
import { poseAfter } from '../../tools/actionpose.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const EP = path.resolve(HERE, '..');
const SERIES = path.resolve(EP, '..');
// (MAIZEN_ENGINE: a trial of an engine branch stages the scenes with that copy's stager; nothing else reads it here)
const ENGINE = process.env.MAIZEN_ENGINE ? path.resolve(process.env.MAIZEN_ENGINE) : path.resolve(SERIES, '..', 'sancho-engine');
const { Stage, takeKey } = await import(pathToFileURL(path.join(ENGINE, 'packages/backends/own/src/stager.ts')).href);

// the sizes of the video's models and their frames, from wolf_props.py
// (the python: $PYTHON first, then python on Windows, where python3 is the Store's stub (code 9009), python3 elsewhere)
const PYTHON = process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3');
const PROPS_INFO = JSON.parse(execFileSync(PYTHON, ['-c', `
import sys, json; sys.dont_write_bytecode = True; sys.path.insert(0, ${JSON.stringify(HERE)})
import wolf_props as w
print(json.dumps({'scale': w.SCALE, 'pup': w.PUP_SCALE, 'kinds': sorted(w.PROPS)}))`], { encoding: 'utf8', windowsHide: true }));
const SCALE = PROPS_INFO.scale;

// ---------------------------------------------------------------- the cast
const BABY = 0.6;
export const CAST = {
  BJJ: { role: 'jj_baby', outfit: 1, scale: BABY }, BJJ0: { role: 'jj_baby_plain', outfit: 1, scale: BABY }, BJJW: { role: 'jj_baby_wolf', outfit: 1, scale: BABY },
  DAD: { role: 'jj_dad', outfit: 1 },
  BMK: { role: 'mikey_baby', outfit: 1, scale: BABY }, BMKB: { role: 'mikey_baby_bush', outfit: 1, scale: BABY },
  BOSS: { role: 'pillager_boss', outfit: 1 }, PIL: { role: 'pillager_plain', outfit: 1 }, PIL2: { role: 'pillager', outfit: 1 },
  VIL: { role: 'villager_vendor', outfit: 1 }, VIL2: { role: 'villager', outfit: 1 },
  CAM: { role: 'villager', outfit: 1 },
};
// baby JJ before the river has both shoes (the scenes of the day before: s02-s05)
const BEFORE = new Set(['s02', 's03', 's04', 's05']);
const castOf = (id, scene) => (id === 'BJJ' && BEFORE.has(scene) ? { ...CAST.BJJ, role: 'jj_baby_before' } : CAST[id]);
const VOICE = { jj_baby: 'jj_baby', jj_dad: 'jj_dad', mikey_baby: 'mikey_baby', pillager_boss: 'pillager_boss', pillager: 'pillager', villager: 'villager' };
// the colours of the words: the game's chat palette only (the standard's rule words)
export const SPEAKERS = {
  BJJ: { color: '#55ffff', voice: 'jj_baby' }, BJJ0: { color: '#55ffff', voice: 'jj_baby' }, BJJW: { color: '#55ffff', voice: 'jj_baby' },
  DAD: { color: '#ffaa00', voice: 'jj_dad' },
  BMK: { color: '#55ff55', voice: 'mikey_baby' }, BMKB: { color: '#55ff55', voice: 'mikey_baby' }, BMKS: { color: '#55ff55', voice: 'mikey_baby' },
  BOSS: { color: '#ff5555', voice: 'pillager_boss' }, PIL: { color: '#aaaaaa', voice: 'pillager_kind' }, PIL2: { color: '#aaaaaa', voice: 'pillager_sleepy' },
  VIL: { color: '#ffff55', voice: 'villager' }, VIL2: { color: '#ffff55', voice: 'villager' }, CAM: { color: '#ffffff' },
};
/**
 * How a hero listens (the engine's stager, `listen`): `react` answers the end of a line it hears with one short pose
 * and stands; the older `loop` shifts from pose to pose all the time it is silent. The owner on the wedding film,
 * 27.11.2026: «куча моментов, где женщина в свадебном платье просто махает руками, ничего не происходит… супер
 * скучно»; his word through the coordinator: videos 3-5 are staged without the loop (the lessons audit of 28.11.2026,
 * cause 7: the stagers did not pass the field). An engine without the manner (before the merge of work/pack) does not
 * read the field and stages the loop as before: the plans change on the first build with the merged engine, all of
 * them at once, and the checks idle and frozen then name the silences that are too long (cut them in the script).
 */
export const LISTEN = 'react';
const STYLE = { BJJ: 'fidgety', BJJ0: 'fidgety', BJJW: 'fidgety', DAD: 'plain', BMK: 'calm', BMKB: 'calm', BOSS: 'commanding', PIL: 'calm', PIL2: 'calm', VIL: 'calm', VIL2: 'calm', CAM: 'plain' };
export const VOICE_MODEL = { model: 'eleven_v4', stability: 0.5, similarity: 0.75 };
// the creatures: drawn as props of cells, a model a frame
const MOBS = {
  LUNA: { kind: 'wolf', coat: 'pale', scale: SCALE.wolf_pale_stand, color: '#ffffff', speed: [4.5, 9] },
  ALPHA: { kind: 'wolf', coat: 'black', scale: SCALE.wolf_black_stand, color: '#ffffff', speed: [4.5, 9] },
  PUP: { kind: 'wolf', coat: 'pale', scale: PROPS_INFO.pup, color: '#ffffff', speed: [4, 7.5] },
  W2: { kind: 'wolf', coat: 'ashen', scale: SCALE.wolf_ashen_stand, color: '#ffffff', speed: [4.5, 9] },
  W3: { kind: 'wolf', coat: 'ashen', scale: SCALE.wolf_ashen_stand, color: '#ffffff', speed: [4.5, 9] },
  CHK: { kind: 'chicken', scale: SCALE.chicken_stand, color: '#ffffff', speed: [3, 6.5] },
  BMKS: { kind: 'shell', scale: SCALE.mikey_shell, color: '#9be15d', speed: [3, 5] },
};
const isMob = (id) => !!MOBS[id];
// the height of a creature's head over its feet and its length (studs), for lenses and effects
const headOf = (m) => (m.kind === 'wolf' ? 17 : m.kind === 'chicken' ? 12 : 6) * 2.5 * m.scale;
const frameKind = (m, frame) => {
  if (m.kind === 'wolf') return `wolf_${m.coat}_${frame.replace(/^wolf_/, '')}`;
  if (m.kind === 'chicken') return `chicken_${frame.replace(/^chicken_/, '')}`;
  return 'mikey_shell';
};
// a chicken's or a wolf's stride in eight poses (the legs 30, 15, 0, -15, -30, -15, 0, 15 degrees, 20 poses a second) instead of a swap between two
// at 5 Hz, 60 degrees a jump: the owner's «куры лагают» (9 Dec 2026); qa and qb are made by series/tools/mob_blend_frames.py (wolves: «куры лагают» applies to them too)
const STRIDE = ['step1', 'qa', 'stand', 'qb', 'step2', 'qb', 'stand', 'qa'];
const restFrame = (m) => (m.kind === 'wolf' ? 'stand' : m.kind === 'chicken' ? 'stand' : 'shell');
const validFrame = (m, f) => {
  const name = String(f).replace(/^(wolf|chicken)_/, '');
  if (m.kind === 'wolf') return ['stand', 'sit', 'lie', 'howl', 'snarl', 'beg', 'step1', 'step2', 'stand_open', 'sit_open', 'lie_open'].includes(name) ? name : 'stand';
  if (m.kind === 'chicken') return ['stand', 'peck', 'step1', 'step2'].includes(name) ? name : 'stand';
  return 'shell';
};

// ---------------------------------------------------------------- sounds, props
const SND = path.join(SERIES, 'sounds');
// the game's sounds that are not in git come from the game itself (26.3, Mojang's asset server, by the launcher's index:
// ~/maizen-game/sounds); the wolves have their own voices there (classic, big, baby) and no howl: the howl is the
// wolf's whine drawn out and echoed (series/ep3-wolves/tools/wolf-sounds.sh)
const GAME_SND = path.join(process.env.HOME || '', 'maizen-game', 'sounds');
const sound = (name) => { for (const dir of [SND, GAME_SND]) { const f = path.join(dir, `${name}.ogg`); if (fs.existsSync(f)) return f; } return null; };
const WOLF_VOICE = { LUNA: 'classic', W2: 'classic', W3: 'classic', ALPHA: 'big', PUP: 'baby' };
function wolfSound(name, who) {
  const v = WOLF_VOICE[who] ?? 'classic', m = /^mob\/wolf\/([a-z]+)(\d?)$/.exec(name);
  if (!m) return sound(name);
  const [, kind, n] = m;
  if (kind === 'shake') return sound('mob/wolf/shake');
  if (v === 'baby') {
    const b = { bark: `ambient${n || 1}`, growl: `angry${n || 1}`, whine: `whine${n || 1}`, howl: null, panting: 'pant1' }[kind];
    return b ? sound(`mob/wolf/baby/${b}`) : sound(`mob/wolf/classic/howl${n || 1}`);
  }
  const f = { bark: `bark${n || 1}`, growl: `growl${n || 1}`, whine: 'whine', howl: `howl${n || 1}`, panting: 'panting' }[kind];
  return f ? sound(`mob/wolf/${v}/${f}`) : sound(name);
}
const soundOfWords = (who, text) => {
  const t = text.toLowerCase();
  if (MOBS[who]?.kind === 'chicken') return sound(/bawk!$|hurt/.test(t) && t === 'bawk!' ? 'mob/chicken/hurt1' : 'mob/chicken/say1');
  const kind = /awoo/.test(t) ? 'howl1' : /gr+|rrr/.test(t) ? 'growl1' : /hm+|hr+/.test(t) ? 'whine1' : 'bark1';
  return wolfSound(`mob/wolf/${kind}`, who);
};
// items of the game on the ground: their size (a block is 1)
const GROUND_ITEM = { cake: 0.55, cookie: 0.32, lily_pad: 1.0, keys: 0.35, bone: 0.4, steak: 0.45, potion: 0.4, letter: 0.4, baby_shoe: 0.35, drawing: 0.45 };
const HELD_CELLS = { headphones: 'hand', umbrella: 'hand', wolf_luna: 'carry' };
function sizeProp(p) {
  const k = p.scale ?? 1;
  // the notice of the lost baby stands on the ground on its own posts (the script puts it 4 studs up, on a board of the world)
  if (p.kind === 'poster_lost') p = { ...p, at: [p.at[0], 0, p.at[2]] };
  if (SCALE[p.kind] !== undefined) return { ...p, scale: +(SCALE[p.kind] * k).toFixed(5) };
  if (GROUND_ITEM[p.kind] !== undefined) return { ...p, scale: GROUND_ITEM[p.kind] };
  return p;
}

// ---------------------------------------------------------------- parsing (the format of stagekit.mjs)
const num = (s) => Number(s);
const vec = (s) => s.split(',').map(Number);
function val(s) {
  if (/^-?\d+(\.\d+)?$/.test(s)) return Number(s);
  if (/^-?[\d.]+(,-?[\d.]+)+$/.test(s)) return vec(s);
  if (s === 'true') return true; if (s === 'false') return false;
  return s;
}
function kv(tokens) {
  const o = {}, rest = [];
  for (const t of tokens) { const m = /^([a-zA-Z_][a-zA-Z0-9_]*)=(.*)$/.exec(t); if (m) o[m[1]] = val(m[2]); else rest.push(t); }
  return { o, rest };
}
function atOf(tokens) {
  const i = tokens.findIndex((t) => t.startsWith('@'));
  if (i < 0) return { t: 0, rest: tokens };
  return { t: Number(tokens[i].slice(1)), rest: tokens.filter((_, j) => j !== i) };
}
function propOf(tok0) {
  const { o, rest } = kv(tok0);
  const [kind, at, yaw, scale] = rest;
  const p = vec(at);
  const pr = { kind, at: [p[0], p[1], p[2]], ...(yaw !== undefined ? { yaw: num(yaw) } : {}), ...(scale !== undefined ? { scale: num(scale) } : {}) };
  for (const k of ['to', 'tm', 'dur', 'spin', 'arc', 'ease', 't0', 't1']) if (o[k] !== undefined) pr[k] = o[k];
  if (pr.spin !== undefined && !pr.to) pr.to = [...pr.at];
  return sizeProp(pr);
}
// the animator's moves of a script's spot where a lens had no room (the script's words and turns stay): Dad at the
// window stood in the wall's line, and every lens in the room saw the back of his head (s19b)
// The notice of the lost baby stood two studs before Dad's face: every lens on him from the front looked through it (s10)
// The wolves in the cage cart stood 0.75 studs over its deck, and Luna's howl put her head through its roof (s24)
const MOVE = { s19b: { DAD: [-90, -3] }, s10: { poster_lost: [-71, 6] }, s24: { LUNA: [112, 4, 1.25], PUP: [115, 4, 1.25] },
  // the hunter on the engine faced its cab, and his lines were shot over its red roof: he looks out to the hill (s37)
  s37: { PIL2: [48, 15, 2, 180] } };
export function parseScript(text, file) {
  const scenes = [];
  let sc = null;
  for (const [n, raw] of text.split(/\r?\n/).entries()) {
    const line = raw.replace(/\s+#.*$/, '').trim();
    if (!line || line.startsWith('#')) continue;
    const where = `${path.basename(file)}:${n + 1}`;
    if (line.startsWith('===')) {
      const parts = line.slice(3).split('|').map((s) => s.trim());
      const { o } = kv((parts[2] ?? '').split(/\s+/).filter(Boolean));
      sc = { id: parts[0], title: parts[1] ?? '', light: o.light ?? 'blocky-plain', doors: o.doors ?? null, ground: o.ground ?? null, cast: [], put: {}, props: [], beats: [], where };
      scenes.push(sc);
      continue;
    }
    if (!sc) throw new Error(`${where}: строка до первой сцены`);
    const [head, ...clauses] = line.split('|').map((s) => s.trim());
    const tok = head.split(/\s+/);
    if (tok[0] === 'cast') { sc.cast = tok.slice(1); continue; }
    if (tok[0] === 'put' && tok[2] === 'off') { sc.put[tok[1]] = 'off'; continue; }
    if (tok[0] === 'put') { const [, id, at, pose, face] = tok; const p = vec(at); const mv = MOVE[sc.id]?.[id]; if (mv) { p[0] = mv[0]; p[1] = mv[1]; if (mv[2] !== undefined) { p[2] ??= 0; p[3] = mv[2]; } if (mv[3] !== undefined) p[2] = mv[3]; } sc.put[id] = { place: [p[0], p[1], p[2] ?? 0, ...(p[3] !== undefined ? [p[3]] : [])], pose: pose ?? 'stand_neutral', face: face ?? 'calm' }; continue; }
    if (tok[0] === 'prop') { const pr = propOf(tok.slice(1)), mv = MOVE[sc.id]?.[pr.kind]; if (mv) pr.at = [mv[0], pr.at[1], mv[1]]; sc.props.push(pr); continue; }
    if (tok[0] === 'accept') { (sc.accept ??= []).push({ kind: tok[1].replace(/_/g, ' '), who: tok[2], beat: Number(tok[3]) - 1, why: tok.slice(4).join(' ') }); continue; }
    if (tok[0] !== 'beat') throw new Error(`${where}: не понял «${tok[0]}»`);
    const [, lens, hero, ...opts] = tok;
    const { o } = kv(opts);
    const flags = new Set(opts.filter((t) => !t.includes('=')));
    const b = { lens, on: hero, where };
    if (o.dur !== undefined) b.dur = o.dur;
    if (o.az !== undefined) b.az = o.az;
    if (o.move) b.move = o.move;
    if (flags.has('still')) b.move = 'still';
    if (o.amt !== undefined) b.amount = o.amt;
    if (o.cast !== undefined) b.cast = o.cast === '-' ? [] : String(o.cast).split(',');
    if (flags.has('nofx')) b.effects = false;
    if (o.eye) b.eye = o.eye; if (o.look) b.look = o.look; if (o.fov) b.fov = o.fov;
    for (const c of clauses) clause(b, c, where);
    sc.beats.push(b);
  }
  return scenes;
}
function addAct(b, who, act) { (b.acts ??= {})[who] ??= []; b.acts[who].push(act); }
function clause(b, c, where) {
  const m = /^([A-Z][A-Z0-9]*)(?:@([\d.]+))?:\s*(.+)$/.exec(c);
  if (m) {
    const say = { who: m[1], text: m[3].trim() };
    if (m[2] !== undefined) say.t = Number(m[2]);
    if (!b.say) b.say = say; else (b.more ??= []).push(say);
    return;
  }
  for (const part of c.split(';').map((s) => s.trim()).filter(Boolean)) {
    const tok = part.split(/\s+/);
    const { t, rest } = atOf(tok);
    const { o, rest: r } = kv(rest);
    const [w0, w1, ...more] = r;
    switch (w0) {
      case 'fx': { const f = { type: w1, on: more[0] ?? b.on, t, ...o }; (b.fx ??= []).push(f); continue; }
      case 'snd': { if (/^mob\/wolf\//.test(w1)) { (b.wsnd ??= []).push({ t, name: w1, gain: more[0] !== undefined ? Number(more[0]) : -6 }); continue; } const f = sound(w1); if (!f) { (b.missing ??= []).push(w1); continue; } b.snd ??= []; b.snd.push([t, f, more[0] !== undefined ? Number(more[0]) : -6]); continue; }
      case 'set': { if (more[0] === 'off') { (b.set ??= {})[w1] = null; continue; } const s = {}; for (const [k, v] of Object.entries(o)) { if (k === 'at') s.place = Array.isArray(v) ? v : [v]; else s[k] = v; } (b.set ??= {})[w1] = { ...(b.set?.[w1] ?? {}), ...s }; continue; }
      case 'cam': { b.cam = { ...(b.cam ?? {}), ...o }; continue; }
      case 'gaze': { b.gaze = /^[A-Z]/.test(w1) ? { on: w1 } : { at: vec(w1) }; continue; }
      case 'touch': { const tt = { kind: w1, who: more[0], to: more[1], at: t, ...o }; b.touch = [...(b.touch ?? []), tt]; continue; }
      case 'tag': { (b.tag ??= []).push([Number(w1), Number(more[0]), more.slice(1).join(' ')]); continue; }
      case 'light': { b.light = w1; continue; }
      case 'prop': { (b.props ??= []).push(propOf(tok.filter((x) => !x.startsWith('@')).slice(1))); continue; }
    }
    const who = w0, verb = w1;
    if (!/^[A-Z][A-Z0-9]*$/.test(who)) throw new Error(`${where}: не понял «${part}»`);
    switch (verb) {
      case 'walk': { const pts = more.filter((x) => /,/.test(x)).map(vec), run = more.includes('run'); addAct(b, who, { t, walk: pts, ...(o.dur !== undefined ? { dur: o.dur } : {}), ...(run ? { gait: 'run' } : {}) }); continue; }
      case 'pose': addAct(b, who, { t, pose: more[0], dur: 0.35, ease: 'smooth', ...o }); continue;
      case 'face': addAct(b, who, { t, face: more[0] }); continue;
      case 'turn': addAct(b, who, { t, turn: Number(more[0]), dur: o.dur ?? 0.35 }); continue;
      case 'lift': addAct(b, who, { t, lift: Number(more[0]), ...(o.dur !== undefined ? { dur: o.dur } : {}) }); continue;
      case 'move': addAct(b, who, { t, move: vec(more[0]), dur: o.dur ?? 0.4 }); continue;
      case 'snore': addAct(b, who, { t, do: 'snore' }); continue;
      case 'eyes': addAct(b, who, { t, eyes: more[0] }); continue;
      // (a model of cells in a hand takes the sheet's own size: the script's scale is for the game's items, and at 0.5 the
      // headphones were six times their size, Luna at 1 sixteen times: a red wall behind Dad's head, s02, a grey one in s41)
      case 'hold': { const h = { kind: more[0], hand: o.hand ?? 'Right', scale: SCALE[more[0]] ?? o.scale }; b.set ??= {}; b.set[who] = { ...(b.set[who] ?? {}), props: [h] }; continue; }
      case 'drop': { b.set ??= {}; b.set[who] = { ...(b.set[who] ?? {}), props: [] }; continue; }
    }
    throw new Error(`${where}: действие «${verb}» не знаю`);
  }
}

// ---------------------------------------------------------------- the creatures as props
const R = Math.PI / 180;
const fwd = (yaw) => [-Math.sin(yaw * R), -Math.cos(yaw * R)];            // the way a yaw looks (0 north, 90 west)
const yawOf = (dx, dz) => Math.atan2(-dx, -dz) / R;
const r3 = (x) => Math.round(x * 1000) / 1000;
const lerp = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);

/** The segments of a creature in a beat: { kind, scale, a: [x,y,z], b: [x,y,z], t0, t1, yaw, spin } in beat seconds;
 *  its state moves on. Its last segment lasts to the end of the beat (t1 Infinity). */
function mobSegments(id, st, acts) {
  const m = MOBS[id], out = [];
  let c = 0;
  const here = () => [st.x, st.y, st.z];
  const seg = (t0, t1, frame, a, b, spin = 0, yaw = st.yaw) => { if (t1 > t0 + 1e-6) out.push({ who: id, kind: frameKind(m, frame), scale: m.scale, a, b, t0, t1, yaw, spin }); };
  const events = [...acts].sort((p, q) => (p.t ?? 0) - (q.t ?? 0));
  for (const e of events) {
    const t = Math.max(e.t ?? 0, c);
    if (t > c) seg(c, t, st.frame, here(), here());
    c = t;
    if (e.pose) { st.frame = validFrame(m, e.pose); continue; }
    if (e.talk !== undefined) {
      // the jaw opens and shuts by turns (a frame of its own pose with the mouth open), if the pose has one
      const base = st.frame, open = `${base}_open`;
      if (m.kind !== 'wolf' || !['stand', 'sit', 'lie'].includes(base)) continue;
      // (till the next pose: a howl set with the words began only after the jaw's turns, s24)
      const next = events.find((x) => x.pose && (x.t ?? 0) >= c - 1e-6 && events.indexOf(x) > events.indexOf(e));
      const end = Math.min(c + e.talk, next ? Math.max(c, next.t ?? 0) : Infinity);
      let tt = c, k = 0;
      while (tt < end - 0.05) { const d = k % 2 ? 0.12 : 0.2; seg(tt, Math.min(end, tt + d), k % 2 ? base : open, here(), here()); tt += d; k++; }
      c = Math.max(c, Math.min(tt, end)); continue;
    }
    if (e.turn !== undefined) {
      const d = e.dur ?? 0.35;
      seg(c, c + d, st.frame, here(), here(), e.turn);
      st.yaw += e.turn; c += d; continue;
    }
    if (e.walk) {
      const run = e.gait === 'run', speed = m.speed[run ? 1 : 0];
      let pts = [[st.x, st.z], ...e.walk.map((p) => [p[0], p[1]])];
      const lens = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]));
      const total = lens.reduce((s, x) => s + x, 0);
      if (total < 1e-3) continue;
      const dur = e.dur ?? Math.max(0.4, total / speed), chick = m.kind === 'chicken' || m.kind === 'wolf', step = chick ? (run ? 0.24 : 0.4) / STRIDE.length : run ? 0.12 : 0.2;
      let tt = c, k = 0;
      for (let i = 1; i < pts.length; i++) {
        const segDur = dur * lens[i - 1] / total, yaw = yawOf(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
        const n = Math.max(1, Math.round(segDur / step));
        for (let j = 0; j < n; j++) {
          const a = lerp(pts[i - 1], pts[i], j / n), b2 = lerp(pts[i - 1], pts[i], (j + 1) / n);
          const frame = e.ride ? st.frame : m.kind === 'shell' ? 'shell' : chick ? STRIDE[k++ % STRIDE.length] : k++ % 2 ? 'step2' : 'step1';
          seg(tt, tt + segDur / n, frame, [a[0], st.y, a[1]], [b2[0], st.y, b2[1]], 0, yaw);
          tt += segDur / n;
        }
        st.yaw = yaw;
      }
      st.x = pts[pts.length - 1][0]; st.z = pts[pts.length - 1][1];
      if (e.ride) { c = tt; continue; }
      if (m.kind !== 'shell' && ['step1', 'step2', 'lie', 'sit'].includes(st.frame)) st.frame = restFrame(m);
      if (m.kind !== 'shell' && st.frame !== 'snarl' && st.frame !== 'howl' && st.frame !== 'beg') st.frame = restFrame(m);
      c = tt; continue;
    }
    if (e.move) {
      const d = e.dur ?? 0.4, to = [st.x + e.move[0], st.y, st.z + e.move[1]];
      seg(c, c + d, st.frame, here(), to);
      st.x = to[0]; st.z = to[2]; c += d; continue;
    }
    if (e.lift !== undefined) {
      const d = e.dur ?? 0.5, h = Math.abs(e.lift) > 0 ? e.lift : 1;
      const up = [st.x, st.y + h, st.z];
      seg(c, c + d / 2, st.frame, here(), up); seg(c + d / 2, c + d, st.frame, up, here());
      c += d; continue;
    }
    // a face, the eyes, a snore: a creature of cells has none
  }
  seg(c, Infinity, st.frame, here(), here());
  return out;
}
/** a creature pushes (licks, noses) a hero: it leans half a stud towards it and back */
function nudge(id, st, at, toPlace) {
  const m = MOBS[id];
  const dx = toPlace[0] - st.x, dz = toPlace[1] - st.z, d = Math.hypot(dx, dz) || 1;
  const k = Math.min(0.8, Math.max(0, d - 1.2)) / d, far = [st.x + dx * k, st.y, st.z + dz * k];
  return [{ t: at, move: [far[0] - st.x, far[2] - st.z], dur: 0.25 }, { t: at + 0.3, move: [-(far[0] - st.x), -(far[2] - st.z)], dur: 0.3 }];
}

// ---------------------------------------------------------------- a lens for a creature
// the solid blocks of the world (the library's zone, written by cli-blocky): a creature's lens keeps out of them and sees
// past them (a lens behind the den's rock showed grey stone and a wolf's legs, s26). Columns of [y0, y1) by x, z.
const SOLID = (() => {
  try {
    const d = JSON.parse(fs.readFileSync(path.join(EP, 'lib', 'zones', 'forest.solid.json'), 'utf8'));
    const cols = new Map();
    // (a thin thing, a post or a lantern, takes its whole column: the lens keeps off it all the same)
    for (const [x0, y0, z0, x1, y1, z1] of d.boxes) for (let x = Math.floor(x0); x < Math.ceil(x1); x++) for (let z = Math.floor(z0); z < Math.ceil(z1); z++) {
      const k = x * 4096 + z; let c = cols.get(k); if (!c) cols.set(k, (c = [])); c.push(y0, y1);
    }
    return { cols, b: d.block, o: d.origin };
  } catch { return null; }
})();
function solidAt(p) {
  if (!SOLID) return false;
  const { b, o, cols } = SOLID, y = (p[1] - o[1]) / b;
  const c = cols.get(Math.floor((p[0] - o[0]) / b) * 4096 + Math.floor((p[2] - o[2]) / b));
  if (!c) return false;
  for (let i = 0; i < c.length; i += 2) if (y >= c[i] && y < c[i + 1]) return true;
  return false;
}
/** a lens in the air with half a stud round it, and the way to what it looks at free of blocks (its last tenth aside) */
function lensClear(eye, look) {
  for (const d of [[0, 0, 0], [0.5, 0, 0], [-0.5, 0, 0], [0, 0.5, 0], [0, -0.5, 0], [0, 0, 0.5], [0, 0, -0.5]]) if (solidAt([eye[0] + d[0], eye[1] + d[1], eye[2] + d[2]])) return false;
  const n = Math.ceil(Math.hypot(look[0] - eye[0], look[1] - eye[1], look[2] - eye[2]) / 0.4);
  for (let k = 1; k < n * 0.9; k++) if (solidAt(lerp(eye, look, k / n))) return false;
  return true;
}
/** a creature's body as the lenses go round it: three circles along it, the head, the middle, the tail (one circle of
 *  1.6 studs let the lens look past the middle of Luna's 3.5 studs and into her flank, s11) */
function bodyCircles(st, m) {
  const h = headOf(m), f = fwd(st.yaw), hl = h * 0.45, r = h * 0.35;
  return [-1, 0, 1].map((k) => [st.x + f[0] * hl * k, st.z + f[1] * hl * k, r]);
}
/** nothing big nearer to the lens than the one it looks at stands inside its view (a wolf beside the baby, nearer to
 *  the lens, took half of the frame though the way to the baby's face was free, s11) */
function foreClear(eye, look, fovDeg, circles) {
  const vx = look[0] - eye[0], vz = look[2] - eye[2], dl = Math.hypot(vx, vz) || 1, half = (fovDeg * 16 / 9 / 2) * R;
  return circles.every(([x, z, r]) => {
    const ox = x - eye[0], oz = z - eye[2], d = Math.hypot(ox, oz);
    if (d >= dl - 0.3) return true;
    const ang = Math.acos(Math.max(-1, Math.min(1, (ox * vx + oz * vz) / (d * dl || 1))));
    return ang - Math.atan(r / Math.max(d, 0.1)) > Math.min(half, 50 * R);
  });
}
// a hero's lens computed by this tool (distance from the head, the angle): near a creature (see buildScene)
const HERO_LENS = { est: [21, 50], face: [2.8, 34], close: [3.8, 40], medium: [6, 44], full: [8.5, 46], wide: [13, 50], low: [5.5, 52], side: [6, 44], behind: [6, 46], high: [9, 50], worm: [3.5, 56], top: [8, 56] };
/** no block near the lens across the width of its frame: rays to the frame's sides and middle, 6 studs out, over the
 *  ground (the den's hill came into the frame's side at the end of a pan, the way to the shell free all along, s31) */
function frameClear(eye, look, fovDeg) {
  const dx = look[0] - eye[0], dy = look[1] - eye[1], dz = look[2] - eye[2], L = Math.hypot(dx, dy, dz) || 1;
  const yaw = Math.atan2(dx, dz), pitch = Math.asin(dy / L), half = (fovDeg * 16 / 9 / 2) * R;
  for (const k of [-0.9, -0.5, 0, 0.5, 0.9]) for (const pk of [-0.45, 0, 0.5]) {
    const a = yaw + k * half, p = pitch + pk * (fovDeg / 2) * R;
    for (let d = 0.8; d <= Math.min(Math.max(6, L * 0.6), 10, L - 0.5); d += 0.5) {   // (farther for a wide lens: a roof's eave took a third of the howl's wide shot, s44)
      const q = [eye[0] + Math.sin(a) * Math.cos(p) * d, eye[1] + Math.sin(p) * d, eye[2] + Math.cos(a) * Math.cos(p) * d];
      if (q[1] > 0.5 && solidAt(q)) return false;
    }
  }
  return true;
}
const LENS_OF = { est: [22, 5.5, 50], face: [3.4, 0.85, 34], close: [4.6, 0.85, 40], medium: [7.5, 1.4, 44], full: [10, 2.2, 46], wide: [16, 4.5, 50], low: [6, 0.35, 52], side: [8.5, 1.6, 44], high: [10, 9, 48], behind: [8, 2.2, 46] };
function mobCam(lens, st, m, az = 20, blockers = [], also = null, strict = false) {
  const [dist0, hk, fov] = LENS_OF[lens] ?? LENS_OF.medium;
  const head = headOf(m), face = fwd(st.yaw);
  // a big creature's snout stands far ahead of its middle: the face and close lenses keep their distance by its height
  // (the black wolf's snarl at 3.4 studs filled the frame with its cheek, s15)
  const dist = Math.max(dist0, head * (lens === 'face' ? 1.6 : lens === 'close' ? 1.9 : 0));
  const look = [st.x + face[0] * head * 0.25, st.y + head * (lens === 'low' ? 0.75 : 0.78), st.z + face[1] * head * 0.25];
  const eyeY = lens === 'low' ? st.y + 1.3 : lens === 'high' ? st.y + 9 : st.y + Math.max(2.4, head * hk);
  const base = lens === 'side' ? 80 : lens === 'behind' ? 160 : az;
  // the first side, from the creature's front, whose lens stands clear of the heroes and the things of the place and
  // sees the creature past them (a lens inside the basket, a fern, a hero's back was the first try's fault)
  const tries = [base, -base, base + 25, -(base + 25), base + 50, -(base + 50), base + 80, -(base + 80), 120, -120, 150];
  const clearOf = (eye) => blockers.every((p) => {
    const ex = eye[0] - p[0], ez = eye[2] - p[1];
    if (Math.hypot(ex, ez) < p[2] + 1.2) return false;
    // the line from the lens to the creature must not pass through it
    const vx = look[0] - eye[0], vz = look[2] - eye[2], L = Math.hypot(vx, vz) || 1;
    const k = Math.max(0, Math.min(1, ((p[0] - eye[0]) * vx + (p[1] - eye[2]) * vz) / (L * L)));
    const cx = eye[0] + vx * k - p[0], cz = eye[2] + vz * k - p[1];
    return k > 0.85 || Math.hypot(cx, cz) > p[2] + 0.4;
  });
  let pick = null;
  const at = (side, d = dist) => { const ang = Math.atan2(face[0], face[1]) + side * R; return [look[0] + Math.sin(ang) * d, eyeY, look[2] + Math.cos(ang) * d]; };
  // clear of the heroes and the blocks; then of the blocks only; then nearer (a narrow place); then the first side
  // (a face or close lens only from the front half: from the side a wolf's body filled the frame, s19; else a medium one)
  const near = lens === 'face' || lens === 'close';
  for (const side of tries) { if (near && Math.abs(side) > 60) continue; const eye = at(side); if (clearOf(eye) && foreClear(eye, look, fov, blockers) && lensClear(eye, look) && frameClear(eye, look, fov) && (!also || also(eye))) { pick = eye; break; } }
  if (!pick && near) return mobCam('medium', st, m, az, blockers, also, strict);
  if (!pick && strict) return null;               // (a second angle only as clean as a first: no hero's back before the pup, s11)
  // nothing clean at this size: a wider size, clean, before a lens with a hero's back before it (the pup walked up to
  // the baby and the lens looked at it past the baby's back, s11)
  const WIDER = { close: 'medium', medium: 'full', full: 'wide', low: 'medium', side: 'full', behind: 'full' };
  if (!pick && WIDER[lens]) { const w = mobCam(WIDER[lens], st, m, az, blockers, also, true); if (w) return w; }
  if (!pick) for (const side of tries) { const eye = at(side); if (clearOf(eye) && lensClear(eye, look)) { pick = eye; break; } }
  if (!pick) for (const side of tries) { const eye = at(side); if (lensClear(eye, look)) { pick = eye; break; } }
  if (!pick) for (const k of [0.75, 0.55]) { for (const side of tries) { const eye = at(side, dist * k); if (lensClear(eye, look)) { pick = eye; break; } } if (pick) break; }
  if (!pick) pick = at(base);
  return { eye: pick.map(r3), look: look.map(r3), fov };
}

// ---------------------------------------------------------------- rain: drops falling round a point
function rainDrops(center, t0, dur, seed) {
  let s = seed >>> 0;
  const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  const out = [], fall = 0.32, perCycle = 38;
  for (let t = t0; t < t0 + dur; t += fall) {
    for (let i = 0; i < perCycle; i++) {
      const x = center[0] + (rnd() * 2 - 1) * 9, z = center[2] + (rnd() * 2 - 1) * 9, start = t + rnd() * fall;
      if (start > t0 + dur) continue;
      out.push({ kind: 'raindrop', scale: SCALE.raindrop, a: [x, 9, z], b: [x - 0.6, 0, z], t0: start, t1: start + fall, yaw: 0, spin: 0 });
    }
  }
  return out;
}

// ---------------------------------------------------------------- building
// the music of each scene: the owner's library (series/sounds/music-km, Kevin MacLeod, CC BY 4.0), by the mood the
// README asks for: grief Heartbreaking, chases Run Amok and Hyperfun, the hunters Sneaky Snitch and Scheming Weasel,
// the pack's days Carefree and Fluffing a Duck. One piece a scene, under the sounds; the words have no voices yet.
const MUSIC = {
  s01: 'Heartbreaking', s02: 'Carefree', s03: 'Fluffing a Duck', s04: 'Run Amok', s05: 'Run Amok', s06: 'Heartbreaking',
  s07: 'Sneaky Adventure', s08: 'Heartbreaking', s09: 'Carefree', s10: 'Sneaky Snitch', s11: 'Fluffing a Duck',
  s12: 'Monkeys Spinning Monkeys', s13: 'Hyperfun', s14: 'Quirky Dog', s15: 'Fluffing a Duck', s16: 'Fun in a Bottle',
  s17: 'Quirky Dog', s18: 'Sneaky Adventure', s19: 'Carefree', s19b: 'Heartbreaking', s20: 'Scheming Weasel faster',
  s21: 'Sneaky Snitch', s22: 'Run Amok', s23: 'Hyperfun', s24: 'Heartbreaking', s25: 'Heartbreaking', s26: 'Marty Gots a Plan',
  s27: 'Heartbreaking', s28: 'Sneaky Snitch', s29: 'Sneaky Adventure', s30: 'Scheming Weasel faster', s31: 'Hyperfun',
  s32: 'Carefree', s34: 'Hidden Agenda', s35: 'Heartbreaking', s36: 'Run Amok', s37: 'Pixel Peeker Polka - faster',
  s38: 'Spazzmatica Polka', s39: 'Run Amok', s40: 'Heartbreaking', s41: 'Heartbreaking', s42: 'Carefree', s43: 'Merry Go',
  s44: 'Heartbreaking', s45: 'Fluffing a Duck', s46: 'Monkeys Spinning Monkeys', s47: 'Life of Riley', s48: 'Life of Riley',
};
const musicFile = (id) => { const t = MUSIC[id]; const f = t && path.join(SERIES, 'sounds', 'music-km', `${t}.mp3`); return f && fs.existsSync(f) ? f : null; };
const SHOW_MOB_WORDS = false;
// Dad's room (blocks x -41..-32, z -5..2 of the world: inside x -100..-82.5, z -10..2.5 studs): a lens of a shot in it
// stays inside its walls
const ROOM = { x0: -100 + 0.7, x1: -82.5 - 0.7, z0: -10 + 0.7, z1: 2.5 - 0.7, y0: 1.2, y1: 6.5 };
const inRoom = (p) => p[0] > ROOM.x0 - 0.7 && p[0] < ROOM.x1 + 0.7 && p[1] > ROOM.z0 - 0.7 && p[1] < ROOM.z1 + 0.7;
const STRIP = (text) => text.replace(/\[[^\]]*\]\s*/g, '').replace(/\s+/g, ' ').trim();
// the lenses the fixer changed (series/ep3-wolves/tools/fix.mjs): series/ep3-wolves/fix/<scene>.json, { beat: { az, lens, cut } }
/**
 * An accept mark of the fixer is bound to the beat of the script, never to a shot number of the scene (as the first
 * film's marks are since 26.11.2026, series/tools/stagekit.mjs): a fit to the voice takes cuts a long line by a second
 * angle or takes one away, the numbers of the shots after it move, and a mark by number would sit on the next shot and
 * hide its gap (the lessons audit of 28.11.2026, cause 6: all 234 marks of this film were written by number).
 *   { gap, beat, cut, cuts }   shot `cut` (0-based) of beat `beat` while the beat is cut in `cuts` shots, as it was when
 *                              the mark was made; cut another way: every shot of the beat
 *   { gap: 'kind who@N' }      the older form: shot N of the scene, kept as it is (fix.mjs --rebeat turns it over)
 */
export function acceptShots(a, beatOf) {
  if (a.beat === undefined) { const m = /@(\d+)$/.exec(a.gap); return m ? (Number(m[1]) >= 1 && Number(m[1]) <= beatOf.length ? [Number(m[1])] : []) : null; }
  const shots = beatOf.flatMap((b, k) => (b === a.beat ? [k + 1] : []));
  return shots.length === a.cuts && a.cut < shots.length ? [shots[a.cut]] : shots;
}
/** The fixer accepts gap `kind who` in shot `shot` (1-based) of the scene: written by its beat. True when the mark is new. */
export function markAccept(fixes, beatOf, gap, shot, why) {
  const beat = beatOf[shot - 1];
  if (beat === undefined) return false;
  const list = (fixes._accept ??= []), shots = beatOf.flatMap((b, k) => (b === beat ? [k + 1] : []));
  if (list.some((x) => x.gap.replace(/@\d+$/, '') === gap && (acceptShots(x, beatOf) ?? [shot]).includes(shot))) return false;
  list.push({ gap, beat, cut: shots.indexOf(shot), cuts: shots.length, why });
  return true;
}
export const loadFixes = (id) => { const f = path.join(EP, 'fix', `${id}.json`); return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {}; };
export { solidAt };
export function buildScene(sc, takes = {}, fixes = loadFixes(sc.id)) {
  // its own copy of the scene's spots and things: a build moves them (the basket taken into the carrier's arms, the cart
  // that left), and the fixer builds the same scene round after round (the second round lost the carried baby)
  sc = { ...sc, props: JSON.parse(JSON.stringify(sc.props)), put: JSON.parse(JSON.stringify(sc.put)) };
  const humans = sc.cast.filter((id) => !isMob(id));
  const mobsHere = sc.cast.filter(isMob);
  const needCam = true;
  const castIds = [...humans, ...(needCam ? ['CAM'] : [])];
  const cast = Object.fromEntries(castIds.map((id) => { const c = castOf(id, sc.id); if (!c) throw new Error(`${sc.where}: героя ${id} нет в CAST`); return [id, c]; }));
  const speakers = Object.fromEntries(castIds.map((id) => [id, SPEAKERS[id]]));
  const st = new Stage({
    id: `ep3-${sc.id}`, fps: 30, width: 1920, height: 1080, cast, speakers,
    voice: VOICE_MODEL, take: (k) => takes[k] ?? null, sound,
    // (a hero asleep in bed has no gestures of its own: it rose to point and explain in its sleep, s48)
    life: true, steps: { look: 'reference' }, gestures: Object.fromEntries(castIds.filter((id) => sc.put[id]?.pose !== 'sleep_back').map((id) => [id, STYLE[id] ?? 'plain'])),
    // (04.12.2026, the coordinator's word for the Blender pass, as videos 6, 8, 9, 10: the lens stands, no sway; it was
    // motion 1.5, swing 9 for the standard's change of the frame)
    rules: true, motion: 1, swing: 0, breath: 0.42, lineAt: 0.18, split: 1.7, listen: LISTEN,
    // 04.12.2026 (engine ac9f510a, d5577703): a pose of an action, of the arms too, goes back by itself after 2.5 s;
    // the film's pose library tells which
    poseBack: 2.5, lib: path.join(EP, 'lib'),
  });
  const standing = {};
  for (const id of humans) {
    // (a hero without a put comes in later by a `set ... at=`)
    if (sc.put[id] && sc.put[id] !== 'off') standing[id] = sc.put[id];
  }
  // the camera's stand-in: far under the ground, never seen; it holds the lens of a shot that has only creatures
  standing.CAM = { place: [0, 0, 0, -60], pose: 'stand_neutral', face: 'calm' };
  const mob = {};
  for (const id of mobsHere) {
    const p = sc.put[id];
    if (!p || p === 'off') { mob[id] = { x: 0, z: 0, y: 0, yaw: 0, frame: restFrame(MOBS[id]), visible: false }; continue; }
    mob[id] = { x: p.place[0], z: p.place[1], yaw: p.place[2] ?? 0, y: p.place[3] ?? 0, frame: validFrame(MOBS[id], p.pose ?? 'stand'), visible: true };
  }
  // a baby carried in a basket (s03, s04: the script puts it on Dad's own spot, three studs up): it sits in the basket
  // in front of the carrier's chest and goes where the carrier goes, until the script sets it somewhere else
  const carry = {};
  for (const [id, p] of Object.entries(standing)) {
    if ((p.place[3] ?? 0) < 1) continue;
    const carrier = Object.entries(standing).find(([k, q]) => k !== id && q.pose === 'carry_front' && Math.hypot(q.place[0] - p.place[0], q.place[1] - p.place[1]) < 1);
    if (!carrier) continue;
    const basket = sc.props.findIndex((q) => q.kind === 'basket' && Math.hypot(q.at[0] - p.place[0], q.at[2] - p.place[1]) < 1);
    carry[id] = { by: carrier[0], basket: basket >= 0 ? sc.props.splice(basket, 1)[0] : null, h: 1.5 };   // (at the waist: at 2.2 the baby's back hid Dad's face, s03)
    const f = fwd(carrier[1].place[2] ?? 0);
    // (1.7 studs before the chest: nearer, the basket went into Dad's body)
    p.place = [r3(carrier[1].place[0] + f[0] * 1.7), r3(carrier[1].place[1] + f[1] * 1.7), carrier[1].place[2] ?? 0, carry[id].h];
  }
  st.scene([0, 0, 0, 0], standing, sc.light, { ...(sc.ground ? { ground: sc.ground } : {}) });
  st.step('1');
  const humanAt = Object.fromEntries(Object.entries(standing).map(([k, v]) => [k, v.place]));
  const poseOf = Object.fromEntries(Object.entries(standing).map(([k, v]) => [k, v.pose]));
  const onStage = new Set(Object.keys(standing).filter((k) => k !== 'CAM'));   // (who is there to look at or to look)
  const beatOf = [], segsOf = [], mobLinesOf = [], notes = [], scenePropsOf = [], panEndOf = [];
  for (const [i, b0] of sc.beats.entries()) {
    const fix = fixes[i] ?? {};
    // (a fix merges hero by hero: its acts and set leave the other heroes of the beat as the script has them, 04.12.2026)
    const { where, missing, _try, ...beat0 } = withFix(b0, fix, (t) => console.warn(`${sc.id} такт ${i}: ${t}`));
    // (no push and no punch of the lens by default, the owner on the Takuto reference 03.12.2026: the lens stands and the
    // shot cuts; the shake of a blow stays. MAIZEN_WHIP=1 brings them back, as the stages of videos 6, 8, 9, 10)
    if (process.env.MAIZEN_WHIP !== '1' && beat0.cam) { const { push, punch, punch_t, ...cam } = beat0.cam; beat0.cam = cam; }
    const beat = JSON.parse(JSON.stringify(beat0));
    // two riders the script sets on one spot, the second higher (Dad on the wolf, Mikey 2.5 studs over him: Mikey sat on
    // Dad's face, s36): the second sits behind the first on the same seat, and goes his ways with the same offset
    for (const [a1, s1] of Object.entries(beat.set ?? {})) for (const [a2, s2] of Object.entries(beat.set ?? {})) {
      if (a1 === a2 || !s1?.place || !s2?.place) continue;
      const [x1, z1, y1 = 0, h1 = 0] = s1.place, [x2, z2, , h2 = 0] = s2.place;
      if (Math.hypot(x1 - x2, z1 - z2) > 0.3 || h1 < 0.4 || h2 < h1 + 1) continue;
      const f = fwd(y1), dx = -f[0] * 1.3, dz = -f[1] * 1.3;
      s2.place = [r3(x1 + dx), r3(z1 + dz), y1, h1]; s2.pose = 'sit_ground';
      for (const x of beat.acts?.[a2] ?? []) if (x.walk) x.walk = x.walk.map((q) => [r3(q[0] + dx), r3(q[1] + dz)]);
    }
    // the first beat of a scene shows the place: a wide shot, 2 s at least, one angle (the standard's establishing: 40
    // scenes opened on a near lens)
    if (i === 0) { beat.lens = isMob(beat.on) ? 'est' : 'wide'; beat.cut = false; delete beat.az; if (beat.dur !== undefined && beat.dur < 2) beat.dur = 2; beat._est = true; }
    // (the fixer's side of the opening shot: `est_az`, read only here; its `az` is not, the opening keeps the stager's
    // own side as before. A wolf stood between the lens and the baby in the den's opening, 39% of the frame, s09, s11)
    if (i === 0 && fix.est_az !== undefined) beat.az = fix.est_az;
    delete beat.est_az;
    // a hero the beat itself takes off (BMK hides in his shell): the shot is on the first of its cast still there
    if (beat.set && beat.set[beat.on] === null) {
      const next = (beat.cast ?? []).find((x) => x !== beat.on && beat.set[x] !== null);
      if (next) beat.on = next;
    }
    // Mikey under his bush has no face to come near: his close lenses saw a wall of leaves (s29). The engine's "full" is
    // its medium rig on a baby, and its second angle comes nearer still: a wide shot, one angle
    if (beat.on === 'BMKB') { beat.lens = 'wide'; beat.cut = false; }
    // a thing in the right hand of a hero whose right hand goes to the chest or up in the beat (Dad's bag of cookies
    // rose to his face, s17): it goes in the left hand
    for (const [who, v] of Object.entries(beat.set ?? {})) {
      const held = v?.props?.[0];
      if (!held || held.hand !== 'Right') continue;
      const poses = (beat.acts?.[who] ?? []).map((x) => x.pose).filter(Boolean);
      if (poses.some((q) => /hand_on_chest|point_up|cheer_arms_up|hands_up_small|eat_bite/.test(q))) held.hand = 'Left';
    }
    // the humans' stands as the beat sets them (for the creatures' touches and looks)
    for (const [k, v] of Object.entries(beat.set ?? {})) if (!isMob(k) && v?.place) humanAt[k] = v.place;
    for (const [k, v] of Object.entries(beat.set ?? {})) if (!isMob(k) && v?.pose) poseOf[k] = poseAfter(poseOf[k], v.pose);
    for (const [k, v] of Object.entries(beat.set ?? {})) { if (isMob(k)) continue; if (v === null) onStage.delete(k); else if (v?.place) onStage.add(k); }
    // the creatures: their sets, their acts, their lines
    const segs = [], lines = [];
    for (const [k, v] of Object.entries(beat.set ?? {})) {
      if (!isMob(k)) continue;
      const s = mob[k];
      if (v === null) s.visible = false;
      else {
        if (v.place) { s.x = v.place[0]; s.z = v.place[1]; if (v.place[2] !== undefined) s.yaw = v.place[2]; s.y = v.place[3] ?? 0; s.visible = true; }
        if (v.pose) s.frame = validFrame(MOBS[k], v.pose);
        if (v.props) s.hold = v.props[0]?.kind ?? null;
      }
      delete beat.set[k];
    }
    if (beat.set && !Object.keys(beat.set).length) delete beat.set;
    const say = [...(beat.say ? [beat.say] : []), ...(beat.more ?? [])];
    const humanSay = say.filter((x) => !isMob(x.who));
    for (const x of say.filter((x) => isMob(x.who))) lines.push({ who: x.who, t: x.t ?? 0.2, text: x.text });
    delete beat.say; delete beat.more;
    // the wolves' sounds by the wolf that makes them: the nearest of its lines, or the shot's creature
    for (const w of beat.wsnd ?? []) {
      const near = [...lines].sort((p, q) => Math.abs(p.t - w.t) - Math.abs(q.t - w.t))[0];
      const who = near && Math.abs(near.t - w.t) < 0.9 ? near.who : isMob(beat.on) ? beat.on : mobsHere.find((k) => MOBS[k].kind === 'wolf') ?? 'LUNA';
      const f = wolfSound(w.name, who);
      if (f) (beat.snd ??= []).push([w.t, f, w.gain]);
      if (near && near.who === who) near.voiced = true;
    }
    delete beat.wsnd;
    // a line of a creature with no sound of its own near it: the sound its words say (Grrr a growl, Woof a bark)
    for (const l of lines) {
      if (l.voiced) continue;
      const f = soundOfWords(l.who, l.text);
      // (not when the script's own snd of that creature is near: the chicken's «Bawk?» sounded twice, at -6 and -5,
      // when the game's sounds came to this PC, s13 07.12.2026)
      const dir = f && path.dirname(String(f)).split(String.fromCharCode(92)).join('/');
      if (f && (beat.snd ?? []).some(([t, g]) => Math.abs(t - l.t) < 0.9 && path.dirname(String(g)).split(String.fromCharCode(92)).join('/') === dir)) continue;
      if (f) (beat.snd ??= []).push([l.t, f, -5]);
    }
    // its jaw drops while it sounds
    for (const l of lines) if (MOBS[l.who]?.kind === 'wolf') ((beat.acts ??= {})[l.who] ??= []).push({ t: l.t, talk: Math.min(1.4, 0.45 + 0.05 * l.text.length) });
    if (humanSay.length) { beat.say = humanSay[0]; if (humanSay.length > 1) beat.more = humanSay.slice(1); }
    // a bite has the game's eating effect with it (the standard: an act «eat» without its effect, s17)
    for (const [k, acts] of Object.entries(beat.acts ?? {})) for (const x of acts) if (x.pose === 'eat_bite' && !(beat.fx ?? []).some((f) => f.type === 'eat' && f.on === k)) (beat.fx ??= []).push({ type: 'eat', on: k, t: (x.t ?? 0) + 0.2 });
    // the first line of a beat starts with its shot (the standard: no later than 0.2 s after the cut; the script's
    // @0.3 put 55 lines late). A longer wait the script names is its own (a line after a deed) and stays
    if (beat.say && beat.say.t !== undefined && beat.say.t > 0.18 && beat.say.t <= 0.6) beat.say.t = 0.18;
    // the listeners turn to the one who speaks (the standard's gaze: a listener near the speaker within 60 degrees; 35
    // shots had one looking away), not those who walk, ride, are carried or sleep in the beat, and not when the script
    // names its own look
    if (beat.say && !beat.gaze && !isMob(beat.say.who) && onStage.has(beat.say.who)) {
      const busy = (k) => (beat.acts?.[k] ?? []).some((x) => x.walk || x.move) || carry[k] || ((beat.set?.[k]?.place ?? humanAt[k])?.[3] ?? 0) > 0.4 || /sleep/.test(beat.set?.[k]?.pose ?? poseOf[k] ?? '');
      const sp = humanAt[beat.say.who];
      const who = humans.filter((k) => k !== beat.say.who && onStage.has(k) && humanAt[k] && sp && (!beat.cast || beat.cast.includes(k) || beat.on === k) && Math.hypot(humanAt[k][0] - sp[0], humanAt[k][1] - sp[1]) < 12 && !busy(k));
      if (who.length && !busy(beat.say.who)) beat.gaze = { on: beat.say.who, who };
    }
    // the lines' words without the tags of the voices; a line of a creature makes the shot long enough to read
    for (const x of humanSay) { x.tts = x.text; x.text = STRIP(x.text); }
    if (!humanSay.length && lines.length && beat.dur === undefined) beat.dur = Math.max(1.4, Math.max(...lines.map((l) => l.t + 0.9 + 0.04 * l.text.length)));
    // the creatures in the shot
    const listed = beat.cast ? new Set([beat.on, ...beat.cast]) : null;
    const present = mobsHere.filter((k) => mob[k].visible && (!listed || listed.has(k)));
    // touches with creatures: a nudge of the creature, nothing for the stager
    const touches = [];
    for (const tt of beat.touch ?? []) {
      if (isMob(tt.who) && humanAt[tt.to]) (beat.acts ??= {})[tt.who] = [...(beat.acts?.[tt.who] ?? []), ...nudge(tt.who, mob[tt.who], tt.at ?? 0.5, humanAt[tt.to])];
      else if (isMob(tt.who) || isMob(tt.to)) continue;
      else touches.push(tt);
    }
    if (beat.touch) { if (touches.length) beat.touch = touches; else delete beat.touch; }
    // looks at a creature: at its head
    if (beat.gaze?.on && isMob(beat.gaze.on)) { const s = mob[beat.gaze.on]; beat.gaze = { at: [s.x, s.y + headOf(MOBS[beat.gaze.on]), s.z] }; }
    // the lens of a creature's beat (before it moves)
    let host = null;
    const lensIn = beat.lens, azIn = beat.az;
    if (isMob(beat.on)) {
      const s = mob[beat.on], m = MOBS[beat.on];
      // what stands round it: the heroes (a radius of 1) and the things of the place (their size)
      const blockers = [];
      for (const [k2, p] of Object.entries(humanAt)) if (k2 !== 'CAM' && p) blockers.push([p[0], p[1], 0.9]);
      for (const k2 of mobsHere) if (k2 !== beat.on && mob[k2].visible) blockers.push(...bodyCircles(mob[k2], MOBS[k2]));
      for (const pr of [...sc.props, ...(beat.props ?? [])]) { const r = SCALE[pr.kind] !== undefined ? 1.6 : 0.4; blockers.push([pr.at[0], pr.at[2], r]); if (pr.to) blockers.push([pr.to[0], pr.to[2], r]); }
      // (the lens keeps its distance from the whole of a short way too: the black wolf walked up to it and filled the frame, s19)
      const way0 = []; for (const x of beat.acts?.[beat.on] ?? []) if (x.walk) for (const q of x.walk) way0.push(q);
      const keep = way0.length ? (eye) => way0.every((q) => Math.hypot(eye[0] - q[0], eye[2] - q[1]) > Math.max(3, (LENS_OF[beat.lens] ?? LENS_OF.medium)[0] * 0.6)) : null;
      let c = mobCam(beat.lens, s, m, beat.az ?? 20, blockers, keep);
      // a creature that goes far in its beat (the shell rolls 29 studs, s31): the lens stands beside the middle of its way
      // and turns after it (the core's pan: the aim goes along the frame's right by pan times the distance)
      const way = [[s.x, s.z]];
      for (const x of beat.acts?.[beat.on] ?? []) if (x.walk) for (const q of x.walk) way.push([q[0], q[1]]);
      const S = way[0], E = way[way.length - 1], L = Math.hypot(E[0] - S[0], E[1] - S[1]);
      if (L > 5) {
        const mid = { ...s, x: (S[0] + E[0]) / 2, z: (S[1] + E[1]) / 2, yaw: yawOf(E[0] - S[0], E[1] - S[1]) - 90 };
        const hy = s.y + headOf(m) * 0.6;
        const ends = (eye) => [S, E].every((q) => lensClear(eye, [q[0], hy, q[1]]) && frameClear(eye, [q[0], hy, q[1]], 50));
        // (far enough for the way to turn slowly: a medium lens 7.6 studs from a 32-stud run swung through 140 degrees, s36)
        const panLens = L > 15 ? 'wide' : L > 8 ? 'full' : beat.lens === 'face' || beat.lens === 'close' ? 'medium' : beat.lens;
        c = mobCam(panLens, mid, m, beat.az ?? 0, blockers, ends);
        const bx = c.eye[0] - c.look[0], by = c.eye[1] - c.look[1], bz = c.eye[2] - c.look[2], dist = Math.hypot(bx, by, bz), h = Math.hypot(bx, bz) || 1;
        const pan = ((E[0] - S[0]) * (-bz / h) + (E[1] - S[1]) * (bx / h)) / dist;
        beat.cam = { ...(beat.cam ?? {}), pan: r3(pan), push: 0, orbit: 0, ease: 'linear' };
        const ws = (beat.acts?.[beat.on] ?? []).filter((x) => x.walk);
        panEndOf[i] = Math.max(...ws.map((x) => (x.t ?? 0) + (x.dur ?? L / m.speed[x.gait === 'run' ? 1 : 0])));
      }
      const others = (beat.cast ?? humans).filter((x) => !isMob(x) && x !== 'CAM' && standing[x] !== undefined);
      host = beat.cast ? (others[0] ?? 'CAM') : 'CAM';
      beat.lens = 'point'; beat.eye = c.eye; beat.look = c.look; beat.fov = c.fov; beat.on = host; beat.cut = false; delete beat.az; delete beat.move; delete beat.amount;
      // its second and third angles: another size from another side, clear as the first (not for a pan: it follows the
      // way in one shot). With no words of a hero the cuts stand at even shares of the beat
      if (!beat.cam?.pan && fix.cut !== false && !beat._est) {
        const NEXTL = { wide: 'full', full: 'medium', medium: 'close', close: 'medium', face: 'close', low: 'medium', side: 'medium', behind: 'medium', high: 'full' };
        const l0 = Object.keys(LENS_OF).includes(lensIn) ? lensIn : 'medium', alts = [];
        for (const [ln, dz] of [[NEXTL[l0] ?? 'medium', 70], [l0, -70]]) {
          const a = mobCam(ln, s, m, (azIn ?? 20) + dz, blockers, keep, true);
          if (a && [c, ...alts].every((o) => Math.hypot(a.eye[0] - o.eye[0], a.eye[2] - o.eye[2]) > 2.5)) alts.push(a);
        }
        const spoken = humanSay.length > 0, D = beat.dur;
        if (alts.length && (spoken || D >= 1.8)) {
          const n = spoken ? alts.length : Math.min(alts.length, Math.floor(D / 0.9) - 1);
          beat.cut = alts.slice(0, Math.max(0, n)).map((a, k) => ({ lens: 'point', eye: a.eye, look: a.look, fov: a.fov, ...(spoken ? {} : { at: r3((D * (k + 1)) / (n + 1)) }) }));
          if (!beat.cut.length) beat.cut = false;
        }
      }
      if (beat.cast) beat.cast = beat.cast.filter((x) => !isMob(x) && x !== host);
    } else if (beat.cast) beat.cast = beat.cast.filter((x) => !isMob(x));
    if (beat.cast && beat.on === 'CAM') beat.cast = beat.cast.filter((x) => x !== 'CAM');
    // a hero with a creature close by (the baby among the wolves in the den, s11): the stager's lens knows nothing of the
    // creatures and stood with a wolf's flank over half the frame. Its lens is found here: clear of the creatures, the
    // other heroes, the things of the place and the blocks, from the beat's side first (the fixer's, the script's)
    // (not for a hero who goes away in the beat: the engine's lens follows him, this one stayed on the spot he left and
    // its second angle showed an empty path, s23)
    const goes = (beat.acts?.[beat.on] ?? []).some((x) => x.walk && x.walk.some((q) => humanAt[beat.on] && Math.hypot(q[0] - humanAt[beat.on][0], q[1] - humanAt[beat.on][1]) > 2));
    let hp = !isMob(beat.on) && beat.on !== 'CAM' && beat.lens !== 'point' && !goes ? humanAt[beat.on] : null;
    // (the opening wide shot of a hero who walks: from the middle of his way, far enough to hold all of it)
    let estFar = 0;
    if (!hp && goes && beat._est && humanAt[beat.on]) {
      const h0 = humanAt[beat.on], way = [[h0[0], h0[1]]];
      for (const x of beat.acts[beat.on]) if (x.walk) for (const q of x.walk) way.push(q);
      const E = way[way.length - 1]; estFar = Math.hypot(E[0] - h0[0], E[1] - h0[1]);
      hp = [(h0[0] + E[0]) / 2, (h0[1] + E[1]) / 2, h0[2], h0[3]];
    }
    const nearMobs = hp ? present.filter((k) => Math.hypot(mob[k].x - hp[0], mob[k].z - hp[1]) < 5.5) : [];
    // (and Mikey's bush: the engine's checks do not count its leaves as a body, and it stood before the hunter, s29)
    const bush = beat.on !== 'BMKB' && humanAt.BMKB && (!beat.cast || beat.cast.includes('BMKB')) && hp && Math.hypot(humanAt.BMKB[0] - hp[0], humanAt.BMKB[1] - hp[1]) < 6;
    // (and the scene's first, wide shot: from 21 studs, clear of the posts and bodies near the lens: a post of the stall
    // stood in a quarter of s41's opening)
    const inRoomNow = hp && inRoom([hp[0], hp[1]]);
    if (hp && (nearMobs.length || bush || beat._est) && !inRoomNow) {
      const k2 = cast[beat.on]?.scale ?? 1, h0 = hp[3] ?? 0;
      const poses = [poseOf[beat.on], ...(beat.acts?.[beat.on] ?? []).filter((x) => x.pose).map((x) => x.pose)];
      const lens = beat._est ? 'est' : beat.lens ?? 'medium', [d0, fov] = HERO_LENS[lens] ?? HERO_LENS.medium;
      const headY = h0 + (poses.every((q) => /sit|sleep|lie/.test(q ?? '')) ? 2.6 : 4.6) * k2;
      const look = [hp[0], headY - (lens === 'wide' || lens === 'full' || lens === 'est' ? 1.4 * k2 : lens === 'medium' ? 0.6 * k2 : 0.15), hp[1]];
      const face = fwd(hp[2] ?? 0), dist = lens === 'est' ? Math.max(d0, estFar * 1.2) : d0 * Math.max(0.7, k2);
      const eyeY = lens === 'low' ? Math.max(0.9, look[1] - 1.2) : lens === 'high' ? look[1] + 6 : lens === 'est' ? look[1] + 4.5 : look[1] + 0.35;
      const blk = [];
      for (const k of present) blk.push(...bodyCircles(mob[k], MOBS[k]));
      for (const [k, p] of Object.entries(humanAt)) if (k !== beat.on && k !== 'CAM' && p && (!beat.cast || beat.cast.includes(k))) blk.push([p[0], p[1], k === 'BMKB' ? 1.6 : 1.2 * (cast[k]?.scale ?? 1)]);
      // (the things of the place, and the game's items on the ground: a cake as big as the baby filled a low lens, s19)
      // (not the thing the hero is in: his basket, his bath, his cage)
      for (const pr of [...sc.props, ...(beat.props ?? [])]) if (!/^bridge|^raindrop|^train/.test(pr.kind) && Math.hypot(pr.at[0] - hp[0], pr.at[2] - hp[1]) > 2.2) blk.push([pr.at[0], pr.at[2], SCALE[pr.kind] !== undefined ? 1.6 : 1.3 * (pr.scale ?? 1)]);
      const clear = (eye) => blk.every((o) => {
        if (Math.hypot(eye[0] - o[0], eye[2] - o[1]) < o[2] + 0.6) return false;
        const vx = look[0] - eye[0], vz = look[2] - eye[2], L2 = vx * vx + vz * vz || 1;
        const t = Math.max(0, Math.min(1, ((o[0] - eye[0]) * vx + (o[1] - eye[2]) * vz) / L2));
        return t > 0.92 || Math.hypot(eye[0] + vx * t - o[0], eye[2] + vz * t - o[1]) > o[2];
      });
      const base = beat.az ?? (lens === 'side' ? 80 : lens === 'behind' ? 160 : 25);
      // every clear place, the first the lens of the beat, two others its second and third angles (a single angle on each
      // of these beats left the film at 23 cuts a minute)
      const cands = [];
      for (const kd of [1, 0.8, 1.25, 0.65, 1.6, 2.1]) {   // (farther when nothing near is free: Luna and the baby in one hug, s44)
        for (const side of [base, -base, base + 25, -(base + 25), base + 50, -(base + 50), 90, -90, base - 25, 0]) {
          const ang = Math.atan2(face[0], face[1]) + side * R, d = dist * kd;
          const eye = [look[0] + Math.sin(ang) * d, eyeY, look[2] + Math.cos(ang) * d];
          if (clear(eye) && foreClear(eye, look, fov, blk) && lensClear(eye, look) && frameClear(eye, look, fov)) cands.push({ eye, d, side, kd });
        }
        if (cands.length >= 6) break;
      }
      const pick = cands[0];
      if (pick) {
        const fovOf = (d) => r3(Math.min(70, 2 * Math.atan(Math.tan((fov * R) / 2) * dist / d) / R));
        beat.lens = 'point'; beat.eye = pick.eye.map(r3); beat.look = look.map(r3); beat.fov = fovOf(pick.d); delete beat.az; beat._near = true;
        // (another angle reads as a cut only when it is another side or another side and size: a near one was a jump,
        // and the engine's count of cuts by the picture passed it by)
        const away = (c, o) => Math.abs(c.side - o.side) >= 55 || (Math.abs(c.side - o.side) >= 30 && Math.abs(c.kd - o.kd) >= 0.4);
        const alt1 = cands.find((c) => away(c, pick)), alt2 = alt1 && cands.find((c) => away(c, pick) && away(c, alt1));
        const cuts = [alt1, alt2].filter(Boolean).map((c) => ({ lens: 'point', eye: c.eye.map(r3), look: look.map(r3), fov: fovOf(c.d) }));
        beat.cut = fix.cut !== false && cuts.length && !beat._est ? cuts : false;
      }
    }
    // effects on a creature: at its head
    for (const f of beat.fx ?? []) {
      if (isMob(f.on)) { const s = mob[f.on]; f.at = [r3(s.x), r3(s.y + headOf(MOBS[f.on]) * 0.9), r3(s.z)]; f.on = beat.on; }
    }
    // rain: drops round the hero of the effect
    const fx = [];
    for (const f of beat.fx ?? []) {
      if (f.type !== 'rain') { fx.push(f); continue; }
      const who = f.on, p = humanAt[who] ?? (mob[who] ? [mob[who].x, mob[who].z] : [0, 0]);
      segs.push(...rainDrops([p[0], 0, p[1]], f.t ?? 0, f.dur ?? 2.2, i * 7919 + 13));
    }
    if (beat.fx) beat.fx = fx;
    // a creature carried by a thing the beat moves (the wolves in the cage cart, s24): its walk is a ride
    for (const k of mobsHere) for (const x of beat.acts?.[k] ?? []) {
      if (!x.walk) continue;
      const s = mob[k], end = x.walk[x.walk.length - 1];
      const by = s.y > 0.4 && (beat.props ?? []).find((q) => q.to && Math.hypot(q.at[0] - s.x, q.at[2] - s.z) < 3.5 && Math.hypot(q.to[0] - end[0], q.to[2] - end[1]) < 3.5);
      if (by) { x.ride = true; by.ease = 'linear'; }       // (the same even speed, or the wolf slips through the bars)
    }
    // the creatures' acts become their props' ways
    for (const k of present) {
      const acts = beat.acts?.[k] ?? [];
      const s = mob[k];
      const pieces = mobSegments(k, s, acts);
      segs.push(...pieces);
      if (s.hold) for (const p of pieces) {
        const f = fwd(p.yaw), h = headOf(MOBS[k]);
        segs.push({ ...p, kind: s.hold, scale: 0.32, a: [p.a[0] + f[0] * h * 0.5, p.a[1] + h * 0.55, p.a[2] + f[1] * h * 0.5], b: [p.b[0] + f[0] * h * 0.5, p.b[1] + h * 0.55, p.b[2] + f[1] * h * 0.5], spin: 0 });
      }
    }
    // a creature out of the shot still does what the beat says (its place moves on unseen)
    for (const k of mobsHere) if (!present.includes(k) && beat.acts?.[k]) mobSegments(k, mob[k], beat.acts[k]);
    for (const k of mobsHere) if (beat.acts?.[k]) delete beat.acts[k];
    // a mob that is not in the shot still moves on with its acts (nobody sees it)
    // the humans who ride (sit high on a cart, a train, a wolf): their walk is a ride, not steps
    for (const [who, acts] of Object.entries(beat.acts ?? {})) {
      let p = beat.set?.[who]?.place ?? humanAt[who];
      const high = p && (p[3] ?? 0) > 0.4;
      if (!high) continue;
      // the rider starts where the thing that carries him starts (the script cuts the cart back to the switch, 100,15,
      // while Dad had ridden on to 70,15, and he slid across the yard beside it, s36)
      const w0 = acts.find((x) => x.walk), end0 = w0?.walk[w0.walk.length - 1];
      const by = end0 && (beat.props ?? []).find((q) => q.to && Math.hypot(q.to[0] - end0[0], q.to[2] - end0[1]) < 2.5);
      if (by) {
        const st0 = [r3(by.at[0] + end0[0] - by.to[0]), r3(by.at[2] + end0[1] - by.to[2])];
        if (Math.hypot(st0[0] - p[0], st0[1] - p[1]) > 2) { p = [st0[0], st0[1], p[2], p[3]]; (beat.set ??= {})[who] = { ...(beat.set[who] ?? {}), place: p }; }
      }
      beat.acts[who] = acts.flatMap((x) => {
        if (!x.walk) return [x];
        let from = [p[0], p[1]], out = [], total = 0;
        const pts = x.walk;
        for (const q of pts) total += Math.hypot(q[0] - from[0], q[1] - from[1]), from = q;
        const dur = x.dur ?? Math.max(0.5, total / (x.gait === 'run' ? 9 : 4.5));
        from = [p[0], p[1]];
        let t = x.t ?? 0;
        for (const q of pts) { const d = Math.hypot(q[0] - from[0], q[1] - from[1]); const dd = total ? dur * d / total : dur; out.push({ t, move: [q[0] - from[0], q[1] - from[1]], dur: Math.max(0.05, dd), ease: 'linear' }); t += dd; from = q; }   // (even, as the wolf under him runs)
        humanAt[who] = [from[0], from[1], p[2], p[3]];
        return out;
      });
      // the hero of the shot rides far (Dad and Mikey in the minecart, 34 studs, s36): the engine's lens stays where the
      // ride began and the cart left the frame; the lens stands beside the middle of the way and turns after it
      const S = [p[0], p[1]], E = humanAt[who];
      const L = Math.hypot(E[0] - S[0], E[1] - S[1]);
      if (who === beat.on && L > 8 && (beat.lens !== 'point' || beat._near)) {
        const M = [(S[0] + E[0]) / 2, (S[1] + E[1]) / 2], dir = [(E[0] - S[0]) / L, (E[1] - S[1]) / L];
        const hy = (p[3] ?? 0) + 3.4 * (cast[who]?.scale ?? 1);
        let pick = null;
        for (const sgn of [1, -1]) for (const kd of [1, 0.75, 1.3]) {
          const d = Math.max(9, L * 0.55) * kd, eye = [M[0] - dir[1] * d * sgn, hy + 2.5, M[1] + dir[0] * d * sgn], look = [M[0], hy, M[1]];
          if (!pick && lensClear(eye, look) && frameClear(eye, look, 50) && [S, E].every((q) => lensClear(eye, [q[0], hy, q[1]]))) pick = { eye, look };
        }
        if (pick) {
          const bx = pick.eye[0] - pick.look[0], by = pick.eye[1] - pick.look[1], bz = pick.eye[2] - pick.look[2], dist = Math.hypot(bx, by, bz), h = Math.hypot(bx, bz) || 1;
          const pan = ((E[0] - S[0]) * (-bz / h) + (E[1] - S[1]) * (bx / h)) / dist;
          beat.lens = 'point'; beat.eye = pick.eye.map(r3); beat.look = pick.look.map(r3); beat.fov = 50; beat.cut = false; delete beat.az;
          beat.cam = { ...(beat.cam ?? {}), pan: r3(pan), push: 0, orbit: 0, ease: 'linear' };
          panEndOf[i] = Math.max(...beat.acts[who].filter((x) => x.move).map((x) => (x.t ?? 0) + (x.dur ?? 0.4)));
        }
      }
    }
    for (const [rid, c] of Object.entries(carry)) {
      if (beat.set?.[rid]?.place || beat.set?.[rid] === null) { delete carry[rid]; continue; }   // the script takes the baby elsewhere
      const cp = humanAt[c.by], rp = humanAt[rid];
      if (!cp || !rp) continue;
      const walks = (beat.acts?.[c.by] ?? []).filter((x) => x.walk);
      let at = [rp[0], c.h + 0.0, rp[1]], t0 = 0;
      const pieces = [];
      for (const w of walks) {
        let from = [cp[0], cp[1]], total = 0;
        for (const q of w.walk) { total += Math.hypot(q[0] - from[0], q[1] - from[1]); from = q; }
        // (the engine's own gait: 8 studs a second at a walk, 15 at a run; a slower walk slid the feet)
        const dur = w.dur ?? Math.max(0.6, total / (w.gait === 'run' ? 15 : 8));
        w.dur = r3(dur);
        const end = w.walk[w.walk.length - 1], dx = end[0] - cp[0], dz = end[1] - cp[1];
        (beat.acts[rid] ??= []).push({ t: w.t ?? 0, move: [r3(dx), r3(dz)], dur: r3(dur), ease: 'linear' });
        pieces.push({ t: w.t ?? 0, dur, to: [at[0] + dx, at[1], at[2] + dz] });
        humanAt[c.by] = [end[0], end[1], cp[2], cp[3]]; humanAt[rid] = [rp[0] + dx, rp[1] + dz, rp[2], rp[3]];
      }
      if (c.basket) {
        const bk = { ...c.basket, at: [r3(at[0]), r3(at[1] - 0.2), r3(at[2])] };
        if (pieces.length) Object.assign(bk, { to: pieces[0].to.map((v, k) => r3(k === 1 ? v - 0.2 : v)), tm: r3(pieces[0].t), dur: r3(pieces[0].dur), ease: 'linear' });
        (beat.props ??= []).push(bk);
      }
    }
    // the baby on the water (the river, the reeds' bay) or in a basket a wolf drags: he does not walk, he floats sitting in
    // his basket; the script names his way as a walk and gives no basket in s05 (it ran on the water)
    for (const baby of ['BJJ', 'BJJ0', 'BJJW']) {
      if (!humanAt[baby] || carry[baby]) continue;
      const onWater = (x, z) => (x > -1 && x < 13 && z < 86) || (x > 11 && x < 31 && z > 94 && z < 113);
      const p0 = humanAt[baby];
      const own = beat.acts?.[baby] ?? [];
      const basketProps = (beat.props ?? []).filter((q) => q.kind === 'basket');
      let pos = [p0[0], p0[1]], floated = false;
      beat.acts && (beat.acts[baby] = own.flatMap((x) => {
        if (!x.walk) return [x];
        const end = x.walk[x.walk.length - 1];
        const dragged = basketProps.some((q) => q.to && Math.hypot(q.to[0] - end[0], q.to[2] - end[1]) < 2.5);
        if (!dragged && !(onWater(pos[0], pos[1]) && onWater(end[0], end[1]))) { pos = end; return [x]; }
        let total = 0, from = pos;
        for (const q of x.walk) { total += Math.hypot(q[0] - from[0], q[1] - from[1]); from = q; }
        const dur = x.dur ?? Math.max(0.6, total / 3.2), out = [];
        let t = x.t ?? 0; from = pos;
        for (const q of x.walk) { const d = Math.hypot(q[0] - from[0], q[1] - from[1]), dd = total ? dur * d / total : dur; out.push({ t: r3(t), move: [r3(q[0] - from[0]), r3(q[1] - from[1])], dur: r3(Math.max(0.05, dd)), ease: 'linear' }); t += dd; from = q; }
        // (the baby and his basket go the same way at the same even speed, or the basket slips out from under him)
        if (!dragged) (beat.props ??= []).push({ kind: 'basket', at: [r3(pos[0]), -0.7, r3(pos[1])], to: [r3(end[0]), -0.7, r3(end[1])], tm: r3(x.t ?? 0), dur: r3(dur), ease: 'linear', yaw: 0, scale: SCALE.basket });
        floated = true; pos = end;
        return out;
      }));
      if (beat.acts && !beat.acts[baby]?.length) delete beat.acts[baby];
      // sitting still on the water: the basket under him (s05 names none)
      if (!floated && onWater(p0[0], p0[1]) && !basketProps.length && !sc.props.some((q) => q.kind === 'basket' && Math.hypot(q.at[0] - p0[0], q.at[2] - p0[1]) < 2)) {
        const shown = !beat.cast || beat.cast.includes(baby) || beat.on === baby;
        if (shown) (beat.props ??= []).push({ kind: 'basket', at: [r3(p0[0]), -0.7, r3(p0[1])], yaw: 0, scale: SCALE.basket });
      }
      humanAt[baby] = [pos[0], pos[1], p0[2], p0[3]];
    }
    segsOf[i] = segs; mobLinesOf[i] = lines;
    // a thing of the place the beat moves (the cage cart leaves, s24): in this beat only the moving one is drawn (the
    // standing one stayed at the start beside it), and in the beats after it stands where it went (it came back)
    const moved = new Map();
    for (const q of beat.props ?? []) {
      if (!q.to) continue;
      const k = sc.props.findIndex((p) => p.kind === q.kind && Math.hypot(p.at[0] - q.at[0], p.at[2] - q.at[2]) < 1);
      if (k >= 0) moved.set(k, q.to);
    }
    scenePropsOf[i] = sc.props.filter((_, k) => !moved.has(k));
    for (const [k, to] of moved) sc.props[k] = { ...sc.props[k], at: [...to] };
    const before = st.shots.length;
    // where the heroes stand and how after the beat (their own walks; the rides, the carried and the floating are set above)
    for (const [who, acts] of Object.entries(beat.acts ?? {})) {
      if (isMob(who) || !humanAt[who]) continue;
      for (const x of acts) if (x.walk?.length) { const q = x.walk[x.walk.length - 1]; humanAt[who] = [q[0], q[1], humanAt[who][2], humanAt[who][3]]; }
      const ps = acts.filter((x) => x.pose); if (ps.length) poseOf[who] = poseAfter(poseOf[who], ps[ps.length - 1].pose);
    }
    delete beat._near; delete beat._est;
    try { st.beat(beat); } catch (e) { throw new Error(`${where}: ${e.message}`); }
    for (let k = before; k < st.shots.length; k++) beatOf[k] = i;
  }
  const gameCatalog = path.join(GAME_SND, 'catalog.json');
  // the end of the scene breathes: 1.6 s after the last line's end (the standard's air at the end of an act: 48 scenes
  // ended on their last word), the last shot held longer; nothing comes after it
  const lastEnd = Math.max(0, ...[...(st.lastLine?.values() ?? [])].map((v) => v.end ?? 0));
  // the folder of the voice takes: E:/ai-voice/work/ep3 (the takes of takes.json; the check took the takes for strange
  // sounds while it looked in ~/ai-voice/work/ep3-wolves), STUDIO_VOICE_DIR on another machine (as ep5)
  const plan = st.plan({ cues: [], sources: { game: SND, voice: `${(process.env.STUDIO_VOICE_DIR || 'E:/ai-voice/work').split(String.fromCharCode(92)).join('/').replace(/\/$/, '')}/ep3`, ...(fs.existsSync(gameCatalog) ? { catalogs: [gameCatalog] } : {}) } }, []);
  {
    const total = plan.shots.reduce((a, s) => a + s.dur, 0), need = 1.6 - (total - lastEnd);   // (longer, the heroes who sit, ride or walk stood idle past the engine's 1.5 s and the scene was not drawn)
    if (lastEnd > 0 && need > 0) {
      const last = plan.shots[plan.shots.length - 1], was = last.dur;
      last.dur = Math.ceil((last.dur + need) * 30 - 1e-6) / 30;
      // the heroes who stand live through it: they ease and come back (the held end froze them, 25 shots froze)
      if (last.dur - was >= 1) for (const [k, a] of Object.entries(last.actors ?? {})) {
        if (k === 'CAM' || !Array.isArray(a.place) || (a.place[3] ?? 0) > 0.4 || (a.act ?? []).some((x) => x.walk || x.move)) continue;   // (not who walks: the feet slid, s13)
        const poses = [a.pose, ...(a.act ?? []).filter((x) => x.pose).map((x) => x.pose)], end = poses[poses.length - 1] ?? 'stand_neutral';
        if (/sit|sleep|lie|carry|hug|ride|fall|kneel|crouch/.test(end)) continue;
        (a.act ??= []).push({ t: r3(was + 0.08), pose: end === 'idle_relaxed' ? 'stand_neutral' : 'idle_relaxed', dur: 0.45, ease: 'smooth' }, { t: r3(was + 0.8), pose: end, dur: 0.45, ease: 'smooth' });
      }
    }
  }
  // the times of the shots, and where each beat starts
  let t = 0;
  const shotT = plan.shots.map((s) => { const a = t; t += s.dur; return a; });
  const beatStart = {};
  plan.shots.forEach((s, k) => { const i = beatOf[k]; if (beatStart[i] === undefined) beatStart[i] = shotT[k]; });
  // the creatures' segments cut into the shots of their beat
  plan.shots.forEach((s, k) => {
    const i = beatOf[k], o = shotT[k] - beatStart[i], d = s.dur;
    const kept = s.props ?? [];
    const add = [];
    for (const g of segsOf[i] ?? []) {
      const a0 = Math.max(g.t0, o), a1 = Math.min(g.t1, o + d);
      if (a1 <= a0 + 1e-4) continue;
      const span = Number.isFinite(g.t1) ? g.t1 - g.t0 : 1, k0 = Number.isFinite(g.t1) ? (a0 - g.t0) / span : 0, k1 = Number.isFinite(g.t1) ? (a1 - g.t0) / span : 0;
      const p0 = lerp(g.a, g.b, k0), p1 = lerp(g.a, g.b, k1);
      const yaw0 = g.yaw + g.spin * k0, spin = g.spin * (k1 - k0);
      const moving = Math.hypot(p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]) > 1e-4 || Math.abs(spin) > 1e-3;
      const pr = { kind: g.kind, at: p0.map(r3), yaw: r3(yaw0), scale: g.scale };
      if (moving) Object.assign(pr, { to: p1.map(r3), tm: r3(a0 - o), dur: r3(a1 - a0), ...(Math.abs(spin) > 1e-3 ? { spin: r3(spin) } : {}) });
      if (a0 - o > 1e-3) pr.t0 = r3(a0 - o);
      if (a1 < o + d - 1e-3) pr.t1 = r3(a1 - o);
      add.push(pr);
    }
    s.props = [...kept, ...(scenePropsOf[i] ?? sc.props), ...add];
  });
  // a thing held that lay in the place is taken from it when the hero reaches it, and is gone from the place after
  // (series/tools/takefromplace.mjs, engineer 69b2f871: the cake of s18, the bone of s11 were drawn twice, 04.12.2026)
  takeFromPlace(plan, { note: (x) => { (plan._notes ??= []).push(x); console.warn(`${sc.id} ${x}`); } });
  // a pan ends with the way it follows and the lens then holds (the hunter rode 1.6 s of a 4.2 s shot to the broken
  // bridge, and the even pan of the whole shot left him out of the frame for most of it, s39)
  plan.shots.forEach((s, k) => {
    const i = beatOf[k], end = panEndOf[i];
    if (!s.cam?.pan || !Number.isFinite(end)) return;
    const o = shotT[k] - beatStart[i];
    s.cam.hold = r3(Math.max(0, Math.min(0.8, 1 - Math.max(0.3, end - o) / s.dur)));
  });
  // a shot whose hero is in Dad's room: its lens computed here, inside the walls (the stager's lens stood outside the
  // wall and saw the wall: s02, plan 13)
  const ROOM_LENS = { face: [2.4, 34], close: [3.2, 40], medium: [4.6, 46], full: [5.6, 52], wide: [6.4, 62], low: [4, 52], side: [4.6, 46], behind: [4.6, 46], high: [5, 56], worm: [3, 56], top: [5, 60], point: [4.6, 50] };
  plan.shots.forEach((s, k) => {
    const c = s.cam ?? {}, hero = s.actors?.[c.on];
    if (!hero || !Array.isArray(hero.place) || !inRoom([hero.place[0], hero.place[1]]) || c.on === 'CAM') return;
    const lens = c.rig ?? 'medium', [dist0, fov] = ROOM_LENS[lens] ?? ROOM_LENS.medium;
    const role = plan.cast[c.on] ?? {}, k2 = role.scale ?? 1, h = hero.place[3] ?? 0;
    // (the head where it will be: a baby that sits at the cut and jumps up in the shot had his head over the frame, s02)
    const poses = [hero.pose, ...(hero.act ?? []).filter((x) => x.pose).map((x) => x.pose)];
    const headY = h + (poses.every((q) => /sit|sleep|lie/.test(q ?? '')) ? 2.6 : 4.6) * k2;
    const look = [hero.place[0], headY - (lens === 'wide' || lens === 'full' ? 1.2 * k2 : 0.15), hero.place[1]];
    // (a hero who walks in the shot: the lens looks at the middle of the way and stands back by half of it; aimed at the
    // start, Dad walked out of the frame to the tub for the whole 2.8 s, s45 p5, 07.12.2026)
    let dist0w = dist0;
    {
      let end = null;
      for (const x of hero.act ?? []) {
        if (!Array.isArray(x.walk) || !x.walk.length || (x.t ?? 0) >= s.dur) continue;
        end = Array.isArray(x.walk[0]) ? x.walk[x.walk.length - 1] : x.walk;
      }
      const span = end ? Math.hypot(end[0] - hero.place[0], end[1] - hero.place[1]) : 0;
      if (span > 1.5) { look[0] = (hero.place[0] + end[0]) / 2; look[2] = (hero.place[1] + end[1]) / 2; dist0w = dist0 + span * 0.6; }
    }
    const face = fwd(hero.place[2] ?? 0);
    // what stands in the room besides the hero: the other heroes, the things of the shot (the bathtub hid JJ, s45)
    const others = [];
    // (a grown hero is two studs across the shoulders: at 0.9 the lens looked at JJ in the tub past Dad's chest, s45)
    for (const [id2, a2] of Object.entries(s.actors ?? {})) if (id2 !== c.on && id2 !== 'CAM' && Array.isArray(a2.place)) others.push([a2.place[0], a2.place[1], 1.3 * ((plan.cast[id2] ?? {}).scale ?? 1)]);
    const nHeroes = others.length;
    for (const q of s.props ?? []) if (SCALE[q.kind] !== undefined && !/^bridge|^raindrop/.test(q.kind)) others.push([q.at[0], q.at[2], q.kind === 'bathtub' ? 3.2 : 1.4]);
    // the furniture of the room (make-forest.py): JJ's bed, the shelf and the table by the west wall, the barrel
    others.push([-98.75, -7.5, 2.6], [-98.75, 2.5, 2.6], [-81.25, 3.75, 1.8]);
    const clear = (eye) => others.every((o) => {
      if (Math.hypot(eye[0] - o[0], eye[2] - o[1]) < o[2] + 0.5) return false;
      const vx = look[0] - eye[0], vz = look[2] - eye[2], L2 = vx * vx + vz * vz || 1;
      const k = Math.max(0, Math.min(1, ((o[0] - eye[0]) * vx + (o[1] - eye[2]) * vz) / L2));
      return k > 0.9 || Math.hypot(eye[0] + vx * k - o[0], eye[2] + vz * k - o[1]) > o[2];
    });
    let best = null;
    // (the side the fixer chose for the beat first: the room's own order took no notice of it)
    const fixAz = fixes[beatOf[k]]?.az;
    // (first with no other hero beside the lens in its view: Dad's shirt took a third of the frame of JJ in the tub, s45)
    for (let pass = 0; pass < 2 && !best; pass++)
    for (const side of [...(fixAz !== undefined ? [fixAz] : []), 20, -20, 40, -40, 60, -60, 0, 80, -80, 100, -100, 130, -130, 160]) {
      for (let d = dist0w; d >= 1.6; d -= 0.4) {
        const ang = Math.atan2(face[0], face[1]) + side * R;
        const eye = [look[0] + Math.sin(ang) * d, Math.min(ROOM.y1, Math.max(ROOM.y0, look[1] + (lens === 'low' ? -1.2 : lens === 'high' ? 2 : 0.3))), look[2] + Math.cos(ang) * d];
        if (eye[0] > ROOM.x0 && eye[0] < ROOM.x1 && eye[2] > ROOM.z0 && eye[2] < ROOM.z1 && clear(eye) && (pass > 0 || foreClear(eye, look, fov, others.slice(0, nHeroes)))) { best = { eye, d }; break; }
      }
      if (best && best.d >= dist0w * 0.75) break;
    }
    if (!best) return;
    // a lens that had to come nearer than its size (a wall behind it) widens, so the frame holds as much of the hero
    const fovNear = Math.min(84, 2 * Math.atan(Math.tan((fov * R) / 2) * dist0w / best.d) / R);
    s.cam = { on: c.on, eye: best.eye.map(r3), look: look.map(r3), fov: r3(fovNear), ...(c.shake ? { shake: c.shake, shake_t: c.shake_t } : {}), ...(c.punch ? { punch: c.punch, punch_t: c.punch_t } : {}) };
  });
  // the old bridge over the river: whole the day before, broken from the storm (s04, its fifth beat) to the end
  const WHOLE = new Set(['s02', 's03']);
  plan.shots.forEach((s, k) => {
    const whole = WHOLE.has(sc.id) || (sc.id === 's04' && beatOf[k] < 4);
    s.props.push({ kind: whole ? 'bridge_whole' : 'bridge_broken', at: [7.5, 0, 15], yaw: 0, scale: 1 });
  });
  // the creatures' lines: captions in their colour
  plan.captions ??= [];
  for (const [i, lines] of (SHOW_MOB_WORDS ? mobLinesOf : []).entries()) for (const l of lines ?? []) {
    const t0 = (beatStart[i] ?? 0) + l.t, len = 0.9 + 0.04 * l.text.length;
    plan.captions.push({ t0: r3(t0), t1: r3(t0 + len), text: STRIP(l.text), color: MOBS[l.who].color });
  }
  const caps = [...plan.captions].sort((p, q) => p.t0 - q.t0);
  for (let k = 0; k + 1 < caps.length; k++) if (caps[k].t1 > caps[k + 1].t0 - 0.04) caps[k].t1 = r3(caps[k + 1].t0 - 0.04);
  plan.captions = caps;
  // no words of the lines on the screen, as the references (the owner, 26.11.2026: «субтитров не делаем, как и в рефах»)
  for (const l of plan.lines ?? []) { l.sub = false; }
  // a sleeper on its back
  for (const s of plan.shots) for (const [id, a] of Object.entries(s.actors)) {
    if (a.pose !== 'sleep_back') continue;
    a.neck ??= [30, 0, 0];
    if (!(a.act ?? []).some((x) => x.eyes)) a.eyes ??= 'closed';
    for (const x of a.act ?? []) if (x.do === 'snore') x.lying = true;
    if (s.cam.on === id) s.cam.back = true;
  }
  // (a mark bound to a beat goes to the shots that beat has in this build; a mark of the older form goes as it is)
  for (const a of fixes._accept ?? []) {
    if (a.beat === undefined) { plan.accept.push(a); continue; }
    for (const n of acceptShots(a, beatOf)) plan.accept.push({ gap: `${a.gap}@${n}`, why: a.why });
  }
  for (const a of sc.accept ?? []) beatOf.forEach((b, k) => { if (b === a.beat) plan.accept.push({ gap: a.who === '-' ? `${a.kind}@${k + 1}` : `${a.kind} ${a.who}@${k + 1}`, why: a.why }); });
  // heroes the script puts up on purpose (a baby in a carried basket, a rider on a wolf, a baby held up, a cart's deck):
  // nothing of the world under them, and that is meant
  plan.shots.forEach((s, k) => {
    for (const [id, a] of Object.entries(s.actors ?? {})) {
      const h = Array.isArray(a.place) ? a.place[3] ?? 0 : 0;
      if (h > 0.4) plan.accept.push({ gap: `ground ${id}@${k + 1}`, why: 'герой нарочно над землёй: в корзине на руках, верхом, в руках, на тележке' });
    }
  });
  // the camera's stand-in is under the ground on purpose
  plan.shots.forEach((s, k) => plan.accept.push({ gap: `ground CAM@${k + 1}`, why: 'держатель объектива под землёй, его не видно' }));
  // and the standard's measures of the hero of a shot do not apply to it: in a creature's shot the foreground, the head
  // behind a block and the face covered are measured to this stand-in 60 studs under the ground, not to the creature
  // (96 misses of 358 were these). Only for CAM, the one hero that is never seen
  plan.shots.forEach((s, k) => { if (s.cam?.on === 'CAM') for (const n of ['fore', 'veil', 'hand']) plan.accept.push({ gap: `${n} CAM@${k + 1}`, why: 'мера стандарта до подставного героя под землёй, не до зверя плана: в кадре его нет' }); });
  // the scene's music: one piece under the whole scene, quiet under the sounds, faded at the end
  const mf = musicFile(sc.id);
  if (mf) plan.audio = { ...(plan.audio ?? {}), music: { file: mf, gain: -9, fadeIn: 0.6, fadeOut: 1.2 } };
  plan.title = sc.title;
  plan._beatOf = beatOf;
  const wanted = st.wanted.filter((w) => w.voice).map((w) => ({ ...w, scene: sc.id, key: takeKey(w.voice, VOICE_MODEL.model, VOICE_MODEL.stability, VOICE_MODEL.similarity, w.text) }));
  return { plan, wanted, notes: st.notes };
}

// ---------------------------------------------------------------- main
if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const only = process.argv[2] ? new Set(process.argv[2].split(',')) : null;
  const dir = path.join(EP, 'script');
  const files = fs.readdirSync(dir).filter((f) => /^a\d+\.txt$/.test(f)).sort();
  const takesFile = path.join(EP, 'voice', 'takes.json');
  const takes = fs.existsSync(takesFile) ? JSON.parse(fs.readFileSync(takesFile, 'utf8')) : {};
  let total = 0, n = 0;
  const wanted = [], list = [];
  for (const f of files) {
    for (const sc of parseScript(fs.readFileSync(path.join(dir, f), 'utf8'), path.join(dir, f))) {
      if (only && !only.has(sc.id)) continue;
      const { plan, wanted: w } = buildScene(sc, takes);
      const out = path.join(EP, 'scenes', sc.id);
      fs.mkdirSync(out, { recursive: true });
      fs.writeFileSync(path.join(out, 'plan.json'), JSON.stringify(plan, null, 1));
      const dur = plan.shots.reduce((s, x) => s + x.dur, 0);
      total += dur; n++; wanted.push(...w); list.push(sc.id);
      console.log(`${sc.id}: ${plan.shots.length} планов, ${dur.toFixed(1)} с, реплик ${plan.lines.length}  ${sc.title}`);
    }
  }
  if (!only) {
    fs.mkdirSync(path.join(EP, 'voice'), { recursive: true });
    fs.writeFileSync(path.join(EP, 'voice', 'wanted.json'), JSON.stringify(wanted, null, 1));
    fs.writeFileSync(path.join(EP, 'scenes', 'film-list.txt'), list.map((id) => `scenes/${id}/plan.json`).join('\n') + '\n');
  }
  console.log(`итого ${n} сцен, ${(total / 60).toFixed(1)} мин`);
}
