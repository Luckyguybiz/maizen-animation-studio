#!/usr/bin/env node
// Рывки коленей по кадрам (заметки #150, #174, #177: «дрожат колени», «артефакты на коленях»).
//   node studio/tools/knee-pops.mjs <папка движка> <plan.json> <библиотека> [с плана] [по план]
//   пример: node studio/tools/knee-pops.mjs sancho-engine series/episode1/render/film-draft.json series/tests/town/lib
// Считает план ядром движка кадр за кадром (без картинки, видеокарта не нужна) и печатает, сколько раз колено героя
// согнулось на один кадр и в следующем вернулось (больше 4 градусов туда и обратно), по величине и по месту (подскок,
// шаг, прочее), и худшие места. Число «до и после» для любой правки ног в ядре.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { viaQueue } from '../lib/heavy.mjs';
const [engineArg, planFile, library, fromArg, toArg] = process.argv.slice(2);
if (!engineArg || !planFile || !library) { console.error('node studio/tools/knee-pops.mjs <папка движка> <plan.json> <библиотека> [с плана] [по план]'); process.exit(2); }
// (замер грузит одно ядро на минуту-две: как всё тяжёлое, идёт через очередь, одна тяжёлая задача на машину)
if (viaQueue({ label: `замер коленей: ${path.basename(planFile)}`, stage: 'check' })) await new Promise(() => {});
const engine = path.resolve(engineArg);
const core = await import(pathToFileURL(path.join(engine, 'packages/core/src/index.ts')).href);
const strip = (o) => Object.fromEntries(Object.entries(o).filter(([k]) => !k.startsWith('_')));
const readLib = (f) => JSON.parse(fs.readFileSync(path.join(library, f), 'utf8'));
const poses = Object.assign({}, ...['poses/poses.json', 'poses/engine-poses.json', 'poses/blocky-poses.json'].filter((f) => fs.existsSync(path.join(library, f))).map((f) => strip(readLib(f))));
const rigs = readLib('rigs.json').actors, whProps = readLib('props/metrics.json').props;
const plan = JSON.parse(fs.readFileSync(planFile, 'utf8'));
for (const s of plan.shots) for (const spec of Object.values(s.actors)) spec.act?.sort((p, q) => (p.t ?? 0) - (q.t ?? 0));
const starts = []; let t = 0;
for (const s of plan.shots) { starts.push(t); t += s.dur; }
const episode = { schema: 'sancho-episode/1', id: plan.id, fps: plan.fps, start: 0, end: t, lead: 0, hide: [], audio: {}, rules: false, hookCheck: false,
  words: starts.map((s, i) => ({ i, word: `shot${i + 1}`, start: s, end: s + 0.1 })), cast: plan.cast,
  shots: plan.shots.map(({ dur, light, beam, fx, ...s }, i) => ({ ...s, w: i })) };
const resolved = core.resolveEpisode(episode, { hook: { seconds: 0, min_orbit: 0, physical_poses: [] }, crowd: { min_actors: 99 } });
const ctx = { episode, resolved, poses, rigs, whProps, frame: { top: 0, head_target: 0.2, hero_target: 0.3 }, ...(plan.steps ? { steps: true, ...(typeof plan.steps === 'object' ? { stepLook: plan.steps.look } : {}) } : {}) };
const fps = plan.fps, from = Number(fromArg ?? 1) - 1, to = Number(toArg ?? plan.shots.length);
let pops = 0, frames = 0; const shots = new Set(), worst = [], hist = { '4-8': 0, '8-20': 0, '20-60': 0, '60+': 0 }, ctxs = { hop: 0, walk: 0, other: 0 };
for (let si = from; si < to; si++) {
  const series = new Map();
  for (let k = Math.ceil(starts[si] * fps - 1e-6), n = 0; k / fps < starts[si] + plan.shots[si].dur - 1e-6; k++, n++) {
    const s = core.evaluate(ctx, k / fps);
    frames++;
    for (const a of s.actors) for (const leg of ['Right Leg', 'Left Leg']) {
      const key = `${a.id}|${leg}`, list = series.get(key) ?? [];
      list[n] = a.bend?.[leg] ?? 0; series.set(key, list);
    }
  }
  for (const [key, v] of series) for (let k = 2; k < v.length - 1; k++) {
    const d0 = v[k] - v[k - 1], d1 = v[k + 1] - v[k];
    // a spike: up and down (or down and up) within two frames, each step over 4 degrees
    if (Math.abs(d0) > 4 && Math.abs(d1) > 4 && d0 * d1 < 0) { const by0 = Math.min(Math.abs(d0), Math.abs(d1)); hist[by0 < 8 ? '4-8' : by0 < 20 ? '8-20' : by0 < 60 ? '20-60' : '60+']++; { const u = k / fps, acts = plan.shots[si].actors[key.split('|')[0]]?.act ?? []; const inAct = (f) => acts.some((x) => f(x) && u >= (x.t ?? 0) - 0.05 && u <= (x.t ?? 0) + (x.dur ?? 0.22) + 0.1); ctxs[inAct((x) => typeof x.lift === 'number') ? 'hop' : inAct((x) => x.walk !== undefined || x.move !== undefined || x.enter !== undefined || x.turn !== undefined) ? 'walk' : 'other']++; } pops++; shots.add(si + 1); worst.push({ shot: si + 1, who: key, frame: k, was: v[k - 1], now: v[k], then: v[k + 1], by: Math.min(Math.abs(d0), Math.abs(d1)) }); }
  }
}
worst.sort((a, b) => b.by - a.by);
console.log(`кадров ${frames}, планов ${to - from}; колено дёргается на один кадр (больше 4° туда и обратно): ${pops} раз в ${shots.size} планах`);
console.log('  по величине:', JSON.stringify(hist), ' по месту:', JSON.stringify(ctxs));
for (const w of worst.slice(0, 12)) console.log(`  план ${w.shot} ${w.who} кадр ${w.frame}: ${w.was.toFixed(1)} -> ${w.now.toFixed(1)} -> ${w.then.toFixed(1)}`);
