#!/usr/bin/env node
// Сторож локальных моделей: работает в фоне вместе со студией и сам делает то, что раньше агент запускал руками.
//   1) Критик кадров: появился или изменился ролик сцены (mp4 рядом с plan.json) или кусок фильма (mp4 в папке с film.json
//      и её подпапках pieces, preview) -> в очередь видеокарты ставится
//      проверка по плану, отчёт ложится в studio/data/ai/critic/<сцена>/<ролик>.json, итог идёт в ленту студии.
//   2) Вычитка реплик: изменились реплики в plan.json -> текстовая модель проверяет английский и темп речи,
//      отчёт: studio/data/ai/lines/<сцена>.json.
//   3) Разметка заметок для очереди «Софт» (lib/soft.mjs, studio/ENGINEER.md): каждой заметке сразу класс по словам,
//      потом текстовая модель ставит класс (предмет в руке, парит, рывок...) и «может повториться»; пишется в заметку
//      (soft.guess, by: «ИИ»), видно в студии во вкладке «Заметки» и в notes.mjs engine list --suggested.
// Агенту остаётся прочитать отчёт: node studio/bin/ai.mjs report --scene sceneN --wait 20
//
//   node studio/bin/ai-watch.mjs start            запустить в фоне (если уже работает, ничего не делает)
//   node studio/bin/ai-watch.mjs stop | status
//   node studio/bin/ai-watch.mjs focus ep6-prison,ep8-vampire --why "..." | focus --clear   критик только по этим фильмам
//   node studio/bin/ai-watch.mjs pause --why "..." [--what critic,lines,classify] [--hours N | --until 2026-11-26T08:00]
//                                                  пауза работы моделей (без --what: всё); resume [--what ...] снимает
//   node studio/bin/ai-watch.mjs review <ролик.mp4 | plan.json | ключ сцены>   поставить проверку вне очереди изменений
//   node studio/bin/ai-watch.mjs classify [id,id...]   разметить заметки моделью сейчас (без списка: все, что размечены только по словам)
//   node studio/bin/ai-watch.mjs run              работать в этом окне (так его запускает start)
// При первом запуске существующие ролики и планы запоминаются без проверки: проверяется только новое.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import crypto from 'node:crypto';
import { spawn, execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { sendEvent, readJson, writeJsonAtomic, LOGS, api } from '../lib/common.mjs';
import * as W from '../lib/aiwatch.mjs';
import * as N from '../lib/notes.mjs';
import * as Soft from '../lib/soft.mjs';
import * as Learn from '../lib/learn.mjs';
import { loadPlan } from '../lib/critic.mjs';
import * as Q from '../lib/gpuq.mjs';

const SELF = fileURLToPath(import.meta.url);
const AI = process.env.MAIZEN_AI_BIN || path.join(path.dirname(SELF), 'ai.mjs');   // MAIZEN_AI_BIN: подмена для проверки сторожа без видеокарты
const cmd = process.argv[2] || 'status';
const SCAN_MS = 30000, STABLE_MS = 75000, MAX_FAILS = 3;
const WORDS_PER_SEC = 3.6;   // быстрее этого реплику не выговорить внятно
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
fs.mkdirSync(W.AI_DIR, { recursive: true }); fs.mkdirSync(LOGS, { recursive: true });
const stampNow = () => { const d = new Date(); const p2 = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p2(d.getMonth() + 1)}-${p2(d.getDate())} ${p2(d.getHours())}:${p2(d.getMinutes())}:${p2(d.getSeconds())}`; };
// журнал в файл; в окно только когда сторож запущен руками (при start вывод и так идёт в этот же файл)
const log = (m) => { const line = `${stampNow()}  ${m}`; try { fs.appendFileSync(W.WATCH_LOG, line + '\n'); } catch { /* */ } if (cmd === 'run' && process.stdout.isTTY) console.log(line); };
const loadState = () => readJson(W.STATE_FILE, null) || { started: null, videos: {}, plans: {} };
const FORCED_FILE = W.FORCED_FILE;   // заявки «проверь это»: пишет review и ai.mjs report, читает сторож
const saveState = (s) => writeJsonAtomic(W.STATE_FILE, s);

if (cmd === 'start') {
  if (W.watcherPid()) { console.log(`сторож уже работает, pid ${W.watcherPid()}`); process.exit(0); }
  const out = fs.openSync(W.WATCH_LOG, 'a');   // сюда попадёт только то, что сторож не записал сам (падение Node)
  const child = spawn(process.execPath, [SELF, 'run'], { detached: true, windowsHide: true, stdio: ['ignore', out, out] });
  child.unref();
  console.log(`сторож запущен, pid ${child.pid}; журнал ${W.WATCH_LOG}`);
  process.exit(0);
}
if (cmd === 'stop') {
  const pid = W.watcherPid();
  if (!pid) { console.log('сторож не запущен'); process.exit(0); }
  try { execFileSync('taskkill', ['/PID', String(pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true }); } catch { /* */ }
  try { fs.rmSync(W.PID_FILE); } catch { /* */ }
  console.log(`сторож ${pid} остановлен`);
  process.exit(0);
}
if (cmd === 'status') {
  const st = readJson(W.STATUS_FILE, null);
  const P = W.pauses();
  console.log(JSON.stringify({ running: !!W.watcherPid(), pid: W.watcherPid() || null, ...(st || {}), pause: P.any ? W.pauseText(P.any) : null, criticPause: P.critic, fuse: W.fuseLast(3) }, null, 1));
  process.exit(0);
}
if (cmd === 'focus') {
  // ai-watch.mjs focus ep6-prison,ep8-vampire --why "..." : the critic looks only at these films; focus --clear: at all
  const list = process.argv.includes('--clear') ? [] : String(process.argv[3] || '').split(',').map((x) => x.trim()).filter((x) => x && !x.startsWith('--'));
  const arg = (k) => { const i = process.argv.indexOf(`--${k}`); return i > 0 ? process.argv[i + 1] : undefined; };
  const f = W.setFocus(list, { why: arg('why'), by: arg('session') || process.env.MAIZEN_SESSION || '' });
  console.log(f ? `критик смотрит только: ${f.critic.join(', ')}` : 'критик смотрит все фильмы');
  process.exit(0);
}
if (cmd === 'pause' || cmd === 'resume') {
  // пауза работы моделей: ai-watch.mjs pause --why "идёт перерисовка" [--what critic,lines,classify] [--hours N | --until 2026-11-26T08:00] [--session ИМЯ]
  // без --what на паузу встаёт всё, что делает модель (критик кадров, вычитка реплик, разметка заметок); resume снимает
  const arg = (k) => { const i = process.argv.indexOf(`--${k}`); return i > 0 ? process.argv[i + 1] : undefined; };
  const all = Object.keys(W.PAUSE_KINDS), what = arg('what') ? String(arg('what')).split(',').map((x) => x.trim()).filter(Boolean) : all;
  const bad = what.filter((k) => !all.includes(k));
  if (bad.length) { console.error(`--what: не знаю ${bad.join(', ')}; есть: ${all.join(', ')}`); process.exit(2); }
  if (cmd === 'resume') { const left = W.clearPause(what); console.log(left ? `снято: ${what.map((k) => W.PAUSE_KINDS[k]).join(', ')}; остаётся ${W.pauseText(left)}` : 'пауза моделей снята'); process.exit(0); }
  const hours = Number(arg('hours')), until = arg('until') ? new Date(arg('until')) : hours > 0 ? new Date(Date.now() + hours * 3600000) : null;
  if (until && Number.isNaN(until.getTime())) { console.error('--until: дата не разобрана (2026-11-26T08:00)'); process.exit(2); }
  if (!arg('why')) { console.error('назови причину: --why "..."'); process.exit(2); }
  const p = W.setPause(what, { until: until ? until.toISOString() : null, why: arg('why'), by: arg('session') || process.env.MAIZEN_SESSION || '' });
  console.log(W.pauseText(p));
  process.exit(0);
}
if (cmd === 'review') {
  const target = process.argv[3];
  if (!target) { console.error('укажи ролик, plan.json или ключ сцены'); process.exit(2); }
  let entry;
  if (/\.mp4$/i.test(target)) entry = { kind: 'critic', video: path.resolve(target) };
  else if (/plan\.json$/i.test(target)) entry = { kind: 'lines', plan: path.resolve(target) };
  else {
    const tg = W.targetOf(target);
    if (!tg) { console.error(`нет сцены ${target}`); process.exit(1); }
    const v = W.sceneVideos(tg.dir)[0];
    if (!v && tg.kind !== 'scene') { console.error(`у ${tg.key} нет роликов`); process.exit(1); }
    entry = v ? { kind: 'critic', video: v.file } : { kind: 'lines', plan: tg.planFile };
  }
  fs.appendFileSync(FORCED_FILE, JSON.stringify(entry) + '\n');
  console.log(`поставлено: ${entry.kind} ${entry.video || entry.plan}${W.watcherPid() ? '' : ' (сторож не запущен: node studio/bin/ai-watch.mjs start)'}`);
  process.exit(0);
}
if (cmd === 'classify') {
  const ids = String(process.argv[3] || '').split(',').map((x) => x.trim().replace(/^#/, '')).filter((x) => /^\d+$/.test(x)).map(Number);
  fs.appendFileSync(FORCED_FILE, JSON.stringify({ kind: 'soft', ids }) + '\n');
  console.log(`поставлено: разметка заметок ${ids.length ? ids.map((i) => '#' + i).join(', ') : '(все, что размечены только по словам)'}${W.watcherPid() ? '' : ' (сторож не запущен: node studio/bin/ai-watch.mjs start)'}`);
  process.exit(0);
}
if (cmd !== 'run') { console.error('команды: start | stop | status | pause --why "..." [--what critic,lines,classify] [--hours N] | resume [--what ...] | review <что> | classify [id,...] | run'); process.exit(2); }

// ------------------------------------------------------------------ run
if (W.watcherPid() && W.watcherPid() !== process.pid) { log(`уже работает другой сторож (pid ${W.watcherPid()}), выхожу`); process.exit(0); }
fs.writeFileSync(W.PID_FILE, String(process.pid));
process.on('exit', () => { try { if (Number(fs.readFileSync(W.PID_FILE, 'utf8')) === process.pid) fs.rmSync(W.PID_FILE); } catch { /* */ } });
for (const sig of ['SIGINT', 'SIGTERM', 'SIGHUP']) process.on(sig, () => process.exit(0));

const linesHash = (plan) => crypto.createHash('sha1').update(JSON.stringify((plan.lines || []).map((l) => [l.t, l.who, l.text, l.dur]))).digest('hex');
const status = { started: new Date().toISOString(), lastScan: null, pending: [], running: null, last: [] };
const writeStatus = () => writeJsonAtomic(W.STATUS_FILE, status);
const note = (text) => { status.last = [{ time: new Date().toISOString(), text }, ...status.last].slice(0, 12); writeStatus(); };
let backoffUntil = 0;

/** задачу снял предохранитель (ai.mjs, код 7: шла дольше трёх своих оценок): запись в журнал и в ленту, следующая
 *  работа модели не раньше чем через полчаса (то, что её замедлило, обычно ещё идёт). Попытка считается неудачной:
 *  после MAX_FAILS сторож эту работу больше не берёт. */
function fused(what, which) {
  backoffUntil = Date.now() + 30 * 60000;
  const msg = `${what} снята предохранителем: шла дольше трёх своих оценок (${which}); модель выгружена, следующая работа модели не раньше чем через 30 мин`;
  log(msg); note(msg);
  sendEvent({ stage: 'ai', status: 'error', message: msg, session: 'Студия: сторож моделей', source: 'agent' }).catch(() => {});
}
function runAi(args, label) {
  return new Promise((resolve) => {
    let out = '';
    const child = spawn(process.execPath, [AI, ...args], { windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'], env: { ...process.env, MAIZEN_SESSION: label } });
    child.stdout.on('data', (c) => { out += c; });
    child.stderr.on('data', (c) => { const t = String(c); if (!/ждёт видеокарту/.test(t)) fs.appendFileSync(W.WATCH_LOG, t); });
    child.on('close', (code) => resolve({ code, out }));
    child.on('error', () => resolve({ code: 127, out }));
  });
}

async function criticJob(batch, state) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'maizen-aiwatch-'));
  status.running = { kind: 'critic', what: batch.map((b) => `${b.key}: ${path.basename(b.file)}`), since: new Date().toISOString() }; writeStatus();
  log(`критик: ${batch.map((b) => b.rel).join(', ')}`);
  const r = await runAi(['look', ...batch.map((b) => b.file), '--report-dir', tmp, '--session', 'Студия: автокритик', '--max-wait', '240', '--quiet'], 'Студия: автокритик');
  status.running = null;
  if (r.code === 4 || r.code === 5) { backoffUntil = Date.now() + 10 * 60000; log(`критик отложен на 10 мин (код ${r.code}: ${r.code === 4 ? 'видеокарта занята' : 'мало ОЗУ'})`); fs.rmSync(tmp, { recursive: true, force: true }); return; }
  if (r.code === 7) fused('критик кадров', batch.map((b) => b.rel).join(', '));
  const reports = fs.readdirSync(tmp).filter((f) => f.endsWith('.json')).map((f) => readJson(path.join(tmp, f), null)).filter(Boolean);
  for (const b of batch) {
    const rec = state.videos[b.rel];
    const rep = reports.find((x) => path.resolve(x.video) === path.resolve(b.file));
    if (!rep) {
      rec.fails = (rec.fails || 0) + 1;
      log(`нет отчёта по ${b.rel} (код ${r.code}), попытка ${rec.fails} из ${MAX_FAILS}`);
      if (rec.fails >= MAX_FAILS) { rec.reviewedMtime = b.mtimeMs; rec.reviewedSize = b.size; note(`критик не смог проверить ${b.key}: ${path.basename(b.file)}`); }
      continue;
    }
    const dest = W.criticReportFile(b.key, b.file);
    const framesDir = path.join(path.dirname(dest), 'frames');
    fs.mkdirSync(framesDir, { recursive: true });
    // кадры с именем как у отчёта: у pieces/piece-01 и pieces-draft/piece-01 они не должны затирать друг друга
    const stem = path.basename(b.file, path.extname(b.file)); const own = W.videoStem(b.file);
    for (const it of rep.items) if (it.frame && fs.existsSync(it.frame)) { const to = path.join(framesDir, path.basename(it.frame).replace(stem, own)); fs.copyFileSync(it.frame, to); it.frame = to; }
    writeJsonAtomic(dest, { ...rep, scene: b.key });
    Object.assign(rec, { reviewedMtime: b.mtimeMs, reviewedSize: b.size, fails: 0, report: dest });
    const s = rep.summary;
    const firstBad = rep.items.find((x) => x.verdict === 'problem') || rep.items.find((x) => x.verdict === 'unsure');
    const msg = `автокритик ${b.key} (${path.basename(b.file)}): проблем ${s.problem}, сомнений ${s.unsure}, без замечаний ${s.ok}${firstBad ? `. Первое: план ${firstBad.shot ?? '?'}: ${firstBad.issue}` : ''}`;
    log(msg); note(msg);
    await sendEvent({ stage: 'ai', status: s.problem ? 'error' : 'done', scene: b.key, message: msg, session: 'Студия: автокритик', source: 'agent', ...(firstBad?.frame ? { image: firstBad.frame } : {}) }).catch(() => {});
  }
  fs.rmSync(tmp, { recursive: true, force: true });
}

const LINES_SYSTEM = `Ты редактор реплик детского мультфильма в стиле Minecraft. Реплики на английском, зрители 6-12 лет, герои говорят просто и живо. Проверь каждую реплику и отметь только настоящие недостатки:
- ошибка грамматики или правописания;
- фраза звучит неестественно, книжно или слишком взросло для ребёнка-героя;
- слово слишком сложное для зрителя 6-12 лет;
- смысл реплики непонятен.
Не придирайся: междометия (Whoa, Hehehe, Zzz, Aaah), короткие простые фразы, повторы для комизма, разговорные сокращения это нормально. Если реплика хорошая, ok: true.
Отвечай строго одним объектом JSON без пояснений: {"lines":[{"n":1,"ok":true,"problem":"","fix":""}]}
problem пиши по-русски одной фразой; fix это исправленная реплика целиком на английском, той же длины или короче. Запись нужна на каждую реплику.`;

async function linesJob(job, state) {
  const plan = readJson(job.plan, null);
  const rec = state.plans[job.rel] || (state.plans[job.rel] = {});
  const st = fs.statSync(job.plan);
  const lines = (plan?.lines || []).filter((l) => l && typeof l.text === 'string' && l.text.trim());
  const done = (items, model, noteText) => {
    const dest = W.linesReportFile(job.key);
    fs.mkdirSync(path.dirname(dest), { recursive: true });
    writeJsonAtomic(dest, { kind: 'lines', scene: job.key, plan: job.plan, planMtime: st.mtime.toISOString(), reviewed: new Date().toISOString(), model, lines: lines.length, summary: { issues: items.length, fast: items.filter((x) => x.kind === 'fast').length, language: items.filter((x) => x.kind === 'language').length }, items });
    Object.assign(rec, { hash: job.hash, reviewedHash: job.hash, fails: 0, report: dest });
    log(noteText); note(noteText);
    return sendEvent({ stage: 'ai', status: 'done', scene: job.key, message: noteText, session: 'Студия: вычитка реплик', source: 'agent' }).catch(() => {});
  };
  if (!lines.length) { Object.assign(rec, { hash: job.hash, reviewedHash: job.hash }); return; }
  const items = [];
  lines.forEach((l, i) => {
    const words = l.text.trim().split(/\s+/).filter((w) => /[A-Za-zА-Яа-я0-9]/.test(w)).length;
    const dur = Number(l.dur) || 0;
    if (dur > 0 && words / dur > WORDS_PER_SEC) items.push({ n: i + 1, t: l.t, who: l.who, text: l.text, kind: 'fast', problem: `слишком быстро: ${words} слов за ${dur} с (${(words / dur).toFixed(2)} слова в секунду, внятный предел ${WORDS_PER_SEC})`, fix: 'сократи реплику или дай ей больше времени' });
  });
  const promptFile = path.join(os.tmpdir(), `maizen-lines-${process.pid}.txt`);
  fs.writeFileSync(promptFile, `Реплики сцены по порядку:\n${lines.map((l, i) => `${i + 1}. ${l.who}: ${l.text}`).join('\n')}\n\nВерни JSON с записью на каждую реплику.`);
  status.running = { kind: 'lines', what: [job.key], since: new Date().toISOString() }; writeStatus();
  log(`вычитка реплик: ${job.rel} (${lines.length} реплик)`);
  const r = await runAi(['ask', '--model', 'qwen3.6-35b', '--json', '--system', LINES_SYSTEM, '--file', promptFile, '--max', String(120 * lines.length + 300), '--temp', '0.2', '--session', 'Студия: вычитка реплик', '--max-wait', '240', '--quiet'], 'Студия: вычитка реплик');
  status.running = null;
  fs.rmSync(promptFile, { force: true });
  if (r.code === 4 || r.code === 5) { backoffUntil = Date.now() + 15 * 60000; log(`вычитка отложена на 15 мин (код ${r.code}: ${r.code === 4 ? 'видеокарта занята' : 'мало ОЗУ'})`); return; }
  if (r.code === 7) fused('вычитка реплик', job.rel);
  let list = null;
  try { const m = /\{[\s\S]*\}/.exec(r.out); list = JSON.parse(m ? m[0] : r.out).lines; } catch { /* */ }
  if (!Array.isArray(list)) {
    rec.fails = (rec.fails || 0) + 1;
    log(`вычитка ${job.rel}: ответ модели не разобран (код ${r.code}), попытка ${rec.fails} из ${MAX_FAILS}`);
    if (rec.fails >= MAX_FAILS) await done(items, 'только темп речи', `вычитка реплик ${job.key}: модель не ответила, проверен только темп речи, замечаний ${items.length}`);
    return;
  }
  for (const x of list) {
    const l = lines[Number(x.n) - 1];
    if (!l || x.ok === true || !String(x.problem || '').trim()) continue;
    if (String(x.fix || '').trim() === l.text.trim()) continue;   // «исправление» совпало с исходной репликой: замечания нет
    items.push({ n: Number(x.n), t: l.t, who: l.who, text: l.text, kind: 'language', problem: String(x.problem).trim(), fix: String(x.fix || '').trim() });
  }
  items.sort((p, q) => p.n - q.n);
  await done(items, 'qwen3.6-35b', `вычитка реплик ${job.key}: реплик ${lines.length}, замечаний ${items.length}${items[0] ? `. Первое: реплика ${items[0].n} (${items[0].who}): ${items[0].problem}` : ''}`);
}

// ------------------------------------------------------------------ разметка заметок для очереди «Софт»
// Каждой заметке сразу ставится класс по словам (soft-classes.json, words), чтобы очередь и частота классов были видны
// без видеокарты; потом текстовая модель уточняет класс и «может повториться». Модель видит только текст заметки, её ответ
// проверяется по списку классов. Видимое менеджеру не называет модель: метка «ИИ».
const SOFT_BATCH = 20;
const textHash = (t) => crypto.createHash('sha1').update(String(t || '')).digest('hex').slice(0, 10);
const softForced = { all: false, ids: new Set() };   // заявки ai-watch.mjs classify: идут и во время рендера

/** классы пачкой: один запрос к серверу (одна запись файла и одно обновление окон), без сервера прямо в файл.
 *  items: [{id, guess}]; ответ: id, которые записаны */
async function patchSoftMany(items) {
  if (!items.length) return [];
  try { const r = await api('POST', '/api/notes/soft', { items }, 10000); return r.ok || []; }
  catch (e) {
    if (e.http) { log(`разметка: ${e.message}`); return []; }
    // сервер студии не отвечает: прямо в файл (сервер перечитает его при запуске или по слежке за файлом)
    try {
      const notes = N.loadNotes(); const ok = [];
      for (const it of items) { try { N.patchNote(notes, it.id, { soft: { guess: it.guess }, author: 'agent' }); ok.push(it.id); } catch { /* заметку удалили */ } }
      N.saveNotes(notes); return ok;
    } catch (e2) { log(`разметка: ${e2.message}`); return []; }
  }
}

/** заметки без класса или с изменённым текстом: класс по словам сразу */
async function softWords() {
  const items = [];
  for (const note of N.loadNotes()) {
    const of = textHash(note.text);
    if (note.soft?.guess && note.soft.guess.of === of) continue;
    items.push({ id: note.id, guess: { ...Soft.keywordGuess(note.text), of } });
  }
  const ok = await patchSoftMany(items);
  if (ok.length) log(`разметка по словам: ${ok.length} заметок`);
}

/** заметки, которые ждут модели: размечены только по словам (или текст поменялся), не больше MAX_FAILS попыток */
function softPending(state) {
  const tried = (state.soft ||= { tried: {} }).tried;
  return N.loadNotes().filter((n) => {
    const g = n.soft?.guess;
    if (!g || g.of !== textHash(n.text)) return false;   // сначала разметка по словам
    if (softForced.ids.has(Number(n.id))) return true;
    if (g.by === Soft.GUESS_BY.ai) return false;
    return (tried[n.id] || 0) < MAX_FAILS;
  }).sort((a, b) => Number(b.id) - Number(a.id));   // новые первыми
}

async function softJob(batch, state) {
  const tried = (state.soft ||= { tried: {} }).tried;
  const promptFile = path.join(os.tmpdir(), `maizen-soft-${process.pid}.txt`);
  fs.writeFileSync(promptFile, Soft.classifyPrompt(batch));
  // примеры из прошлого (проверенные заметки, похожие на эти): только если замер показал, что с ними точнее (learn/config.json)
  let examples = '';
  try { if (Learn.loadConfig().notesFewShot) examples = Learn.examplesText(Learn.examplesFor(batch)); } catch (e) { log(`примеры из прошлого: ${e.message}`); }
  status.running = { kind: 'soft', what: batch.map((n) => `#${n.id}`), since: new Date().toISOString() }; writeStatus();
  log(`разметка заметок моделью: ${batch.map((n) => '#' + n.id).join(' ')}`);
  const r = await runAi(['ask', '--model', 'qwen3.6-35b', '--json', '--system', Soft.classifySystem(examples), '--file', promptFile, '--max', String(90 * batch.length + 300), '--temp', '0.1', '--session', 'Студия: разметка заметок', '--max-wait', '240', '--quiet'], 'Студия: разметка заметок');
  status.running = null;
  fs.rmSync(promptFile, { force: true });
  if (r.code === 4 || r.code === 5) { backoffUntil = Date.now() + 15 * 60000; log(`разметка отложена на 15 мин (код ${r.code}: ${r.code === 4 ? 'видеокарта занята' : 'мало ОЗУ'})`); return; }
  if (r.code === 7) fused('разметка заметок', batch.map((n) => '#' + n.id).join(' '));
  const list = Soft.parseClassify(r.out);
  const items = [];
  for (const n of batch) {
    const x = list?.get(Number(n.id));
    softForced.ids.delete(Number(n.id));
    if (!x) { tried[n.id] = (tried[n.id] || 0) + 1; continue; }
    items.push({ id: n.id, guess: { ...x, by: Soft.GUESS_BY.ai, of: textHash(n.text) } });
  }
  const ok = new Set((await patchSoftMany(items)).map(Number));
  const done = items.filter((it) => ok.has(Number(it.id))).map((it) => { delete tried[it.id]; return { id: it.id, cls: it.guess.cls, recur: it.guess.recur }; });
  if (!list) log(`разметка: ответ модели не разобран (код ${r.code})`);
  if (!done.length) return;
  const rec = done.filter((d) => d.recur);
  const msg = `разметка заметок: ${done.length} из ${batch.length}; может повториться ${rec.length}${rec.length ? ': ' + rec.slice(0, 8).map((d) => `#${d.id} ${Soft.className(d.cls)}`).join(', ') : ''}`;
  log(msg); note(msg);
  await sendEvent({ stage: 'soft', status: 'done', message: msg, session: 'Студия: разметка заметок', source: 'agent' }).catch(() => {});
}

let learnStamp = '';
const carry = [];   // заявки «проверь это», ещё не выполненные
function scan(state, first) {
  const now = Date.now();
  const critic = [], lines = [];
  for (const tg of W.targets()) {
    const dir = tg.dir, key = tg.key;
    // (a film out of focus, data/ai/focus.json: its videos wait, unmarked, until the focus is taken off)
    if (!W.inFocus(key)) continue;
    for (const v of W.sceneVideos(dir)) {
      const rel = path.relative(path.dirname(path.dirname(SELF)), v.file).split(path.sep).join('/');
      const rec = state.videos[rel] || (state.videos[rel] = {});
      if (first && rec.reviewedMtime == null) { rec.reviewedMtime = v.mtimeMs; rec.reviewedSize = v.size; rec.baseline = true; continue; }
      const changed = rec.reviewedMtime !== v.mtimeMs || rec.reviewedSize !== v.size;
      const stable = now - v.mtimeMs > STABLE_MS && rec.seenSize === v.size;
      rec.seenSize = v.size;
      // чистовой 4K фильма (render/pieces) рисуется по одобренному черновику, а черновик критик уже проверил:
      // 12 кусков по 4K заняли бы видеокарту ещё на полтора часа. По заявке (ai.mjs report --video) проверяется и он.
      if (tg.kind === 'film' && path.basename(path.dirname(v.file)) === 'pieces') { if (changed) { rec.reviewedMtime = v.mtimeMs; rec.reviewedSize = v.size; rec.skipped = 'чистовой 4K: проверяется черновик'; } continue; }
      // превью и склейки фильма (render/preview, в том числе episodeN-draft-whole.mp4): те же кадры, что в кусках черновика;
      // 22 минуты повтора заняли бы видеокарту на час (2026-11-25)
      // весь фильм одним файлом (film-draft.mp4, film-4k.mp4 рядом с film.json): склейка тех же кусков, их критик уже смотрит
      if (tg.kind === 'film' && path.dirname(path.resolve(v.file)) === path.resolve(tg.dir) && /^film-(draft|4k)\.mp4$/i.test(v.name)) { if (changed) { rec.reviewedMtime = v.mtimeMs; rec.reviewedSize = v.size; rec.skipped = 'весь фильм: проверяются его куски'; } continue; }
      if (tg.kind === 'film' && path.basename(path.dirname(v.file)) === 'preview') { if (changed) { rec.reviewedMtime = v.mtimeMs; rec.reviewedSize = v.size; rec.skipped = 'превью или склейка: проверяются куски черновика'; } continue; }
      if (changed && stable && (rec.fails || 0) < MAX_FAILS) {
        // ролик должен совпадать по длине с plan.json: иначе это другая версия или склейка, критик по плану не сработает
        if (loadPlan(v.file)) critic.push({ ...v, rel, key }); else { rec.reviewedMtime = v.mtimeMs; rec.reviewedSize = v.size; rec.skipped = 'длительность не совпала с plan.json'; }
      }
    }
    if (tg.kind !== 'scene') continue;   // реплики фильма вычитываются по планам его сцен
    const planFile = tg.planFile;
    const plan = readJson(planFile, null);
    if (!plan) continue;
    const rel = path.relative(path.dirname(path.dirname(SELF)), planFile).split(path.sep).join('/');
    const rec = state.plans[rel] || (state.plans[rel] = {});
    const hash = linesHash(plan);
    if (first && rec.reviewedHash == null) { rec.reviewedHash = hash; rec.baseline = true; continue; }
    let mt = 0; try { mt = fs.statSync(planFile).mtimeMs; } catch { /* */ }
    if (rec.reviewedHash !== hash && now - mt > STABLE_MS && (rec.fails || 0) < MAX_FAILS) lines.push({ plan: planFile, rel, key, hash });
  }
  // поставленное вручную (ai-watch.mjs review)
  // заявки копятся в carry, пока их не выполнят: за один проход сторож делает одну работу, остальные ждут своей очереди
  try { for (const l of fs.readFileSync(FORCED_FILE, 'utf8').split('\n').filter(Boolean)) carry.push({ ...JSON.parse(l), fresh: true }); fs.rmSync(FORCED_FILE, { force: true }); } catch { /* заявок нет */ }
  // заявка classify: названные заметки размечаются моделью заново; без списка все размеченные только по словам, попытки с нуля
  for (const f of carry) if (f.kind === 'soft') { if (f.ids?.length) for (const i of f.ids) softForced.ids.add(Number(i)); else { softForced.all = true; (state.soft ||= { tried: {} }).tried = {}; } f.drop = true; }
  for (const f of carry) {
    if (f.kind === 'soft') continue;
    if (f.kind === 'critic' && fs.existsSync(f.video)) {
      const dir = path.dirname(f.video); const st = fs.statSync(f.video);
      const rel = path.relative(path.dirname(path.dirname(SELF)), f.video).split(path.sep).join('/');
      state.videos[rel] = state.videos[rel] || {};
      if (f.fresh) { state.videos[rel].fails = 0; f.fresh = false; }
      if ((state.videos[rel].fails || 0) >= MAX_FAILS) { f.drop = true; continue; }
      { const c0 = critic.find((c) => c.file === f.video); if (c0) c0.forced = true; else critic.push({ file: f.video, name: path.basename(f.video), mtimeMs: st.mtimeMs, size: st.size, rel, key: W.targetOfVideo(f.video)?.key || W.sceneKeyOf(dir), forced: true }); }
    } else if (f.kind === 'lines' && fs.existsSync(f.plan)) {
      const rel = path.relative(path.dirname(path.dirname(SELF)), f.plan).split(path.sep).join('/');
      state.plans[rel] = state.plans[rel] || {};
      if (f.fresh) { state.plans[rel].fails = 0; f.fresh = false; }
      if ((state.plans[rel].fails || 0) >= MAX_FAILS) { f.drop = true; continue; }
      if (!lines.some((l) => l.plan === f.plan)) lines.push({ plan: f.plan, rel, key: W.sceneKeyOf(path.dirname(f.plan)), hash: linesHash(readJson(f.plan, {}) || {}) });
    }
  }
  for (let i = carry.length - 1; i >= 0; i--) if (carry[i].drop || (carry[i].kind === 'critic' ? !fs.existsSync(carry[i].video) : !fs.existsSync(carry[i].plan))) carry.splice(i, 1);
  return { critic, lines };
}

const DEFER_MAX = 45 * 60000;
// рендер кусками ставит в очередь по куску: между кусками очередь на секунды пустеет, и критик занимал видеокарту
// на 10 минут посреди черновика (25.11.2026). Поэтому рендер считается идущим ещё GAP_MS после последнего билета
const GAP_MS = 5 * 60000;
let deferSince = 0, lastRender = { at: 0, label: '' };
/** рендер в очереди видеокарты (идёт, ждёт или был только что): его подпись, иначе '' */
function renderBusy() {
  try {
    const q = Q.queueState({ clean: false });
    const t = [...q.running, ...q.waiting].find((x) => x.stage !== 'ai' && !String(x.session || '').startsWith('Студия:'));
    if (t) { lastRender = { at: Date.now(), label: String(t.label || t.stage || 'рендер').slice(0, 80) }; return lastRender.label; }
    return Date.now() - lastRender.at < GAP_MS ? lastRender.label : '';
  } catch { return ''; }
}

const LEARN_EVERY = 10 * 60000;
let learnBuilt = 0;
log(`сторож запущен, pid ${process.pid}`);
let first = !fs.existsSync(W.STATE_FILE);
// the watcher's own code (this file and studio/lib): a Node process keeps the code it started with. 1 Dec 2026: the
// watcher started at 06:19:41 on a version of the critic's focus half a minute before its commit (only ep6 and ep8),
// ran for 13 hours on it, and videos 9 and 10 stood «не проверялся» while their films were staged. Between rounds (never
// in the middle of a job) a changed code starts a new watcher and this one goes.
const LIB = path.join(path.dirname(path.dirname(SELF)), 'lib');
const codeStamp = () => { try { return [SELF, ...fs.readdirSync(LIB).filter((f) => f.endsWith('.mjs')).map((f) => path.join(LIB, f))].map((f) => fs.statSync(f).mtimeMs).reduce((a, b) => Math.max(a, b), 0); } catch { return 0; } };
const CODE_AT_START = codeStamp();
for (;;) {
  const stamp = codeStamp();
  if (stamp && CODE_AT_START && stamp !== CODE_AT_START) {
    log('код сторожа изменился: запускаю новый сторож на новом коде и выхожу');
    try { if (Number(fs.readFileSync(W.PID_FILE, 'utf8')) === process.pid) fs.rmSync(W.PID_FILE); } catch { /* */ }
    const out = fs.openSync(W.WATCH_LOG, 'a');
    spawn(process.execPath, [SELF, 'run'], { detached: true, windowsHide: true, stdio: ['ignore', out, out] }).unref();
    process.exit(0);
  }
  try {
    const state = loadState();
    if (!state.started) state.started = new Date().toISOString();
    const { critic, lines } = scan(state, first);
    await softWords();
    const soft = softPending(state);
    // набор данных, на котором модели учатся (lib/learn.mjs): пересобирается, когда изменились заметки, отчёты или метки
    // (пачкой, не на каждую заметку: менеджер пишет правки одну за другой, набор пересобирается не чаще раза в LEARN_EVERY)
    try { const st = Learn.sourceStamp(); if (st !== learnStamp && Date.now() - learnBuilt >= LEARN_EVERY) { Learn.build({ log }); learnStamp = Learn.sourceStamp(); learnBuilt = Date.now(); } } catch (e) { log(`набор данных: ${e.message}`); }
    if (first) { log(`первый запуск: запомнил ${Object.keys(state.videos).length} роликов и ${Object.keys(state.plans).length} планов без проверки`); first = false; }
    saveState(state);
    status.lastScan = new Date().toISOString();
    status.pending = [...critic.map((c) => `критик: ${c.key} (${c.name})`), ...lines.map((l) => `реплики: ${l.key}`), ...(soft.length ? [`разметка заметок: ${soft.length}`] : [])];
    status.backoffUntil = backoffUntil > Date.now() ? new Date(backoffUntil).toISOString() : null;
    writeStatus();
    // идёт рендер (его билет в очереди видеокарты): критик ждёт конца, чтобы не вклиниваться между кусками фильма
    // и не удлинять черновик для владельца. Не дольше DEFER_MAX: тогда встаёт в очередь как обычно.
    const busy = renderBusy();
    // пауза критика (data/ai/pause.json): кадры не проверяются совсем, и по заявке тоже; остальное только при свободной видеокарте
    // пауза (data/ai/pause.json): что на паузе, не делается совсем, и по заявке тоже (кадры, вычитка реплик, разметка
    // заметок моделью: каждое своим флагом); пока на паузе критик (идут перерисовки), остальное только при свободной видеокарте
    const P = W.pauses(), paused = P.critic;
    status.criticPause = P.any ? W.pauseText(P.any) : null;
    const held = (p) => (P.critic && p.startsWith('критик')) || (P.lines && p.startsWith('реплики')) || (P.classify && p.startsWith('разметка'));
    if (P.any) { status.pending = status.pending.map((p) => (held(p) ? `${p}: на паузе` : p)); writeStatus(); }
    if (P.lines) lines.length = 0;
    if (P.classify) soft.length = 0;
    if (paused) {
      if (Date.now() >= backoffUntil && !busy) {
        if (lines.length) { await linesJob(lines[0], state); saveState(state); if (Date.now() >= backoffUntil) { const i = carry.findIndex((f) => f.kind === 'lines' && path.resolve(f.plan) === path.resolve(lines[0].plan)); if (i >= 0) carry.splice(i, 1); } }
        else if (soft.length) { await softJob(soft.slice(0, SOFT_BATCH), state); saveState(state); if (!softPending(state).length) softForced.all = false; }
        writeStatus();
      }
      await sleep(SCAN_MS);
      continue;
    }
    if (critic.length && busy && !deferSince) deferSince = Date.now();
    if (!critic.length || !busy) deferSince = 0;
    // заявка агента (ai.mjs report: он ждёт ответа) идёт сразу, без ожидания конца рендера
    const defer = critic.length && busy && !critic.some((c) => c.forced) && Date.now() - deferSince < DEFER_MAX;
    if (defer) { status.pending = status.pending.map((p) => (p.startsWith('критик') ? `${p}: ждёт конца рендера (${busy})` : p)); writeStatus(); }
    if (Date.now() >= backoffUntil) {
      if (critic.length && !defer) {
        const batch = [...critic.filter((x) => x.forced), ...critic.filter((x) => !x.forced)].slice(0, 6);
        await criticJob(batch, state); saveState(state);
        // выполненное убираем из заявок (если работа отложена из-за занятой карты, заявки остаются)
        if (Date.now() >= backoffUntil) for (const b of batch) { const i = carry.findIndex((f) => f.kind === 'critic' && path.resolve(f.video) === path.resolve(b.file)); if (i >= 0) carry.splice(i, 1); }
      } else if (lines.length && (!busy || lines[0].forced)) {
        // вычитка реплик это совет: пока в очереди рендер, она ждёт и не встаёт между кусками фильма (ночь 25.11.2026)
        await linesJob(lines[0], state); saveState(state);
        if (Date.now() >= backoffUntil) { const i = carry.findIndex((f) => f.kind === 'lines' && path.resolve(f.plan) === path.resolve(lines[0].plan)); if (i >= 0) carry.splice(i, 1); }
      } else if (soft.length && (!busy || softForced.all || soft.some((n) => softForced.ids.has(Number(n.id))))) {
        // разметка заметок тоже совет: ждёт конца рендера, как вычитка; заявка classify идёт сразу
        await softJob(soft.slice(0, SOFT_BATCH), state); saveState(state);
        if (!softPending(state).length) softForced.all = false;
      }
      writeStatus();
    }
  } catch (e) { log(`ошибка цикла: ${e.stack || e.message}`); }
  await sleep(SCAN_MS);
}
