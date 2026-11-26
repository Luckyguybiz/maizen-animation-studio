// Every walk of the script (heroes and creatures) checked against the solid blocks of the world: a way that runs into a
// wall, a tree or a house. Prints the scene, the beat, who and where the way first meets a block.
//   node series/ep3-wolves/tools/check-walks.mjs   (the blocks from the library lib/)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const EP = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { parseScript, solidAt } = await import(new URL('./stage.mjs', import.meta.url).href);
const scenes = fs.readdirSync(path.join(EP, 'script')).filter((f) => /^a\d+\.txt$/.test(f)).sort()
  .flatMap((f) => parseScript(fs.readFileSync(path.join(EP, 'script', f), 'utf8'), f));
const out = [];
for (const sc of scenes) {
  const at = {};
  for (const [id, p] of Object.entries(sc.put)) if (p && p !== 'off') at[id] = [p.place[0], p.place[1], p.place[3] ?? 0];
  sc.beats.forEach((b, i) => {
    for (const [id, s] of Object.entries(b.set ?? {})) if (s?.place) at[id] = [s.place[0], s.place[1], s.place[3] ?? 0];
    for (const [id, acts] of Object.entries(b.acts ?? {})) for (const x of acts) {
      if (!x.walk || !at[id]) continue;
      let from = at[id];
      for (const q of x.walk) {
        const n = Math.max(1, Math.ceil(Math.hypot(q[0] - from[0], q[1] - from[1]) / 0.5));
        for (let k = 1; k <= n; k++) {
          const p = [from[0] + (q[0] - from[0]) * k / n, from[2] + 0.6, from[1] + (q[1] - from[1]) * k / n];
          if (solidAt(p)) { out.push(`${sc.id} такт ${i + 1}: ${id} идёт ${from.slice(0, 2).join(',')} -> ${q.join(',')}, блок на ${p[0].toFixed(1)}, ${p[2].toFixed(1)}`); k = n + 1; }
        }
        from = [q[0], q[1], from[2]];
      }
      at[id] = from;
    }
  });
}
console.log(out.join('\n') || 'все пути свободны');
console.log(`итого путей в блок: ${out.length}`);
