// Выпуски — первый экран сайта проверки и вкладки «Готовое» (просьба владельца 26.11.2026: «визуал непонятный, куча
// сцен и приложений; нужно чётко: готовятся 2 выпуска — какие, как называются, что я сейчас проверяю»). По каждому
// выпуску (studio/releases.json): название для человека и YouTube (titles.json, вариант A), длина, одна строка «что нужно
// от вас сейчас», «одобрено N из M», сцены по порядку сюжета с названиями из сценария и статусом для человека (ждёт вас,
// одобрено, нужны правки, правится) и полоса шагов выпуска: Сценарий → Анимация → Ваша проверка → Голоса → Финал →
// Монтаж → Проверка монтажа → Выпуск (сделано, сейчас, дальше). Решения и правки идут прежним путём (/api/review,
// /api/notes): здесь только то, что показать.
import fs from 'node:fs';
import path from 'node:path';
import { execFile } from 'node:child_process';
import { STUDIO, PROJECT, SERIES, DATA, readJson } from './common.mjs';
import { pipelineState } from './pipeline.mjs';
import { filmReview, voicesState, animationFinal, montageReview } from './review.mjs';
import { finalDrawn } from './finalpieces.mjs';
import { readHistory } from './gpuq.mjs';
import { joinState, currentVideo } from './join.mjs';
import { openaiDown } from './oaicheck.mjs';
import { loadRoles } from './roles.mjs';

/**
 * Готовность выпуска в процентах из настоящих состояний (дополнение владельца 26.11.2026): веса шагов — сценарий 5,
 * анимация нарисована 35 × доля нарисованных сцен, сцены проверены аниматором 15 × доля, проверка владельца 5 × доля
 * одобренных сцен, голоса 10 × доля реплик с дублем, подгонка и финал 10 × доля, монтаж 15, проверка монтажа 3, выпуск 2.
 */
const WEIGHTS = { script: 5, drawn: 35, checked: 15, review: 5, voices: 10, final: 10, montage: 15, montage_ok: 3, release: 2 };
const DRAWN = new Set(['waiting', 'approved', 'changes', 'unchecked']), CHECKED = new Set(['waiting', 'approved']);
const hhmm = (ms) => new Date(ms).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
/** когда, по сроку аниматоров фильма, всё будет у владельца: самый поздний открытый срок их сессий (null — сроков нет) */
function animatorsEta(film, now = Date.now()) {
  let roles; try { roles = loadRoles(); } catch { return null; }
  const names = Object.entries(roles.sessions || {}).filter(([, s]) => s.role === 'animator' && (s.scope || []).some((g) => g.startsWith(`series/${film}/`))).map(([n]) => n);
  const d = readJson(path.join(DATA, 'deadlines.json'), {}) || {};
  const ends = names.map((n) => d[n]).filter((x) => x && !x.done).map((x) => Date.parse(x.deadline || x.until)).filter((t) => Number.isFinite(t) && t > now);
  return ends.length ? Math.max(...ends) : null;
}
const heavyCache = new Map();
function heavyOf(film) {
  const hit = heavyCache.get(film);
  if (hit && Date.now() - hit.at < 20000) return hit.v;
  let v = { lines: 0, voiced: 0 }; try { v = voicesState(film); } catch { /* */ }
  let fin = { accepted: false }; try { fin = animationFinal(film); } catch { /* */ }
  let pieces = null; try { pieces = finalDrawn(film); } catch { pieces = null; }
  let finEst = null; try { finEst = finalEstimate(film, pieces, v); } catch { finEst = null; }
  let mr = { state: 'none' }; try { mr = montageReview(film); } catch { /* */ }
  let fr = null; try { fr = filmReview(film); } catch { /* */ }
  const out = { v, fin, pieces, mr, fr, finEst };
  heavyCache.set(film, { at: Date.now(), v: out });
  return out;
}
/**
 * Сколько ещё займёт финал, по замерам очереди. Координатор 26.11.2026: «финал ~36 мин» стоял постоянной (3 мин на
 * кусок), а проба инженера студии на куске 2 дала 6,4 мин на 121 с фильма 1920x1080; весь эп.1 — около 70 мин.
 * Фильм из кусков (план фильма): кадры ненарисованных кусков × секунд на кадр финала этого размера. Секунды на кадр —
 * медиана последних шести замеров первого найденного вида:
 *   1) куски финала (этап final, «кусок K из N»): время куска / его кадры;
 *   2) пробы финала куска («проба финала куска K … WxH»): кадры куска берутся из плана фильма;
 *   3) рендеры того же размера с раскладкой кэша, от 1000 кадров к рисованию: время / кадры к рисованию.
 * Замеров нет — прикидка 0,12 с на кадр.
 * Фильм из частей (пляж): части уже в размере финала, финал — подгонка частей по дублям и сборка. Все реплики с
 * дублями — подгонять нечего, только сборка (~1 мин). Иначе прежняя прикидка ~10 мин: сколько частей перерисует
 * подгонка, заранее не известно.
 * { sec, how }
 */
function finalEstimate(film, pieces, v) {
  const hist = readHistory().filter((h) => h.code === 0 && h.seconds > 0);
  const med = (xs) => { const s = [...xs].sort((a, b) => a - b); return s.length ? s[Math.floor((s.length - 1) / 2)] : null; };
  if (pieces?.total) {
    const size = pieces.size || '1920x1080';
    const kind = [
      ['куски финала', hist.filter((h) => h.stage === 'final' && h.plan?.size === size && /кусок \d+ из \d+/.test(h.label || '') && h.plan.frames > 0).map((h) => h.seconds / h.plan.frames)],
      ['пробы финала куска', hist.filter((h) => new RegExp(`проба финала куска \\d+.*${size}`).test(h.label || '')).map((h) => { const k = Number(/куска (\d+)/.exec(h.label)[1]); const fr = pieces.pieceFrames?.[k - 1]; return fr ? h.seconds / fr : null; }).filter(Boolean)],
      [`рендеры ${size}`, hist.filter((h) => h.plan?.size === size && h.plan.todoFrames >= 1000).map((h) => h.seconds / h.plan.todoFrames)],
    ].find(([, xs]) => xs.length);
    const rate = kind ? med(kind[1].slice(-6)) : 0.12;
    return { sec: pieces.leftFrames * rate, how: kind ? `${rate.toFixed(3)} с на кадр ${size} по ${Math.min(6, kind[1].length)} ${kind[0]}` : 'прикидка 0,12 с на кадр: замеров нет' };
  }
  if (v?.lines && v.voiced >= v.lines) return { sec: 60, how: 'все реплики с дублями: только сборка частей' };
  return null;   // сколько частей перерисует подгонка, заранее не известно: прежняя прикидка
}
/** длительность для человека: ~7 мин, ~1 ч 13 мин */
const longText = (sec) => { const m = Math.max(1, Math.round(sec / 60)); return m < 90 ? `~${m} мин` : `~${Math.floor(m / 60)} ч${m % 60 ? ` ${m % 60} мин` : ''}`; };
/** сбросить запомненное (после решения: процент и «ждёт вас» сразу новые) */
export function releasesTouched() { heavyCache.clear(); }
/**
 * Автозапуск студии установлен: есть ли сама задача планировщика «Maizen Studio» (studio/tools/autostart.ps1 -Install).
 * Проверка идёт в фоне и сервер не держит; до первого ответа — null (пункт не показывается).
 * - Задачи нет: перепроверка раз в 30 секунд. Пункт «Разрешить автозапуск» уходит из «Ждёт тебя» в первую минуту после
 *   установки (координатор 26.11.2026: раньше «нет» помнилось 10 минут, и пункт висел после установки).
 * - Задача есть: перепроверка раз в 10 минут.
 */
let autoCache = { at: 0, v: null, busy: false };
export function autostartInstalled() {
  if (process.platform !== 'win32') return null;
  if (!autoCache.busy && Date.now() - autoCache.at > (autoCache.v === true ? 600000 : 30000)) {
    autoCache.busy = true;
    execFile('schtasks', ['/Query', '/TN', 'Maizen Studio'], { windowsHide: true, timeout: 10000 }, (err) => {
      // вышел с кодом не 0 — задачи нет; не запустился или не уложился в 10 с — неизвестно (пункт не показывается)
      const v = !err ? true : typeof err.code === 'number' && !err.killed ? false : null;
      autoCache = { at: Date.now(), v, busy: false };
    });
  }
  return autoCache.v;
}

const CONFIG = path.join(STUDIO, 'releases.json');
const STEPS = [
  { id: 'script', name: 'Сценарий', from: ['script'] },
  { id: 'animation', name: 'Анимация', from: ['animation'] },
  { id: 'review', name: 'Ваша проверка', from: ['animation_ok'] },
  { id: 'voices', name: 'Голоса', from: ['voices'] },
  { id: 'final', name: 'Финал', from: ['final'] },
  { id: 'montage', name: 'Монтаж', from: ['montage'] },
  { id: 'montage_ok', name: 'Проверка монтажа', from: ['montage_ok'] },
  { id: 'release', name: 'Выпуск', from: ['release'] },
];
const mmss = (t) => `${Math.floor(t / 60)}:${String(Math.round(t % 60)).padStart(2, '0')}`;
const plural = (n, one, few, many) => { const a = Math.abs(n) % 100, b = a % 10; return a > 10 && a < 20 ? many : b > 1 && b < 5 ? few : b === 1 ? one : many; };

/** названия сцен из сценария: у частей пляжа — заголовки «## part12 «Акула»» в series/<фильм>/script/*.md */
const titleCache = new Map();
function scriptTitles(film) {
  const dir = path.join(SERIES, film, 'script');
  let stamp = '';
  try { stamp = fs.readdirSync(dir).map((f) => `${f}:${fs.statSync(path.join(dir, f)).mtimeMs}`).join('|'); } catch { return {}; }
  const hit = titleCache.get(film);
  if (hit && hit.stamp === stamp) return hit.map;
  const map = {};
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.md'))) {
    for (const m of fs.readFileSync(path.join(dir, f), 'utf8').matchAll(/^#{1,3}\s+([\w-]+)\s+«([^»]+)»/gmu)) if (!map[m[1]]) map[m[1]] = m[2];
  }
  titleCache.set(film, { stamp, map });
  return map;
}

function youtubeTitle(file) {
  const j = readJson(path.join(PROJECT, file || ''), null);
  const a = (j?.pairs || []).find((p) => p.id === 'A') || j?.pairs?.[0];
  return a?.title ? String(a.title).replace(/\s+-\s+Minecraft Animation.*$/i, '') : null;
}

/** статус сцены для человека */
function statusOf(s) {
  if (s.state === 'approved') return { status: 'approved', statusRu: s.withNotes ? 'одобрено с правками' : 'одобрено' };
  if (s.state === 'waiting') return { status: 'waiting', statusRu: 'ждёт вас' };
  if (s.state === 'changes') return { status: 'changes', statusRu: 'нужны правки: правится' };
  return { status: 'work', statusRu: 'правится' };
}

let pipeCache = { at: 0, v: null };
function pipeline() {
  if (Date.now() - pipeCache.at > 30000) { try { pipeCache = { at: Date.now(), v: pipelineState() }; } catch { pipeCache = { at: Date.now(), v: null }; } }
  return pipeCache.v;
}

/**
 * Выпуски для первого экрана. films: { [фильм]: [сцены sceneReviews с watch] } (сервер берёт их из того же, что
 * отдаёт сайту); videoUrl(id): адрес ролика по id ролика сайта (сцена пляжа, кусок черновика эп.1).
 */
/**
 * «Ждёт тебя» (просьба владельца 26.11.2026): только то, что ждёт решения или действия человека, по одному пункту —
 * черновик выпуска целиком, монтаж выпуска на одобрение и (владельцу) его собственные дела: пополнить счёт OpenAI,
 * разрешить автозапуск студии. Ничего поштучного и технического. Пусто — что будет следующим и около какого времени.
 */
export function waitingFor(releases, { owner = false } = {}) {
  const items = [];
  for (const r of releases || []) {
    if (r.montageWaiting) items.push({ kind: 'montage', ep: r.id, title: `Монтаж «${r.title}» — посмотреть и одобрить`, sub: `выпуск готов на ${r.percent}%`, button: 'Смотреть монтаж' });
    if (r.draftReady) items.push({ kind: 'draft', ep: r.id, title: `Черновик анимации «${r.title}» — посмотреть картинку и одобрить`, sub: `${r.lengthText}, сцен ${r.total}; выпуск готов на ${r.percent}%`, button: 'Смотреть черновик целиком' });
  }
  if (owner) {
    try { if (openaiDown()) items.push({ kind: 'openai', title: 'Пополнить счёт OpenAI — проверка кадров стоит', sub: 'platform.openai.com → Billing; после пополнения проверка кадров пойдёт сама', button: null }); } catch { /* */ }
    try { if (autostartInstalled() === false) items.push({ kind: 'autostart', title: 'Разрешить автозапуск студии', sub: 'после перезагрузки компьютера студия поднимется сама; скажите координатору «разрешаю автозапуск»', button: null }); } catch { /* */ }
  }
  let next = null;
  if (!items.length) {
    const cand = (releases || []).filter((r) => !r.draftReady && !r.montageWaiting && r.approved < r.total).sort((a, b) => (Date.parse(a.eta || 0) || Infinity) - (Date.parse(b.eta || 0) || Infinity));
    const r = cand[0];
    if (r) next = `черновик анимации «${r.title}» целиком${r.eta ? ` около ${hhmm(Date.parse(r.eta))}` : `, когда аниматоры проверят ${r.inWork} ${plural(r.inWork, 'сцену', 'сцены', 'сцен')}`}`;
  }
  return { items, count: items.length, next };
}

export function releasesBody({ films = {}, videoUrl = () => null, now = Date.now() } = {}) {
  const cfg = readJson(CONFIG, null)?.releases || [];
  const pipe = pipeline();
  return cfg.map((r) => {
    const raw = films[r.id] || [];
    const titles = scriptTitles(r.id);
    const scenes = raw.map((s, i) => {
      const dur = Math.max(0, (Number(s.t1) || 0) - (Number(s.t0) || 0));
      // где смотреть: часть пляжа — свой ролик с начала; сцена эп.1 — кусок черновика с её секунды
      const watchId = s.watch?.id || (videoUrl(s.key) ? s.key : null);
      const t = s.watch ? Number(s.watch.t) || 0 : 0;
      const url = watchId ? videoUrl(watchId) : null;
      return {
        n: i + 1, id: s.id, key: s.key, title: titles[s.id] || (s.title && s.title !== s.id ? s.title : `Сцена ${i + 1}`), code: s.id,
        dur: Math.round(dur * 10) / 10, durText: mmss(dur), ...statusOf(s), stateRu: s.stateRu,
        watch: url ? { id: watchId, url, t, end: t + dur } : null,
      };
    });
    // ---- готовность и «что осталось» (из настоящих состояний)
    const states = raw.map((s) => s.state), n = states.length || 1;
    const drawnShare = states.filter((x) => DRAWN.has(x)).length / n, checkedShare = states.filter((x) => CHECKED.has(x)).length / n;
    const approvedShare = states.filter((x) => x === 'approved').length / n;
    // (голоса, финал, куски, монтаж и сборка читают планы и ролики с диска: раз в 20 секунд на фильм, сайт спрашивает чаще)
    const { v, fin, pieces, mr, fr, finEst } = heavyOf(r.id);
    const finalShare = fin.accepted ? 1 : pieces?.total ? pieces.drawn / pieces.total : 0;
    const pipeOf = (id) => pipe?.films?.find((f) => f.id === r.id)?.steps?.find((x) => x.id === id)?.state || 'wait';
    const montageDone = mr.state !== 'none' && !mr.early, montageOk = mr.state === 'approved', released = pipeOf('release') === 'done' && pipeOf('montage_ok') === 'done';
    const share = { script: pipeOf('script') === 'done' ? 1 : 0, drawn: drawnShare, checked: checkedShare, review: approvedShare, voices: v.lines ? v.voiced / v.lines : 0, final: finalShare, montage: montageDone ? 1 : 0, montage_ok: montageOk ? 1 : 0, release: released ? 1 : 0 };
    const percent = Math.round(Object.entries(WEIGHTS).reduce((a, [k, w]) => a + w * (share[k] || 0), 0));
    const inWork = raw.filter((s) => !CHECKED.has(s.state)).length;
    // черновик целиком ждёт владельца: все сцены проверены аниматорами, фильм собран из нынешних роликов сцен, не всё одобрено
    const draftReady = raw.length > 0 && !inWork && !!fr?.draftFresh && approvedShare < 1;
    const left = [];
    // сборка черновика из частей упала (lib/join.mjs, data/join.json; координатор 26.11.2026: пляж падал с 19:58 молча):
    // видно первым шагом, пока новая сборка не выйдет; кому передано — там же
    // (ролик фильма новее падения — его собрали после, руками или build-film.sh: падение уже не держит)
    let joinFail = null; try { const js = joinState(r.id); if (js && !js.ok && !((currentVideo(r.id)?.mtimeMs || 0) > Date.parse(js.at))) joinFail = { at: js.at, error: js.error, session: js.session || null }; } catch { /* */ }
    if (joinFail) left.push(`сборка черновика не вышла в ${hhmm(Date.parse(joinFail.at))}: ${String(joinFail.error || '').slice(0, 140)}${joinFail.session ? `; передано ${joinFail.session}` : ''}`);
    if (inWork) left.push(`${inWork} ${plural(inWork, 'сцена правится', 'сцены правятся', 'сцен правятся')}`);
    if (approvedShare < 1) left.push('ваша проверка черновика');
    if (v.lines > v.voiced) left.push(`голоса (${v.lines - v.voiced} ${plural(v.lines - v.voiced, 'реплика', 'реплики', 'реплик')})`);
    if (!fin.accepted) left.push(finEst ? `финал ${longText(finEst.sec)}` : 'финал ~10 мин');
    if (!montageDone) left.push('монтаж ~2 ч');
    if (!montageOk) left.push('проверка монтажа');
    if (!released) left.push('выпуск');
    const eta = animatorsEta(r.id);
    const count = (st) => scenes.filter((x) => x.status === st).length;
    const waiting = scenes.filter((x) => x.status === 'waiting' && x.watch), work = count('work') + count('changes'), approved = count('approved');
    const waitMin = Math.max(1, Math.round(waiting.reduce((a, x) => a + x.dur, 0) / 60));
    const seconds = scenes.reduce((a, x) => a + x.dur, 0);
    void waitMin;
    const montageWaiting = mr.state === 'waiting' && !mr.early;
    // Что будет после одобрения черновика, говорит состояние фильма, а не общий порядок (слово владельца 27.11.2026:
    // «что мне нужно сейчас делать?»; у пляжа стояло «голоса заказываются сами», а дубли были у всех 325 реплик).
    const voicesReady = v.lines > 0 && v.voiced >= v.lines;
    const after = voicesReady
      ? { line: 'После одобрения монтаж соберётся сам, потом вы его посмотрите; правки картинки аниматоры вносят без нового одобрения.', notes: 'все сцены «с правками»: голоса уже готовы, монтаж соберётся сам; правки картинки вносятся без нового одобрения' }
      : { line: 'После одобрения голоса заказываются сами, по одной сцене; правки картинки аниматоры вносят без нового одобрения.', notes: 'все сцены «с правками»: голоса заказываются сразу, правки картинки вносятся без нового одобрения' };
    let need;
    if (montageWaiting) need = 'Посмотрите монтаж выпуска и одобрите';
    else if (draftReady) need = `Посмотрите черновик целиком (${mmss(seconds)}) и одобрите`;
    else if (joinFail && !inWork) need = `Черновик целиком не собрался: ${String(joinFail.error || '').slice(0, 140)}. ${joinFail.session ? `Передано ${joinFail.session}; ` : ''}позовём, когда соберётся`;
    else if (scenes.length && approved === scenes.length) need = voicesReady ? 'Черновик одобрен: голоса готовы, дальше монтаж; на его проверку позовём' : 'Черновик одобрен: дальше голоса и финал, на проверку монтажа позовём';
    else need = `Сейчас от вас ничего: аниматоры правят и проверяют ${inWork || scenes.length - approved} ${plural(inWork || scenes.length - approved, 'сцену', 'сцены', 'сцен')}; позовём, когда черновик соберётся целиком${eta ? `, около ${hhmm(eta)}` : ''}`;
    // ролик черновика целиком и монтажа (для просмотра): фильм из частей — сборка, эпизод — film-draft.mp4
    // (черновик фильма одним планом первым: под id эпизода может лежать старый ролик нескольких сцен, у эп.1 — трёх)
    const draftId = videoUrl(`${r.id}-film`) ? `${r.id}-film` : videoUrl(r.id) ? r.id : null;
    const draft = draftReady && draftId ? { id: draftId, url: videoUrl(draftId) } : null;
    const montage = montageWaiting && mr.draft ? { id: r.id, montage: true } : null;
    // шаги выпуска по конвейеру (lib/pipeline.mjs): сделано, сейчас, дальше
    const pf = pipe?.films?.find((f) => f.id === r.id);
    const st = (id) => pf?.steps?.find((x) => x.id === id)?.state || 'wait';
    const steps = STEPS.map((x) => {
      const s = st(x.from[0]);
      let state = s === 'done' ? 'done' : s === 'now' || s === 'begun' ? 'now' : 'next';
      if (x.id === 'review') state = approved === scenes.length && scenes.length ? 'done' : waiting.length || approved ? 'now' : state;
      if (x.id === 'release' && st('montage_ok') !== 'done') state = 'next';   // файлы публикации готовят заранее: это ещё не выпуск
      // голоса: шаг показывает факт (дубли реплик по планам, review.mjs voicesState), а не «всё после текущего шага — дальше»
      if (x.id === 'voices' && v.lines > 0 && v.voiced > 0) {
        if (voicesReady) return { id: x.id, name: x.name, state: 'done', stateRu: `готовы, ${v.voiced} из ${v.lines}` };
        return { id: x.id, name: x.name, state, stateRu: `${state === 'now' ? 'сейчас, ' : ''}${v.voiced} из ${v.lines}` };
      }
      return { id: x.id, name: x.name, state, stateRu: { done: 'сделано', now: 'сейчас', next: 'дальше' }[state] };
    });
    return { id: r.id, title: r.title, youtube: youtubeTitle(r.titles), seconds: Math.round(seconds), lengthText: mmss(seconds), need, total: scenes.length, approved, waiting: waiting.length, work, inWork, due: r.due || null, steps, scenes,
      percent, left: left.length ? `осталось: ${left.join(' → ')}` : 'готово', draftReady, draft, montageWaiting, montage, joinFail, voices: { lines: v.lines || 0, voiced: v.voiced || 0, ready: voicesReady }, after, eta: eta ? new Date(eta).toISOString() : null };
  });
}
