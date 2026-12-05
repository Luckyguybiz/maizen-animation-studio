// Sancho Studio Desktop App Server (Node 24 native HTTP, 127.0.0.1:4848, zero external npm dependencies)
// Bridges Sancho Engine, Blender 4.5.9 Engine v3, Local 3D Asset Studio (0-credit Meshy replacement),
// Self-Evolving Prompt Studio + 19/19 Zero-Regression Gate, 60fps Cinema Player, and Authentic Audio Library.

import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { execFile, spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const UI_DIR = path.join(__dirname, 'ui');
const STUDIO_ROOT = path.resolve(__dirname, '..'); // E:\Манйкрафт Анимации Майзен
const ENGINE_DIR = path.join(STUDIO_ROOT, 'blender-engine');
const SANCHO_DIR = path.join(STUDIO_ROOT, 'sancho-engine');
const SERIES_DIR = path.join(STUDIO_ROOT, 'series');
const STUDIO_DIR = path.join(STUDIO_ROOT, 'studio');
const ASSETS_CUSTOM_DIR = path.join(STUDIO_ROOT, 'assets_custom');
const THREE_DIR = path.join(SANCHO_DIR, 'node_modules', 'three');
const BLENDER_EXE = 'D:\\Codex-Video-Production\\tools\\blender-4.5.9-windows-x64\\blender.exe';

const HOST = '127.0.0.1';
const PORT = Number(process.env.SANCHO_STUDIO_PORT || 4848);

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.ico': 'image/x-icon',
  '.mp4': 'video/mp4',
  '.mp3': 'audio/mpeg',
  '.ogg': 'audio/ogg',
  '.wav': 'audio/wav',
  '.glb': 'model/gltf-binary',
  '.gltf': 'model/gltf+json',
  '.md': 'text/plain; charset=utf-8',
};

// Built-in 1-click 3D Minecraft asset presets for instant live demos (0 credits!)
const ASSET_PRESETS = [
  {
    id: 'LavaEscapeLever',
    title: 'Lava Escape Lever',
    titleRu: 'Лавовый рычаг побега',
    category: 'Interactive Prop',
    spec: {
      name: 'LavaEscapeLever',
      parts: [
        { name: 'CobbleBase', loc: [0, 0, 0.16], size: [0.84, 0.84, 0.32], rot_deg: [0, 0, 0], color: [0.34, 0.39, 0.46], roughness: 0.68, metallic: 0.0, emission: 0.0 },
        { name: 'ObsidianCollar', loc: [0, 0, 0.40], size: [0.58, 0.58, 0.18], rot_deg: [0, 0, 0], color: [0.11, 0.09, 0.16], roughness: 0.42, metallic: 0.15, emission: 0.0 },
        { name: 'GoldTrimFront', loc: [0, -0.30, 0.40], size: [0.44, 0.06, 0.10], rot_deg: [0, 0, 0], color: [0.95, 0.77, 0.25], roughness: 0.24, metallic: 0.85, emission: 0.0 },
        { name: 'IronSocket', loc: [0, 0, 0.54], size: [0.28, 0.34, 0.14], rot_deg: [0, 0, 0], color: [0.55, 0.59, 0.65], roughness: 0.28, metallic: 0.82, emission: 0.0 },
        { name: 'LeverShaft', loc: [0, -0.14, 0.86], size: [0.11, 0.11, 0.68], rot_deg: [24, 0, 0], color: [0.42, 0.28, 0.18], roughness: 0.62, metallic: 0.0, emission: 0.0 },
        { name: 'IronGripCollar', loc: [0, -0.24, 1.10], size: [0.16, 0.16, 0.12], rot_deg: [24, 0, 0], color: [0.62, 0.66, 0.72], roughness: 0.24, metallic: 0.86, emission: 0.0 },
        { name: 'LavaCrystalKnob', loc: [0, -0.30, 1.24], size: [0.24, 0.24, 0.24], rot_deg: [24, 0, 0], color: [1.0, 0.42, 0.05], roughness: 0.20, metallic: 0.0, emission: 2.6 },
        { name: 'WarningStripLeft', loc: [-0.38, -0.38, 0.16], size: [0.12, 0.12, 0.30], rot_deg: [0, 0, 0], color: [0.92, 0.18, 0.18], roughness: 0.45, metallic: 0.0, emission: 0.4 },
        { name: 'WarningStripRight', loc: [0.38, -0.38, 0.16], size: [0.12, 0.12, 0.30], rot_deg: [0, 0, 0], color: [0.92, 0.18, 0.18], roughness: 0.45, metallic: 0.0, emission: 0.4 },
      ],
    },
  },
  {
    id: 'NeonLaserTurret',
    title: 'Neon Laser Turret',
    titleRu: 'Неоновая лазерная турель',
    category: 'Security Prop',
    spec: {
      name: 'NeonLaserTurret',
      parts: [
        { name: 'ObsidianPlinth', loc: [0, 0, 0.18], size: [0.92, 0.92, 0.36], rot_deg: [0, 0, 0], color: [0.10, 0.08, 0.16], roughness: 0.40, metallic: 0.2, emission: 0.0 },
        { name: 'SteelColumn', loc: [0, 0, 0.62], size: [0.46, 0.46, 0.56], rot_deg: [0, 0, 0], color: [0.48, 0.52, 0.60], roughness: 0.30, metallic: 0.78, emission: 0.0 },
        { name: 'TurretHead', loc: [0, 0, 1.08], size: [0.64, 0.70, 0.44], rot_deg: [0, 0, 0], color: [0.22, 0.24, 0.32], roughness: 0.34, metallic: 0.72, emission: 0.0 },
        { name: 'EmitterRing', loc: [0, -0.38, 1.08], size: [0.34, 0.12, 0.34], rot_deg: [0, 0, 0], color: [0.85, 0.88, 0.94], roughness: 0.25, metallic: 0.85, emission: 0.0 },
        { name: 'PinkCoreLens', loc: [0, -0.45, 1.08], size: [0.22, 0.08, 0.22], rot_deg: [0, 0, 0], color: [1.0, 0.08, 0.52], roughness: 0.15, metallic: 0.0, emission: 2.8 },
        { name: 'TopBeacon', loc: [0, 0, 1.36], size: [0.20, 0.20, 0.14], rot_deg: [0, 0, 0], color: [1.0, 0.12, 0.42], roughness: 0.20, metallic: 0.0, emission: 2.2 },
      ],
    },
  },
  {
    id: 'RoyalGoldenChest',
    title: 'Royal Golden Chest',
    titleRu: 'Королевский золотой сундук',
    category: 'Loot / Reward',
    spec: {
      name: 'RoyalGoldenChest',
      parts: [
        { name: 'ChestBody', loc: [0, 0, 0.34], size: [1.04, 0.76, 0.68], rot_deg: [0, 0, 0], color: [0.58, 0.34, 0.14], roughness: 0.62, metallic: 0.0, emission: 0.0 },
        { name: 'ChestLid', loc: [0, 0, 0.76], size: [1.08, 0.80, 0.22], rot_deg: [0, 0, 0], color: [0.64, 0.38, 0.16], roughness: 0.58, metallic: 0.0, emission: 0.0 },
        { name: 'GoldBandLeft', loc: [-0.46, 0, 0.46], size: [0.14, 0.82, 0.86], rot_deg: [0, 0, 0], color: [0.96, 0.78, 0.20], roughness: 0.22, metallic: 0.9, emission: 0.0 },
        { name: 'GoldBandRight', loc: [0.46, 0, 0.46], size: [0.14, 0.82, 0.86], rot_deg: [0, 0, 0], color: [0.96, 0.78, 0.20], roughness: 0.22, metallic: 0.9, emission: 0.0 },
        { name: 'GoldLockPlate', loc: [0, -0.41, 0.64], size: [0.22, 0.08, 0.26], rot_deg: [0, 0, 0], color: [1.0, 0.84, 0.24], roughness: 0.20, metallic: 0.92, emission: 0.2 },
        { name: 'DiamondGem', loc: [0, -0.44, 0.64], size: [0.10, 0.06, 0.10], rot_deg: [0, 0, 0], color: [0.18, 0.88, 1.0], roughness: 0.12, metallic: 0.1, emission: 2.0 },
      ],
    },
  },
  {
    id: 'MegaDiamondTrophy',
    title: 'Mega Diamond Trophy',
    titleRu: 'Алмазный кубок победителя',
    category: 'Hero Prop',
    spec: {
      name: 'MegaDiamondTrophy',
      parts: [
        { name: 'PlinthBase', loc: [0, 0, 0.12], size: [0.78, 0.78, 0.24], rot_deg: [0, 0, 0], color: [0.14, 0.16, 0.22], roughness: 0.40, metallic: 0.35, emission: 0.0 },
        { name: 'GoldStep', loc: [0, 0, 0.30], size: [0.56, 0.56, 0.14], rot_deg: [0, 0, 0], color: [0.98, 0.80, 0.20], roughness: 0.22, metallic: 0.88, emission: 0.0 },
        { name: 'Stem', loc: [0, 0, 0.58], size: [0.20, 0.20, 0.46], rot_deg: [0, 0, 0], color: [0.96, 0.76, 0.18], roughness: 0.22, metallic: 0.90, emission: 0.0 },
        { name: 'CupBowl', loc: [0, 0, 1.00], size: [0.62, 0.62, 0.46], rot_deg: [0, 0, 0], color: [0.22, 0.90, 1.0], roughness: 0.16, metallic: 0.25, emission: 0.9 },
        { name: 'HandleLeft', loc: [-0.38, 0, 1.02], size: [0.16, 0.12, 0.32], rot_deg: [0, 0, 0], color: [0.98, 0.80, 0.20], roughness: 0.20, metallic: 0.90, emission: 0.0 },
        { name: 'HandleRight', loc: [0.38, 0, 1.02], size: [0.16, 0.12, 0.32], rot_deg: [0, 0, 0], color: [0.98, 0.80, 0.20], roughness: 0.20, metallic: 0.90, emission: 0.0 },
      ],
    },
  },
];

function runExec(cmd, args, opts = {}) {
  return new Promise((resolve) => {
    execFile(cmd, args, { windowsHide: true, maxBuffer: 16 * 1024 * 1024, timeout: opts.timeout ?? 120000, cwd: opts.cwd || STUDIO_ROOT }, (err, stdout, stderr) => {
      resolve({
        ok: !err,
        code: err ? (err.code ?? 1) : 0,
        stdout: (stdout || '').toString(),
        stderr: (stderr || '').toString(),
      });
    });
  });
}

function readJsonSafe(p, fallback = null) {
  try {
    if (!fs.existsSync(p)) return fallback;
    return JSON.parse(fs.readFileSync(p, 'utf8'));
  } catch {
    return fallback;
  }
}

function sendJson(res, status, data) {
  const body = JSON.stringify(data);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Cache-Control': 'no-store',
  });
  res.end(body);
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on('data', (c) => {
      size += c.length;
      if (size > 4 * 1024 * 1024) {
        reject(new Error('Body too large'));
        req.destroy();
        return;
      }
      chunks.push(c);
    });
    req.on('end', () => {
      try {
        const raw = Buffer.concat(chunks).toString('utf8');
        resolve(raw ? JSON.parse(raw) : {});
      } catch (e) {
        reject(e);
      }
    });
    req.on('error', reject);
  });
}

function serveFile(req, res, filePath) {
  if (!fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
    res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8' });
    res.end('Not found');
    return;
  }
  const stat = fs.statSync(filePath);
  const ext = path.extname(filePath).toLowerCase();
  const ctype = MIME[ext] || 'application/octet-stream';
  const range = req.headers.range;
  if (range) {
    const m = /^bytes=(\d*)-(\d*)$/.exec(range);
    if (m) {
      const start = m[1] ? parseInt(m[1], 10) : 0;
      const end = m[2] ? Math.min(parseInt(m[2], 10), stat.size - 1) : stat.size - 1;
      if (start <= end && start < stat.size) {
        res.writeHead(206, {
          'Content-Type': ctype,
          'Content-Range': `bytes ${start}-${end}/${stat.size}`,
          'Accept-Ranges': 'bytes',
          'Content-Length': end - start + 1,
          'Cache-Control': 'no-cache',
        });
        fs.createReadStream(filePath, { start, end }).pipe(res);
        return;
      }
    }
  }
  res.writeHead(200, {
    'Content-Type': ctype,
    'Content-Length': stat.size,
    'Accept-Ranges': 'bytes',
    'Cache-Control': ext === '.html' || ext === '.js' || ext === '.css' ? 'no-cache' : 'public, max-age=60',
  });
  fs.createReadStream(filePath).pipe(res);
}

function safeResolveUnder(roots, relOrAbs) {
  const resolved = path.resolve(relOrAbs);
  for (const r of roots) {
    const rr = path.resolve(r);
    if (resolved === rr || resolved.startsWith(rr + path.sep)) {
      return resolved;
    }
  }
  return null;
}

function mediaUrl(absPath) {
  return `/media?p=${encodeURIComponent(absPath)}`;
}

function scanGlbAssets() {
  const out = [];
  const roots = [ASSETS_CUSTOM_DIR, path.join(SERIES_DIR, 'ep7-giant-obby', 'assets_blender'), path.join(SERIES_DIR, 'ep6-prison', 'assets_3d')];
  const walk = (dir, source) => {
    if (!fs.existsSync(dir)) return;
    for (const ent of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, ent.name);
      if (ent.isDirectory()) {
        walk(full, source);
      } else if (ent.name.toLowerCase().endsWith('.glb')) {
        const st = fs.statSync(full);
        const base = ent.name.replace(/\.glb$/i, '');
        const folder = path.dirname(full);
        const previews = ['iso34', 'front', 'side', 'top34']
          .map((ang) => {
            const p1 = path.join(folder, `${base}_${ang}.png`);
            const p2 = path.join(folder, `${ang}.png`);
            if (fs.existsSync(p1)) return { angle: ang, url: mediaUrl(p1) };
            if (fs.existsSync(p2)) return { angle: ang, url: mediaUrl(p2) };
            return null;
          })
          .filter(Boolean);
        // Any other png in folder if named differently
        if (!previews.length) {
          for (const f of fs.readdirSync(folder)) {
            if (f.toLowerCase().endsWith('.png')) {
              previews.push({ angle: f.replace(/\.png$/i, ''), url: mediaUrl(path.join(folder, f)) });
            }
          }
        }
        const blendPath = path.join(folder, `${base}.blend`);
        out.push({
          id: base,
          name: base.replace(/_/g, ' '),
          source,
          glbPath: full,
          glbUrl: mediaUrl(full),
          blendPath: fs.existsSync(blendPath) ? blendPath : null,
          sizeKB: Math.round(st.size / 1024),
          updatedAt: st.mtime.toISOString(),
          previews,
        });
      }
    }
  };
  walk(roots[0], 'Custom Asset Studio');
  walk(roots[1], 'Episode 7 Obby');
  walk(roots[2], 'Episode 6 Prison');
  out.sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
  return out;
}

function scanEpisodes() {
  const episodes = [];
  const defs = [
    {
      id: 'ep6-prison',
      title: 'Dark Love Prison Escape (Full 60fps)',
      titleRu: 'Эпизод 6 · Побег из Лавовой Тюрьмы (60 fps)',
      engine: 'Blender 4.5.9 EEVEE Next v3',
      videos: [
        { id: 'ep6-min1', label: 'Минута 1 (Glass-Clean 16s · 60fps)', labelEn: 'Minute 1 (Glass-Clean 16s · 60fps)', path: path.join(SERIES_DIR, 'ep6-prison', 'render', 'minute1-blender.mp4') },
        { id: 'ep6-full', label: 'Полный фильм (8:11 · 10 актов · 60fps)', labelEn: 'Full Movie (8:11 · 10 acts · 60fps)', path: path.join(SERIES_DIR, 'ep6-prison', 'render', 'ep6-prison-blender-full.mp4') },
      ],
      sheet: path.join(SERIES_DIR, 'ep6-prison', 'render', 'blender_acts', 'full_movie_audit_36.jpg'),
      motionProfile: path.join(SERIES_DIR, 'ep6-prison', 'render', 'ep6-prison-motion-profile.json'),
      actsDir: path.join(SERIES_DIR, 'ep6-prison', 'render', 'blender_acts'),
    },
    {
      id: 'ep7-giant-obby',
      title: 'Giant Obby Challenge (60fps)',
      titleRu: 'Эпизод 7 · Гигантский Обби (60 fps)',
      engine: 'Blender 4.5.9 EEVEE Next v3',
      videos: [
        { id: 'ep7-full', label: 'Полный фильм (ep7-giant-obby)', labelEn: 'Full Movie (ep7-giant-obby)', path: path.join(SERIES_DIR, 'ep7-giant-obby', 'render', 'ep7-giant-obby-blender-full.mp4') },
      ],
      sheet: path.join(SERIES_DIR, 'ep7-giant-obby', 'render', 'blender_acts', 'full_movie_audit_36.jpg'),
      motionProfile: path.join(SERIES_DIR, 'ep7-giant-obby', 'render', 'ep7-giant-obby-motion-profile.json'),
    },
    {
      id: 'ep2-beach',
      title: 'Beach Adventure (Sancho WebGPU)',
      titleRu: 'Эпизод 2 · Пляж (Sancho WebGPU)',
      engine: 'Sancho Engine WebGPU',
      videos: [
        { id: 'ep2-prev', label: 'Превью 720p (ep2-beach)', labelEn: 'Preview 720p (ep2-beach)', path: path.join(SERIES_DIR, 'ep2-beach', 'film', 'ep2-beach-preview-720p.mp4') },
        { id: 'ep2-full', label: 'Полный фильм (8:28)', labelEn: 'Full Movie (8:28)', path: path.join(SERIES_DIR, 'ep2-beach', 'film', 'ep2-beach-8m28-before-night.mp4') },
      ],
    },
    {
      id: 'episode1',
      title: 'Sister Wedding Chaos (Sancho WebGPU)',
      titleRu: 'Эпизод 1 · Свадьба Сестры (Sancho WebGPU)',
      engine: 'Sancho Engine WebGPU',
      videos: [
        { id: 'ep1-prev', label: 'Превью 4 мин (720p)', labelEn: 'First 4 min Preview (720p)', path: path.join(SERIES_DIR, 'episode1', 'render', 'preview', 'episode1-preview-first4min-720p.mp4') },
      ],
    },
  ];

  for (const def of defs) {
    const videos = def.videos
      .filter((v) => fs.existsSync(v.path))
      .map((v) => {
        const st = fs.statSync(v.path);
        return {
          ...v,
          url: mediaUrl(v.path),
          sizeMB: Number((st.size / (1024 * 1024)).toFixed(1)),
          updatedAt: st.mtime.toISOString(),
        };
      });
    const acts = [];
    if (def.actsDir && fs.existsSync(def.actsDir)) {
      const order = ['act1', 'act2', 'act2b', 'act3', 'act4', 'act5', 'act6', 'act7', 'act8', 'act9'];
      for (const a of order) {
        const mp = path.join(def.actsDir, `${a}_meta.json`);
        const vp = path.join(def.actsDir, `${a}_muxed.mp4`);
        const meta = readJsonSafe(mp);
        const st = fs.existsSync(vp) ? fs.statSync(vp) : null;
        if (meta || st) {
          acts.push({
            id: a,
            shots: meta?.shots?.length ?? 0,
            seconds: meta?.seconds ?? 0,
            frames: meta?.frames ?? 0,
            sizeMB: st ? Number((st.size / (1024 * 1024)).toFixed(1)) : 0,
            updatedAt: st ? st.mtime.toISOString() : null,
            url: st ? mediaUrl(vp) : null,
          });
        }
      }
    }
    const mpData = def.motionProfile ? readJsonSafe(def.motionProfile) : null;
    episodes.push({
      id: def.id,
      title: def.title,
      titleRu: def.titleRu,
      engine: def.engine,
      videos,
      sheetUrl: def.sheet && fs.existsSync(def.sheet) ? mediaUrl(def.sheet) : null,
      acts,
      motionCheck: mpData?.check || null,
      motionSummary: mpData
        ? {
            seconds: mpData.seconds,
            shots: mpData.shots,
            cutsPerMin: mpData.cutsPerMin,
            fps: mpData.sourceFps,
          }
        : null,
    });
  }
  return episodes;
}

function loadMotionRefs() {
  const dir = path.join(STUDIO_DIR, 'motion-ref');
  const out = {};
  if (!fs.existsSync(dir)) return out;
  for (const f of fs.readdirSync(dir)) {
    if (f.endsWith('.json')) {
      const j = readJsonSafe(path.join(dir, f));
      if (j) out[f.replace(/\.json$/, '')] = {
        cameraShare: j.cameraShare,
        cameraSpeed: j.cameraSpeed,
        moveShare: j.moveShare,
        energy: j.energy,
        energyMoving: j.energyMoving,
        energyMovingP90: j.energyMovingP90,
        holdMedian: j.holdMedian,
        holdP90: j.holdP90,
        sourceFps: j.sourceFps,
        cutsPerMin: j.cutsPerMin,
      };
    }
  }
  return out;
}

function scanLibrary() {
  const skins = [];
  const skinDirs = [path.join(SERIES_DIR, 'ep6-prison', 'skins'), path.join(SERIES_DIR, 'skins')];
  const seen = new Set();
  for (const d of skinDirs) {
    if (!fs.existsSync(d)) continue;
    for (const f of fs.readdirSync(d)) {
      if (f.toLowerCase().endsWith('.png') && !seen.has(f)) {
        seen.add(f);
        const full = path.join(d, f);
        skins.push({ name: f.replace(/\.png$/i, ''), url: mediaUrl(full), path: full });
      }
    }
  }

  const music = [];
  const mdir = path.join(SERIES_DIR, 'sounds', 'music-km');
  if (fs.existsSync(mdir)) {
    for (const f of fs.readdirSync(mdir)) {
      if (f.toLowerCase().endsWith('.mp3')) {
        const full = path.join(mdir, f);
        music.push({ title: f.replace(/\.mp3$/i, ''), url: mediaUrl(full), sizeMB: Number((fs.statSync(full).size / (1024 * 1024)).toFixed(1)) });
      }
    }
  }

  const foley = [];
  const foleyGroups = ['block/iron_door', 'dig', 'liquid', 'mob/slime', 'minecart', 'random', 'step', 'damage', 'item/armor'];
  const allowedExts = new Set(['.ogg']);
  const blockedNames = new Set(['bow', 'bowhit1', 'bowhit2', 'bowhit3', 'bowhit4', 'fizz', 'levelup', 'orb', 'pop', 'successful_hit']);
  for (const g of foleyGroups) {
    const dir = path.join(SERIES_DIR, 'sounds', ...g.split('/'));
    if (!fs.existsSync(dir)) continue;
    for (const f of fs.readdirSync(dir)) {
      const ext = path.extname(f).toLowerCase();
      const stem = f.replace(/\.ogg$/i, '');
      if (allowedExts.has(ext) && !blockedNames.has(stem)) {
        const full = path.join(dir, f);
        foley.push({ id: `${g}/${stem}`, group: g, name: stem, url: mediaUrl(full) });
      }
    }
  }

  return { skins: skins.slice(0, 32), music, foley: foley.slice(0, 48) };
}

function scanPromptPacks() {
  const dir = path.join(SERIES_DIR, 'ep6-prison', 'prompts');
  if (!fs.existsSync(dir)) return { audit: [], files: [] };
  const audit = readJsonSafe(path.join(dir, 'prompt_audit_report.json'), []);
  const files = fs.readdirSync(dir)
    .filter((f) => f.endsWith('.md') || f.endsWith('.json'))
    .map((f) => ({
      name: f,
      content: fs.readFileSync(path.join(dir, f), 'utf8').slice(0, 14000),
    }));
  return { audit, files };
}

async function getGpuStatus() {
  const r = await runExec('node', [path.join(STUDIO_DIR, 'bin', 'gpu.mjs'), 'status'], { timeout: 10000 });
  return { ok: r.ok, text: (r.stdout || r.stderr || '').trim() };
}

const server = http.createServer(async (req, res) => {
  try {
    const url = new URL(req.url, `http://${HOST}:${PORT}`);
    const pn = url.pathname;

    // Static Three.js offline vendor files
    if (pn.startsWith('/vendor/three/')) {
      const rel = pn.slice('/vendor/three/'.length);
      const target = safeResolveUnder([THREE_DIR], path.join(THREE_DIR, rel));
      if (!target) { res.writeHead(403); res.end('Forbidden'); return; }
      serveFile(req, res, target);
      return;
    }

    // Media streaming (videos, images, GLB, audio) restricted strictly to STUDIO_ROOT
    if (pn === '/media') {
      const p = url.searchParams.get('p') || '';
      const target = safeResolveUnder([STUDIO_ROOT], p);
      if (!target) { res.writeHead(403); res.end('Forbidden'); return; }
      serveFile(req, res, target);
      return;
    }

    // Health check
    if (pn === '/api/health') {
      sendJson(res, 200, { ok: true, product: 'Sancho Studio', version: '1.0.0', port: PORT });
      return;
    }

    // Overview & Telemetry
    if (pn === '/api/overview') {
      const episodes = scanEpisodes();
      const assets = scanGlbAssets();
      const mem = readJsonSafe(path.join(ENGINE_DIR, 'prompt_memory.json'), {});
      const gpu = await getGpuStatus();
      const motionRefs = loadMotionRefs();
      sendJson(res, 200, {
        product: 'Sancho Studio',
        version: '1.0.0',
        platform: `${os.platform()} ${os.arch()}`,
        cpus: os.cpus().length,
        totalMemGB: Math.round(os.totalmem() / (1024 ** 3)),
        freeMemGB: Number((os.freemem() / (1024 ** 3)).toFixed(1)),
        blenderReady: fs.existsSync(BLENDER_EXE),
        episodes,
        assetsCount: assets.length,
        promptMemory: {
          version: mem.version || 1,
          baseline: mem.baseline || null,
          activeRulesCount: Object.values(mem.active_rules || {}).reduce((s, a) => s + (Array.isArray(a) ? a.length : 0), 0),
          bannedCount: (mem.banned_patterns || []).length,
          bannedPatterns: mem.banned_patterns || [],
        },
        gpu,
        motionRefs,
      });
      return;
    }

    // 3D Assets list + presets
    if (pn === '/api/assets' && req.method === 'GET') {
      sendJson(res, 200, { assets: scanGlbAssets(), presets: ASSET_PRESETS });
      return;
    }

    // Validate 3D Asset Spec via prompt_studio.validate_asset_spec (fast CPU <0.2s)
    if (pn === '/api/assets/validate-spec' && req.method === 'POST') {
      const body = await readBody(req);
      const spec = body.spec;
      const py = `
import json, sys
sys.path.insert(0, r'${ENGINE_DIR}')
import prompt_studio
spec = json.loads(sys.stdin.read())
print(json.dumps(prompt_studio.validate_asset_spec(spec), ensure_ascii=False))
`;
      const r = await new Promise((resolve) => {
        const ch = spawn('python', ['-c', py], { windowsHide: true });
        let out = '', err = '';
        ch.stdout.on('data', (d) => out += d);
        ch.stderr.on('data', (d) => err += d);
        ch.on('close', (code) => resolve({ ok: code === 0, out, err }));
        ch.stdin.write(JSON.stringify(spec));
        ch.stdin.end();
      });
      try {
        sendJson(res, 200, JSON.parse(r.out.trim()));
      } catch {
        sendJson(res, 500, { ok: false, errors: [r.err || 'Validation failed'] });
      }
      return;
    }

    // Live 3D Asset Generation (0-credit local Meshy replacement!)
    if (pn === '/api/assets/generate' && req.method === 'POST') {
      const body = await readBody(req);
      const spec = body.spec;
      if (!spec || !spec.name || !Array.isArray(spec.parts) || !spec.parts.length) {
        sendJson(res, 400, { ok: false, error: 'Укажите JSON-спецификацию с name и parts' });
        return;
      }
      const safeName = spec.name.replace(/[^a-zA-Z0-9_-]/g, '_').slice(0, 48) || 'CustomProp';
      spec.name = safeName;
      const outDir = path.join(ASSETS_CUSTOM_DIR, safeName);
      fs.mkdirSync(outDir, { recursive: true });
      const specPath = path.join(outDir, `${safeName}.json`);
      fs.writeFileSync(specPath, JSON.stringify(spec, null, 2), 'utf8');

      // Generate GLB + BLEND + 4-angle previews via Blender 4.5.9 (fast ~2.5s; skips preview if GPU busy if requested)
      const args = ['-b', '--python', path.join(ENGINE_DIR, 'asset_studio.py'), '--', '--spec', specPath, '--out', outDir, '--formats', 'glb,blend'];
      if (body.preview !== false) args.push('--preview');
      const r = await runExec(BLENDER_EXE, args, { timeout: 90000 });
      const glbPath = path.join(outDir, `${safeName}.glb`);
      if (!fs.existsSync(glbPath)) {
        sendJson(res, 500, { ok: false, error: r.stderr || r.stdout || 'Blender export failed' });
        return;
      }
      const all = scanGlbAssets();
      const created = all.find((a) => a.id === safeName) || null;
      sendJson(res, 200, { ok: true, asset: created, log: (r.stdout || '').slice(-1200) });
      return;
    }

    // Prompts status + memory + episode packs
    if (pn === '/api/prompts/status' && req.method === 'GET') {
      const mem = readJsonSafe(path.join(ENGINE_DIR, 'prompt_memory.json'), {});
      const packs = scanPromptPacks();
      sendJson(res, 200, { memory: mem, packs });
      return;
    }

    // Live Prompt Compile + Lint + Auto-Refine (real prompt_studio.py!)
    if (pn === '/api/prompts/compile' && req.method === 'POST') {
      const body = await readBody(req);
      const mode = String(body.mode || 'thumbnail');
      const idea = String(body.idea || 'JJ and Mikey escape from a glowing lava prison cell while Wolf Warden slams the alarm button');
      const title = String(body.title || 'LAVA PRISON ESCAPE');
      const badge = String(body.badge || 'OH NO!!');
      const cast = Array.isArray(body.cast) && body.cast.length ? body.cast : ['jj', 'mikey', 'wolf_warden'];
      const setKey = String(body.setKey || 'ligabka_prison');
      const rawDraft = String(body.rawDraft || '');

      const py = `
import json, sys
sys.path.insert(0, r'${ENGINE_DIR}')
import prompt_studio as ps
p = json.loads(sys.stdin.read())
mode = p['mode']
if mode == 'lint':
    txt = p['rawDraft'] or p['idea']
    res = ps.lint_prompt(txt, mode=p.get('lintMode','thumbnail'))
    ref = ps.refine_prompt(txt, mode=p.get('lintMode','thumbnail'))
    out = {'prompt': txt, 'lint': res, 'refined': ref}
elif mode == 'thumbnail':
    txt = ps.build_thumbnail_prompt(p['title'], p['badge'], p['cast'], p['setKey'], p['idea'])
    out = {'prompt': txt, 'lint': ps.lint_prompt(txt, mode='thumbnail')}
elif mode == 'concept':
    txt = ps.build_concept_prompt(p['idea'], p['cast'], set_key=p['setKey'])
    out = {'prompt': txt, 'lint': ps.lint_prompt(txt, mode='concept')}
elif mode == 'video':
    txt = ps.build_video_prompt(p['idea'], cast_keys=p['cast'], set_key=p['setKey'], duration_sec=4.0, engine='gemini')
    out = {'prompt': txt, 'lint': ps.lint_prompt(txt, mode='video')}
elif mode == 'skin':
    txt = ps.build_skin_prompt(p['title'], p['idea'])
    out = {'prompt': txt, 'lint': ps.lint_prompt(txt, mode='skin')}
elif mode == 'asset':
    txt = ps.build_asset_spec_prompt(p['title'].replace(' ',''), p['idea'], p['setKey'])
    out = {'prompt': txt, 'lint': ps.lint_prompt(txt, mode='asset')}
elif mode == 'critic':
    txt = ps.build_critic_prompt(p['title'], p['idea'], cast_keys=p['cast'])
    out = {'prompt': txt, 'lint': ps.lint_prompt(txt, mode='critic')}
else:
    txt = ps.build_concept_prompt(p['idea'], p['cast'], set_key=p['setKey'])
    out = {'prompt': txt, 'lint': ps.lint_prompt(txt, mode='concept')}
print(json.dumps(out, ensure_ascii=False))
`;
      const r = await new Promise((resolve) => {
        const ch = spawn('python', ['-c', py], { windowsHide: true });
        let out = '', err = '';
        ch.stdout.on('data', (d) => out += d);
        ch.stderr.on('data', (d) => err += d);
        ch.on('close', (code) => resolve({ ok: code === 0, out, err }));
        ch.stdin.write(JSON.stringify({ mode, idea, title, badge, cast, setKey, rawDraft, lintMode: body.lintMode || 'thumbnail' }));
        ch.stdin.end();
      });
      try {
        sendJson(res, 200, { ok: true, ...JSON.parse(r.out.trim()) });
      } catch {
        sendJson(res, 500, { ok: false, error: r.err || r.out || 'Compile failed' });
      }
      return;
    }

    // Live 19-Case Zero-Regression Gate
    if (pn === '/api/prompts/gate' && req.method === 'POST') {
      const r = await runExec('python', [path.join(ENGINE_DIR, 'prompt_evolver.py'), 'gate']);
      try {
        sendJson(res, 200, JSON.parse(r.stdout.trim()));
      } catch {
        sendJson(res, 500, { gate_pass: false, error: r.stderr || r.stdout });
      }
      return;
    }

    // Live Self-Evolve Rule Logging + Evolution
    if (pn === '/api/prompts/evolve' && req.method === 'POST') {
      const body = await readBody(req);
      if (body.ban || body.pattern) {
        const args = [
          path.join(ENGINE_DIR, 'prompt_evolver.py'), 'log',
          '--mode', String(body.mode || 'act'),
          '--result', String(body.result || 'fail'),
          '--score', String(Number(body.score || 40)),
        ];
        if (body.ban) args.push('--ban', String(body.ban));
        if (body.pattern) args.push('--pattern', String(body.pattern));
        if (body.note) args.push('--note', String(body.note));
        await runExec('python', args);
      }
      const ev = await runExec('python', [path.join(ENGINE_DIR, 'prompt_evolver.py'), 'evolve']);
      const mem = readJsonSafe(path.join(ENGINE_DIR, 'prompt_memory.json'), {});
      try {
        sendJson(res, 200, { ok: true, result: JSON.parse(ev.stdout.trim()), memory: mem });
      } catch {
        sendJson(res, 200, { ok: true, raw: ev.stdout, memory: mem });
      }
      return;
    }

    // Library (Skins, Music, Real Minecraft Physical Foley)
    if (pn === '/api/library' && req.method === 'GET') {
      sendJson(res, 200, scanLibrary());
      return;
    }

    // Live Stage.validate() across all 10 acts (CPU only, zero GPU impact!)
    if (pn === '/api/validate-acts' && req.method === 'POST') {
      const r = await runExec(BLENDER_EXE, ['-b', '--python', path.join(ENGINE_DIR, 'ep6_acts', 'validate_all.py')], { timeout: 120000 });
      const lines = (r.stdout + '\n' + r.stderr).split(/\r?\n/).filter((l) => /SUMMARY |ALL_10_OK|STAGE_VALIDATE|Error|Traceback/.test(l));
      sendJson(res, 200, { ok: lines.some((l) => l.includes('ALL_10_OK=True')), lines });
      return;
    }

    // Open local file/folder in Windows Explorer / default player
    if (pn === '/api/system/open-path' && req.method === 'POST') {
      const body = await readBody(req);
      const target = safeResolveUnder([STUDIO_ROOT], String(body.path || ''));
      if (!target || !fs.existsSync(target)) {
        sendJson(res, 404, { ok: false, error: 'Файл не найден' });
        return;
      }
      spawn('cmd.exe', ['/c', 'start', '', target], { windowsHide: true, detached: true, stdio: 'ignore' }).unref();
      sendJson(res, 200, { ok: true, opened: target });
      return;
    }

    // Serve SPA UI static files
    let fileRel = pn === '/' ? 'index.html' : pn.replace(/^\/+/, '');
    const uiTarget = safeResolveUnder([UI_DIR], path.join(UI_DIR, fileRel));
    if (uiTarget && fs.existsSync(uiTarget) && fs.statSync(uiTarget).isFile()) {
      serveFile(req, res, uiTarget);
      return;
    }
    serveFile(req, res, path.join(UI_DIR, 'index.html'));
  } catch (err) {
    sendJson(res, 500, { ok: false, error: String(err?.message || err) });
  }
});

server.listen(PORT, HOST, () => {
  console.log(`SANCHO_STUDIO_READY http://${HOST}:${PORT}`);
});
