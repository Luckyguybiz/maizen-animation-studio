// Builds ep6-prison scenes from series/ep6-prison/script/*.txt using sancho-engine's Stage.
//   node series/ep6-prison/tools/stage.mjs [s01,s02]
import fs from 'node:fs';
import { withFix } from '../../tools/fixmerge.mjs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const EP = path.resolve(HERE, '..');
const SERIES = path.resolve(EP, '..');
const ENGINE = process.env.MAIZEN_ENGINE ? path.resolve(process.env.MAIZEN_ENGINE) : path.resolve(SERIES, '..', 'sancho-engine');
const { Stage, takeKey } = await import('file:///' + path.join(ENGINE, 'packages/backends/own/src/stager.ts').replace(/\\/g, '/'));

export const CAST = {
  JJ:   { role: 'jj', outfit: 1 },
  JJP:  { role: 'jj_prisoner', outfit: 1 },
  MIK:  { role: 'mikey', outfit: 1 },
  MIKG: { role: 'mikey_guard', outfit: 1 },
  MIKP: { role: 'mikey_prisoner', outfit: 1 },
  SIS:  { role: 'jj_sister_dark', outfit: 1 },
  SISP: { role: 'jj_sister_police', outfit: 1 },
  SISL: { role: 'jj_sister', outfit: 1 },
  GRD:  { role: 'guard', outfit: 1 },
  GRD2: { role: 'guard_sleepy', outfit: 1 },
};

export const SPEAKERS = {
  JJ:   { color: '#5fc8ff', voice: 'jj' },
  JJP:  { color: '#5fc8ff', voice: 'jj' },
  MIK:  { color: '#9be15d', voice: 'mikey' },
  MIKG: { color: '#9be15d', voice: 'mikey' },
  MIKP: { color: '#9be15d', voice: 'mikey' },
  SIS:  { color: '#ff70c8', voice: 'sister' },
  SISP: { color: '#ff52b0', voice: 'sister' },
  SISL: { color: '#ffb0d0', voice: 'sister' },
  GRD:  { color: '#8ab4f8', voice: 'villager' },
  GRD2: { color: '#a8c7fa', voice: 'villager' },
};

const STYLE = {
  JJ: 'plain', JJP: 'plain',
  MIK: 'calm', MIKG: 'commanding', MIKP: 'calm',
  SIS: 'commanding', SISP: 'commanding', SISL: 'calm',
  GRD: 'commanding', GRD2: 'calm',
};

export const VOICE_MODEL = { model: 'eleven_v4', stability: 0.5, similarity: 0.75 };
const SND = path.join(SERIES, 'sounds').replace(/\\/g, '/');
const VOICE_ROOT = (process.env.STUDIO_VOICE_DIR || 'E:/ai-voice/work').replace(/\\/g, '/').replace(/\/$/, '');
const sound = (name) => { const f = `${SND}/${name}.ogg`; return fs.existsSync(f) ? f : null; };

// Hinged cell doors (origin [0.15, 0, 0.5] at left jamb x=5.15 blocks = 12.875 studs & x=17.15 blocks = 42.875 studs)
const JJ_CELL_DOOR = { kind: 'cell_door', at: [12.875, 0, -13.75], scale: 1 };
const MIK_CELL_DOOR = { kind: 'cell_door', at: [42.875, 0, -13.75], scale: 1 };

function cellDoorsFor(state) {
  if (state === 'open') return [{ ...JJ_CELL_DOOR, yaw: 85 }, { ...MIK_CELL_DOOR, yaw: 85 }];
  if (state && typeof state === 'object' && state.slam !== undefined) {
    // Swings smoothly shut from 85 deg to 0 deg around the real left hinge!
    return [{ ...JJ_CELL_DOOR, yaw: 85, to: [...JJ_CELL_DOOR.at], tm: state.slam, dur: 0.35, spin: -85, ease: 'pop' }, { ...MIK_CELL_DOOR, yaw: 0 }];
  }
  return [{ ...JJ_CELL_DOOR, yaw: 0 }, { ...MIK_CELL_DOOR, yaw: 0 }];
}

// Prop sets for each zone (added automatically via set=NAME in scene header)
const SETS = {
  cellblock: [
    { kind: 'prison_bench', at: [5, 0, -27], yaw: 90, scale: 0.55 },
    { kind: 'prison_bench', at: [54, 0, -27], yaw: 90, scale: 0.55 },
    { kind: 'alarm_lamp', at: [6.5, 0, 14], yaw: 0, scale: 0.75 },
    { kind: 'alarm_lamp', at: [53.5, 0, 14], yaw: 0, scale: 0.75 },
  ],
  cellblock_open: [
    { kind: 'prison_bench', at: [5, 0, -27], yaw: 90, scale: 0.55 },
    { kind: 'prison_bench', at: [54, 0, -27], yaw: 90, scale: 0.55 },
    { kind: 'alarm_lamp', at: [6.5, 0, 14], yaw: 0, scale: 0.75 },
  ],
  cafeteria: [
    { kind: 'cake_set', at: [51, 2.5, 42], yaw: 0, scale: 0.85 },
    { kind: 'cake_set', at: [51, 2.5, 48], yaw: 0, scale: 0.85 },
    { kind: 'tunnel_hole', at: [16, 0, 60], yaw: 0, scale: 0.65 },
    { kind: 'crate', at: [43, 0, 58], yaw: 0, scale: 0.65 },
    { kind: 'alarm_lamp', at: [46, 0, 30], yaw: 0, scale: 0.75 },
  ],
  vault_lasers: [
    { kind: 'laser_gate', at: [87, 0, 0], yaw: 90, scale: 1 },
    { kind: 'laser_gate', at: [95, 0, 0], yaw: 90, scale: 1 },
    { kind: 'warden_desk', at: [126.5, 0, -2], yaw: -90, scale: 0.75 },
    { kind: 'book_pedestal', at: [124, 0, 14], yaw: 0, scale: 0.65 },
    { kind: 'alarm_lamp', at: [104, 0, -24], yaw: 0, scale: 0.75 },
  ],
  vault_open: [
    { kind: 'warden_desk', at: [126.5, 0, -2], yaw: -90, scale: 0.75 },
    { kind: 'book_pedestal', at: [124, 0, 14], yaw: 0, scale: 0.65 },
    { kind: 'alarm_lamp', at: [104, 0, -24], yaw: 0, scale: 0.75 },
    { kind: 'alarm_lamp', at: [104, 0, 24], yaw: 0, scale: 0.75 },
  ],
  yard: [
    { kind: 'escape_gate', at: [15.375, 0, -98.75], yaw: 0, scale: 1 },
    { kind: 'crate', at: [4, 0, -72], yaw: 0, scale: 0.65 },
    { kind: 'crate', at: [42, 0, -76], yaw: 0, scale: 0.65 },
    { kind: 'alarm_lamp', at: [10, 0, -94], yaw: 0, scale: 0.75 },
    { kind: 'alarm_lamp', at: [32, 0, -94], yaw: 0, scale: 0.75 },
  ],
  yard_open: [
    { kind: 'escape_gate', at: [15.375, 0, -98.75], yaw: -95, scale: 1 },
    { kind: 'crate', at: [4, 0, -72], yaw: 0, scale: 0.65 },
    { kind: 'alarm_lamp', at: [10, 0, -94], yaw: 0, scale: 0.75 },
  ],
  tunnel: [
    { kind: 'tunnel_hole', at: [77, 0, 58], yaw: 0, scale: 0.65 },
    { kind: 'crate', at: [106, 0, 51], yaw: 0, scale: 0.55 },
  ],
};

// Solid architectural ceilings + balanced interior lanterns light every room cleanly (zero overexposed skylight beams!)
const BEAMS = {};

const CUSTOM_PROPS = new Set(['cake', 'cell_door', 'laser_gate', 'warden_desk', 'book_pedestal', 'prison_bench', 'tunnel_hole', 'cake_pickaxe', 'alarm_lamp', 'crate', 'escape_gate', 'cake_set', 'cake_smashed', 'spyglass']);
const num = (s) => Number(s);
const round2 = (n) => Math.round(n * 100) / 100;
const vec = (s) => s.split(',').map(Number);
function val(s) {
  if (/^-?\d+(\.\d+)?$/.test(s)) return Number(s);
  if (/^-?[\d.]+(,-?[\d.]+)+$/.test(s)) return vec(s);
  if (s === 'true') return true;
  if (s === 'false') return false;
  return s;
}
function kv(tokens) {
  const o = {}, rest = [];
  for (const t of tokens) {
    const m = /^([a-zA-Z_][a-zA-Z0-9_]*)=(.*)$/.exec(t);
    if (m) o[m[1]] = val(m[2]); else rest.push(t);
  }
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
  // Full ADR 0018 throw/catch support: `from` (hand releasing prop) and `into` (hand catching prop)!
  for (const k of ['from', 'into', 'to', 'tm', 'dur', 'spin', 'arc', 'ease', 't0', 't1']) if (o[k] !== undefined) pr[k] = o[k];
  if (pr.kind === 'cake' && pr.to === undefined && pr.from === undefined && pr.into === undefined) pr.kind = 'cake_set';
  if (pr.spin !== undefined && !pr.to && !pr.into) pr.to = [...pr.at];
  return pr;
}
function addAct(b, who, act) { (b.acts ??= {})[who] ??= []; b.acts[who].push(act); }

function clause(b, c, where) {
  const m = /^([A-Z][A-Z0-9]*)(?:@([\d.]+))?:\s*(.+)$/.exec(c);
  if (m) {
    const say = { who: m[1], text: m[3].trim(), sub: false };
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
      case 'fx': { (b.fx ??= []).push({ type: w1, on: more[0] ?? b.on, t, ...o }); continue; }
      case 'snd': { const f = sound(w1); if (!f) { console.warn(`${where}: звука ${w1} нет`); continue; } b.snd ??= []; b.snd.push([t, f, more[0] !== undefined ? Number(more[0]) : -6]); continue; }
      case 'doors': { b.doors = w1 === 'slam' ? { slam: t } : w1; continue; }
      case 'set': { if (more[0] === 'off') { (b.set ??= {})[w1] = null; continue; } const s = {}; for (const [k, v] of Object.entries(o)) s[k === 'at' ? 'place' : k] = k === 'at' ? (Array.isArray(v) ? v : [v]) : v; (b.set ??= {})[w1] = { ...(b.set?.[w1] ?? {}), ...s }; continue; }
      case 'cam': { b.cam = { ...(b.cam ?? {}), ...o }; continue; }
      case 'cut': {
        const CAM_KEYS = new Set(['roll', 'push', 'pull', 'orbit', 'pan', 'tilt', 'rise', 'zoom', 'punch', 'punch_t', 'shake', 'shake_t', 'whip_deg', 'whip_dur', 'whip_dir', 'over', 'side', 'dist', 'up', 'aim', 'hold', 'ease', 'back']);
        const fl = new Set(more);
        const hero2 = more.find((x) => /^[A-Z][A-Z0-9]*$/.test(x));
        const cut = { at: t, lens: w1, ...(hero2 ? { on: hero2 } : {}) };
        if (o.az !== undefined) cut.az = o.az;
        if (o.move) cut.move = o.move;
        if (fl.has('still')) cut.move = 'still';
        if (o.amt !== undefined) cut.amount = o.amt;
        if (o.eye) cut.eye = o.eye;
        if (o.look) cut.look = o.look;
        if (o.fov !== undefined) cut.fov = o.fov;
        const ccam = {};
        for (const [k, v] of Object.entries(o)) if (CAM_KEYS.has(k)) ccam[k] = v;
        if (Object.keys(ccam).length) cut.cam = ccam;
        b.cut = b.cut && b.cut !== false ? [...(Array.isArray(b.cut) ? b.cut : [b.cut]), cut] : [cut];
        continue;
      }
      case 'gaze': { b.gaze = /^[A-Z]/.test(w1) ? { on: w1 } : { at: vec(w1) }; continue; }
      case 'touch': { const tt = { kind: w1, who: more[0], to: more[1], at: t, ...o }; b.touch = [...(Array.isArray(b.touch) ? b.touch : b.touch ? [b.touch] : []), tt]; continue; }
      case 'tag': { (b.tag ??= []).push([Number(w1), Number(more[0]), more.slice(1).join(' ')]); continue; }
      case 'light': { b.light = w1; continue; }
      case 'prop': { (b.props ??= []).push(propOf(tok.filter((x) => !x.startsWith('@')).slice(1))); continue; }
    }
    const who = w0, verb = w1;
    if (!/^[A-Z][A-Z0-9]*$/.test(who)) throw new Error(`${where}: не понял «${part}»`);
    switch (verb) {
      case 'walk': {
        const pts = more.filter((x) => /,/.test(x)).map(vec), run = more.includes('run');
        addAct(b, who, { t, walk: pts, ...(o.dur !== undefined ? { dur: o.dur } : {}), ...(run ? { gait: 'run' } : {}) });
        continue;
      }
      case 'pose': addAct(b, who, { t, pose: more[0], dur: 0.35, ease: 'smooth', ...o }); continue;
      case 'face': addAct(b, who, { t, face: more[0] }); continue;
      case 'turn': addAct(b, who, { t, turn: Number(more[0]), dur: o.dur ?? 0.35 }); continue;
      case 'lift': addAct(b, who, { t, lift: Number(more[0]), ...(o.dur !== undefined ? { dur: o.dur } : {}) }); continue;
      case 'move': addAct(b, who, { t, move: vec(more[0]), dur: o.dur ?? 0.4 }); continue;
      case 'wave': addAct(b, who, { t, cycle: 'wave', cdur: o.dur ?? 1.2 }); continue;
      case 'shake': addAct(b, who, { t, cycle: 'shake', cdur: o.dur ?? 1.0 }); continue;
      case 'tip': addAct(b, who, { t, tip: Number(more[0]), dur: o.dur ?? 0.3 }); continue;
      case 'grow': addAct(b, who, { t, grow: Number(more[0]) }); continue;
      case 'eyes': addAct(b, who, { t, eyes: more[0] }); continue;
      // the 8-minute cut: a sleeping guard, as s-scenes showed it (eyes closed and the fox's sleep sound)
      case 'snore': { addAct(b, who, { t, eyes: 'closed' }); const f = sound('mob/fox/sleep1'); if (f) (b.snd ??= []).push([t, f, -10]); continue; }
      // ADR 0015: physical hand reach to an exact world coordinate (grabbing bars, turning lock, placing cake!)
      case 'reach': addAct(b, who, { t, reach: vec(more[0]), ...(o.hand ? { hand: o.hand } : {}), ...(o.dur !== undefined ? { dur: o.dur } : {}), ...(o.hold !== undefined ? { hold: o.hold } : {}) }); continue;
      // ADR 0016: real tool mining / digging into blocks
      case 'dig': addAct(b, who, { t, dig: vec(more[0]), ...(o.hand ? { hand: o.hand } : {}), ...(o.dur !== undefined ? { dur: o.dur } : {}), ...(o.every !== undefined ? { every: o.every } : {}), ...(o.squat !== undefined ? { squat: o.squat } : {}) }); continue;
      // ADR 0008: physical body actions (`shout`, `knocked`, `whisper`)
      case 'do': addAct(b, who, { t, do: more[0], ...(o.ddur !== undefined ? { ddur: o.ddur } : {}), ...(o.to ? { to: o.to } : {}) }); continue;
      case 'hold': { const h = { kind: more[0], hand: o.hand ?? 'Right', ...(o.scale !== undefined && CUSTOM_PROPS.has(more[0]) ? { scale: o.scale } : {}) }; b.set ??= {}; b.set[who] = { ...(b.set[who] ?? {}), props: [h] }; continue; }
      case 'drop': { b.set ??= {}; b.set[who] = { ...(b.set[who] ?? {}), props: [] }; continue; }
    }
    throw new Error(`${where}: действие «${verb}» не знаю`);
  }
}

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
      sc = { id: parts[0], title: parts[1] ?? '', light: o.light ?? 'blocky-plain', ground: o.ground ?? 'stone_bricks', setName: o.set ?? null, doors: o.doors ?? (o.set === 'cellblock_open' ? 'open' : 'closed'), beam: o.beam ? (BEAMS[o.beam] ?? null) : null, cast: [], put: {}, props: [...(SETS[o.set] ?? [])], beats: [], where, cut8: /script-8min/.test(file) };
      if (o.set && !SETS[o.set]) throw new Error(`${where}: набора «${o.set}» нет`);
      scenes.push(sc);
      continue;
    }
    if (!sc) throw new Error(`${where}: строка до первой сцены`);
    const [head, ...clauses] = line.split('|').map((s) => s.trim());
    const tok = head.split(/\s+/);
    if (tok[0] === 'cast') { sc.cast = tok.slice(1); continue; }
    if (tok[0] === 'put' && tok[2] === 'off') { sc.put[tok[1]] = 'off'; continue; }
    if (tok[0] === 'put') { const [, id, at, pose, face] = tok; const p = vec(at); sc.put[id] = { place: [p[0], p[1], p[2] ?? 0, ...(p[3] !== undefined ? [p[3]] : [])], pose: pose ?? 'stand_neutral', face: face ?? 'calm' }; continue; }
    if (tok[0] === 'prop') { sc.props.push(propOf(tok.slice(1))); continue; }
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
    if (flags.has('nocut')) b.cut = false;
    if (flags.has('noauto')) b.auto = false;
    if (flags.has('nofx')) b.effects = false;
    if (o.eye) b.eye = o.eye; if (o.look) b.look = o.look; if (o.fov) b.fov = o.fov;
    for (const c of clauses) clause(b, c, where);
    sc.beats.push(b);
  }
  return scenes;
}

export function loadFixes(id) {
  const f = path.join(EP, 'fix', `${id}.json`);
  return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {};
}
function loadTakes() {
  const f = path.join(EP, 'voice', 'takes.json');
  return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {};
}

export function buildScene(sc, takes, fixesOverride = null) {
  const cast = Object.fromEntries(sc.cast.map((id) => [id, CAST[id]]));
  const speakers = Object.fromEntries(sc.cast.map((id) => [id, SPEAKERS[id]]));
  const st = new Stage({
    id: `ep6-${sc.id}`, fps: 30, width: 1920, height: 1080, cast, speakers,
    voice: VOICE_MODEL, take: (k) => takes[k] ?? null, sound,
    life: true, steps: { look: 'reference' }, flat_items: 'lens',
    gestures: Object.fromEntries(sc.cast.map((id) => [id, STYLE[id] ?? 'plain'])),
    // Ligabka/Blender camera discipline: crisp cuts, zero idle swing wobble, tight breath; handcrafted `cut` overrides auto-split
    rules: true, motion: 0.70, swing: 0, breath: 0.22, lineAt: 0.10, split: 2.30,
    // 04.12.2026 (engine ac9f510a): a pose of an action (hands up, trophy, throw, cast) goes back by itself after 2.5 s
    poseBack: 2.5,
    // 04.12.2026 (engine d5577703): the film's pose library, so poseBack knows a pose of an action by its arms too
    lib: path.join(EP, 'lib'),
  });
  const standing = {};
  for (const id of sc.cast) {
    if (!sc.put[id]) throw new Error(`${sc.where}: у ${id} нет put`);
    if (sc.put[id] !== 'off') standing[id] = sc.put[id];
  }
  st.scene([0, 0, 0, 0], standing, sc.light, { ground: sc.ground });
  st.step('1');
  const fixes = fixesOverride ?? loadFixes(sc.id), beatOf = [], doorsOf = [];
  let doorState = sc.doors;
  for (const [i, b0] of sc.beats.entries()) {
    const fx = fixes[i] ?? {};
    const { where, doors, _try, wake, crowd, ...beat } = withFix(b0, fx, (t) => console.warn(`${sc.id} такт ${i}: ${t}`));
    if (doors) doorState = doors;
    if (wake) {
      beat.acts = structuredClone(beat.acts ?? {});
      for (const [who, times] of Object.entries(wake)) {
        const list = (beat.acts[who] ??= []);
        for (const [k, t] of [times].flat().entries()) {
          // Single gentle weight shift with >=0.75s clearance from existing acts (ZERO body-jitter / jerk!)
          if (!list.some((x) => Math.abs((x.t ?? 0) - t) < 0.75)) {
            list.push({ t, lift: k % 2 === 0 ? 0.14 : 0.10, dur: 0.45 });
          }
        }
      }
    }
    if (sc.beam && !beat.beam) beat.beam = sc.beam;
    if (!beat.say) {
      if ((beat.lens === 'face' || beat.lens === 'close') && (beat.dur ?? Infinity) > 1.0) beat.dur = 1.0;
      if (!beat.snd?.length) {
        const acts = Object.values(beat.acts ?? {}).flat().filter((x) => x.face || x.pose).sort((p, q) => (p.t ?? 0) - (q.t ?? 0));
        const mood = acts.find((x) => x.face)?.face ?? 'calm';
        const name = { joy: 'note/pling', laugh: 'note/pling', smug: 'note/pling', love: 'note/harp', fear: 'note/bass', worry: 'note/bass', cry: 'note/bass', sad: 'note/bass', anger: 'note/bassattack', surprise: 'note/bell' }[mood] ?? 'note/harp2';
        const f = sound(name);
        if (f) beat.snd = [[Math.max(0.1, acts[0]?.t ?? 0.2), f, -10]];
      }
    }
    const walks = Object.values(beat.acts ?? {}).some((xs) => xs.some((x) => x.walk || x.move));
    if (beat.say && !beat.gaze && !walks && !beat.touch) beat.gaze = { on: beat.say.who };
    else if (beat.say && !beat.gaze && !beat.touch) {
      // Smart partial gaze from stagekit.mjs: standing listeners track speaker while walkers walk naturally
      const goers = new Set(Object.entries(beat.acts ?? {}).filter(([, xs]) => xs.some((x) => x.walk || x.move)).map(([k]) => k));
      const names = beat.cast ? [beat.on, ...beat.cast] : [...st.actors.keys()];
      const who = names.filter((x) => x !== beat.say.who && !goers.has(x) && !(beat.set && beat.set[x] === null));
      if (who.length && st.actors.has(beat.say.who)) beat.gaze = { on: beat.say.who, who };
    }
    // the 8-minute cut: the first line of a beat starts at most 0.15 s after the cut (the standard's «late»: up to 0.2)
    if (sc.cut8 && beat.say && (beat.say.t ?? 0) > 0.15) beat.say = { ...beat.say, t: 0.15 };
    const before = st.shots.length;
    st.beat(beat);
    for (let k = before; k < st.shots.length; k++) {
      beatOf[k] = i;
      doorsOf[k] = k === before || typeof doorState !== 'object' ? doorState : 'closed';
    }
    if (doorState && typeof doorState === 'object') doorState = 'closed';
  }
  const plan = st.plan({ cues: [], sources: { game: SND, voice: `${VOICE_ROOT}/ep6` } }, []);
  // Anti-tremor motion smoother + Ligabka clean-floor VFX:
  // 1) thin out auto micro-lifts within 0.48s;
  // 2) strip auto foot-dust/crumbs/kick/land spam (in 8PRytF9rUuQ floors stay clean under running/jumping heroes!).
  const AUTO_FOOT_FX = new Set(['land', 'kick', 'crumbs', 'dust']);
  for (const s of plan.shots) {
    // the 8-minute cut (01.12.2026): the engine's standard asks the game's effect for every run, brake and landing,
    // so the auto foot effects stay (stripping them gave 10-15 misses of «effect» a scene)
    if (s.fx?.length && process.env.EP6_CLEAN_FLOOR) {
      s.fx = s.fx.filter((f) => !(f.auto === true && AUTO_FOOT_FX.has(f.type)));
    }
    for (const a of Object.values(s.actors ?? {})) {
      if (!a.act?.length) continue;
      let lastLift = -Infinity;
      a.act = a.act.filter((x) => {
        if (typeof x.lift !== 'number') return true;
        const t = x.t ?? 0;
        if (x.lift <= 0.25 && t - lastLift < 0.48) return false;
        lastLift = t;
        return true;
      });
    }
  }
  let heroWas = null, whips = 0;
  for (const [k, s] of plan.shots.entries()) {
    const c = s.cam ?? {}, hero = c.on ?? null, rigged = c.rig !== undefined;
    // Ligabka/Takuto camera discipline: mostly clean steady framing; snappy whip-pan cuts on alternating speaker switches + shock punches
    // 03.12.2026, the owner on the Takuto reference: a static lens and a cut, no whip and no push on a face.
    // Off by default since 04.12 (as in videos 8, 9, 10); MAIZEN_WHIP=1 brings them back
    const nowhip = process.env.MAIZEN_WHIP !== '1';
    if (!nowhip && rigged && heroWas !== null && hero !== heroWas && whips++ % 2 === 0) Object.assign(c, { whip_deg: 10, whip_dur: 0.18, whip_dir: whips % 4 === 1 ? 'left' : 'right' });
    heroWas = hero;
    if (!nowhip && rigged && c.rig !== 'face' && c.rig !== 'close' && !c.punch) {
      const fright = Object.entries(s.actors ?? {}).filter(([id]) => id === hero).flatMap(([, a]) => a.act ?? []).find((x) => (x.face === 'surprise' || x.face === 'fear') && (x.t ?? 0) >= 0.1 && (x.t ?? 0) <= s.dur - 0.5);
      if (fright) Object.assign(c, { punch: 0.18, punch_t: fright.t });
    }
    s.cam = c;
  }
  const hasCellDoors = sc.setName === 'cellblock' || sc.setName === 'cellblock_open';
  for (const [k, s] of plan.shots.entries()) {
    const kept = s.props ?? [];
    // fix._scene_props: a scene thing moved by the animator (kind and old place to find it, new fields), gone from
    // beat `until` (0-based) on, when a hero has taken it in hand
    const scProps = sc.props.flatMap((p) => {
      const f = (fixes._scene_props ?? []).find((x) => x.kind === p.kind && (!x.was || x.was.every((v, j) => Math.abs(v - p.at[j]) < 1e-6)));
      if (!f) return [p];
      if (f.until !== undefined && (beatOf[k] ?? 0) >= f.until) return [];
      const { was, until, ...rest } = f;
      return [{ ...p, ...rest }];
    });
    s.props = [...kept, ...scProps, ...(hasCellDoors && !kept.some((p) => p.kind === 'cell_door') ? cellDoorsFor(doorsOf[k] ?? sc.doors) : [])];
    if (!s.continued) {
      const b = sc.beats[beatOf[k]];
      for (const bp of (b?.props ?? []).filter((x) => x.t0 !== undefined || x.t1 !== undefined || x.from !== undefined || x.into !== undefined)) {
        const m = (s.props ?? []).find((x) => x.kind === bp.kind && x.at.every((v, j) => Math.abs(v - bp.at[j]) < 1e-6));
        if (m) {
          for (const field of ['t0', 't1', 'from', 'into']) if (bp[field] !== undefined) m[field] = bp[field];
        }
      }
    }
  }
  plan._beatOf = beatOf;
  for (const a of sc.accept ?? []) beatOf.forEach((b, k) => { if (b === a.beat) plan.accept.push({ gap: a.who === '-' ? `${a.kind}@${k + 1}` : `${a.kind} ${a.who}@${k + 1}`, why: a.why }); });
  for (const a of fixes._accept ?? []) { if (!plan.accept.some((x) => x.gap === a.gap)) plan.accept.push(a); }
  for (const l of plan.lines ?? []) l.sub = false;
  plan.title = sc.title;
  if (sc.cut8) {
    // a part of one film: the prison was shown before every scene after the hook (the engine's field, 01.12.2026)
    if (sc.id !== 'm01') plan.shown = ['prison'];
    // every scene of the 8-minute cut ends with 1.5 s without words (the standard's «air»: a breath for the music
    // between scenes, the act breaks most of all; it also brings the cut nearer to its 8 minutes)
    const last = plan.shots[plan.shots.length - 1], ends = plan.shots.reduce((t, x) => t + x.dur, 0);
    // the end of the last line by the draft's measure (2.7 words a second, as the script's count), then 1.6 s of air
    const lineEnd = Math.max(0, ...(plan.lines ?? []).map((l) => l.t + Math.max(1, l.text.replace(/\[[^\]]*\]/g, '').split(/\s+/).filter(Boolean).length / 2.7)));
    const was = last?.dur ?? 0;
    if (last && sc.id !== 'm01') last.dur = Math.round((last.dur + Math.max(1.5, lineEnd + 2.3 - ends)) * 1000) / 1000;   // m01 is s01 word for word
    // the air is not a still frame (the standard's «pause» and «idle»): the hero of the shot looks round and back
    const hero = last?.cam?.on, ha = hero && last.actors?.[hero];
    // 03.12.2026, the owner: no look-rounds; the air is accepted as a pause in the script.
    // Off by default since 04.12; MAIZEN_LOOKROUND=1 brings it back
    if (process.env.MAIZEN_LOOKROUND === '1' && ha && last.dur - was > 1) (ha.act ??= []).push({ t: Math.round((was + 0.35) * 100) / 100, turn: 30, dur: 0.45 }, { t: Math.round((was + 1.1) * 100) / 100, turn: -30, dur: 0.45 });
    // the faces of Mikey's costumes: as the long film accepted them (film.py FILM_ACCEPT)
    for (const role of ['mikey_guard', 'mikey_prisoner']) if (Object.values(plan.cast ?? {}).some((c) => c.role === role)) plan.accept.push({ gap: `face art ${role}`, why: 'замечание к лицу sick (зелень на 79% кожи вместо 80%): родная улыбка Майки, лицо sick в серии не используется' });
  }
  return {
    plan,
    wanted: st.wanted.map((w) => ({ ...w, scene: sc.id, key: takeKey(w.voice, VOICE_MODEL.model, VOICE_MODEL.stability, VOICE_MODEL.similarity, w.text) })),
  };
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  // --script script-8min: the 8-minute cut (01.12.2026); the long script/ stays as it was
  const argv = process.argv.slice(2), si = argv.indexOf('--script');
  const scriptDir = si >= 0 ? argv.splice(si, 2)[1] : 'script';
  const ids = argv.find((x) => !x.startsWith('--'));
  const only = ids ? new Set(ids.split(',')) : null;
  const dir = path.join(EP, scriptDir);
  const files = fs.readdirSync(dir).filter((f) => f.endsWith('.txt')).sort();
  const takes = loadTakes();
  const wanted = [];
  let total = 0, n = 0;
  const list = [];
  for (const f of files.filter((x) => !x.startsWith('_'))) {
    for (const sc of parseScript(fs.readFileSync(path.join(dir, f), 'utf8'), path.join(dir, f))) {
      // the 8-minute cut is a film of parts like the beach: the studio redraws a changed part into its own folder and
      // joins the film by itself (studio/lib/rerender.mjs, join.mjs); the long version keeps the list of plans
      list.push(scriptDir === 'script' ? `scenes/${sc.id}/plan.json` : `file '${path.join(EP, 'scenes', sc.id, sc.id + '.mp4').split(path.sep).join('/')}'`);
      if (only && !only.has(sc.id)) continue;
      const { plan, wanted: w } = buildScene(sc, takes);
      const out = path.join(EP, 'scenes', sc.id);
      fs.mkdirSync(out, { recursive: true });
      const pf = path.join(out, 'plan.json'), text = JSON.stringify(plan, null, 1);
      if (!fs.existsSync(pf) || fs.readFileSync(pf, 'utf8') !== text) fs.writeFileSync(pf, text);
      const dur = plan.shots.reduce((t, s) => t + s.dur, 0);
      total += dur; n++;
      wanted.push(...w);
      console.log(`${sc.id}: ${plan.shots.length} планов, ${dur.toFixed(1)} с, реплик ${plan.lines.length}  ${sc.title}`);
    }
  }
  fs.mkdirSync(path.join(EP, 'scenes'), { recursive: true });
  fs.writeFileSync(path.join(EP, 'scenes', 'film-list.txt'), list.join('\n') + '\n');
  fs.mkdirSync(path.join(EP, 'voice'), { recursive: true });
  if (!only) fs.writeFileSync(path.join(EP, 'voice', 'wanted.json'), JSON.stringify(wanted, null, 1));
  console.log(`итого ${n} сцен, ${(total / 60).toFixed(1)} мин, реплик без дубля ${wanted.length}`);
}
