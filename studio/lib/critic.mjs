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

/** запрос к модели: что видно. plan нужен только ради списка персонажей сцены (их ID и внешность) */
export function describeSystem(plan, extra) {
  const { looks } = loadCast();
  const cast = plan ? Object.entries(plan.cast || {}).map(([id, c]) => `- ${id}: ${looks[c.role] || `роль ${c.role}, внешность не описана`}`) : Object.entries(looks).map(([role, look]) => `- ${role}: ${look}`);
  return `Ты описываешь кадры 3D-мультфильма в стиле Minecraft: кубические персонажи, плоские нарисованные лица. Описывай только то, что видно на каждой картинке, ничего не додумывай и не переноси детали с одного кадра на другой.

Персонажи и как их узнать:
${cast.join('\n') || '- список не задан'}
В поле who пиши ID самого похожего персонажа из списка. "unknown" только если персонаж явно не из списка.

Для каждого кадра верни:
- characters: все персонажи в кадре, главный (самый крупный) первым. У каждого:
  who: ID из списка или "unknown";
  look: цвета и одежда, которые видно, 3-6 слов;
  pose: одно из "стоит", "сидит", "лежит", "идёт", "бежит", "прыгает", и через запятую что делают руки;
  face: одно из "улыбка", "смех", "плач", "страх", "тревога", "злость", "удивление", "спокойное", "спит", "не видно";
  size: "крупно", "средне" или "мелко".
- effects: значки и эффекты рядом с персонажами (восклицательный знак, капля пота, слёзы, Zzz, блёстки, облачко с картинкой) или "".
- place: где это, 2-4 слова.
- defects: только явные дефекты картинки или "": часть тела проходит сквозь тело, мебель или стену; персонаж стоит, а ступни заметно выше пола или утоплены в пол; лицо или макушка обрезаны рамкой; персонаж почти целиком закрыт предметом; поза сломана (вывернутая рука или нога); кадр очень тёмный, пересвеченный или с мусором (чёрные или розовые пятна, пропавшие текстуры). Прыжок, бег, крупный план по пояс, преувеличенная мимика и значки эмоций дефектами не считаются.
${extra ? `\nОсобое внимание: ${extra}\n` : ''}
Отвечай строго одним объектом JSON без пояснений, по записи на каждый кадр:
{"frames":[{"n":1,"characters":[{"who":"...","look":"...","pose":"...","face":"...","size":"..."}],"effects":"...","place":"...","defects":""}]}
Пиши по-русски.`;
}

function probeDuration(file) {
  try { return Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]).toString().trim()) || 0; } catch { return 0; }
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

/** film.json (общий план фильма) рядом с роликом или на один-два уровня выше */
export function findFilmPlan(video) {
  let dir = path.dirname(path.resolve(video));
  for (let i = 0; i < 3; i++) { const f = path.join(dir, 'film.json'); if (fs.existsSync(f)) return f; dir = path.dirname(dir); }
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
  if (m) {
    // журнал рендера фильма рядом с film.json: строки «кусок 3/12 планы 110-172» называют диапазон точно
    // (поле shots в журнале самого куска считает иначе и для диапазона не годится)
    const k = Number(m[2]);
    for (const name of fs.readdirSync(path.dirname(file)).filter((f) => /^render.*\.log$/i.test(f))) {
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
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', Math.max(0, t).toFixed(3), '-i', video, '-frames:v', '1', '-vf', `scale=-2:${height}`, '-q:v', '3', out]);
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
    const r = list.find((x) => Number(x.n) === i + 1) || list[i] || {};
    const chars = (Array.isArray(r.characters) ? r.characters : []).map((c) => ({ who: String(c.who || 'unknown').trim(), look: String(c.look || ''), pose: String(c.pose || ''), face: String(c.face || ''), size: String(c.size || '') }));
    const defects = String(r.defects || '').trim();
    const see = [chars.length ? chars.map((c) => `${c.who} (${[c.look, c.pose, c.face ? `лицо: ${c.face}` : '', c.size].filter(Boolean).join('; ')})`).join(' и ') : 'персонажей не видно', r.effects ? `эффекты: ${r.effects}` : '', r.place ? `место: ${r.place}` : '', defects ? `ДЕФЕКТ: ${defects}` : ''].filter(Boolean).join('. ');
    return { see, defects, chars };
  });
}

// ------------------------------------------------------------------ сверка правилами
const PLAN_POS = /joy|happy|smile|laugh|smug|love|proud|excite|cheer|grin|giggle/i;
const PLAN_NEG = /cry|sad|fear|scare|worr|panic|terror|upset|pain|sob|despair/i;
const SEEN_POS = /улыб|смех|сме[её]т|радост|ухмыл|усмеш|довол|весел/i;
const SEEN_NEG = /плач|слез|слёз|страх|испуг|трево|груст|паник|ужас/i;
const PLAN_LIE = /sleep|asleep|lie_|lying|_lie|laying|knocked|faint/i;
const SEEN_LIE = /леж|спит/i;
const SEEN_UP = /сто[ия]|ид[её]т|беж|прыг/i;

/** корни слов из описания внешности: по ним узнаём персонажа, которого модель записала как unknown */
function stems(text) {
  return new Set(String(text || '').toLowerCase().replace(/ё/g, 'е').split(/[^a-zа-я0-9]+/).filter((w) => w.length >= 5).map((w) => w.slice(0, 5)));
}
/** unknown -> ID из состава сцены, если одежда из описания однозначно совпала с одной ролью (не меньше двух общих слов) */
function resolveUnknown(chars, plan, cast) {
  const ids = Object.keys(plan.cast || {});
  return chars.map((c) => {
    if (ids.includes(c.who)) return c;
    const mine = stems(c.look);
    const scored = ids.map((id) => { const s = stems(cast.looks[plan.cast[id]?.role]); let n = 0; for (const w of mine) if (s.has(w)) n++; return { id, n }; }).sort((x, y) => y.n - x.n);
    if (scored[0] && scored[0].n >= 2 && (!scored[1] || scored[1].n < scored[0].n)) return { ...c, who: scored[0].id, guessed: true };
    return c;
  });
}

function sameHero(plan, cast, a, b) {
  const ra = plan.cast?.[a]?.role, rb = plan.cast?.[b]?.role;
  return !!ra && !!rb && cast.same.some((g) => g.includes(ra) && g.includes(rb));
}

/** описания модели + задуманное по плану -> вердикты. Плана нет: только дефекты, записанные моделью */
export function judge(frames, descs, plan) {
  const cast = loadCast();
  const ids = plan ? Object.keys(plan.cast || {}) : [];
  return frames.map((f, i) => {
    const d0 = descs[i] || { see: '', defects: '', chars: [] };
    const d = plan ? { ...d0, chars: resolveUnknown(d0.chars, plan, cast) } : d0;
    const issues = [];   // { level: 'problem' | 'unsure', issue, fix }
    const want = f.want;
    if (want && plan) {
      const seen = d.chars.map((c) => c.who);
      const known = seen.filter((w) => ids.includes(w));
      const hasUnknown = seen.some((w) => !ids.includes(w));
      const planned = want.actors.map((x) => x.id);
      const find = (id) => d.chars.find((c) => c.who === id) || d.chars.find((c) => ids.includes(c.who) && sameHero(plan, cast, c.who, id));
      if (!planned.length) {
        if (known.length && !want.establish) issues.push({ level: 'unsure', issue: `по плану в кадре никого, а видно: ${known.join(', ')}`, fix: 'проверь камеру и расстановку' });
      } else if (!d.chars.length) {
        issues.push({ level: want.establish ? 'unsure' : 'problem', issue: `по плану в кадре ${planned.join(', ')}, а персонажей не видно`, fix: 'поправь камеру или место персонажа: он вне кадра или закрыт' });
      } else {
        const must = want.target ? [want.target] : planned.slice(0, 1);
        for (const id of must) {
          const c = find(id);
          if (c && c.who !== id) issues.push({ level: 'unsure', issue: `костюм: по плану ${id}, критик узнал ${c.who} (тот же герой в другом костюме)`, fix: 'проверь костюм в кадре; если он верный, уточни внешность в studio/critic-cast.json' });
          else if (!c && planned.some((p) => seen.includes(p))) issues.push({ level: 'unsure', issue: `камера по плану на ${id}, но в кадре виден только ${known.join(', ')}`, fix: `поверни или сдвинь камеру на ${id}` });
          else if (!c && hasUnknown && !known.length) issues.push({ level: 'unsure', issue: `по плану в кадре ${id}, критик не узнал персонажа (${d.chars[0].look || 'внешность не описана'})`, fix: 'проверь кадр; если персонаж верный, уточни его внешность в studio/critic-cast.json' });
          else if (!c) issues.push({ level: 'problem', issue: `по плану в кадре ${id}, а видно: ${seen.join(', ')}`, fix: `в кадре не тот персонаж: проверь расстановку и камеру плана${f.shot ? ' ' + f.shot : ''}` });
        }
        const extra = known.filter((w) => !planned.includes(w) && !planned.some((p) => sameHero(plan, cast, w, p)));
        if (extra.length && !issues.length) issues.push({ level: 'unsure', issue: `в кадре ${extra.join(', ')}, по плану его здесь нет`, fix: 'проверь, не попал ли персонаж в кадр случайно' });
        // лицо и поза: только у тех, кого и план, и критик видят в кадре
        for (const a of want.actors) {
          const c = find(a.id);
          if (!c) continue;
          if (a.face && c.face && !/не видно/i.test(c.face)) {
            if (PLAN_POS.test(a.face) && SEEN_NEG.test(c.face)) issues.push({ level: 'problem', issue: `лицо ${a.id}: по плану ${a.face}, видно «${c.face}»`, fix: `поставь ${a.id} лицо ${a.face} или проверь, что оно применилось` });
            else if (PLAN_NEG.test(a.face) && SEEN_POS.test(c.face)) issues.push({ level: 'problem', issue: `лицо ${a.id}: по плану ${a.face}, видно «${c.face}»`, fix: `поставь ${a.id} лицо ${a.face} или проверь, что оно применилось` });
          }
          if (!a.moving && a.pose && c.pose) {
            if (PLAN_LIE.test(a.pose) && SEEN_UP.test(c.pose) && !SEEN_LIE.test(c.pose)) issues.push({ level: 'problem', issue: `поза ${a.id}: по плану ${a.pose}, видно «${c.pose}»`, fix: `проверь позу ${a.id}: должен лежать` });
            else if (!PLAN_LIE.test(a.pose) && /^леж/i.test(c.pose.trim())) issues.push({ level: 'unsure', issue: `поза ${a.id}: по плану ${a.pose}, видно «${c.pose}»`, fix: `проверь позу ${a.id}: по плану он не лежит` });
          }
        }
      }
    }
    if (d.defects) issues.push({ level: 'unsure', issue: `дефект картинки: ${d.defects}`, fix: 'посмотри кадр сам; если дефект есть, поправь позу, место или камеру' });
    const verdict = issues.some((x) => x.level === 'problem') ? 'problem' : issues.length ? 'unsure' : 'ok';
    return { frame: f, verdict, see: d.see, issue: issues.map((x) => x.issue).join('; '), fix: [...new Set(issues.map((x) => x.fix))].join('; ') };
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
