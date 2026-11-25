// A scene of the script tried alone: parsed, staged by the engine (stagekit.mjs buildScene) and checked
// (render-blocky --check), without touching the episode's plans. For writing a new scene: the same format as
// series/episode1/script/*.txt, one or more scenes in the file.
//
//   node series/tools/try-scene.mjs FILE.txt [--only s18,s20] [--keep]
//
// Prints the scene's length, its lines without a take (they get a guessed length), the gaps of the check (no render
// starts on them) and the misses of the standard that belong to a scene (the film-wide ones, such as the share of
// faces, the speech, the music, the place shown first, are measured on the film and left out here).
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseScript, buildScene } from './stagekit.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SERIES = path.resolve(HERE, '..');
const ENGINE = path.resolve(SERIES, '..', 'sancho-engine');
const LIB = path.join(SERIES, 'tests', 'town', 'lib');
const file = process.argv[2];
if (!file) { console.log('node series/tools/try-scene.mjs FILE.txt'); process.exit(2); }
const takesFile = path.join(SERIES, 'episode1', 'voice', 'takes.json');
const takes = fs.existsSync(takesFile) ? JSON.parse(fs.readFileSync(takesFile, 'utf8')) : {};
const FILM_WIDE = /^(faces|wpm|speech|action|music|air|establishing|words|face art|still |silence: план 1,)/;
let bad = 0;
const onlyArg = process.argv.indexOf('--only'), only = onlyArg > 0 ? new Set(process.argv[onlyArg + 1].split(',')) : null;
for (const sc of parseScript(fs.readFileSync(file, 'utf8'), file).filter((x) => !only || only.has(x.id))) {
  let built;
  try { built = buildScene(sc, takes); } catch (e) { console.log(`${sc.id}: НЕ СОБРАЛАСЬ: ${e.message}`); bad++; continue; }
  const { plan, wanted } = built;
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'try-scene-'));
  const pf = path.join(dir, `${sc.id}.json`);
  fs.writeFileSync(pf, JSON.stringify(plan));
  const r = spawnSync(process.execPath, ['packages/backends/own/tools/render-blocky.ts', pf, 'x.mp4', '--lib', LIB, '--check'], { cwd: ENGINE, encoding: 'utf8', windowsHide: true });
  const out = (r.stdout ?? '') + (r.stderr ?? '');
  const dur = plan.shots.reduce((t, s) => t + s.dur, 0);
  console.log(`${sc.id}: ${dur.toFixed(1)} с, планов ${plan.shots.length}, реплик ${plan.lines.length} (без дубля ${wanted.length}: длина угадана)`);
  let mode = null;
  for (const line of out.split(/\r?\n/)) {
    if (/пропуски \(/.test(line)) { mode = 'gap'; console.log(`  ПРОПУСКИ (рендер не начнётся):`); continue; }
    if (/^стандарт: промахи/.test(line)) { mode = 'norm'; console.log(`  СТАНДАРТ:`); continue; }
    if (/^ступни:/.test(line)) { mode = null; continue; }
    if (!/^\s+\S/.test(line)) { if (!line.startsWith('план')) mode = null; continue; }
    if (!mode) continue;
    const t = line.trim();
    if (/^sound /.test(t)) continue;
    if (mode === 'norm' && FILM_WIDE.test(t)) continue;
    console.log(`    ${t.slice(0, 220)}`);
    bad++;
  }
  console.log(`  биты по планам (план -> бит, с 0): ${plan._beatOf.join(' ')}`);
  if (!process.argv.includes('--keep')) fs.rmSync(dir, { recursive: true, force: true }); else console.log(`  план: ${pf}`);
}
process.exit(bad ? 1 : 0);
