// Как локальные модели учатся на правках (решение владельца 25.11.2026; описание: studio/AI-MODELS.md, «Как модели учатся»).
//
// Набор данных копится сам (bin/learn.mjs build, его зовёт сторож ai-watch):
//   studio/learn/cases.jsonl     индекс случаев, в git. Три вида записей:
//     note    заметка владельца или менеджера: текст, сцена, план, класс (очередь «Софт»), чем закрыта, кадр «до»
//             (кадр заметки) и кадр «после» (то же место в перерисованном ролике), что там сказал критик кадров
//     critic  находка критика кадров (проблема или сомнение) с кадром и исходом: real (подтвердилась заметкой или
//             словом сессии), false (ложная, сверено сессией или координатором), open (никто не сверял)
//     report  снимок отчёта критика: вердикт на каждый план (отчёты переписываются при каждом рендере, снимок остаётся)
//   studio/learn/gold.jsonl      проверочные метки заметок (класс и «может повториться»), поставленные сессией
//   studio/learn/verdicts.jsonl  исходы находок критика, названные сессией или координатором
//   studio/learn/eval.json       последний замер; eval-history.jsonl все замеры
//   studio/learn/config.json     что включено в подсказках (включается только если замер лучше)
//   studio/data/learn/frames/    кадры (диск E:, вне git): after/<id>.jpg, critic/<сцена>/<снимок>-pNNN.jpg
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { STUDIO, DATA, readJson, writeJsonAtomic } from './common.mjs';
import * as N from './notes.mjs';
import * as Soft from './soft.mjs';
import * as W from './aiwatch.mjs';

export const LEARN = process.env.STUDIO_LEARN_DIR || path.join(STUDIO, 'learn');   // STUDIO_LEARN_DIR: отдельная папка для проб
export const CASES_FILE = path.join(LEARN, 'cases.jsonl');
export const GOLD_FILE = path.join(LEARN, 'gold.jsonl');
export const VERDICTS_FILE = path.join(LEARN, 'verdicts.jsonl');
export const EVAL_FILE = path.join(LEARN, 'eval.json');
export const EVAL_HISTORY = path.join(LEARN, 'eval-history.jsonl');
export const CONFIG_FILE = path.join(LEARN, 'config.json');
export const FRAMES = path.join(DATA, 'learn', 'frames');
/** классы, которые видно на кадре (их может поймать критик кадров); остальные слышно или это смысл сцены */
export const VISUAL = new Set(['held', 'worn', 'float', 'gaze', 'camera', 'missing', 'skin', 'motion', 'fx', 'world']);

const rel = (p) => path.relative(DATA, p).split(path.sep).join('/');
const short = (s, n) => { const t = String(s || '').replace(/\s+/g, ' ').trim(); return t.length > n ? t.slice(0, n - 1) + '…' : t; };

export function readJsonl(file) {
  let text; try { text = fs.readFileSync(file, 'utf8'); } catch { return []; }
  const out = [];
  for (const l of text.split(/\r?\n/)) { if (!l.trim()) continue; try { out.push(JSON.parse(l)); } catch { /* битая строка */ } }
  return out;
}
function writeJsonl(file, rows) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  const tmp = `${file}.${process.pid}.tmp`;
  fs.writeFileSync(tmp, rows.map((r) => JSON.stringify(r)).join('\n') + (rows.length ? '\n' : ''));
  fs.renameSync(tmp, file);
}
export const loadCases = () => readJsonl(CASES_FILE);
export function loadConfig() { return { notesFewShot: false, criticHints: false, ...(readJson(CONFIG_FILE, null) || {}) }; }
export function saveConfig(c) { fs.mkdirSync(LEARN, { recursive: true }); writeJsonAtomic(CONFIG_FILE, c); }

// ------------------------------------------------------------------ проверочные метки и исходы
/** метки заметок: последняя запись на заметку. { note, cls, recur, by, time } */
export function loadGold() {
  const by = new Map();
  for (const g of readJsonl(GOLD_FILE)) if (g && g.note != null) { if (g.cls === null) by.delete(Number(g.note)); else by.set(Number(g.note), g); }
  return by;
}
export function addGold(note, cls, recur, by) {
  const id = Soft.resolveClass(cls);
  if (!id) throw new Error(`нет класса ${cls}: ${Soft.classIds().join(', ')}`);
  fs.mkdirSync(LEARN, { recursive: true });
  const rec = { note: Number(note), cls: id, recur: !!recur, by: by || undefined, time: new Date().toISOString() };
  fs.appendFileSync(GOLD_FILE, JSON.stringify(rec) + '\n');
  return rec;
}
/** исходы находок критика: последняя запись на находку. { id, outcome: 'real'|'false', why, by, time } */
export function loadVerdicts() {
  const by = new Map();
  for (const v of readJsonl(VERDICTS_FILE)) if (v && v.id) by.set(v.id, v);
  return by;
}
export function addVerdict(id, outcome, why, by) {
  if (outcome !== 'real' && outcome !== 'false') throw new Error('исход: real (настоящая) или false (ложная)');
  fs.mkdirSync(LEARN, { recursive: true });
  const rec = { id, outcome, why: why ? String(why).slice(0, 400) : undefined, by: by || undefined, time: new Date().toISOString() };
  fs.appendFileSync(VERDICTS_FILE, JSON.stringify(rec) + '\n');
  return rec;
}

// ------------------------------------------------------------------ сборка набора
const stampOf = (iso) => String(iso || '').replace(/[-:]/g, '').replace(/\.\d+Z?$/, '').replace('T', '-').slice(0, 15);
function reportFiles() {
  const out = [];
  let dirs = []; try { dirs = fs.readdirSync(W.CRITIC_DIR, { withFileTypes: true }).filter((d) => d.isDirectory()); } catch { return out; }
  for (const d of dirs) {
    let files = []; try { files = fs.readdirSync(path.join(W.CRITIC_DIR, d.name)).filter((f) => f.endsWith('.json')); } catch { /* */ }
    for (const f of files) out.push(path.join(W.CRITIC_DIR, d.name, f));
  }
  return out;
}
/** что меняется, когда набор пора пересобрать: заметки, отчёты критика, метки, исходы */
export function sourceStamp() {
  const parts = [];
  for (const f of [path.join(DATA, 'notes.json'), GOLD_FILE, VERDICTS_FILE, ...reportFiles()]) { try { const st = fs.statSync(f); parts.push(`${path.basename(f)}:${st.mtimeMs}:${st.size}`); } catch { /* */ } }
  return parts.join('|');
}

function grab(video, t, out) {
  fs.mkdirSync(path.dirname(out), { recursive: true });
  const tmp = `${out}.tmp.jpg`;
  try {
    execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', Math.max(0, t).toFixed(3), '-i', video, '-frames:v', '1', '-vf', 'scale=-2:480', '-q:v', '3', tmp], { windowsHide: true, timeout: 30000 });
    if (!fs.existsSync(tmp)) return false;
    fs.renameSync(tmp, out);
    return true;
  } catch { try { fs.rmSync(tmp, { force: true }); } catch { /* */ } return false; }
}

/**
 * Пересобрать индекс. Старые записи critic и report остаются навсегда (отчёты на диске переписываются), записи note
 * обновляются. grabs: сколько кадров «после» вырезать за один проход (ffmpeg, без видеокарты).
 */
export function build({ grabs = 12, log = () => {} } = {}) {
  const old = new Map(loadCases().map((c) => [c.id, c]));
  const notes = N.loadNotes();
  const gold = loadGold(), verdicts = loadVerdicts();
  const cases = new Map();
  for (const c of old.values()) if (c.kind !== 'note') cases.set(c.id, c);

  // ---- снимки отчётов критика и его находки
  for (const file of reportFiles()) {
    const r = readJson(file, null);
    if (!r || !Array.isArray(r.items) || !r.reviewed) continue;
    const scene = r.scene || path.basename(path.dirname(file)).replace(/__/g, '/');
    const stem = path.basename(file, '.json'), snap = stampOf(r.reviewed);
    const rid = `report:${scene}:${stem}:${snap}`;
    if (!cases.has(rid)) {
      const v = {}; for (const it of r.items) if (it.shot != null) v[it.shot] = it.verdict === 'problem' ? 'p' : it.verdict === 'unsure' ? 'u' : 'o';
      cases.set(rid, { id: rid, kind: 'report', scene, video: stem, reviewed: r.reviewed, videoMtime: r.videoMtime || null, model: r.model || null, shots: r.items.length, verdicts: v });
    }
    for (const it of r.items) {
      if (it.verdict !== 'problem' && it.verdict !== 'unsure') continue;
      const id = `critic:${scene}:${stem}:${snap}:${it.shot ?? Math.round((it.t || 0) * 10)}`;
      if (cases.has(id)) continue;
      let frame = null;
      if (it.frame && fs.existsSync(it.frame)) {
        const to = path.join(FRAMES, 'critic', W.safeKey(scene), `${stem}-${snap}-p${String(it.shot ?? 0).padStart(3, '0')}.jpg`);
        try { fs.mkdirSync(path.dirname(to), { recursive: true }); if (!fs.existsSync(to)) fs.copyFileSync(it.frame, to); frame = rel(to); } catch { /* кадр не скопирован */ }
      }
      cases.set(id, { id, kind: 'critic', scene, video: stem, reviewed: r.reviewed, videoMtime: r.videoMtime || null, shot: it.shot ?? null, t: it.t ?? null, verdict: it.verdict, issue: short(it.issue, 300), see: short(it.see, 300), intent: short(it.intent, 300), frame, outcome: 'open' });
    }
  }
  const reports = [...cases.values()].filter((c) => c.kind === 'report');
  const reportsOf = (scene) => reports.filter((r) => r.scene === scene).sort((a, b) => String(a.reviewed).localeCompare(String(b.reviewed)));

  // ---- заметки
  let grabbed = 0;
  for (const n of notes) {
    const g = gold.get(Number(n.id));
    const cls = g?.cls || n.soft?.general?.cls || n.soft?.guess?.cls || null;
    const clsFrom = g ? 'gold' : n.soft?.general ? 'general' : n.soft?.guess?.by || null;
    const fixed = (n.history || []).filter((h) => h.status === 'fixed').at(-1);
    const id = `note:${n.id}`, was = old.get(id);
    const c = {
      id, kind: 'note', note: n.id, created: n.created, author: n.author, by: n.by, scene: n.scene || null, shot: n.shot ?? null, time: n.time ?? null,
      text: short(n.text, 600), cls, clsFrom, recur: g ? g.recur : n.soft?.general ? true : n.soft?.guess?.recur ?? null,
      status: n.status, fixed: fixed ? { time: fixed.time, msg: short(fixed.msg, 400) } : null,
      frame: n.image ? n.image : null, after: was?.after || null, afterVideo: was?.afterVideo || null, critic: null,
    };
    // что сказал критик на этом плане в ролике, который владелец тогда смотрел: последний снимок до заметки
    if (c.scene && c.shot != null) {
      const before = reportsOf(c.scene).filter((r) => String(r.reviewed) <= String(n.created)).at(-1) || reportsOf(c.scene).filter((r) => r.videoMtime && String(r.videoMtime) <= String(n.created)).at(-1);
      if (before && before.verdicts[c.shot]) c.critic = { verdict: before.verdicts[c.shot], reviewed: before.reviewed };
    }
    // кадр «после»: то же место в ролике, перерисованном после исправления
    if (fixed && c.scene && c.time != null && (n.status === 'fixed' || n.status === 'verified') && grabbed < grabs) {
      const tg = W.targetOf(c.scene), v = tg ? W.sceneVideos(tg.dir).filter((x) => !/draft|new\.mp4$/i.test(x.name))[0] : null;
      if (v && v.mtimeMs > Date.parse(fixed.time) && c.afterVideo !== new Date(v.mtimeMs).toISOString()) {
        const out = path.join(FRAMES, 'after', `${n.id}.jpg`);
        if (grab(v.file, Number(c.time), out)) { c.after = rel(out); c.afterVideo = new Date(v.mtimeMs).toISOString(); grabbed++; }
      }
    }
    cases.set(id, c);
  }

  // ---- исходы находок критика: слово сессии, иначе заметка владельца или менеджера на том же плане того же ролика
  const human = notes.filter((n) => (n.author === 'owner' || n.author === 'manager') && n.scene && n.shot != null);
  for (const c of cases.values()) {
    if (c.kind !== 'critic') continue;
    const v = verdicts.get(c.id);
    if (v) { c.outcome = v.outcome; c.outcomeBy = v.by || 'сессия'; c.outcomeWhy = v.why; continue; }
    const next = reportsOf(c.scene).find((r) => r.video === c.video && String(r.reviewed) > String(c.reviewed));
    const hit = human.find((n) => n.scene === c.scene && Number(n.shot) === Number(c.shot) && String(n.created) >= String(c.videoMtime || c.reviewed) && (!next || String(n.created) < String(next.videoMtime || next.reviewed)));
    if (hit) { c.outcome = 'real'; c.outcomeBy = `заметка #${hit.id}`; c.outcomeWhy = short(hit.text, 200); } else { c.outcome = 'open'; delete c.outcomeBy; delete c.outcomeWhy; }
  }

  const order = { note: 0, critic: 1, report: 2 };
  const rows = [...cases.values()].sort((a, b) => (order[a.kind] - order[b.kind]) || (a.kind === 'note' ? Number(a.note) - Number(b.note) : String(a.id).localeCompare(String(b.id))));
  const text = rows.map((r) => JSON.stringify(r)).join('\n');
  let prev = ''; try { prev = fs.readFileSync(CASES_FILE, 'utf8').trimEnd(); } catch { /* */ }
  if (text !== prev) writeJsonl(CASES_FILE, rows);
  const count = (k) => rows.filter((r) => r.kind === k).length;
  log(`набор: заметок ${count('note')}, находок критика ${count('critic')}, снимков отчётов ${count('report')}${grabbed ? `, кадров «после» вырезано ${grabbed}` : ''}`);
  return { rows, changed: text !== prev, grabbed };
}

// ------------------------------------------------------------------ похожие случаи (без моделей: по словам)
const STOP = new Set(['это', 'что', 'как', 'тут', 'там', 'его', 'она', 'они', 'надо', 'нужно', 'прям', 'очень', 'чтобы', 'почему', 'както', 'будто', 'просто', 'вообще', 'тоже', 'есть', 'или', 'при', 'для', 'быть', 'был', 'была', 'было', 'если', 'еще', 'уже', 'вроде', 'типа', 'какой', 'какая', 'такой', 'целом']);
/** слова текста: строчные, без «ё», от 3 букв, основа до 5 букв (падежи и опечатки не мешают) */
export function words(text) {
  const out = new Set();
  for (const w of String(text || '').toLowerCase().replace(/ё/g, 'е').split(/[^a-zа-я0-9]+/i)) { if (w.length < 3 || STOP.has(w)) continue; out.add(w.slice(0, 5)); }
  return out;
}
export function similarity(a, b) {
  if (!a.size || !b.size) return 0;
  let both = 0; for (const w of a) if (b.has(w)) both++;
  return both / Math.sqrt(a.size * b.size);
}
/** проверенные заметки (метка сессии или пометка «общая»): [{note, text, cls, recur, scene}] */
export function goldNotes(notes = N.loadNotes()) {
  const gold = loadGold();
  const out = [];
  for (const n of notes) {
    const g = gold.get(Number(n.id));
    if (g) out.push({ note: n.id, text: n.text, scene: n.scene || null, cls: g.cls, recur: !!g.recur });
    else if (n.soft?.general?.cls) out.push({ note: n.id, text: n.text, scene: n.scene || null, cls: n.soft.general.cls, recur: true });
  }
  return out;
}
/** k проверенных заметок, похожих на текст (сама заметка `skip` не берётся); та же серия чуть ближе */
export function similarGold(text, { k = 4, skip = [], scene = null, pool = goldNotes() } = {}) {
  const w = words(text), series = scene ? String(scene).split('/')[0] : null, skipSet = new Set(skip.map(Number));
  return pool.filter((g) => !skipSet.has(Number(g.note)))
    .map((g) => ({ ...g, sim: similarity(w, words(g.text)) + (series && g.scene && String(g.scene).split('/')[0] === series ? 0.03 : 0) }))
    .filter((g) => g.sim > 0.08).sort((a, b) => b.sim - a.sim).slice(0, k);
}
/** примеры для пачки заметок: по два самых похожих на каждую, без повторов, не больше max */
export function examplesFor(batch, { max = 10, pool = goldNotes() } = {}) {
  const skip = batch.map((n) => n.id), seen = new Map();
  for (const n of batch) for (const g of similarGold(n.text, { k: 2, skip, scene: n.scene, pool })) { const cur = seen.get(g.note); if (!cur || cur.sim < g.sim) seen.set(g.note, g); }
  return [...seen.values()].sort((a, b) => b.sim - a.sim).slice(0, max);
}
export function examplesText(list) {
  if (!list.length) return '';
  return `\nПримеры прошлых заметок этой студии с верным ответом (сверено людьми):\n${list.map((g) => `- «${short(g.text, 220)}» → cls: ${g.cls}, recur: ${g.recur}`).join('\n')}\n`;
}

/** что подсказать критику кадров: какие ошибки владелец уже находил в этой серии (по классам, видимым на кадре) */
export function criticHints(scene, { max = 5, cases = loadCases() } = {}) {
  const series = scene ? String(scene).split('/')[0] : null, classes = Soft.loadClasses();
  const byCls = new Map();
  for (const c of cases) {
    if (c.kind !== 'note' || !c.cls || !VISUAL.has(c.cls) || !c.recur || c.author === 'agent') continue;
    const cur = byCls.get(c.cls) || { n: 0, near: 0, ex: [] };
    cur.n++; if (series && c.scene && String(c.scene).split('/')[0] === series) cur.near++;
    if (cur.ex.length < 2 && c.text.length < 140) cur.ex.push(c.text);
    byCls.set(c.cls, cur);
  }
  const top = [...byCls.entries()].sort((a, b) => (b[1].near * 2 + b[1].n) - (a[1].near * 2 + a[1].n)).slice(0, max);
  if (!top.length) return '';
  return `в прошлых роликах зрители находили такие ошибки, проверь каждый кадр на них и напиши в defects, только если это видно: ${top.map(([id, v]) => `${String(classes[id]?.name || id).toLowerCase()} (${short(classes[id]?.hint || '', 110)})`).join('; ')}`;
}

// ------------------------------------------------------------------ замер
const pct = (a, b) => (b ? Math.round((100 * a) / b) : null);
/** точность разметчика заметок на проверочных метках: по словам и по сохранённым ответам модели */
export function evalNotes(notes = N.loadNotes()) {
  const gold = loadGold();
  const res = { gold: gold.size, words: { n: 0, cls: 0, recur: 0 }, model: { n: 0, cls: 0, recur: 0 }, wrong: [] };
  for (const n of notes) {
    const g = gold.get(Number(n.id));
    if (!g) continue;
    const kw = Soft.keywordGuess(n.text);
    res.words.n++; if (kw.cls === g.cls) res.words.cls++; if (!!kw.recur === !!g.recur) res.words.recur++;
    const m = n.soft?.guess;
    if (m && m.by === Soft.GUESS_BY.ai) {
      res.model.n++; if (m.cls === g.cls) res.model.cls++; else res.wrong.push({ note: n.id, want: g.cls, got: m.cls, text: short(n.text, 120) });
      if (!!m.recur === !!g.recur) res.model.recur++;
    }
  }
  res.words.clsPct = pct(res.words.cls, res.words.n); res.words.recurPct = pct(res.words.recur, res.words.n);
  res.model.clsPct = pct(res.model.cls, res.model.n); res.model.recurPct = pct(res.model.recur, res.model.n);
  return res;
}
/** критик кадров по накопленным случаям: сколько заметок он заметил заранее и сколько его находок настоящие */
export function evalCritic(cases = loadCases()) {
  const notes = cases.filter((c) => c.kind === 'note' && c.author !== 'agent' && c.cls && VISUAL.has(c.cls) && c.critic);
  const caught = notes.filter((c) => c.critic.verdict !== 'o');
  const finds = cases.filter((c) => c.kind === 'critic');
  const real = finds.filter((c) => c.outcome === 'real'), fals = finds.filter((c) => c.outcome === 'false');
  const byIssue = {};
  for (const c of finds) {
    const k = /не описала/.test(c.issue) ? 'не описала кадр' : /лицо/.test(c.issue) ? 'лицо' : /не тот|вместо|подмен/.test(c.issue) ? 'не тот герой' : /леж|сто[ия]т/.test(c.issue) ? 'лежит или стоит' : /костюм/.test(c.issue) ? 'костюм' : /дефект/.test(c.issue) ? 'дефект картинки' : /не узнан|лишн/.test(c.issue) ? 'не узнан или лишний' : 'другое';
    const r = byIssue[k] || (byIssue[k] = { n: 0, real: 0, false: 0 });
    r.n++; if (c.outcome === 'real') r.real++; if (c.outcome === 'false') r.false++;
  }
  return {
    notes: notes.length, caught: caught.length, recallPct: pct(caught.length, notes.length),
    finds: finds.length, real: real.length, false: fals.length, open: finds.length - real.length - fals.length, precisionPct: pct(real.length, real.length + fals.length),
    byIssue, missed: notes.filter((c) => c.critic.verdict === 'o').slice(-12).map((c) => ({ note: c.note, cls: c.cls, scene: c.scene, shot: c.shot, text: short(c.text, 100) })),
  };
}
export function saveEval(entry) {
  fs.mkdirSync(LEARN, { recursive: true });
  const rec = { time: new Date().toISOString(), ...entry };
  writeJsonAtomic(EVAL_FILE, rec);
  fs.appendFileSync(EVAL_HISTORY, JSON.stringify(rec) + '\n');
  return rec;
}
export const lastEval = () => readJson(EVAL_FILE, null);
