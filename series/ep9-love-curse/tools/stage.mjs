// Builds the scenes of video 9 (love curse, Daqueen) from series/ep9-love-curse/script/*.txt with the engine's stager:
// a copy of series/ep8-vampire/tools/stage.mjs (the same script format; the town of episode 1 and the outskirts zone of
// videos 9-10), with this video's cast, Eleven v4 keys, 1920x1080, listening `react` and the rules of the 8-minute cuts.
// What is this video's own:
// - the chickens CHK1-CHK3 are not heroes of the engine: models of cells a frame (chicken, chicken_step1/2, chicken_peck,
//   the beach's library), moved as props of the shot (as series/ep3-wolves did the wolves); a beat whose hero is a
//   chicken alone is shot by a point lens computed here;
// - the header's aura=JJ: pink sparkles round JJ in every beat he is in (the love curse's smell).
//
//   node series/ep9-love-curse/tools/stage.mjs [c01,c02]  -> series/ep9-love-curse/scenes/<id>/plan.json
//                                                            series/ep9-love-curse/scenes/film-list.txt (the film of parts)
//                                                            series/ep9-love-curse/voice/wanted.json (all scenes only)
import fs from 'node:fs';
import { withFix } from '../../tools/fixmerge.mjs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { execFileSync } from 'node:child_process';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SERIES = path.resolve(HERE, '..', '..');
// (MAIZEN_ENGINE: a trial of an engine branch stages the scenes with that copy's stager; nothing else reads it here)
const ENGINE = process.env.MAIZEN_ENGINE ? path.resolve(process.env.MAIZEN_ENGINE) : path.resolve(SERIES, '..', 'sancho-engine');
const EP = path.join(SERIES, 'ep9-love-curse');
const { Stage, takeKey } = await import(pathToUrl(path.join(ENGINE, 'packages/backends/own/src/stager.ts')));

function pathToUrl(p) { return 'file:///' + p.replace(/\\/g, '/'); }

export const CAST = {
  JJ: { role: 'jj', outfit: 1 }, MIK: { role: 'mikey', outfit: 1 }, MIKC: { role: 'mikey_charmed', outfit: 1 }, SIS: { role: 'jj_sister_dark', outfit: 1 },
  VIL: { role: 'villager_vendor', outfit: 1 }, VIL2: { role: 'villager', outfit: 1 }, VIL3: { role: 'villager', outfit: 1 }, VIL4: { role: 'villager', outfit: 1 }, VIL5: { role: 'villager', outfit: 1 }, MINER: { role: 'villager', outfit: 1 },
  FARM: { role: 'host', outfit: 1 }, COP: { role: 'guard', outfit: 1 }, WITCH: { role: 'witch', outfit: 1 },
};
// the voice of each speaker (our own voices, Qwen3-TTS, make-voices.py) and its colour of words
const VOICE = { jj: 'jj', mikey: 'mikey', sister: 'sister', villager: 'villager' };
export const SPEAKERS = {
  JJ: { color: '#5fc8ff', voice: VOICE.jj }, MIK: { color: '#9be15d', voice: VOICE.mikey }, MIKC: { color: '#ff8fc8', voice: VOICE.mikey }, SIS: { color: '#c88cff', voice: VOICE.sister },
  ...Object.fromEntries(['VIL', 'VIL2', 'VIL3', 'VIL4', 'VIL5', 'MINER', 'FARM', 'COP', 'WITCH'].map((k) => [k, { color: '#d8b48c', voice: VOICE.villager }])),
};
// the voices by ElevenLabs from 24.11.2026 (series/tools/voice-eleven.py); the Qwen takes were keyed «qwen3-tts-1.7b»
// model here is only part of the take key (the takes already ordered keep their keys); the takes themselves are ordered
// by series/tools/voice-eleven.py, with Eleven v4 since 25.11.2026 (the owner's decision)
export const VOICE_MODEL = { model: 'eleven_v4', stability: 0.5, similarity: 0.75 };
// the sister keeps her Qwen voice (the owner's pick of 24.11.2026: «sister_current_qwen»): her wanted lines name the
// key of her Qwen take (qwen), voice-eleven.py puts that take under the new key
// (plain gestures for everyone: the owner on video 10, 02.12, «персонажи балуются», fidgeting without a reason)
const STYLE = {};
const SND = path.join(SERIES, 'sounds').replace(/\\/g, '/');
// the folder of the voice takes: E:/ai-voice/work on the Windows PC, STUDIO_VOICE_DIR on another machine (as film.py)
const VOICE_ROOT = (process.env.STUDIO_VOICE_DIR || 'E:/ai-voice/work').replace(/\\/g, '/').replace(/\/$/, '');
// (the game's sounds of the series only: the engine's check `sound` takes nothing else; the panda sneeze is there too)
const sound = (name) => { const f = `${SND}/${name}.ogg`; return fs.existsSync(f) ? f : null; };

// JJ's front door: two leaves, props of the town (make-town.py, scenekit.py)
const DOOR_Z = -20 + (1.5 / 16) * 2.5;
const DOORS = [{ kind: 'jj_door_w', at: [-44.75, 0, +DOOR_Z.toFixed(4)] }, { kind: 'jj_door_e', at: [-40.25, 0, +DOOR_Z.toFixed(4)] }];

function doorsFor(state) {
  if (state === 'open') return [{ ...DOORS[0], yaw: 96 }, { ...DOORS[1], yaw: -96 }];
  if (state && typeof state === 'object') return [{ ...DOORS[0], to: [...DOORS[0].at], tm: state.burst, dur: 0.3, spin: 100, ease: 'pop' }, { ...DOORS[1], to: [...DOORS[1].at], tm: state.burst, dur: 0.3, spin: -100, ease: 'pop' }];
  return DOORS;
}
// sets of props a scene's header names (set=NAME): the dressing of a place every scene there shares. The wedding (the
// owner, #130 of 25.11.2026: «не сильно выглядит как свадебная церемония, нужно прям сильно украсить местность»): a
// second arch down the aisle, glowing lanterns on the altar, flowers and bouquets round the altar and along the aisle
const SETS = {
  // the new places of videos 9-10 (the outskirts zone, studio/PLACES.md): the scenes there name them; their dressing is the
  // world's own, nothing added yet
  mine: [], mine9: [], river: [], witch_out: [], witch_in: [],
};
// where the writer's local coordinates of a set stand in the world (studio/PLACES.md, «Места сценариста: сдвиг в мир»):
// a scene of the set is moved by its origin, no turn (the script's mine is the engineer's mine9)
const ORIGIN = { mine: [1160, 45], mine9: [1160, 45], river: [1250, 75], witch_out: [1100, -75], witch_in: [1100, -175] };
// the water of the outskirts (waist-deep wading: a hero with -2.5 as the 4th number of put), for the engine's checks
const PLACES9 = JSON.parse(fs.readFileSync(path.join(SERIES, 'world', 'town9-places.json'), 'utf8'));
/** a scene written in a set's own coordinates moved into the world (every point: put, walk, prop, set at, eye, look, gaze) */
function shiftScene(sc, [ox, oz]) {
  const p3 = (v) => (Array.isArray(v) && v.length >= 3 ? [v[0] + ox, v[1], v[2] + oz, ...v.slice(3)] : v);
  const p2 = (v) => (Array.isArray(v) && v.length >= 2 ? [v[0] + ox, v[1] + oz, ...v.slice(2)] : v);
  for (const v of Object.values(sc.put)) if (v !== 'off') v.place = p2(v.place);
  const prop = (q) => ({ ...q, at: p3(q.at), ...(q.to ? { to: p3(q.to) } : {}) });
  sc.props = sc.props.map(prop);
  for (const b of sc.beats) {
    if (b.props) b.props = b.props.map(prop);
    for (const k of ['eye', 'look']) if (b[k]) b[k] = p3(b[k]);
    if (b.gaze?.at) b.gaze = { at: b.gaze.at.length === 2 ? p2(b.gaze.at) : p3(b.gaze.at) };
    for (const v of Object.values(b.set ?? {})) if (v && v.place) v.place = p2(v.place);
    for (const xs of Object.values(b.acts ?? {})) for (const a of xs) if (a.walk) a.walk = a.walk.map(p2);
    for (const f of b.fx ?? []) if (Array.isArray(f.at)) f.at = f.at.length === 2 ? p2(f.at) : p3(f.at);
  }
  return sc;
}
SETS.wedding = [
    { kind: 'arch', at: [-111.25, 0, -6], yaw: 0, scale: 1 },
    { kind: 'glow_block', at: [-113.25, 2.5, -27], scale: 0.28 }, { kind: 'glow_block', at: [-109.25, 2.5, -27], scale: 0.28 },
    { kind: 'golden_block', at: [-111.25, 2.5, -27], scale: 0.2 },
    // behind the arch of the altar, a row by turns
    ...[-118, -115, -107.5, -104.5].map((x, i) => ({ kind: i % 2 ? 'bouquet_block' : 'flower_block', at: [x, 0, -34], scale: 0.9 })),
    // the edges of the place, out of the ways the heroes go
    ...[-31, -27].flatMap((z, i) => [{ kind: i % 2 ? 'bouquet_block' : 'flower_block', at: [-121, 0, z], scale: 0.9 }, { kind: i % 2 ? 'flower_block' : 'bouquet_block', at: [-101, 0, z], scale: 0.9 }]),
    // both sides of the far arch
    ...[-8.5, -3.5].flatMap((z, i) => [{ kind: i % 2 ? 'bouquet_block' : 'flower_block', at: [-117.5, 0, z], scale: 0.9 }, { kind: i % 2 ? 'flower_block' : 'bouquet_block', at: [-105, 0, z], scale: 0.9 }]),
];

// the lens of a beat changed by the fixer (fix.mjs): series/episode1/fix/<scene>.json, { beat index: { az, lens } }
/** The shots of the scene (1-based) an accept of a fix tool holds; null for one that names no place (the whole scene).
 *  A mark is named by the beat, never by the scene's shot number alone: a fit to the takes cuts a long line's beat in
 *  two, and every shot after it moves (26.11.2026, the trial fit: 2 of the 35 numbered marks landed on the beat next
 *  to theirs, 4 pointed past the end of their scene, that is at the first shot of the next scene of the film).
 *    { gap, beat, cut, cuts }   shot `cut` (0-based) of beat `beat` while the beat is cut in `cuts` shots as it was when
 *                               the mark was made; cut another way: every shot of the beat
 *    { gap: 'kind who@N' }      the older form, shot N of the scene: held while the scene has that shot, dropped past its end */
export function acceptShots(a, beatOf) {
  if (a.beat === undefined) { const m = /@(\d+)$/.exec(a.gap); return m ? (Number(m[1]) >= 1 && Number(m[1]) <= beatOf.length ? [Number(m[1])] : []) : null; }
  const shots = beatOf.flatMap((b, k) => (b === a.beat ? [k + 1] : []));
  return shots.length === a.cuts && a.cut < shots.length ? [shots[a.cut]] : shots;
}
/** A fix tool accepts gap `kind who` in shot `shot` (1-based) of the scene: written into the fixes by its beat. True when
 *  the mark is new (none of the fixes' marks of this gap holds the shot already). */
export function markAccept(fixes, beatOf, gap, shot, why) {
  const beat = beatOf[shot - 1];
  if (beat === undefined) return false;
  const list = (fixes._accept ??= []), shots = beatOf.flatMap((b, k) => (b === beat ? [k + 1] : []));
  if (list.some((x) => x.gap.replace(/@\d+$/, '') === gap && (acceptShots(x, beatOf) ?? [shot]).includes(shot))) return false;
  list.push({ gap, beat, cut: shots.indexOf(shot), cuts: shots.length, why });
  return true;
}
export function loadFixes(id) {
  // (MAIZEN_FIX_DIR: правки объективов из другой папки: пробы подбора ракурса не пишут в папку фильма)
  const f = path.join(process.env.MAIZEN_FIX_DIR || path.join(EP, 'fix'), `${id}.json`);
  return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {};
}

// ---------------------------------------------------------------- the takes recorded so far
const TAKES_DIR = path.join(EP, 'voice', 'takes');
function loadTakes() {
  const f = path.join(EP, 'voice', 'takes.json');
  return fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : {};
}

// ---------------------------------------------------------------- parsing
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
      sc = { id: parts[0], title: parts[1] ?? '', ...(o.set ? { set: o.set } : {}), ...(o.aura ? { aura: String(o.aura).split(',') } : {}), light: o.light ?? 'blocky-plain', music: o.music ?? null, doors: o.doors ?? 'closed', ground: o.ground ?? (o.light === 'blocky-pink' ? 'quartz_block_top' : null), cast: [], put: {}, props: [...(SETS[o.set] ?? [])], beats: [], where, ...(o.ambient ? { ambient: o.ambient } : {}) };
      if (o.set && !SETS[o.set]) throw new Error(`${where}: набора «${o.set}» нет (есть: ${Object.keys(SETS).join(', ')})`);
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
    // accept KIND ID BEAT(1-based) why...: a gap that is meant, named by the beat (its first shot); ID `-` for a gap of
    // the shot itself (empty)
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
  for (const sc of scenes) if (sc.set && ORIGIN[sc.set]) shiftScene(sc, ORIGIN[sc.set]);
  return scenes;
}

const CELL_SCALE = { minecart: 0.1 };
/** the record of a thing set on the ground, where the library keeps one beside the record for the hands (town-lib-extras.py) */
const SET_KIND = { cake: 'cake_set' };
function propOf(tok0) {
  // kind x,y,z [yaw] [scale] [to=x,y,z tm= dur= spin= arc= ease= t0= t1=]
  const { o, rest } = kv(tok0);
  const [kind, at, yaw, scale] = rest;
  const p = vec(at);
  const pr = { kind, at: [p[0], p[1], p[2]], ...(yaw !== undefined ? { yaw: num(yaw) } : {}), ...(scale !== undefined ? { scale: num(scale) } : {}) };
  for (const k of ['to', 'tm', 'dur', 'spin', 'arc', 'ease', 't0', 't1']) if (o[k] !== undefined) pr[k] = o[k];
  // (a thing whose record is turned for the hands that carry it has another record to stand on the ground: the cake of
  // the library is level on the forearms and on its edge when set down; one that flies keeps the carried record)
  if (SET_KIND[pr.kind] && pr.to === undefined) pr.kind = SET_KIND[pr.kind];
  if (pr.spin !== undefined && !pr.to) pr.to = [...pr.at];
  // (a model of cells of a texel, the engineer's minecart: the script's scale 1 is the game's size, 1/16 of its cells;
  // the cart is drawn 1.6 times the game's so two heroes crouch in it (5 by 4 studs, walls 2.5 high), and its long side
  // goes along the rails of mine9 (x): the script's yaw 90 named the rails, the model's long side is along x at 0)
  if (CELL_SCALE[pr.kind]) pr.scale = (pr.scale ?? 1) * CELL_SCALE[pr.kind];
  if (pr.kind === 'minecart') pr.yaw = (pr.yaw ?? 90) - 90;
  return pr;
}

/** the length of a take (a PCM wav: its data chunk over the byte rate), null without one */
function wavSeconds(f) {
  try {
    if (!f || !fs.existsSync(f)) return null;
    const b = fs.readFileSync(f), rate = b.readUInt32LE(28);
    for (let o = 12; o + 8 <= b.length;) { const id = b.toString('ascii', o, o + 4), n = b.readUInt32LE(o + 4); if (id === 'data') return n / rate; o += 8 + n + (n % 2); }
  } catch { /* not a wav */ }
  return null;
}

function addAct(b, who, act) { (b.acts ??= {})[who] ??= []; b.acts[who].push(act); }

function clause(b, c, where) {
  // a line: «A: text» or «A@0.4: text»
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
      case 'fx': { const f = { type: w1, on: more[0] ?? b.on, t, ...o }; (b.fx ??= []).push(f); continue; }
      case 'snd': { const f = sound(w1); if (!f) { console.warn(`${where}: звука ${w1} нет, пропущен`); continue; } b.snd ??= []; b.snd.push([t, f, more[0] !== undefined ? Number(more[0]) : -6]); continue; }
      case 'doors': { b.doors = w1 === 'burst' ? { burst: t } : w1; continue; }
      case 'set': { if (more[0] === 'off') { (b.set ??= {})[w1] = null; continue; } const s = {}; for (const [k, v] of Object.entries(o)) { if (k === 'at') s.place = Array.isArray(v) ? v : [v]; else s[k] = v; } (b.set ??= {})[w1] = { ...(b.set?.[w1] ?? {}), ...s }; continue; }
      case 'cam': { b.cam = { ...(b.cam ?? {}), ...o }; continue; }
      case 'gaze': { b.gaze = /^[A-Z]/.test(w1) ? { on: w1 } : { at: vec(w1) }; continue; }
      case 'touch': { const tt = { kind: w1, who: more[0], to: more[1], at: t, ...o }; b.touch = [...(Array.isArray(b.touch) ? b.touch : b.touch ? [b.touch] : []), tt]; continue; }
      case 'tag': { (b.tag ??= []).push([Number(w1), Number(more[0]), more.slice(1).join(' ')]); continue; }
      case 'light': { b.light = w1; continue; }
      case 'prop': { (b.props ??= []).push(propOf(tok.filter((x) => !x.startsWith('@')).slice(1))); continue; }
    }
    // an action of an actor
    const who = w0, verb = w1;
    if (!/^[A-Z][A-Z0-9]*$/.test(who)) throw new Error(`${where}: не понял «${part}»`);
    switch (verb) {
      case 'walk': {
        const pts = more.filter((x) => /,/.test(x)).map(vec), run = more.includes('run');
        addAct(b, who, { t, walk: pts, ...(o.dur !== undefined ? { dur: o.dur } : {}), ...(run ? { gait: 'run' } : {}) });
        continue;
      }
      // (the owner, #131 of 25.11.2026: «движение конечностей чуть лагает»: without a length the core blended a pose in
      // 0.22 s easing out, arms flew up in two frames; the script's poses blend as the stager's own gestures do)
      case 'pose': addAct(b, who, { t, pose: more[0], dur: 0.35, ease: 'smooth', ...o }); continue;
      case 'face': addAct(b, who, { t, face: more[0] }); continue;
      case 'turn': addAct(b, who, { t, turn: Number(more[0]), dur: o.dur ?? 0.35 }); continue;
      case 'lift': addAct(b, who, { t, lift: Number(more[0]), ...(o.dur !== undefined ? { dur: o.dur } : {}) }); continue;
      case 'move': addAct(b, who, { t, move: vec(more[0]), dur: o.dur ?? 0.4 }); continue;
      case 'wave': addAct(b, who, { t, cycle: 'wave', cdur: o.dur ?? 1.2 }); continue;
      case 'shake': addAct(b, who, { t, cycle: 'shake', cdur: o.dur ?? 1.0 }); continue;
      case 'tip': addAct(b, who, { t, tip: Number(more[0]), dur: o.dur ?? 0.3 }); continue;
      case 'grow': addAct(b, who, { t, grow: Number(more[0]) }); continue;
      case 'snore': addAct(b, who, { t, do: 'snore', ...(o.lying ? { lying: true } : {}) }); continue;
      case 'eyes': addAct(b, who, { t, eyes: more[0] }); continue;
      // (a block in a fist is at least 0.82 studs, as an item in the game's hand: the standard's rule `held`)
      case 'hold': { const h = { kind: more[0], hand: o.hand ?? 'Right', ...(o.scale !== undefined ? { scale: Math.max(o.scale, more[0] === 'cake' ? o.scale : 0.34) } : {}) }; b.set ??= {}; b.set[who] = { ...(b.set[who] ?? {}), props: [h] }; continue; }
      case 'drop': { b.set ??= {}; b.set[who] = { ...(b.set[who] ?? {}), props: [] }; continue; }
    }
    throw new Error(`${where}: действие «${verb}» не знаю`);
  }
}


// ---------------------------------------------------------------- the chickens (creatures of cells, props of the shot)
const MOBS = { CHK1: { kind: 'chicken' }, CHK2: { kind: 'chicken' }, CHK3: { kind: 'chicken' } };
const isMob = (id) => !!MOBS[id];
const CHICK = { scale: 1 / 16, head: (12 * 2.5) / 16, speed: [3, 6.5], frames: ['stand', 'peck', 'step1', 'step2', 'flap1', 'flap2'] };
// a chicken's stride in eight poses (the legs 30, 15, 0, -15, -30, -15, 0, 15 degrees, 20 poses a second) instead of a swap between two
// at 5 Hz, 60 degrees a jump: the owner's «куры лагают» (9 Dec 2026); qa and qb are made by series/tools/mob_blend_frames.py
const STRIDE = ['step1', 'qa', 'stand', 'qb', 'step2', 'qb', 'stand', 'qa'];
// (the walking frames carry the body one cell higher than the standing one, the engine sets a prop on its lowest row: the standing pose of the stride is lifted that cell, 2.5 units of the mesh)
const LIFT = 2.5 * CHICK.scale;
const frameOf = (p) => { const n = String(p ?? 'stand').replace(/^chicken_/, ''); return CHICK.frames.includes(n) ? n : 'stand'; };
const R = Math.PI / 180, r3 = (v) => Math.round(v * 1000) / 1000;
const yawOf = (dx, dz) => Math.atan2(-dx, -dz) / R;
const lerp = (a, b, k) => a.map((v, i) => v + (b[i] - v) * k);
/** The segments of a chicken in a beat ({ kind, a, b, t0, t1, yaw, spin } in beat seconds); its state moves on. */
function mobSegments(st, acts) {
  const out = [];
  let c = 0;
  const here = () => [st.x, 0, st.z];
  const seg = (t0, t1, frame, a, b, spin = 0, yaw = st.yaw) => { if (t1 > t0 + 1e-6) out.push({ kind: frame === 'stand' ? 'chicken' : `chicken_${frame}`, a, b, t0, t1, yaw, spin }); };
  for (const e of [...acts].sort((p, q) => (p.t ?? 0) - (q.t ?? 0))) {
    const t = Math.max(e.t ?? 0, c);
    if (t > c) seg(c, t, st.frame, here(), here());
    c = t;
    if (e.pose) { st.frame = frameOf(e.pose); continue; }
    if (e.turn !== undefined) { const d = e.dur ?? 0.35; seg(c, c + d, st.frame, here(), here(), e.turn); st.yaw += e.turn; c += d; continue; }
    if (e.walk) {
      const run = e.gait === 'run', pts = [[st.x, st.z], ...e.walk.map((q) => [q[0], q[1]])];
      const lens = pts.slice(1).map((q, i) => Math.hypot(q[0] - pts[i][0], q[1] - pts[i][1])), total = lens.reduce((s, x) => s + x, 0);
      if (total < 1e-3) continue;
      const dur = e.dur ?? Math.max(0.4, total / CHICK.speed[run ? 1 : 0]), step = (run ? 0.24 : 0.4) / STRIDE.length;
      let tt = c, k = 0;
      for (let i = 1; i < pts.length; i++) {
        const sd = (dur * lens[i - 1]) / total, yaw = yawOf(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]), n = Math.max(1, Math.round(sd / step));
        for (let j = 0; j < n; j++) {
          const a = lerp(pts[i - 1], pts[i], j / n), b = lerp(pts[i - 1], pts[i], (j + 1) / n);
          const f = STRIDE[k++ % STRIDE.length], up = f === 'stand' ? LIFT : 0;
          seg(tt, tt + sd / n, f, [a[0], up, a[1]], [b[0], up, b[1]], 0, yaw);
          tt += sd / n;
        }
        st.yaw = yaw;
      }
      st.x = pts[pts.length - 1][0]; st.z = pts[pts.length - 1][1]; st.frame = 'stand'; c = tt; continue;
    }
    if (e.lift !== undefined) { const d = e.dur ?? 0.5, up = [st.x, Math.abs(e.lift) || 1, st.z]; seg(c, c + d / 2, 'flap1', here(), up); seg(c + d / 2, c + d, 'flap2', up, here()); c += d; continue; }
    // a face, the eyes: a creature of cells has none
  }
  seg(c, Infinity, st.frame, here(), here());
  return out;
}
const MOB_LENS = { face: 3, close: 4, medium: 6.5, full: 9, wide: 14, low: 6, high: 9 };

// ---------------------------------------------------------------- building
/** `opts.fixes`: the fixes of the scene instead of those of its file (the freeze of the lenses builds with and without).
 *  `opts.listen`: how a hero listens (the engine's stager): `react` answers the end of a line with one short pose and
 *  stands, without the loop of poses (videos 3-5, the owner on the wedding film, 27.11.2026). Episode 1 is out with the
 *  loop: its builds do not ask, and its plans stay as they are. */
export function buildScene(sc, takes, opts = {}) {
  const heroes = sc.cast.filter((id) => !isMob(id));
  const cast = Object.fromEntries(heroes.map((id) => { if (!CAST[id]) throw new Error(`${sc.where}: героя ${id} нет в CAST`); return [id, CAST[id]]; }));
  const speakers = Object.fromEntries(heroes.map((id) => [id, SPEAKERS[id]]));
  const st = new Stage({
    id: `ep9-${sc.id}`, fps: 30, width: 1920, height: 1080, cast, speakers,
    voice: VOICE_MODEL, take: (k) => takes[k] ?? null, sound,
    // (flat_items: a book, a letter, a flower, a potion, an ingot in a hand face the lens, not their edge: the sheets of
    // the draft, 26.11.2026, «в руке не понятно что»; the engine does it for a plan that asks. The coordinator's word:
    // the whole of episode 1)
    life: true, steps: { look: 'reference' }, flat_items: 'lens', gestures: Object.fromEntries(heroes.map((id) => [id, STYLE[id] ?? 'plain'])),
    // (a line longer than 2.0 s is cut by a second angle (2.0 s, not 2.6: the film's median shot was 2.0 s, the standard's 1.8)
    rules: true, motion: 1, swing: 6, breath: 0.42, lineAt: 0.18, split: 2.0, listen: opts.listen ?? 'react', ...((opts.fixes ?? loadFixes(sc.id))._noIntercut ? { intercut: false } : {}),
  });
  const standing = {};
  const mob = {}, segsOf = [];
  // (a fix may move where a hero stands at the start: { _put: { JJ: [x, z, yaw] } }, the script's place hit a wall)
  const puts = (opts.fixes ?? loadFixes(sc.id))._put ?? {};
  sc = { ...sc, put: { ...sc.put, ...Object.fromEntries(Object.entries(puts).filter(([id]) => sc.put[id] && sc.put[id] !== 'off').map(([id, p]) => [id, { ...sc.put[id], place: [p[0], p[1], p[2] ?? sc.put[id].place[2], ...(p[3] !== undefined ? [p[3]] : sc.put[id].place[3] !== undefined ? [sc.put[id].place[3]] : [])] }])) } };
  for (const id of sc.cast) {
    if (!sc.put[id]) throw new Error(`${sc.where}: у ${id} нет строки put`);
    if (isMob(id)) { const p = sc.put[id]; if (p !== 'off') mob[id] = { x: p.place[0], z: p.place[1], yaw: p.place[2] ?? 0, frame: frameOf(p.pose) }; continue; }
    if (sc.put[id] !== 'off') standing[id] = sc.put[id];
  }
  // the block the place crumbles into under a landing or a run (the pink house's floor is quartz, the town's is dirt)
  // (the square is paved with stone bricks: a scene whose heroes stand on it crumbles into those)
  const xs = Object.values(standing).map((p) => p.place[0]);
  const onSquare = xs.length && xs.every((x) => x > -150 && x < -66);
  const ground = sc.ground ?? (onSquare ? 'stone_bricks' : null);
  // (ambient=petals: the game's petals in the air of every shot of the scene)
  // (a fix may light the scene another way: { _light: 'blocky-plain' }: the owner on video 10, 02.12, «слишком тёмные
  // сцены»; the wood and the witch's hut under golden light came out at a third of the day scenes' brightness)
  st.scene([0, 0, 0, 0], standing, (opts.fixes ?? loadFixes(sc.id))._light ?? sc.light, { ...(ground ? { ground } : {}), ...(sc.ambient ? { ambient: { fx: { type: sc.ambient, rate: 7 } } } : {}) });
  st.step('1');
  const fixes = opts.fixes ?? loadFixes(sc.id), beatOf = [], doorsOf = [];
  let doorState = sc.doors;
  for (const [i, b0] of sc.beats.entries()) {
    // (a beat the script shoots by its own point lens keeps it: the fixer's lens tries are for the recipe lenses)
    const fx0 = { ...(fixes[i] ?? {}) };
    if (b0.lens === 'point') { for (const k of ['lens', 'az', 'cut', 'amount', 'move']) delete fx0[k]; fx0.cut = false; }   // (one angle: the stager would split a long line into a recipe close-up)
    const { where, doors, wake, _try, lensFor, crowd, ...beat } = withFix(b0, fx0, (t) => console.warn(`${sc.id} такт ${i}: ${t}`));
    // (a decision of the rules of faces taken for another lens than the beat has now is stale: the lens was changed since)
    if (lensFor !== undefined && lensFor !== beat.lens) delete beat.lensRule;
    // the chickens: their acts become segments of props, their effects stand at their heads, a beat of chickens alone is
    // shot by a point lens before their heads
    {
      const segs = [];
      if (isMob(beat.on) && mob[beat.on]) {
        const s = mob[beat.on], d = MOB_LENS[beat.lens] ?? 6.5, yaw = (s.yaw + (beat.az ?? 25)) * R;
        const others = (beat.cast ?? []).filter((x) => !isMob(x));
        if (!others.length) Object.assign(beat, { lens: 'point', eye: [r3(s.x - Math.sin(yaw) * d), r3(beat.lens === 'high' ? d * 0.8 : 1.6 + d * 0.12), r3(s.z - Math.cos(yaw) * d)], look: [r3(s.x), 0.9, r3(s.z)], fov: 45, cut: false, auto: false });
        beat.on = others[0] ?? heroes.find((x) => standing[x]) ?? heroes[0];
      }
      if (beat.cast) beat.cast = beat.cast.filter((x) => !isMob(x));
      for (const f of beat.fx ?? []) if (isMob(f.on) && mob[f.on]) { const s = mob[f.on]; f.at = [r3(s.x), r3(CHICK.head * 0.9), r3(s.z)]; f.on = beat.on; }
      if (beat.gaze?.on && isMob(beat.gaze.on) && mob[beat.gaze.on]) { const s = mob[beat.gaze.on]; beat.gaze = { at: [s.x, CHICK.head, s.z] }; }
      for (const id of Object.keys(mob)) segs.push(...mobSegments(mob[id], beat.acts?.[id] ?? []));
      if (beat.acts) beat.acts = Object.fromEntries(Object.entries(beat.acts).filter(([k]) => !isMob(k)));
      segsOf[i] = segs;
    }
    // the love curse's smell: pink sparkles round JJ in every beat he is in (the header's aura=JJ)
    for (const who of sc.aura ?? []) {
      if (!standing[who] || (beat.cast && !beat.cast.includes(who) && beat.on !== who) || beat.set?.[who] === null) continue;
      (beat.fx ??= []).push({ type: 'sparkles', on: who, t: 0.05, color: [255, 120, 200] });
    }
    // a hero that would stand idle in the shot (the check `idle`) bobs once, then shifts its weight (fix.mjs)
    // (the checks idle and frozen): a bob of the body at every moment named
    if (wake) {
      beat.acts = { ...(beat.acts ?? {}) };
      for (const [who, ts] of Object.entries(wake)) {
        const moves = [];
        for (const [k, t] of [ts].flat().entries()) {
          // (a turn on the spot is not motion to the check and drags the feet: bobs only, of two heights by turns)
          moves.push({ t, lift: k % 2 === 0 ? 0.16 : 0.12, dur: 0.35 }, { t: t + 0.85, lift: 0.1, dur: 0.3 });
        }
        beat.acts[who] = [...(beat.acts[who] ?? []), ...moves];
      }
    }
    if (doors) doorState = doors;
    // a shot without a line (the owner, 25.11.2026: a third less speech, more action) still holds a reaction with its
    // sound (the standard's rule `empty`): a face or close shot lasts a reaction (1.0 s), and a beat with no sound of
    // its own gets a note of the game by the mood of its first face, at the moment of its first face or pose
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
    // who listens looks at who speaks (the standard's rule gaze), unless the beat walks or names its own look
    const walks = Object.values(beat.acts ?? {}).some((xs) => xs.some((x) => x.walk || x.move));
    if (beat.say && !beat.gaze && !walks && !beat.touch) beat.gaze = { on: beat.say.who };
    // (a beat that walks: who stands still turns to the speaker all the same, who walks goes on its way; the owner of
    // 25.11.2026: «персонажи всё время смотрят не в ту сторону»)
    else if (beat.say && !beat.gaze && !beat.touch) {
      const goers = new Set(Object.entries(beat.acts ?? {}).filter(([, xs]) => xs.some((x) => x.walk || x.move)).map(([k]) => k));
      const names = beat.cast ? [beat.on, ...beat.cast] : [...st.actors.keys()];
      const who = names.filter((x) => x !== beat.say.who && !goers.has(x) && !(beat.set && beat.set[x] === null));
      if (who.length && st.actors.has(beat.say.who)) beat.gaze = { on: beat.say.who, who };
    }
    // (a face or close lens on a hero whose own pose throws the arms up or out: the arms come at the lens and cover a
    // quarter to a half of the frame, the engineer's check «lens», 01.12; such a beat opens one step wider)
    if (beat.lens === 'face' || beat.lens === 'close') {
      const BIG = /^(scared_hands_up|scream_arms_up|cheer_arms_up|power_spread|throw_up_r|hands_up_small|point_laugh|pull_back|push_hands|angry_fists|hug|open_palms_explain|cop_stop|eat_bite|hold_up_trophy|laugh_bend|jolt_startle|wave_hi)$/;
      const own = (beat.acts?.[beat.on] ?? []).some((x) => x.pose && BIG.test(x.pose)) || BIG.test(beat.set?.[beat.on]?.pose ?? '');
      if (own) beat.lens = beat.lens === 'face' ? 'close' : 'medium';
    }
    // the 8-minute cut: the first line of a beat starts at most 0.15 s after the cut (the standard's «late»: up to 0.2)
    if (beat.say && (beat.say.t ?? 0) > 0.15) beat.say = { ...beat.say, t: 0.15 };
    // ... and a scene opens on the place: the first beat a wide shot of 2.2 s at least (the hook v01 opens on its own)
    // (inside JJ's room, x -52.5..-35, z -38..-20, a wide lens stands in the walls: the opener is the room from its
    // corner by the window, the eye episode 1 used there, s01 and s05, looking at the middle of the heroes)
    if (i === 0 && sc.id !== 'c01' && beat.lens !== 'point') {
      const pts = Object.values(standing).map((p) => p.place);
      const room = pts.length && pts.every(([x, z]) => x > -52.5 && x < -35 && z > -38 && z < -20);
      if (room) {
        const cx = pts.reduce((t, p) => t + p[0], 0) / pts.length, cz = pts.reduce((t, p) => t + p[1], 0) / pts.length;
        Object.assign(beat, { lens: 'point', eye: [-36.8, 5.6, -36.2], look: [cx, 3.2, cz], fov: 58, cut: false, auto: false });
      } else { beat.lens = 'wide'; beat.cut = false; }
      if (!(beat.dur >= 2.2)) beat.dur = 2.2;
    }
    // a talk cut like the references' (the coordinator, 02.12, on c04: «Майки один средним планом 12 с почти одинаковых
    // кадров»): in a scene that asks (_intercut), a line held by one speaker longer than 3.6 s is cut about every 1.8 s
    // to the nearest listener (a reaction), to a full shot with both and back to the speaker
    if (fixes._intercut && beat.say && !beat.cut && beat.lens !== 'point' && !(fixes[i]?.cut === false)) {
      const who = beat.say.who, key = takeKey(SPEAKERS[who]?.voice, VOICE_MODEL.model, VOICE_MODEL.stability, VOICE_MODEL.similarity, beat.say.text);
      const len = takes?.[key]?.seconds ?? 0;
      const posOf = (id) => st.actors.get(id)?.place ?? standing[id]?.place;
      const talkers = new Set(sc.beats.flatMap((x) => [x.say?.who, ...(x.more ?? []).map((m) => m.who)]).filter(Boolean));
      const me = posOf(who);
      const others = me ? heroes.filter((id) => id !== who && standing[id] && !(beat.set && beat.set[id] === null)).map((id) => ({ id, p: posOf(id) })).filter((x) => x.p && Math.hypot(x.p[0] - me[0], x.p[1] - me[1]) < 14).sort((a, b) => (talkers.has(b.id) - talkers.has(a.id)) || Math.hypot(a.p[0] - me[0], a.p[1] - me[1]) - Math.hypot(b.p[0] - me[0], b.p[1] - me[1])) : [];
      // (the listener of a talk is one who talks in the scene too, the nearest of them; a villager standing nearer is not)
      // (the hero already held the frame by the shots before: their time counts too, the beats of one hero in a row)
      let run = 0;
      for (let k = st.shots.length - 1; k >= 0 && st.shots[k].cam?.on === who; k--) run += st.shots[k].dur;
      if (others.length) {
        // (the lenses of the cut stand by where the two are, not by a side of a body's turn: the listener's face is seen
        // from the speaker's side a little aside, the speaker's from the listener's, the full shot from aside of the
        // line between them far enough for both whole; all on one side of that line. The coordinator, 02.12: a reaction
        // shot from the back of the head is no reaction, a full shot that cuts a hero by the edge is no full shot)
        const ear = others[0].id, L = others[0].p, n = Math.max(2, Math.ceil(len / 1.8)), side = fixes._intercutSide ?? 1;
        const dx = me[0] - L[0], dz = me[1] - L[1], d = Math.hypot(dx, dz) || 1, ux = dx / d, uz = dz / d, px = -uz * side, pz = ux * side;
        // (the head of a hero sitting, kneeling or crouching is lower: the lens aimed at a standing head cut it off at
        // the bottom, c29 in Blender, 03.12)
        const low = (id) => (/^(sit|kneel|crouch|duck)/.test(beat.set?.[id]?.pose ?? st.actors.get(id)?.pose ?? '') ? 1.8 : 0);
        const shot = (A, B, id) => ({ lens: 'point', eye: [r3(A[0] + (B[0] - A[0]) / d * Math.min(2.8, d * 0.6) + px * 1.3), 4.4 - low(id), r3(A[1] + (B[1] - A[1]) / d * Math.min(2.8, d * 0.6) + pz * 1.3)], look: [r3(A[0]), 4.0 - low(id), r3(A[1])], fov: 40 });
        // (the full shot near enough for both from the knees: the coordinator on c21, «герои мелкие в пустой комнате»)
        const mid = [(me[0] + L[0]) / 2, (me[1] + L[1]) / 2], back = d * 0.8 + 3.5;
        const full = { lens: 'point', eye: [r3(mid[0] + px * back), 4.4, r3(mid[1] + pz * back)], look: [r3(mid[0]), 2.8, r3(mid[1])], fov: 55 };
        const pattern = [{ on: ear, ...shot(L, me, ear) }, { on: who, ...full }, { on: who, ...shot(me, L, who) }];
        // (a talk beat on a face, close or medium lens is shot from the partner's side, its own lens too: the recipe's side
        // is reckoned from the body, and a hero turned to the partner by the head showed the back of the head, c21)
        if (/^(face|close|medium)$/.test(beat.lens) && !fixes[i]?.eye && !(fixes._keepLens ?? []).includes(i + 1)) Object.assign(beat, shot(me, L, who), { auto: false });
        if (len > 3.6 || (run + len > 4.0 && len > 1.4)) {
          beat.cut = Array.from({ length: n - 1 }, (_, k) => pattern[k % pattern.length]);
          if (beat.cast && !beat.cast.includes(ear)) beat.cast = [...beat.cast, ear];
        }
      }
    }
    const before = st.shots.length;
    try { st.beat(beat); } catch (e) { throw new Error(`${where}: ${e.message}`); }
    for (let k = before; k < st.shots.length; k++) { beatOf[k] = i; doorsOf[k] = doorState; }
    if (doorState && typeof doorState === 'object') doorState = 'open';
  }
  const plan = st.plan({ cues: [], sources: { game: SND, voice: `${VOICE_ROOT}/ep9` } }, []);
  // the cuts livelier (the owner, #20: «рывок камеры, наезд или облёт на склейке»): where the hero of the frame changes,
  // every other such cut comes in with a short whip of the lens (10 degrees settling in 0.22 s, by turns from the left
  // and the right); a face that turns to surprise or fear in a medium or wider shot gets a quick push in at that moment
  // (off since 03.12.2026, the owner on the Takuto reference: a static lens and a cut, no whip and no push on a face;
  // MAIZEN_WHIP=1 brings the old cuts back; as videos 8 and 10)
  let heroWas = null, whips = 0;
  if (process.env.MAIZEN_WHIP === '1') for (const s of plan.shots) {
    const c = s.cam ?? {}, hero = c.on ?? null, rigged = c.rig !== undefined;
    if (rigged && heroWas !== null && hero !== heroWas && whips++ % 2 === 0) Object.assign(c, { whip_deg: 10, whip_dur: 0.22, whip_dir: whips % 4 === 1 ? 'left' : 'right' });
    heroWas = hero;
    if (rigged && c.rig !== 'face' && c.rig !== 'close' && !c.punch) {
      const fright = Object.entries(s.actors ?? {}).filter(([id]) => id === hero).flatMap(([, a]) => a.act ?? []).find((x) => (x.face === 'surprise' || x.face === 'fear') && (x.t ?? 0) >= 0.1 && (x.t ?? 0) <= s.dur - 0.5);
      if (fright) Object.assign(c, { punch: 0.18, punch_t: fright.t });
    }
    s.cam = c;
  }
  // the doors of JJ's house and the props of the place stand in every shot; no words on the screen (the owner)
  for (const [k, s] of plan.shots.entries()) {
    const kept = s.props ?? [];
    s.props = [...kept, ...sc.props, ...(kept.some((p) => String(p.kind).startsWith('jj_door')) ? [] : doorsFor(doorsOf[k] ?? sc.doors))];
  }
  // the stager keeps a prop's way but not its time of showing (t0, t1): a thrown potion must vanish when it hits
  for (const [k, sh] of plan.shots.entries()) {
    const b = sc.beats[beatOf[k]];
    for (const bp of (b?.props ?? []).filter((x) => x.t0 !== undefined || x.t1 !== undefined)) {
      const m = (sh.props ?? []).find((x) => x.kind === bp.kind && x.at.every((v, j) => Math.abs(v - bp.at[j]) < 1e-6));
      if (m) { if (bp.t0 !== undefined) m.t0 = bp.t0; if (bp.t1 !== undefined) m.t1 = bp.t1; }
    }
  }
  plan._beatOf = beatOf;
  // the chickens' segments cut into the shots of their beat
  {
    let t = 0;
    const shotT = plan.shots.map((s) => { const a = t; t += s.dur; return a; }), beatStart = {};
    plan.shots.forEach((s, k) => { if (beatStart[beatOf[k]] === undefined) beatStart[beatOf[k]] = shotT[k]; });
    plan.shots.forEach((s, k) => {
      const i = beatOf[k], o = shotT[k] - beatStart[i], d = s.dur, add = [];
      for (const g of segsOf[i] ?? []) {
        const a0 = Math.max(g.t0, o), a1 = Math.min(g.t1, o + d);
        if (a1 <= a0 + 1e-4) continue;
        const fin = Number.isFinite(g.t1), span = fin ? g.t1 - g.t0 : 1, k0 = fin ? (a0 - g.t0) / span : 0, k1 = fin ? (a1 - g.t0) / span : 0;
        const p0 = lerp(g.a, g.b, k0), p1 = lerp(g.a, g.b, k1), spin = g.spin * (k1 - k0);
        const moving = Math.hypot(p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]) > 1e-4 || Math.abs(spin) > 1e-3;
        const pr = { kind: g.kind, at: p0.map(r3), yaw: r3(g.yaw + g.spin * k0), scale: CHICK.scale };
        if (moving) Object.assign(pr, { to: p1.map(r3), tm: r3(a0 - o), dur: r3(a1 - a0), ease: 'linear', ...(Math.abs(spin) > 1e-3 ? { spin: r3(spin) } : {}) });
        if (a0 - o > 1e-3) pr.t0 = r3(a0 - o);
        if (a1 < o + d - 1e-3) pr.t1 = r3(a1 - o);
        add.push(pr);
      }
      if (add.length) s.props = [...(s.props ?? []), ...add];
    });
  }
  // a tag of a beat is timed by the script's seconds; a take shorter than the script guessed would lay the next tag
  // over it: one caption ends where the next begins
  const caps = [...(plan.captions ?? [])].sort((p, q) => p.t0 - q.t0);
  for (let k = 0; k + 1 < caps.length; k++) if (caps[k].t1 > caps[k + 1].t0 - 0.04) caps[k].t1 = Math.round((caps[k + 1].t0 - 0.04) * 1000) / 1000;
  for (const a of fixes._accept ?? []) { const shots = acceptShots(a, beatOf), gap = a.gap.replace(/@\d+$/, ''); if (!shots) plan.accept.push({ gap: a.gap, why: a.why }); else for (const n of shots) plan.accept.push({ gap: `${gap}@${n}`, why: a.why }); }
  for (const a of sc.accept ?? []) beatOf.forEach((b, k) => { if (b === a.beat) plan.accept.push({ gap: a.who === '-' ? `${a.kind}@${k + 1}` : `${a.kind} ${a.who}@${k + 1}`, why: a.why }); });
  for (const l of plan.lines ?? []) l.sub = false;
  // a sneeze is the game's sound, never a voice (the manager on the beach, #184: «звук чихания не реалистичен»): a take that
  // opens with a sneeze word plays from the words after it (a cut in the take's own pause, by its alignment), and the
  // game's panda sneeze sounds at the line's start; a line that is a sneeze alone is cut from the beat by the fixes (say null)
  const SNEEZE = sound('mob/panda/sneeze');
  for (const l of plan.lines ?? []) {
    const m = /^\s*(?:\[[^\]]*\]\s*)?(a+c+h+o+!+)\s+(.+)$/i.exec(l.text);
    if (!m || !l.voice || !takes) continue;
    const tk = Object.values(takes).find((x) => x.file === l.voice), al = tk?.alignment;
    if (!al) continue;
    const s = al.characters.join(''), i = s.indexOf(m[2]), j = s.indexOf(m[1]);
    if (i < 0 || j < 0) continue;
    const cut = Math.round(((al.ends[j + m[1].length - 1] + al.starts[i]) / 2) * 1000) / 1000;
    const out = l.voice.replace(/\.wav$/, '-nosneeze.wav');
    if (!fs.existsSync(out)) execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', l.voice, '-ss', String(cut), '-c:a', 'pcm_s16le', out]);
    if (SNEEZE) plan.audio.cues.push({ t: l.t, file: SNEEZE, gain: -4 });
    Object.assign(l, { t: Math.round((l.t + cut) * 1000) / 1000, voice: out, text: m[2] });
  }
  // a sleeper flat on its back: the head bent a little forward onto the pillow, the eyes shut, a snore that lifts the chin
  for (const s of plan.shots) for (const [id, a] of Object.entries(s.actors)) {
    if (a.pose !== 'sleep_back') continue;
    a.neck ??= [30, 0, 0];
    if (!(a.act ?? []).some((x) => x.eyes)) a.eyes ??= 'closed';
    for (const x of a.act ?? []) if (x.do === 'snore') x.lying = true;
    if (s.cam.on === id) s.cam.back = true;   // the engine would tilt a lying face to the lens, into the pillow
  }
  // every scene ends with air: 1.5 s without words at least after the last line by the draft's measure (2.7 words a
  // second), and the hero of the last shot looks round and back in it (the standard's «pause» and «idle»)
  {
    const last = plan.shots[plan.shots.length - 1], ends = plan.shots.reduce((t, x) => t + x.dur, 0);
    const lineEnd = Math.max(0, ...(plan.lines ?? []).map((l) => l.t + (wavSeconds(l.voice) ?? Math.max(1, l.text.replace(/\[[^\]]*\]/g, '').split(/\s+/).filter(Boolean).length / 2.7))));
    const was = last?.dur ?? 0;
    if (last) last.dur = Math.round((last.dur + Math.max(0, lineEnd + 1.6 - ends)) * 1000) / 1000;
    const hero = last?.cam?.on, ha = hero && last.actors?.[hero];
    // (the look round off by default: the owner 03.12, motion only by the beat; MAIZEN_LOOKROUND=1 brings it back)
    if (process.env.MAIZEN_LOOKROUND === '1' && ha && last.dur - was > 1) (ha.act ??= []).push({ t: Math.round((was + 0.35) * 100) / 100, turn: 30, dur: 0.45 }, { t: Math.round((was + 1.1) * 100) / 100, turn: -30, dur: 0.45 });
  }
  // a film of parts: the town was shown by the scenes before (the engineer, 01.12: the field takes the false establishing off)
  if (sc.id !== 'c01') plan.shown = ['town'];
  plan.water = PLACES9.water;
  plan.title = sc.title;
  return { plan, wanted: st.wanted.map((w) => ({ ...w, scene: sc.id, key: takeKey(w.voice, VOICE_MODEL.model, VOICE_MODEL.stability, VOICE_MODEL.similarity, w.text) })) };
}

/** What the engine's rules of faces decide for every beat of a face or close lens of a scene as it is built now (its
 *  script, its fixes without earlier decisions, these takes): { rules: { <beat>: 'keep' | 'medium: <reason>' }, bare:
 *  the fixes without decisions }. The stager's own notes say which lens it opened and why. */
export function lensDecisions(sc, takes, fixes0 = loadFixes(sc.id)) {
  const bare = {};
  for (const [k, v] of Object.entries(fixes0)) {
    if (!v || typeof v !== 'object' || Array.isArray(v)) { bare[k] = v; continue; }
    const { lensRule: _was, lensFor: _for, ...rest } = v;
    if (Object.keys(rest).length || v.lensRule === undefined) bare[k] = rest;
  }
  const { plan } = buildScene(sc, takes, { fixes: bare }), opened = new Map(), rules = {}, lenses = {};
  for (const n of plan._notes ?? []) { const m = /^план (\d+): объектив (?:face|close) заменён на medium: (.*)$/.exec(n); if (m) opened.set(Number(m[1]), m[2]); }
  sc.beats.forEach((b0, i) => {
    const lens = { ...b0, ...(bare[i] ?? {}) }.lens, first = plan._beatOf.indexOf(i) + 1;
    if ((lens === 'face' || lens === 'close') && first) { rules[i] = opened.has(first) ? `medium: ${opened.get(first)}` : 'keep'; lenses[i] = lens; }
  });
  return { rules, bare, lenses };
}
/** the fixes of a scene with the decisions of its lenses in (`off`: with none) and whether the plan stays the same to the byte */
export function frozenFixes(sc, takes, off = false, fixes0 = loadFixes(sc.id)) {
  const { rules, bare, lenses } = lensDecisions(sc, takes, fixes0), next = JSON.parse(JSON.stringify(bare));
  if (!off) for (const [i, r] of Object.entries(rules)) next[i] = { ...(next[i] ?? {}), lensRule: r, lensFor: lenses[i] };
  const same = JSON.stringify(buildScene(sc, takes, { fixes: bare }).plan) === JSON.stringify(buildScene(sc, takes, { fixes: next }).plan);
  return { fixes: next, rules: off ? {} : rules, same };
}

// ---------------------------------------------------------------- main
if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const flags = process.argv.slice(2).filter((x) => x.startsWith('--')), ids = process.argv.slice(2).find((x) => !x.startsWith('--'));
  const only = ids ? new Set(ids.split(',')) : null;
  const dir = path.join(EP, 'script');
  const files = fs.readdirSync(dir).filter((f) => f.endsWith('.txt')).sort();
  const takes = loadTakes();
  if (flags.includes('--freeze-lens') || flags.includes('--unfreeze-lens')) {
    const FIX = process.env.MAIZEN_FIX_DIR || path.join(EP, 'fix'), off = flags.includes('--unfreeze-lens'), once = !off && flags.includes('--once');
    let keep = 0, medium = 0, scenes = 0, wrote = 0, held = 0;
    const bad = [];
    for (const f of files) {
      for (const sc of parseScript(fs.readFileSync(path.join(dir, f), 'utf8'), path.join(dir, f))) {
        if (only && !only.has(sc.id)) continue;
        // (--once: a scene that carries decisions was frozen at its approval; the takes since must not rule it anew)
        if (once && Object.values(loadFixes(sc.id)).some((v) => v && typeof v === 'object' && v.lensRule !== undefined)) { held++; continue; }
        const r = frozenFixes(sc, takes, off);
        // (a scene whose plan would change with the decisions in is left alone and told: the freeze draws nothing anew)
        if (!r.same) { bad.push(sc.id); continue; }
        scenes++;
        for (const v of Object.values(r.rules)) { if (v === 'keep') keep++; else medium++; }
        const file = path.join(FIX, `${sc.id}.json`), text = JSON.stringify(r.fixes, null, 1), was = fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : null;
        if (was === null && !Object.keys(r.fixes).length) continue;
        if (was !== text) { fs.mkdirSync(FIX, { recursive: true }); fs.writeFileSync(file, text); wrote++; }
      }
    }
    console.log(off ? `решения объективов сняты: сцен ${scenes}, файлов правок изменено ${wrote}` : `объективы заморожены: сцен ${scenes}${held ? ` (ещё ${held} уже были заморожены и не тронуты)` : ''}, битов с лицом ${keep + medium} (лицо осталось ${keep}, открыто до среднего ${medium}), файлов правок изменено ${wrote}; планы сцен те же байт в байт`);
    if (bad.length) { console.error(`НЕ заморожены (план с решениями вышел бы другим, правки не тронуты): ${bad.join(', ')}`); process.exit(1); }
    process.exit(0);
  }
  const wanted = [], list = [];
  let total = 0, n = 0;
  for (const f of files.filter((x) => !x.startsWith('_'))) {
    for (const sc of parseScript(fs.readFileSync(path.join(dir, f), 'utf8'), path.join(dir, f))) {
      list.push(`file '${path.join(EP, 'scenes', sc.id, sc.id + '.mp4').split(path.sep).join('/')}'`);
      if (only && !only.has(sc.id)) continue;
      const { plan, wanted: w } = buildScene(sc, takes);
      const out = path.join(EP, 'scenes', sc.id);
      fs.mkdirSync(out, { recursive: true });
      // (only a plan that changed is written: the time of plan.json is what the studio redraws a scene by)
      { const f = path.join(out, 'plan.json'), text = JSON.stringify(plan, null, 1); if (!fs.existsSync(f) || fs.readFileSync(f, 'utf8') !== text) fs.writeFileSync(f, text); }
      const dur = plan.shots.reduce((t, s) => t + s.dur, 0);
      total += dur; n++;
      wanted.push(...w);
      console.log(`${sc.id}: ${plan.shots.length} планов, ${dur.toFixed(1)} с, реплик ${plan.lines.length}, без дубля ${w.length}  ${sc.title}`);
    }
  }
  fs.mkdirSync(path.join(EP, 'scenes'), { recursive: true });
  fs.writeFileSync(path.join(EP, 'scenes', 'film-list.txt'), list.join('\n') + '\n');
  fs.mkdirSync(path.join(EP, 'voice'), { recursive: true });
  // (all lines have takes: the wanted list of the order stays as it was, the record of what was ordered)
  if (!only && wanted.length) fs.writeFileSync(path.join(EP, 'voice', 'wanted.json'), JSON.stringify(wanted, null, 1));
  console.log(`итого ${n} сцен, ${(total / 60).toFixed(1)} мин, без дубля ${wanted.length}`);
}
