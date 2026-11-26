// Кэш кадров движка (sancho-engine/.cache/segments): где он, сколько занято, сколько фильма уже нарисовано.
// Общие функции для studio/bin/cache.mjs и сервера студии (строка «В кэше» под фильмом во вкладке «Готовое»).
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

export const STUDIO = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
export const ROOT = path.dirname(STUDIO);
export const SERIES = path.join(ROOT, 'series');
export const ENGINE = path.join(ROOT, 'sancho-engine');
export const DATA = process.env.STUDIO_DATA_DIR ? path.resolve(process.env.STUDIO_DATA_DIR) : path.join(STUDIO, 'data');
export const OUT = path.join(DATA, 'cache');
export const SEGMENTS = process.env.SANCHO_SEGMENTS ? path.resolve(process.env.SANCHO_SEGMENTS) : path.join(ENGINE, '.cache', 'segments');
export const SOUND = path.join(path.dirname(SEGMENTS), 'sound');
export const NEED_GB = 300;   // норма владельца: на диске кэша свободно не меньше 300 ГБ
// фильм одним планом (эпизод 1): его библиотека и размер черновика, как у series/tools/render-film.py
export const PLAN_LIB = path.join(SERIES, 'tests', 'town', 'lib');
export const DRAFT = [1280, 720];

export const gb = (b) => `${(b / 1024 ** 3).toFixed(1)} ГБ`;

/** размер, число роликов и кадров в папке кэша (кадры: файлы <ключ>.frames рядом с роликами) */
export function usage(dir) {
  let bytes = 0, files = 0, segments = 0, frames = 0;
  let list = [];
  try { list = fs.readdirSync(dir, { withFileTypes: true }); } catch { return { bytes, files, segments, frames, missing: true }; }
  for (const e of list) {
    if (!e.isFile()) continue;
    const f = path.join(dir, e.name);
    try { bytes += fs.statSync(f).size; files++; } catch { continue; }
    if (e.name.endsWith('.mp4') && !e.name.startsWith('concat-')) segments++;
    else if (e.name.endsWith('.frames')) { try { frames += Number(fs.readFileSync(f, 'utf8')) || 0; } catch { /* */ } }
  }
  return { bytes, files, segments, frames };
}
export function diskFree(dir) {
  try { const s = fs.statfsSync(dir); return { free: s.bavail * s.bsize, size: s.blocks * s.bsize }; } catch { return null; }
}
/** где кэш на самом деле (через ссылку) */
export function realOf(dir) { try { return fs.realpathSync.native(dir); } catch { return dir; } }
export function isLink(dir) { try { return fs.lstatSync(dir).isSymbolicLink(); } catch { return false; } }

export function where() {
  const real = realOf(SEGMENTS), u = usage(SEGMENTS), d = diskFree(real), s = usage(SOUND);
  return { path: SEGMENTS, real, link: isLink(SEGMENTS) || real.toLowerCase() !== path.resolve(SEGMENTS).toLowerCase(), ...u, disk: d, needGb: NEED_GB, okFree: d ? d.free >= NEED_GB * 1024 ** 3 : null, sound: { path: SOUND, bytes: s.bytes, files: s.files } };
}

/** что фильм рисует: прогоны render-blocky (план, библиотека, флаги), как их делают инструменты фильма */
export function runsOf(ep, quality) {
  const render = path.join(SERIES, ep, 'render');
  if (fs.existsSync(path.join(render, 'film.json'))) {
    const flag = quality === 'final' ? ['--final'] : [];
    const tune = path.join(render, 'tune.json');
    if (fs.existsSync(tune)) flag.push('--tune', JSON.stringify(JSON.parse(fs.readFileSync(tune, 'utf8'))));
    let plan;
    if (quality === 'final') plan = fs.existsSync(path.join(render, 'film-final.json')) ? path.join(render, 'film-final.json') : path.join(render, 'film.json');
    else {
      // копия плана в размере черновика (как render-film.py), но своя: render/film-draft.json может сейчас рисоваться
      const film = JSON.parse(fs.readFileSync(path.join(render, 'film.json'), 'utf8'));
      film.width = DRAFT[0]; film.height = DRAFT[1];
      fs.mkdirSync(OUT, { recursive: true });
      plan = path.join(OUT, `${ep}-draft-plan.json`);
      fs.writeFileSync(plan, JSON.stringify(film));
    }
    return { kind: 'plan', runs: [{ id: ep, args: [plan, path.join(OUT, `${ep}.mp4`), '--lib', PLAN_LIB, ...flag] }] };
  }
  let text = '';
  try { text = fs.readFileSync(path.join(SERIES, ep, 'scenes', 'film-list.txt'), 'utf8'); } catch { return null; }
  const runs = [];
  for (const l of text.split(/\r?\n/)) {
    const m = /scenes[\\/]([^\\/]+)[\\/]([^\\/']+\.mp4)/i.exec(l);
    if (!m) continue;
    const plan = path.join(SERIES, ep, 'scenes', m[1], 'plan.json');
    if (fs.existsSync(plan)) runs.push({ id: m[1], args: [plan, path.join(OUT, `${m[1]}.mp4`), '--lib', path.join(SERIES, ep, 'lib')] });
  }
  return { kind: 'parts', runs };
}

export function laidOut(args) {
  const r = spawnSync(process.execPath, ['packages/backends/own/tools/render-blocky.ts', ...args, '--cache-plan'], {
    cwd: ENGINE, encoding: 'utf8', windowsHide: true, timeout: 30 * 60 * 1000, maxBuffer: 64 * 1024 * 1024,
    env: { ...process.env, NODE_NO_WARNINGS: '1' },
  });
  const out = r.stdout || '';
  if (r.status !== 0 || out.indexOf('{') < 0) return { error: ((r.stderr || '') + out).trim().split('\n').slice(-2).join(' ').slice(0, 300) || `код ${r.status}` };
  try { return JSON.parse(out.slice(out.indexOf('{'), out.lastIndexOf('}') + 1)); } catch (e) { return { error: e.message }; }
}

export function lastFilm(ep, quality = 'draft') {
  try { return JSON.parse(fs.readFileSync(path.join(OUT, `${ep}-${quality}.json`), 'utf8')); } catch { return null; }
}
export function films() {
  const out = [];
  try { for (const f of fs.readdirSync(OUT)) { const m = /^(.+)-(draft|final)\.json$/.exec(f); if (m && !f.endsWith('-plan.json')) { const r = lastFilm(m[1], m[2]); if (r) out.push(r); } } } catch { /* ещё не считали */ }
  return out;
}
export const pct = (r) => (r.frames ? Math.round((100 * r.cachedFrames) / r.frames) : 0);
export const words = (r) => `${r.ep} (${r.kind === 'parts' ? 'части' : r.quality === 'final' ? 'финал' : 'черновик'}): в кэше ${pct(r)}% фильма, планов ${r.cachedShots} из ${r.shots}, рисовать ${r.frames - r.cachedFrames} кадров${r.errors?.length ? `; не посчитано: ${r.errors.map((x) => x.id).join(', ')}` : ''} (посчитано ${new Date(r.at).toLocaleString('ru-RU')})`;
