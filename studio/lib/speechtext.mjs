// Реплика, в тексте которой не речь, находится до заказа голоса, по всем репликам фильма сразу.
//
// Заметки менеджера #180 и #184 (пляж): «на голосе эффект сна нужно отметить храпом, а не произнесением букв Z», «звук
// чихания не реалистичен». Звук тела был написан в тексте реплики («Zzz...», «ACHOO!»), голос прочёл его буквами, а
// исправляли это уже на монтаже: вырезали из дубля и ставили храп и чих из звуков игры. Ворота заказа
// (studio/tools/eleven_gate.py) с 26.11.2026 отказывают такой реплике, но в момент её заказа: проход встаёт посреди фильма.
// Здесь тот же список (studio/not-speech.json) проверяет все реплики без дубля до первого заказа и называет, каким
// звуком игры звук тела ставится отдельно. Реплика с дублем не проверяется: её не закажут (у пляжа такие уже озвучены
// и исправлены на монтаже).
//
//   node studio/bin/review.mjs lines --ep <фильм> [--all]     список; код 0 чисто, 7 есть такие реплики
//   node studio/bin/review.mjs gate --ep <фильм> --for voices  ворота голосов отказывают с этим списком
import fs from 'node:fs';
import path from 'node:path';
import { STUDIO, SERIES, readJson, statSafe } from './common.mjs';

// (\b в JavaScript знает только латиницу: граница слова по буквам любого языка, как у Python)
const WORD = '[\\p{L}\\p{N}_]';
const BOUND = `(?:(?<!${WORD})(?=${WORD})|(?<=${WORD})(?!${WORD}))`;
let cache = null;
/** список «не речь»: [{ rx, why, sound }] */
export function notSpeechList(file = path.join(STUDIO, 'not-speech.json')) {
  let mt = 0; try { mt = fs.statSync(file).mtimeMs; } catch { /* */ }
  if (cache && cache.file === file && cache.mt === mt) return cache.list;
  const cfg = readJson(file, null) || { patterns: [] };
  const list = (cfg.patterns || []).map((p) => ({ rx: new RegExp(String(p.re).replace(/\\b/g, BOUND), `${String(p.flags || '').replace(/[^i]/g, '')}u`), why: p.why, sound: cfg.sounds?.[p.sound] || null }));
  cache = { file, mt, list };
  return list;
}
/** что в тексте реплики не речь: { why, found, sound } или null */
export function notSpeech(text, list = notSpeechList()) {
  for (const p of list) { const m = p.rx.exec(String(text || '')); if (m) return { why: p.why, found: m[0], sound: p.sound }; }
  return null;
}

/** планы фильма: общий план (render/film.json) или планы частей по списку сборки (как у lib/review.mjs) */
function planFiles(ep) {
  const film = path.join(SERIES, ep, 'render', 'film.json');
  if (statSafe(film)) return [{ name: 'film', file: film }];
  let text; try { text = fs.readFileSync(path.join(SERIES, ep, 'scenes', 'film-list.txt'), 'utf8'); } catch { return []; }
  const out = [];
  for (const l of text.split(/\r?\n/)) { const m = /scenes[\\/]([^\\/]+)[\\/]([^\\/']+\.mp4)/i.exec(l); if (m) out.push({ name: m[1], file: path.join(SERIES, ep, 'scenes', m[1], 'plan.json') }); }
  return out;
}
/**
 * Реплики фильма, в тексте которых не речь: [{ scene, who, text, why, found, sound, voiced }]. По умолчанию только
 * реплики без дубля (их будут заказывать); all: и озвученные. scenes: только эти сцены (у фильма с планом по времени
 * реплики в _scenes, у фильма из частей по имени части).
 */
export function speechTextMisses(ep, { all = false, scenes = null } = {}) {
  const out = [], list = notSpeechList(), only = scenes ? new Set(scenes) : null;
  for (const pf of planFiles(ep)) {
    const pl = readJson(pf.file, null);
    const sceneAt = (t) => (pf.name === 'film' ? (pl?._scenes || []).find((s) => t >= s.t0 - 1e-6 && t < s.t1 - 1e-6)?.id || 'film' : pf.name);
    for (const l of pl?.lines || []) {
      if (!l || typeof l.text !== 'string' || !l.text.trim()) continue;
      const hit = notSpeech(l.text, list);
      if (!hit) continue;
      const voiced = !!(l.voice && statSafe(l.voice)), scene = sceneAt(Number(l.t) || 0);
      if ((!all && voiced) || (only && !only.has(scene))) continue;
      out.push({ scene, who: l.who, text: l.text.trim(), ...hit, voiced });
    }
  }
  return out;
}
/** список для человека */
export function tellSpeechText(misses, { limit = 40 } = {}) {
  const rows = misses.map((m) => `  ${m.scene} ${m.who}: «${m.text.slice(0, 90)}»: ${m.why} «${m.found}»${m.sound ? `; вместо текста ${m.sound}` : ''}${m.voiced ? ' [дубль уже есть]' : ''}`);
  return rows.length > limit ? [...rows.slice(0, limit), `  ... и ещё ${rows.length - limit}`].join('\n') : rows.join('\n');
}
