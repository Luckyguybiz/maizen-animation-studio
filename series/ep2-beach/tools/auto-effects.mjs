// The effects of the game an action asks for (the engine's map, effects.ts: a run, a drag, a landing, a bite, a dig, a
// strong face), added to a plan of the second video with the game's sounds, as the engine's stager does for episode 1.
// What the plan stages itself is kept; only what the map finds missing is added.
//
//   node auto-effects.mjs <plan.json> ...        (run from anywhere; the plan is rewritten in place)
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const EP = path.dirname(HERE);
const ENGINE = path.resolve(EP, '../../sancho-engine');
const { autoEffects, missingEffects } = await import(pathToFileURL(path.join(ENGINE, 'packages/backends/own/src/effects.ts')).href);
const SND = path.join(EP, 'sounds');
const ASSETS = 'C:/Users/LUCKY/AppData/Roaming/PrismLauncher/assets';
const GROUND = 'sand';

let index = null;
function soundFile(name) {
  const out = path.join(SND, `${name}.ogg`);
  if (fs.existsSync(out)) return out;
  // a sound the folder lacks is taken from the installed game's assets
  index ??= JSON.parse(fs.readFileSync(path.join(ASSETS, 'indexes', '34.json'), 'utf8')).objects;
  const o = index[`minecraft/sounds/${name}.ogg`];
  if (!o) return null;
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.copyFileSync(path.join(ASSETS, 'objects', o.hash.slice(0, 2), o.hash), out);
  return out;
}

for (const file of process.argv.slice(2)) {
  const plan = JSON.parse(fs.readFileSync(file, 'utf8'));
  let t0 = 0, added = 0, sounds = 0;
  plan.audio ??= {}; plan.audio.cues ??= [];
  for (const [si, sh] of plan.shots.entries()) {
    const want = missingEffects({ dur: sh.dur, actors: sh.actors, fx: sh.fx, continued: sh.continued === true }, { ground: GROUND });
    if (want.length) {
      sh.fx ??= [];
      for (const [i, f] of want.entries()) { sh.fx.push({ tex: GROUND, ...f, seed: (si + 1) * 131 + 50 + i }); added++; }
      const keys = new Set(want.map((f) => `${f.key}|${f.on}`));
      for (const [u, name, gain, on, key] of autoEffects(sh.actors, sh.dur, { ground: GROUND, continued: sh.continued === true }).snd) {
        // the sound of an effect the plan already had is its own business
        if (!keys.has(`${key}|${on}`)) continue;
        const f = soundFile(name);
        if (!f) continue;
        plan.audio.cues.push({ t: Math.round((t0 + u) * 1000) / 1000, file: f.split(path.sep).join('/'), gain });
        sounds++;
      }
    }
    t0 += sh.dur;
  }
  plan.audio.cues.sort((a, b) => a.t - b.t);
  fs.writeFileSync(file, JSON.stringify(plan, null, 1));
  console.log(`${plan.id}: effects added ${added}, their sounds ${sounds}`);
}
