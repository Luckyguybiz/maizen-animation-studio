// The effects of the map a shot of the film lacks (a run without the ground flying, a stop without its puff), given by
// the engine's own rule (sancho-engine packages/backends/own/src/effects.ts, missingEffects): the hand-made scenes were
// staged before that rule, the scenes of the stager have them already. Called by film.py on the film plan.
//
//   node series/tools/film-fx.mjs series/episode1/render/film.json
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ENGINE = path.resolve(HERE, '..', '..', 'sancho-engine');
const { missingEffects } = await import('file:///' + path.join(ENGINE, 'packages/backends/own/src/effects.ts').replace(/\\/g, '/'));

const file = process.argv[2];
const plan = JSON.parse(fs.readFileSync(file, 'utf8'));
let added = 0;
for (const [i, shot] of plan.shots.entries()) {
  const want = missingEffects(shot, { ground: shot.ground ?? 'dirt' });
  if (!want.length) continue;
  shot.fx = [...(shot.fx ?? []), ...want.map((f, k) => ({ ...f, seed: (i + 1) * 131 + 50 + k }))];
  added += want.length;
}
fs.writeFileSync(file, JSON.stringify(plan, null, 1));
console.log(`эффектов дописано: ${added}`);
