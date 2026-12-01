// The spots of the places of town9 (series/world/town9-places.json, written by make-town9.py) as lines of a stage
// script: a hero is put on a spot by its name, the numbers come from the list; a ready shot of a recipe on a spot.
//
//   node series/tools/spot.mjs --list                          the places, their spots, the shots checked on each
//   node series/tools/spot.mjs JJ witch.cauldron [pose] [face] -> put JJ -418.8,-3.8,90 stand_neutral calm
//   node series/tools/spot.mjs --shot establish square.bench JJ [MIK [VIL,VIL2,VIL3]]
//        the lines of a ready shot: puts and a beat. The recipes (the shots of Gneef, sancho-engine/packages/staging,
//        the coordinator of 1 Dec 2026: «в роликах 6 и 8 их не хватало»):
//          establish   the place round the hero, up to a second (wide outside, full in a room)
//          enter       the partner stands, the hero runs into the frame beside him (medium on the partner)
//          face_close  the face big on the word (face)
//          crowd       the hero and three behind him start back from a fright, seen from above (high)
//   node series/tools/spot.mjs --verify --lib <lib> [--stage <stage.mjs>]
//        stages every recipe on every spot, checks it (render-blocky --check) and writes series/world/town9-shots.json:
//        which shot is clean on which spot. --list and --shot tell the result.
//   node series/tools/spot.mjs --tour [witch,mine]            a scene per place: two spots, a wide, a medium, a close
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { spawnSync } from 'node:child_process';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const FILE = path.join(HERE, '..', 'world', 'town9-places.json');
const SHOTS = path.join(HERE, '..', 'world', 'town9-shots.json');
const data = JSON.parse(fs.readFileSync(FILE, 'utf8'));
const spots = new Map(data.places.flatMap((p) => p.spots.map((s) => [s.id, { ...s, place: p }])));
const checked = fs.existsSync(SHOTS) ? JSON.parse(fs.readFileSync(SHOTS, 'utf8')) : null;
const r1 = (v) => Math.round(v * 10) / 10;

function spotOf(name) {
  const s = spots.get(name);
  if (!s) throw new Error(`точки «${name}» нет; список: node series/tools/spot.mjs --list`);
  return s;
}
export function put(who, name, pose = 'stand_neutral', face = 'calm') {
  return `put ${who} ${spotOf(name).at.join(',')} ${pose} ${face}`;
}
/** a point `fwd` studs ahead of the spot (the way its hero faces) and `side` studs to its right */
function off(s, fwd, side) {
  const y = (s.at[2] * Math.PI) / 180, f = [-Math.sin(y), -Math.cos(y)], r = [-f[1], f[0]];
  return [r1(s.at[0] + f[0] * fwd + r[0] * side), r1(s.at[1] + f[1] * fwd + r[1] * side)];
}
const yawTo = (a, b) => r1((Math.atan2(-(b[0] - a[0]), -(b[1] - a[1])) * 180) / Math.PI);

export const RECIPES = ['establish', 'enter', 'face_close', 'crowd'];
/** the lines of a ready shot: the puts of its cast and its beat */
export function shot(recipe, name, H = 'JJ', P = 'MIK', crowd = ['VIL', 'VIL2', 'VIL3']) {
  const s = spotOf(name), at = s.at.join(','), lines = [];
  if (recipe === 'establish') {
    const p = off(s, -1, 2.4);
    lines.push(`put ${H} ${at} stand_neutral calm`, `put ${P} ${p},${s.at[2]} stand_smile joy`, `beat ${s.inside ? 'full' : 'wide'} ${H} dur=1.0`);
  } else if (recipe === 'enter') {
    const p = off(s, 0, -2.4), from = off(s, 0, 9);
    lines.push(`put ${P} ${p},${yawTo(p, off(s, 6, -2.4))} stand_neutral calm`, `put ${H} ${from},${yawTo(from, s.at)} run_happy joy`,
      `beat medium ${P} dur=1.8 | ${H} walk ${s.at[0]},${s.at[1]} run @0.0 dur=0.8 | ${H} face joy @0.9 | ${P} face surprised @0.6`);
  } else if (recipe === 'face_close') {
    lines.push(`put ${H} ${at} stand_neutral calm`, `beat face ${H} dur=1.2 | ${H} face fear @0.1`);
  } else if (recipe === 'crowd') {
    const pts = [off(s, -3, -2.6), off(s, -3, 2.6), off(s, -5.5, 0)];
    lines.push(`put ${H} ${at} stand_neutral calm`, ...crowd.map((c, i) => `put ${c} ${pts[i % 3]},${s.at[2]} stand_neutral calm`),
      `beat high ${H} dur=1.6 | ${H} pose recoil_back @0.3 | ${H} face fear @0.3 | ${crowd.map((c) => `${c} pose scared_hands_up @0.35`).join(' | ')}`);
  } else throw new Error(`рецепта «${recipe}» нет (есть: ${RECIPES.join(', ')})`);
  return lines;
}
const castOf = (recipe, H, P, crowd) => (recipe === 'establish' || recipe === 'enter' ? [H, P] : recipe === 'crowd' ? [H, ...crowd] : [H]);

// what of the check is a fault of the shot (the lens, the bodies), not of a scene of one beat without lines
const FAULT = /^\s+(lens в блоке|sight \S+|veil \S+|fore \S+|empty black|wall \S+|ground \S+|bodies \S+): /;

async function verify(lib, stage, engine) {
  const { parseScript, buildScene } = await import(pathToFileURL(path.resolve(stage)).href);
  const tmp = fs.mkdtempSync(path.join(process.env.TEMP || process.env.TMP || '.', 'spot-'));
  const out = {};
  let n = 0, clean = 0;
  for (const p of data.places) for (const s of p.spots) for (const r of RECIPES) {
    const light = /ночь/.test(p.light ?? '') && !/день/.test(p.light ?? '') ? 'blocky-moon' : 'blocky-day';
    const text = [`=== v | ${r} ${s.id} | light=${light}`, `cast ${castOf(r, 'JJ', 'MIK', ['VIL', 'VIL2', 'VIL3']).join(' ')}`, ...shot(r, s.id)].join('\n') + '\n';
    const [sc] = parseScript(text, path.join(tmp, 'v.txt'));
    const { plan } = buildScene(sc, {});
    const file = path.join(tmp, 'plan.json');
    fs.writeFileSync(file, JSON.stringify(plan));
    const run = spawnSync(process.execPath, ['--no-warnings', path.join(engine, 'packages/backends/own/tools/render-blocky.ts'), file, 'nul', '--lib', path.resolve(lib), '--check'], { cwd: engine, encoding: 'utf8', maxBuffer: 1 << 26 });
    const faults = `${run.stdout}\n${run.stderr}`.split(/\r?\n/).filter((l) => FAULT.test(l)).map((l) => l.trim().slice(0, 160));
    ((out[s.id] ??= {})[r] = faults.length ? { ok: false, faults: [...new Set(faults)] } : { ok: true });
    n++; if (!faults.length) clean++;
    process.stderr.write(`${s.id} ${r}: ${faults.length ? 'НЕТ ' + faults[0] : 'чисто'}\n`);
  }
  fs.rmSync(tmp, { recursive: true, force: true });
  fs.writeFileSync(SHOTS, JSON.stringify({ checked: new Date().toISOString(), lib: path.relative(path.join(HERE, '..', '..'), path.resolve(lib)).split(path.sep).join('/'), spots: out }, null, 1));
  console.log(`ракурсы: чистых ${clean} из ${n}; записано ${path.relative(process.cwd(), SHOTS)}`);
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const a = process.argv.slice(2);
  const opt = (k, d) => { const i = a.indexOf(`--${k}`); return i >= 0 ? a[i + 1] : d; };
  if (a[0] === '--list' || !a.length) {
    for (const p of data.places) {
      console.log(`${p.id} [${p.zone}]: ${p.what} (свет: ${p.light ?? 'любой'})${p.door ? '' : ' — для погони входа нет'}`);
      for (const s of p.spots) {
        const ok = checked?.spots?.[s.id] ? RECIPES.filter((r) => checked.spots[s.id][r]?.ok) : null;
        console.log(`   ${s.id.padEnd(22)} ${s.at.join(',').padEnd(24)} ${s.what}${s.inside ? ' [внутри]' : ''}${ok ? `  ракурсы: ${ok.join(', ') || 'нет'}` : ''}`);
      }
    }
    process.exit(0);
  }
  if (a[0] === '--verify') {
    const ROOT = path.resolve(HERE, '..', '..');
    if (!opt('lib')) { console.error('--verify --lib <библиотека с городом и окраиной>'); process.exit(2); }
    await verify(opt('lib'), opt('stage', path.join(ROOT, 'series', 'ep8-vampire', 'tools', 'stage.mjs')), path.resolve(opt('engine', path.join(ROOT, 'sancho-engine'))));
    process.exit(0);
  }
  if (a[0] === '--shot') {
    const [, recipe, name, H = 'JJ', P = 'MIK', crowd = 'VIL,VIL2,VIL3'] = a;
    const c = checked?.spots?.[name]?.[recipe];
    if (c && !c.ok) console.error(`ВНИМАНИЕ: ${recipe} на ${name} не прошёл проверку: ${c.faults[0]}`);
    console.log(shot(recipe, name, H, P, crowd.split(',')).join('\n'));
    process.exit(0);
  }
  if (a[0] === '--tour') {
    const want = a[1] && !a[1].startsWith('--') ? a[1].split(',') : data.places.filter((p) => p.spots.length >= 2).map((p) => p.id);
    const out = [];
    for (const id of want) {
      const p = data.places.find((x) => x.id === id);
      if (!p || p.spots.length < 2) { console.error(`у места «${id}» меньше двух точек`); continue; }
      out.push(`=== t-${id} | Места: ${p.what.split(':')[0]} | light=${/ночь/.test(p.light ?? '') && !/день/.test(p.light ?? '') ? 'blocky-moon' : 'blocky-day'}`, 'cast JJ MIK',
        put('JJ', p.spots[0].id, 'stand_neutral', 'calm'), put('MIK', p.spots[1].id, 'stand_smile', 'joy'),
        `beat ${p.spots[0].inside ? 'medium' : 'wide'} JJ dur=2.2 | JJ pose look_left @0.3`, 'beat medium MIK dur=1.8 | MIK pose point_side_happy @0.3', 'beat close JJ dur=1.6 | JJ face fear @0.2', '');
    }
    process.stdout.write(out.join('\n'));
    process.exit(0);
  }
  console.log(put(a[0], a[1], a[2], a[3]));
}
