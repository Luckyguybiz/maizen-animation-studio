#!/usr/bin/env node
// Как локальные модели учатся на правках: набор данных, проверочные метки, исходы находок критика, замер.
// Описание: studio/AI-MODELS.md, раздел «Как модели учатся»; устройство набора: studio/lib/learn.mjs.
//
//   node studio/bin/learn.mjs build [--grabs N]          пересобрать набор (сторож ai-watch делает это сам)
//   node studio/bin/learn.mjs stats                      что накоплено: заметки по классам, находки критика по исходам
//   node studio/bin/learn.mjs gold ID[,ID] КЛАСС [--once]   проверочная метка заметки (--once: разовая, не повторится)
//   node studio/bin/learn.mjs gold --file ФАЙЛ           метки пачкой: строки «id класс [once]»
//   node studio/bin/learn.mjs open [--scene КЛЮЧ]        находки критика, которые никто не сверил
//   node studio/bin/learn.mjs verdict ID real|false [--why ТЕКСТ]            исход находки (ID из open)
//   node studio/bin/learn.mjs verdict --scene КЛЮЧ --shot N real|false ...   исход последней находки на этом плане
//   node studio/bin/learn.mjs eval [--run] [--run-critic] [--json]   замер; --run: спросить текстовую модель заново (с примерами
//                                                        и без); --run-critic: показать критику кадры заметок «до» и «после»
//                                                        (с подсказкой о прошлых ошибках и без); обоим нужна видеокарта
//   node studio/bin/learn.mjs similar "текст заметки"    похожие проверенные заметки (их подставляют в подсказку)
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawn, execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseArgv, sessionName, sendEvent } from '../lib/common.mjs';
import * as N from '../lib/notes.mjs';
import * as Soft from '../lib/soft.mjs';
import * as L from '../lib/learn.mjs';
import * as C from '../lib/critic.mjs';
import { DATA } from '../lib/common.mjs';

const a = parseArgv(process.argv.slice(2), ['help', 'json', 'run', 'run-critic', 'once', 'recur', 'quiet']);
const [cmd, ...rest] = a._;
const AI = process.env.MAIZEN_AI_BIN || path.join(path.dirname(fileURLToPath(import.meta.url)), 'ai.mjs');
const who = () => sessionName(typeof a.session === 'string' ? a.session : undefined);
const usage = () => console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').filter((l) => l.startsWith('//')).map((l) => l.slice(3)).join('\n'));
const p = (v) => (v == null ? '—' : `${v}%`);

function runAi(args) {
  return new Promise((resolve) => {
    let out = '', err = '';
    const child = spawn(process.execPath, [AI, ...args], { windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'], env: { ...process.env, MAIZEN_SESSION: who() } });
    child.stdout.on('data', (c) => { out += c; });
    child.stderr.on('data', (c) => { err += c; });
    child.on('close', (code) => resolve({ code, out, err }));
    child.on('error', () => resolve({ code: 127, out, err }));
  });
}

function stats() {
  const cases = L.loadCases();
  const notes = cases.filter((c) => c.kind === 'note'), finds = cases.filter((c) => c.kind === 'critic'), reports = cases.filter((c) => c.kind === 'report');
  const by = {}; for (const c of notes) if (c.cls) by[c.cls] = (by[c.cls] || 0) + 1;
  console.log(`набор: заметок ${notes.length} (с кадром «до» ${notes.filter((c) => c.frame).length}, с кадром «после» ${notes.filter((c) => c.after).length}, проверочных меток ${L.loadGold().size}), находок критика ${finds.length}, снимков отчётов ${reports.length}`);
  console.log(`  заметки по классам: ${Object.entries(by).sort((x, y) => y[1] - x[1]).map(([k, v]) => `${Soft.className(k)} ${v}`).join(', ')}`);
  const o = { real: 0, false: 0, open: 0 }; for (const c of finds) o[c.outcome] = (o[c.outcome] || 0) + 1;
  console.log(`  находки критика: настоящих ${o.real}, ложных ${o.false}, не сверено ${o.open}`);
  console.log(`  подсказки: примеры в разметчике заметок ${L.loadConfig().notesFewShot ? 'включены' : 'выключены'}, список прошлых ошибок критику ${L.loadConfig().criticHints ? 'включён' : 'выключен'} (включается только по замеру: learn.mjs eval --run)`);
}

function gold() {
  const rows = [];
  if (typeof a.file === 'string') {
    for (const l of fs.readFileSync(a.file, 'utf8').split(/\r?\n/)) {
      const m = /^\s*#?(\d+)\s+(\S+)(?:\s+(once|разовая))?/.exec(l);
      if (m) rows.push({ id: m[1], cls: m[2], recur: !m[3] });
    }
  } else if (rest[0] === 'list') {
    for (const g of L.loadGold().values()) console.log(`#${g.note} ${g.cls}${g.recur ? '' : ' (разовая)'}`);
    return;
  } else {
    const ids = String(rest[0] || '').split(',').map((x) => x.replace(/^#/, '').trim()).filter((x) => /^\d+$/.test(x));
    if (!ids.length || !rest[1]) { usage(); process.exitCode = 2; return; }
    for (const id of ids) rows.push({ id, cls: rest[1], recur: !a.once });
  }
  const have = new Set(N.loadNotes().map((n) => Number(n.id)));
  let n = 0;
  for (const r of rows) {
    if (!have.has(Number(r.id))) { console.error(`нет заметки ${r.id}`); continue; }
    try { L.addGold(r.id, r.cls, r.recur, who()); n++; } catch (e) { console.error(`#${r.id}: ${e.message}`); process.exitCode = 1; }
  }
  console.log(`проверочных меток записано ${n}, всего ${L.loadGold().size}`);
}

function open() {
  const cases = L.loadCases().filter((c) => c.kind === 'critic' && c.outcome === 'open' && (typeof a.scene !== 'string' || c.scene === a.scene));
  // последняя находка на каждый план: старые снимки того же плана не показываем
  const last = new Map(); for (const c of cases) { const k = `${c.scene}|${c.video}|${c.shot}`; if (!last.has(k) || String(last.get(k).reviewed) < String(c.reviewed)) last.set(k, c); }
  const list = [...last.values()].sort((x, y) => String(x.scene).localeCompare(String(y.scene)) || (x.shot ?? 0) - (y.shot ?? 0));
  console.log(`не сверено находок критика: ${list.length}${typeof a.scene === 'string' ? ` (${a.scene})` : ''}. Сверь с кадром и скажи исход: learn.mjs verdict ID real|false --why "..."`);
  for (const c of list.slice(0, Number(a.limit) || 60)) console.log(`${c.id}\n    ${c.verdict === 'problem' ? 'ПРОБЛЕМА' : 'сомнение'}, план ${c.shot ?? '?'}: ${c.issue}${c.frame ? `\n    кадр: ${path.join(L.FRAMES, '..', '..', c.frame)}` : ''}`);
}

function verdict() {
  let id = rest[0], outcome = rest[1];
  if (typeof a.scene === 'string') {
    outcome = rest[0];
    const c = L.loadCases().filter((x) => x.kind === 'critic' && x.scene === a.scene && Number(x.shot) === Number(a.shot)).sort((x, y) => String(x.reviewed).localeCompare(String(y.reviewed))).at(-1);
    if (!c) { console.error(`нет находки критика: ${a.scene}, план ${a.shot}`); process.exitCode = 1; return; }
    id = c.id;
  }
  if (!id || !L.loadCases().some((c) => c.id === id)) { console.error(`нет находки ${id}; список: learn.mjs open`); process.exitCode = 1; return; }
  const v = L.addVerdict(id, outcome, typeof a.why === 'string' ? a.why : undefined, who());
  L.build({ grabs: 0 });
  console.log(`${id}: ${v.outcome === 'real' ? 'настоящая' : 'ложная'}${v.why ? ` (${v.why})` : ''}`);
}

/** спросить модель про проверочные заметки: variant 'plain' без примеров, 'shots' с примерами (без самой заметки) */
async function askGold(pool, variant) {
  const answers = new Map();
  for (let i = 0; i < pool.length; i += 20) {
    const batch = pool.slice(i, i + 20).map((g) => ({ id: g.note, scene: g.scene, text: g.text }));
    const examples = variant === 'shots' ? L.examplesText(L.examplesFor(batch, { pool })) : '';
    const file = path.join(os.tmpdir(), `maizen-learn-${process.pid}.txt`);
    fs.writeFileSync(file, Soft.classifyPrompt(batch));
    const r = await runAi(['ask', '--model', 'qwen3.6-35b', '--json', '--system', Soft.classifySystem(examples), '--file', file, '--max', String(90 * batch.length + 300), '--temp', '0.1', '--session', who(), '--quiet']);
    fs.rmSync(file, { force: true });
    if (r.code) return { code: r.code, answers };
    const list = Soft.parseClassify(r.out);
    if (list) for (const [id, x] of list) answers.set(id, x);
    if (!a.quiet) console.error(`  ${variant === 'shots' ? 'с примерами' : 'без примеров'}: ${Math.min(i + 20, pool.length)} из ${pool.length}`);
  }
  return { code: 0, answers };
}
const score = (pool, answers) => {
  let cls = 0, recur = 0, got = 0; const wrong = [];
  for (const g of pool) { const x = answers.get(Number(g.note)); if (!x) continue; got++; if (x.cls === g.cls) cls++; else wrong.push({ note: g.note, want: g.cls, got: x.cls }); if (!!x.recur === !!g.recur) recur++; }
  return { n: pool.length, answered: got, cls, recur, clsPct: pool.length ? Math.round((100 * cls) / pool.length) : null, recurPct: pool.length ? Math.round((100 * recur) / pool.length) : null, wrong };
};

/** классы, которые видно на одном неподвижном кадре (рывок и застывший кадр по одному кадру не увидеть) */
const STILL = new Set(['held', 'worn', 'float', 'camera', 'skin', 'gaze']);
/** проверочные кадры критика: «до» (кадр заметки о видимой ошибке: дефект есть) и «после» (то же место после правки: дефекта нет) */
function criticFrames() {
  const abs = (r) => path.join(DATA, ...String(r).split('/'));
  const cases = L.loadCases().filter((c) => c.kind === 'note' && c.author !== 'agent' && c.cls && STILL.has(c.cls));
  const pos = cases.filter((c) => c.frame && fs.existsSync(abs(c.frame))).map((c) => ({ file: abs(c.frame), note: c.note, cls: c.cls, scene: c.scene, bad: true }));
  const neg = cases.filter((c) => c.after && fs.existsSync(abs(c.after))).map((c) => ({ file: abs(c.after), note: c.note, cls: c.cls, scene: c.scene, bad: false }));
  return { pos, neg };
}
/** кадр в том размере, в каком критик видит кадры ролика (480 строк): кадр заметки снят с экрана крупнее, и восемь
 *  таких не влезают в контекст модели (25.11.2026: запрос 13566 токенов при контексте 12288) */
const smallDir = path.join(os.tmpdir(), `maizen-learn-frames-${process.pid}`);
function small(file) {
  const out = path.join(smallDir, `${path.basename(path.dirname(file))}-${path.basename(file, path.extname(file))}.jpg`);
  if (fs.existsSync(out)) return out;
  try { fs.mkdirSync(smallDir, { recursive: true }); execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', file, '-vf', 'scale=-2:480', '-q:v', '3', out], { windowsHide: true, timeout: 30000 }); } catch { return file; }
  return fs.existsSync(out) ? out : file;
}
/** показать кадры критику пачками по 8: variant 'plain' как сейчас, 'hints' с подсказкой о прошлых ошибках серии */
async function askCritic(frames, variant) {
  const flagged = new Map();
  for (let i = 0; i < frames.length; i += C.BATCH) {
    const part = frames.slice(i, i + C.BATCH);
    const hint = variant === 'hints' ? L.criticHints(part[0].scene) : '';
    const ask = async (list) => {
      const r = await runAi(['ask', '--model', 'qwen3-vl-8b', '--json', '--image', list.map((f) => small(f.file)).join(','), '--system', C.describeSystem(null, hint), '--max', String(260 * list.length + 200), '--temp', '0.1', '--session', who(), '--quiet', C.describePrompt(list)]);
      if (r.code) console.error(`  критик не ответил (код ${r.code}): ${String(r.err || '').trim().split(/\r?\n/).filter(Boolean).slice(-2).join(' | ').slice(0, 300)}`);
      return r.code ? { code: r.code } : { descs: C.parseDescriptions(r.out, list) };
    };
    const first = await ask(part);
    if (first.code) return { code: first.code, flagged };
    const descs = first.descs || part.map(() => ({ missing: true }));
    const lost = descs.map((d, k) => (d.missing ? k : -1)).filter((k) => k >= 0);
    for (let k = 0; k < lost.length; k += 4) { const idx = lost.slice(k, k + 4), again = await ask(idx.map((j) => part[j])); if (again.descs) idx.forEach((j, q) => { if (!again.descs[q].missing) descs[j] = again.descs[q]; }); }
    part.forEach((f, k) => flagged.set(f.file, { flag: !!String(descs[k]?.defects || '').trim(), missing: !!descs[k]?.missing, defects: String(descs[k]?.defects || '').slice(0, 160) }));
    if (!a.quiet) console.error(`  ${variant === 'hints' ? 'с подсказкой' : 'без подсказки'}: ${Math.min(i + C.BATCH, frames.length)} из ${frames.length}`);
  }
  return { code: 0, flagged };
}
function criticScore({ pos, neg }, flagged) {
  const hit = pos.filter((f) => flagged.get(f.file)?.flag), fa = neg.filter((f) => flagged.get(f.file)?.flag);
  const byCls = {}; for (const f of pos) { const r = byCls[f.cls] || (byCls[f.cls] = { n: 0, hit: 0 }); r.n++; if (flagged.get(f.file)?.flag) r.hit++; }
  return { pos: pos.length, hit: hit.length, recallPct: pos.length ? Math.round((100 * hit.length) / pos.length) : null, neg: neg.length, falseAlarm: fa.length, falsePct: neg.length ? Math.round((100 * fa.length) / neg.length) : null, undescribed: [...flagged.values()].filter((x) => x.missing).length, byCls };
}

async function evaluate() {
  L.build({ grabs: 0 });
  const notes = L.evalNotes(), critic = L.evalCritic();
  const entry = { notes: { gold: notes.gold, words: notes.words, model: notes.model }, critic: { notes: critic.notes, caught: critic.caught, recallPct: critic.recallPct, finds: critic.finds, real: critic.real, false: critic.false, open: critic.open, precisionPct: critic.precisionPct, byIssue: critic.byIssue }, config: L.loadConfig() };
  if (a.run) {
    const pool = L.goldNotes().filter((g) => L.loadGold().has(Number(g.note)));
    if (pool.length < 20) console.error(`проверочных меток ${pool.length}: мало для замера модели (нужно от 20)`);
    else {
      console.error(`спрашиваю модель про ${pool.length} проверочных заметок: без примеров и с примерами из прошлого (каждая заметка без самой себя)`);
      const upR = await runAi(['up', 'qwen3.6-35b', '--minutes', '4', '--session', who(), '--max-wait', String(Number(a['max-wait']) || 45)]);
      if (upR.code) console.error(`модель не поднялась (код ${upR.code}: ${upR.code === 4 ? 'видеокарта занята' : upR.code === 5 ? 'мало ОЗУ' : 'ошибка'}): замер только по сохранённым ответам`);
      else {
        const plain = await askGold(pool, 'plain'), shots = plain.code ? { code: plain.code, answers: new Map() } : await askGold(pool, 'shots');
        await runAi(['down']);
        if (plain.code || shots.code) console.error(`модель не ответила (код ${plain.code || shots.code})`);
        else {
          const sp = score(pool, plain.answers), ss = score(pool, shots.answers);
          entry.notes.run = { plain: { ...sp, wrong: sp.wrong.slice(0, 30) }, shots: { ...ss, wrong: ss.wrong.slice(0, 30) } };
          // примеры включаются, только если с ними класс верен чаще (и «может повториться» не хуже чем на 2 заметки)
          const better = ss.cls > sp.cls && ss.recur >= sp.recur - 2;
          const cfg = L.loadConfig();
          if (cfg.notesFewShot !== better) { L.saveConfig({ ...cfg, notesFewShot: better, notesFewShotWhy: `замер ${new Date().toISOString().slice(0, 10)}: класс верен ${sp.cls} из ${sp.n} без примеров, ${ss.cls} из ${ss.n} с примерами` }); }
          entry.config = L.loadConfig();
        }
      }
    }
  }
  if (a['run-critic']) {
    const set = criticFrames(), frames = [...set.pos, ...set.neg];
    if (set.pos.length < 10 || set.neg.length < 10) console.error(`проверочных кадров мало: «до» ${set.pos.length}, «после» ${set.neg.length} (нужно от 10)`);
    else {
      console.error(`показываю критику ${frames.length} кадров (с ошибкой ${set.pos.length}, после правки ${set.neg.length}): без подсказки и с подсказкой о прошлых ошибках`);
      const upR = await runAi(['up', 'qwen3-vl-8b', '--minutes', '4', '--session', who(), '--max-wait', String(Number(a['max-wait']) || 45)]);
      if (upR.code) console.error(`модель не поднялась (код ${upR.code}: ${upR.code === 4 ? 'видеокарта занята' : upR.code === 5 ? 'мало ОЗУ' : 'ошибка'})`);
      else {
        const plain = await askCritic(frames, 'plain'), hints = plain.code ? plain : await askCritic(frames, 'hints');
        await runAi(['down']);
        fs.rmSync(smallDir, { recursive: true, force: true });
        if (plain.code || hints.code) console.error(`модель не ответила (код ${plain.code || hints.code})`);
        else {
          const sp = criticScore(set, plain.flagged), sh = criticScore(set, hints.flagged);
          entry.critic.run = { plain: sp, hints: sh };
          // подсказка включается, только если ошибок на кадрах «до» поймано заметно больше, а ложных на кадрах «после» не больше
          const better = sh.hit >= sp.hit + Math.max(2, Math.round(set.pos.length * 0.05)) && sh.falseAlarm <= sp.falseAlarm + Math.max(1, Math.round(set.neg.length * 0.05));
          const cfg = L.loadConfig();
          if (cfg.criticHints !== better) L.saveConfig({ ...cfg, criticHints: better, criticHintsWhy: `замер ${new Date().toISOString().slice(0, 10)}: без подсказки поймано ${sp.hit} из ${sp.pos}, ложных ${sp.falseAlarm} из ${sp.neg}; с подсказкой ${sh.hit} из ${sh.pos}, ложных ${sh.falseAlarm} из ${sh.neg}` });
          entry.config = L.loadConfig();
        }
      }
    }
  }
  const rec = L.saveEval(entry);
  if (a.json) return console.log(JSON.stringify(rec, null, 1));
  console.log(`ЗАМЕР ${rec.time.slice(0, 16).replace('T', ' ')}`);
  console.log(`Разметчик заметок (проверочных меток ${notes.gold}):`);
  console.log(`  по словам:        класс верен ${notes.words.cls} из ${notes.words.n} (${p(notes.words.clsPct)}), «может повториться» ${notes.words.recur} из ${notes.words.n} (${p(notes.words.recurPct)})`);
  console.log(`  модель (в работе): класс верен ${notes.model.cls} из ${notes.model.n} (${p(notes.model.clsPct)}), «может повториться» ${notes.model.recur} из ${notes.model.n} (${p(notes.model.recurPct)})${notes.model.n ? '' : '  [модель ещё не размечала проверочные заметки]'}`);
  if (entry.notes.run) {
    const { plain, shots } = entry.notes.run;
    console.log(`  модель заново, без примеров:  класс ${plain.cls} из ${plain.n} (${p(plain.clsPct)}), повтор ${plain.recur} (${p(plain.recurPct)})`);
    console.log(`  модель заново, с примерами:   класс ${shots.cls} из ${shots.n} (${p(shots.clsPct)}), повтор ${shots.recur} (${p(shots.recurPct)})`);
    console.log(`  примеры из прошлого в подсказке: ${entry.config.notesFewShot ? 'ВКЛЮЧЕНЫ (замер лучше)' : 'выключены (замер не лучше)'}`);
  }
  for (const w of notes.wrong.slice(0, 8)) console.log(`    #${w.note}: надо ${w.want}, модель ${w.got}: ${w.text}`);
  console.log('Критик кадров (по накопленным случаям):');
  console.log(`  заметки владельца и менеджера о видимых ошибках, где критик до этого смотрел тот же план: ${critic.notes}; заметил заранее (проблема или сомнение) ${critic.caught} (${p(critic.recallPct)})`);
  console.log(`  его находки: ${critic.finds}; настоящих ${critic.real}, ложных ${critic.false}, не сверено ${critic.open}; доля настоящих среди сверенных ${p(critic.precisionPct)}`);
  for (const [k, v] of Object.entries(critic.byIssue).sort((x, y) => y[1].n - x[1].n)) console.log(`    ${k}: ${v.n} (настоящих ${v.real}, ложных ${v.false})`);
  for (const m of critic.missed.slice(0, 6)) console.log(`    пропустил: #${m.note} ${m.scene} план ${m.shot} (${Soft.className(m.cls)}): ${m.text}`);
  if (critic.notes < 10) console.log('  [случаев мало: снимки отчётов критика копятся с 25.11.2026, раньше отчёты переписывались]');
  if (entry.critic.run) {
    const { plain, hints } = entry.critic.run;
    console.log('Критик кадров на проверочных кадрах (кадр заметки «до» = ошибка есть, то же место «после» правки = ошибки нет):');
    console.log(`  без подсказки: увидел дефект на ${plain.hit} из ${plain.pos} кадров с ошибкой (${p(plain.recallPct)}), ложно на ${plain.falseAlarm} из ${plain.neg} исправленных (${p(plain.falsePct)}); не описал ${plain.undescribed}`);
    console.log(`  с подсказкой:  увидел дефект на ${hints.hit} из ${hints.pos} (${p(hints.recallPct)}), ложно на ${hints.falseAlarm} из ${hints.neg} (${p(hints.falsePct)}); не описал ${hints.undescribed}`);
    console.log(`  по классам без подсказки: ${Object.entries(plain.byCls).map(([k, v]) => `${Soft.className(k)} ${v.hit}/${v.n}`).join(', ')}`);
    console.log(`  по классам с подсказкой:  ${Object.entries(hints.byCls).map(([k, v]) => `${Soft.className(k)} ${v.hit}/${v.n}`).join(', ')}`);
    console.log(`  подсказка о прошлых ошибках: ${entry.config.criticHints ? 'ВКЛЮЧЕНА (замер лучше)' : 'выключена (замер не лучше)'}`);
  }
  await sendEvent({ stage: 'ai', status: 'done', session: who(), message: `замер моделей: разметчик заметок по словам ${p(notes.words.clsPct)}, модель ${p(notes.model.clsPct)} (меток ${notes.gold}); критик заметил заранее ${critic.caught} из ${critic.notes}, настоящих находок ${critic.real}, ложных ${critic.false}` }).catch(() => {});
}

try {
  if (!cmd || a.help) { usage(); process.exitCode = cmd ? 0 : 2; }
  else if (cmd === 'build') { const r = L.build({ grabs: a.grabs != null ? Number(a.grabs) : 40, log: (m) => console.log(m) }); if (!r.changed) console.log('набор не изменился'); }
  else if (cmd === 'stats') stats();
  else if (cmd === 'gold') gold();
  else if (cmd === 'open') open();
  else if (cmd === 'verdict') verdict();
  else if (cmd === 'eval') await evaluate();
  else if (cmd === 'similar') { for (const g of L.similarGold(rest.join(' '), { k: 6 })) console.log(`${g.sim.toFixed(2)}  #${g.note} ${g.cls}${g.recur ? '' : ' (разовая)'}: ${String(g.text).replace(/\s+/g, ' ').slice(0, 140)}`); }
  else { usage(); process.exitCode = 2; }
} catch (e) { console.error(e.message); process.exitCode = 1; }
