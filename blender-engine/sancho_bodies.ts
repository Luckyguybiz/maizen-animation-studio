// The blocky bodies of a sancho library as plain meshes for Blender (blender-engine/sancho_film.py): every character
// drawn the way the engine's own renderer draws it (packages/render/src/browser/player.ts): six boxes of the 64x64 skin
// and their second layer, an arm and a leg in two halves (the lower one turns at the limb's middle by the state's
// `bend`), the boxes a body wears (extras), the plane of the face and of its sign. Geometry in studs in the part's own
// frame, uvs with v down as the skin is drawn.
//
//   node --no-warnings blender-engine/sancho_bodies.ts <lib dir> <out.json>      (any folder)
import fs from 'node:fs';
import path from 'node:path';
import { SKIN_PX, extraBox, facePlane, shellMesh, skinBox, skinHalfBox, type BoxMesh, type ShellCell } from '../sancho-engine/packages/assets/src/blocky-player.ts';

const PARTS = ['Head', 'Torso', 'Right Arm', 'Left Arm', 'Right Leg', 'Left Leg'] as const;
type Part = (typeof PARTS)[number];
const isArm = (p: Part): p is 'Right Arm' | 'Left Arm' | 'Right Leg' | 'Left Leg' => p !== 'Head' && p !== 'Torso';
const OVER = { Head: 0.5, other: 0.25 };

function sticker(): BoxMesh {
  const h = 6 * SKIN_PX, z = -(4 + 1.25) * SKIN_PX;
  return { positions: [h, h, z, -h, h, z, -h, -h, z, h, -h, z], normals: [0, 0, -1, 0, 0, -1, 0, 0, -1, 0, 0, -1], uvs: [0, 0, 1, 0, 1, 1, 0, 1], indices: [0, 2, 1, 0, 3, 2] };
}

/** an extra box placed on its part as player.ts places it: scaled, turned x then y then z, moved by its offset */
function placed(m: BoxMesh, e: { scale?: number; rot?: number[]; offset: number[] }): BoxMesh {
  const d = Math.PI / 180, s = e.scale && e.scale !== 1 ? e.scale : 1;
  const rx = (e.rot?.[0] ?? 0) * d, ry = (e.rot?.[1] ?? 0) * d, rz = (e.rot?.[2] ?? 0) * d;
  const turn = (v: number[]): number[] => {
    let [x, y, z] = v;
    [y, z] = [y * Math.cos(rx) - z * Math.sin(rx), y * Math.sin(rx) + z * Math.cos(rx)];
    [x, z] = [x * Math.cos(ry) + z * Math.sin(ry), -x * Math.sin(ry) + z * Math.cos(ry)];
    [x, y] = [x * Math.cos(rz) - y * Math.sin(rz), x * Math.sin(rz) + y * Math.cos(rz)];
    return [x, y, z];
  };
  const P: number[] = [], N: number[] = [];
  for (let i = 0; i < m.positions.length; i += 3) {
    const p = turn([m.positions[i] * s, m.positions[i + 1] * s, m.positions[i + 2] * s]);
    P.push(p[0] + e.offset[0] * SKIN_PX, p[1] + e.offset[1] * SKIN_PX, p[2] + e.offset[2] * SKIN_PX);
    N.push(...turn([m.normals[i], m.normals[i + 1], m.normals[i + 2]]));
  }
  return { positions: P, normals: N, uvs: m.uvs, indices: m.indices };
}

const [lib, out] = process.argv.slice(2);
const bodies: Record<string, unknown> = {};
for (const f of fs.readdirSync(path.join(lib, 'characters')).filter((x) => x.endsWith('.json'))) {
  const a = JSON.parse(fs.readFileSync(path.join(lib, 'characters', f), 'utf8'));
  if (!a.skin) continue;
  const model = a.skin.model ?? 'wide', hat = a.skin.hat;
  const parts: Record<string, unknown> = {};
  for (const p of PARTS) {
    const cells: ShellCell[] = [];
    if (p === 'Head' && hat) for (let i = 0; i + 4 < hat.cells.length; i += 5) cells.push({ x: hat.cells[i], y: hat.cells[i + 1], z: hat.cells[i + 2], u: hat.cells[i + 3], v: hat.cells[i + 4] });
    parts[p] = {
      base: isArm(p) ? skinHalfBox(p, 'upper', 'base', 0, model) : skinBox(p, 'base', 0, model),
      over: p === 'Head' && hat ? shellMesh(cells, p, hat.thick, model) : isArm(p) ? skinHalfBox(p, 'upper', 'over', OVER.other, model) : skinBox(p, 'over', p === 'Head' ? OVER.Head : OVER.other, model),
      ...(isArm(p) ? { fore: skinHalfBox(p, 'lower', 'base', 0, model), foreOver: skinHalfBox(p, 'lower', 'over', OVER.other, model) } : {}),
    };
  }
  const extras = (a.extras ?? []).map((e: { name: string; attach: string; size: number[]; offset: number[]; image: string; scale?: number; rot?: number[] }) =>
    ({ name: e.name, attach: e.attach, image: e.image, mesh: placed(extraBox(e.size), e) }));
  bodies[a.id] = { skin: a.skin.image, model, parts, extras, face: facePlane(), sticker: sticker(), faces: a.faces, defaultFace: a.defaultFace };
}
fs.writeFileSync(out, JSON.stringify(bodies));
console.log(`bodies ${Object.keys(bodies).length} -> ${out}`);
