// Критик кадров для ai.mjs look.
//   1) Модель описывает кадры вслепую: видит только картинки и список внешности персонажей, плана не знает.
//      Пишет, кто в кадре, поза, лицо, значки, видимые дефекты.
//   2) Сверка с plan.json идёт правилами в коде, без модели: главный персонаж кадра на месте, лицо не противоположное,
//      лежит или стоит, записан ли дефект.
// Почему так (проверено самопроверкой 2026-11-24 на сцене 1):
//   - кадры вместе с планом в одном запросе: модель пересказывала план вместо картинки, пропустила 4 подмены из 4;
//   - сверку текста делала та же модель: поймала 4 из 4, но дала 4 ложных замечания из 4 (цеплялась к синонимам и значкам).
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

export const BATCH = 8;   // кадров в одном запросе к модели
const CAST_FILE = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'critic-cast.json');

/** внешность персонажей (ключ: роль из плана) и группы «один герой в разных костюмах» */
export function loadCast() {
  try {
    const j = JSON.parse(fs.readFileSync(CAST_FILE, 'utf8'));
    const same = Array.isArray(j._same) ? j._same : [];
    delete j._about; delete j._same;
    return { looks: j, same };
  } catch { return { looks: {}, same: [] }; }
}

/**
 * Запрос к модели: что видно. Списка персонажей в запросе нет нарочно: получив список, модель в крупных планах называла
 * случайное имя и списывала его внешность из списка вместо картинки (кусок 1 фильма, 2026-11-24: на кадре JJ в красной
 * кофте, в ответе «SIS, чёрная одежда»). Кто в кадре, решает код: сверяет описание с внешностью ролей (matcher ниже).
 */
export function describeSystem(plan, extra) {
  return `Ты описываешь кадры 3D-мультфильма в стиле Minecraft: кубические персонажи, плоские нарисованные лица. Описывай только то, что видно на каждой картинке, ничего не додумывай и не переноси детали с одного кадра на другой. Имён персонажей не называй.

Для каждого кадра верни:
- characters: все персонажи в кадре, главный (самый крупный) первым. У каждого:
  look: внешность, как она видна в этом кадре: цвет волос или головы, цвет глаз, цвет и вид одежды, заметные вещи (наушники, шляпа, шлем, очки, галстук, бант, панцирь, маска, повязка). От 4 до 10 слов. Чего в кадре не видно, не пиши;
  pose: одно из "стоит", "сидит", "лежит", "идёт", "бежит", "прыгает", и через запятую что делают руки;
  face: одно из "улыбка", "смех", "плач", "страх", "тревога", "злость", "удивление", "спокойное", "спит", "не видно";
  size: "крупно", "средне" или "мелко".
- effects: значки и эффекты рядом с персонажами (восклицательный знак, капля пота, слёзы, Zzz, блёстки, облачко с картинкой) или "".
- place: где это, 2-4 слова.
- defects: только явные дефекты картинки или "": часть тела проходит сквозь тело, мебель или стену; персонаж стоит, а ступни заметно выше пола или утоплены в пол; лицо или макушка обрезаны рамкой; персонаж почти целиком закрыт предметом; поза сломана (вывернутая рука или нога); кадр очень тёмный, пересвеченный или с мусором (чёрные или розовые пятна, пропавшие текстуры). Прыжок, бег, крупный план по пояс, преувеличенная мимика и значки эмоций дефектами не считаются.
${extra ? `\nОсобое внимание: ${extra}\n` : ''}
Отвечай строго одним объектом JSON без пояснений, по записи на каждый кадр:
{"frames":[{"n":1,"characters":[{"look":"...","pose":"...","face":"...","size":"..."}],"effects":"...","place":"...","defects":""}]}
Пиши по-русски.`;
}

function probeDuration(file) {
  try { return Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file], { windowsHide: true }).toString().trim()) || 0; } catch { return 0; }
}

/** план сцены для ролика: явный файл или plan.json рядом с роликом, если длительность совпадает */
export function loadPlan(video, explicit) {
  const file = explicit || path.join(path.dirname(video), 'plan.json');
  if (!fs.existsSync(file)) { if (explicit) throw new Error(`нет файла плана: ${file}`); return loadFilmPlan(video); }
  let plan;
  try { plan = JSON.parse(fs.readFileSync(file, 'utf8')); } catch (e) { if (explicit) throw new Error(`план не читается: ${e.message}`); return loadFilmPlan(video); }
  if (!Array.isArray(plan?.shots) || !plan.shots.length || plan.shots.some((s) => !(Number(s.dur) > 0))) { if (explicit) throw new Error('в плане нет shots с dur'); return loadFilmPlan(video); }
  let t = 0;
  const shots = plan.shots.map((s, i) => { const o = { n: i + 1, start: t, dur: Number(s.dur), raw: s }; t += o.dur; return o; });
  const total = t;
  const dur = probeDuration(video);
  const fits = dur > 0 && Math.abs(dur - total) <= 1.0;
  if (!fits && !explicit) return loadFilmPlan(video);   // ролик не этой версии плана: может быть, это кусок фильма
  return { file, shots, total, cast: plan.cast || {}, lines: Array.isArray(plan.lines) ? plan.lines : [], fits, videoDur: dur };
}

/** черновик фильма (папка pieces-draft, film-draft.mp4) или чистовой */
const isDraft = (video) => /draft/i.test(path.basename(path.dirname(path.resolve(video)))) || /draft/i.test(path.basename(video));

/**
 * План фильма для ролика: film.json рядом с роликом или на один-два уровня выше. Черновик рисуется по копии
 * film-draft.json, чистовой по film-final.json (одобренные байты): берём ту, по которой рисовали, если она есть.
 */
export function findFilmPlan(video) {
  let dir = path.dirname(path.resolve(video));
  for (let i = 0; i < 3; i++) {
    if (fs.existsSync(path.join(dir, 'film.json'))) {
      const own = path.join(dir, isDraft(video) ? 'film-draft.json' : 'film-final.json');
      return fs.existsSync(own) ? own : path.join(dir, 'film.json');
    }
    dir = path.dirname(dir);
  }
  return null;
}

/**
 * План для куска фильма. Движок рендерит фильм кусками (render/pieces/piece-NN.mp4), каждый кусок это подряд идущие
 * планы общего film.json. Диапазон планов берётся: 1) из журнала рендера фильма (render-film*.log: «кусок K/N планы A-B»);
 * 2) как начало фильма нужной длины (предпросмотр); 3) как единственный отрезок подходящей длины.
 */
export function loadFilmPlan(video) {
  const file = findFilmPlan(video);
  if (!file) return null;
  let film; try { film = JSON.parse(fs.readFileSync(file, 'utf8')); } catch { return null; }
  if (!Array.isArray(film?.shots) || !film.shots.length) return null;
  const durs = film.shots.map((s) => Number(s.dur) || 0);
  const cum = [0]; for (const d of durs) cum.push(cum[cum.length - 1] + d);
  const dur = probeDuration(video);
  if (!(dur > 0)) return null;
  const near = (i, j, tol) => Math.abs((cum[j] - cum[i]) - dur) <= tol;   // планы i..j-1 (с нуля)
  let range = null;
  const m = /^(.*?)(\d+)$/.exec(path.basename(video, path.extname(video)));
  if (m && Number(m[2]) > 0) {
    // начало куска = сумма длин предыдущих кусков той же папки (piece-01 ... piece-(k-1)): не зависит от журналов.
    // 25.11.2026: новые запуски render-film пишут журнал в studio/data/logs, старый render-draft.log остался от прежнего
    // плана, и кусок 5 сверялся с планами начала фильма (13 ложных «ошибок»)
    const k = Number(m[2]), dir = path.dirname(path.resolve(video)), ext = path.extname(video);
    let off = 0, ok = true;
    for (let p = 1; p < k && ok; p++) {
      const prev = path.join(dir, `${m[1]}${String(p).padStart(m[2].length, '0')}${ext}`);
      const d = fs.existsSync(prev) ? probeDuration(prev) : 0;
      if (d > 0) off += d; else ok = false;
    }
    if (ok) {
      let i0 = -1; for (let i = 0; i < cum.length; i++) if (Math.abs(cum[i] - off) <= 0.5) { i0 = i; break; }
      if (i0 >= 0) for (let j = i0 + 1; j <= durs.length; j++) if (near(i0, j, 0.5)) { range = [i0, j]; break; }
    }
  }
  if (m && !range) {
    // журнал рендера фильма рядом с film.json: строки «кусок 3/12 планы 110-172» называют диапазон точно
    // (поле shots в журнале самого куска считает иначе и для диапазона не годится)
    const k = Number(m[2]);
    // журнал своего рендера первым: render-draft.log у черновика, render-film*.log у чистового
    const logs = fs.readdirSync(path.dirname(file)).filter((f) => /^render.*\.log$/i.test(f));
    const own = (f) => (isDraft(video) ? /draft/i.test(f) : !/draft/i.test(f));
    for (const name of [...logs.filter(own), ...logs.filter((f) => !own(f))]) {
      let text = ''; try { text = fs.readFileSync(path.join(path.dirname(file), name), 'utf8'); } catch { continue; }
      for (const hit of text.matchAll(/кусок\s+(\d+)\s*(?:\/|из)\s*\d+[^\n]*?планы\s+(\d+)\s*-\s*(\d+)/g)) {
        const [a0, b0] = [Number(hit[2]) - 1, Number(hit[3])];
        if (Number(hit[1]) === k && a0 >= 0 && b0 <= durs.length && near(a0, b0, 0.5)) range = [a0, b0];
      }
      if (range) break;
    }
  }
  if (!range) for (let j = 1; j <= durs.length; j++) if (near(0, j, 0.4)) { range = [0, j]; break; }
  if (!range) {
    // единственный отрезок подряд идущих планов с длиной ролика (с точностью до кадра)
    const found = [];
    for (let i = 0, j = 0; i < durs.length && found.length < 2; i++) { if (j < i) j = i; while (j < durs.length && cum[j] - cum[i] < dur - 0.06) j++; if (j > i && near(i, j, 0.06)) found.push([i, j]); }
    if (found.length === 1) range = found[0];
  }
  if (!range) return null;
  const [i0, i1] = range; const t0 = cum[i0];
  const shots = []; let t = 0;
  for (let i = i0; i < i1; i++) { shots.push({ n: i + 1, start: t, dur: durs[i], raw: film.shots[i] }); t += durs[i]; }
  const lines = (Array.isArray(film.lines) ? film.lines : []).filter((l) => Number(l.t) >= t0 - 0.05 && Number(l.t) < cum[i1]).map((l) => ({ ...l, t: Number(l.t) - t0 }));
  const scenes = (Array.isArray(film._scenes) ? film._scenes : []).map((s) => ({ id: s.id, shot0: s.shot0, shot1: s.shot1 }));
  return { file, shots, total: t, cast: film.cast || {}, lines, fits: true, videoDur: dur, film: true, offset: t0, scenes, range: [i0 + 1, i1] };
}

/** что по плану должно быть в кадре на времени rel от начала плана shot: текст для отчёта и данные для сверки */
export function intentFor(plan, shot, rel) {
  const s = shot.raw;
  const actors = Object.entries(s.actors || {}).map(([id, act]) => {
    let pose = act.pose, face = act.face, moving = '';
    for (const step of Array.isArray(act.act) ? act.act : []) {
      const st = Number(step.t) || 0;
      if (st > rel + 1e-6) continue;
      if (step.pose) pose = step.pose;
      if (step.face) face = step.face;
      if (step.walk && rel < st + (Number(step.dur) || 0)) moving = step.gait || 'walk';
    }
    return { id, pose: pose || '', face: face || '', moving };
  });
  const target = s.cam?.on && actors.some((x) => x.id === s.cam.on) ? s.cam.on : (actors.length === 1 ? actors[0].id : null);
  const parts = [actors.length ? `в кадре по плану: ${actors.map((x) => `${x.id}: ${x.moving ? `в движении (${x.moving})` : `поза ${x.pose || '?'}`}, лицо ${x.face || '?'}`).join('; ')}` : 'персонажей по плану нет'];
  if (s.establish) parts.push('общий план места');
  const fx = (Array.isArray(s.fx) ? s.fx : []).filter((f) => (Number(f.t) || 0) <= rel + 0.3).map((f) => `${f.type}${f.on ? ' у ' + f.on : ''}`);
  if (fx.length) parts.push(`эффекты: ${fx.join(', ')}`);
  if (s.cam?.on) parts.push(`камера на ${s.cam.on}`);
  const t = shot.start + rel;
  const said = plan.lines.filter((l) => t >= Number(l.t) - 0.05 && t <= Number(l.t) + (Number(l.dur) || 2)).map((l) => `${l.who}: «${l.text}»`);
  if (said.length) parts.push(`реплика: ${said.join(' ')}`);
  return { text: parts.join('. '), want: { actors, target, establish: !!s.establish } };
}

function grab(video, t, out, height) {
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', Math.max(0, t).toFixed(3), '-i', video, '-frames:v', '1', '-vf', `scale=-2:${height}`, '-q:v', '3', out], { windowsHide: true });
  return fs.existsSync(out);
}

/** кадры ролика для проверки: по плану (кадр из каждого плана) или равномерно. limit: сколько кадров всего, 0 = все планы */
export function pickFrames(video, plan, limit, height = 480) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'maizen-critic-'));
  const frames = [];
  if (plan) {
    let shots = plan.shots;
    if (limit > 0 && limit < shots.length) shots = Array.from({ length: limit }, (_, i) => shots[Math.min(shots.length - 1, Math.floor((i + 0.5) * shots.length / limit))]);
    for (const sh of shots) {
      const rel = Math.max(0, Math.min(sh.dur * 0.6, sh.dur - 0.1));
      const file = path.join(dir, `p${String(sh.n).padStart(3, '0')}.jpg`);
      const it = intentFor(plan, sh, rel);
      const sc = plan.scenes?.find((s) => sh.n >= s.shot0 && sh.n <= s.shot1);   // у куска фильма: из какой сцены этот план
      if (grab(video, sh.start + rel, file, height)) frames.push({ file, t: sh.start + rel, shot: sh.n, scene: sc?.id, label: `план ${sh.n}${sc ? ` (сцена ${sc.id})` : ''}`, intent: it.text, want: it.want });
    }
  } else {
    const dur = probeDuration(video);
    const n = limit > 0 ? limit : 8;
    for (let i = 0; i < n; i++) {
      const t = dur > 0 ? (i + 0.5) * dur / n : i;
      const file = path.join(dir, `f${String(i + 1).padStart(3, '0')}.jpg`);
      if (grab(video, t, file, height)) frames.push({ file, t, label: `${t.toFixed(1)} с` });
    }
  }
  return { dir, frames };
}

export function describePrompt(frames) {
  return `Картинок ${frames.length}, они идут по порядку: кадр 1, кадр 2 и так далее. Опиши каждый кадр отдельно. Верни JSON с записью на каждый кадр.`;
}

/** ответ модели -> описание на каждый кадр; null, если не JSON */
export function parseDescriptions(text, frames) {
  const m = /\{[\s\S]*\}/.exec(text || '');
  let list = null;
  try { const j = JSON.parse(m ? m[0] : text); list = Array.isArray(j?.frames) ? j.frames : null; } catch { return null; }
  if (!list) return null;
  return frames.map((f, i) => {
    const r = list.find((x) => Number(x.n) === i + 1) || (list.length === frames.length ? list[i] : null);
    if (!r || !Array.isArray(r.characters)) return { defects: '', chars: [], effects: '', place: '', missing: true, see: 'модель не описала этот кадр' };
    const chars = (Array.isArray(r.characters) ? r.characters : []).map((c) => ({ look: String(c.look || '').trim(), pose: String(c.pose || ''), face: String(c.face || ''), size: String(c.size || '') }));
    const defects = String(r.defects || '').trim();
    const d = { defects, chars, effects: String(r.effects || '').trim(), place: String(r.place || '').trim() };
    return { ...d, see: seeText(d) };
  });
}

/** что увидела модель, одной строкой; names: подписи «похож на ID» по порядку персонажей (их даёт сверка с планом) */
function seeText(d, names = []) {
  const one = (c, i) => `${names[i] ? `${names[i]} ` : ''}(${[c.look, c.pose, c.face ? `лицо: ${c.face}` : '', c.size].filter(Boolean).join('; ')})`;
  return [d.chars.length ? d.chars.map(one).join(' и ') : 'персонажей не видно', d.effects ? `эффекты: ${d.effects}` : '', d.place ? `место: ${d.place}` : '', d.defects ? `ДЕФЕКТ: ${d.defects}` : ''].filter(Boolean).join('. ');
}

// ------------------------------------------------------------------ кто в кадре: описание модели против внешности ролей
const COLORS = [
  ['красн', /^(красн|бордов|ал(ый|ая|ое|ые|ого|ой|ую)$)/], ['бел', /^бел[аоыу]/], ['зелен', /^зелен/], ['черн', /^черн/],
  ['коричн', /^(коричн|каштан|бур(ый|ая|ое|ые|ого|ой|ую)$)/], ['син', /^(син[еияюь]|голуб)/], ['розов', /^розов/], ['желт', /^желт/], ['золот', /^золот/],
  ['сер', /^сер(ый|ая|ое|ые|ого|ой|ую|ым|ыми|ых|о)$/], ['фиолет', /^(фиолет|пурпур|сирен)/], ['оранж', /^(оранж|рыж)/],
];
const colorOf = (w) => { for (const [name, re] of COLORS) if (re.test(w)) return name; return null; };
const STOP = /^(мальчик|девочк|персонаж|кубическ|minecraft|майнкрафт|одежд|цвет|весь|вся|все|часто|вокруг|когда|видн|тот|так|обычн|темн|светл|ярк|для|без|при|или|его|она|они|это|как|где|под|над|поверх|глаз|волос)/;
const ENDING = /(ыми|ими|ого|его|ому|ему|ами|ями|ая|яя|ое|ее|ые|ие|ый|ий|ой|ую|юю|ым|им|ых|их|ах|ях|ов|ев|ом|ем|ам|ям|а|я|о|е|ы|и|у|ю|ь|й)$/;

/**
 * Приметы из текста внешности: цвета (в одном написании), цвет глаз и волос отдельной приметой («зелёные глаза» жителя
 * не должны совпасть с зелёным Майки), остальные слова без окончаний.
 */
export function tokens(text) {
  const out = new Set();
  for (const seg of String(text || '').toLowerCase().replace(/ё/g, 'е').split(/[,;.:()«»"]+|\s+и\s+/)) {
    const words = seg.split(/[^a-zа-я0-9]+/).filter(Boolean);
    const part = words.some((w) => /^глаз/.test(w)) ? 'глаза:' : words.some((w) => /^волос/.test(w)) ? 'волосы:' : '';
    for (const w of words) {
      const c = colorOf(w);
      if (c) { out.add(part + c); continue; }
      if (w.length < 3 || /^\d+$/.test(w) || STOP.test(w)) continue;
      let s = w.replace(ENDING, ''); if (s.length < 3) s = w;
      out.add(s.slice(0, 6));
    }
  }
  return out;
}

/** сверка описаний с ролями состава плана. Вес приметы тем больше, чем у меньшего числа ролей состава она есть */
function matcher(plan, cast) {
  const ids = Object.keys(plan.cast || {});
  const roleOf = (id) => plan.cast?.[id]?.role;
  const roleTok = new Map();
  for (const id of ids) { const r = roleOf(id); if (r && !roleTok.has(r)) roleTok.set(r, tokens(cast.looks[r])); }
  const described = [...roleTok.values()].filter((t) => t.size);
  const df = new Map();
  for (const t of described) for (const w of t) df.set(w, (df.get(w) || 0) + 1);
  const weight = (w) => 1 + Math.log(described.length / (df.get(w) || 1));
  /** роли состава по убыванию сходства с описанием: [{ id, score, hits }] */
  const rank = (look) => {
    const mine = tokens(look);
    return ids.map((id) => { const t = roleTok.get(roleOf(id)); let score = 0, hits = 0; if (t) for (const w of mine) if (t.has(w)) { score += weight(w); hits++; } return { id, score, hits }; }).sort((x, y) => y.score - x.score);
  };
  const known = (id) => (roleTok.get(roleOf(id))?.size || 0) > 0;   // внешность роли описана в critic-cast.json
  const sameRole = (a, b) => !!roleOf(a) && roleOf(a) === roleOf(b);
  const sameHero = (a, b) => { const ra = roleOf(a), rb = roleOf(b); return !!ra && !!rb && ra !== rb && cast.same.some((g) => g.includes(ra) && g.includes(rb)); };
  return { ids, rank, known, sameRole, sameHero };
}

/** роли состава плана, внешность которых не описана: по ним критик персонажа не проверяет */
export function missingLooks(plan) {
  const { looks } = loadCast();
  return [...new Set(Object.values(plan?.cast || {}).map((c) => c.role).filter((r) => r && !String(looks[r] || '').trim()))];
}

// ------------------------------------------------------------------ сверка правилами
const PLAN_POS = /joy|happy|smile|laugh|smug|love|proud|excite|cheer|grin|giggle/i;
const PLAN_NEG = /cry|sad|fear|scare|worr|panic|terror|upset|pain|sob|despair/i;
const SEEN_POS = /улыб|смех|сме[её]т|радост|ухмыл|усмеш|довол|весел/i;
const SEEN_NEG = /плач|слез|слёз|страх|испуг|трево|груст|паник|ужас/i;
const PLAN_LIE = /sleep|asleep|lie_|lying|_lie|laying|knocked|faint|fall_back|fall_down/i;
const SEEN_LIE = /леж|спит/i;
const SEEN_UP = /сто[ия]|ид[её]т|беж|прыг/i;
const FIT = 0.75;      // персонаж «подходит» роли, если её сходство не ниже этой доли от лучшего сходства
const CLEAR = 0.5;     // роль явно не та: её сходство не выше этой доли от лучшего

/** описания модели + задуманное по плану -> вердикты. Плана нет: только дефекты, записанные моделью */
export function judge(frames, descs, plan) {
  const cast = loadCast();
  const M = plan ? matcher(plan, cast) : null;
  return frames.map((f, i) => {
    const d = descs[i] || { see: '', defects: '', chars: [], effects: '', place: '' };
    const issues = [];   // { level: 'problem' | 'unsure', issue, fix }
    const want = f.want;
    let see = d.see;
    if (want && plan) {
      const planned = want.actors.map((x) => x.id);
      const chars = d.chars.map((c) => {
        const rank = M.rank(c.look); const best = rank[0] || { id: null, score: 0, hits: 0 };
        const scoreOf = (id) => rank.find((x) => x.id === id)?.score || 0;
        const hitsOf = (id) => rank.find((x) => x.id === id)?.hits || 0;
        // подходит роли: внешность роли не описана (проверить нечем) или сходство близко к лучшему
        const fits = (id) => !M.known(id) || (scoreOf(id) > 0 && scoreOf(id) >= FIT * best.score);
        // подпись: лучшая роль, если она заметно впереди прочих героев; из одинаковых ролей берём ту, что есть в плане кадра
        const rival = rank.find((x) => !M.sameRole(x.id, best.id));
        const sure = best.hits >= 2 && (!rival || rival.score < FIT * best.score);
        const twin = planned.find((p) => M.sameRole(p, best.id)) || best.id;
        return { ...c, rank, best, scoreOf, hitsOf, fits, name: sure ? `похож на ${twin}` : '', like: sure ? twin : null };
      });
      see = seeText(d, chars.map((c) => c.name));
      const lookOf = (c) => c.like ? `${c.like} (${c.look || 'внешность не описана'})` : `персонаж (${c.look || 'внешность не описана'})`;
      const fitting = (id) => chars.filter((c) => c.fits(id)).sort((x, y) => y.scoreOf(id) - x.scoreOf(id))[0] || null;
      let targetLost = false;
      if (!planned.length) {
        if (chars.length && !want.establish) issues.push({ level: 'unsure', issue: `по плану в кадре никого, а видно: ${chars.map(lookOf).join(', ')}`, fix: 'проверь камеру и расстановку' });
      } else if (d.missing) {
        issues.push({ level: 'unsure', issue: 'модель не описала этот кадр', fix: 'посмотри кадр сам' });
      } else if (!chars.length) {
        // модель иногда отдаёт пустой список при персонаже на весь кадр (пляж, 2026-11-24): только сомнение
        issues.push({ level: 'unsure', issue: `по плану в кадре ${planned.join(', ')}, а модель персонажей не увидела`, fix: 'посмотри кадр сам; если персонажа нет, поправь камеру или его место' });
      } else {
        const T = want.target || planned[0];
        // главный персонаж кадра: замечание только когда описания всех персонажей уверенно указывают на других героев
        // описание слабое (мелкая фигура вдали, пара цветов): судить не по чему, молчим
        // и главный явно не похож ни на кого в кадре (меньше половины лучшего сходства): похожие герои (JJ и сестра на пляже) не путаем
        if (M.known(T) && !fitting(T) && chars.every((c) => c.best.hits >= 2 && c.scoreOf(T) <= CLEAR * c.best.score) && chars.some((c) => c.best.hits >= 3)) {
          targetLost = true;
          const costume = chars.find((c) => M.sameHero(c.best.id, T));
          const other = planned.find((p) => p !== T && (fitting(p) || chars.some((c) => M.known(p) && c.scoreOf(p) > CLEAR * c.best.score)));
          if (costume) issues.push({ level: 'unsure', issue: `костюм: по плану ${T}, а по описанию это ${costume.best.id}, тот же герой в другом костюме (${costume.look})`, fix: 'проверь костюм в кадре; если он верный, уточни внешность в studio/critic-cast.json' });
          else if (other) issues.push({ level: 'unsure', issue: `камера по плану на ${T}, но в кадре виден только ${chars.map(lookOf).join(', ')}`, fix: `поверни или сдвинь камеру на ${T}` });
          // ошибка только если каждого персонажа кадра код уверенно узнал как другого героя; не узнал никого: сомнение (piece-03, 2026-11-24)
          // и модель описала не меньше персонажей, чем в плане (иначе нужный мог быть среди пропущенных: общий план с пятью
          // героями она описала одним, план 616), и никто из описанных не мелкий (мелкую фигуру она выдумывает: спящий JJ
          // под одеялом стал «сестрой в чёрной куртке», план 186). Сверено с кадрами черновика 25.11.2026
          // (пропуск одного героя допустим: подмену в кадре на двоих самопроверка по-прежнему ловит как ошибку)
          // и нужный герой по плану не лежит: лежащего под одеялом модель не узнаёт и описывает кого-то стоящего
          // (спящий JJ в пижаме дважды стал «сестрой в чёрной куртке», планы 186 и 209, 25.11.2026)
          else if (!PLAN_LIE.test(want.actors.find((x) => x.id === T)?.pose || '') && planned.length - chars.length <= 1 && chars.every((c) => !/мелк/i.test(c.size || '') && c.like && c.best.hits >= 3 && c.hitsOf(T) <= 1 && c.scoreOf(T) <= CLEAR * c.best.score)) issues.push({ level: 'problem', issue: `по плану в кадре ${T}, а видно: ${chars.map(lookOf).join(', ')}`, fix: `в кадре не тот персонаж: проверь расстановку и камеру плана${f.shot ? ' ' + f.shot : ''}` });
          else issues.push({ level: 'unsure', issue: `по плану в кадре ${T}, критик его не узнал; видно: ${chars.map(lookOf).join(', ')}`, fix: 'проверь кадр; если персонаж верный, уточни его внешность в studio/critic-cast.json' });
        }
        // лишний персонаж: уверенно похож на героя, которого по плану в кадре нет
        const extra = chars.filter((c) => c.best.hits >= 3 && !planned.some((p) => c.scoreOf(p) > CLEAR * c.best.score || M.sameHero(c.best.id, p)));
        if (extra.length && !issues.length) issues.push({ level: 'unsure', issue: `в кадре ${extra.map(lookOf).join(', ')}, по плану его здесь нет`, fix: 'проверь, не попал ли персонаж в кадр случайно' });
        // лицо и поза: только там, где понятно, какой персонаж кадра это какой персонаж плана
        const taken = new Set();
        for (const c of chars) {
          let cand = planned.filter((p) => M.known(p) && c.fits(p));
          // несколько героев плана похожи на описание (JJ и тёмная сестра: красное, чёрное, белое): берём лучшего, только если он заметно впереди
          if (cand.length > 1) { const sc = cand.map((p) => c.scoreOf(p)).sort((x, y) => y - x); cand = sc[1] < FIT * sc[0] ? cand.filter((p) => c.scoreOf(p) === sc[0]) : []; }
          if (cand.length === 1 && planned.some((p) => p !== cand[0] && M.known(p) && !M.sameRole(p, cand[0]) && c.scoreOf(p) > CLEAR * c.scoreOf(cand[0]))) cand = [];
          let id = cand.length === 1 ? cand[0] : null;
          if (!id && chars.length === 1 && planned.length === 1 && !targetLost) id = planned[0];
          if (!id || taken.has(id)) continue;
          taken.add(id);
          const a = want.actors.find((x) => x.id === id);
          if (a.face && c.face && !/не видно/i.test(c.face)) {
            // лицо в этом стиле модель читает ненадёжно в обе стороны: злую улыбку тёмной сестры (красные глаза, клыки) и
            // хитрый прищур JJ она зовёт тревогой (планы 330, 431, 432 черновика, 25.11.2026). Поэтому только сомнение
            if (PLAN_POS.test(a.face) && SEEN_NEG.test(c.face)) issues.push({ level: 'unsure', issue: `лицо ${a.id}: по плану ${a.face}, видно «${c.face}»`, fix: `поставь ${a.id} лицо ${a.face} или проверь, что оно применилось` });
            // открытый рот (испуг, тревога; у Майки рот открыт всегда) модель читает как улыбку: только сомнение (фильм, 2026-11-24)
            else if (PLAN_NEG.test(a.face) && SEEN_POS.test(c.face)) issues.push({ level: 'unsure', issue: `лицо ${a.id}: по плану ${a.face}, видно «${c.face}»`, fix: `поставь ${a.id} лицо ${a.face} или проверь, что оно применилось` });
          }
          if (!a.moving && a.pose && c.pose) {
            // падение (fall_back, fall_down) в кадре середины плана ещё в воздухе: модель видит «прыгает» — только сомнение
            // (JJ срывается с пирса, часть 12 пляжа, план 16, 25.11.2026)
            if (PLAN_LIE.test(a.pose) && SEEN_UP.test(c.pose) && !SEEN_LIE.test(c.pose)) issues.push({ level: /fall/i.test(a.pose) ? 'unsure' : 'problem', issue: `поза ${a.id}: по плану ${a.pose}, видно «${c.pose}»`, fix: `проверь позу ${a.id}: должен лежать` });
            else if (!PLAN_LIE.test(a.pose) && /^леж/i.test(c.pose.trim())) issues.push({ level: 'unsure', issue: `поза ${a.id}: по плану ${a.pose}, видно «${c.pose}»`, fix: `проверь позу ${a.id}: по плану он не лежит` });
          }
        }
      }
    }
    if (d.defects) issues.push({ level: 'unsure', issue: `дефект картинки: ${d.defects}`, fix: 'посмотри кадр сам; если дефект есть, поправь позу, место или камеру' });
    const verdict = issues.some((x) => x.level === 'problem') ? 'problem' : issues.length ? 'unsure' : 'ok';
    return { frame: f, verdict, see, issue: issues.map((x) => x.issue).join('; '), fix: [...new Set(issues.map((x) => x.fix))].join('; ') };
  });
}

/** отчёт для человека и агента */
export function formatReport(title, verdicts, raw = [], { verbose = false } = {}) {
  const where = (v) => `${v.frame.label || 'кадр'}${v.frame.shot && v.frame.t != null ? ` (${v.frame.t.toFixed(1)} с)` : ''}`;
  const line = (v) => `- ${where(v)}: ${v.issue || 'без описания'}${v.fix ? `\n    что сделать: ${v.fix}` : ''}${v.see ? `\n    видно: ${v.see}` : ''}${v.frame.intent ? `\n    по плану: ${v.frame.intent}` : ''}`;
  const bad = verdicts.filter((v) => v.verdict === 'problem'), maybe = verdicts.filter((v) => v.verdict === 'unsure'), ok = verdicts.filter((v) => v.verdict === 'ok');
  const out = [`== ${title}`, `проблем: ${bad.length}, сомнений: ${maybe.length}, без замечаний: ${ok.length}`];
  if (bad.length) out.push('ПРОБЛЕМЫ', ...bad.map(line));
  if (maybe.length) out.push('СОМНЕНИЯ (проверь кадр сам)', ...maybe.map(line));
  if (ok.length && verbose) out.push('БЕЗ ЗАМЕЧАНИЙ (что увидела модель)', ...ok.map((v) => `- ${where(v)}: ${v.see || '?'}`));
  else if (ok.length) out.push(`Без замечаний: ${ok.map((v) => v.frame.label || '?').join(', ')}`);
  if (raw.length) out.push('Ответ модели не разобран как JSON, вот он как есть:', ...raw);
  return { text: out.join('\n'), summary: `проблем ${bad.length}, сомнений ${maybe.length}, без замечаний ${ok.length}` };
}

/**
 * Самопроверка критика: половине кадров подставляется чужой план (другой состав персонажей), критик должен это заметить.
 * Возвращает кадры с полем expect: 'flag' (план подменён, ждём problem или unsure) или 'ok'.
 */
export function makeSelfTest(plan, frames) {
  const cast = (n) => Object.keys(plan.shots[n - 1]?.raw?.actors || {}).sort().join('+');
  return frames.map((f, i) => {
    if (i % 2 === 0 || !f.shot) return { ...f, expect: 'ok' };
    const donors = frames.filter((d) => d.shot && cast(d.shot) !== cast(f.shot));
    if (!donors.length) return { ...f, expect: 'ok' };
    const donor = donors.sort((x, y) => Math.abs(y.shot - f.shot) - Math.abs(x.shot - f.shot))[0];
    return { ...f, intent: donor.intent, want: donor.want, expect: 'flag', donor: donor.shot };
  });
}

export function selfTestReport(verdicts) {
  const rows = verdicts.map((v) => {
    const flagged = v.verdict !== 'ok';
    const good = v.frame.expect === 'flag' ? flagged : !flagged;
    return `${good ? 'верно ' : 'ОШИБКА'} | ${v.frame.label}${v.frame.donor ? ` (подставлен план ${v.frame.donor})` : ''} | ждали: ${v.frame.expect === 'flag' ? 'замечание' : 'ok'} | ответ: ${v.verdict}${v.issue ? ` (${v.issue})` : ''}\n         видно: ${v.see}\n         по плану: ${v.frame.intent}`;
  });
  const bad = verdicts.filter((v) => v.frame.expect === 'flag'), clean = verdicts.filter((v) => v.frame.expect === 'ok');
  const caught = bad.filter((v) => v.verdict !== 'ok').length, falseAlarm = clean.filter((v) => v.verdict !== 'ok').length;
  return [...rows, `ИТОГ: подмену плана заметил в ${caught} из ${bad.length}; ложных замечаний на честных кадрах ${falseAlarm} из ${clean.length}`].join('\n');
}
