#!/usr/bin/env node
// Локальные модели студии (веса: D:\maizen-models, реестр: studio/models.json).
//   node studio/bin/ai.mjs list                      что скачано и готово
//   node studio/bin/ai.mjs status                    запущена ли модель сейчас
//   node studio/bin/ai.mjs doctor                    проверка окружений (llama.cpp, ComfyUI, Kimodo и другие)
//   node studio/bin/ai.mjs ask [ключи] "вопрос"      спросить модель: очередь видеокарты, загрузка, ответ, выгрузка
//   node studio/bin/ai.mjs look <картинка|видео>...  критик кадров: что не так в кадре или ролике (каждый ролик отдельно)
//        ролик из папки сцены сверяется с её plan.json: кадр из каждого плана и что в нём задумано (--plan FILE, --no-plan)
//   node studio/bin/ai.mjs report [--scene ID] [--wait МИН]   отчёты автоматики: критик по новому ролику сцены и вычитка реплик
//        (их делает сторож bin/ai-watch.mjs сам, после каждого рендера; --wait ждёт, пока проверка нового ролика закончится)
//   node studio/bin/ai.mjs up <id> [--minutes 10]    держать модель в памяти для пачки запросов; сама выгрузится после простоя
//   node studio/bin/ai.mjs down                      выгрузить модель (освободить видеопамять и ОЗУ)
// Ключи ask/look: --model ID, --image A,B (картинки к вопросу), --file FILE (текст вопроса из файла), --system TEXT,
//   --max N (токенов ответа), --temp X, --json (ответ строго JSON), --frames N (сколько кадров брать из ролика),
//   --prompt TEXT (на что смотреть критику), --scene ID и --session ИМЯ (для ленты и очереди студии),
//   --keep (не выгружать модель после ответа), --max-wait МИН (сколько ждать видеокарту, по умолчанию 45),
//   --no-queue (мимо очереди видеокарты: только если карта точно свободна), --verbose (look: что модель увидела в каждом кадре),
//   --think (дать модели порассуждать перед ответом: медленнее, для вычитки и сложных вопросов), --force (запустить большую
//   модель, даже если свободной ОЗУ мало), --quiet.
// Коды выхода: 4 видеокарта занята дольше --max-wait; 5 мало свободной ОЗУ для этой модели.
// Видеокарта одна на все сессии (8 ГБ): ask, look и up сами встают в очередь studio/bin/gpu.mjs и ждут свободной видеопамяти.
// Сервер модели слушает только 127.0.0.1:4750, API как у OpenAI (/v1/chat/completions). Ответ идёт в stdout, служебное в stderr.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import http from 'node:http';
import { spawn, execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { STUDIO, DATA, LOGS, sendEvent, parseArgv, readJson, writeJsonAtomic, stamp, EXT } from '../lib/common.mjs';
import * as C from '../lib/critic.mjs';
import * as W from '../lib/aiwatch.mjs';
import * as Learn from '../lib/learn.mjs';

const REG = readJson(path.join(STUDIO, 'models.json'), null);
if (!REG) { console.error('нет studio/models.json'); process.exit(1); }
const ROOT = process.env.MAIZEN_MODELS_DIR || REG.root;
const LLAMA = path.join(ROOT, 'runtimes', 'llama.cpp', 'llama-server.exe');
const AI_PORT = Number(process.env.MAIZEN_AI_PORT) || 4750;
const AI_URL = `http://127.0.0.1:${AI_PORT}`;
const STATE = path.join(DATA, 'ai-server.json');
const SELF = fileURLToPath(import.meta.url);
const GPU_QUEUE = path.join(path.dirname(SELF), 'gpu.mjs');
const SERVE = REG.models.filter((m) => m.serve);
const byId = (id) => REG.models.find((m) => m.id === id);

const FLAGS = ['json', 'help', 'quiet', 'keep', 'no-queue', 'no-plan', 'verbose', 'selftest', 'think', 'force', 'all', 'hints', 'no-hints', 'no-fuse'];
const a = parseArgv(process.argv.slice(3), FLAGS);
const cmd = process.argv[2];
const say = (...x) => { if (!a.quiet) console.error(...x); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const str = (v) => (typeof v === 'string' ? v : undefined);

// ------------------------------------------------------------------ файлы моделей
function modelDir(m) { return path.join(ROOT, m.path); }
function serveFiles(m) {
  const dir = modelDir(m);
  const pick = (s, d = dir) => ({ model: path.join(d, s.model), mmproj: s.mmproj ? path.join(d, s.mmproj) : null, alt: s !== m.serve });
  const ok = (f) => fs.existsSync(f.model) && (!f.mmproj || fs.existsSync(f.mmproj));
  // fastDir: копия тех же файлов на SSD. D: это жёсткий диск: модель с него грузится минутами, а при нехватке ОЗУ
  // подкачивается рывками. Часто нужные модели лежат ещё и на SSD и берутся оттуда, если копия цела.
  if (m.serve.fastDir) {
    const fast = pick(m.serve, m.serve.fastDir);
    // копия считается целой, когда совпали и размер, и время изменения: robocopy сразу отводит под файл полный размер,
    // а время изменения проставляет в самом конце, так что недописанная копия отличается временем
    const same = (p, q) => { try { const x = fs.statSync(p), y = fs.statSync(q); return x.size === y.size && Math.abs(x.mtimeMs - y.mtimeMs) < 3000; } catch { return false; } };
    if (ok(fast) && same(fast.model, path.join(dir, m.serve.model))) return { ...fast, fast: true };
  }
  const main = pick(m.serve);
  // запасной набор файлов (например, Q8, пока Q4 ещё качается)
  if (!ok(main) && m.serve.alt && ok(pick(m.serve.alt))) return pick(m.serve.alt);
  return main;
}
function ready(m) {
  if (m.serve) {
    const f = serveFiles(m);
    if (!fs.existsSync(f.model) || (f.mmproj && !fs.existsSync(f.mmproj))) return false;
    // модель из нескольких файлов (00001-of-00003): пока рядом лежит недокачанный кусок .part, она не готова
    return !fs.readdirSync(path.dirname(f.model)).some((x) => x.endsWith('.part'));
  }
  if (Array.isArray(m.paths)) return m.paths.every((p) => ready({ path: p }));
  const dir = modelDir(m);
  if (!fs.existsSync(dir)) return false;
  const inc = path.join(dir, '.cache', 'huggingface', 'download');
  // недокачанное: .incomplete у hf download, .part у studio/tools/fetch_hf.py
  const partial = (fs.existsSync(inc) && fs.readdirSync(inc, { recursive: true }).some((f) => String(f).endsWith('.incomplete'))) || fs.readdirSync(dir, { recursive: true }).some((f) => /\.part(\.json)?$/.test(String(f)));
  const has = fs.readdirSync(dir).some((f) => !f.startsWith('.'));
  return has && !partial;
}
function pickVision() {
  const cur = state(); if (cur && cur.persistent && byId(cur.id)?.serve?.vision) return cur.id;   // модель, оставленную через up
  const m = SERVE.filter((x) => x.serve.vision && ready(x)).sort((p, q) => (p.serve.order || 9) - (q.serve.order || 9))[0];
  if (!m) throw new Error('нет скачанной модели, которая видит картинки'); return m.id;
}
function pickText() {
  const cur = state(); if (cur && cur.persistent) return cur.id;   // модель, оставленную через up
  const m = SERVE.filter(ready).sort((p, q) => (p.serve.textOrder || 9) - (q.serve.textOrder || 9))[0];
  if (!m) throw new Error('ни одна модель ещё не скачана (загрузка: D:\\maizen-models\\logs\\download.log)'); return m.id;
}

// ------------------------------------------------------------------ сервер модели
async function health() {
  try { const r = await fetch(`${AI_URL}/health`, { signal: AbortSignal.timeout(1500) }); return r.ok ? 'ok' : (r.status === 503 ? 'loading' : 'bad'); }
  catch { return 'down'; }
}
function pidAlive(pid) { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } }
function state() { const s = readJson(STATE, null); return s && pidAlive(s.pid) ? s : null; }
function touch() { const s = state(); if (s) writeJsonAtomic(STATE, { ...s, lastUsed: new Date().toISOString() }); }
async function event(status, message, extra = {}) {
  try { await sendEvent({ stage: 'ai', status, message, source: 'agent', ...(str(a.scene) ? { scene: a.scene } : {}), ...(str(a.session) ? { session: a.session } : {}), ...extra }); } catch { /* студия не обязательна */ }
}
async function down() {
  const s = state();
  if (!s) { try { fs.rmSync(STATE); } catch {} return false; }
  try { execFileSync('taskkill', ['/PID', String(s.pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true }); } catch {}
  for (let i = 0; i < 40 && pidAlive(s.pid); i++) await sleep(250);
  try { fs.rmSync(STATE); } catch {}
  await event('done', `модель ${s.id} выгружена, видеокарта свободна`, { run: `ai-${s.id}` });
  return true;
}
/**
 * Хватит ли свободной ОЗУ модели. Большая модель (60 ГБ) лежит в ОЗУ; если память занята рендером других сессий,
 * её куски читаются с диска на каждый токен: скорость падает до долей токена в секунду, а модель на десятки минут
 * занимает видеокарту. Поэтому при нехватке памяти запуск отклоняется (код выхода 5); --force запускает всё равно.
 */
function ramCheck(id) {
  const need = byId(id)?.serve?.needRam;
  const cur = state();
  if (!need || a.force || (cur && cur.id === id)) return;
  const free = os.freemem() / 2 ** 30;
  if (free >= need * 0.9) return;
  const small = SERVE.filter((x) => ready(x) && (x.serve.needRam || 0) <= free * 0.9 && x.id !== id).sort((p, q) => (q.serve.needRam || 0) - (p.serve.needRam || 0))[0];
  const e = new Error(`модели ${id} нужно около ${need} ГБ свободной ОЗУ, сейчас свободно ${free.toFixed(0)} ГБ (память занята другими задачами: рендер, Minecraft, браузер). Она будет отвечать по токену в несколько секунд. ${small ? `Возьми --model ${small.id}` : 'Подожди, пока память освободится'}, либо запусти с --force.`);
  e.exitCode = 5;
  throw e;
}
/** поднимает модель; ответ: { st, fresh } (fresh: запущена этим вызовом) */
async function up(id, { persistent = false } = {}) {
  const m = byId(id);
  if (!m || !m.serve) throw new Error(`нет модели для сервера: ${id}. Есть: ${SERVE.map((x) => x.id).join(', ')}`);
  if (!ready(m)) throw new Error(`модель ${id} ещё не скачана (см. D:\\maizen-models\\logs\\download.log); готовы: ${SERVE.filter(ready).map((x) => x.id).join(', ') || 'пока ничего'}`);
  if (!fs.existsSync(LLAMA)) throw new Error(`нет ${LLAMA}`);
  ramCheck(id);
  const cur = state();
  if (cur && cur.id === id && cur.persistent && (await health()) === 'ok') return { st: cur, fresh: false };
  if (cur) { say(`выгружаю ${cur.id}`); await down(); }
  const f = serveFiles(m);
  const s = m.serve;
  if (f.alt) say(`основной файл ${s.model} ещё не скачан, беру запасной ${path.basename(f.model)} (медленнее)`);
  // --fit (включён по умолчанию) сам раскладывает слои между видеокартой и ОЗУ; --fit-target: сколько МиБ видеопамяти оставить другим
  const args = ['-m', f.model, '--host', '127.0.0.1', '--port', String(AI_PORT), '--alias', id,
    '-c', String(s.ctx || 16384), '-t', String(s.threads || 6), '--jinja', '--no-webui', '--parallel', '1',
    '--fit-target', String(s.fitMargin ?? 1024), ...(s.args || [])];
  if (f.mmproj) args.push('--mmproj', f.mmproj);
  fs.mkdirSync(LOGS, { recursive: true });
  const logFile = path.join(LOGS, `${stamp()}-ai-${id}.log`);
  const out = fs.openSync(logFile, 'a');
  const child = spawn(LLAMA, args, { detached: true, stdio: ['ignore', out, out], windowsHide: true, cwd: path.dirname(LLAMA) });
  child.unref();
  const st = { id, pid: child.pid, port: AI_PORT, url: AI_URL, started: new Date().toISOString(), lastUsed: new Date().toISOString(), log: logFile, args, persistent, owner: process.env.MAIZEN_SESSION || str(a.session) || null };
  writeJsonAtomic(STATE, st);
  say(`запускаю ${id} (pid ${child.pid}), журнал: ${logFile}`);
  await event('start', `модель ${id}: загрузка в память`, { run: `ai-${id}` });
  const t0 = Date.now(); const limit = (s.loadMinutes || 15) * 60000;
  for (;;) {
    await sleep(1500);
    const h = await health();
    if (h === 'ok') break;
    if (!pidAlive(child.pid)) {
      const tail = fs.readFileSync(logFile, 'utf8').split(/\r?\n/).slice(-15).join('\n');
      try { fs.rmSync(STATE); } catch {}
      await event('error', `модель ${id} не запустилась`, { run: `ai-${id}` });
      throw new Error(`llama-server упал при запуске ${id}:\n${tail}`);
    }
    if (Date.now() - t0 > limit) { await down(); throw new Error(`модель ${id} не загрузилась за ${s.loadMinutes || 15} мин`); }
  }
  const sec = Math.round((Date.now() - t0) / 1000);
  await event('progress', `модель ${id} в памяти за ${sec} с`, { run: `ai-${id}` });
  say(`модель в памяти за ${sec} с`);
  return { st, fresh: true };
}

// свой POST без предела ожидания: большая модель может думать дольше 5 минут, а fetch рвёт соединение
function post(route, body) {
  return new Promise((resolve, reject) => {
    const data = Buffer.from(JSON.stringify(body));
    const req = http.request({ host: '127.0.0.1', port: AI_PORT, path: route, method: 'POST', headers: { 'content-type': 'application/json', 'content-length': data.length } }, (res) => {
      const chunks = [];
      res.on('data', (c) => chunks.push(c));
      res.on('end', () => {
        const t = Buffer.concat(chunks).toString('utf8');
        if (res.statusCode >= 300) reject(new Error(`модель ответила ${res.statusCode}: ${t.slice(0, 600)}`)); else resolve(t);
      });
    });
    req.on('error', (e) => reject(new Error(`нет связи с сервером модели: ${e.message}`)));
    req.setTimeout(0);
    req.end(data);
  });
}
function mime(f) { const e = path.extname(f).toLowerCase(); return e === '.png' ? 'image/png' : e === '.webp' ? 'image/webp' : 'image/jpeg'; }
async function chat(id, { prompt, images = [], system, max, temp, json }) {
  const m = byId(id);
  const content = images.map((img) => ({ type: 'image_url', image_url: { url: `data:${mime(img)};base64,${fs.readFileSync(img).toString('base64')}` } }));
  content.push({ type: 'text', text: prompt });
  const messages = [];
  if (system) messages.push({ role: 'system', content: system });
  messages.push({ role: 'user', content: images.length ? content : prompt });
  const body = { model: id, messages, max_tokens: Number(max) || m.serve.maxTokens || 2048, temperature: temp != null && temp !== true ? Number(temp) : (m.serve.temp ?? 0.6), ...(m.serve.sampling || {}) };
  // рассуждение вслух: по умолчанию выключено (иначе короткий лимит токенов уходит на раздумья и ответ пустой), --think включает
  const think = !!a.think;
  if (m.serve.thinking === 'qwen') body.chat_template_kwargs = { enable_thinking: think };
  else if (m.serve.thinking === 'harmony') body.chat_template_kwargs = { reasoning_effort: think ? 'high' : 'low' };
  if (think && m.serve.thinking) body.max_tokens += 6000;
  if (json) body.response_format = { type: 'json_object' };
  const t0 = Date.now();
  const j = JSON.parse(await post('/v1/chat/completions', body));
  touch();
  const msg = j.choices?.[0]?.message || {};
  const sec = (Date.now() - t0) / 1000;
  const tps = j.timings?.predicted_per_second ?? (j.usage?.completion_tokens ? j.usage.completion_tokens / sec : 0);
  say(`[${id}] вход ${j.usage?.prompt_tokens ?? '?'} токенов, ответ ${j.usage?.completion_tokens ?? '?'} за ${sec.toFixed(1)} с (${tps.toFixed(1)} ток/с)`);
  const text = (msg.content || '').trim();
  if (!text && msg.reasoning_content) say('модель потратила все токены на рассуждение: увеличь --max или убери --think');
  if (a.verbose && msg.reasoning_content) say(`рассуждение модели:
${msg.reasoning_content.trim()}
`);
  return text;
}
function promptText() {
  let p = a._.join(' ');
  if (str(a.file)) p = fs.readFileSync(a.file, 'utf8') + (p ? `\n\n${p}` : '');
  return p.trim();
}
// ------------------------------------------------------------------ очередь видеокарты
/** ask, look и up идут через studio/bin/gpu.mjs, чтобы не столкнуться с рендером и озвучкой других сессий */
function throughQueue(id, label) {
  if (a['no-queue'] || process.env.MAIZEN_GPU_TICKET || !fs.existsSync(GPU_QUEUE)) return false;
  const cur = state();
  if (cur && cur.id === id && cur.persistent) return false;   // модель оставлена в памяти (up или --keep): запрос короткий, очередь не нужна
  // модель есть, но её держит чужой разовый запуск: он выгрузит её по окончании, поэтому ждём своей очереди
  const m = byId(id);
  const q = [GPU_QUEUE, 'run', '--label', label, '--stage', 'ai', '--need-vram', String(m?.serve?.needVram ?? 4), '--max-wait', String(Number(a['max-wait']) || 45), '--no-progress'];
  if (str(a.session)) q.push('--session', a.session);
  if (str(a.scene)) q.push('--scene', a.scene);
  q.push('--', process.execPath, SELF, ...process.argv.slice(2));
  const child = spawn(process.execPath, q, { stdio: 'inherit', windowsHide: true });
  child.on('close', (code) => {
    if (code === 4) console.error('ai: видеокарта занята другими сессиями дольше срока ожидания. Продолжай без модели и скажи об этом в итоге, либо повтори позже.');
    process.exit(code ?? 1);
  });
  return true;
}
/**
 * Пока модель в памяти, наш билет очереди занимает все места: модель держит 5-6 ГБ из 8, и задача, которая стартует
 * рядом (рендер, озвучка), выдавливает её в общую память, ответ замедляется в 10 раз (видели 2026-11-24).
 * Уже идущим задачам это не мешает, новые подождут минуты, пока модель не выгрузится.
 */
async function holdWholeCard() {
  const ticket = process.env.MAIZEN_GPU_TICKET;
  if (!ticket) return;
  try {
    const q = await import('../lib/gpuq.mjs');
    const t = q.readTickets().find((x) => x.id === ticket);
    const slots = q.readConfig().slots;
    if (t && (Number(t.weight) || 1) < slots) { q.writeTicket({ ...t, weight: slots, note: 'LLM в памяти: занимает всю видеокарту' }); say(`очередь: пока модель в памяти, новые тяжёлые задачи ждут (мест ${slots})`); }
  } catch { /* очередь устроена иначе: работаем как есть */ }
}
/**
 * Предохранитель (урок 25.11.2026, 22:31: вычитка реплик шла 7 минут при оценке 53 с, держала видеокарту и память,
 * студия отвечала по 19 с, сайт упал, машина перезагрузилась). Задача модели, которая идёт дольше трёх своих оценок
 * (оценка у билета очереди видеокарты, по прошлым таким же задачам; не меньше 3 минут; без оценки 20 минут;
 * --max-run МИН задаёт предел сам), снимается: модель выгружается, в studio/data/ai/fuse.jsonl и в ленту студии идёт
 * запись, команда выходит с кодом 7. --no-fuse отключает (ручной долгий вопрос к большой модели).
 */
async function armFuse(id) {
  if (a['no-fuse']) return () => {};
  const ticket = process.env.MAIZEN_GPU_TICKET || null;
  let est = null;
  try { if (ticket) { const q = await import('../lib/gpuq.mjs'); est = q.readTickets().find((x) => x.id === ticket)?.estimate?.seconds ?? null; } } catch { /* очередь устроена иначе: предел без оценки */ }
  const limit = Number(a['max-run']) > 0 ? Number(a['max-run']) * 60 : W.fuseLimit(est);
  const t0 = Date.now();
  const timer = setTimeout(async () => {
    const ran = Math.round((Date.now() - t0) / 1000);
    const msg = `предохранитель: задача модели ${id} (${cmd}) идёт ${ran} с при ${est ? `оценке ${Math.round(est)} с` : 'неизвестной оценке'}, предел ${Math.round(limit)} с: снимаю её и выгружаю модель`;
    console.error(`ai: ${msg}`);
    W.fuseRecord({ model: id, cmd, session: str(a.session) || process.env.MAIZEN_SESSION || null, scene: str(a.scene) || null, ticket, estimate: est, limit: Math.round(limit), ran });
    try { await event('error', msg, { run: `ai-${id}` }); } catch { /* студия не обязательна */ }
    try { await down(); } catch { /* модель уже ушла */ }
    process.exit(7);
  }, limit * 1000);
  return () => clearTimeout(timer);
}
/** загрузка, работа, выгрузка (если модель подняли здесь и нет --keep) */
async function withModel(id, fn) {
  await holdWholeCard();
  const disarm = await armFuse(id);
  try {
    const { fresh } = await up(id, { persistent: !!a.keep });
    try { return await fn(); }
    finally { if (fresh && !a.keep) { await down(); say('модель выгружена'); } }
  } finally { disarm(); }
}

// ------------------------------------------------------------------ команды
try {
  if (cmd === 'list') {
    const rows = REG.models.map((m) => ({ id: m.id, готова: ready(m) ? 'да' : 'нет', 'ai.mjs': m.serve ? (m.serve.vision ? 'текст и картинки' : 'текст') : '', ГБ: m.sizeGB, зачем: m.role }));
    if (a.json) console.log(JSON.stringify(rows)); else console.table(rows);
  } else if (cmd === 'doctor') {
    // проверка окружений: есть ли файл, импортируются ли библиотеки, видит ли torch видеокарту
    const rows = [];
    for (const r of REG.runtimes || []) {
      let ok = false, note = '';
      if (r.file) { ok = fs.existsSync(path.join(ROOT, r.file)); note = ok ? 'есть' : 'нет файла'; }
      else {
        const py = path.join(ROOT, r.python);
        if (!fs.existsSync(py)) note = 'окружение не установлено';
        else {
          try {
            note = execFileSync(py, ['-c', `import ${r.imports}; import torch; print('torch', torch.__version__, 'cuda', torch.cuda.is_available())`], { timeout: 180000, stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true, env: { ...process.env, HF_HOME: path.join(ROOT, '.hf-home') } }).toString().trim().split(/\r?\n/).pop();
            ok = /cuda True/.test(note);
          } catch (e) { note = String(e.stderr || e.message).trim().split(/\r?\n/).pop().slice(0, 110); }
        }
      }
      rows.push({ окружение: r.id, готово: ok ? 'да' : 'нет', проверка: note, зачем: r.for });
    }
    if (a.json) console.log(JSON.stringify(rows)); else console.table(rows);
  } else if (cmd === 'status') {
    const s = state(); const h = await health();
    console.log(JSON.stringify({ running: s ? s.id : null, health: h, url: s ? `${AI_URL}/v1` : null, pid: s?.pid ?? null, lastUsed: s?.lastUsed ?? null, log: s?.log ?? null, ready: REG.models.filter(ready).map((m) => m.id) }, null, 2));
  } else if (cmd === 'down') {
    console.log((await down()) ? 'модель выгружена' : 'сервер модели не запущен');
  } else if (cmd === 'up') {
    const id = a._[0] || pickText();
    const minutes = Math.max(1, Number(a.minutes) || 10);
    ramCheck(id);
    if (!throughQueue(id, `LLM ${id}: держать в памяти`)) {
      await up(id, { persistent: true });
      // сторож: выгрузит модель после простоя, чтобы забытая модель не держала видеокарту
      spawn(process.execPath, [SELF, '_watch', '--minutes', String(minutes)], { detached: true, stdio: 'ignore', windowsHide: true }).unref();
      console.log(`${id} ${AI_URL}/v1  (выгрузится сама после ${minutes} мин простоя; сразу: node studio/bin/ai.mjs down)`);
    }
  } else if (cmd === '_watch') {
    const limit = Math.max(1, Number(a.minutes) || 10) * 60000;
    const mine = state();
    for (;;) {
      await sleep(20000);
      const s = state();
      if (!s || !mine || s.pid !== mine.pid) break;
      let busy = false;
      try { const r = await fetch(`${AI_URL}/slots`, { signal: AbortSignal.timeout(3000) }); busy = (await r.json()).some((x) => x.is_processing); } catch { /* */ }
      if (busy) { touch(); continue; }
      if (Date.now() - Date.parse(s.lastUsed || s.started) > limit) { await down(); break; }
    }
  } else if (cmd === 'ask') {
    const images = str(a.image) ? a.image.split(',').map((s) => s.trim()).filter(Boolean) : [];
    for (const f of images) if (!fs.existsSync(f)) throw new Error(`нет файла: ${f}`);
    const prompt = promptText();
    if (!prompt) throw new Error('пустой вопрос');
    const id = str(a.model) || (images.length ? pickVision() : pickText());
    if (images.length && !byId(id)?.serve?.vision) throw new Error(`модель ${id} не видит картинки`);
    ramCheck(id);
    if (!throughQueue(id, `LLM ${id}: вопрос`)) {
      const text = await withModel(id, () => chat(id, { prompt, images, system: str(a.system), max: a.max, temp: a.temp, json: !!a.json }));
      console.log(text);
    }
  } else if (cmd === 'learn') {
    // как модели учатся: набор данных и замер (bin/learn.mjs; ai.mjs learn eval = learn.mjs eval)
    const r = spawn(process.execPath, [path.join(path.dirname(SELF), 'learn.mjs'), ...process.argv.slice(3)], { stdio: 'inherit', windowsHide: true });
    await new Promise((res) => r.on('close', (code) => { process.exitCode = code ?? 1; res(); }));
  } else if (cmd === 'report') {
    // Отчёты автоматики (их пишет bin/ai-watch.mjs): критик кадров по роликам сцены или кускам фильма и вычитка реплик.
    // на паузе и кадры, и реплики (ai-watch.mjs pause: идут перерисовки): отчёт только читается, сторож ради него не
    // поднимается (его поднимает студия при запуске или координатор; иначе чтение отчёта возвращало остановленного
    // сторожа посреди перерисовок)
    const P = W.pauses();
    if (!W.watcherPid()) {
      if (P.critic && P.lines) say(`сторож моделей не работает, и отчёт его не поднимает: ${W.pauseText(P.any)}`);
      else { spawn(process.execPath, [path.join(path.dirname(SELF), 'ai-watch.mjs'), 'start'], { detached: true, stdio: 'ignore', windowsHide: true }).unref(); say('сторож моделей не работал, запускаю'); }
    }
    const key = str(a.scene) || (str(a.video) ? (W.targetOfVideo(a.video)?.key) : a._[0]);
    const fmtLines = (r) => !r ? 'вычитка реплик: ещё не делалась' : `вычитка реплик${r.fresh ? '' : ' (план с тех пор менялся, отчёт устарел)'}: реплик ${r.lines}, замечаний ${r.summary.issues}${r.items.map((x) => `\n- реплика ${x.n} (${x.who}, ${x.t} с) «${x.text}»: ${x.problem}${x.fix ? `\n    исправление: ${x.fix}` : ''}`).join('')}`;
    const criticLine = (c) => !c ? 'не проверялся' : `${c.fresh ? '' : 'устарел: '}проблем ${c.summary.problem}, сомнений ${c.summary.unsure}, без замечаний ${c.summary.ok}`;
    if (!key) {
      const rows = W.targets().map((t) => W.sceneReport(t.key)).filter((r) => r && (r.videos.length || r.lines)).map((r) => ({
        цель: r.key, ролик: r.newest?.name || '', критик: !r.newest ? 'ролика нет' : criticLine(r.critic),
        реплики: r.kind !== 'scene' ? '' : !r.lines ? 'не проверялись' : `${r.lines.fresh ? '' : 'устарел: '}замечаний ${r.lines.summary.issues}`,
      }));
      if (a.json) console.log(JSON.stringify(rows)); else console.table(rows);
    } else {
      let r = W.sceneReport(key);
      if (!r) throw new Error(`нет цели ${key}: нужна папка с plan.json (сцена) или film.json (фильм); список: node studio/bin/ai.mjs report`);
      // у фильма проверяются куски: весь фильм одним файлом (film-draft.mp4, film-4k.mp4) и превью — склейки тех же кусков,
      // их проверка заняла бы видеокарту больше чем на час (25.11.2026). Явный --video по-прежнему проверяет что угодно
      const own = (rep) => (rep.kind !== 'film' ? rep.videos : rep.videos.filter((v) => !/^film-(draft|4k)\.mp4$/i.test(v.name) && path.basename(path.dirname(v.file)) !== 'preview'));
      const pick = (rep) => (str(a.video) ? rep.videos.filter((v) => path.resolve(v.file) === path.resolve(a.video)) : a.all ? own(rep) : own(rep).slice(0, 1));
      const ask = (entry) => fs.appendFileSync(W.FORCED_FILE, JSON.stringify(entry) + '\n');
      // пауза критика (ai-watch.mjs pause): проверка кадров не ставится и не ждётся; что уже проверено, показывается
      const paused = P.critic;
      if (P.any) say(`${W.pauseText(P.any)}. ${[paused ? 'Кадры сейчас не проверяются' : '', P.lines ? 'реплики не вычитываются' : ''].filter(Boolean).join(', ')}: работай без этого отчёта и скажи об этом в итоге`);
      // нет свежего отчёта: заявка сторожу (старые ролики он сам не трогает)
      for (const v of pick(r)) if (!v.critic?.fresh && !paused) ask({ kind: 'critic', video: v.file });
      if (r.kind === 'scene' && !r.lines?.fresh && !P.lines) ask({ kind: 'lines', plan: r.planFile });
      const waitMs = (Number(a.wait) > 0 ? Number(a.wait) : 0) * 60000; const t0 = Date.now(); let told = 0;
      while (waitMs && !paused && pick(r).some((v) => !v.critic?.fresh) && Date.now() - t0 < waitMs) {
        if (Date.now() - told > 60000) { say(`жду критика по ${pick(r).filter((v) => !v.critic?.fresh).map((v) => v.name).join(', ')} (${Math.round((Date.now() - t0) / 1000)} с): проверка стоит в очереди видеокарты`); told = Date.now(); }
        await sleep(5000);
        r = W.sceneReport(key);
      }
      if (a.json) console.log(JSON.stringify({ target: r.key, kind: r.kind, videos: pick(r).map((v) => ({ file: v.file, critic: v.critic })), lines: r.lines }));
      else {
        if (!r.videos.length) console.log(`== ${r.key}: роликов нет`);
        for (const v of pick(r)) {
          console.log(`== ${r.key}, ролик ${v.name}`);
          console.log(!v.critic ? (paused ? `критик кадров: на паузе, этот ролик не проверялся` : 'критик кадров: ещё не проверял этот ролик (заявка поставлена; повтори с --wait 20)') : `критик кадров${v.critic.fresh ? '' : paused ? ' (ролик с тех пор изменился, отчёт устарел; критик на паузе, новой проверки не будет)' : ' (ролик с тех пор изменился, отчёт устарел; новая проверка в очереди)'}:\n${v.critic.text.replace(/^== .*\n/, '')}`);
          // движение против референсов (процессор, без видеокарты; посчитанное лежит рядом с отчётом критика)
          console.log(W.motionText(W.motionReport(r.key, v, { compute: !a['no-motion'] })));
        }
        if (r.kind === 'scene') console.log(fmtLines(r.lines));
        else if (!a.all && r.videos.length > 1) console.log(`у ${r.key} ещё ${r.videos.length - 1} роликов (${r.videos.slice(1).map((v) => `${v.name}: ${criticLine(v.critic)}`).join('; ')}). Все сразу: --all`);
      }
    }
  } else if (cmd === 'look') {
    if (!a._.length) throw new Error('укажи картинку или видео');
    for (const f of a._) if (!fs.existsSync(f)) throw new Error(`нет файла: ${f}`);
    const id = str(a.model) || pickVision();
    if (!byId(id)?.serve?.vision) throw new Error(`модель ${id} не видит картинки`);
    ramCheck(id);
    if (!throughQueue(id, `критик кадров: ${a._.map((f) => path.basename(f)).join(', ').slice(0, 80)}`)) {
      const limit = Number(a.frames) > 0 ? Math.max(2, Math.min(48, Number(a.frames))) : 0;   // 0: по плану все планы, без плана 8 кадров
      const extra = str(a.prompt);
      const videos = a._.filter((f) => EXT.video.has(path.extname(f).toLowerCase()));
      const stills = a._.filter((f) => !videos.includes(f)).slice(0, 16);
      await withModel(id, async () => {
        // Пачка кадров: модель описывает картинки, не зная плана; сверку с планом делают правила в коде
        // (studio/lib/critic.mjs). Так модель не пересказывает план вместо картинки и не цепляется к синонимам.
        // Что зрители уже находили в этой серии (lib/learn.mjs criticHints): подставляется в запрос, только если замер
        // показал, что с этим критик ловит больше и не врёт чаще (learn/config.json criticHints; --hints включает для пробы)
        const hintOn = !!a.hints || (!a['no-hints'] && Learn.loadConfig().criticHints);
        const hints = new Map();
        const extraOf = (plan) => {
          if (!hintOn) return extra;
          const key = plan?.file ? W.sceneKeyOf(path.dirname(plan.file)) : '';
          if (!hints.has(key)) { let h = ''; try { h = Learn.criticHints(key); } catch { /* набора ещё нет */ } hints.set(key, h); }
          return [extra, hints.get(key)].filter(Boolean).join('. ');
        };
        const judge = async (part, plan, verdicts, raw) => {
          const ask1 = () => chat(id, { prompt: C.describePrompt(part), images: part.map((f) => f.file), system: C.describeSystem(plan, extraOf(plan)), max: a.max || 260 * part.length + 200, temp: a.temp ?? 0.1, json: true });
          let d1;
          // сервер модели пропал посреди проверки (видели 2026-11-24: ECONNRESET на 3-м ролике из 6): поднимаем заново и повторяем пачку один раз
          try { d1 = await ask1(); } catch (e) {
            if (!/нет связи с сервером/.test(e.message)) throw e;
            say(`сервер модели пропал (${e.message}), поднимаю заново и повторяю пачку`);
            await up(id, { persistent: !!a.keep });
            d1 = await ask1();
          }
          const descs = C.parseDescriptions(d1, part);
          if (!descs) { raw.push(d1); return; }
          // Модель описала не все кадры пачки (набор данных 25.11.2026: в 3 пачках из 4 она ответила про один кадр из
          // восьми, и 164 из 260 «сомнений» критика были «модель не описала этот кадр»). Недостающие кадры спрашиваем
          // ещё раз, по четыре; что не описано и со второго раза, остаётся сомнением.
          const lost = descs.map((d, i) => (d.missing ? i : -1)).filter((i) => i >= 0);
          for (let k = 0; k < lost.length; k += 4) {
            const idx = lost.slice(k, k + 4), sub = idx.map((i) => part[i]);
            try {
              const d2 = await chat(id, { prompt: C.describePrompt(sub), images: sub.map((f) => f.file), system: C.describeSystem(plan, extraOf(plan)), max: a.max || 260 * sub.length + 200, temp: a.temp ?? 0.1, json: true });
              const again = C.parseDescriptions(d2, sub);
              if (again) idx.forEach((i, j) => { if (!again[j].missing) descs[i] = again[j]; });
            } catch (e) { say(`повтор недостающих кадров не вышел: ${e.message}`); }
          }
          if (lost.length) say(`модель описала не все кадры пачки: ${lost.length} из ${part.length} спрошены ещё раз, без описания осталось ${descs.filter((d) => d.missing).length}`);
          verdicts.push(...C.judge(part, descs, plan));
        };
        let reportN = 0;
        const review = async (title, frames, plan, image, video) => {
          const verdicts = [], raw = [];
          for (let i = 0; i < frames.length; i += C.BATCH) await judge(frames.slice(i, i + C.BATCH), plan, verdicts, raw);
          const rep = C.formatReport(title, verdicts, raw, { verbose: !!a.verbose });
          const miss = plan ? C.missingLooks(plan) : [];
          if (miss.length) rep.text += `\nНет внешности ролей ${miss.join(', ')} в studio/critic-cast.json: этих персонажей критик не узнаёт. Допиши их.`;
          // --report-dir: отчёт в JSON и кадры с замечаниями (для автокритика студии, bin/ai-watch.mjs)
          if (str(a['report-dir']) && video) {
            const dir = a['report-dir']; const stem = path.basename(video, path.extname(video));
            fs.mkdirSync(path.join(dir, 'frames'), { recursive: true });
            const items = verdicts.map((v) => {
              let frame = null;
              if (v.verdict !== 'ok' && v.frame.file && fs.existsSync(v.frame.file)) {
                frame = path.join(dir, 'frames', `${stem}-p${String(v.frame.shot ?? 0).padStart(3, '0')}-${Math.round((v.frame.t || 0) * 10)}.jpg`);
                fs.copyFileSync(v.frame.file, frame);
              }
              return { shot: v.frame.shot ?? null, t: v.frame.t ?? null, verdict: v.verdict, issue: v.issue, fix: v.fix, see: v.see, intent: v.frame.intent || '', frame };
            });
            const st = fs.statSync(video);
            writeJsonAtomic(path.join(dir, `${String(++reportN).padStart(2, '0')}-${stem}.json`), {
              kind: 'critic', video: path.resolve(video), videoMtime: st.mtime.toISOString(), videoSize: st.size, plan: plan?.file || null, shots: plan?.shots.length ?? null,
              reviewed: new Date().toISOString(), model: id, summary: { problem: items.filter((x) => x.verdict === 'problem').length, unsure: items.filter((x) => x.verdict === 'unsure').length, ok: items.filter((x) => x.verdict === 'ok').length },
              items, raw, text: rep.text,
            });
          }
          await event('done', `критик кадров, ${title}: ${rep.summary}`, image ? { image } : {});
          console.log(rep.text + '\n');
        };
        for (const v of videos) {
          const plan = a['no-plan'] ? null : C.loadPlan(v, str(a.plan));
          if (plan && !plan.fits) say(`внимание: план ${plan.file} длится ${plan.total.toFixed(1)} с, ролик ${plan.videoDur.toFixed(1)} с; времена планов могут не совпасть`);
          const miss = plan ? C.missingLooks(plan) : [];
          if (miss.length) say(`внимание: нет внешности ролей ${miss.join(', ')} в studio/critic-cast.json: этих персонажей критик не проверяет`);
          const fr = C.pickFrames(v, plan, a.selftest ? 8 : limit);
          if (a.selftest) {
            // самопроверка: половине кадров подставлен чужой план, критик должен это заметить
            if (!plan) throw new Error('самопроверке нужен ролик с plan.json');
            try {
              const test = C.makeSelfTest(plan, fr.frames);
              const vv = [], raw = [];
              await judge(test, plan, vv, raw);
              console.log(vv.length ? `== самопроверка критика на ${path.basename(v)}\n${C.selfTestReport(vv)}\n` : `ответ не JSON:\n${raw.join('\n')}`);
            } finally { fs.rmSync(fr.dir, { recursive: true, force: true }); }
            continue;
          }
          try { await review(`${path.basename(v)}${plan ? ` (по плану ${path.basename(path.dirname(plan.file))}/${path.basename(plan.file)}, планов ${plan.shots.length}, кадров ${fr.frames.length})` : ` (плана нет, кадры через равные промежутки: ${fr.frames.length})`}`, fr.frames, plan, null, v); }
          finally { fs.rmSync(fr.dir, { recursive: true, force: true }); }
        }
        if (stills.length) await review(stills.map((f) => path.basename(f)).join(', ').slice(0, 120), stills.map((f) => ({ file: f, label: path.basename(f) })), null, stills[0]);
      });
    }
  } else {
    console.log(fs.readFileSync(SELF, 'utf8').split('\n').slice(1, 22).map((l) => l.replace(/^\/\/ ?/, '')).join('\n'));
    process.exit(cmd && cmd !== 'help' && cmd !== '--help' ? 2 : 0);
  }
} catch (e) {
  console.error(`ai: ${e.message}`);
  process.exit(e.exitCode || 1);
}
