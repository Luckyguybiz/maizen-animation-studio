// Every spoken line of the frozen script of episode 1 with the key of its take, by the stager itself (Монтажёр,
// 25.11.2026): the same parser and the same keys as stagekit.mjs, but nothing is written to the scenes (their plan.json
// belong to the animator). Writes series/episode1/voice/script-lines.json: [{scene, who, voice, text, key, has}]
// (has: takes.json already has a take under that key, of any model), one entry per key. order-v4-isolated.py --script
// orders the v4 takes from it and --install puts them under these keys.
//
//   node series/episode1/voice/script-lines.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const EP = path.dirname(HERE);
const kit = await import(pathToFileURL(path.join(EP, '..', 'tools', 'stagekit.mjs')).href);
const takes = JSON.parse(fs.readFileSync(path.join(HERE, 'takes.json'), 'utf8'));
const dir = path.join(EP, 'script');
const out = [];
const seen = new Set();
for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.txt')).sort()) {
  for (const sc of kit.parseScript(fs.readFileSync(path.join(dir, f), 'utf8'), path.join(dir, f))) {
    // no takes given: the stager lists every line as wanted, with its key
    for (const w of kit.buildScene(sc, {}).wanted) {
      if (seen.has(w.key)) continue;
      seen.add(w.key);
      out.push({ scene: w.scene, who: w.label, voice: w.voice, text: w.text, key: w.key, has: w.key in takes });
    }
  }
}
const by = {};
for (const w of out) {
  const s = (by[w.voice] ??= { n: 0, chars: 0, has: 0 });
  s.n++; s.chars += w.text.length; if (w.has) s.has++;
}
for (const [v, s] of Object.entries(by)) console.log(`${v}: реплик ${s.n}, символов ${s.chars}, с дублем в takes.json ${s.has}`);
fs.writeFileSync(path.join(HERE, 'script-lines.json'), JSON.stringify(out, null, 1));
console.log('записано', path.join(HERE, 'script-lines.json'));
