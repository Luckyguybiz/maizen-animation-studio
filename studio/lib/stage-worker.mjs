// Живая сцена: состояние любого мгновения плана тем же кодом, каким его ставит рендер (поток сервера студии).
// Ядро движка (evaluate по всему плану как по эпизоду), затем слои render-blocky поверх: жизнь в паузах, взгляд,
// руки из тела, вещь в ладони, надетое, свет плана с лучом, частицы эффектов; рот говорящего по громкости дубля.
// Код движка только читается (импорт исходников sancho-engine, как это делает его собственный cartoon-studio.ts);
// эти слои повторяют функции render-blocky.ts (они там не экспортированы: это скрипт).
import { parentPort, workerData } from 'node:worker_threads';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { pathToFileURL } from 'node:url';

const ENGINE = workerData.engine;
const startWarnings = [];
const load = (rel) => import(pathToFileURL(path.join(ENGINE, rel)).href);
async function optional(rel) { try { return await load(rel); } catch (e) { startWarnings.push(`${rel}: ${String(e.message || e).split('\n')[0]}`); return {}; } }

const core = await load('packages/core/src/index.ts');
const { armsOutOfTorso } = await optional('packages/backends/own/src/arms.ts');
const { palmShift, lowerHalf, soles } = await optional('packages/backends/own/src/plan-checks.ts');
const { particles, particleParts } = await optional('packages/backends/own/src/particles.ts');
const { mouthSteps } = await optional('packages/backends/own/src/mouth.ts');
const { readWavMono, loudnessSteps } = await optional('packages/backends/own/src/wav.ts');
const { beamAt } = await optional('packages/backends/own/src/beam.ts');
const { decodePng } = await optional('packages/assets/src/png.ts');
const { libraryKey } = await optional('packages/assets/src/keys.ts');
const { angles, at, chain, evaluate, fromAxisAngle, inv, lookVector, mul, point, position, rad, vector, resolveEpisode, rigMetricsOf, rotation, shotIndexAt } = core;

const RULES = { hook: { seconds: 0, min_orbit: 0, physical_poses: [] }, crowd: { min_actors: 99 } };
const strip = (o) => Object.fromEntries(Object.entries(o).filter(([k]) => !k.startsWith('_')));
const r3 = (x) => Math.round(x * 1000) / 1000;
const mtime = (f) => { try { return fs.statSync(f).mtimeMs; } catch { return 0; } };

// ---------------------------------------------------------------- библиотека мира (кэш по времени файлов)
const libs = new Map();
function libOf(lib) {
  const stamp = ['rigs.json', 'props/metrics.json', 'poses/poses.json', 'poses/blocky-poses.json', 'poses/engine-poses.json'].map((f) => mtime(path.join(lib, f))).join('|');
  let L = libs.get(lib);
  if (L && L.stamp === stamp) return L;
  const read = (rel) => JSON.parse(fs.readFileSync(path.join(lib, rel), 'utf8'));
  if (!fs.existsSync(path.join(lib, 'rigs.json'))) throw new Error(`в библиотеке ${lib} нет rigs.json`);
  const poseFiles = ['poses/poses.json', 'poses/engine-poses.json', 'poses/blocky-poses.json'].filter((f) => fs.existsSync(path.join(lib, f)));
  L = {
    lib, stamp,
    poses: Object.assign({}, ...poseFiles.map((f) => strip(read(f)))),
    rigs: read('rigs.json').actors,
    whProps: fs.existsSync(path.join(lib, 'props/metrics.json')) ? read('props/metrics.json').props : {},
    lights: new Map(), faces: new Map(), propBoxes: new Map(), chars: new Map(),
    read,
  };
  libs.set(lib, L);
  return L;
}
function lightOf(L, name) {
  let l = L.lights.get(name);
  if (!l) { l = L.read(`lighting/${name}.json`); L.lights.set(name, l); }
  return l;
}
/** картинка лица героя по содержимому (два имени, нарисованные одинаково, это одна картинка): как facePicture в render-blocky */
function facePicture(L, character, name) {
  const key = `${character}/${name}`;
  if (L.faces.has(key)) return L.faces.get(key);
  let v = null;
  try {
    let ch = L.chars.get(character);
    if (ch === undefined) { const f = path.join(L.lib, 'characters', `${character}.json`); ch = fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : null; L.chars.set(character, ch); }
    const id = ch?.faces?.[name];
    const img = id && libraryKey ? path.join(L.lib, 'images', `${libraryKey(id)}.png`) : '';
    if (img && fs.existsSync(img) && decodePng) v = crypto.createHash('sha1').update(decodePng(fs.readFileSync(img)).data).digest('hex').slice(0, 16);
  } catch { v = null; }
  L.faces.set(key, v);
  return v;
}
/** коробка вещи библиотеки вокруг её точки (из её сетки): для вещи в ладони, как propBox в render-blocky (без граней) */
function propBox(L, kind) {
  if (L.propBoxes.has(kind)) return L.propBoxes.get(kind);
  let box = null;
  try {
    const f = path.join(L.lib, 'props', `${kind}.json`);
    if (fs.existsSync(f) && libraryKey) {
      const part = (JSON.parse(fs.readFileSync(f, 'utf8')).parts ?? [])[0];
      const mf = part?.mesh ? path.join(L.lib, 'meshes', `${libraryKey(part.mesh.id)}.json`) : '';
      if (part && mf && fs.existsSync(mf)) {
        const pos = JSON.parse(fs.readFileSync(mf, 'utf8')).positions, lo = [Infinity, Infinity, Infinity], hi = [-Infinity, -Infinity, -Infinity];
        for (let i = 0; i < pos.length; i++) { lo[i % 3] = Math.min(lo[i % 3], pos[i]); hi[i % 3] = Math.max(hi[i % 3], pos[i]); }
        box = { cf: mul(part.cf, at([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2])), half: [(hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, (hi[2] - lo[2]) / 2] };
      }
    }
  } catch { box = null; }
  L.propBoxes.set(kind, box);
  return box;
}

// ---------------------------------------------------------------- дубли голоса
const takeCache = new Map();
function takeOf(l, warn) {
  if (!l.voice || !readWavMono) return undefined;
  const key = `${l.voice}|${mtime(l.voice)}`;
  if (takeCache.has(key)) return takeCache.get(key);
  let x;
  try {
    if (!fs.existsSync(l.voice)) { warn(`нет файла голоса ${l.voice}`); x = undefined; }
    else { const w = readWavMono(l.voice); x = { seconds: w.x.length / w.rate, loud: loudnessSteps(w, 0.05) }; }
  } catch (e) { warn(`голос ${path.basename(l.voice)}: ${e.message}`); x = undefined; }
  takeCache.set(key, x);
  if (takeCache.size > 800) takeCache.delete(takeCache.keys().next().value);
  return x;
}

// ---------------------------------------------------------------- модель плана
const SPOKEN = [0.3, 0.3, 0.6, 0.6, 0.3, 0.3, 0, 0, 0.6, 0.6, 0.3, 0.3, 0.6, 0.6, 0, 0];

function buildModel(file, lib) {
  const text = fs.readFileSync(file, 'utf8');
  const version = crypto.createHash('sha1').update(text).digest('hex').slice(0, 12);
  let plan;
  try { plan = JSON.parse(text.replace(/^﻿/, '')); } catch (e) { const err = new Error(`plan.json не читается: ${e.message}`); err.partial = true; throw err; }
  if (!Array.isArray(plan.shots) || !plan.shots.length) throw new Error('в плане нет ни одного плана (shots)');
  plan.cast ||= {};
  plan.fps = Number(plan.fps) || 30;
  const warnings = [];
  const warned = new Set();
  const warn = (s) => { if (!warned.has(s)) { warned.add(s); warnings.push(s); } };
  const L = libOf(lib);
  let t = 0;
  const starts = plan.shots.map((s) => { const t0 = t; t = Math.round((t + (Number(s.dur) || 0)) * 1e9) / 1e9; return t0; });
  const total = t;
  const shotAt = (time) => { let i = 0; while (i + 1 < starts.length && time >= starts[i + 1] - 1e-9) i++; return i; };
  const lineDur = (l) => { const d = l.dur ?? takeOf(l, warn)?.seconds ?? Math.min(4.2, Math.max(1.2, 0.5 + 0.06 * String(l.text || '').length)); return l.stop !== undefined ? Math.min(d, l.stop) : d; };
  const characterOf = (who) => plan.cast[who]?.role ?? who;

  // рот говорящего: шаги по громкости дубля (или ровная речь без дубля), лицо выбирается по картинкам
  if (mouthSteps) {
    for (const l of plan.lines ?? []) {
      try {
        const d = lineDur(l), end = l.t + d, take = takeOf(l, warn), character = characterOf(l.who);
        let steps = null;
        for (let si = shotAt(l.t); si < plan.shots.length && starts[si] < end - 1e-6; si++) {
          const shot = plan.shots[si], spec = shot.actors?.[l.who];
          if (!spec) continue;
          const acts = (spec.act ??= []);
          const emotionAt = (u) => {
            let f = spec.face ?? 'calm';
            for (const x of [...acts].sort((p, q) => (p.t ?? 0) - (q.t ?? 0))) if (typeof x.face === 'string' && !x.talk && (x.t ?? 0) <= u + 1e-9) f = x.face;
            return f.replace(/\.m[12]$/, '');
          };
          const u0 = Math.max(l.t, starts[si]) - starts[si], u1 = Math.min(end - starts[si], shot.dur - 0.02);
          if (u1 <= u0 + 1e-6) continue;
          if (!steps) {
            const emotion = emotionAt(u0), same = (x, y) => { const p = facePicture(L, character, emotion + x), q = facePicture(L, character, emotion + y); return p !== null && p === q; };
            steps = mouthSteps(take ? take.loud : Array.from({ length: Math.ceil(d / 0.05) }, (_, i) => SPOKEN[i % SPOKEN.length]), same);
          }
          let last = '?';
          for (let k = Math.max(0, Math.floor((starts[si] + u0 - l.t) / 0.1 + 1e-9)); k < steps.length; k++) {
            const u = Math.max(u0, l.t + k * 0.1 - starts[si]);
            if (u >= u1) break;
            if (steps[k] !== last) { acts.push({ t: r3(u), face: emotionAt(u) + steps[k], talk: true }); last = steps[k]; }
          }
          acts.push({ t: r3(u1), face: emotionAt(u1), talk: true });
        }
      } catch (e) { warn(`рот реплики «${String(l.text).slice(0, 30)}»: ${e.message}`); }
    }
    for (const s of plan.shots) for (const spec of Object.values(s.actors ?? {})) spec.act?.sort((p, q) => (p.t ?? 0) - (q.t ?? 0));
  } else warn('рот по голосу не ставится: нет mouth.ts движка');

  const episode = {
    schema: 'sancho-episode/1', id: plan.id || path.basename(path.dirname(file)), fps: plan.fps, start: 0, end: total, lead: 0, hide: [], audio: {}, rules: false, hookCheck: false,
    words: starts.map((s, i) => ({ i, word: `shot${i + 1}`, start: s, end: s + 0.1 })),
    cast: plan.cast,
    shots: plan.shots.map(({ dur: _d, light: _l, beam: _b, fx: _f, ...s }, i) => ({ ...s, w: i })),
  };
  const resolved = resolveEpisode(episode, RULES);
  if (resolved.errors.length) { const e = new Error(`план не сходится: ${resolved.errors.slice(0, 6).join('; ')}`); e.errors = resolved.errors; throw e; }
  const ctx = {
    episode, resolved, poses: L.poses, rigs: L.rigs, whProps: L.whProps,
    frame: { top: 0, head_target: 0.2, hero_target: 0.3 },
    ...(plan.steps ? { steps: true, ...(typeof plan.steps === 'object' ? { stepLook: plan.steps.look } : {}) } : {}),
  };
  const halfOf = (id) => rigMetricsOf(ctx.rigs, plan.cast, id).half;

  // ---- жизнь в паузах (render-blocky: alive)
  const life = plan.life ? { breath: 1, sway: 1, look: 1, ...(typeof plan.life === 'object' ? plan.life : {}) } : null;
  const phase = (name, k) => { let h = 2166136261; for (const ch of `${name}/${k}`) h = Math.imul(h ^ ch.charCodeAt(0), 16777619); return ((h >>> 0) / 4294967296) * Math.PI * 2; };
  const smooth = (x) => { const v = Math.min(1, Math.max(0, x)); return v * v * (3 - 2 * v); };
  function stillness(spec, u, dur) {
    let w = 1;
    for (const a of spec.act ?? []) {
      if (!a.walk && !a.enter && !a.move) continue;
      const t0 = a.t ?? 0, t1 = a.walk && a.dur === undefined ? dur : t0 + (a.dur ?? 0.22);
      w = Math.min(w, 1 - smooth((u - t0 + 0.2) / 0.2) * (1 - smooth((u - t1) / 0.2)));
    }
    return w;
  }
  function alive(s, time) {
    if (!life) return s;
    const si = shotIndexAt(resolved.shots, time), shot = plan.shots[si], u = time - starts[si];
    const line = (plan.lines ?? []).find((l) => time >= l.t - 0.05 && time < l.t + lineDur(l) + 0.25 && shotAt(l.t) === si && shot.actors[l.who]);
    const byId = new Map(s.actors.map((a) => [a.id, a]));
    const carried = new Map();
    const yawOf = (v) => Math.atan2(v[0], v[2]), wrap = (x) => Math.atan2(Math.sin(x), Math.cos(x));
    const clampTo = (x, m) => Math.max(-m, Math.min(m, x));
    const actors = s.actors.map((a) => {
      const spec = shot.actors[a.id];
      const T = a.parts?.Torso;
      if (!a.visible || !a.parts || !T || !spec || spec.life === false) return a;
      const calm = stillness(spec, u, shot.dur) * (T[7] > 0.9 ? 1 : 0);
      if (calm <= 0) return a;
      const rig = rigMetricsOf(ctx.rigs, plan.cast, a.id), k = a.scale;
      if (!rig.pivots?.Head) return a;
      const parts = { ...a.parts };
      const turn = (names, pivot, R) => {
        const M = chain(at(pivot), R, at([-pivot[0], -pivot[1], -pivot[2]]));
        for (const n of names) if (parts[n]) parts[n] = mul(M, parts[n]);
        return M;
      };
      const rotT = rotation(T), local = (R) => chain(rotT, R, inv(rotT));
      const pivotOf = (p) => { const v = rig.pivots[p]; return point(T, [v[0] * k, v[1] * k, v[2] * k]); };
      const holds = (spec.props ?? []).some((pr) => (pr.t0 === undefined || u >= pr.t0) && (pr.t1 === undefined || u < pr.t1)) || !!a.bend?.['Right Arm'] || !!a.bend?.['Left Arm'];
      const speaker = line && line.who !== a.id ? byId.get(line.who) : undefined;
      if (life.look && speaker?.visible && speaker.parts?.Head) {
        const to = [speaker.parts.Head[0] - parts.Head[0], 0, speaker.parts.Head[2] - parts.Head[2]];
        if (Math.hypot(to[0], to[2]) > 0.5) {
          const fwd = lookVector(parts.Head), rel = wrap(yawOf(fwd) - yawOf(lookVector(T)));
          const add = clampTo(clampTo(rel + wrap(yawOf(to) - yawOf(fwd)), rad(65)) - rel, rad(45));
          const w = smooth((time - (line.t - 0.05)) / 0.3) * (1 - smooth((time - (line.t + lineDur(line) - 0.1)) / 0.35));
          turn(['Head'], pivotOf('Head'), angles(0, add * life.look * calm * w, 0));
        }
      }
      if (line && line.who === a.id && life.look) {
        const take = takeOf(line, warn), lu = time - line.t, k20 = lu / 0.05;
        const loud = take ? (take.loud[Math.floor(k20)] ?? 0) * (1 - (k20 % 1)) + (take.loud[Math.floor(k20) + 1] ?? 0) * (k20 % 1) : 0.5 + 0.5 * Math.sin(lu * 9);
        const on = smooth(lu / 0.18) * (1 - smooth((lu - lineDur(line) + 0.1) / 0.3)) * calm, own = phase(`${a.id}/${line.t}`, 7);
        turn(['Head'], pivotOf('Head'), local(chain(angles(0, rad(7 * Math.sin(own) * on), 0), angles(rad((2.5 - 7 * loud) * on), 0, 0), angles(0, 0, rad(6 * Math.cos(own * 1.7) * on)))));
      }
      const b = life.breath * calm, ph = phase(a.id, 1);
      if (b) {
        turn(['Head'], pivotOf('Head'), local(angles(rad(1.3 * b * Math.sin(time * 1.85 + ph)), 0, 0)));
        if (!holds) for (const [arm, out] of [['Right Arm', 1], ['Left Arm', -1]]) turn([arm], pivotOf(arm), local(angles(rad(2.2 * b * Math.sin(time * 1.85 + ph + 0.7)), 0, rad(out * 1.2 * b * (1 + Math.sin(time * 1.4 + ph))))));
      }
      const w = life.sway * calm;
      if (w) {
        const foot = [T[0], T[1] - rig.torso_rel[1] * k, T[2]];
        carried.set(a.id, turn(['Head', 'Torso', 'Right Arm', 'Left Arm', 'Right Leg', 'Left Leg'], foot, local(angles(rad(0.6 * w * Math.sin(time * 1.5 + phase(a.id, 2))), 0, rad(0.9 * w * Math.sin(time * 1.18 + phase(a.id, 3)))))));
      }
      return { ...a, parts, root: parts.Torso };
    });
    const props = s.props.map((p) => {
      for (const [id, M] of carried) if (p.id.startsWith(id) && /^\d/.test(p.id.slice(id.length))) return { ...p, cf: mul(M, p.cf), ...(p.part ? { part: { ...p.part, cf: mul(M, p.part.cf) } } : {}) };
      return p;
    });
    return { ...s, actors, props };
  }

  // ---- взгляд плана (render-blocky: gazed)
  function gazePoint(s, si) {
    const g = plan.shots[si].gaze;
    if (!g) return null;
    if (g.on) { const hd = s.actors.find((x) => x.id === g.on)?.parts?.Head; return hd ? position(hd) : null; }
    if (!g.at) return null;
    const sat = plan.shots[si].at;
    return point(mul(at([sat[0], sat[1] ?? 0, sat[2]]), angles(0, rad(sat[3] ?? 0), 0)), [g.at[0], g.at[1] ?? 0, g.at[2] ?? 0]);
  }
  function gazed(s, time) {
    const si = shotIndexAt(resolved.shots, time), g = plan.shots[si].gaze, to = g ? gazePoint(s, si) : null;
    if (!g || !to) return s;
    const wrap = (x) => Math.atan2(Math.sin(x), Math.cos(x)), clamp = (x, m) => Math.max(-m, Math.min(m, x));
    const actors = s.actors.map((a) => {
      const T = a.parts?.Torso, H = a.parts?.Head;
      if (!g.who?.includes(a.id) || a.id === g.on || !a.visible || !T || !H) return a;
      const rig = rigMetricsOf(ctx.rigs, plan.cast, a.id), pv = rig.pivots?.Head;
      if (!pv) return a;
      const k = a.scale, pivot = point(T, [pv[0] * k, pv[1] * k, pv[2] * k]), hp = position(H), d = [to[0] - hp[0], to[1] - hp[1], to[2] - hp[2]];
      const look = lookVector(H), body = lookVector(T), yaw = (v) => Math.atan2(v[0], v[2]);
      const want = clamp(wrap(yaw(d) - yaw(body)), rad(70)), side = wrap(want - wrap(yaw(look) - yaw(body)));
      const R1 = fromAxisAngle([0, 1, 0], side), turned = vector(R1, look);
      const pitch = clamp(Math.atan2(d[1], Math.hypot(d[0], d[2])), rad(45)) - Math.atan2(turned[1], Math.hypot(turned[0], turned[2]));
      const across = [-turned[2], 0, turned[0]], n = Math.hypot(across[0], across[2]);
      const R = n > 1e-6 ? mul(fromAxisAngle([across[0] / n, 0, across[2] / n], pitch), R1) : R1;
      const M = chain(at(pivot), R, at([-pivot[0], -pivot[1], -pivot[2]]));
      return { ...a, parts: { ...a.parts, Head: mul(M, H) } };
    });
    return { ...s, actors };
  }

  // ---- вещь в ладони (render-blocky: held)
  function held(s, time) {
    if (!palmShift) return s;
    const si = shotIndexAt(resolved.shots, time), shot = plan.shots[si], u = time - starts[si];
    let props = null;
    for (const a of s.actors) {
      const spec = shot.actors[a.id], half = a.visible && a.parts ? halfOf(a.id) : undefined;
      if (!spec?.props?.length || !half) continue;
      for (const [i, pr] of spec.props.entries()) {
        if (!ctx.whProps?.[pr.kind] || (pr.t0 !== undefined && u < pr.t0) || (pr.t1 !== undefined && u >= pr.t1)) continue;
        const id = `${a.id}${i + 1}${pr.kind}`, list = props ?? s.props, k = list.findIndex((q) => q.id === id), q = k >= 0 ? list[k] : undefined;
        if (!q || !q.visible || !q.asset?.startsWith('wh:')) continue;
        const model = propBox(L, q.asset.slice(3));
        if (!model) continue;
        const sc = q.scale ?? 1, c = model.cf;
        const box = { cf: mul(q.cf, [c[0] * sc, c[1] * sc, c[2] * sc, ...c.slice(3)]), half: [model.half[0] * sc, model.half[1] * sc, model.half[2] * sc] };
        const shift = palmShift(a, half, pr.hand === 'Left' ? 'Left' : 'Right', box);
        if (!shift) continue;
        props ??= [...s.props];
        props[k] = { ...q, cf: [q.cf[0] + shift[0], q.cf[1] + shift[1], q.cf[2] + shift[2], ...q.cf.slice(3)] };
      }
    }
    return props ? { ...s, props } : s;
  }

  // ---- свет плана и луч (render-blocky: lit)
  function lit(s, time) {
    const si = shotIndexAt(resolved.shots, time), shot = plan.shots[si];
    let light = s.light;
    if (shot.light) { try { light = { ...lightOf(L, shot.light), flash: s.light.flash }; } catch { warn(`в библиотеке нет света ${shot.light}`); } }
    const beam = shot.beam && beamAt ? beamAt(shot.beam, shot.at, time - starts[si]) : null;
    return beam ? { ...s, light: { ...light, beam } } : light === s.light ? s : { ...s, light };
  }

  // ---- надетое (render-blocky: worn)
  function worn(s, time) {
    const si = shotIndexAt(resolved.shots, time), shot = plan.shots[si], u = time - starts[si], extra = [];
    for (const a of s.actors) {
      const wear = shot.actors[a.id]?.wear;
      if (!wear || !a.visible || !a.parts) continue;
      for (const [i, w] of wear.entries()) {
        const part = a.parts[w.part];
        if (!part || (w.t0 !== undefined && u < w.t0) || (w.t1 !== undefined && u >= w.t1)) continue;
        const k = a.scale, tt = w.turn ?? [0, 0, 0];
        extra.push({ id: `${a.id}.wear${i}.${w.kind}`, asset: `wh:${w.kind}`, cf: chain(part, at([w.at[0] * k, w.at[1] * k, w.at[2] * k]), angles(rad(tt[0]), rad(tt[1]), rad(tt[2]))), scale: (w.scale ?? 1) * k, visible: true });
      }
    }
    return extra.length ? { ...s, props: [...s.props, ...extra] } : s;
  }

  // ---- частицы эффектов (render-blocky: sparked)
  function bodiesOf(s) {
    const out = {};
    for (const a of s.actors) {
      const head = a.parts?.Head, torso = a.parts?.Torso, half = a.visible && head && torso ? halfOf(a.id) : undefined;
      if (!head || !torso || !half?.Head) continue;
      const hh = half.Head[1] * 2 * a.scale, hp = position(head), look = [-head[5], -head[8], -head[11]], front = half.Head[2] * a.scale + 0.12;
      const hand = (side) => { const pn = `${side} Arm`, c = a.parts?.[pn], h = half[pn]; return c && h ? point(lowerHalf(c, pn, a.bend?.[pn] ?? 0), [0, -h[1] * a.scale, 0]) : position(torso); };
      const feet = soles(a, half), fy = feet.length ? Math.min(...feet.map((f) => f.low)) : hp[1] - hh * 3.5;
      out[a.id] = {
        head: hp, top: [hp[0], hp[1] + hh * 0.75, hp[2]], chest: position(torso), k: hh / 1.25,
        mouth: [hp[0] + look[0] * front, hp[1] - hh * 0.24 + look[1] * front, hp[2] + look[2] * front], eyes: [hp[0] + look[0] * front, hp[1] + hh * 0.06 + look[1] * front, hp[2] + look[2] * front],
        feet: feet.length ? [(feet[0].at[0] + feet[feet.length - 1].at[0]) / 2, fy, (feet[0].at[2] + feet[feet.length - 1].at[2]) / 2] : [hp[0], fy, hp[2]],
        hands: { Right: hand('Right'), Left: hand('Left') },
      };
    }
    return out;
  }
  const shotFx = plan.shots.map((s) => s.fx ?? []);
  const bodyCache = new Map();
  const bodiesAt = (time) => {
    const key = Math.round(time * 1000);
    let b = bodyCache.get(key);
    if (!b) { if (bodyCache.size > 900) bodyCache.clear(); b = bodiesOf(evaluate(ctx, time)); bodyCache.set(key, b); }
    return b;
  };
  function sparked(s, time) {
    if (!particles || !lowerHalf || !soles) return s;
    const si = shotIndexAt(resolved.shots, time), fx = shotFx[si];
    if (!fx.length) return s;
    const sat = plan.shots[si].at, origin = mul(at([sat[0], sat[1] ?? 0, sat[2]]), angles(0, rad(sat[3] ?? 0), 0)), end = starts[si] + plan.shots[si].dur - 1e-4;
    const lens = s.camera.cf;
    const ps = particles(fx, time - starts[si], { bodies: (w) => bodiesAt(Math.min(end, starts[si] + Math.round(w * 30) / 30)), world: (q) => point(origin, [q[0], q[1], q[2]]), seed: si + 1, right: [lens[3], lens[6], lens[9]] });
    return ps.length ? { ...s, fx: [...s.fx, { id: `game${s.shot}`, kind: 'sparks', cf: at([0, 0, 0]), age: time, seed: 0, params: {}, instances: particleParts(ps, lens) }] } : s;
  }

  // слой, который упал, отключается для этого плана с предупреждением, кадр остаётся
  const off = new Set();
  const layer = (name, fn) => (s, time) => {
    if (off.has(name)) return s;
    try { return fn(s, time); } catch (e) { off.add(name); warn(`слой ${name} отключён: ${String(e.message || e).split('\n')[0]}`); return s; }
  };
  const L_alive = layer('жизнь в паузах', alive), L_gaze = layer('взгляд', gazed), L_held = layer('вещь в ладони', held), L_worn = layer('надетое', worn), L_lit = layer('свет плана', lit), L_fx = layer('частицы', sparked);
  const L_arms = layer('руки из тела', (s) => (armsOutOfTorso ? armsOutOfTorso(s, halfOf) : s));
  const state = (time) => {
    const u = Math.max(0, Math.min(time, total - 1e-3));
    return L_fx(L_lit(L_worn(L_held(L_arms(L_gaze(L_alive(evaluate(ctx, u), u), u), u), u), u), u), u);
  };

  const speakers = plan.speakers || {};
  const meta = {
    version, id: plan.id || null, title: plan.title || null, fps: plan.fps, width: Number(plan.width) || 1280, height: Number(plan.height) || 720,
    duration: r3(total), lighting: plan.lighting || 'cinema', life: !!plan.life, steps: !!plan.steps,
    cast: Object.fromEntries(Object.entries(plan.cast).map(([k, v]) => [k, { role: v?.role || k, color: speakers[k]?.color || null }])),
    shots: plan.shots.map((s, i) => ({
      n: i + 1, start: r3(starts[i]), dur: Number(s.dur) || 0, actors: Object.keys(s.actors || {}),
      cam: { on: s.cam?.on ?? null, rig: typeof s.cam?.rig === 'string' ? s.cam.rig : Array.isArray(s.cam?.eye) ? 'точки' : null, move: s.cam?.move ?? null, fov: s.cam?.fov ?? null },
      light: s.light || null, fx: (s.fx || []).map((f) => f.type || f.kind).filter(Boolean), props: (s.props || []).length, establish: !!s.establish,
    })),
    lines: (plan.lines || []).map((l) => {
      const take = takeOf(l, warn);
      return { t: r3(l.t), dur: r3(lineDur(l)), who: l.who, text: l.text, color: l.color ?? speakers[l.who]?.color ?? '#ffffff', sub: l.sub !== false, take: !!take, voice: l.voice || null };
    }),
    captions: (plan.captions || []).map((c) => ({ t0: c.t0, t1: c.t1, text: c.text, color: c.color, at: c.at || null, back: c.back || null })),
    steps: (plan._steps || []).map((s) => ({ id: s.id, t: s.t })),
    notes: (plan._notes || []).slice(0, 60),
    warnings,
  };
  return { file, lib, version, meta, state, fps: plan.fps, total, warnings, loaded: Date.now() };
}

// ---------------------------------------------------------------- запросы сервера
const models = new Map();   // файл -> модель (последние 6)
function modelFor(file, lib, force) {
  let m = models.get(file);
  if (m && !force && m.lib === lib) {
    // файл тот же? (сравнение содержимого: перезапись тем же текстом не перезагружает)
    const text = fs.readFileSync(file, 'utf8');
    const v = crypto.createHash('sha1').update(text).digest('hex').slice(0, 12);
    if (v === m.version) return m;
  }
  m = buildModel(file, lib);
  models.delete(file);
  models.set(file, m);
  while (models.size > 6) models.delete(models.keys().next().value);
  return m;
}
const round = (k, v) => (typeof v === 'number' ? Math.round(v * 1e5) / 1e5 : v);

parentPort.on('message', (msg) => {
  const { id, op } = msg;
  try {
    if (op === 'open') {
      const m = modelFor(msg.file, msg.lib, msg.force);
      parentPort.postMessage({ id, ok: true, meta: { ...m.meta, warnings: [...startWarnings, ...m.warnings] } });
    } else if (op === 'frames') {
      const m = modelFor(msg.file, msg.lib, false);
      if (msg.version && msg.version !== m.version) { parentPort.postMessage({ id, ok: true, stale: true, version: m.version }); return; }
      const fps = m.fps, from = Math.max(0, msg.from | 0), last = Math.ceil(m.total * fps);
      const count = Math.max(0, Math.min(msg.count | 0, last - from + 1, 240));
      const frames = [];
      const t0 = performance.now();
      for (let i = 0; i < count; i++) frames.push(m.state((from + i) / fps));
      const json = JSON.stringify({ version: m.version, fps, from, count: frames.length, ms: Math.round(performance.now() - t0), frames, warnings: m.warnings.length ? m.warnings : undefined }, round);
      parentPort.postMessage({ id, ok: true, json });
    } else if (op === 'ping') parentPort.postMessage({ id, ok: true, warnings: startWarnings });
    else parentPort.postMessage({ id, ok: false, error: `неизвестная операция ${op}` });
  } catch (e) {
    parentPort.postMessage({ id, ok: false, error: String(e.message || e), partial: !!e.partial, errors: e.errors });
  }
});
parentPort.postMessage({ ready: true, warnings: startWarnings });
