// Draws again the faces of some heroes of a library from their skin files (series/skins/<id>.png and <id>.json), the
// way the engine's library build draws them, and writes only those pictures (and their lines of the manifest): the
// look of a face changes without building the whole town again.
//
//   node series/tools/refaces.mjs jj,jj_pajama [--lib series/tests/town/lib] [--skins series/skins]
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SERIES = path.resolve(HERE, '..');
const ENGINE = path.resolve(SERIES, '..', 'sancho-engine');
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i >= 0 ? args[i + 1] : d; };
const ids = (args[0] ?? '').split(',').filter(Boolean);
if (!ids.length) { console.log('refaces.mjs jj,jj_pajama [--lib DIR] [--skins DIR]'); process.exit(2); }
const LIB = path.resolve(opt('--lib', path.join(SERIES, 'tests', 'town', 'lib'))), SKINS = path.resolve(opt('--skins', path.join(SERIES, 'skins')));
const imp = (rel) => import(pathToFileURL(path.join(ENGINE, rel)).href);
const { heroFaces, skinHair, legacySkin, blockyHeroes } = await imp('packages/assets/src/blocky-skins.ts');
const { decodePng, encodePng } = await imp('packages/assets/src/png.ts');
const { libraryKey } = await imp('packages/assets/src/keys.ts');

// the colours a hero of a file starts from (blocky-library.ts FILE_LOOK), the painted hero's look when there is one
const FILE_LOOK = { iris: [90, 140, 220], irisDark: [30, 60, 130], lash: [48, 28, 16], brow: [70, 40, 22], mouth: [130, 46, 50], tongue: [236, 116, 120], blush: [244, 156, 156], white: [252, 252, 252] };
const painted = new Map(blockyHeroes().map((h) => [h.id, h]));
const manFile = path.join(LIB, 'manifest.json'), man = JSON.parse(fs.readFileSync(manFile, 'utf8'));
let written = 0;
for (const id of ids) {
  const img = decodePng(fs.readFileSync(path.join(SKINS, `${id}.png`)));
  const n = img.width * img.height, data = new Uint8Array(n * 4);
  for (let i = 0; i < n; i++) { for (let k = 0; k < 3; k++) data[i * 4 + k] = img.data[i * img.channels + k]; data[i * 4 + 3] = img.channels === 4 ? img.data[i * 4 + 3] : 255; }
  const old = img.width === 64 && img.height === 32, skin = old ? legacySkin({ width: 64, height: 32, data }) : { width: 64, height: 64, data };
  const cfgFile = path.join(SKINS, `${id}.json`), cfg = fs.existsSync(cfgFile) ? JSON.parse(fs.readFileSync(cfgFile, 'utf8')) : {};
  const base = painted.get(id)?.look ?? FILE_LOOK;
  const faces = heroFaces({ ...base, ...(cfg.look ?? {}), ...(cfg.eyeY !== undefined ? { eyeY: cfg.eyeY } : {}), ...(cfg.hairOver ? { hair: skinHair(skin) } : {}) }, { skin, top: cfg.faceTop });
  const asset = JSON.parse(fs.readFileSync(path.join(LIB, 'characters', `${id}.json`), 'utf8'));
  for (const [name, b] of Object.entries(faces)) {
    const key = asset.faces[name];
    if (!key) { console.log(`${id}: лица ${name} нет в библиотеке, пропущено`); continue; }
    const rel = `images/${libraryKey(key)}.png`, bytes = encodePng({ width: b.width, height: b.height, channels: 4, data: b.data });
    fs.writeFileSync(path.join(LIB, rel), bytes);
    const e = man.entries.find((x) => x.path === rel);
    if (e) { e.sha256 = createHash('sha256').update(bytes).digest('hex'); e.bytes = bytes.length; }
    written++;
  }
}
fs.writeFileSync(manFile, JSON.stringify(man, null, 1));
console.log(`лиц перерисовано: ${written} (${ids.join(', ')})`);
