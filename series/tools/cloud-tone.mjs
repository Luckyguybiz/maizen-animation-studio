// The clouds of a library: how much of the sky they cover. The game's flat clouds are built as glowing white boxes
// (blocky-library.ts, Neon): over a night sky they read as white holes (the vampires, v01, 1 Dec 2026). The game itself
// darkens them by the time of day only under its own light (lighting: 'game'); a library lit by the presets
// (blocky-moon, blocky-sunset) keeps them white. A film of the night gives them the grey of the game's night clouds
// (--color, opaque: see-through boxes showed their overlaps as layers of glass, the trial of 1 Dec 2026); --cover makes
// them see-through instead (a film that is half day).
//
//   node series/tools/cloud-tone.mjs <library dir> [--color 72,76,96] [--cover 0.3] [--dry]
//
// Writes the cloud parts of every zone of the library and their manifest entries. Only the films of this library are
// drawn again (its key changes); the cache of every other film stays.
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';

const a = process.argv.slice(2), lib = a.find((x) => !x.startsWith('--'));
const opt = (k, d) => { const i = a.indexOf(`--${k}`); return i >= 0 ? a[i + 1] : d; };
const cover = Number(opt('cover', '1')), dry = a.includes('--dry'), color = (opt('color', a.includes('--cover') ? '255,255,255' : '72,76,96')).split(',').map(Number);
if (!lib || !fs.existsSync(path.join(lib, 'zones', 'index.json')) || !(cover > 0 && cover <= 1) || color.length !== 3 || color.some((c) => !(c >= 0 && c <= 255))) {
  console.error('node series/tools/cloud-tone.mjs <library dir> [--color r,g,b] [--cover 0.3] [--dry]: library with zones/index.json, cover in (0, 1]');
  process.exit(2);
}
const t = Math.round((1 - cover) * 100) / 100, CLOUD = /\.cloud\d+$/;
const manifestFile = path.join(lib, 'manifest.json'), manifest = JSON.parse(fs.readFileSync(manifestFile, 'utf8'));
let total = 0;
for (const z of JSON.parse(fs.readFileSync(path.join(lib, 'zones', 'index.json'), 'utf8'))) {
  const rel = `zones/${z.id}.json`, file = path.join(lib, rel);
  if (!fs.existsSync(file)) continue;
  const zone = JSON.parse(fs.readFileSync(file, 'utf8')), parts = Array.isArray(zone) ? zone : zone.parts;
  let n = 0;
  for (const p of parts ?? []) if (CLOUD.test(p.path ?? '') && (p.transparency !== t || String(p.color) !== String(color))) { p.transparency = t; p.color = color; n++; }
  const all = (parts ?? []).filter((p) => CLOUD.test(p.path ?? '')).length;
  console.log(`${rel}: облаков ${all}, меняется ${n} (цвет ${color}, прозрачность ${t})`);
  if (!n || dry) continue;
  const text = JSON.stringify(zone);
  fs.writeFileSync(file, text);
  const e = manifest.entries?.find((x) => x.path === rel);
  if (e) { e.sha256 = createHash('sha256').update(text).digest('hex'); e.bytes = Buffer.byteLength(text); }
  total += n;
}
if (total && !dry) fs.writeFileSync(manifestFile, JSON.stringify(manifest, null, 1));
console.log(dry ? 'проба: ничего не записано' : `записано: облаков ${total}`);
