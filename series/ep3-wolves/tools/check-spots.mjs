// Every hero's and creature's spot of every plan of ep3-wolves checked against the solid blocks of the library's world:
// a body standing in the rock (the den's hill over the wolves by Dad's oak) or under the ground.
//   node series/ep3-wolves/tools/check-spots.mjs   (after a build of the plans; the blocks from the library lib/)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const EP = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const { solidAt } = await import(new URL('./stage.mjs', import.meta.url).href);
const bad = [];
for (const id of fs.readdirSync(path.join(EP, 'scenes')).sort()) {
  const f = path.join(EP, 'scenes', id, 'plan.json');
  if (!fs.existsSync(f)) continue;
  const plan = JSON.parse(fs.readFileSync(f, 'utf8'));
  const seen = new Set();
  plan.shots.forEach((s, k) => {
    for (const [who, a] of Object.entries(s.actors ?? {})) {
      if (who === 'CAM' || !Array.isArray(a.place)) continue;
      const [x, z, , h = 0] = a.place, key = `${who}@${x},${z},${h}`;
      if (seen.has(key)) continue; seen.add(key);
      if (solidAt([x, h + 0.6, z]) || solidAt([x, h + 2.2, z])) bad.push(`${id} план ${k + 1}: ${who} в блоке на ${x}, ${h}, ${z}`);
    }
    for (const q of s.props ?? []) {
      if (!/^wolf_|^chicken_|^mikey_shell/.test(q.kind)) continue;
      for (const p of [q.at, q.to].filter(Boolean)) {
        const key = `${q.kind}@${p.join(',')}`;
        if (seen.has(key)) continue; seen.add(key);
        if (solidAt([p[0], p[1] + 0.6, p[2]])) bad.push(`${id} план ${k + 1}: ${q.kind} в блоке на ${p.map((v) => Math.round(v * 10) / 10).join(', ')}`);
      }
    }
  });
}
console.log(bad.length ? bad.join('\n') : 'все места в воздухе');
console.log(`итого в блоке: ${bad.length}`);
