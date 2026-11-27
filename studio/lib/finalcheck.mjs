// Проверка плана финала целиком до его запуска, и ответы подгонки (--std), которые доходят до плана финала.
//
// Эпизод 1, 27.11.2026 (координатор; заметки монтажёра #325, #326). Чистовой рендер рисуется кусками, и движок
// (render-blocky --final) проверяет пропуски и стандарт только у планов своего куска: рендер дважды вставал на куске 1 из 13
// (пропуск blocked, потом пять промахов стандарта), каждый раз после очереди видеокарты, правки и нового запуска. Проверка
// всего плана теми же ключами занимает около 220 с и называет сразу все места: в тот вечер 22.
// Второе: ответ подгонки `review.mjs fit --std "silence=почему"` плану не передавался, финал читает только accept плана,
// и три принятые немые растяжки остановили его; аниматор вписывал те же отметки руками в FILM_ACCEPT (film.py).
//
//   finalCheck(ep)              вся проверка движка по series/<ep>/render/film.json теми же ключами, что у финала
//   marksOf(plan, misses, why)  отметки фильма «сцена и бит» для промахов, на которые дан ответ
//   saveMarks(ep, marks)        series/<ep>/film-accept.json: film.py читает его вместе с FILM_ACCEPT при сборке плана
//
// Команды: node studio/bin/review.mjs final-check [--ep episode1]; review.mjs fit держит перенос одобрения на этой проверке.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { execFile } from 'node:child_process';
import { SERIES, PROJECT, readJson, writeJsonAtomic } from './common.mjs';

// (движок и библиотека берутся от корня проекта: проба с другой папкой фильмов, STUDIO_SERIES_DIR, проверяет тем же движком)
const ENGINE = path.join(PROJECT, 'sancho-engine');
/** библиотека, которой рисуется фильм с планом (render-film.py: LIB) */
const libOf = () => path.join(PROJECT, 'series', 'tests', 'town', 'lib');
const TWO = new Set(['face pair', 'fx source', 'face art', 'empty black', 'wpm minute', 'held prop', 'music loop', 'music quiet', 'effect run', 'effect brake']);

/** номера планов в строке движка: «план 12», «планы 3 и 4» («героя плана 0.60 с» номером плана не считается) */
function shotsIn(text) {
  const out = [...String(text).matchAll(/план (\d+)(?![.\d])/g)].map((m) => Number(m[1]));
  for (const m of String(text).matchAll(/планы (\d+) и (\d+)/g)) out.push(Number(m[1]), Number(m[2]));
  return [...new Set(out)];
}

/**
 * Разбор вывода render-blocky --check: пропуски и промахи стандарта, то есть всё, на чём --final не начинает рендер.
 * Строка: { name: как движок зовёт место в accept («hang MIKS», «silence», «face art mikey_suit»), rule: правило,
 * who, shots, text }. ran: проверка дошла до конца (иначе это сбой запуска, а не чистый план).
 */
export function parseCheck(text) {
  const gaps = [], misses = [];
  let into = null;
  for (const line of String(text || '').split(/\r?\n/)) {
    if (/^план \S+: пропуски \(/.test(line)) { into = gaps; continue; }
    if (/^стандарт: промахи/.test(line)) { into = misses; continue; }
    if (!/^\s{2}\S/.test(line)) { into = null; continue; }
    if (!into) continue;
    const m = /^\s+([^:]+):(.*)$/.exec(line);
    if (!m) continue;
    const name = m[1].trim(), words = name.split(/\s+/);
    const rule = TWO.has(`${words[0]} ${words[1]}`) ? `${words[0]} ${words[1]}` : words[0];
    into.push({ name, rule, who: words.slice(rule.split(' ').length).join(' '), shots: shotsIn(m[2]), text: line.trim() });
  }
  return { gaps, misses, ran: /пропуск|стандарт:/.test(String(text || '')) };
}

/**
 * Темп до сборки (координатор, 27.11.2026). Движок меряет движение готового файла уже после всех кусков и сборки со
 * звуком (render-blocky.ts: motionOf, нормы cuts, shot median, shot p90 стандарта) и при промахе не принимает финал:
 * у эпизода 1 это стоило 34 минуты сборки и ещё одной сборки после отметки. Две из этих мер видны заранее по длинам
 * планов: мера берёт кадр каждые четверть секунды, склейка видна в паре кадров, между которыми она лежит, а склейка в
 * соседней паре сразу после другой не считается. Замер: план отказанного финала по этому счёту 29,5 склейки в минуту
 * и медиана 2 с; движок по файлу намерил 28 и 2 с (часть склеек между похожими кадрами мера файла не видит, поэтому
 * счёт по плану даёт склеек не меньше, а медиану не больше: если по плану промах, по файлу он будет точно).
 * Изменение кадра и неподвижные участки по плану не видны: их по-прежнему меряет движок по файлу.
 */
const STEP = 0.25;
/** цели стандарта движка (sancho-engine: standard.ts); если файл не прочитался, числа стандарта на 27.11.2026 */
export function motionGoals() {
  const fallback = { cutsPerMin: 30, shotMedian: 1.8, shotP90: 3.5 };
  try {
    const src = fs.readFileSync(path.join(ENGINE, 'packages', 'backends', 'own', 'src', 'standard.ts'), 'utf8');
    const num = (id, key) => { const m = new RegExp(`id: '${id}'[^\\n]*?n: \\{[^}]*?${key}: ([\\d.]+)`).exec(src); return m ? Number(m[1]) : null; };
    return { cutsPerMin: num('cuts', 'min') ?? fallback.cutsPerMin, shotMedian: num('shot median', 'max') ?? fallback.shotMedian, shotP90: num('shot p90', 'max') ?? fallback.shotP90 };
  } catch { return fallback; }
}
/** темп плана по длинам его планов, как его увидит мера готового файла: { shots, seconds, cutsPerMin, shotMedian, shotP90 } */
export function planMotion(plan) {
  const durs = (plan?.shots || []).map((s) => Number(s.dur) || 0), total = durs.reduce((x, y) => x + y, 0);
  let t = 0;
  const idx = [];
  for (const d of durs.slice(0, -1)) { t += d; idx.push(Math.ceil(t / STEP - 1e-9)); }
  // (у движка склейка считается, только если разница в паре кадров перед ней мала: подряд идущие пары дают одну склейку)
  const pairs = [...new Set(idx)], seen = pairs.filter((i, k) => k === 0 || i - pairs[k - 1] > 1);
  const gaps = seen.slice(1).map((c, i) => Math.round((c - seen[i]) * STEP * 100) / 100).sort((x, y) => x - y);
  const span = Math.max(0, Math.floor(total / STEP) * STEP - STEP);
  return { shots: durs.length, seconds: Math.round(total * 10) / 10, cutsPerMin: span ? Math.round((seen.length / span) * 600) / 10 : null,
    shotMedian: gaps.length ? gaps[Math.trunc(gaps.length / 2)] : null, shotP90: gaps.length ? gaps[Math.trunc(0.9 * (gaps.length - 1))] : null };
}
/** цели, которые план не держит, теми же словами, что у движка */
export function planMotionMisses(m, g = motionGoals()) {
  const out = [];
  if (m.cutsPerMin !== null && m.cutsPerMin < g.cutsPerMin) out.push(`склеек в минуту ${m.cutsPerMin}, цель от ${g.cutsPerMin}`);
  if (m.shotMedian !== null && m.shotMedian > g.shotMedian) out.push(`медиана плана ${m.shotMedian} с, цель до ${g.shotMedian}`);
  if (m.shotP90 !== null && m.shotP90 > g.shotP90) out.push(`90% планов короче ${m.shotP90} с, цель ${g.shotP90}`);
  return out;
}
/** движение готового ролика мерой движка (тот же модуль, что у финала: motion-metric.ts): { stats, misses } */
export async function fileMotion(file) {
  const { pathToFileURL } = await import('node:url');
  const mm = await import(pathToFileURL(path.join(ENGINE, 'packages', 'backends', 'own', 'src', 'motion-metric.ts')).href);
  const stats = mm.motionOf(file);
  return { stats, misses: mm.motionMisses(stats) };
}

/** место плана фильма: сцена, план сцены, бит сценария */
export function whereIn(plan, n) {
  const s = (plan?._scenes || []).find((x) => x.shot0 <= n && n <= x.shot1);
  if (!s) return null;
  const shot = n - s.shot0 + 1;
  return { scene: s.id, shot, beat: Array.isArray(s.beatOf) ? s.beatOf[shot - 1] : null };
}

/**
 * Проверка всего плана фильма теми же ключами, что у чистового рендера (render-film.py --quality final: --final и --tune
 * из render/tune.json). null: у фильма нет плана (фильм из частей). Иначе { ok, ran, gaps, misses, seconds, print, plan }.
 * Тот же план второй раз движок не проверяет, а отвечает из памяти (memo.ts): повтор стоит секунду.
 */
export async function finalCheck(ep, { planFile = path.join(SERIES, ep, 'render', 'film.json'), tuneFile = path.join(SERIES, ep, 'render', 'tune.json') } = {}) {
  let raw; try { raw = fs.readFileSync(planFile); } catch { return null; }
  const tune = readJson(tuneFile, null);
  const args = ['packages/backends/own/tools/render-blocky.ts', planFile, 'x.mp4', '--lib', libOf(), '--final', ...(tune ? ['--tune', JSON.stringify(tune)] : []), '--check'];
  const t0 = Date.now();
  const text = await new Promise((res) => execFile(process.execPath, args, { cwd: ENGINE, windowsHide: true, timeout: 20 * 60000, maxBuffer: 1 << 26, env: { ...process.env, NODE_NO_WARNINGS: '1' } }, (_err, so, se) => res(`${so || ''}\n${se || ''}`)));
  const r = parseCheck(text);
  let plan = null; try { plan = JSON.parse(raw.toString('utf8')); } catch { /* */ }
  // темп по длинам планов: промах без отметки motion в плане остановит финал после всех кусков и сборки, поэтому он
  // в том же списке. У фильма с монтажным листом темп делает монтаж: film.py сам ставит отметку, здесь это предупреждение
  const pm = plan ? planMotion(plan) : null, slow = pm ? planMotionMisses(pm) : [];
  const accepted = (plan?.accept || []).some((x) => String(x?.gap || '').split('@')[0].trim() === 'motion');
  const montage = fs.existsSync(path.join(SERIES, ep, 'edit', 'edl.json'));
  const motion = { ...pm, misses: slow, accepted, montage, holds: r.ran && slow.length > 0 && !accepted };
  if (motion.holds) {
    r.misses.push({ name: 'motion', rule: 'motion', who: '', shots: [], text: `motion: ${slow.join('; ')} (по длинам планов: движок не примет готовый файл после всех кусков и сборки${montage
      ? '; у фильма есть монтажный лист, темп делает монтаж: пересобери план, python series/tools/film.py сам ставит отметку motion' : '; исправить темп или оставить с причиной: --std "motion=почему"'})` });
  }
  return { ...r, motion, ok: r.ran && !r.gaps.length && !r.misses.length, seconds: Math.round((Date.now() - t0) / 1000),
    print: crypto.createHash('sha256').update(raw).digest('hex').slice(0, 12), plan, tail: r.ran ? '' : text.split(/\r?\n/).filter(Boolean).slice(-3).join(' | ').slice(0, 400) };
}

/** список для человека: каждая строка движка с местом «сцена#план (бит)» у названных планов */
export function tellCheck(c, { limit = 60 } = {}) {
  const row = (x, kind) => {
    const at = x.shots.map((n) => whereIn(c.plan, n)).filter(Boolean).map((w) => `${w.scene}#${w.shot}${w.beat != null ? `(бит ${w.beat})` : ''}`);
    return `  [${kind}] ${[...new Set(at)].join(' ') || 'весь фильм'}: ${x.text.slice(0, 220)}`;
  };
  const rows = [...c.gaps.map((x) => row(x, 'пропуск')), ...c.misses.map((x) => row(x, 'стандарт'))];
  return rows.length > limit ? [...rows.slice(0, limit), `  ... и ещё ${rows.length - limit}`].join('\n') : rows.join('\n');
}
/** темп плана одной строкой; '' когда план держит цели. Промах с отметкой motion финал не держит: это предупреждение */
export function tellMotion(c, ep) {
  const m = c?.motion;
  if (!m?.misses?.length || m.holds) return '';
  return `темп анимации по длинам планов (предупреждение, финал не держит: в плане есть отметка motion): ${m.misses.join('; ')}.${m.montage
    ? ` У фильма есть монтажный лист: темп делает монтаж, норма меряется на нём: node studio/bin/review.mjs motion --ep ${ep}` : ''}`;
}

/**
 * Отметки фильма для промахов, на которые дан ответ (answers: правило -> почему так оставлено). Форма та же, что у
 * FILM_ACCEPT в series/tools/film.py: место названо сценой и битом (у сцены ручной постановки её планом), никогда номером
 * плана фильма: номера сдвигаются при каждой подгонке. Смена музыки (air на стыке сцен): сцена, с которой начинается
 * новая пьеса. Промах без названного плана: мера всего фильма, отметка без места.
 */
export function marksOf(plan, misses, answers) {
  const out = [], seen = new Set();
  const changes = new Set((plan?._music || []).slice(1).map((p) => p.scenes?.[0]));
  const add = (mark) => { const k = JSON.stringify([mark.gap, mark.scene ?? null, mark.beat ?? null, mark.shot ?? null]); if (!seen.has(k)) { seen.add(k); out.push(mark); } };
  for (const m of misses || []) {
    const why = answers?.[m.rule] ?? answers?.[m.rule.split(' ')[0]];
    if (!why) continue;
    if (!m.shots.length) { add({ gap: m.name, why }); continue; }
    for (const n of m.shots) {
      const i = (plan?._scenes || []).findIndex((x) => x.shot0 <= n && n <= x.shot1);
      if (i < 0) continue;
      const sc = plan._scenes[i], next = plan._scenes[i + 1];
      const change = m.rule === 'air' ? (n === sc.shot0 && changes.has(sc.id) ? sc : n === sc.shot1 && next && changes.has(next.id) ? next : null) : null;
      if (change) add({ gap: 'air', scene: change.id, why });
      else if (Array.isArray(sc.beatOf)) add({ gap: m.name, scene: sc.id, beat: sc.beatOf[n - sc.shot0], why });
      else add({ gap: m.name, scene: sc.id, shot: n - sc.shot0 + 1, why });
    }
  }
  return out;
}

export const marksFile = (ep) => process.env.FILM_ACCEPT_FILE || path.join(SERIES, ep, 'film-accept.json');
/** дописать отметки в series/<ep>/film-accept.json (то же место с новой причиной заменяет прежнюю): сколько новых */
export function saveMarks(ep, marks, { by = 'review.mjs fit --std', file = marksFile(ep) } = {}) {
  const key = (x) => JSON.stringify([x.gap, x.scene ?? null, x.beat ?? null, x.shot ?? null]);
  const was = readJson(file, []);
  const list = Array.isArray(was) ? was : [];
  const at = new Date().toISOString();
  let added = 0;
  for (const m of marks) {
    const i = list.findIndex((x) => key(x) === key(m));
    if (i >= 0) { if (list[i].why !== m.why) list[i] = { ...list[i], why: m.why, at, by }; } else { list.push({ ...m, at, by }); added++; }
  }
  if (marks.length) writeJsonAtomic(file, list);
  return added;
}
