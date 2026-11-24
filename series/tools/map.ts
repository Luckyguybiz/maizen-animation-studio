// A text map of what stands in a part of the town (from the library's solid boxes): one character a cell of 1.25
// studs seen from above, at the height of a body (0.3 to 4.5 studs over the ground). '#' something a body hits, '.'
// free, '+' every 5 studs on the axes for reading coordinates. Run from the engine folder:
//   node ../series/tools/map.ts X0 Z0 X1 Z1 [--lib ../series/tests/town/lib]
import fs from 'node:fs';
import path from 'node:path';
import { Solids, STOPS_BODY, type ZoneSolids } from '../../sancho-engine/packages/assets/src/blocky-solid.ts';

const a = process.argv.slice(2);
const [x0, z0, x1, z1] = a.slice(0, 4).map(Number);
const li = a.indexOf('--lib'), lib = path.resolve(li >= 0 ? a[li + 1] : path.join(import.meta.dirname, '..', 'tests', 'town', 'lib'));
const idx = JSON.parse(fs.readFileSync(path.join(lib, 'zones/index.json'), 'utf8')) as { chunk: string }[];
const solids = new Solids(idx.map((z) => JSON.parse(fs.readFileSync(path.join(lib, `zones/${z.chunk}.solid.json`), 'utf8')) as ZoneSolids));
const C = 1.25;
const head = ['      '];
for (let x = x0; x <= x1; x += C) head.push(Math.abs(x % 10) < 1e-6 ? '|' : ' ');
console.log(`x от ${x0} до ${x1} (| каждые 10), z сверху вниз от ${z0} до ${z1}; # препятствие, . свободно`);
console.log(head.join(''));
for (let z = z0; z <= z1; z += C) {
  let row = `${String(z).padStart(6)}`;
  for (let x = x0; x <= x1; x += C) {
    let hit = false;
    for (const y of [0.4, 1.5, 2.6, 3.7, 4.4]) if (solids.inside([x + C / 2, y, z + C / 2], STOPS_BODY)) { hit = true; break; }
    row += hit ? '#' : '.';
  }
  console.log(row);
}
