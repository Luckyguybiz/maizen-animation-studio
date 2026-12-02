#!/usr/bin/env node
// The hops of the fixers out of the fixes of a film's scenes (series/<film>/fix/<scene>.json, the field `wake` of a beat).
// The fixers answered the checks idle and frozen of a hero that only stood and breathed with hops of 0.16 blocks
// (20 in 14 scenes of video 9); the owner after video 10, 2 Dec 2026: «персонажи балуются». Since the engine of that day
// a body at rest is calm to those checks (it breathes by the life of the render), so the hops are not needed.
//
//   node series/tools/unwake.mjs --ep ep9-love-curse [--dry]
//
// Then stage the scenes anew (the film's tools/stage.mjs) and check them (--check). A scene whose fix file has no
// `wake` is not touched.
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SERIES = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const a = process.argv.slice(2), ep = a[a.indexOf('--ep') + 1], dry = a.includes('--dry');
if (!a.includes('--ep') || !ep) { console.error('node series/tools/unwake.mjs --ep <фильм> [--dry]'); process.exit(2); }
const dir = path.join(SERIES, ep, 'fix');
if (!fs.existsSync(dir)) { console.error(`нет ${dir}`); process.exit(2); }
let files = 0, hops = 0;
for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.json')).sort()) {
  const file = path.join(dir, f), text = fs.readFileSync(file, 'utf8'), fix = JSON.parse(text);
  let n = 0;
  for (const beat of Object.values(fix)) {
    if (!beat || typeof beat !== 'object' || !beat.wake) continue;
    for (const ts of Object.values(beat.wake)) n += [ts].flat().length;
    delete beat.wake;
  }
  if (!n) continue;
  files++; hops += n;
  console.log(`${f}: подскоков ${n}`);
  if (!dry) fs.writeFileSync(file, JSON.stringify(fix, null, 1) + (text.endsWith('\n') ? '\n' : ''));
}
console.log(`${ep}: ${dry ? 'было бы убрано' : 'убрано'} подскоков ${hops} в ${files} сценах${files && !dry ? '; поставь сцены заново и сделай --check' : ''}`);
