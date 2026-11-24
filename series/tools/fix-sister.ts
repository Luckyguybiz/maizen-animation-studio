// Local tool of the series (not of the engine): the sister's skin as the reference shows her from behind. The skin from
// the profile ChioriUwU wears its hood up (a red head with a white band from behind) and has a grey strap on the thigh
// of the striped stocking; the reference shows brown hair all round the head and long hair down the back.
// Reads <skins>/jj_sister-original.png, writes <skins>/jj_sister.png and <skins>/jj_sister-hair.png (the box of hair).
import fs from 'node:fs';
import path from 'node:path';
import { decodePng, encodePng } from '@sancho/assets/png';
const dir = process.argv[2];
const img = decodePng(fs.readFileSync(path.join(dir, 'jj_sister-original.png')));
if (img.width !== 64 || img.height !== 64 || img.channels !== 4) throw new Error('jj_sister-original.png: нужен RGBA 64x64');
const d = new Uint8Array(img.data);
const hex = (x: number, y: number) => { const o = (y * 64 + x) * 4; return d[o + 3] < 8 ? '' : [d[o], d[o + 1], d[o + 2]].map((v) => v.toString(16).padStart(2, '0')).join(''); };
const set = (x: number, y: number, c: string | null) => { const o = (y * 64 + x) * 4; if (!c) { d[o + 3] = 0; return; } d[o] = parseInt(c.slice(0, 2), 16); d[o + 1] = parseInt(c.slice(2, 4), 16); d[o + 2] = parseInt(c.slice(4, 6), 16); d[o + 3] = 255; };
// the skin's own colours of hair, a strand a column
const HAIR = ['663425', '5b2d1e', '663425', '592b1b', '663425', '663425', '5b2d1e', '663425'];
const HOOD = new Set(['aa0000', 'fefefe']), STRAP = new Set(['4f524f', '5c615b', '616760']), CLIP = 'e81919';
let hair = 0, cleared = 0, strap = 0;
// the head's own layer: its sides, back, top and the rim round the face are hair where the hood was
for (const [x0, y0] of [[0, 8], [16, 8], [24, 8], [8, 0], [8, 8]]) for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) if (HOOD.has(hex(x0 + i, y0 + j))) { set(x0 + i, y0 + j, HAIR[i]); hair++; }
// the head's second layer: the hood's pieces go, the hair and the red clip stay
for (const [x0, y0] of [[32, 8], [48, 8], [56, 8], [40, 0], [48, 0]]) for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) if (HOOD.has(hex(x0 + i, y0 + j))) { set(x0 + i, y0 + j, null); cleared++; }
// the red clip of the second layer goes too (a pixel high, three long round the corner): it is a box of its own, as the
// reference has it (a cube at the temple); hair takes its place
for (const [x0, y0] of [[32, 8], [40, 8]]) for (let j = 0; j < 8; j++) for (let i = 0; i < 8; i++) if (hex(x0 + i, y0 + j) === CLIP) set(x0 + i, y0 + j, HAIR[i]);
// (the strap on the left thigh stays: the reference has it, frame 0:24)
void STRAP;
// the fringe of the second layer straight across, as the reference has it (0:58, 3:04): row 4 hair but for the parting
// in the middle (columns 3 and 4), from row 5 down hair only at the face's edges. The skin's own fringe came down to
// row 5 over the right eye's upper corner: a block of hair over the eye with a slit of skin beside it (the owner, 24.11)
for (const x of [0, 1, 2, 5, 6, 7]) set(40 + x, 12, HAIR[x]);
for (const x of [3, 4]) set(40 + x, 12, null);
for (let y = 13; y < 15; y++) for (let x = 1; x < 7; x++) set(40 + x, y, null);
fs.writeFileSync(path.join(dir, 'jj_sister.png'), encodePng({ width: 64, height: 64, channels: 4, data: d }));
// the hair down the back: a box 8 wide, 10 tall, 1 deep, unwrapped as the engine unwraps a box (18 by 11)
const W = 18, H = 11, b = new Uint8Array(W * H * 4);
for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { const c = HAIR[(x + 7) % 8], o = (y * W + x) * 4; b[o] = parseInt(c.slice(0, 2), 16); b[o + 1] = parseInt(c.slice(2, 4), 16); b[o + 2] = parseInt(c.slice(4, 6), 16); b[o + 3] = 255; }
fs.writeFileSync(path.join(dir, 'jj_sister-hair.png'), encodePng({ width: W, height: H, channels: 4, data: b }));
/** a picture of one colour pattern for a box (unwrapped as the engine unwraps a box: 2 (d + w) by d + h) */
const box = (name: string, [w, h, dd]: number[], colour: (x: number, y: number) => string) => {
  const bw = 2 * (dd + w), bh = dd + h, px = new Uint8Array(bw * bh * 4);
  for (let y = 0; y < bh; y++) for (let x = 0; x < bw; x++) { const c = colour(x, y), o = (y * bw + x) * 4; px[o] = parseInt(c.slice(0, 2), 16); px[o + 1] = parseInt(c.slice(2, 4), 16); px[o + 2] = parseInt(c.slice(4, 6), 16); px[o + 3] = 255; }
  fs.writeFileSync(path.join(dir, name), encodePng({ width: bw, height: bh, channels: 4, data: px }));
};
// the clip at the temple: a red cube
box('jj_sister-clip.png', [1, 1, 1], () => CLIP);
// a lock of hair over each shoulder: two strands, a lighter and a darker one
box('jj_sister-lock.png', [2, 6, 1], (x) => (x % 2 ? '4c2618' : '663425'));
// the hood behind the head: red, a white band near its lower edge, as the skin's own hood had
box('jj_sister-hood.png', [8, 4, 2], (_x, y) => (y === 4 ? 'fefefe' : 'aa0000'));
// the white top stands off the torso as a block, a grey row at its hem (the reference, frames 0:05 and 0:24)
// (6 wide, 5 tall and 2 deep since 24.11: the owner, «грудь больше должна быть»)
// a stepped pyramid on the chest (the owner, 24.11: «грудь пирамидкой как в рефе, чтобы выглядывала»): a wide plate 6x4x1
// and a narrower block 4x3x1 in front of it, a grey row at the plate's hem
box('jj_sister-top.png', [6, 4, 1], (_x, y) => (y === 4 ? 'd4d4d8' : 'fbfbfb'));
box('jj_sister-top2.png', [4, 3, 1], () => 'fbfbfb');
console.log(`голова: волосы вместо капюшона ${hair} пикселей, со второго слоя снято ${cleared}, ремешок ${strap}`);
