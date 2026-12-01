// A trial of the places of town9 and of the chase recipe: the scenes of series/tests/town9/script/*.txt staged by the
// stage script of a film (the vampires' by default: the same script format), plans into series/tests/town9/scenes.
// Check each with render-blocky --check against the library of town9:
//
//   node series/tests/town9/stage-trial.mjs [c01,c02] [--stage series/ep8-vampire/tools/stage.mjs]
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..', '..', '..');
const a = process.argv.slice(2);
const i = a.indexOf('--stage');
const stage = path.resolve(ROOT, i >= 0 ? a[i + 1] : 'series/ep8-vampire/tools/stage.mjs');
const only = a.find((x, k) => !x.startsWith('--') && a[k - 1] !== '--stage');
const { parseScript, buildScene } = await import(pathToFileURL(stage).href);
const dir = path.join(HERE, 'script');
for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.txt')).sort()) {
  for (const sc of parseScript(fs.readFileSync(path.join(dir, f), 'utf8'), path.join(dir, f))) {
    if (only && !only.split(',').includes(sc.id)) continue;
    const { plan } = buildScene(sc, {});
    const out = path.join(HERE, 'scenes', sc.id);
    fs.mkdirSync(out, { recursive: true });
    fs.writeFileSync(path.join(out, 'plan.json'), JSON.stringify(plan, null, 1));
    console.log(`${sc.id}: ${plan.shots.length} планов, ${plan.shots.reduce((t, s) => t + s.dur, 0).toFixed(1)} с  ${sc.title}`);
  }
}
