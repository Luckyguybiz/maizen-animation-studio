// Лист кадров сцены и самопроверка аниматора перед сдачей (задача владельца 26.11.2026, «глаза до владельца»: ошибки
// видел только владелец, уже в готовом ролике; аниматор сдавал не посмотрев).
//
// Лист: одна картинка на сцену, три кадра на каждый план (начало, середина, конец; строка = план, подпись: номер плана,
// секунда сцены, длина). Сцена это часть фильма из частей (series/<фильм>/scenes/<часть>, её ролик <часть>.mp4) или сцена
// фильма с планом (series/<фильм>/render/film-draft.shown.json, поле _scenes: кусок черновика film-draft.mp4).
// Лист лежит в studio/data/sheets/<фильм>/<сцена>.jpg, рядом .json: из какого ролика и каких его секунд он снят.
//
// Самопроверка: аниматор смотрит лист и записывает по каждому классу ошибок (CHECKS) «в порядке» или что не так
// (node studio/bin/sheet.mjs check). Запись помнит, по какому листу она сделана: ролик перерисован, и лист и запись
// устарели. Сдача анимации (event.mjs --stage animation --status done --scene <фильм>) не принимается, пока у каждой
// сцены фильма нет свежей записи без открытых ошибок (gate ниже: проверяют и event.mjs, и сервер студии).
import fs from 'node:fs';
import path from 'node:path';
import { createHash } from 'node:crypto';
import { execFile } from 'node:child_process';
import { DATA, SERIES, STUDIO, readJson, writeJsonAtomic, statSafe, fileUrl } from './common.mjs';
import { libTime, libStale, failOf } from './rerender.mjs';
import { openaiEnabled, OFF_WHY } from './oaicheck.mjs';
export { libTime, libStale };

export const SHEETS = path.join(DATA, 'sheets');
/** классы ошибок, по которым аниматор проходит лист (классы заметок владельца и менеджера 25-26.11.2026) */
export const CHECKS = [
  { id: 'faces', ru: 'лица видны', hint: 'лицо героя плана видно во всех трёх кадрах: не отвёрнуто, не закрыто рукой или предметом, не срезано краем' },
  { id: 'action', ru: 'действие понятно', hint: 'по трём кадрам плана видно, что делает герой; поза не застыла на шаге' },
  { id: 'grip', ru: 'предмет в кисти', hint: 'предмет в кулаке и смотрит как надо; не в теле, не за спиной, не в голове, не висит рядом' },
  { id: 'float', ru: 'никто не висит и не пропал', hint: 'ноги на земле или опоре; герой плана в кадре во всех трёх кадрах; никто не исчезает между ними' },
  { id: 'empty', ru: 'нет пустых и скучных кадров', hint: 'в кадре есть герой и действие; нет плана со стеной, небом или спиной без дела' },
  { id: 'heads', ru: 'нет чужих голов у объектива', hint: 'перед объективом нет чужой головы, руки или тела, закрывающих героя' },
  { id: 'look', ru: 'облик героя цел', hint: 'скин без чёрных полос и дыр, руки и ноги на месте, ноги не слиплись одним блоком' },
];
const CHECK_IDS = new Set(CHECKS.map((c) => c.id));
// кадры листа для проверки моделью (lib/oaicheck.mjs) берутся в разрешении ролика: на 80 кадрах прошлых правок 1920x1080
// поймали 64%, уменьшенные до 960x540 — 60% (studio/tools/oai-measure.mjs, 26.11.2026)
const W = 320, H = 180, PAD = 4, LABEL = 22;
const FONT_DIR = path.join(STUDIO, 'fonts'), FONT = 'DejaVuSans-Bold.ttf';

const sha = (s) => createHash('sha256').update(s).digest('hex').slice(0, 16);
const r2 = (x) => Math.round(x * 100) / 100;
const dursOf = (plan) => (plan.shots || []).map((s) => Number(s.dur) || 0);

/** части фильма из частей по порядку: имя, план, ролик (scenes/film-list.txt, как review.mjs) */
function partsOf(film) {
  let text; try { text = fs.readFileSync(path.join(SERIES, film, 'scenes', 'film-list.txt'), 'utf8'); } catch { return []; }
  const out = [];
  for (const l of text.split(/\r?\n/)) {
    const m = /scenes[\\/]([^\\/]+)[\\/]([^\\/']+\.mp4)/i.exec(l);
    if (m) out.push({ id: m[1], plan: path.join(SERIES, film, 'scenes', m[1], 'plan.json'), video: path.join(SERIES, film, 'scenes', m[1], m[2]) });
  }
  return out;
}

/**
 * Сцены фильма с роликом, из которого снимается лист: [{ key, film, id, title, video, t0, t1, shots: [{ n, t0, t1 }] }]
 * (t0, t1 сцены: секунды в ролике; shots: номер плана в сцене и его секунды в ролике).
 */
/**
 * Эпизод с планом рисуется кусками по ~2 минуты (series/tools/render-film.py: render/pieces-draft/piece-NN.mp4, планы
 * куска в piece-NN.sig.json). Листы снимаются с готовых кусков, не дожидаясь сборки всего черновика (ночь 26.11.2026:
 * единица работы — сцена; лист и проверка, как только нарисован её кусок). Кусок годен, если нарисован по нынешнему
 * render/film-draft.json: позже этого файла или с отметкой draft = его отпечаток. Сцена на стыке двух кусков снимается
 * с обоих. null: кусков нет (тогда лист с собранного черновика).
 */
function pieceVideos(film) {
  const render = path.join(SERIES, film, 'render'), dp = path.join(render, 'film-draft.json'), dir = path.join(render, 'pieces-draft');
  const pst = statSafe(dp);
  if (!pst) return null;
  let raw, plan;
  try { raw = fs.readFileSync(dp); plan = JSON.parse(raw.toString('utf8')); } catch { return null; }
  if (!Array.isArray(plan._scenes)) return null;
  let names = [];
  try { names = fs.readdirSync(dir).filter((n) => /^piece-\d+\.sig\.json$/.test(n)); } catch { return null; }
  if (!names.length) return null;
  const stamp = sha(raw);
  const d = dursOf(plan), start = []; let t = 0;
  for (const x of d) { start.push(t); t += x; }
  const owner = new Array(d.length).fill(null);   // план -> кусок, где он нарисован: { video, from: секунда начала куска в фильме }
  for (const n of names) {
    const sig = readJson(path.join(dir, n), null), m = /^(\d+)-(\d+)$/.exec(String(sig?.shots || ''));
    const video = path.join(dir, n.replace('.sig.json', '.mp4')), vs = statSafe(video);
    if (!m || !vs || !(sig.draft === stamp || vs.mtimeMs >= pst.mtimeMs)) continue;
    const s0 = Number(m[1]) - 1, s1 = Number(m[2]) - 1;
    for (let i = s0; i <= s1 && i < d.length; i++) owner[i] = { video, from: start[s0] };
  }
  return { plan, d, start, owner };
}

/** отпечаток сцены в плане: её планы, реплики и подписи со временем от начала сцены (как у решения по сцене в
 *  review.mjs): лист берётся только с ролика, где сцена та же, что в нынешнем плане */
const r3 = (x) => Math.round(x * 1000) / 1000;
function sliceSig(plan, s) {
  const inside = (t) => t >= s.t0 - 1e-6 && t < s.t1 - 1e-6;
  const shots = (plan.shots || []).slice((s.shot0 || 1) - 1, s.shot1 || 0);
  const lines = (plan.lines || []).filter((l) => inside(l.t)).map((l) => ({ ...l, t: r3(l.t - s.t0) }));
  const caps = (plan.captions || []).filter((c) => inside(c.t0)).map((c) => ({ ...c, t0: r3(c.t0 - s.t0), t1: r3(c.t1 - s.t0) }));
  return sha(JSON.stringify({ shots, lines, caps }));
}

export function filmScenes(film) {
  const out = [];
  const shown = path.join(SERIES, film, 'render', 'film-draft.shown.json');
  const draft = path.join(SERIES, film, 'render', 'film-draft.mp4');
  if (fs.existsSync(path.join(SERIES, film, 'render', 'film.json'))) {
    // Фильм с планом. Сцены по нынешнему film.json; лист берётся с ролика (куски черновика по film-draft.json или
    // собранный черновик по film-draft.shown.json), только если сцена в плане ролика та же, что в нынешнем плане:
    // число и отпечаток планов, реплики, подписи (26.11.2026: лист s00 со старой сборки показывал 6 планов вместо 7,
    // и аниматор не мог его проверить). Иначе сцена ждёт перерисовки, листа нет.
    const now = readJson(path.join(SERIES, film, 'render', 'film.json'), null);
    if (!now || !Array.isArray(now._scenes)) return [];
    const pv = pieceVideos(film);
    const src = pv || (statSafe(draft) ? (() => { const plan = readJson(shown, null); if (!plan?._scenes) return null; const d = dursOf(plan), start = []; let t = 0; for (const x of d) { start.push(t); t += x; } return { plan, d, start, owner: null }; })() : null);
    const byId = new Map((src?.plan?._scenes || []).map((s) => [s.id, s]));
    for (const ns of now._scenes) {
      const base = { key: `${film}/${ns.id}`, film, id: ns.id, title: ns.title || ns.id, t0: ns.t0, t1: ns.t1 };
      const ds = byId.get(ns.id);
      if (!src || !ds) { out.push({ ...base, video: null, shots: [], waiting: 'сцены ещё нет в нарисованном черновике: ждёт перерисовки' }); continue; }
      if (sliceSig(src.plan, ds) !== sliceSig(now, ns)) { out.push({ ...base, video: null, shots: [], waiting: 'сцена изменена после черновика: ждёт перерисовки' }); continue; }
      const shots = [];
      let missing = false;
      for (let i = (ds.shot0 || 1) - 1, k = 0; i <= (ds.shot1 || 0) - 1 && i < src.d.length; i++, k++) {
        const { start, d } = src;
        // номер плана в фильме: по нынешнему film.json (аниматор ищет его там)
        const shot = { n: k + 1, film: (ns.shot0 || 1) + k, t0: start[i], t1: start[i] + d[i] };
        if (src.owner) {
          const o = src.owner[i];
          if (!o) { missing = true; break; }
          Object.assign(shot, { video: o.video, vt0: start[i] - o.from, vt1: start[i] - o.from + d[i] });
        }
        shots.push(shot);
      }
      if (missing) { out.push({ ...base, video: null, shots: [], waiting: 'кусок черновика с этой сценой ещё не нарисован по нынешнему плану' }); continue; }
      out.push(src.owner
        ? { ...base, video: shots[0]?.video || null, t0: shots[0]?.t0 ?? ds.t0, t1: shots.at(-1)?.t1 ?? ds.t1, shots, pieces: true }
        : { ...base, video: draft, t0: ds.t0, t1: ds.t1, shots });
    }
    return out;
  }
  let lt;
  for (const p of partsOf(film)) {
    const plan = readJson(p.plan, null);
    if (!plan || !statSafe(p.video)) { out.push({ key: `${film}/${p.id}`, film, id: p.id, title: plan?.title || p.id, video: null, t0: 0, t1: 0, shots: [] }); continue; }
    // план части новее её ролика: ролик показывает прежнюю постановку, лист с него не снимается
    if (statSafe(p.plan).mtimeMs > statSafe(p.video).mtimeMs + 2000) { out.push({ key: `${film}/${p.id}`, film, id: p.id, title: plan.title || p.id, video: null, t0: 0, t1: 0, shots: [], waiting: (() => { try { const f = failOf(`${film}/${p.id}`, p.plan); return f ? `перерисовка падает: ${f.why}` : null; } catch { return null; } })() || 'план новее ролика: ждёт перерисовки' }); continue; }
    // ролик нарисован на прежней библиотеке (до её пересборки или подмены): на нём прежний облик предметов и героев
    if ((lt ??= libTime(film)) > statSafe(p.video).mtimeMs + 2000 && libStale(film, p.id, { lt, vm: statSafe(p.video).mtimeMs, pm: statSafe(p.plan).mtimeMs }) === true) { out.push({ key: `${film}/${p.id}`, film, id: p.id, title: plan.title || p.id, video: null, t0: 0, t1: 0, shots: [], waiting: 'библиотека новее ролика: ждёт перерисовки' }); continue; }
    const d = dursOf(plan), shots = []; let t = 0;
    d.forEach((x, i) => { shots.push({ n: i + 1, t0: t, t1: t + x }); t += x; });
    out.push({ key: `${film}/${p.id}`, film, id: p.id, title: plan.title || p.id, video: p.video, t0: 0, t1: t, shots });
  }
  return out;
}

export function sceneOf(key) {
  const film = String(key || '').split('/')[0];
  return filmScenes(film).find((s) => s.key === key) || null;
}

/** откуда лист: ролик (размер и время), его секунды, планы. Другой источник: лист и запись проверки устарели */
export function sourceOf(sc) {
  if (sc.pieces) {
    // сцена из кусков черновика: все её куски (размер и время), её планы
    const vids = [...new Set(sc.shots.map((s) => s.video))], stamps = [];
    for (const v of vids) { const st = statSafe(v); if (!st) return null; stamps.push([path.basename(v), st.size, Math.floor(st.mtimeMs / 1000)]); }
    return sha(JSON.stringify({ pieces: stamps, t0: r2(sc.t0), t1: r2(sc.t1), shots: sc.shots.map((s) => [r2(s.t0), r2(s.t1)]) }));
  }
  const st = sc.video ? statSafe(sc.video) : null;
  if (!st) return null;
  return sha(JSON.stringify({ v: path.basename(sc.video), size: st.size, mtime: Math.floor(st.mtimeMs / 1000), t0: r2(sc.t0), t1: r2(sc.t1), shots: sc.shots.map((s) => [r2(s.t0), r2(s.t1)]) }));
}

const files = (key) => { const [film, id] = key.split('/'); const dir = path.join(SHEETS, film); return { dir, image: path.join(dir, `${id}.jpg`), meta: path.join(dir, `${id}.json`), check: path.join(dir, `${id}.check.json`), frames: path.join(dir, `${id}.frames`), ai: path.join(dir, `${id}.ai.json`), std: path.join(dir, `${id}.std.json`), base: path.join(dir, `.${id}.base.jpg`) }; };

/**
 * Стандарт финала при сдаче сцены (список инженера 26.11.2026, п. 6: у пляжа черновые части и есть финал, 354 промаха
 * в 24 сценах): движок проверяет план сцены без рендера (render-blocky --check, секунды процессора), промахи (still,
 * frozen, empty, hang, silence, face...) ложатся рядом с листом. Сцену с промахом не сдать, пока его не исправят или не
 * отметят --std «правило=почему так» (ложный промах — та же отметка, её разбирает инженер студии для правки нормы).
 */
const ENGINE = path.join(path.dirname(SERIES), 'sancho-engine');
/** --check движка: { misses, warnings, failed } (промахи и предупреждения с номером плана, если он назван) */
async function engineCheck(args) {
  const out = await new Promise((res) => execFile(process.execPath, ['packages/backends/own/tools/render-blocky.ts', ...args], { cwd: ENGINE, windowsHide: true, timeout: 600000, maxBuffer: 1 << 26, env: { ...process.env, NODE_NO_WARNINGS: '1' } }, (err, so, se) => res({ err, text: `${so || ''}\n${se || ''}` })));
  const misses = [], warnings = [];
  let into = null;
  for (const line of out.text.split(/\r?\n/)) {
    if (/^стандарт: промахи/.test(line)) { into = misses; continue; }
    if (/^стандарт: предупреждения/.test(line)) { into = warnings; continue; }
    // правило и текст: «  still JJ: ...» и «  empty: план 25 ...» (двоеточие сразу после правила: пляж, 26.11.2026, такие
    // промахи выпадали тихо — у part5 разбиралось 11 из 25)
    const m = /^\s{2}([a-z]+)(?::\s*|\s+)(.+)$/.exec(line);
    if (into && m) { const shot = /планы? (\d+)/.exec(m[2]); into.push({ rule: m[1], text: m[2].slice(0, 300), shot: shot ? Number(shot[1]) : null }); }
    else if (into && !/^\s/.test(line)) into = null;
  }
  return { misses, warnings, failed: !!out.err && !misses.length && !/пропусков нет|промах/.test(out.text) };
}

/** проверка стандартом всего фильма с планом по нынешнему film.json: один раз на версию плана (около полутора минут) */
export async function filmStdFull(film) {
  const filmPlan = path.join(SERIES, film, 'render', 'film.json');
  if (!fs.existsSync(filmPlan)) return null;
  const plan = sha(fs.readFileSync(filmPlan)), cacheF = path.join(SHEETS, film, '_film.std.json');
  let full = readJson(cacheF, null);
  if (!full || full.plan !== plan) {
    fs.mkdirSync(path.dirname(cacheF), { recursive: true });
    const r = await engineCheck([filmPlan, path.join(path.dirname(cacheF), `.${film}.check.mp4`), '--lib', path.join(SERIES, 'tests', 'town', 'lib'), '--check']);
    full = { plan, at: new Date().toISOString(), ...r };
    if (!r.failed) writeJsonAtomic(cacheF, full);
  }
  return full;
}

/**
 * Промахи стандарта, которые остановят финал (холостой прогон 26.11.2026: в 11 из 12 кусков эпизода 1 есть промахи, а
 * render-blocky --final не начинает план с промахом; ответ аниматора --std в листе плану не передаётся — обход только
 * accept в плане с причиной). Для фильма с планом: промахи в планах [s0, s1] по кэшу проверки всего фильма (_film.std.json,
 * если он по нынешнему film.json; иначе null — неизвестно) и строка, которую вписать, чтобы финал прошёл.
 */
// меры всего фильма: принятие сцены их не снимает (series/tools/film.py, WHOLE), только FILM_ACCEPT фильма или правка плана
export const FILM_WHOLE_RULES = new Set(['faces', 'wpm', 'speech', 'action', 'words', 'music', 'air', 'silence', 'establishing']);
export function finalMisses(film, s0, s1) {
  const filmPlan = path.join(SERIES, film, 'render', 'film.json');
  let raw; try { raw = fs.readFileSync(filmPlan); } catch { return null; }
  const full = readJson(path.join(SHEETS, film, '_film.std.json'), null);
  if (!full || full.plan !== sha(raw) || full.failed) return null;
  return full.misses.filter((m) => m.shot != null && m.shot >= s0 && m.shot <= s1);
}
/** готовая отметка фильма для FILM_ACCEPT: место названо сценой и битом (у сцены ручной постановки её планом), у смены
 *  музыки сценой, с которой начинается новая пьеса. Номер плана фильма в отметку не пишется: он сдвигается при каждой
 *  подгонке по дублям (26.11.2026: пять номерных отметок за два часа перестали попадать в свои планы) */
export function filmMark(plan, sc, m) {
  if (!sc) return '';
  const k = m.shot - sc.shot0, changes = new Set((plan?._music || []).slice(1).map((p) => p.scenes?.[0]));
  const next = plan._scenes[plan._scenes.indexOf(sc) + 1];
  const at = m.rule === 'air' && k === 0 && changes.has(sc.id) ? sc : m.rule === 'air' && m.shot === sc.shot1 && next && changes.has(next.id) ? next : null;
  const where = at ? `'scene': '${at.id}'` : Array.isArray(sc.beatOf) ? `'scene': '${sc.id}', 'beat': ${sc.beatOf[k]}` : `'scene': '${sc.id}', 'shot': ${k + 1}`;
  return `: {'gap': '${m.rule}', ${where}, 'why': '<почему так>'}`;
}
/** что вписать, чтобы промах не держал финал: строка accept сценария (stagekit: accept KIND ID BEAT почему) или где ещё */
export function acceptHints(film, misses) {
  const plan = readJson(path.join(SERIES, film, 'render', 'film.json'), null);
  return (misses || []).map((m) => {
    const sc = plan?._scenes?.find((s) => m.shot >= s.shot0 && m.shot <= s.shot1);
    const who = /^([A-Z][A-Z0-9]*):/.exec(String(m.text || ''))?.[1] || '-';
    if (FILM_WHOLE_RULES.has(m.rule)) return `план ${m.shot} ${m.rule}: мера всего фильма — исправить план или принять в series/tools/film.py (FILM_ACCEPT) с причиной${filmMark(plan, sc, m)}`;
    if (!sc) return `план ${m.shot} ${m.rule}: сцена не найдена в плане фильма`;
    if (!Array.isArray(sc.beatOf)) return `план ${m.shot} ${m.rule}: сцена ручной постановки ${sc.id} — accept в её плане (series/tools/make-${sc.id}.py) с причиной`;
    const beat = (sc.beatOf[m.shot - sc.shot0] ?? 0) + 1;
    return `план ${m.shot} ${m.rule}: в сценарии сцены ${sc.id} — accept ${m.rule.replace(/ /g, '_')} ${who} ${beat} <почему так>`;
  });
}

export async function stdCheck(sc) {
  const f = files(sc.key), meta = readJson(f.meta, null);
  const [film, id] = sc.key.split('/');
  const filmPlan = path.join(SERIES, film, 'render', 'film.json');
  let misses, warnings, failed;
  if (fs.existsSync(filmPlan)) {
    // фильм с планом: проверка всего фильма один раз на версию film.json (около полутора минут), сцене — промахи её
    // планов (промахи без номера плана, вроде доли неподвижности за весь фильм, к сцене не относятся)
    const nums = sc.shots.map((s) => s.film).filter(Boolean);
    if (!nums.length) return null;
    const full = await filmStdFull(film);
    const lo = Math.min(...nums), hi = Math.max(...nums), mine = (x) => x.shot != null && x.shot >= lo && x.shot <= hi;
    misses = full.misses.filter(mine); warnings = full.warnings.filter(mine); failed = full.failed;
  } else {
    ({ misses, warnings, failed } = await engineCheck([path.join(SERIES, film, 'scenes', id, 'plan.json'), path.join(f.dir, `.${id}.check.mp4`), '--lib', path.join(SERIES, film, 'lib'), '--check']));
  }
  const rec = { key: sc.key, source: meta?.source || null, at: new Date().toISOString(), failed, misses, warnings };
  writeJsonAtomic(f.std, rec);
  return rec;
}
/**
 * Промахи по времени речи (wpm, speech, silence) у сцены, где не у всех реплик есть дубли, при сдаче не держат: длина
 * речи там расчётная, и подгонка по дублям всё равно её поменяет (координатор 26.11.2026: у эп.1 дубли есть у 230 из 407
 * реплик; у пляжа у всех 325). Лист пишет их «проверится при подгонке».
 */
export const SPEECH_RULES = new Set(['wpm', 'speech', 'silence']);
/** реплики без дублей по сценам плана фильма: план (у эп.1 2,3 МБ) разбирается один раз на его версию, а не для каждой сцены */
const UNVOICED = new Map();
function unvoicedByScene(filmPlan) {
  const st = statSafe(filmPlan);
  if (!st) return null;
  const k = `${st.mtimeMs}:${st.size}`, was = UNVOICED.get(filmPlan);
  if (was?.k === k) return was.by;
  const plan = readJson(filmPlan, null), by = new Map();
  for (const s of plan?._scenes || []) by.set(s.id, (plan.lines || []).filter((l) => l.t >= s.t0 - 1e-6 && l.t < s.t1 - 1e-6 && !l.voice).length);
  UNVOICED.set(filmPlan, { k, by });
  return by;
}
export function unvoicedLines(sc) {
  const [film, id] = String(sc.key).split('/');
  const filmPlan = path.join(SERIES, film, 'render', 'film.json');
  const by = unvoicedByScene(filmPlan);
  if (by) return by.get(id) || 0;
  const plan = readJson(path.join(SERIES, film, 'scenes', id, 'plan.json'), null);
  return (plan?.lines || []).filter((l) => !l.voice).length;
}

/** промахи стандарта по правилам: { <правило>: [текст, ...] } (по свежему листу) */
/**
 * «Висит в воздухе» (координатор 26.11.2026). По правкам владельца к пляжу (#302 «арбуз висит», #303 «висит над водой»):
 * правило движка float на пробе, его строки лежали в предупреждениях, сдачу не держали, и аниматоры их пропускали.
 * Теперь эти строки при сдаче листа идут отдельным списком:
 * - float — висит, ничего не касается;
 * - flight со словами «висит в воздухе» — полёт брошенного предмета;
 * - water — идёт по воде (так должна называться проверка пляжа, когда её добавят в движок).
 * По каждой строке нужно слово аниматора: --air "N=исправлю: что поправлю" (сдача закрыта до перерисовки, как
 * --issue), "N=задумано: полёт / прыжок / брошенный предмет", "N=ложная: почему" (по ложным считается точность
 * правила, как у модели). Без слова лист не сдаётся. На картинке листа строка видна у своего плана: красная рамка на
 * ближайшем кадре и подпись с её номером (markAir).
 */
export const AIR_RULES = { float: 'висит в воздухе', water: 'идёт по воде' };
const isAir = (x) => !!AIR_RULES[x.rule] || (x.rule === 'flight' && /висит/i.test(String(x.text)));
/**
 * Правила на пробе (проверка уроков 28.11.2026, главная причина 1). В стандарте движка 21 правило стоит «на пробе»
 * (advisory): их строки шли в предупреждения, сдачу не держали, лист их не печатал, и аниматоры их не читали. В плане
 * вышедшей свадьбы без ответа остались торт в теле и в голове, кольцо не в руке, книга за спиной (grip), crowd 4, back 7,
 * jerk 89; у пляжа 378 строк. Теперь слово аниматора нужно по каждой строке любого правила на пробе, тем же списком
 * и теми же словами, что у «висит в воздухе»: исправлю / задумано / ложная. Чтобы это не стоило по слову на строку:
 * слово можно дать на всё правило сцены (--air "jerk=ложная: почему"), а правило, которое по словам аниматоров шумит
 * (от TRIAL_MUTE.min слов, ложных от TRIAL_MUTE.falseShare), слова больше не просит и идёт инженеру на правку.
 * Правило, которое по словам точное (от TRIAL_READY.min слов, ложных до TRIAL_READY.falseShare), готово к снятию с
 * пробы: sheet.mjs trial печатает счёт.
 */
export const TRIAL_RU = { jerk: 'рывок', grip: 'предмет не в кисти', minecraft: 'хват не как в игре', tool: 'инструмент', crowd: 'чужое тело в кадре', back: 'спиной к объективу',
  bodies: 'тела друг в друге', through: 'сквозь предмет', vanish: 'пропал из плана', camera: 'камера', fidget: 'перебор поз', midstride: 'застыл на шаге', dig: 'копает мимо',
  lost: 'предмет потерян', continuity: 'склейка', screen: 'заслонён', mobstill: 'существо стоит фигурой', mobpop: 'существо выскочило', asset: 'нет в листе реквизита', flight: 'полёт предмета' };
export const TRIAL_MUTE = { min: 20, falseShare: 0.8 }, TRIAL_READY = { min: 20, falseShare: 0.1 };
/** строки правил на пробе свежей проверки стандартом (и промахи «висит в воздухе»): [{ n, rule, ru, air, text, shot,
 *  from, to }]; n — номер для --air. Сначала промахи «висит», потом предупреждения в порядке движка */
export function airLines(stdRec) {
  return [...(stdRec?.misses || []).filter(isAir), ...(stdRec?.warnings || [])].map((x, i) => {
    const m = /с (\d+(?:\.\d+)?) по (\d+(?:\.\d+)?) с/.exec(String(x.text)), air = isAir(x);
    return { n: i + 1, rule: x.rule, ru: air ? AIR_RULES[x.rule] || 'висит в воздухе' : TRIAL_RU[x.rule] || x.rule, air, text: String(x.text), shot: x.shot ?? null, from: m ? Number(m[1]) : null, to: m ? Number(m[2]) : null };
  });
}
export const trialLines = airLines;
/**
 * Слова аниматора по строкам правил на пробе: given это items.air из команды ({ '3': слово, 'jerk': слово на всё
 * правило сцены }). Возвращает { <номер строки>: слово с правилом и текстом строки }. Отказ (Error), если названа
 * строка или правило, которых в сцене нет, слово не из трёх видов, или по строке не шумного правила слова нет.
 */
export function trialWords(air, given, key = '') {
  const words = {};
  for (const [k, v] of Object.entries(given || {})) if (/^\d+$/.test(k)) words[k] = v;
  for (const [k, v] of Object.entries(given || {})) {
    if (/^\d+$/.test(k)) continue;
    const mine = air.filter((l) => l.rule === k);
    if (!mine.length) throw new Error(`--air ${k}: строк правила ${k} в этой сцене нет (правила строк: ${[...new Set(air.map((l) => l.rule))].join(', ') || 'нет'})`);
    for (const l of mine) if (!words[l.n]) words[l.n] = { ...v };
  }
  for (const [n, v] of Object.entries(words)) {
    const l = air.find((x) => String(x.n) === String(n));
    if (!l) throw new Error(`--air ${n}: такой строки нет (строк правил на пробе ${air.length}: node studio/bin/sheet.mjs show --scene ${key})`);
    if (!['fix', 'known', 'false'].includes(v.state) || !String(v.text || '').trim()) throw new Error(`--air ${n}: нужно «исправлю: …», «задумано: …» или «ложная: …»`);
    v.rule = l.rule; v.line = l.text.slice(0, 200);
  }
  const silent = air.filter((l) => !words[l.n] && !l.muted);
  if (silent.length) {
    const by = {};
    for (const l of silent) (by[l.rule] ||= []).push(l.n);
    throw new Error(`правила на пробе: нет слова по строкам ${silent.map((l) => l.n).join(', ')} из ${air.length} (${Object.entries(by).map(([r, ns]) => `${r}: ${ns.join(', ')}`).join('; ')}). По каждой: --air "N=исправлю: что поправлю" (сдача закрыта до перерисовки), --air "N=задумано: почему так" или --air "N=ложная: почему"; несколько строк разом: --air "3,5=..."; всё правило сцены разом: --air "jerk=ложная: почему". Строки и кадры (красная рамка на листе): node studio/bin/sheet.mjs show --scene ${key}`);
  }
  return words;
}
/** слово, записанное по строке: по её тексту (номера строк сдвигаются, когда список меняется), иначе по номеру */
export function wordOf(words, l) {
  const cut = String(l.text).slice(0, 200);
  return Object.values(words || {}).find((w) => w?.line === cut) || (words?.[l.n] && !words[l.n].line ? words[l.n] : null);
}
/** слово аниматора по строке: «исправлю: …» (fix), «задумано: …» (known), «ложная: …» (false) */
export function airWord(text) {
  const t = String(text || '').trim(), low = t.toLowerCase();
  const state = /^исправ/.test(low) ? 'fix' : /^задума/.test(low) ? 'known' : /^ложн/.test(low) ? 'false' : null;
  return state ? { state, text: t } : null;
}
/** строка листа (план) и кадр (0..2: начало, середина, конец) для строки «висит в воздухе» */
function airPlace(sc, line) {
  const film = fs.existsSync(path.join(SERIES, sc.key.split('/')[0], 'render', 'film.json'));
  const r = sc.shots.findIndex((s) => (film ? s.film : s.n) === line.shot);
  if (r < 0) return null;
  const s = sc.shots[r], dur = Math.max(0.01, s.t1 - s.t0);
  const mid = line.from != null ? ((line.from + (line.to ?? line.from)) / 2) / dur : 0.5;
  const c = [0.15, 0.5, 0.85].reduce((best, q, i) => (Math.abs(q - mid) < Math.abs([0.15, 0.5, 0.85][best] - mid) ? i : best), 0);
  return { r, c, n: s.n };
}
/** точность правил на пробе по словам аниматоров: { <правило>: { words, falses, fix, known, muted, ready } }.
 *  muted: правило шумит, слова больше не просит; ready: правило точное, готово к снятию с пробы (пороги выше) */
let precMemo = null;
export function airPrecision() {
  if (precMemo && Date.now() - precMemo.at < 3000) return precMemo.by;
  const by = {};
  try {
    for (const film of fs.readdirSync(SHEETS)) {
      const dir = path.join(SHEETS, film);
      let names = [];
      try { names = fs.readdirSync(dir).filter((n) => n.endsWith('.check.json')); } catch { continue; }
      for (const n of names) for (const v of Object.values(readJson(path.join(dir, n), null)?.items?.air || {})) {
        const b = (by[v.rule || 'float'] ||= { words: 0, falses: 0, fix: 0, known: 0 });
        b.words++; if (v.state === 'false') b.falses++; else if (v.state === 'fix') b.fix++; else if (v.state === 'known') b.known++;
      }
    }
  } catch { /* листов ещё нет */ }
  for (const b of Object.values(by)) {
    const share = b.words ? b.falses / b.words : 0;
    b.muted = b.words >= TRIAL_MUTE.min && share >= TRIAL_MUTE.falseShare;
    b.ready = b.words >= TRIAL_READY.min && share <= TRIAL_READY.falseShare;
  }
  precMemo = { at: Date.now(), by };
  return by;
}
/** сколько строк каждого правила на пробе стоит в проверках стандартом листов: { <правило>: n }; film: только он */
export function trialSeen(film = null) {
  const by = {};
  try {
    for (const f of fs.readdirSync(SHEETS)) {
      if (film && f !== film) continue;
      let names = [];
      try { names = fs.readdirSync(path.join(SHEETS, f)).filter((n) => n.endsWith('.std.json') && !n.startsWith('_')); } catch { continue; }
      for (const n of names) for (const l of airLines(readJson(path.join(SHEETS, f, n), null))) by[l.rule] = (by[l.rule] || 0) + 1;
    }
  } catch { /* листов ещё нет */ }
  return by;
}
/**
 * Метки «висит в воздухе» на картинке листа: у плана строки — красная рамка на ближайшем кадре и красная подпись
 * «N: висит …» в строке подписи. Рисуются поверх исходника листа (.<сцена>.base.jpg), поэтому повтор их не удваивает.
 * Возвращает число строк.
 */
export async function markAir(sc) {
  const f = files(sc.key), meta = readJson(f.meta, null), std = readJson(f.std, null);
  if (!meta || !fs.existsSync(f.image)) return 0;
  const lines = std && std.source === meta.source ? airLines(std) : [];
  if (!fs.existsSync(f.base)) { if (!lines.length) return 0; fs.copyFileSync(f.image, f.base); }
  const cw = W * 3 + PAD * 4, rh = H + LABEL + PAD;
  const byRow = new Map();
  for (const l of lines) { const p = airPlace(sc, l); if (p) (byRow.get(p.r) || byRow.set(p.r, []).get(p.r)).push({ ...l, c: p.c }); }
  const esc = (t) => String(t).replace(/[\\:'%]/g, (m) => `\\${m}`);
  const parts = [];
  for (const [r, list] of byRow) {
    for (const c of new Set(list.map((x) => x.c))) parts.push(`drawbox=x=${PAD + c * (W + PAD)}:y=${r * rh + LABEL}:w=${W}:h=${H}:color=0xff3030@0.95:t=4`);
    const what = `${list.every((x) => x.rule === 'water') ? 'по воде' : list.every((x) => x.air) ? 'висит' : 'на пробе'}: ${list.map((x) => `${x.n}) ${String(x.text).split(':')[0].slice(0, 16)}${x.from != null ? ` ${x.from}-${x.to}` : ''}`).join('  ')}`;
    parts.push(`drawtext=fontfile=${FONT}:text='${esc(what.slice(0, 60))}':x=${Math.round(cw * 0.42)}:y=${r * rh + 3}:fontsize=15:fontcolor=0xff5050`);
  }
  const out = path.join(f.dir, `.${path.basename(f.image)}.air.${process.pid}.jpg`);
  if (!parts.length) { fs.copyFileSync(f.base, out); fs.renameSync(out, f.image); return 0; }
  const r = await ffmpegAsync(['-i', f.base, '-vf', parts.join(','), '-frames:v', '1', '-q:v', '4', out], { cwd: FONT_DIR });
  if (!r.ok) throw new Error(`${sc.key}: метки «висит в воздухе» не легли на лист: ${r.why}`);
  fs.renameSync(out, f.image);
  return lines.length;
}

export function stdByRule(std) {
  const by = {};
  for (const x of std?.misses || []) (by[x.rule] ||= []).push(x.text);
  return by;
}

/**
 * Проверка кадров листа моделью OpenAI до аниматора и владельца (координатор 26.11.2026: правок владельца на сцену 1,5 ->
 * не больше 0,5). Каждый кадр листа уходит в модель (параллельно 8); найденное ложится в <сцена>.ai.json как
 * предложенные ошибки по классам листа. sheet.mjs check не примет «ок» по классу, где модель что-то нашла: аниматор
 * отмечает это --issue (исправлю) или --known (так задумано, с причиной).
 */
export async function aiCheck(sc, { model } = {}) {
  if (!openaiEnabled()) throw new Error(OFF_WHY);
  const f = files(sc.key), meta = readJson(f.meta, null);
  if (!meta?.frames?.length) throw new Error(`${sc.key}: у листа нет кадров для модели (лист снят до 26.11.2026 06:40): sheet.mjs make --scene ${sc.key} --force`);
  const { lookMany, MODEL } = await import('./oaicheck.mjs');
  const t0 = Date.now();
  const res = await lookMany(meta.frames.map((x) => ({ ...x, file: path.join(f.frames, x.file) })), { model: model || MODEL });
  const findings = [], errors = [];
  for (const r of res) {
    if (r.error) { errors.push(`r${r.row}c${r.col}: ${r.error}`); continue; }
    for (const i of r.issues) findings.push({ shot: r.shot, film: r.film, row: r.row, col: r.col, check: i.check, class: i.class, what: i.what });
  }
  const rec = { key: sc.key, source: meta.source, model: model || MODEL, at: new Date().toISOString(), frames: res.length, sec: Math.round((Date.now() - t0) / 100) / 10, tokens: res.reduce((a, r) => a + (r.tokens || 0), 0), findings, errors };
  writeJsonAtomic(f.ai, rec);
  return rec;
}
/**
 * Точность модели по классам из отметок аниматоров (координатор 26.11.2026: «проверка не должна замедлять»): находка
 * класса на плане, отмеченная --false, ложная; находки класса, отмеченного --issue, верные (кроме ложных); --known не
 * считается. Класс с точностью ниже 30% на 20 и больше отметках приглушается сам: его находки видны, но сдачу не держат,
 * пока подсказку модели не поправят. { byClass: { <класс>: { tp, fp, n, precision, muted } }, marks }
 */
export const MUTE = { minMarks: 20, below: 0.3 };
let precisionCache = { at: 0, value: null };
export function aiPrecision() {
  if (precisionCache.value && Date.now() - precisionCache.at < 30000) return precisionCache.value;
  const byClass = {};
  let marks = 0;
  let films = [];
  try { films = fs.readdirSync(SHEETS); } catch { /* листов нет */ }
  for (const film of films) {
    let names = [];
    try { names = fs.readdirSync(path.join(SHEETS, film)).filter((n) => n.endsWith('.check.json')); } catch { continue; }
    for (const n of names) {
      const id = n.slice(0, -'.check.json'.length);
      const rec = readJson(path.join(SHEETS, film, n), null), ai = readJson(path.join(SHEETS, film, `${id}.ai.json`), null);
      if (!rec || !ai || ai.source !== rec.source) continue;
      const plans = {};
      for (const x of ai.findings || []) (plans[x.check] ||= new Set()).add(Number(x.shot));
      for (const [k, set] of Object.entries(plans)) {
        const it = rec.items?.[k];
        if (!it) continue;
        const falses = new Set((it.false || []).map(Number));
        const c = (byClass[k] ||= { tp: 0, fp: 0 });
        for (const shot of set) {
          if (falses.has(shot)) { c.fp++; marks++; } else if (it.state === 'issue') { c.tp++; marks++; }
        }
      }
    }
  }
  for (const c of Object.values(byClass)) { c.n = c.tp + c.fp; c.precision = c.n ? Math.round((100 * c.tp) / c.n) / 100 : null; c.muted = c.n >= MUTE.minMarks && c.precision < MUTE.below; }
  precisionCache = { at: Date.now(), value: { byClass, marks } };
  return precisionCache.value;
}

/** находки модели по классам листа: { <класс>: [ 'план N: что', ... ] } (по свежему листу) */
export function aiByClass(ai) {
  // одна строка на план и класс (одну ошибку модель видит на всех трёх кадрах плана): первый текст и число кадров
  const seen = new Map();
  for (const x of ai?.findings || []) {
    const k = `${x.check}|${x.shot}`;
    if (!seen.has(k)) seen.set(k, { check: x.check, shot: x.shot, what: x.what, frames: new Set() });
    seen.get(k).frames.add(x.col);
  }
  const by = {};
  for (const v of [...seen.values()].sort((a, b) => a.shot - b.shot)) (by[v.check] ||= []).push(`план ${v.shot}: ${v.what}${v.frames.size > 1 ? ` (кадров ${v.frames.size})` : ''}`);
  return by;
}

/** ffmpeg без окна, обещанием (код и хвост ошибки) */
function ffmpegAsync(args, opts = {}) {
  return new Promise((resolve) => {
    execFile('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', ...args], { windowsHide: true, timeout: 300000, maxBuffer: 1 << 24, ...opts }, (err, _out, errOut) => resolve({ ok: !err, why: String(errOut || err?.message || '').trim().split('\n').slice(-1)[0] }));
  });
}
/** задачи по n штук одновременно */
async function pool(items, n, fn) {
  let i = 0;
  await Promise.all(Array.from({ length: Math.min(n, items.length) }, async () => { for (;;) { const k = i++; if (k >= items.length) return; await fn(items[k], k); } }));
}

/**
 * Лист сцены: три кадра на план (15, 50 и 85% его длины, не на склейке) и сетка с подписями. Каждый кадр снимается
 * отдельным быстрым поиском (-ss перед -i), по 6 одновременно: большой кадр для модели (размер ролика) и клетка листа
 * 320x180 одним вызовом. Лист складывается построчно, строки склеиваются в конце. (26.11.2026: один проход с длинным
 * select по всем кадрам сцены и одна сетка из сотни входов падали у сцен от ~35 планов: «Cannot allocate memory».)
 */
export async function makeSheet(sc) {
  if (!sc.video || !sc.shots.length) throw new Error(`${sc.key}: нет ролика сцены, лист снимать не с чего`);
  const f = files(sc.key);
  fs.mkdirSync(f.dir, { recursive: true });
  const tmp = fs.mkdtempSync(path.join(f.dir, '.sheet-'));
  try {
    // секунды плана в ролике: vt0, vt1 (у сцены из кусков черновика у каждого плана свой кусок); у остальных t0, t1
    const shots = sc.shots.map((s, r) => ({ ...s, r, video: s.video || sc.video, vt0: s.vt0 ?? s.t0, vt1: s.vt1 ?? s.t1 }));
    const jobs = [];
    for (const s of shots) [0.15, 0.5, 0.85].forEach((q, c) => jobs.push({ r: s.r, c, video: s.video, t: Math.max(0, s.vt0 + (s.vt1 - s.vt0) * q) }));
    const big = path.join(tmp, 'big'), small = path.join(tmp, 'small');
    fs.mkdirSync(big); fs.mkdirSync(small);
    const pick = new Map();   // "строка:кадр" -> { big, small }
    await pool(jobs, 6, async (j) => {
      const name = `r${j.r + 1}c${j.c + 1}.jpg`, b = path.join(big, name), sm = path.join(small, name);
      // последний кадр ролика: секунда чуть раньше конца (поиск за конец кадра не даёт)
      for (const t of [j.t, Math.max(0, j.t - 0.1), Math.max(0, j.t - 0.5)]) {
        const r = await ffmpegAsync(['-ss', t.toFixed(3), '-i', j.video, '-an', '-filter_complex', `[0:v]split=2[a][b];[b]scale=${W}:${H}[s]`, '-map', '[a]', '-frames:v', '1', '-q:v', '3', b, '-map', '[s]', '-frames:v', '1', '-q:v', '4', sm]);
        if (r.ok && fs.existsSync(b) && fs.existsSync(sm)) { pick.set(`${j.r}:${j.c}`, { big: b, small: sm }); return; }
      }
    });
    if (!pick.size) throw new Error(`${sc.key}: ни один кадр не снялся с ${path.basename(sc.video)}`);
    // строки листа: подпись (план, секунда в сцене, длина) и три клетки; потом строки одна под другой
    const cw = W * 3 + PAD * 4, rh = H + LABEL + PAD;
    const label = (s) => `план ${s.n}${s.film ? ` (${s.film} в фильме)` : ''}   ${r2(s.t0 - sc.t0).toFixed(1)}-${r2(s.t1 - sc.t0).toFixed(1)} с   ${r2(s.t1 - s.t0).toFixed(1)} с`;
    const rowsDir = path.join(tmp, 'rows');
    fs.mkdirSync(rowsDir);
    const rowFiles = shots.map((s) => path.join(rowsDir, `row${String(s.r + 1).padStart(4, '0')}.png`));
    await pool(shots, 6, async (s) => {
      const inputs = [];
      let chain = `color=c=0x202020:s=${cw}x${rh}:d=1[bg]`, last = 'bg', idx = 0;
      for (let c = 0; c < 3; c++) {
        const p = pick.get(`${s.r}:${c}`);
        if (!p) continue;
        inputs.push('-i', p.small);
        chain += `;[${last}][${idx}:v]overlay=${PAD + c * (W + PAD)}:${LABEL}[o${idx}]`; last = `o${idx}`; idx++;
      }
      // шрифт студии берётся из её папки (cwd): путь с двоеточием диска ffmpeg в фильтре не понимает
      const text = label(s).replace(/[\\:']/g, (m) => `\\${m}`);
      chain += `;[${last}]drawtext=fontfile=${FONT}:text='${text}':x=${PAD + 2}:y=3:fontsize=15:fontcolor=white[t]`;
      const r = await ffmpegAsync([...inputs, '-filter_complex', chain, '-map', '[t]', '-frames:v', '1', rowFiles[s.r]], { cwd: FONT_DIR });
      if (!r.ok) throw new Error(`${sc.key}: строка плана ${s.n} не сложилась: ${r.why}`);
    });
    const out = path.join(f.dir, `.${path.basename(f.image)}.${process.pid}.jpg`);
    // строки склеиваются списком картинок (concat), не сотней входов одного фильтра
    const list = path.join(tmp, 'rows.txt');
    fs.writeFileSync(list, rowFiles.map((x) => `file '${x.replace(/\\/g, '/')}'`).join('\n') + '\n');
    const tile = await ffmpegAsync(['-f', 'concat', '-safe', '0', '-i', list, '-vf', `tile=1x${rowFiles.length},pad=iw:ih+${PAD}:0:0:color=0x202020`, '-frames:v', '1', '-q:v', '4', out]);
    if (!tile.ok) throw new Error(`${sc.key}: лист не сложился: ${tile.why}`);
    fs.renameSync(out, f.image);
    fs.rmSync(f.base, { force: true });   // исходник прошлого листа (без меток «висит в воздухе») больше не нужен
    // кадры листа для модели: <сцена>.frames/r<строка>c<кадр>.jpg (прежние убираются: они от прошлого ролика)
    fs.rmSync(f.frames, { recursive: true, force: true });
    fs.mkdirSync(f.frames, { recursive: true });
    const frames = [];
    shots.forEach((s) => { for (let c = 0; c < 3; c++) { const p = pick.get(`${s.r}:${c}`); if (!p) continue; const name = `r${s.r + 1}c${c + 1}.jpg`; fs.copyFileSync(p.big, path.join(f.frames, name)); frames.push({ row: s.r + 1, col: c + 1, shot: s.n, film: s.film || null, file: name }); } });
    // отпечаток содержимого листа: байты всех его кадров. Ролик перерисован, а кадры те же (кадры из кэша, сменилась
    // только библиотека в том, чего сцена не показывает): проверка аниматора, отчёт модели и стандарт переносятся на новый
    // лист (инженер студии, 26.11.2026: после подмены библиотеки сданные сцены пляжа теряли проверку, ~10 минут работы)
    const content = createHash('sha256');
    for (const x of frames) content.update(fs.readFileSync(path.join(f.frames, x.file)));
    const meta = { key: sc.key, title: sc.title, video: sc.video, t0: sc.t0, t1: sc.t1, shots: sc.shots.length, source: sourceOf(sc), made: new Date().toISOString(), image: f.image, frames, missing: jobs.length - pick.size, content: content.digest('hex').slice(0, 24) };
    const before = readJson(f.meta, null);
    if (before?.content && before.content === meta.content && before.source !== meta.source) {
      for (const file of [f.check, f.ai, f.std]) {
        const rec = readJson(file, null);
        if (rec && rec.source === before.source) writeJsonAtomic(file, { ...rec, source: meta.source, carried: { from: before.source, at: meta.made } });
      }
    }
    writeJsonAtomic(f.meta, meta);
    return meta;
  } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
}

/** состояние листа и проверки сцены: { sheet: { url, made, fresh } | null, check: { ..., fresh, open } | null, state, stateRu } */
/**
 * Темп сцены при сдаче (список инженера 26.11.2026, п. 20, критик: у пляжа 14 из 21 минуты медленнее эталона): склейки в
 * минуту по планам сцены против эталона конкурентов (studio/tempo/benchmark.json, tempo.mjs build: склеек в минуте —
 * медиана и нижняя четверть). Окно минуты (хвост от 30 с — своим окном, склейки пересчитаны на минуту) ниже нижней
 * четверти: его длинные планы (дольше p90 плана эталона) просятся вторым ракурсом. Только совет: сдачу не держит.
 */
export function sceneTempo(sc) {
  const bench = readJson(path.join(STUDIO, 'tempo', 'benchmark.json'), null)?.target;
  if (!bench || !sc?.shots?.length) return null;
  const base = sc.shots[0].t0;
  const shots = sc.shots.map((s) => ({ n: s.n, film: s.film, t: s.t0 - base, dur: s.t1 - s.t0 }));
  const end = shots.at(-1).t + shots.at(-1).dur;
  if (!(end > 0)) return null;
  const p25 = bench.minute_cuts?.p25 ?? 18, median = bench.minute_cuts?.median ?? 23, longShot = bench.p90_shot ?? 4.1;
  const windows = [];
  for (let w0 = 0; w0 < end; w0 += 60) {
    const w1 = Math.min(end, w0 + 60), len = w1 - w0;
    if (len < 30) break;   // хвост короче 30 с: мало планов, чтобы судить о минуте
    const inW = shots.filter((s) => s.t >= w0 - 1e-6 && s.t < w1 - 1e-6);
    const cuts = Math.round((inW.length * 60) / len);
    windows.push({ from: w0, to: w1, cuts, slow: cuts < median, veryslow: cuts < p25, long: inW.filter((s) => s.dur > longShot).sort((a, b) => b.dur - a.dur).map((s) => ({ n: s.n, film: s.film, dur: Math.round(s.dur * 10) / 10 })) });
  }
  return { perMin: Math.round((shots.length / end) * 600) / 10, p25, median, seconds: Math.round(end), windows, slow: windows.filter((w) => w.slow).length, veryslow: windows.filter((w) => w.veryslow).length };
}
const mmss = (t) => `${Math.floor(t / 60)}:${String(Math.round(t % 60)).padStart(2, '0')}`;
/** темп сцены строками для листа (sheet.mjs make и show) */
export function tempoLines(t) {
  if (!t) return [];
  const out = [`темп: ${t.perMin} склеек в минуту (эталон: минута медианой ${t.median}, нижняя четверть ${t.p25}); ${t.windows.length ? `медленнее эталона ${t.slow} из ${t.windows.length} минут` : 'сцена короче 30 с: по минутам не судится'}`];
  for (const w of t.windows.filter((x) => x.slow)) out.push(`  ${mmss(w.from)}–${mmss(w.to)}: ${w.cuts} склеек в минуту${!w.veryslow ? ' — медленнее медианы эталона' : ` — ниже нижней четверти: второй ракурс${w.long.length ? ` в длинных планах ${w.long.slice(0, 5).map((s) => `${s.n}${s.film ? ` (${s.film} в фильме)` : ''} ${String(s.dur).replace('.', ',')} с`).join(', ')}` : ': планов дольше эталона нет, чаще склейки по репликам'}`}`);
  return out;
}

export function sceneState(sc) {
  const f = files(sc.key), src = sourceOf(sc);
  const meta = readJson(f.meta, null), st = statSafe(f.image);
  const sheet = meta && st ? { url: fileUrl(f.image, st.mtimeMs), made: meta.made, fresh: !!src && meta.source === src, image: f.image } : null;
  const rec = readJson(f.check, null);
  // открытые ошибки: классы с --issue и строки «висит в воздухе» со словом «исправлю» (сдача закрыта до перерисовки)
  const check = rec ? { ...rec, fresh: !!src && rec.source === src, open: [...Object.entries(rec.items || {}).filter(([, v]) => v.state === 'issue').map(([k, v]) => ({ id: k, text: v.text })), ...Object.entries(rec.items?.air || {}).filter(([, v]) => v.state === 'fix').map(([n, v]) => ({ id: !v.rule || AIR_RULES[v.rule] || v.rule === 'flight' ? 'float' : v.rule, text: `${!v.rule || AIR_RULES[v.rule] || v.rule === 'flight' ? 'висит' : TRIAL_RU[v.rule] || v.rule}, строка ${n}: ${v.text}` }))] } : null;
  // проверка моделью выключена (oaicheck.mjs openaiEnabled): прежние отчёты модели листа не касаются — ни находок, ни «не смотрела»
  const aiRec = openaiEnabled() ? readJson(f.ai, null) : null, stdRec = readJson(f.std, null);
  let std = stdRec && meta && stdRec.source === meta.source && sheet?.fresh ? { at: stdRec.at, misses: stdRec.misses.length, byRule: stdByRule(stdRec), warnings: stdRec.warnings.length, air: airLines(stdRec).map((l) => ({ ...l, muted: !!airPrecision()[l.rule]?.muted })) } : null;
  if (std) { let un = 0; try { un = unvoicedLines(sc); } catch { /* */ } std = { ...std, unvoiced: un, deferred: un ? Object.keys(std.byRule).filter((r) => SPEECH_RULES.has(r)) : [] }; }
  // модель смотрела лист, только если ответила хотя бы на 80% кадров; иначе лист для модели не просмотрен (aiFailed с
  // причиной), а не «модель ничего не нашла» («Ночь: пляж, правки», 26.11.2026: у OpenAI кончились кредиты)
  const aiSeen = aiRec && meta && aiRec.source === meta.source && sheet?.fresh;
  const aiOk = aiSeen && (aiRec.errors?.length || 0) <= 0.2 * Math.max(1, aiRec.frames || 0);
  const ai = aiOk ? { model: aiRec.model, at: aiRec.at, findings: aiRec.findings.length, byClass: aiByClass(aiRec), errors: aiRec.errors?.length || 0 } : null;
  const aiFailed = aiSeen && !aiOk ? { at: aiRec.at, errors: aiRec.errors.length, frames: aiRec.frames, why: String(aiRec.errors[0] || '').replace(/^r\d+c\d+: /, '') } : null;
  let state;
  if (!src) state = 'novideo';
  else if (!sheet || !sheet.fresh) state = 'nosheet';
  else if (!check || !check.fresh) state = 'unchecked';
  else if (check.open.length) state = 'issues';
  else state = 'checked';
  const stateRu = { novideo: sc.waiting || 'ролика сцены нет', nosheet: 'лист не снят (или ролик перерисован после него)', unchecked: 'лист не проверен', issues: `ошибки не исправлены: ${[...new Set((check?.open || []).map((x) => CHECKS.find((c) => c.id === x.id)?.ru || x.id))].join(', ')}`, checked: 'лист проверен' }[state];
  let tempo = null;
  try { tempo = sceneTempo(sc); } catch { /* эталона нет */ }
  return { key: sc.key, id: sc.id, title: sc.title, shots: sc.shots.length, state, stateRu, sheet, check, ai, aiFailed, std, tempo };
}

/**
 * Записать самопроверку сцены по свежему листу. items: { <класс>: { state: 'ok' | 'issue' | 'known', text? } }; все классы
 * CHECKS обязательны. issue — ошибка, которую исправят (сдача закрыта, пока она есть); known — оставлено намеренно, с причиной
 * (сдачу не держит, видно владельцу).
 */
export function recordCheck(key, { session, items }) {
  const sc = sceneOf(key);
  if (!sc) throw new Error(`нет сцены ${key}: node studio/bin/sheet.mjs status --film ${String(key).split('/')[0]}`);
  const s = sceneState(sc);
  if (s.state === 'novideo') throw new Error(`${key}: ролика сцены нет`);
  if (s.state === 'nosheet') throw new Error(`${key}: лист не снят или устарел (ролик перерисован): node studio/bin/sheet.mjs make --scene ${key}, посмотри его и тогда записывай`);
  const missing = CHECKS.filter((c) => !items[c.id]).map((c) => `${c.id} (${c.ru})`);
  if (missing.length) throw new Error(`не по всем классам: нет ${missing.join(', ')}. Каждый класс: --ok или --issue/--known с текстом`);
  for (const [k, v] of Object.entries(items)) {
    if (k === 'std' || k === 'air') continue;
    if (!CHECK_IDS.has(k)) throw new Error(`нет класса ${k}: ${[...CHECK_IDS].join(', ')}`);
    if (v.state !== 'ok' && !String(v.text || '').trim()) throw new Error(`${k}: у ошибки нужен текст (план и что не так)`);
  }
  // модель нашла ошибки по классу: «ок» по нему не принимается, пока аниматор не отметит их --issue или --known
  const by = s.ai?.byClass || {}, prec = aiPrecision().byClass;
  const raw = readJson(files(key).ai, null);
  const plansOf = (k) => new Set((raw?.findings || []).filter((x) => x.check === k).map((x) => Number(x.shot)));
  const unseen = Object.entries(by).filter(([k]) => {
    if (items[k]?.state !== 'ok' || prec[k]?.muted) return false;
    const falses = new Set((items[k].false || []).map(Number));
    return [...plansOf(k)].some((shot) => !falses.has(shot));
  });
  const deferred = new Set(s.std?.deferred || []);
  // «висит в воздухе»: по каждой строке слово аниматора (исправлю / задумано / ложная); правила списка отвечаются здесь, не --std
  // и по каждой строке правила на пробе (проверка уроков 28.11.2026): trialWords
  const air = s.std?.air || [];
  const words = trialWords(air, items.air, key);
  if (Object.keys(words).length || items.air) items.air = words;
  const stdLeft = Object.entries(s.std?.byRule || {}).filter(([rule]) => !deferred.has(rule) && !AIR_RULES[rule] && !String(items.std?.[rule] || '').trim());
  if (stdLeft.length) throw new Error(`стандарт финала: промахи в плане сцены (исправь план и перерисуй, или отметь --std "правило=почему так оставлено"; ложный промах — так же, с пометкой «ложный»):\n${stdLeft.map(([rule, list]) => `  ${rule}: ${list.slice(0, 4).join('; ')}${list.length > 4 ? ` и ещё ${list.length - 4}` : ''}`).join('\n')}`);
  if (unseen.length) throw new Error(`модель нашла на листе (отметь каждое --issue "класс=..." (исправлю), --known "класс=... почему так оставлено" или --false "класс=план N, план M" (модель ошиблась)):\n${unseen.map(([k, list]) => `  ${k} (${CHECKS.find((c) => c.id === k)?.ru || k}): ${list.join('; ')}`).join('\n')}`);
  const rec = { key, session: session || null, time: new Date().toISOString(), source: sourceOf(sc), sheetMade: s.sheet.made, items };
  writeJsonAtomic(files(key).check, rec);
  return sceneState(sc);
}

/** ворота сдачи анимации фильма: у каждой сцены свежий проверенный лист без открытых ошибок */
export function gate(film) {
  const scenes = filmScenes(film);
  if (!scenes.length) return { ok: false, film, scenes: [], why: `у фильма ${film} нет сцен с роликом (нет черновика по плану или списка частей с роликами)` };
  const rows = scenes.map(sceneState);
  const bad = rows.filter((r) => r.state !== 'checked');
  return { ok: !bad.length, film, scenes: rows, bad, why: bad.length ? `сцен без проверенного листа ${bad.length} из ${rows.length}: ${bad.slice(0, 8).map((r) => `${r.id} (${r.stateRu})`).join('; ')}${bad.length > 8 ? ` и ещё ${bad.length - 8}` : ''}` : `все ${rows.length} сцен проверены` };
}

/** сводка по фильму для студии */
export function filmSheets(film) {
  const rows = filmScenes(film).map(sceneState);
  return { film, scenes: rows, checked: rows.filter((r) => r.state === 'checked').length, total: rows.length };
}

/** фильмы, у которых есть сцены для листов */
export function sheetFilms() {
  let list = []; try { list = fs.readdirSync(SERIES, { withFileTypes: true }).filter((d) => d.isDirectory() && /^(episode\d+|ep\d+-[\w-]+)$/i.test(d.name)).map((d) => d.name); } catch { /* */ }
  return list.filter((f) => fs.existsSync(path.join(SERIES, f, 'render', 'film-draft.shown.json')) || fs.existsSync(path.join(SERIES, f, 'scenes', 'film-list.txt')));
}
