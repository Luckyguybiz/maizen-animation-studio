// Подгонка одной сцены по дублям сама (список инженера 26.11.2026, п. 11, Р7: повторных одобрений после дублей 0, ходов
// аниматора на подгонку 0). Голоса сцены готовы (bin/scene-voices.mjs), и студия сама пересобирает план сцены под длины
// дублей тем же инструментом, что аниматор: у эпизода 1 stagekit.mjs строит план сцены по её сценарию (длина плана по
// дублю), film.py собирает из планов сцен план фильма render/film.json. Потом сверка постановки (lib/review.mjs, по битам
// сценария): та же — одобрение сцены держится само, повторного решения нет; другая — сцена ждёт решения заново, событие
// аниматору с причиной. Черновик изменённых кусков студия перерисует сама и без 10 минут тишины плана (lib/rerender.mjs
// planFilmDue: план фильма записала подгонка студии). Сцена или фильм удержаны сессией (rerender.mjs hold): подгонка
// ждёт, сервер повторит её сам, когда удержание снято.
//   data/scenefit.json   { films: { <фильм>: { scene, at, filmMtime } }, pending: { "<фильм>/<сцена>": { since, why } } }
//   data/scenefit.jsonl  журнал подгонок: время, длина сцены до и после, планов до и после, одобрение сохранено или нет
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { DATA, SERIES, PROJECT, readJson, writeJsonAtomic, statSafe } from './common.mjs';
import { sceneReviews, beatStaging, stagingDiff } from './review.mjs';
import { holds } from './rerender.mjs';

export const FIT_FILE = path.join(DATA, 'scenefit.json');
export const FIT_LOG = path.join(DATA, 'scenefit.jsonl');
const LOCK = path.join(DATA, 'scenefit.lock');

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const hhmm = (iso) => { const d = new Date(iso); return Number.isFinite(d.getTime()) ? `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}` : '?'; };
const alive = (pid) => { try { process.kill(pid, 0); return true; } catch (e) { return e.code === 'EPERM'; } };

/** чем фильм пересобирается под дубли; null — у фильма нет пересборки (stagekit.mjs знает только эпизод 1) */
export function toolsOf(ep) {
  const film = path.join(SERIES, ep, 'render', 'film.json'), order = readJson(path.join(SERIES, ep, 'episode.json'), null)?.order;
  const stagekit = path.join(SERIES, 'tools', 'stagekit.mjs'), filmpy = path.join(SERIES, 'tools', 'film.py');
  if (ep !== 'episode1' || !statSafe(film) || !Array.isArray(order) || !fs.existsSync(stagekit) || !fs.existsSync(filmpy)) return null;
  return { film, order, stagekit, filmpy };
}

function load() { const s = readJson(FIT_FILE, null) || {}; return { films: s.films || {}, pending: s.pending || {} }; }
function save(s) { fs.mkdirSync(DATA, { recursive: true }); writeJsonAtomic(FIT_FILE, s); }
export function pendingFits() { return load().pending; }
/** последняя подгонка студии по фильму: { scene, at, filmMtime } (по filmMtime rerender видит, что план записала она) */
export function lastFit(ep) { return load().films[ep] || null; }

function run(cmd, args) {
  return new Promise((res) => {
    let out = '';
    const child = spawn(cmd, args, { cwd: PROJECT, windowsHide: true, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } });
    const timer = setTimeout(() => { try { child.kill(); } catch { /* */ } }, 10 * 60000);
    child.stdout.on('data', (d) => { out += d; }); child.stderr.on('data', (d) => { out += d; });
    child.on('error', (e) => { clearTimeout(timer); res({ code: -1, out: `${out}\n${e.message}` }); });
    child.on('close', (code) => { clearTimeout(timer); res({ code, out }); });
  });
}
// причина отказа инструмента: строка ошибки Node (Error: ...) или последняя строка трассы Python, иначе хвост вывода
const tailOf = (s) => {
  const L = String(s || '').split('\n').map((x) => x.trim()).filter(Boolean);
  if (L.some((x) => x.startsWith('Traceback'))) return L.slice(-1).join('').slice(0, 300);
  const i = L.findIndex((x) => /^\w*(Error|Exception):/.test(x));
  return (i >= 0 ? L.slice(i, i + 1) : L.slice(-3)).join(' / ').slice(0, 300);
};

/** сцена фильма сейчас: решение, отпечатки, длина, планов, план сцены (кусок плана фильма) */
function sceneNow(ep, scene, film) {
  const sr = sceneReviews(ep).scenes.find((x) => x.id === scene) || null;
  const plan = readJson(film, null), sc = plan?._scenes?.find((x) => x.id === scene) || null;
  return { sr, plan, sc, dur: sc ? Math.round((sc.t1 - sc.t0) * 10) / 10 : null, shots: sc ? sc.shot1 - sc.shot0 + 1 : null };
}

/**
 * Пересобрать план сцены под дубли и сверить постановку. { ok, pending?, skip?, why?, carried, approvedBefore,
 * approvedAfter, staging: [отличия постановки до и после пересборки], before: {dur, shots}, after: {dur, shots}, ms }
 */
export async function refitScene(ep, scene, { by = 'студия: подгонка по дублям' } = {}) {
  const t = toolsOf(ep);
  if (!t) return { ep, scene, ok: false, skip: true, why: `у ${ep} нет пересборки плана по дублям (stagekit.mjs и film.py есть только у эпизода 1)` };
  const item = t.order.find((x) => x.replace(/^old:/, '') === scene);
  if (!item) return { ep, scene, ok: false, why: `сцены ${scene} нет в series/${ep}/episode.json` };
  const key = `${ep}/${scene}`;
  // удержание сессией: план сцены или фильма сейчас правят руками, подгонка ждёт (сервер повторит сам)
  const h = holds(), held = h[key] || h[ep];
  if (held) {
    const s = load(); s.pending[key] = { since: s.pending[key]?.since || new Date().toISOString(), why: `удерживает ${held.session || 'сессия'} до ${hhmm(held.until)}` }; save(s);
    return finish({ ep, scene, ok: false, pending: true, why: s.pending[key].why });
  }
  // одна подгонка за раз: film.py пишет общий план фильма
  for (let i = 0; ; i++) {
    try { fs.mkdirSync(DATA, { recursive: true }); fs.writeFileSync(LOCK, JSON.stringify({ pid: process.pid, key, at: new Date().toISOString() }), { flag: 'wx' }); break; }
    catch {
      const l = readJson(LOCK, null);
      if (!l || !alive(l.pid) || Date.now() - Date.parse(l.at) > 15 * 60000) { try { fs.rmSync(LOCK, { force: true }); } catch { /* */ } continue; }
      if (i > 300) return finish({ ep, scene, ok: false, why: `другая подгонка (${l.key}) идёт дольше 5 минут` });
      await sleep(1000);
    }
  }
  const t0 = Date.now();
  try {
    // план фильма только что записан (аниматор собирает его сам): подождать, чтобы два film.py не писали его разом
    // (записала его прошлая подгонка студии: ждать незачем, подгонки идут по одной под замком)
    const ours = Math.abs((Number(load().films[ep]?.filmMtime) || 0) - (statSafe(t.film)?.mtimeMs || 0)) < 1500;
    for (let i = 0; !ours && i < 6 && Date.now() - (statSafe(t.film)?.mtimeMs || 0) < 20000; i++) await sleep(5000);
    const before = sceneNow(ep, scene, t.film);
    const size = before.plan?.width && before.plan?.height ? `${before.plan.width}x${before.plan.height}` : '1920x1080';
    const steps = [];
    if (!item.startsWith('old:')) steps.push(['stagekit.mjs', process.execPath, ['--no-warnings', t.stagekit, scene]]);
    steps.push(['film.py', 'python', [t.filmpy, '--size', size]]);
    for (const [name, cmd, args] of steps) {
      const r = await run(cmd, args);
      if (r.code !== 0) return finish({ ep, scene, ok: false, why: `${name} не собрал план (код ${r.code}): ${tailOf(r.out)}`, ms: Date.now() - t0 });
    }
    const after = sceneNow(ep, scene, t.film);
    const diff = before.sc && after.sc ? stagingDiff(beatStaging(before.plan, before.sc), beatStaging(after.plan, after.sc)) : ['сцены нет в плане фильма'];
    const res = {
      ep, scene, ok: true, ms: Date.now() - t0, by,
      changed: before.sr?.print !== after.sr?.print,
      approvedBefore: !!before.sr?.approved, approvedAfter: !!after.sr?.approved, carried: !!(before.sr?.approved && after.sr?.approved),
      fitted: !!after.sr?.fitted, staging: diff, voiced: after.sr?.voiced || null,
      before: { dur: before.dur, shots: before.shots }, after: { dur: after.dur, shots: after.shots }, state: after.sr?.state || null, stateRu: after.sr?.stateRu || null,
    };
    const s = load();
    s.films[ep] = { scene, at: new Date().toISOString(), filmMtime: statSafe(t.film)?.mtimeMs || 0 };
    delete s.pending[key];
    save(s);
    return finish(res);
  } finally {
    try { if (readJson(LOCK, null)?.pid === process.pid) fs.rmSync(LOCK, { force: true }); } catch { /* */ }
  }
}

function finish(res) {
  try { fs.mkdirSync(DATA, { recursive: true }); fs.appendFileSync(FIT_LOG, JSON.stringify({ at: new Date().toISOString(), ...res }) + '\n'); } catch { /* журнал не обязателен */ }
  return res;
}

/** отложенная подгонка, которую пора повторить: удержания сцены и фильма больше нет */
export function duePending() {
  const p = load().pending, h = holds();
  for (const [key, x] of Object.entries(p)) { const ep = key.split('/')[0]; if (!h[key] && !h[ep]) return { key, ep, scene: key.split('/')[1], ...x }; }
  return null;
}

/** журнал подгонок с момента since (мс): для вкладки «Скорость» */
export function fitRuns(since = 0) {
  try { return fs.readFileSync(FIT_LOG, 'utf8').trim().split('\n').map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter((x) => x && Date.parse(x.at) >= since); } catch { return []; }
}

/** одна строка о подгонке для ленты и аниматора */
export function fitLine(r) {
  const key = `${r.ep}/${r.scene}`;
  if (r.skip) return `${key}: ${r.why}`;
  if (r.pending) return `${key}: подгонка плана под дубли ждёт: ${r.why}; студия повторит сама`;
  if (!r.ok) return `${key}: план под дубли не пересобран: ${r.why}. Руками: node series/tools/stagekit.mjs ${r.scene} и python series/tools/film.py --size 1920x1080`;
  const len = `длина ${r.before.dur} -> ${r.after.dur} с, планов ${r.before.shots} -> ${r.after.shots}`;
  const v = r.voiced?.lines ? `, дубли ${r.voiced.voiced} из ${r.voiced.lines}` : '';
  if (!r.changed) return `${key}: план сцены уже по дублям (${len}${v}): подгонять нечего`;
  if (r.carried) return `${key}: студия сама подогнала план сцены под дубли (${len}${v}, ${(r.ms / 1000).toFixed(0)} с): постановка та же, одобрение сохранено; черновик изменённых кусков студия перерисует сама`;
  if (r.approvedBefore) return `${key}: план сцены пересобран под дубли (${len}${v}), но постановка изменилась (${r.staging.slice(0, 3).join('; ') || 'не по битам сценария'}): одобрение устарело, сцена ждёт решения заново`;
  return `${key}: план сцены пересобран под дубли (${len}${v}); сцена: ${r.stateRu || r.state || 'без решения'}`;
}
