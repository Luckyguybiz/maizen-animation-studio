// Критик кадров для ai.mjs look: какие кадры брать из ролика, что по плану должно быть в каждом, как просить модель
// и как печатать ответ. План сцены (series/scenes/<scene>/plan.json) даёт задуманное: кто в кадре, поза, лицо, эффекты,
// камера, реплика. Модель сравнивает задуманное с тем, что видно, и не ругает то, что сделано нарочно.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { execFileSync } from 'node:child_process';

export const BATCH = 8;   // кадров в одном запросе к модели

export const CRITIC_SYSTEM = `Ты проверяешь кадры 3D-мультфильма в стиле Minecraft: кубические персонажи, плоские нарисованные лица. К каждому кадру может быть дано, что задумано по плану сцены (кто в кадре, поза, лицо, эффекты, камера, реплика). Для каждого кадра сначала коротко опиши, что реально видно, потом реши, есть ли ошибка.

Это НЕ ошибки, о них не пиши:
- прыжок, бег, падение, удар: персонаж в движении может быть в воздухе;
- значки эмоций рядом с персонажем: восклицательный знак, капля пота, слёзы, Zzz, блёстки, сердечки, облачко с картинкой;
- крупный и средний план: персонаж обрезан рамкой по пояс, по грудь или по колени;
- взгляд в камеру или в сторону, когда собеседника нет в кадре;
- преувеличенная мультяшная мимика и позы;
- то, что прямо названо в плане этого кадра.

Ошибки, их ищи:
- персонажа из плана нет в кадре, он закрыт стеной или предметом, виден только краешек;
- часть тела проходит сквозь тело, мебель, стену, дверь, другого персонажа;
- персонаж стоит или сидит (не прыгает и не бежит), а ступни заметно выше пола или утоплены в пол; сидит или лежит мимо мебели;
- лицо или макушка главного персонажа обрезаны рамкой, персонаж очень мелкий или прижат к самому краю, в кадре в основном пустая стена или пол;
- лицо не то, что в плане: в плане страх или плач, а на кадре улыбка, и наоборот;
- поза сломана: рука или нога вывернута, тело сложено неестественно, голова повёрнута назад;
- кадр слишком тёмный, пересвеченный, размытый или в нём мусор: чёрные или розовые пятна, пропавшие текстуры, дыры в мире.

Отвечай строго одним объектом JSON без пояснений вокруг:
{"frames":[{"n":1,"see":"что видно, одна фраза","verdict":"ok","issue":"","fix":""}]}
verdict: "problem" только когда ошибка видна уверенно; "unsure" когда похоже на ошибку, но ты не уверен; иначе "ok" и пустые issue и fix. В issue назови, что именно и где в кадре. В fix: что изменить (поза, место, камера, лицо). Не придумывай ошибку, чтобы что-то написать: хороший кадр это "ok". Пиши по-русски.`;

function probeDuration(file) {
  try { return Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file]).toString().trim()) || 0; } catch { return 0; }
}

/** план сцены для ролика: явный файл или plan.json рядом с роликом, если длительность совпадает */
export function loadPlan(video, explicit) {
  const file = explicit || path.join(path.dirname(video), 'plan.json');
  if (!fs.existsSync(file)) { if (explicit) throw new Error(`нет файла плана: ${file}`); return null; }
  let plan;
  try { plan = JSON.parse(fs.readFileSync(file, 'utf8')); } catch (e) { if (explicit) throw new Error(`план не читается: ${e.message}`); return null; }
  if (!Array.isArray(plan?.shots) || !plan.shots.length || plan.shots.some((s) => !(Number(s.dur) > 0))) { if (explicit) throw new Error('в плане нет shots с dur'); return null; }
  let t = 0;
  const shots = plan.shots.map((s, i) => { const o = { n: i + 1, start: t, dur: Number(s.dur), raw: s }; t += o.dur; return o; });
  const total = t;
  const dur = probeDuration(video);
  const fits = dur > 0 && Math.abs(dur - total) <= 1.0;
  if (!fits && !explicit) return null;   // ролик не этой версии плана (или склейка эпизода): план не подставляем
  return { file, shots, total, cast: plan.cast || {}, lines: Array.isArray(plan.lines) ? plan.lines : [], fits, videoDur: dur };
}

/** что по плану должно быть в кадре на времени rel от начала плана shot */
export function intentFor(plan, shot, rel) {
  const s = shot.raw;
  const parts = [];
  const actors = Object.entries(s.actors || {}).map(([id, act]) => {
    let pose = act.pose, face = act.face, moving = '';
    for (const step of Array.isArray(act.act) ? act.act : []) {
      const st = Number(step.t) || 0;
      if (st > rel + 1e-6) continue;
      if (step.pose) pose = step.pose;
      if (step.face) face = step.face;
      if (step.walk && rel < st + (Number(step.dur) || 0)) moving = step.gait || 'walk';
    }
    const role = plan.cast?.[id]?.role;
    return `${id}${role ? ` (${role})` : ''}: ${moving ? `в движении (${moving})` : `поза ${pose || '?'}`}, лицо ${face || '?'}`;
  });
  parts.push(actors.length ? `в кадре по плану: ${actors.join('; ')}` : 'персонажей по плану нет');
  if (s.establish) parts.push('это общий план места');
  const fx = (Array.isArray(s.fx) ? s.fx : []).filter((f) => (Number(f.t) || 0) <= rel + 0.3).map((f) => `${f.type}${f.on ? ' у ' + f.on : ''}`);
  if (fx.length) parts.push(`эффекты: ${fx.join(', ')}`);
  if (s.cam?.on) parts.push(`камера на ${s.cam.on}${s.cam.move ? `, движение ${s.cam.move}` : ''}`);
  const t = shot.start + rel;
  const said = plan.lines.filter((l) => t >= Number(l.t) - 0.05 && t <= Number(l.t) + (Number(l.dur) || 2)).map((l) => `${l.who}: «${l.text}»`);
  if (said.length) parts.push(`реплика: ${said.join(' ')}`);
  return parts.join('. ');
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
      if (grab(video, sh.start + rel, file, height)) frames.push({ file, t: sh.start + rel, shot: sh.n, label: `план ${sh.n}`, intent: intentFor(plan, sh, rel) });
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

/** текст запроса на одну пачку кадров */
export function batchPrompt(frames, { title, extra } = {}) {
  const lines = frames.map((f, i) => `Кадр ${i + 1}${f.label ? ` (${f.label}${f.t != null && f.shot ? `, ${f.t.toFixed(1)} с` : ''})` : ''}${f.intent ? `. ${f.intent[0].toUpperCase()}${f.intent.slice(1)}.` : ''}`);
  return `${title ? title + '\n' : ''}Картинки идут в том же порядке, что и список. Всего кадров: ${frames.length}.\n${lines.join('\n')}${extra ? `\nОсобое внимание: ${extra}` : ''}\nВерни JSON с записью на каждый кадр.`;
}

/** ответ модели -> записи по кадрам; null, если это не JSON */
export function parseVerdicts(text, frames) {
  let j = null;
  const m = /\{[\s\S]*\}/.exec(text || '');
  try { j = JSON.parse(m ? m[0] : text); } catch { return null; }
  const list = Array.isArray(j?.frames) ? j.frames : null;
  if (!list) return null;
  return list.map((r, i) => {
    const idx = Number.isInteger(Number(r.n)) && frames[Number(r.n) - 1] ? Number(r.n) - 1 : i;
    const f = frames[idx] || {};
    const verdict = ['problem', 'unsure', 'ok'].includes(String(r.verdict).toLowerCase()) ? String(r.verdict).toLowerCase() : (r.issue ? 'unsure' : 'ok');
    return { frame: f, verdict, see: String(r.see || '').trim(), issue: String(r.issue || '').trim(), fix: String(r.fix || '').trim() };
  });
}

/** отчёт для человека и агента */
export function formatReport(title, verdicts, raw = []) {
  const where = (v) => `${v.frame.label || 'кадр'}${v.frame.shot && v.frame.t != null ? ` (${v.frame.t.toFixed(1)} с)` : ''}`;
  const line = (v) => `- ${where(v)}: ${v.issue || 'без описания'}${v.fix ? `. Как исправить: ${v.fix}` : ''}${v.see ? ` [видно: ${v.see}]` : ''}`;
  const bad = verdicts.filter((v) => v.verdict === 'problem'), maybe = verdicts.filter((v) => v.verdict === 'unsure'), ok = verdicts.filter((v) => v.verdict === 'ok');
  const out = [`== ${title}`, `проблем: ${bad.length}, сомнений: ${maybe.length}, без замечаний: ${ok.length}`];
  if (bad.length) out.push('ПРОБЛЕМЫ', ...bad.map(line));
  if (maybe.length) out.push('СОМНЕНИЯ (проверь кадр сам)', ...maybe.map(line));
  if (ok.length) out.push(`Без замечаний: ${ok.map((v) => v.frame.label || '?').join(', ')}`);
  if (raw.length) out.push('Ответ модели не разобран как JSON, вот он как есть:', ...raw);
  return { text: out.join('\n'), summary: `проблем ${bad.length}, сомнений ${maybe.length}, без замечаний ${ok.length}` };
}
