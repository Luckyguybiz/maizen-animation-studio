// Стили движка (v1 / v2) и текстур-паки для Maizen Animation Studio.
// Хранит настройки эпизодов в studio/data/styles.json и сканирует series/texture-packs/.
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { PROJECT, SERIES, DATA, readJson, writeJsonAtomic, statSafe } from './common.mjs';
import { episodeDirs } from './production.mjs';

export const PACKS_DIR = path.join(SERIES, 'texture-packs');
export const STYLES_FILE = path.join(DATA, 'styles.json');
export const ENGINE_DIR = process.env.MAIZEN_ENGINE ? path.resolve(process.env.MAIZEN_ENGINE) : path.join(PROJECT, 'sancho-engine');

export const ENGINE_VERSIONS = [
  {
    id: 'v1',
    name: 'Движок v1 — Классика (Takuto / Mine-imator)',
    badge: 'v1 · Классика',
    desc: 'Чёткие плоские цвета скинов (toneMapping: none), матовые блоки, мягкий DOF 2, без блума и виньетки. Полная совместимость с Эпизодом 1 и Пляжем.',
    features: ['toneMapping: none', 'Матовые блоки', 'DOF 2', 'Без блума', '100% стиль Takuto'],
    lighting: 'blocky-plain',
    tune: {
      toneMapping: 'none', exposure: 1, sun: 3.0, ambient: 1.0, hemi: 0.85, shadowBias: 0.04, shadowNormalBias: 0.03,
      dof: 2, bloomScale: 0, bloomBase: 0, aoBoost: 0, blockRoughness: 0.98, floorRoughness: 0.98, floorSheen: 0,
      playerRoughness: 0.95, rimLight: 0, vignette: 0, chroma: 0,
    },
  },
  {
    id: 'v2',
    name: 'Движок v2 — Кино-Шейдеры (Ligabka / Blender Look)',
    badge: 'v2 · Шейдеры',
    desc: 'AgX кино-кривая, глубокий Ambient Occlusion в углах блоков, полуглянцевый пол с бликом, мягкий Bloom на окнах/лампах/лазерах, студийный контурный свет на героях, DOF 3, лёгкая виньетка и хроматическая аберрация (реф 8PRytF9rUuQ).',
    features: ['AgX кино-тон', 'Усиленный AO углов', 'Глянец плитки пола', 'Мягкий Bloom', 'Контурный свет героев', 'DOF 3 + виньетка + CA'],
    lighting: 'blocky-v2',
    tune: {
      toneMapping: 'agx', exposure: 1.24, sun: 2.85, ambient: 1.22, hemi: 0.98, shadowBias: 0.04, shadowNormalBias: 0.03,
      dof: 3.2, bloomScale: 0.70, bloomBase: 0.28, bloomThreshold: 0.78, bloomRadius: 0.66,
      aoBoost: 2.5, blockRoughness: 0.50, floorRoughness: 0.20, floorSheen: 0.22,
      playerRoughness: 0.70, rimLight: 0.18, vignette: 0.22, chroma: 0.0020,
    },
  },
];

const PREVIEW_TILES = ['grass_block_side', 'stone_bricks', 'oak_planks', 'quartz_block_bottom', 'iron_bars', 'bricks'];

export function listTexturePacks() {
  const out = [];
  if (fs.existsSync(PACKS_DIR)) {
    for (const ent of fs.readdirSync(PACKS_DIR, { withFileTypes: true }).sort((a, b) => a.name.localeCompare(b.name))) {
      if (!ent.isDirectory()) continue;
      const dir = path.join(PACKS_DIR, ent.name);
      const meta = readJson(path.join(dir, 'pack.json'), null);
      const blockDir = meta?.texturesDir ? path.resolve(PROJECT, meta.texturesDir) : path.join(dir, 'block');
      const hasBlocks = fs.existsSync(blockDir);
      const previewDir = fs.existsSync(path.join(dir, 'preview')) ? path.join(dir, 'preview') : blockDir;
      const previews = PREVIEW_TILES
        .filter((t) => fs.existsSync(path.join(previewDir, `${t}.png`)))
        .map((t) => ({ tile: t, url: `/api/styles/preview/${encodeURIComponent(ent.name)}/${encodeURIComponent(t)}.png` }));
      out.push({
        id: meta?.id || ent.name,
        name: meta?.name || ent.name,
        desc: meta?.desc || 'Пользовательский текстур-пак (поддерживаются PNG 16×16, 32×32, 64×64).',
        resolution: meta?.resolution || 16,
        engineHint: meta?.engineHint || 'v2',
        builtin: !!meta?.builtin,
        ready: hasBlocks,
        texturesDir: path.relative(PROJECT, blockDir).replace(/\\/g, '/'),
        previews,
      });
    }
  }
  return out;
}

export function previewTilePath(packId, file) {
  if (!/^[a-zA-Z0-9_-]+$/.test(packId) || !/^[a-z0-9_]+\.png$/.test(file)) return null;
  const dir = path.join(PACKS_DIR, packId);
  const p1 = path.join(dir, 'preview', file);
  if (statSafe(p1)) return p1;
  const p2 = path.join(dir, 'block', file);
  if (statSafe(p2)) return p2;
  const p3 = path.join(ENGINE_DIR, '.cache', 'blocky', 'textures-26.3', 'block', file);
  return statSafe(p3) ? p3 : null;
}

export function loadStylesConfig() {
  const cfg = readJson(STYLES_FILE, null);
  return cfg && typeof cfg === 'object' ? { defaultEngine: cfg.defaultEngine || 'v1', defaultPack: cfg.defaultPack || 'vanilla-16', episodes: cfg.episodes || {} }
    : { defaultEngine: 'v1', defaultPack: 'vanilla-16', episodes: { 'ep6-prison': { engine: 'v2', pack: 'ligabka-clean' } } };
}

export function saveStylesConfig(cfg) {
  writeJsonAtomic(STYLES_FILE, cfg);
}

/** Detect current engine version baked in series/<ep>/lib/library.json */
function detectLibEngine(ep) {
  const libJson = readJson(path.join(SERIES, ep, 'lib', 'library.json'), null);
  if (!libJson?.look?.tune) return null;
  const t = libJson.look.tune;
  return (t.toneMapping === 'agx' || (t.aoBoost ?? 0) > 0.5) ? 'v2' : 'v1';
}

export function stylesState() {
  const cfg = loadStylesConfig();
  const packs = listTexturePacks();
  const eps = episodeDirs().map((ep) => {
    const saved = cfg.episodes[ep] || {};
    const detected = detectLibEngine(ep);
    const hasLib = !!statSafe(path.join(SERIES, ep, 'lib', 'library.json'));
    const worldFiles = fs.existsSync(path.join(SERIES, ep, 'world'))
      ? fs.readdirSync(path.join(SERIES, ep, 'world')).filter((f) => f.endsWith('.json'))
      : [];
    return {
      ep,
      engine: saved.engine || detected || cfg.defaultEngine || 'v1',
      pack: saved.pack || cfg.defaultPack || 'vanilla-16',
      libEngine: detected,
      hasLib,
      world: worldFiles[0] || null,
    };
  });
  return {
    engines: ENGINE_VERSIONS,
    packs,
    packsFolder: path.relative(PROJECT, PACKS_DIR).replace(/\\/g, '/'),
    defaultEngine: cfg.defaultEngine,
    defaultPack: cfg.defaultPack,
    episodes: eps,
  };
}

/** Update library.json tune in-place immediately (instant switch for v1 <-> v2 shaders without rebuilding geometry!) */
export function patchLibraryTune(ep, engineId) {
  const ver = ENGINE_VERSIONS.find((v) => v.id === engineId);
  if (!ver) throw new Error(`Неизвестная версия движка: ${engineId}`);
  const libFile = path.join(SERIES, ep, 'lib', 'library.json');
  const lib = readJson(libFile, null);
  if (!lib) return { patched: false, reason: 'no library.json' };
  const base = lib.look?.tune || {};
  lib.look = { ...(lib.look || { pixel: true }), pixel: true, tune: { ...base, ...ver.tune } };
  if (fs.existsSync(path.join(SERIES, ep, 'lib', 'lighting', `${ver.lighting}.json`))) {
    lib.lighting = `lighting/${ver.lighting}.json`;
  }
  writeJsonAtomic(libFile, lib);
  return { patched: true };
}

/** Rebuild episode library atlas asynchronously with chosen texture pack & engine look via cli-blocky.ts */
export function rebuildEpisodeLibrary(ep, engineId, packId) {
  const packs = listTexturePacks();
  const pack = packs.find((x) => x.id === packId);
  if (!pack || !pack.ready) throw new Error(`Текстур-пак не найден: ${packId}`);
  const worldDir = path.join(SERIES, ep, 'world');
  const worlds = fs.existsSync(worldDir) ? fs.readdirSync(worldDir).filter((f) => f.endsWith('.json')) : [];
  if (!worlds.length) throw new Error(`У эпизода ${ep} нет world/*.json для пересборки`);
  const sceneFile = path.join(worldDir, worlds[0]);
  const outLib = path.join(SERIES, ep, 'lib');
  const skinsDir = path.join(SERIES, ep, 'skins');
  const texDir = path.resolve(PROJECT, pack.texturesDir);
  const args = [
    '--no-warnings',
    path.join(ENGINE_DIR, 'packages', 'assets', 'src', 'cli-blocky.ts'),
    '--scene', sceneFile,
    '--out', outLib,
    '--textures', texDir,
    '--look', engineId === 'v2' ? 'v2' : 'reference',
  ];
  if (fs.existsSync(skinsDir)) args.push('--skins', skinsDir);
  const child = spawn(process.execPath, args, { cwd: ENGINE_DIR, windowsHide: true, stdio: 'pipe' });
  return new Promise((resolve, reject) => {
    let out = '', err = '';
    child.stdout.on('data', (d) => (out += d));
    child.stderr.on('data', (d) => (err += d));
    child.on('close', (code) => {
      if (code === 0) resolve({ ok: true, out: out.slice(-1000) });
      else reject(new Error(`cli-blocky код ${code}: ${(err || out).slice(-400)}`));
    });
  });
}
