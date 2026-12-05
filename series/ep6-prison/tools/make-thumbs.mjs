// Generates 3 bespoke 1920x1080 3D engine thumbnail plans (A/B/C) for ep6-prison: ZERO AI slop!
// 1-to-1 Takuto/Ligabka composition: unobstructed expressive faces, sunlit skylight shadows, vibrant prison world!
//   node series/ep6-prison/tools/make-thumbs.mjs
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const EP = path.resolve(HERE, '..');
const OUT_DIR = path.join(EP, 'publish', 'thumbs');
fs.mkdirSync(OUT_DIR, { recursive: true });

// Yaw reference: 0 = North (-z), 180 = South (+z), 90 = West (-x), -90 = East (+x).
const plan = {
  id: 'ep6-thumbs',
  title: 'ep6-prison A/B/C 3D Thumbnails',
  fps: 30,
  width: 1920,
  height: 1080,
  life: false,
  steps: { look: 'reference' },
  flat_items: 'lens',
  cast: {
    JJP:  { role: 'jj_prisoner', outfit: 1 },
    SISP: { role: 'jj_sister_police', outfit: 1 },
    MIKG: { role: 'mikey_guard', outfit: 1 },
    MIKP: { role: 'mikey_prisoner', outfit: 1 },
  },
  speakers: {},
  lines: [],
  captions: [],
  accept: [],
  shots: [
    // THUMB A: Pink Love Prison Bars (1-to-1 Takuto/Ligabka viral #1 formula)
    // Left-center: terrified striped Prisoner JJ behind clean iron bars (face right between bars!), huge pink wall heart behind!
    // Right-foreground: Officer Dark JJ Sister (3D police cap, HEART EYES, blushing smile!) fully inside frame, holding Golden Key!
    {
      dur: 1.0,
      at: [0, 0, 0, 0],
      light: 'blocky-plain',
      cam: {
        on: 'JJP',
        eye: [15.8, 4.7, -8.3],
        look: [15.5, 4.3, -17.5],
        fov: 46,
      },
      actors: {
        JJP: {
          place: [14.3, -17.0, 174],
          pose: 'scared_hands_up',
          face: 'fear',
          act: [],
        },
        SISP: {
          place: [17.2, -12.6, -158],
          pose: 'proud_chest_out',
          face: 'love',
          props: [{ kind: 'key', hand: 'Right' }],
          act: [],
        },
      },
      props: [
        { kind: 'cell_door', at: [13.0, 0, -10.5], yaw: 90, scale: 1 },
        { kind: 'prison_bench', at: [5, 0, -27], yaw: 90, scale: 0.55 },
        { kind: 'alarm_lamp', at: [6.5, 0, 14], yaw: 0, scale: 0.75 },
      ],
      fx: [],
    },

    // THUMB B: Laser Vault Heist Panic (all 3 faces 100% unobstructed, glowing red lasers + authentic dark stone vault!)
    {
      dur: 1.0,
      at: [0, 0, 0, 0],
      light: 'blocky-plain',
      cam: {
        on: 'JJP',
        eye: [72.0, 4.7, 0.0],
        look: [83.0, 4.2, 0.0],
        fov: 48,
      },
      actors: {
        JJP: {
          place: [78.6, -2.5, 76],
          pose: 'scared_hands_up',
          face: 'fear',
          props: [{ kind: 'potion', hand: 'Right' }],
          act: [],
        },
        SISP: {
          place: [82.6, 0.0, 90],
          pose: 'evil_rub_hands',
          face: 'love',
          props: [{ kind: 'spellbook', hand: 'Right' }],
          act: [],
        },
        MIKP: {
          place: [78.8, 2.5, 104],
          pose: 'scared_hands_up',
          face: 'surprise',
          act: [],
        },
      },
      props: [
        { kind: 'laser_gate', at: [87, 0, 0], yaw: 90, scale: 1 },
        { kind: 'laser_gate', at: [95, 0, 0], yaw: 90, scale: 1 },
        { kind: 'alarm_lamp', at: [104, 0, -24], yaw: 0, scale: 0.75 },
      ],
      fx: [
        { type: 'hearts', on: 'SISP', t: 0.0, dur: 1.0, rate: 5, size: 0.85 },
      ],
    },

    // THUMB C: Secret Guard Mikey + Cake-Pickaxe Delivery (warm lantern corridor, crisp shadows, all 3 faces + cake-pickaxe clear!)
    {
      dur: 1.0,
      at: [0, 0, 0, 0],
      light: 'blocky-plain',
      cam: {
        on: 'MIKG',
        eye: [16.0, 4.6, -4.6],
        look: [16.0, 4.1, -14.5],
        fov: 46,
      },
      actors: {
        JJP: {
          place: [13.5, -17.6, 170],
          pose: 'scared_hands_up',
          face: 'surprise',
          act: [],
        },
        MIKG: {
          place: [15.9, -10.8, 176],
          pose: 'proud_chest_out',
          face: 'joy',
          act: [],
        },
        SISP: {
          place: [19.2, -12.4, -148],
          pose: 'hands_on_hips',
          face: 'anger',
          act: [],
        },
      },
      props: [
        { kind: 'cell_door', at: [16.25, 0, -13.75], yaw: 0, scale: 1 },
        // Crisp Minecraft-sized Cake-with-Pickaxe held right in front of Guard Mikey's waist/chest (never blocks his face!)
        { kind: 'cake_pickaxe', at: [14.3, 1.5, -9.8], yaw: 24, scale: 0.16 },
        { kind: 'alarm_lamp', at: [6.5, 0, 14], yaw: 0, scale: 0.75 },
      ],
      fx: [
        { type: 'angry', on: 'SISP', t: 0.1 },
      ],
    },
  ],
};

const outFile = path.join(OUT_DIR, 'thumbs-plan.json');
fs.writeFileSync(outFile, JSON.stringify(plan, null, 1));
console.log('Wrote v3 3D thumbnail plan:', outFile);
