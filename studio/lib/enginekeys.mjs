// Ключи кусков (сегментов) плана на данном движке и сравнение двух движков: в каких планах изменится картинка.
// Ключ куска движок считает из всего, что рисует план (состояния каждого кадра, библиотека, рендер, размер, слова):
// тот же ключ это тот же кадр из кэша, другой ключ это другая картинка и перерисовка. Кадров не рисует.
// Общее для studio/tools/engine-keys.mjs (быстрый ответ «что перерисуется») и engine-check.mjs --pair (сверка перед
// слиянием ветки движка, её итог спрашивает engine-merge.mjs).
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFile } from 'node:child_process';

export const toolOf = (engine) => path.join(engine, 'packages', 'backends', 'own', 'tools', 'render-blocky.ts');

/** нынешние планы фильмов и их библиотеки: фильм эпизода 1 и части пляжа по порядку фильма (как у engine-check.mjs) */
export function filmPlans(series) {
  const out = [];
  const film = path.join(series, 'episode1', 'render', 'film.json');
  // (фильм эпизода 1 рисуется с настройками вида render/tune.json, и они входят в ключ куска: без них ключи другие, и
  // всё, что ищет готовые куски по ключу, их не находит; 26.11.2026 перенос кэша не нашёл ни одного из 733)
  const tune = path.join(series, 'episode1', 'render', 'tune.json');
  let args = [];
  try { if (fs.existsSync(tune)) args = ['--tune', JSON.stringify(JSON.parse(fs.readFileSync(tune, 'utf8')))]; } catch { /* нет настроек: ключи без них */ }
  if (fs.existsSync(film)) out.push({ id: 'episode1', plan: film, lib: path.join(series, 'tests', 'town', 'lib'), args });
  const list = path.join(series, 'ep2-beach', 'scenes', 'film-list.txt');
  if (fs.existsSync(list)) for (const l of fs.readFileSync(list, 'utf8').split(/\r?\n/)) {
    const m = /scenes[\\/]([^\\/]+)[\\/][^\\/']+\.mp4/.exec(l);
    const plan = m && path.join(series, 'ep2-beach', 'scenes', m[1], 'plan.json');
    if (plan && fs.existsSync(plan)) out.push({ id: `ep2-beach/${m[1]}`, plan, lib: path.join(series, 'ep2-beach', 'lib') });
  }
  return out;
}

/** ключи кусков плана p ({ plan, lib }) на движке: Map(номер плана (shot), как в «план N» -> { count, key, legacy }).
 *  legacy: ключ того же куска по прежней формуле, если движок сменил формулу ключа и подхватывает старые куски
 *  (картинка та же, ключ другой: такой план не перерисовывается) */
export function keysOf(engine, p) {
  return new Promise((resolve, reject) => {
    // (движок кладёт временную папку слов рядом с выходным файлом: выходной путь в своей временной папке)
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'maizen-keys-'));
    execFile(process.execPath, ['--no-warnings', toolOf(engine), p.plan, path.join(dir, 'x.mp4'), '--lib', p.lib, '--cache-plan', '--keys', ...(p.args ?? [])],
      { cwd: engine, encoding: 'utf8', windowsHide: true, maxBuffer: 1 << 28, timeout: 30 * 60000 }, (err, stdout, stderr) => {
        try { fs.rmSync(dir, { recursive: true, force: true }); } catch { /* */ }
        if (err) return reject(new Error(String(stderr || err.message).trim().split(/\r?\n/).filter((l) => !/ExperimentalWarning|trace-warnings/.test(l)).pop()?.slice(0, 200) || 'движок упал'));
        try {
          const j = JSON.parse(stdout.slice(stdout.indexOf('{'), stdout.lastIndexOf('}') + 1));
          if (!Array.isArray(j.keys)) throw new Error('в ответе нет keys (движок старше --keys)');
          const cut = (k) => { const [id, count, key] = String(k).split(':'); return [id, { count: Number(count), key }]; };
          const out = new Map(j.keys.map(cut));
          for (const [id, l] of (Array.isArray(j.legacy) ? j.legacy : []).map(cut)) { const x = out.get(id); if (x && l.key !== x.key) x.legacy = l.key; }
          resolve(out);
        } catch (e) { reject(new Error(`ответ --cache-plan не разобран: ${e.message}`)); }
      });
  });
}

/** тот же кусок на двух движках: то же число кадров и тот же ключ, в том числе ключ по прежней формуле (legacy) */
export function sameSegment(a, b) {
  if (!a || !b || a.count !== b.count) return false;
  return a.key === b.key || a.key === b.legacy || a.legacy === b.key || (!!a.legacy && a.legacy === b.legacy);
}
/** номера планов, чья картинка на двух движках разная (другой ключ, другое число кадров или плана нет) */
export function changedShots(ka, kb) {
  return [...new Set([...ka.keys(), ...kb.keys()])].filter((s) => !sameSegment(ka.get(s), kb.get(s))).map(Number).sort((x, y) => x - y);
}

/** ключи плана на двух движках -> { shots, changed: [номера] } или { error }. run: через что запускать процесс движка
 *  (ограничитель числа процессов у вызывающего); без него движки идут один за другим */
export async function pictureOf(engineA, engineB, p, run = null) {
  try {
    const [ka, kb] = run ? await Promise.all([run(() => keysOf(engineA, p)), run(() => keysOf(engineB, p))]) : [await keysOf(engineA, p), await keysOf(engineB, p)];
    return { shots: ka.size, changed: changedShots(ka, kb) };
  } catch (e) { return { error: String(e.message || e) }; }
}

/** итог по всем планам: { changed, total, errors, plans: { id: { shots, changed } } } */
export function pictureSum(plans) {
  const list = Object.values(plans);
  return {
    changed: list.reduce((s, p) => s + (p.changed?.length || 0), 0), total: list.reduce((s, p) => s + (p.shots || 0), 0),
    errors: Object.entries(plans).filter(([, p]) => p.error).map(([id]) => id), plans,
  };
}

/** строки для людей: что перерисуется по частям и итог */
export function pictureLines(pic, { max = 40 } = {}) {
  const out = [];
  for (const [id, p] of Object.entries(pic.plans || {})) {
    if (p.error) out.push(`  ${id}: ключи не сняты: ${p.error}`);
    else if (p.changed.length) out.push(`  ${id}: ${p.changed.length} из ${p.shots} планов: ${p.changed.slice(0, max).join(', ')}${p.changed.length > max ? ', ...' : ''}`);
  }
  out.unshift(pic.changed ? `картинка изменится в ${pic.changed} планах из ${pic.total} (эти планы перерисуются, остальные возьмутся из кэша):` : `картинка не меняется: все ${pic.total} планов с теми же ключами, из кэша`);
  if (pic.errors?.length) out.push(`  ключи не сняты у ${pic.errors.length} планов: по ним картинка не сверена`);
  return out;
}

/**
 * Можно ли сливать по картинке: pic это picture из файла второго прогона (engine-check --pair) или null.
 * sameBase: ключи сверены с нынешней вершиной рабочего движка (или с коммитом с тем же деревом файлов);
 * revert: слияние возвращает дерево уже проверенного коммита (откат); word: слово, для каких роликов правка.
 * -> { ok, lines: что напечатать, why: причина отказа }
 */
export function pictureVerdict(pic, { sameBase = true, revert = false, word = '' } = {}) {
  if (!pic) {
    return revert
      ? { ok: true, lines: ['откат к проверенному дереву: ключи кадров не сверялись, картинка вернётся к той, что рисовал тот коммит'] }
      : { ok: false, lines: [], why: 'в прогоне нет сверки ключей кадров: сними его парой (engine-check.mjs --engine sancho-engine --out до.json --pair <копия> --out-b после.json)' };
  }
  if (!sameBase) return { ok: false, lines: [], why: `ключи кадров сверены с ${pic.base || '?'}, а рабочий движок с тех пор сдвинулся: прогони пару заново` };
  if (pic.errors?.length) return { ok: false, lines: [], why: `ключи кадров не сняты у планов: ${pic.errors.join(', ')}: картинка по ним не сверена` };
  const lines = pictureLines(pic);
  if (pic.changed > 0 && !String(word || '').trim()) {
    return { ok: false, lines, why: 'слияние меняет картинку нынешних фильмов: нужно слово координатора или владельца, для каких роликов правка (--picture "кто сказал и что"). Хозяевам этих частей скажи, какие планы перерисуются.' };
  }
  return { ok: true, lines };
}

/**
 * Что прогон парой считает поломкой (слияние барьером с ней не идёт): движок упал на плане, план проходил и перестал,
 * пропусков стало больше. B и F: файлы прогона рабочим движком и веткой (engine-check.mjs).
 * -> { broke: [строки], missPlus: на сколько прибавилось промахов норм (это не поломка: их смотрит инженер) }
 */
export function pairBroke(B, F) {
  const broke = [];
  let missPlus = 0;
  for (const [id, f] of Object.entries(F?.plans || {})) {
    const b = B?.plans?.[id];
    if (!f) { broke.push(`${id}: нет во втором прогоне`); continue; }
    if (f.error) broke.push(`${id}: движок упал: ${String(f.error).slice(0, 120)}`);
    else if (b && b.code === 0 && f.code !== 0) broke.push(`${id}: проходил и перестал (код ${f.code})`);
    else if (b && (f.gaps?.length || 0) > (b.gaps?.length || 0)) broke.push(`${id}: пропусков ${b.gaps?.length || 0} -> ${f.gaps.length}`);
    if (b) missPlus += Math.max(0, (f.misses?.length || 0) - (b.misses?.length || 0));
  }
  return { broke, missPlus };
}
