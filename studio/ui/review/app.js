// Страница проверки роликов: менеджер (через вход по коду) и владелец (локально) смотрят ролики, пишут правки
// к месту в ролике и видят, кто сейчас работает. Один файл на две страницы: login.html и index.html.
// Данные: GET /api/site раз в 5 секунд. Страница живёт под строгой CSP: никаких innerHTML со стилями,
// позиции на шкале ставятся через el.style (CSSOM), это CSP не запрещает.

const $ = (id) => document.getElementById(id);

/** элемент: h('div', {class, onclick, title, ...}, дети...). Строки становятся текстом, null пропускается. */
function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k.startsWith('on')) el.addEventListener(k.slice(2), v);
    else if (k === 'style') Object.assign(el.style, v);
    else el.setAttribute(k, v === true ? '' : String(v));
  }
  for (const kid of kids.flat(3)) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid instanceof Node ? kid : document.createTextNode(String(kid)));
  }
  return el;
}

const store = {
  get(k) { try { return localStorage.getItem(k); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch { /* личный режим: живём без памяти */ } },
};

// ---------- слова и числа
const plural = (n, one, few, many) => { const a = Math.abs(n) % 100, b = a % 10; return a > 10 && a < 20 ? many : b === 1 ? one : b >= 2 && b <= 4 ? few : many; };
const pad = (n) => String(n).padStart(2, '0');
/** место в ролике: 0:07, 12:05, 1:02:03 */
export function fmtT(sec) {
  const s = Math.max(0, Math.floor(Number(sec) || 0));
  const hh = Math.floor(s / 3600), mm = Math.floor((s % 3600) / 60), ss = s % 60;
  return hh ? `${hh}:${pad(mm)}:${pad(ss)}` : `${mm}:${pad(ss)}`;
}
/** длина словами: 41 с, 8 мин 12 с */
export function fmtDur(sec) {
  const s = Math.round(Number(sec) || 0);
  if (!s) return '';
  if (s < 60) return `${s} с`;
  const m = Math.floor(s / 60), r = s % 60;
  return r ? `${m} мин ${r} с` : `${m} мин`;
}
const MONTHS = ['января', 'февраля', 'марта', 'апреля', 'мая', 'июня', 'июля', 'августа', 'сентября', 'октября', 'ноября', 'декабря'];
/** когда: сегодня в 14:20, вчера в 9:05, 22 ноября */
export function when(iso, now = new Date()) {
  const d = new Date(iso);
  if (!iso || Number.isNaN(d.getTime())) return '';
  const day = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime();
  const diff = Math.round((day(now) - day(d)) / 86400000);
  const hm = `${d.getHours()}:${pad(d.getMinutes())}`;
  if (diff === 0) return `сегодня в ${hm}`;
  if (diff === 1) return `вчера в ${hm}`;
  return `${d.getDate()} ${MONTHS[d.getMonth()]}${d.getFullYear() !== now.getFullYear() ? ' ' + d.getFullYear() : ''}`;
}
/** как давно: только что, 5 мин назад, 2 ч назад, дальше дата */
export function ago(iso, now = Date.now()) {
  const t = Date.parse(iso);
  if (!Number.isFinite(t)) return '';
  const m = Math.floor((now - t) / 60000);
  if (m < 1) return 'только что';
  if (m < 60) return `${m} мин назад`;
  if (m < 24 * 60) return `${Math.floor(m / 60)} ч назад`;
  return when(iso, new Date(now));
}
const minutesWords = (min) => { const m = Math.max(0, Math.round(min)); return m >= 60 ? `${Math.floor(m / 60)} ч ${m % 60} мин` : `${m} мин`; };
const r3 = (x) => Math.round(Number(x) * 1000) / 1000;

/** сколько тишины от автора закрывает пачку правок (как SETTLE_MS в studio/lib/notes.mjs) */
const BATCH_MS = 3 * 60000;
const STATUS = { open: 'открыта', in_progress: 'в работе', fixed: 'исправлена: проверьте', verified: 'проверена' };
const STATUS_CHIP = { open: 'red', in_progress: 'yellow', fixed: 'green', verified: 'grey' };
const WORKER_STATE = { busy: 'работает', waiting: 'ждёт видеокарту', quiet: 'тихо', idle: 'между задачами', none: 'пока ничего не сообщала', error: 'ошибка' };
const STEP_STATE = { done: 'готово', active: 'в работе', warn: 'нужно внимание', todo: 'ещё не начато' };

// ---------- чистая логика (её же проверяет node по образцу данных)

/** название части фильма без повторов: «Сцена s12 Погоня», «Сцена 1», «Пляж: part12» */
export function partLabel(part) {
  const short = String(part.scene || '').split('/').pop();
  const title = String(part.title || '').trim();
  if (!title || title === short) return `Сцена ${short}`;
  if (/^сцена/i.test(title) || title.includes(short)) return title;
  return `Сцена ${short} ${title}`;
}

/** ролик с картой сцен: фильм (части или клипы монтажа) и кусок черновика эпизода (сцены куска) */
const byParts = (v) => v.kind === 'film' || (v.kind === 'piece' && Array.isArray(v.parts) && v.parts.length > 0);

/** куда ляжет правка, написанная в момент t ролика v (по договору с сервером) */
export function placeAt(v, t) {
  t = Math.max(0, Number(t) || 0);
  if (byParts(v)) {
    const part = (v.parts || []).find((p) => t >= p.start - 1e-6 && t < p.start + p.dur + 1e-6);
    if (part) return { scene: part.scene, time: r3(Math.max(0, t - part.start) + (part.at || 0)), episodeTime: r3(t), part };   // at: клип монтажа начинается не с начала части
    return { scene: v.id, time: r3(t), episodeTime: r3(t), part: null };
  }
  const shots = v.shots || [];
  const shot = shots.find((s) => t >= s.start - 1e-6 && t < s.start + s.dur) || (shots.length ? shots[shots.length - 1] : null);
  return { scene: v.id, time: r3(t), ...(shot ? { shot: shot.n } : {}) };
}

/** то же место словами: что показать человеку */
export function placeWords(v, t) {
  const p = placeAt(v, t);
  if (byParts(v)) return p.part ? `${partLabel(p.part)}, ${fmtT(p.time)}` : fmtT(t);
  return p.shot != null ? `План ${p.shot}, ${fmtT(t)}` : fmtT(t);
}

/** правки ролика с местом на его шкале, по времени; правки без времени в конце.
 *  У фильма, части которого перерисованы после сборки (partsStale), частей нет: правки к его сценам (partScenes) идут
 *  без места на шкале (lost), а правки к самому фильму стоят по времени в ролике. */
export function notesFor(v, notes) {
  const out = [];
  if (byParts(v)) {
    const parts = new Map(), lost = new Map();
    for (const p of v.parts || []) { if (!parts.has(p.scene)) parts.set(p.scene, []); parts.get(p.scene).push(p); }
    for (const p of v.partScenes || []) if (!lost.has(p.scene)) lost.set(p.scene, p);
    for (const n of notes || []) {
      // часть может стоять в монтаже несколькими клипами (at: её время в начале клипа): берётся клип, куда попадает время
      // правки; место вырезано из монтажа: правка остаётся у части без места на шкале
      const list = parts.get(n.scene);
      const part = list ? (n.time == null ? list[0] : list.find((p) => n.time >= (p.at || 0) - 1e-6 && n.time < (p.at || 0) + (p.dur || Infinity) + 1e-6) || (list.length === 1 && !list[0].at ? list[0] : null)) : null;
      if (part) out.push({ n, part, at: n.time == null ? null : part.start + Math.min(Math.max(0, n.time - (part.at || 0)), part.dur || Infinity) });
      else if (list) out.push({ n, part: null, lost: { scene: n.scene, title: list[0].title }, at: null });
      else if (n.scene === v.id) out.push({ n, part: null, at: n.time ?? n.episodeTime ?? null });
      else if (lost.has(n.scene)) out.push({ n, part: null, lost: lost.get(n.scene), at: null });
    }
  } else {
    for (const n of notes || []) if (n.scene === v.id) out.push({ n, part: null, at: n.time ?? null });
  }
  return out.sort((a, b) => (a.at == null) - (b.at == null) || (a.at ?? 0) - (b.at ?? 0) || (Number(a.n.id) || 0) - (Number(b.n.id) || 0));
}

/** общие правки: без сцены или к сцене, ролика которой в списке нет. Без этой строки их на сайте не было бы видно. Новые сверху. */
export function generalNotes(videos, notes) {
  const taken = new Set();
  for (const v of videos || []) {
    taken.add(v.id);
    for (const p of v.parts || []) taken.add(p.scene);
    for (const p of v.partScenes || []) taken.add(p.scene);
  }
  return (notes || []).filter((n) => !n.scene || !taken.has(n.scene))
    .map((n) => ({ n, part: null, at: null, general: true }))
    .sort((a, b) => String(b.n.created || '').localeCompare(String(a.n.created || '')) || (Number(b.n.id) || 0) - (Number(a.n.id) || 0));
}

export const FILTERS = {
  all: () => true,
  open: (n) => n.status === 'open' || n.status === 'in_progress',
  fixed: (n) => n.status === 'fixed' || n.status === 'verified',
};

/** метки на карточке ролика простыми словами: [{text, color}] */
export function videoChips(v) {
  const chips = [];
  const c = v.notes || {};
  const open = (c.open || 0) + (c.in_progress || 0);
  if (v.rendering) chips.push({ text: 'рисуется', color: 'yellow' });
  else if (v.pending) chips.push({ text: 'записывается', color: 'yellow' });
  if (v.old) chips.push({ text: 'старая версия', color: 'grey' });
  if (v.review?.approved) {
    const f = v.final?.state;
    chips.push(f === 'running' ? { text: v.final.waiting ? 'финальный рендер ждёт видеокарту' : 'финальный рендер идёт', color: 'blue' }
      : f === 'done' ? { text: 'финальный рендер готов', color: 'green' }
        : f === 'error' ? { text: 'финальный рендер: ошибка', color: 'red' } : { text: 'одобрено', color: 'green' });
  } else if (v.review?.state === 'waiting') chips.push({ text: 'ждёт решения', color: 'blue' });
  if (open) chips.push({ text: `есть правки: ${open}`, color: 'red' });
  else if (c.total) chips.push({ text: 'всё исправлено', color: 'green' });
  return chips;
}

/** состояние финального рендера простыми словами (final из /api/site) */
export function finalWords(f) {
  if (!f || f.state === 'none') return 'Финальный рендер ещё не запущен';
  if (f.state === 'running') {
    const where = f.phase === 'join' ? ': собирается весь фильм' : f.piece ? `: кусок ${f.piece} из ${f.pieces}` : '';
    return f.waiting ? `Финальный рендер ждёт видеокарту${where}` : `Финальный рендер идёт${where}`;
  }
  if (f.state === 'done') return 'Финальный рендер готов';
  return `Финальный рендер: ошибка: ${f.message || 'причина не записана'}`;
}

export function authorWords(x) {
  if (x.author === 'agent') return 'агент';
  if (x.author === 'manager') return x.by ? `менеджер ${x.by}` : 'менеджер';
  return 'владелец';
}

/** что показать из переписки: последний ответ агента и то, что люди написали после него (не больше двух) */
export function repliesOf(note) {
  const msgs = (note.history || []).filter((e) => e && e.msg);
  let i = -1;
  msgs.forEach((e, k) => { if (e.author === 'agent') i = k; });
  return i < 0 ? msgs.slice(-2) : [msgs[i], ...msgs.slice(i + 1).slice(-2)];
}

/** строка о том, кто работает: программа, модель, подписка, система и компьютер */
export function agentWords(a) {
  if (!a) return '';
  const sub = [a.plan, a.account].filter(Boolean).join(', ');
  return [
    a.tool,
    a.model ? `модель ${a.model}` : '',
    sub ? `подписка: ${sub}` : '',
    [a.os, a.host ? `компьютер ${a.host}` : ''].filter(Boolean).join(', '),
  ].filter(Boolean).join(' · ');
}

export function deadlineWords(d) {
  if (!d || d.state === 'done' || !Number.isFinite(Number(d.left))) return null;
  if (d.state === 'over' || d.left < 0) return { text: `срок вышел ${minutesWords(-d.left)} назад`, cls: 'over' };
  return { text: `осталось ${minutesWords(d.left)}`, cls: d.state === 'soon' ? 'soon' : '' };
}

/** эпизод черновика по id ролика: episode1-film -> episode1 */
export const reviewEp = (id) => /^(episode\d+)-film$/i.exec(String(id || ''))?.[1] || null;

// ---------- сеть
async function api(method, url, body) {
  let res;
  try {
    res = await fetch(url, {
      method, credentials: 'same-origin', cache: 'no-store',
      headers: body !== undefined ? { 'content-type': 'application/json' } : {},
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw Object.assign(new Error('Нет связи со студией. Проверьте интернет и попробуйте ещё раз.'), { status: 0 });
  }
  let data = null;
  try { data = await res.json(); } catch { /* ответ без тела */ }
  if (!res.ok) throw Object.assign(new Error(data?.error || `Студия ответила ошибкой ${res.status}`), { status: res.status });
  return data;
}

// =====================================================================================================
// вход
// =====================================================================================================
function initLogin() {
  const form = $('loginForm'), code = $('code'), err = $('loginError'), btn = $('loginBtn'), show = $('codeShow');
  const fail = (text) => { err.textContent = text; err.hidden = false; };
  show.addEventListener('click', () => {
    const open = code.type === 'password';
    code.type = open ? 'text' : 'password';
    show.textContent = open ? 'Скрыть' : 'Показать';
    show.setAttribute('aria-pressed', String(open));
  });
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const value = code.value.trim();
    err.hidden = true;
    if (!value) { fail('Введите код доступа.'); code.focus(); return; }
    btn.disabled = true; btn.textContent = 'Проверяем...';
    try {
      await api('POST', '/api/login', { code: value });
      location.replace('/' + location.hash);            // ссылка на ролик (#v=...) переживает вход
    } catch (e2) {
      if (e2.status === 401) fail('Код не подошёл. Проверьте, что он введён целиком, без пробелов.');
      else if (e2.status === 429) fail('Слишком много попыток. Подождите 10 минут и попробуйте снова.');
      else if (e2.status === 0) fail(e2.message);
      else fail('Войти не получилось. Попробуйте ещё раз чуть позже.');
      btn.disabled = false; btn.textContent = 'Войти';
      code.focus(); code.select();
    }
  });
  // уже вошли раньше: сразу к роликам
  api('GET', '/api/site').then(() => location.replace('/' + location.hash), () => { code.focus(); });
}
/** на страницу входа, не теряя ссылку на ролик */
const toLogin = () => location.replace('/login' + location.hash);

// =====================================================================================================
// проверка роликов
// =====================================================================================================
const FPS = 30;                 // шаг «на кадр»: ролики студии идут в 30 кадров в секунду
const GENERAL = '@general';     // строка «Общие правки (без ролика)» в списке роликов
const S = {
  site: null,
  selId: null,                  // выбранный ролик (или GENERAL)
  last: null,                   // выбранный ролик, каким он был в прошлом ответе студии
  gone: false,                  // выбранный ролик пропал из списка: его перерисовывают, он вернётся
  loadedId: null,               // ролик, который сейчас в плеере
  curUrl: null,                 // адрес, который сейчас в плеере (новая версия ролика приходит с другим адресом)
  openReplies: new Set(),       // длинные ответы, раскрытые кнопкой «показать целиком»
  filter: 'all',
  hiNote: null,                 // подсвеченная правка
  markNote: null,               // правка, показанная под шкалой после нажатия на метку
  showAllWorkers: false,
  reply: null,                  // {id, kind: 'reopen'|'comment'}: открытое поле ответа в списке правок
  composer: null,               // {videoId, t, place, image}
  confirmApprove: false,
  groups: {},                   // раскрытые и свёрнутые группы сцен
  stepsOpen: false,
  view: null,                   // 'releases' (первый экран), 'release' (сцены одного выпуска), 'video' (прежний вид)
  rel: null,                    // открытый выпуск
  seq: null,                    // просмотр по порядку: { ep, title, list, i, ended }
  epoch: 0,                     // растёт после каждого сохранения: ответы опроса, начатые раньше, не берём
  sigs: {},
};
let video = null;

const isGeneral = () => S.selId === GENERAL;
/** выбранный ролик; пока его перерисовывают и в списке его нет, остаётся тот, что был */
const cur = () => (isGeneral() ? null : S.site?.videos?.find((v) => v.id === S.selId) || (S.gone && S.last && S.last.id === S.selId ? S.last : null));
const general = () => generalNotes(S.site?.videos, S.site?.notes);
const dur = () => (video && Number.isFinite(video.duration) && video.duration > 0 ? video.duration : Number(cur()?.duration) || 0);
const frac = (t) => { const d = dur(); return d > 0 ? Math.max(0, Math.min(1, t / d)) : 0; };
const pct = (x) => `${(x * 100).toFixed(3)}%`;

/** перерисовать кусок страницы, только если его данные изменились */
function once(key, data, draw) {
  const sig = JSON.stringify(data);
  if (S.sigs[key] === sig) return;
  S.sigs[key] = sig;
  draw();
}

let toastTimer = null;
function toast(text, bad = false) {
  const el = $('toast');
  el.textContent = text; el.className = bad ? 'toast bad' : 'toast'; el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, bad ? 5000 : 2600);
}

// ---------- опрос
let pollTimer = null, polling = false;
async function refresh() {
  clearTimeout(pollTimer);
  if (polling) return;
  polling = true;
  const epoch = S.epoch;
  let next = document.hidden ? 30000 : 5000;
  try {
    const site = await api('GET', '/api/site');
    if (epoch === S.epoch) { S.site = site; $('conn').hidden = true; render(); }
    else next = 400;
  } catch (e) {
    if (e.status === 401) { toLogin(); return; }
    $('conn').hidden = false;
    if (!S.site) $('loading').textContent = 'Не получилось загрузить ролики. Пробуем ещё раз...';
  } finally {
    polling = false;
    pollTimer = setTimeout(refresh, next);
  }
}

function render() {
  const site = S.site;
  if (!site) return;
  renderMe();
  // первый экран — выпуски (просьба владельца 26.11.2026); прежний вид — «подробнее» и просмотр по порядку
  // первая вкладка — «Ждёт тебя» (просьба владельца 26.11.2026), затем «Выпуски»; прежний вид — «Подробнее»
  if (!S.view) S.view = hashVideo() ? 'video' : hashRelease() ? 'release' : location.hash === '#releases' ? 'releases' : 'wait';
  if (S.view === 'release' && !S.rel) S.rel = hashRelease();
  const home = S.view !== 'video';
  document.body.classList.toggle('home', home);
  $('releasesView').hidden = !home;
  renderTabs();
  if (home) {
    if (S.view === 'wait') renderWait(); else renderReleases();
    // ссылка из «Готового» студии: #r=<выпуск>&draft=1 — сразу черновик целиком, один раз
    if (S.view === 'release' && !S.autoSeq) {
      let want = null; try { want = new URLSearchParams(location.hash.slice(1)).get('draft'); } catch { /* */ }
      const r = (S.site.releases || []).find((x) => x.id === S.rel);
      if (want && r?.draft) { S.autoSeq = true; startDraft(r); }
    }
    return;
  }
  // просмотр по порядку: техника (кто работает, список роликов) убрана, видны сцена, решение и правки
  document.body.classList.toggle('seq', !!S.seq);
  renderSeqBar();
  renderWorkers();
  pickVideo();
  renderVideos();
  renderSteps();
  renderStage();
  renderNotes();
}

function renderMe() {
  const me = S.site.me || {};
  once('me', me, () => {
    $('me').textContent = me.role === 'owner' ? 'Вы: владелец' : me.name ? `Вы: ${me.name}, менеджер` : '';
    $('liveLink').href = me.local ? '/' : '/studio';
    $('logoutBtn').hidden = !!me.local;   // на этом компьютере входа нет, выходить неоткуда
  });
}

// ---------- кто работает сейчас
function renderWorkers() {
  const ws = S.site.workers || [];
  const isActive = (w) => w.state === 'busy' || w.state === 'waiting' || w.state === 'error';
  const active = ws.filter(isActive), rest = ws.filter((w) => !isActive(w));
  const q = S.site.queue || { running: [], waiting: [] };
  const data = [ws.map((w) => [w.name, w.role, w.state, w.stateText, w.doing, w.progress, w.agent, w.deadline && [w.deadline.state, Math.round(w.deadline.left), w.deadline.task]]), q, S.showAllWorkers, Math.floor(Date.now() / 60000)];
  once('workers', data, () => {
    const busy = ws.filter((w) => w.state === 'busy').length, waiting = ws.filter((w) => w.state === 'waiting').length;
    const parts = [];
    if (busy) parts.push(`${busy} ${plural(busy, 'работает', 'работают', 'работают')}`);
    if (waiting) parts.push(`${waiting} ${plural(waiting, 'ждёт', 'ждут', 'ждут')} видеокарту`);
    $('whoSummary').textContent = parts.length ? parts.join(', ') : ws.length ? 'сейчас никто не работает' : '';
    // строка в шапке: по одной метке на работающую сессию (имя коротко и её модель), подробности в раскрытом блоке
    $('whoPills').replaceChildren(...active.slice(0, 5).map((w) => h('span', { class: `pill ${w.state || ''}`, title: [w.name, w.doing, agentWords(w.agent)].filter(Boolean).join('. ') },
      h('span', { class: 'dot' }), w.name.replace(/^Студия:\s*/, '').split(' ').slice(0, 2).join(' '), w.agent?.model ? h('small', null, String(w.agent.model).replace(/^.*\((.+)\)$/, '$1')) : null)));
    const shown = S.showAllWorkers ? [...active, ...rest] : active;
    $('workers').replaceChildren(...(shown.length ? shown.map(workerCard)
      : [h('div', { class: 'who-none' }, ws.length ? 'Сейчас никто не работает.' : 'Пока ни одна сессия ничего не сообщала.')]));
    const more = $('whoMore');
    more.hidden = !rest.length;
    more.textContent = S.showAllWorkers ? 'Скрыть тех, кто молчит' : `ещё ${rest.length}`;
    more.title = S.showAllWorkers ? '' : 'Показать и те сессии, которые сейчас ничего не делают';
    renderQueue(q);
  });
}

function workerCard(w) {
  const state = WORKER_STATE[w.state] || w.stateText || '';
  const quietSince = (w.state === 'quiet' || w.state === 'idle') && w.updated ? `, последнее: ${ago(w.updated)}` : '';
  const dl = deadlineWords(w.deadline);
  const agent = agentWords(w.agent);
  const hasBar = typeof w.progress === 'number' && Number.isFinite(w.progress) && (w.state === 'busy' || w.state === 'waiting');
  const p = hasBar ? Math.max(0, Math.min(1, w.progress)) : 0;
  return h('article', { class: `worker ${w.state || ''}` },
    h('div', { class: 'w-top' }, h('span', { class: 'dot' }), h('span', { class: 'w-name' }, w.name), h('span', { class: 'w-state' }, state + quietSince)),
    w.doing ? h('div', { class: 'w-doing', title: w.doing }, w.doing) : w.role ? h('div', { class: 'w-doing muted', title: w.role }, w.role) : null,
    hasBar ? h('div', { class: 'w-bar' }, h('div', { class: 'bar' }, h('i', { style: { width: pct(p) } })), h('span', null, `${Math.round(p * 100)}%`)) : null,
    h('div', { class: agent ? 'w-agent' : 'w-agent unknown', title: w.agent?.app ? `Запущена через: ${w.agent.app}` : null }, agent || 'не сообщила, кто она'),
    dl ? h('div', { class: `w-deadline ${dl.cls}`, title: w.deadline.task ? `Задача: ${w.deadline.task}` : null }, `Срок задачи: ${dl.text}`) : null);
}

function renderQueue(q) {
  const el = $('queue');
  const running = q.running || [], waiting = q.waiting || [];
  if (!running.length && !waiting.length) { el.hidden = true; el.replaceChildren(); return; }
  const who = (t) => `${t.label || 'задача'}${t.session ? ` (${t.session})` : ''}`;
  el.hidden = false;
  // (без пустого места: replaceChildren(null) пишет на страницу слово «null», менеджер видел его после очереди)
  el.replaceChildren(...[
    running.length ? h('div', null, h('b', null, 'Видеокарта занята: '), running.map(who).join('; ')) : h('div', null, h('b', null, 'Видеокарта свободна')),
    waiting.length ? h('div', null, h('b', null, `В очереди: ${waiting.length}. `), waiting.slice(0, 3).map(who).join('; '), waiting.length > 3 ? ' и другие' : '') : null].filter(Boolean));
}

// ---------- ролики
/** ролик из адреса страницы: #v=<id> */
// =====================================================================================================
// Выпуски: первый экран (просьба владельца 26.11.2026: «визуал непонятный, куча сцен и приложений; нужно чётко:
// готовятся 2 выпуска — какие, как называются, что я сейчас проверяю»). Данные: site.releases (studio/lib/releases.mjs).
// Решения и правки идут прежним путём (/api/review, окно правки).
// =====================================================================================================
const PAGE_OPENED = Date.now();
function hashRelease() { try { return new URLSearchParams(location.hash.slice(1)).get('r'); } catch { return null; } }
/** вкладки первого экрана: «Ждёт тебя» (что ждёт решения человека), «Выпуски» и «Подробнее» (прежний вид) */
function goHome(view = 'wait', rel = null) {
  if (S.composer && $('cText').value.trim()) { toast('Сначала сохраните или отмените начатую правку', true); return; }
  closeComposer();
  S.seq = null; S.view = view; S.rel = rel; S.sigs.releases = null; S.sigs.wait = null;
  try { video?.pause(); } catch { /* */ }
  try { history.replaceState(null, '', view === 'release' && rel ? `#r=${encodeURIComponent(rel)}` : view === 'releases' ? '#releases' : '#'); } catch { /* */ }
  render();
  window.scrollTo({ top: 0 });
}
function renderTabs() {
  const w = S.site.waiting || { count: 0 };
  const tab = S.view === 'wait' ? 'wait' : S.view === 'video' && !S.seq ? 'more' : S.view === 'video' ? null : 'releases';
  for (const [id, key] of [['tabWait', 'wait'], ['tabRel', 'releases'], ['tabMore', 'more']]) $(id).classList.toggle('on', tab === key);
  $('waitCount').textContent = w.count ? String(w.count) : '';
  $('waitCount').hidden = !w.count;
}
// ---------- «Ждёт тебя»: только то, что ждёт решения или действия человека, по одному пункту, крупно
function renderWait() {
  const w = S.site.waiting || { items: [], count: 0 }, rels = S.site.releases || [];
  once('wait', [S.view, w, rels.map((r) => [r.id, r.percent, r.left])], () => {
    const box = $('releasesView');
    const item = (x) => {
      const r = rels.find((y) => y.id === x.ep);
      const go = x.kind === 'draft' && r ? () => startDraft(r) : x.kind === 'montage' && r ? () => startMontage(r) : null;
      return h('article', { class: `wait-item ${x.kind}` },
        h('h2', null, x.title),
        x.sub ? h('div', { class: 'wait-sub' }, x.sub) : null,
        go ? h('button', { class: 'btn big good', type: 'button', onclick: go }, x.button || 'Открыть') : null);
    };
    box.replaceChildren(
      h('div', { class: 'rel-head' }, h('h1', null, w.count ? 'Ждёт вас' : 'Сейчас от вас ничего не нужно')),
      w.count ? h('div', { class: 'wait-list' }, ...w.items.map(item))
        : h('div', { class: 'wait-empty' }, w.next ? `Следующее: ${w.next}.` : 'Когда что-то будет готово, оно появится здесь.'),
      h('div', { class: 'wait-rels' }, ...rels.map((r) => h('div', { class: 'wait-rel' }, h('b', null, r.title), ` — готов на ${r.percent}%. `, h('span', { class: 'muted' }, r.left)))));
  });
}
// ---------- «Выпуски»: карточки выпусков с готовностью, что осталось и что нужно от вас
function renderReleases() {
  const rels = S.site.releases || [];
  once('releases', [S.view, S.rel, rels.map((r) => [r.id, r.need, r.percent, r.left, r.approved, r.total, r.draftReady, r.steps.map((x) => [x.state, x.stateRu]), r.scenes.map((x) => [x.id, x.status, x.watch?.url, x.title])])], () => {
    const box = $('releasesView');
    const r = S.view === 'release' ? rels.find((x) => x.id === S.rel) : null;
    if (r) { box.replaceChildren(releaseDetail(r)); lazyThumbs(box); return; }
    box.replaceChildren(
      h('div', { class: 'rel-head' }, h('h1', null, rels.length ? `Готовятся ${rels.length} ${plural(rels.length, 'выпуск', 'выпуска', 'выпусков')}` : 'Выпусков пока нет')),
      h('div', { class: 'rel-cards' }, ...rels.map(releaseCard)));
  });
}
function stepsStrip(r) {
  return h('div', null,
    h('ol', { class: 'rel-steps', 'aria-label': 'Шаги выпуска' }, ...r.steps.map((x) => h('li', { class: x.state }, h('span', null, x.name), h('small', null, x.stateRu)))),
    r.due ? h('div', { class: 'rel-due' }, `Срок выпуска: ${new Date(r.due).toLocaleDateString('ru-RU', { day: 'numeric', month: 'long' })}`) : null);
}
function draftButton(r) {
  if (r.montageWaiting) return h('button', { class: 'btn big good', type: 'button', onclick: () => startMontage(r) }, 'Смотреть монтаж');
  return h('button', { class: `btn big${r.draft ? ' good' : ''}`, type: 'button', disabled: !r.draft, onclick: () => r.draft && startDraft(r) }, r.draft ? 'Смотреть черновик целиком' : 'Черновик ещё собирается');
}
function releaseCard(r) {
  return h('article', { class: 'rel-card' },
    h('div', { class: 'rel-top' }, h('h2', null, r.title), h('div', { class: 'rel-pct', title: 'готовность выпуска по шагам: сценарий, анимация, проверка, голоса, финал, монтаж, выпуск' }, `${r.percent}%`)),
    r.youtube ? h('div', { class: 'rel-yt' }, `На YouTube: «${r.youtube}»`) : null,
    h('div', { class: 'rel-count' }, h('span', { class: 'rel-bar' }, h('i', { style: { width: `${r.percent}%` } })), h('span', { class: 'rel-len' }, `${r.lengthText}`)),
    h('div', { class: 'rel-need' }, r.need),
    h('div', { class: 'rel-left' }, r.left),
    h('div', { class: 'rel-actions' }, draftButton(r), h('button', { class: 'btn big quiet', type: 'button', onclick: () => goHome('release', r.id) }, 'Сцены выпуска')),
    stepsStrip(r));
}
function releaseDetail(r) {
  return h('div', null,
    h('button', { class: 'btn quiet small rel-back', type: 'button', onclick: () => goHome('releases') }, '← Все выпуски'),
    h('div', { class: 'rel-card' },
      h('div', { class: 'rel-top' }, h('h2', null, r.title), h('div', { class: 'rel-pct' }, `${r.percent}%`)),
      h('div', { class: 'rel-need' }, r.need), h('div', { class: 'rel-left' }, r.left),
      h('div', { class: 'rel-actions' }, draftButton(r)),
      stepsStrip(r)),
    h('div', { class: 'rel-hint muted' }, 'Сцены по порядку сюжета. Одобряется черновик целиком; сцену по одной можно открыть в «Подробнее».'),
    h('div', { class: 'rel-scenes' }, ...r.scenes.map((sc) => h('button', { class: 'rel-scene', type: 'button', disabled: !sc.watch, title: sc.watch ? 'Открыть сцену в «Подробнее»' : 'Сцену правят: её пока нечего смотреть', onclick: () => sc.watch && openScene(sc) },
      h('span', { class: 'thumb', ...(sc.watch ? { 'data-src': `${sc.watch.url}#t=${(sc.watch.t + Math.min(2, sc.dur / 2)).toFixed(2)}` } : {}) }),
      h('span', { class: 'meta' }, h('span', { class: 't' }, `${sc.n}. ${sc.title}`), h('span', { class: 'd' }, h('span', null, sc.durText), h('span', { class: `chip ${sc.status}` }, sceneWord(sc))))))));
}
/** статус сцены для человека: сцены владельцу по одной не показываются, их одобряют черновиком целиком */
const sceneWord = (sc) => (sc.status === 'approved' ? 'одобрена' : sc.status === 'waiting' ? 'готова' : sc.status === 'changes' ? 'правится по вашим правкам' : 'правится');
/** сцена в «Подробнее»: прежний вид с её решением по одной */
function openScene(sc) {
  goHome('video');
  selectVideo(sc.watch.id);
  const to = () => seek(sc.watch.t);
  if (S.loadedId === sc.watch.id && video?.readyState >= 1) to(); else video?.addEventListener('loadedmetadata', to, { once: true });
}
/** кадр сцены — сам ролик на её секунде, грузится, когда карточка видна */
let thumbObs = null;
function lazyThumbs(box) {
  if (!('IntersectionObserver' in window)) return;
  thumbObs ||= new IntersectionObserver((list) => {
    for (const e of list) {
      if (!e.isIntersecting) continue;
      const el = e.target; thumbObs.unobserve(el);
      if (el.firstChild || !el.dataset.src) continue;
      el.append(h('video', { src: el.dataset.src, muted: true, playsinline: true, preload: 'metadata', 'aria-hidden': 'true' }));
    }
  }, { rootMargin: '200px' });
  for (const el of box.querySelectorAll('.thumb[data-src]')) thumbObs.observe(el);
}
// ---------- черновик целиком и монтаж: весь ролик подряд, правки к месту, в конце решение по всему
function startWhole(r, kind, videoId) {
  if (!videoId) { toast('Ролик ещё собирается', true); return; }
  S.seq = { kind, ep: r.id, title: r.title, len: r.lengthText, videoId, ended: false };
  S.view = 'video'; S.sigs.releases = null; S.sigs.wait = null;
  selectVideo(videoId);
  const go = () => seek(0, { play: true });
  if (S.loadedId === videoId && video?.readyState >= 1) go(); else video?.addEventListener('loadedmetadata', go, { once: true });
  render();
}
const startDraft = (r) => startWhole(r, 'draft', r.draft?.id);
const startMontage = (r) => startWhole(r, 'montage', r.montage?.id || r.id);
async function wholeDecide(body, done) {
  const q = S.seq;
  if (!q) return;
  try {
    if (!S.decided) body.sinceOpen = Math.round((Date.now() - PAGE_OPENED) / 1000);   // мерка: от открытия сайта до первого решения
    const res = await api('POST', '/api/review', { ep: q.ep, ...body });
    S.decided = true;
    toast(done(res || {}));
    S.epoch++; S.sigs.scenes = null; S.sigs.review = null;
    goHome('wait');
    refresh();
  } catch (e) { if (e.status === 401) { toLogin(); return; } toast(`Не сохранилось: ${e.message}`, true); }
}
function renderSeqBar() {
  const bar = $('seqBar'), q = S.seq;
  bar.hidden = !q;
  if (!q) return;
  bar.classList.toggle('ended', !!q.ended);
  const write = h('button', { class: 'btn', type: 'button', onclick: () => { video?.pause(); openComposer(); } }, 'Написать правку');
  const leave = h('button', { class: 'btn quiet small', type: 'button', onclick: () => goHome('wait') }, 'Выйти');
  if (q.kind === 'draft') {
    bar.replaceChildren(
      h('div', { class: 'seq-info' }, h('b', null, `Черновик «${q.title}» целиком`), ` · ${q.len}${q.ended ? ' — досмотрели: ваше решение?' : ' · правки пишите прямо по ходу, к месту'}`),
      write,
      h('button', { class: 'btn good', type: 'button', title: 'одобряет все сцены разом; сцены с вашими открытыми правками — «с правками»', onclick: () => wholeDecide({ action: 'approve_draft' }, (r) => `Черновик одобрен: сцен ${r.approved ?? '?'}${r.withNotes ? `, из них с правками ${r.withNotes}` : ''}`) }, 'Одобрить весь черновик'),
      h('button', { class: 'btn', type: 'button', title: (S.site.releases || []).find((r) => r.id === q.ep)?.after?.notes || 'все сцены «с правками»: правки картинки вносятся без нового одобрения', onclick: () => wholeDecide({ action: 'approve_draft_notes' }, (r) => `Черновик одобрен с правками: сцен ${r.approved ?? '?'}`) }, 'Одобрить с правками'),
      leave);
    return;
  }
  if (q.kind === 'montage') {
    bar.replaceChildren(
      h('div', { class: 'seq-info' }, h('b', null, `Монтаж «${q.title}»`), q.ended ? ' — досмотрели: ваше решение?' : ' · правки пишите прямо по ходу, к месту'),
      write,
      h('button', { class: 'btn good', type: 'button', onclick: () => wholeDecide({ action: 'approve', what: 'montage' }, () => 'Монтаж одобрен') }, 'Одобрить монтаж'),
      h('button', { class: 'btn', type: 'button', onclick: () => wholeDecide({ action: 'changes', what: 'montage' }, () => 'Монтаж: нужны правки') }, 'Нужны правки'),
      leave);
  }
}
/** досмотрели черновик или монтаж до конца: решение под глазами */
function seqTick(ended = false) {
  const q = S.seq;
  if (!q || q.ended || S.loadedId !== q.videoId || !ended) return;
  q.ended = true; renderSeqBar(); $('seqBar').scrollIntoView({ block: 'nearest', behavior: 'smooth' });
}

function hashVideo() {
  try { return new URLSearchParams(location.hash.slice(1)).get('v'); } catch { return null; }
}

function pickVideo() {
  const vs = S.site.videos || [];
  if (isGeneral()) { S.gone = false; return; }
  const found = S.selId ? vs.find((v) => v.id === S.selId) : null;
  if (found) { S.last = found; S.gone = false; return; }
  // Выбранный ролик пропал из списка на один опрос: его перерисовывают, и файл на миг исчезает. На другой ролик не
  // прыгаем (человек мог писать правку): выбор остаётся, ролик вернётся сам.
  if (S.selId && S.last && S.last.id === S.selId) { S.gone = true; return; }
  const known = (id) => id === GENERAL || vs.some((v) => v.id === id);
  const want = [hashVideo(), store.get('review.video')].find((id) => id && known(id));
  const first = want === GENERAL ? null : want ? vs.find((v) => v.id === want) : vs.find((v) => v.review?.state === 'waiting') || vs[0];
  S.selId = want === GENERAL ? GENERAL : first ? first.id : null;
  S.last = first || null; S.gone = false;
}

function selectVideo(id) {
  if (id === S.selId) { closeChooser(); return; }
  if (S.composer && $('cText').value.trim()) { toast('Сначала сохраните или отмените начатую правку', true); return; }
  closeComposer();
  S.selId = id; S.hiNote = null; S.markNote = null; S.reply = null; S.confirmApprove = false; S.filter = 'all';
  S.last = (S.site?.videos || []).find((v) => v.id === id) || null; S.gone = false;
  store.set('review.video', id);
  try { history.replaceState(null, '', `#v=${encodeURIComponent(id)}`); } catch { /* */ }
  closeChooser();
  render();
  $('stage').scrollIntoView({ block: 'nearest' });
}

function closeChooser() {
  $('videosPanel').classList.remove('open');
  $('videosToggle').textContent = 'Выбрать другой';
  $('videosToggle').setAttribute('aria-expanded', 'false');
}

function videoCard(v) {
  const meta = [fmtDur(v.duration), v.updated ? `обновлён ${when(v.updated)}` : ''].filter(Boolean).join(' · ');
  const chips = videoChips(v);
  return h('button', { class: v.id === S.selId ? 'vcard sel' : 'vcard', type: 'button', 'aria-current': v.id === S.selId ? 'true' : null, onclick: () => selectVideo(v.id) },
    h('span', { class: 'v-title' }, v.title || v.id),
    meta ? h('span', { class: 'v-meta' }, meta) : null,
    chips.length ? h('span', { class: 'chips' }, chips.map((c) => h('span', { class: `chip ${c.color}` }, c.text))) : null);
}

/** строка «Общие правки (без ролика)»: правки, которых нет ни у одного ролика списка */
function generalCard(list) {
  const open = list.filter((x) => FILTERS.open(x.n)).length, fixed = list.filter((x) => x.n.status === 'fixed').length;
  const sel = isGeneral();
  return h('button', { class: sel ? 'vcard sel' : 'vcard', type: 'button', 'aria-current': sel ? 'true' : null, onclick: () => selectVideo(GENERAL) },
    h('span', { class: 'v-title' }, 'Общие правки (без ролика)'),
    h('span', { class: 'v-meta' }, `всего ${list.length}`),
    h('span', { class: 'chips' },
      open ? h('span', { class: 'chip red' }, `открытых: ${open}`) : null,
      fixed ? h('span', { class: 'chip green' }, `ждут проверки: ${fixed}`) : null,
      !open && !fixed ? h('span', { class: 'chip grey' }, 'всё проверено') : null));
}

function renderVideos() {
  const vs = S.site.videos || [];
  const gen = general();
  const data = [vs.map((v) => [v.id, v.title, v.kind, v.group, v.duration, v.updated, v.notes, v.review?.state, v.review?.approved, v.final?.state, v.final?.waiting, v.pending, v.rendering, v.old]), S.selId, S.groups, new Date().getDate(), gen.map((x) => x.n.status).join()];
  once('videos', data, () => {
    const films = vs.filter((v) => v.kind === 'film'), scenes = vs.filter((v) => v.kind !== 'film');
    const kids = [];
    if (films.length) kids.push(h('div', { class: 'v-group-title' }, 'Фильмы'), ...films.map(videoCard));
    if (gen.length || isGeneral()) kids.push(h('div', { class: 'v-group-title' }, 'Без ролика'), generalCard(gen));
    const groups = new Map();
    for (const v of scenes) { const g = v.group || 'Сцены'; if (!groups.has(g)) groups.set(g, []); groups.get(g).push(v); }
    let i = 0;
    for (const [g, list] of groups) {
      const openByDefault = list.some((v) => v.id === S.selId) || (!films.length && i === 0);
      const open = S.groups[g] ?? openByDefault;
      const openNotes = list.reduce((a, v) => a + (v.notes?.open || 0) + (v.notes?.in_progress || 0), 0);
      const det = h('details', { class: 'v-group', open },
        h('summary', null, `${list[0].kind === 'piece' ? '' : 'Отдельные сцены: '}${g}, ${list.length} ${plural(list.length, 'ролик', 'ролика', 'роликов')}${openNotes ? `, правок: ${openNotes}` : ''}`),
        h('div', { class: 'v-group-list' }, list.map(videoCard)));
      det.addEventListener('toggle', () => { S.groups[g] = det.open; });
      kids.push(det);
      i++;
    }
    $('videoList').replaceChildren(...kids);
    const v = cur();
    $('videosCurrent').textContent = isGeneral() ? 'Общие правки (без ролика)' : v ? v.title || v.id : '';
    $('videosToggle').hidden = vs.length + (gen.length ? 1 : 0) < 2;
  });
}

function renderSteps() {
  const steps = S.site.steps || [];
  once('steps', steps.map((s) => [s.key, s.title, s.status, s.summary]), () => {
    if (!steps.length) { $('steps').replaceChildren(); return; }
    const done = steps.filter((s) => s.status === 'done').length;
    const det = h('details', { class: 'steps-box', open: S.stepsOpen },
      h('summary', null, `Этапы эпизода: готово ${done} из ${steps.length}`),
      steps.map((s) => h('div', { class: `step ${s.status || 'todo'}` }, h('span', { class: 'dot' }),
        h('span', null, `${s.title}: ${STEP_STATE[s.status] || s.status || ''}`, s.summary ? h('span', { class: 'step-sum' }, s.summary) : null))));
    det.addEventListener('toggle', () => { S.stepsOpen = det.open; });
    $('steps').replaceChildren(det);
  });
}

// ---------- просмотр
function renderStage() {
  const v = cur();
  $('loading').hidden = true;
  $('empty').hidden = !!v || isGeneral();
  $('generalBox').hidden = !isGeneral();
  $('player').hidden = !v;
  if (!v) { if (S.loadedId) unloadVideo(); return; }      // общие правки: плеер не нужен, ролик в нём останавливаем
  once('stageHead', [v.id, v.title, v.kind, v.duration, v.updated, new Date().getDate()], () => {
    $('vTitle').textContent = v.title || v.id;
    $('vMeta').textContent = [v.kind === 'film' ? 'Фильм' : v.kind === 'piece' ? 'Кусок фильма' : 'Отдельная сцена', fmtDur(v.duration), v.updated ? `обновлён ${when(v.updated)}` : ''].filter(Boolean).join(' · ');
  });
  // Сам ролик: меняем источник только при выборе другого ролика; новая версия того же ролика ждёт кнопки.
  // Файл, который ещё пишется (pending), в плеер не берём: он недописан и оборвётся. Ролик, который пропал из списка
  // (gone), оставляем как есть: он вернётся сам.
  const pending = !!v.pending && !S.gone;
  if (S.loadedId !== v.id) {
    if (S.loadedId) unloadVideo();
    if (!pending && !S.gone) loadVideo(v, 0);
  } else if (!pending && !S.gone && v.url !== S.curUrl) {
    const idle = video.paused && video.currentTime < 0.5 && !S.composer;
    if (idle) loadVideo(v, 0); else $('newVersion').hidden = false;
  }
  const loaded = S.loadedId === v.id;
  $('goneBanner').hidden = !S.gone;
  $('pendingBanner').hidden = !pending;
  $('pendingBanner').textContent = v.rendering ? 'Этот кусок сейчас рисуется: ролик появится сам, как только будет готов. Правки писать можно.' : 'Ролик сейчас записывается, появится сам. Правки писать можно.';
  $('staleBanner').hidden = !v.partsStale || S.gone;
  $('player').classList.toggle('nofilm', !loaded);
  // правку можно написать всегда (менеджер 25.11.2026: «иногда пропадает возможность вносить»): пока ролик
  // перерисовывается или записывается, правка ложится на открытую версию, а если её нет — на ролик целиком
  $('noteBtn').disabled = false;
  renderReview(v);
  renderScenes(v);
  renderTimeline(v);
  renderMarkInfo(v);
  tick();
}

function unloadVideo() {
  S.loadedId = null; S.curUrl = null;
  $('newVersion').hidden = true;
  $('videoError').hidden = true;
  try { video.pause(); video.removeAttribute('src'); video.load(); } catch { /* */ }
}

function loadVideo(v, at) {
  const url = v.url;
  S.loadedId = v.id;
  S.curUrl = url;
  $('newVersion').hidden = true;
  $('videoError').hidden = true;
  const rate = video.playbackRate || 1;
  video.src = url;
  video.load();
  video.addEventListener('loadedmetadata', () => {
    video.playbackRate = rate;
    if (at > 0) video.currentTime = Math.min(at, Math.max(0, video.duration - 0.05));
    S.sigs.timeline = null;
    const v = cur(); if (v) { renderTimeline(v); tick(); }
  }, { once: true });
}

/** Решение по черновику фильма и финальный рендер. Решает и владелец, и менеджер: менеджер даёт правки, а когда всё
 *  хорошо, нажимает «Всё готово: запустить финальный рендер». После этого студия сама начинает финальный рендер,
 *  и блок показывает, как он идёт. */
function renderReview(v) {
  const box = $('reviewBox');
  const r = v.review, f = v.final || { state: 'none' };
  const ep = r?.ep || reviewEp(v.id);
  const open = (v.notes?.open || 0) + (v.notes?.in_progress || 0);
  const film4k = ep ? (S.site.videos || []).find((x) => x.id === `${ep}-film4k`) : null;
  once('review', [v.id, r, f, open, S.confirmApprove, !!film4k, S.gone, new Date().getDate()], () => {
    if (!r || !ep || r.state === 'none') { box.hidden = true; box.replaceChildren(); return; }
    // Два других решения (правило владельца 25.11.2026: монтаж только после принятого финала анимации): одобрение
    // анимации фильма из частей (сборка аниматора; части уже в финальном размере, рендера после решения нет) и одобрение
    // монтажа. Кнопки те же по смыслу: «готово» или «нужны правки».
    if (r.what === 'montage' || r.kind === 'parts') {
      const mont = r.what === 'montage';
      const sendD = (action) => async () => {
        for (const b of box.querySelectorAll('button')) b.disabled = true;
        try {
          const res = await api('POST', '/api/review', { ep, action, what: mont ? 'montage' : 'animation' });
          S.epoch++;
          v.review = res?.review ? { ...r, ...res.review } : { ...r, ...(action === 'approve' ? { state: 'approved', approved: true } : { state: 'changes', approved: false }) };
          toast(action !== 'approve' ? 'Отмечено: нужны правки' : mont ? 'Монтаж одобрен' : 'Анимация одобрена');
        } catch (err) {
          if (err.status === 401) { toLogin(); return; }
          toast(err.status === 429 ? err.message : `Не получилось: ${err.message}`, true);
        }
        S.sigs.review = null;
        render(); refresh();
      };
      const who = r.by ? `${r.by}${r.time ? `, ${when(r.time)}` : ''}` : '';
      let cls2 = 'review', kids2;
      if (r.approved || r.state === 'approved') {
        cls2 = 'review ok';
        kids2 = [h('h3', null, mont ? 'Монтаж одобрен' : 'Анимация одобрена'), who ? h('p', null, `Одобрил: ${who}.`) : null,
          h('p', null, mont ? 'Дальше выпуск: обложка, название, описание.' : 'Дальше монтаж и звук: монтажёр собирает фильм из этого материала. Монтаж появится здесь на одобрение сам.'),
          h('div', { class: 'row' }, h('button', { class: 'btn small', type: 'button', onclick: sendD('changes') }, 'Передумали: нужны правки'))];
      } else if (r.draftFresh && (r.state === 'waiting' || r.state === 'changes')) {
        cls2 = 'review ask';
        const asked = r.state === 'changes';
        kids2 = [h('h3', null, asked ? 'Отмечено: нужны правки' : mont ? 'Монтаж готов: посмотрите и решите' : 'Анимация готова: посмотрите и решите'),
          asked ? h('p', null, `${who ? `Правки попросил: ${who}. ` : ''}Сессии исправляют ролик, новая версия появится здесь сама.`) : null,
          h('p', null, mont
            ? (open ? `Открытых правок: ${open}. Монтаж принимают, когда все правки исправлены и приняты.` : 'Если в монтаже всё хорошо (темп, резы, музыка, звук), примите его. Если нет, напишите правки и нажмите «Нужны правки».')
            : (open ? `Открытых правок: ${open}. Анимацию принимают, когда все правки исправлены и приняты.` : 'Это сборка всех частей подряд, без монтажа: проверьте картинку, героев и движение. Резы, темп и музыка будут в монтаже, его делают после этого решения.')),
          h('div', { class: 'row' }, h('button', { class: 'btn good wrap', type: 'button', onclick: sendD('approve') }, mont ? 'Монтаж готов: принять' : 'Анимация готова: принять'),
            asked ? null : h('button', { class: 'btn', type: 'button', onclick: sendD('changes') }, 'Нужны правки'))];
      } else if (r.state === 'changes') {
        kids2 = [h('h3', null, 'Нужны правки'), h('p', null, `${who ? `Правки попросил: ${who}. ` : ''}Сессии исправляют ролик. Новая версия появится здесь сама.`)];
      } else if (r.state === 'stale') {
        kids2 = [h('h3', null, 'Части перерисованы после этой сборки'), h('p', null, 'Здесь показан прошлый вариант. Аниматор соберёт новый, и тогда его можно будет принять.')];
      } else {
        kids2 = [h('h3', null, r.stateRu || r.state)];
      }
      box.className = cls2;
      box.replaceChildren(...kids2.flat(2).filter(Boolean));
      box.hidden = false;
      return;
    }
    const send = (action) => async () => {
      for (const b of box.querySelectorAll('button')) b.disabled = true;
      try {
        const res = await api('POST', '/api/review', { ep, action });
        S.epoch++; S.confirmApprove = false;
        v.review = res?.review ? { ...r, ...res.review } : { ...r, ...(action === 'approve' ? { state: 'approved', approved: true } : { state: 'changes', approved: false }) };
        if (res?.final) v.final = res.final;
        toast(action !== 'approve' ? 'Отмечено: нужны правки' : res?.final?.state === 'running' ? 'Финальный рендер запущен' : 'Черновик одобрен');
      } catch (err) {
        if (err.status === 401) { toLogin(); return; }
        toast(err.status === 429 ? err.message : `Не получилось: ${err.message}`, true);
      }
      S.sigs.review = null;
      render(); refresh();
    };
    const ask = (label, cls = 'btn good wrap') => h('button', { class: cls, type: 'button', onclick: () => { S.confirmApprove = true; renderReview(v); } }, label);
    const confirmRow = () => h('div', { class: 'row' },
      h('button', { class: 'btn good', type: 'button', onclick: send('approve') }, 'Да, запустить'),
      h('button', { class: 'btn', type: 'button', onclick: () => { S.confirmApprove = false; renderReview(v); } }, 'Отмена'));
    const confirmText = () => h('p', { class: 'strong' }, open
      ? `Остались открытые правки: ${open}. Всё равно запустить финальный рендер?`
      : 'Запустить финальный рендер? Он идёт несколько часов и начнётся сразу.');
    const decided = r.by ? `${r.by}${r.time ? `, ${when(r.time)}` : ''}` : '';
    let cls = 'review', kids;
    if (r.approved || r.state === 'approved') {
      // черновик одобрен: показываем, как идёт финальный рендер
      const again = (label) => (S.confirmApprove ? [confirmText(), confirmRow()] : h('div', { class: 'row' }, ask(label),
        h('button', { class: 'btn small', type: 'button', onclick: send('changes') }, 'Передумали: нужны правки')));
      const who = decided ? h('p', null, `Черновик одобрил: ${decided}.`) : null;
      if (f.state === 'running') {
        cls = 'review ask';
        kids = [h('h3', null, finalWords(f)), who,
          h('p', null, f.waiting ? 'Видеокарта занята другой задачей. Рендер продолжится сам, когда она освободится.' : 'Рендер идёт несколько часов. Эта строка обновляется сама, страницу можно закрыть.')];
      } else if (f.state === 'done') {
        cls = 'review ok';
        kids = [h('h3', null, 'Финальный рендер готов'), who,
          film4k ? h('div', { class: 'row' }, h('button', { class: 'btn good', type: 'button', onclick: () => selectVideo(film4k.id) }, 'Смотреть финальный фильм'))
            : h('p', null, 'Финальный фильм появится в списке роликов сам.')];
      } else if (f.state === 'error') {
        cls = 'review bad';
        kids = [h('h3', null, 'Финальный рендер остановился с ошибкой'), h('p', null, `Ошибка: ${f.message || 'причина не записана'}`), who, again('Запустить финальный рендер ещё раз')];
      } else {
        cls = 'review ok';
        kids = [h('h3', null, 'Черновик одобрен, финальный рендер ещё не запущен'), who, again('Запустить финальный рендер')];
      }
    } else if (r.draftFresh && (r.state === 'waiting' || r.state === 'changes')) {
      // черновик по текущему плану есть: можно решать
      cls = 'review ask';
      const asked = r.state === 'changes';
      kids = [h('h3', null, asked ? 'Отмечено: нужны правки' : 'Черновик готов: посмотрите и решите'),
        asked ? h('p', null, `${decided ? `Правки попросил: ${decided}. ` : ''}Сессии исправляют ролик, новый черновик появится здесь сам.`) : null,
        S.confirmApprove ? confirmText() : h('p', null, open
          ? `Открытых правок: ${open}. Финальный рендер запускают, когда все правки исправлены и приняты.`
          : 'Открытых правок нет. Если в ролике всё хорошо, запустите финальный рендер. Если нет, напишите правки и нажмите «Нужны правки».'),
        S.confirmApprove ? confirmRow() : h('div', { class: 'row' }, ask('Всё готово: запустить финальный рендер'),
          asked ? null : h('button', { class: 'btn', type: 'button', onclick: send('changes') }, 'Нужны правки'))];
    } else if (r.state === 'changes') {
      kids = [h('h3', null, 'Нужны правки'), h('p', null, `${decided ? `Правки попросил: ${decided}. ` : ''}Сессии исправляют ролик. Новый черновик появится здесь сам.`)];
    } else if (r.state === 'drawing') {
      kids = [h('h3', null, 'Новый черновик рисуется'), h('p', null, 'Сейчас показан прошлый вариант. Новый появится здесь сам, и тогда его можно будет принять.')];
    } else if (r.state === 'stale') {
      kids = [h('h3', null, 'Ролик изменили после этого черновика'), h('p', null, 'Здесь показан прошлый вариант. Ждём новый черновик.')];
    } else {
      kids = [h('h3', null, `Черновик: ${r.stateRu || r.state}`)];
    }
    box.className = cls;
    box.replaceChildren(...kids.flat(2).filter(Boolean));
    box.hidden = false;
  });
}

// Одобрение по сценам (решение владельца 26.11.2026: сцена около 2 минут доводится как маленький фильм): каждая сцена
// фильма со своим решением, как только она нарисована, а не весь фильм в конце. Одобрены все сцены и сборка свежая:
// фильм одобряется сам. Строка: название, время (нажать: перемотать туда), состояние, открытые правки, кнопки.
const SCENE_CHIP = { approved: 'green', waiting: 'blue', changes: 'yellow', unchecked: 'grey', drawing: 'grey', stale: 'grey', none: 'grey' };
function renderScenes(v) {
  const box = $('scenesBox');
  // фильм: все его сцены; отдельная сцена (часть пляжа, свежая, не «старая версия»): её одна строка из сцен фильма
  // кусок черновика эпизода (сцены куска, около 2 минут): решать группой (список инженера, п. 10)
  const pieceKeys = v && v.kind === 'piece' && Array.isArray(v.parts) && v.parts.length ? new Set(v.parts.map((p) => p.scene)) : null;
  const film = v && v.kind === 'film' && !v.montage && Array.isArray(v.scenes) ? v
    : v && v.kind === 'scene' && !v.old ? (S.site?.videos || []).find((f) => f.kind === 'film' && !f.montage && f.scenes?.some((x) => x.key === v.id))
      : pieceKeys ? (S.site?.videos || []).find((f) => f.kind === 'film' && !f.montage && f.scenes?.some((x) => pieceKeys.has(x.key))) : null;
  const single = !!film && film !== v && !pieceKeys;
  const list = film ? (pieceKeys ? film.scenes.filter((x) => pieceKeys.has(x.key)) : single ? film.scenes.filter((x) => x.key === v.id) : film.scenes) : null;
  const ep = list?.[0] ? String(list[0].key).split('/')[0] : null;
  const openBy = new Map();
  if (list) for (const n of S.site?.notes || []) if (n.status === 'open' || n.status === 'in_progress') openBy.set(n.scene, (openBy.get(n.scene) || 0) + 1);
  once('scenes', [v?.id, list, [...openBy], S.groups.scenesAll, !!v?.partsStale, new Date().getDate()], () => {
    if (!list || !list.length || !ep) { box.hidden = true; box.replaceChildren(); return; }
    const ok = list.filter((x) => x.approved).length;
    const ready = list.filter((x) => x.state === 'waiting' || x.state === 'changes');
    const send = (sc, action) => async (ev) => {
      for (const b of ev.currentTarget.parentElement.querySelectorAll('button')) b.disabled = true;
      try {
        const res = await api('POST', '/api/review', { ep, scene: sc.id, action });
        S.epoch++;
        // новое состояние сцен из ответа; названия остаются те, что пришли с сайтом (из реестра студии)
        if (res?.scenes?.scenes) { const by = new Map(res.scenes.scenes.map((x) => [x.id, x])); film.scenes = film.scenes.map((x) => (by.has(x.id) ? { ...by.get(x.id), title: x.title } : x)); }
        if (res?.review) film.review = { ...film.review, ...res.review, ep };
        toast(action === 'approve' ? `Сцена «${sc.title}» одобрена` : action === 'approve_notes' ? `Сцена «${sc.title}» одобрена с правками: голоса заказываются, правки картинки внесут без нового одобрения` : `Сцена «${sc.title}»: нужны правки`);
      } catch (err) {
        if (err.status === 401) { toLogin(); return; }
        toast(err.status === 429 ? err.message : `Не получилось: ${err.message}`, true);
      }
      S.sigs.scenes = null; S.sigs.review = null;
      render(); refresh();
    };
    // перемотка к сцене; фильм собран раньше, чем перерисованы части (места сцен в нём не те): открыть саму сцену
    const go = (sc) => () => {
      if (single) { seek(0, { play: true }); return; }
      // сцена эпизода нарисована в куске черновика: открыть кусок с её секунды (весь черновик собирается позже)
      if (sc.watch && (S.site?.videos || []).some((x) => x.id === sc.watch.id)) {
        selectVideo(sc.watch.id);
        const to = () => seek(sc.watch.t, { play: true });
        if (S.loadedId === sc.watch.id && video?.readyState >= 1) to(); else video?.addEventListener('loadedmetadata', to, { once: true });
        return;
      }
      const part = (v.parts || []).find((p) => p.scene === sc.key);
      const own = (S.site?.videos || []).find((x) => x.id === sc.key && x.kind === 'scene' && !x.old);
      if (!part && own) { selectVideo(own.id); return; }
      seek(part ? part.start : sc.t0 || 0, { play: true });
      video?.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
    };
    // сначала те, что ждут решения, потом остальные по порядку; длинный список (56 сцен) свёрнут до ждущих
    const all = !!S.groups.scenesAll;
    const shown = all ? list : ready.length ? ready : list.slice(0, 8);
    const partOf = (sc) => (v.parts || []).find((p) => p.scene === sc.key);
    const row = (sc) => {
      const open = openBy.get(sc.key) || 0;
      const part = partOf(sc);
      const who = sc.by ? `${sc.by}${sc.time ? `, ${when(sc.time)}` : ''}` : '';
      const btns = [];
      if (sc.state === 'waiting' || sc.state === 'changes') {
        btns.push(h('button', { class: 'btn small good', type: 'button', onclick: send(sc, 'approve') }, 'Одобрить сцену'));
        btns.push(h('button', { class: 'btn small', type: 'button', title: 'реплики утверждены: голоса заказываются сразу; мелкие правки картинки вносятся без нового одобрения', onclick: send(sc, 'approve_notes') }, 'С правками'));
        if (sc.state !== 'changes') btns.push(h('button', { class: 'btn small', type: 'button', onclick: send(sc, 'changes') }, 'Нужны правки'));
      } else if (sc.state === 'approved') {
        btns.push(h('button', { class: 'btn small', type: 'button', onclick: send(sc, 'changes') }, 'Передумали'));
      }
      return h('div', { class: `scene-row ${sc.state}` },
        h('button', { class: 'scene-go', type: 'button', title: 'Перемотать ролик к этой сцене', onclick: go(sc) },
          h('span', { class: 'scene-t' }, part || single ? fmtT(part ? part.start : 0) : sc.watch ? `к. ${String(sc.watch.id).match(/(\d+)$/)?.[1] || ''}` : ''), h('span', { class: 'scene-name' }, part?.title && part.title !== sc.key ? part.title : sc.title)),
        h('span', { class: `chip ${SCENE_CHIP[sc.state] || 'grey'}` }, sc.stateRu),
        open ? h('span', { class: 'chip yellow', title: 'Открытые правки в этой сцене' }, `правок: ${open}`) : null,
        who && sc.state !== 'waiting' ? h('span', { class: 'scene-who' }, who) : null,
        btns.length ? h('span', { class: 'scene-btns' }, ...btns) : null);
    };
    if (single) {
      const sc = list[0];
      box.replaceChildren(h('div', { class: 'scenes-head' },
        h('h3', null, `Решение по этой сцене: ${sc.stateRu}`),
        h('p', null, sc.state === 'waiting' || sc.state === 'changes'
          ? 'Эту сцену можно одобрить сразу, не дожидаясь всего фильма. Когда одобрены все сцены, фильм одобряется сам.'
          : sc.state === 'approved' ? `Одобрено сцен фильма: ${film.scenes.filter((x) => x.approved).length} из ${film.scenes.length}.` : 'Сцена ещё не готова (план новее ролика): решение можно будет дать, когда её перерисуют.')),
      h('div', { class: 'scene-list' }, row(sc)));
      box.hidden = false;
      return;
    }
    // решение группой: все готовые сцены куска разом, каждой её отпечатком
    const groupApprove = async (ev) => {
      ev.currentTarget.disabled = true;
      let done = 0;
      for (const sc of ready.filter((x) => x.state === 'waiting')) { try { await api('POST', '/api/review', { ep, scene: sc.id, action: 'approve' }); done++; } catch (err) { if (err.status === 401) { toLogin(); return; } } }
      toast(`Одобрено сцен куска: ${done}`);
      S.epoch++; S.sigs.scenes = null; S.sigs.review = null; render(); refresh();
    };
    const head = h('div', { class: 'scenes-head' },
      h('h3', null, `${pieceKeys ? 'Сцены куска' : 'Сцены'}: одобрено ${ok} из ${list.length}`),
      pieceKeys && ready.filter((x) => x.state === 'waiting').length > 1 ? h('button', { class: 'btn small good', type: 'button', onclick: groupApprove }, `Одобрить все готовые сцены куска (${ready.filter((x) => x.state === 'waiting').length})`) : null,
      !(v.parts || []).length ? h('p', null, 'Фильм собран раньше, чем перерисованы части, поэтому места сцен в нём не показаны: нажмите на сцену, чтобы открыть её отдельно, свежую.') : null,
      h('p', null, ready.length
        ? `Ждут вашего решения: ${ready.length}. Сцену можно одобрить, как только она нарисована, не дожидаясь всего фильма. Когда одобрены все сцены, фильм одобряется сам.`
        : ok === list.length ? 'Все сцены одобрены.' : 'Сейчас нет сцен на решение: они рисуются, или аниматор ещё проверяет их лист кадров. Готовые появятся здесь сами.'));
    const more = list.length > shown.length || all
      ? h('button', { class: 'btn small', type: 'button', onclick: () => { S.groups.scenesAll = !all; S.sigs.scenes = null; renderScenes(v); } }, all ? 'Показать только ждущие решения' : `Показать все сцены (${list.length})`)
      : null;
    box.replaceChildren(head, h('div', { class: 'scene-list' }, ...shown.map(row)), more);
    box.hidden = false;
  });
}

function seek(t, { play = false } = {}) {
  if (!video) return;
  const d = dur();
  const to = Math.max(0, Math.min(d > 0 ? d - 0.01 : t, t));
  try { video.currentTime = to; } catch { /* ролик ещё не загрузился */ }
  if (play) video.play().catch(() => {});
  tick();
}
const stepFrames = (n) => { video.pause(); seek(Math.round(video.currentTime * FPS + n) / FPS + 0.001); };

function renderTimeline(v) {
  const list = notesFor(v, S.site.notes);
  const d = dur();
  const segs = byParts(v) ? (v.parts || []).map((p) => ({ start: p.start, dur: p.dur, label: partLabel(p), short: String(p.scene).split('/').pop() }))
    : (v.shots || []).map((s) => ({ start: s.start, dur: s.dur, label: `План ${s.n}`, short: String(s.n) }));
  once('timeline', [v.id, d, segs, list.map((x) => [x.n.id, x.at, x.n.status, x.n.human?.kind, x.n.human?.until && Math.round((x.n.human.until - Date.now()) / 60000)]), S.hiNote], () => {
    $('tlParts').replaceChildren(...(d > 0 ? segs : []).map((s) => {
      const w = s.dur / d;
      return h('div', { class: 'tl-part', title: `${s.label}, начало ${fmtT(s.start)}`, style: { left: pct(frac(s.start)), width: pct(Math.min(w, 1 - frac(s.start))) } }, w > 0.035 ? s.short : '');
    }));
    $('tlMarks').replaceChildren(...(d > 0 ? list : []).filter((x) => x.at != null).map((x) => h('button', {
      class: `tl-mark ${x.n.status}${x.n.human ? ` k-${x.n.human.kind}` : ''}${S.hiNote === x.n.id ? ' hi' : ''}`, type: 'button', style: { left: pct(frac(x.at)) },
      title: `${fmtT(x.at)}: ${x.n.human ? humanLine(x.n.human) : STATUS[x.n.status] || ''}\n${String(x.n.text || '').slice(0, 140)}`,
      'aria-label': `Правка на ${fmtT(x.at)}, ${STATUS[x.n.status] || ''}`,
      onpointerdown: (e) => e.stopPropagation(),
      onclick: (e) => { e.stopPropagation(); openMark(x); },
    })));
    S.sigs.curSeg = null;
  });
}

/** нажали метку на шкале: перейти к месту, подсветить правку, показать её под шкалой */
function openMark(x) {
  video.pause();
  seek(x.at);
  S.hiNote = x.n.id; S.markNote = x.n.id;
  if (!FILTERS[S.filter](x.n)) S.filter = 'all';
  render();
  scrollNoteInPanel(x.n.id);
}

function scrollNoteInPanel(id) {
  const panel = $('notesPanel'), el = document.getElementById(`note-${id}`);
  if (!el || panel.scrollHeight <= panel.clientHeight + 4) return;      // на телефоне список не прокручивается сам: страницу не дёргаем
  panel.scrollTo({ top: Math.max(0, el.offsetTop - 110), behavior: 'smooth' });
}

function renderMarkInfo(v) {
  const box = $('markInfo');
  const x = S.markNote == null ? null : notesFor(v, S.site.notes).find((y) => y.n.id === S.markNote);
  once('markInfo', x ? [x.n.id, x.n.status, x.n.text, x.at] : null, () => {
    if (!x) { box.hidden = true; box.replaceChildren(); return; }
    box.hidden = false;
    box.replaceChildren(
      h('div', { class: 'mi-body' },
        h('div', { class: 'n-top' }, h('b', null, fmtT(x.at)), h('span', { class: `chip ${STATUS_CHIP[x.n.status] || 'grey'}` }, STATUS[x.n.status] || x.n.status), h('span', { class: 'n-by' }, authorWords(x.n))),
        h('div', { class: 'mi-text' }, x.n.text),
        h('button', { class: 'btn small', type: 'button', onclick: () => { const el = document.getElementById(`note-${x.n.id}`); if (el) el.scrollIntoView({ block: 'center', behavior: 'smooth' }); } }, 'Показать в списке правок')),
      h('button', { class: 'btn quiet small', type: 'button', 'aria-label': 'Закрыть', onclick: () => { S.markNote = null; S.hiNote = null; render(); } }, 'Закрыть'));
  });
}

/** бегунок, место словами и подсветка текущей сцены: зовётся часто, поэтому трогает только изменившееся */
function tick() {
  const v = cur();
  if (!v || !video) return;
  const t = video.currentTime || 0, d = dur();
  $('tlHead').style.left = pct(frac(t));
  const words = placeWords(v, t);
  const inPart = byParts(v) && words !== fmtT(t);
  const total = d > 0 ? (inPart ? `в ролике ${fmtT(t)} из ${fmtT(d)}` : `из ${fmtT(d)}`) : '';
  const text = `${words}|${total}`;
  if (S.sigs.place !== text) {
    S.sigs.place = text;
    $('place').replaceChildren('Сейчас: ', words, h('small', null, total));
  }
  const segs = byParts(v) ? v.parts || [] : v.shots || [];
  const idx = segs.findIndex((s) => t >= s.start - 1e-6 && t < s.start + s.dur);
  if (S.sigs.curSeg !== idx) {
    S.sigs.curSeg = idx;
    const kids = $('tlParts').children;
    for (let i = 0; i < kids.length; i++) kids[i].classList.toggle('cur', i === idx);
  }
}

// ---------- написать правку
function grabFrame() {
  const w = video.videoWidth, hgt = video.videoHeight;
  if (!w || !hgt || video.readyState < 2) return null;
  const k = Math.min(1, 1280 / w);
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(w * k)); c.height = Math.max(1, Math.round(hgt * k));
  try {
    c.getContext('2d').drawImage(video, 0, 0, c.width, c.height);
    for (const q of [0.86, 0.7, 0.5]) {
      const url = c.toDataURL('image/jpeg', q);
      if (url.startsWith('data:image/jpeg') && url.length < 3_900_000) return url;      // сервер берёт картинку до 4 МБ
    }
  } catch { /* кадр снять нельзя: правка уйдёт без картинки */ }
  return null;
}

/** версия ролика из адреса (/files/...?v=<время файла>) */
const verOf = (url) => { const m = /[?&]v=(\d{9,})/.exec(String(url || '')); return m ? Number(m[1]) : null; };
/** смотрит ли автор прежнюю версию этого места (список инженера 26.11.2026, п. 15: 47 правок из 289 написаны к уже
 *  перерисованной версии): у ролика вышла новая версия или сцена этого места перерисована после сборки, которую он
 *  смотрит. { kind: 'new' | 'scene', id?, text } или null */
function outdated(v, place) {
  if (!v.pending && S.curUrl && v.url && S.curUrl !== v.url) return { kind: 'new', text: 'Вы смотрите прежнюю версию ролика: уже вышла новая, возможно, это в ней исправлено.' };
  const watched = verOf(S.curUrl);
  if (watched && place?.scene && place.scene !== v.id) {
    const sv = (S.site?.videos || []).find((x) => x.kind === 'scene' && x.id === place.scene && !x.pending && x.url);
    const at = sv ? Date.parse(sv.updated) : NaN;
    if (at > watched + 2000) return { kind: 'scene', id: sv.id, text: `Эта сцена перерисована после версии, которую вы смотрите (в ${new Date(at).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}): возможно, это уже исправлено.` };
  }
  return null;
}

function openComposer() {
  const v = cur();
  if (!v || !video) return;
  if (S.composer) { $('cText').focus(); return; }
  // ролик перерисовывается или ещё пишется и в плеере его нет: правка без кадра, к началу ролика (время можно написать
  // словами); открытая версия остаётся в плеере и годится для правки и во время перерисовки
  const here = S.loadedId === v.id;
  if (here) video.pause();
  const t = here ? video.currentTime || 0 : 0;
  const { part, ...place } = placeAt(v, t);
  const image = here ? grabFrame() : null;
  // что смотрит автор: ролик и его загруженная версия (студия сверит, не прежняя ли это версия, и ответит под правкой)
  const seen = here && S.curUrl ? { video: v.id, url: S.curUrl } : null;
  const old = here ? outdated(v, place) : null;
  S.composer = { videoId: v.id, t, place, image, seen, old };
  $('cOld').hidden = !old;
  if (old) { $('cOldText').textContent = old.text; $('cOldBtn').textContent = old.kind === 'scene' ? 'Открыть новую сцену с этого места' : 'Показать новую с этого места'; }
  $('cFrame').hidden = !image; $('cNoFrame').hidden = !!image;
  if (image) $('cFrame').src = image; else $('cFrame').removeAttribute('src');
  // у фильма, части которого перерисованы после сборки, сцена этого места не известна: правка ляжет на время в ролике
  $('cPlace').textContent = !here ? 'Ролик сейчас обновляется, кадра нет: правка запишется к ролику целиком. Напишите в тексте, к какому месту она (например, «1:20, акула»).' : `Правка к месту: ${placeWords(v, t)}${v.kind === 'film' && part ? ` (в ролике ${fmtT(t)})` : v.partsStale ? ' в ролике. Сцена для этой версии ролика не известна: правка запишется ко времени в ролике' : ''}`;
  $('cError').hidden = true;
  $('composer').hidden = false; $('noteBar').hidden = true;
  $('player').classList.add('composing');   // ролик становится ниже: текст правки и ролик видны вместе, без прокрутки
  $('cText').focus();
  $('composer').scrollIntoView({ block: 'nearest' });
}

function closeComposer() {
  if (!S.composer) return;
  S.composer = null;
  $('composer').hidden = true; $('noteBar').hidden = false;
  $('player').classList.remove('composing');
  $('cText').value = ''; $('cError').hidden = true;
  $('cFrame').removeAttribute('src');
}

async function saveComposer() {
  const c = S.composer;
  if (!c) return;
  const text = $('cText').value.trim();
  const err = $('cError');
  if (!text) { err.textContent = 'Напишите, что нужно исправить.'; err.hidden = false; $('cText').focus(); return; }
  const btn = $('cSave');
  btn.disabled = true; btn.textContent = 'Сохраняем...';
  err.hidden = true;
  try {
    const res = await api('POST', '/api/notes', { text, ...c.place, ...(c.seen ? { seen: c.seen } : {}), ...(c.image ? { image: c.image } : {}) });
    S.epoch++;
    const me = S.site.me || {};
    const { imagePath, ...saved } = res?.note || {};
    const note = { id: `new-${Date.now()}`, created: new Date().toISOString(), author: me.role === 'owner' ? 'owner' : 'manager', by: me.role === 'owner' ? undefined : me.name, text, status: 'open', ...c.place, imageUrl: c.image || undefined, ...saved };
    S.site.notes = [...(S.site.notes || []), note];
    S.hiNote = note.id; S.markNote = null; S.filter = S.filter === 'fixed' ? 'all' : S.filter;
    closeComposer();
    if (res?.imageDropped) { note.imageUrl = undefined; toast('Правка сохранена без кадра: место для кадров на студии закончилось', true); }
    else toast('Правка сохранена. Исправлять начнут все ваши правки сразу, когда вы закончите писать');
    render();
    scrollNoteInPanel(note.id);
    refresh();
  } catch (e) {
    if (e.status === 401) { toLogin(); return; }
    err.textContent = e.status === 413 ? 'Кадр получился слишком большим. Попробуйте ещё раз.' : e.status === 429 ? e.message : `Сохранить не получилось. ${e.message}`;
    err.hidden = false;
  } finally {
    btn.disabled = false; btn.textContent = 'Сохранить';
  }
}

// ---------- правки к ролику
const clock = (ms) => new Date(ms).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
/** статус правки словами для человека (его считает студия: human { kind, text с %T, time }); время в часах зрителя */
function humanLine(hs) {
  if (!hs || !hs.text) return '';
  if (!hs.time) return hs.text.replace(/ \(до %t\)| \(начата %T\)| %T/g, '').replace('%t', '');
  const d = new Date(hs.time), n = new Date(), hm = d.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
  const day = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(), diff = Math.round((day(n) - day(d)) / 86400000);
  const phrase = diff === 0 ? `в ${hm}` : diff === 1 ? `вчера в ${hm}` : `${String(d.getDate()).padStart(2, '0')}.${String(d.getMonth() + 1).padStart(2, '0')} в ${hm}`;
  const left = hs.until ? (hs.until > Date.now() ? `, ≈ ${Math.max(1, Math.round((hs.until - Date.now()) / 60000))} мин` : hs.over && Date.now() > hs.over ? ', идёт дольше обычного' : ', вот-вот') : '';
  return hs.text.replace('%t', hm).replace('%T', phrase) + (hs.kind === 'working' ? left : '');
}
/** «Я закончил правки»: пачка закрывается сразу, правки уходят исполнителям */
async function settleBatch() {
  if (S.settling) return;
  S.settling = true; S.sigs.batch = null; renderNotes();
  try {
    const r = await api('POST', '/api/notes/settle', {});
    toast(r.closed ? `Правки переданы в работу: ${r.closed}` : 'Правки уже переданы');
    await refresh();
  } catch (e) {
    if (e.status === 401) { toLogin(); return; }
    toast(e.status === 429 ? e.message : `Не получилось: ${e.message}`, true);
  } finally { S.settling = false; S.sigs.batch = null; S.sigs.notes = null; renderNotes(); }
}
async function patchNote(id, patch, okText) {
  try {
    await api('PATCH', `/api/notes/${encodeURIComponent(id)}`, patch);
    S.epoch++;
    const n = (S.site.notes || []).find((x) => x.id === id);
    if (n) {
      const me = S.site.me || {};
      const entry = { time: new Date().toISOString(), author: me.role === 'owner' ? 'owner' : 'manager', by: me.role === 'owner' ? undefined : me.name, ...(patch.status ? { from: n.status, status: patch.status } : {}), ...(patch.msg ? { msg: patch.msg } : {}) };
      if (patch.status) n.status = patch.status;
      n.history = [...(n.history || []), entry];
    }
    S.reply = null;
    toast(okText);
    S.sigs.notes = null;
    render(); refresh();
    return true;
  } catch (e) {
    if (e.status === 401) { toLogin(); return false; }
    toast(e.status === 429 ? e.message : `Не получилось: ${e.message}`, true);
    return false;
  }
}

function replyForm(n) {
  const reopen = S.reply.kind === 'reopen';
  const ta = h('textarea', { rows: 3, maxlength: 4000, id: 'replyText', placeholder: reopen ? 'Например: лицо всё ещё закрыто рукой' : 'Что ещё важно знать тому, кто исправляет' });
  const err = h('div', { class: 'error', role: 'alert', hidden: true });
  const send = h('button', { class: 'btn primary', type: 'button' }, reopen ? 'Вернуть в работу' : 'Отправить');
  const close = () => { S.reply = null; S.sigs.notes = null; renderNotes(); };
  send.addEventListener('click', async () => {
    const msg = ta.value.trim();
    if (!msg) { err.textContent = reopen ? 'Напишите, что осталось не так: без этого исправить не смогут.' : 'Напишите уточнение.'; err.hidden = false; ta.focus(); return; }
    send.disabled = true;
    const ok = await patchNote(n.id, reopen ? { status: 'open', msg } : { msg }, reopen ? 'Правка возвращена в работу' : 'Уточнение отправлено');
    if (!ok) send.disabled = false;
  });
  ta.addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) send.click(); if (e.key === 'Escape') { e.stopPropagation(); close(); } });
  return h('div', { class: 'n-form' },
    h('label', { for: 'replyText' }, reopen ? 'Что осталось не так?' : 'Уточнение к правке'),
    ta, err,
    h('div', { class: 'row' }, send, h('button', { class: 'btn', type: 'button', onclick: close }, 'Отмена')));
}

function noteCard(x, v) {
  const n = x.n;
  const go = () => {
    if (x.at == null) return;
    video.pause(); seek(x.at);
    S.hiNote = n.id; S.markNote = null;
    render();
    $('player').querySelector('.video-wrap').scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  };
  const where = x.part ? partLabel(x.part)
    : x.lost ? `${partLabel(x.lost)}: место в этой версии ролика не известно`
      : x.general ? (n.scene ? `Сцена ${n.scene}: ролика сейчас нет в списке` : n.group || '')
        : v && v.kind !== 'film' && n.shot != null ? `план ${n.shot}` : '';
  // длинный ответ (обычно агента) показан в четыре строки, целиком по кнопке; раскрытое помнится, пока страница открыта
  const replies = repliesOf(n).map((e, i) => {
    const key = `${n.id}:${e.time || i}`;
    const long = String(e.msg).length > 240 || String(e.msg).split('\n').length > 4;
    const text = h('span', { class: long && !S.openReplies.has(key) ? 'clamp' : null }, e.msg);
    const more = long ? h('button', { class: 'n-more', type: 'button', 'aria-expanded': String(S.openReplies.has(key)) }, S.openReplies.has(key) ? 'свернуть' : 'показать целиком') : null;
    if (more) more.addEventListener('click', () => {
      const openNow = !S.openReplies.has(key);
      if (openNow) S.openReplies.add(key); else S.openReplies.delete(key);
      text.classList.toggle('clamp', !openNow);
      more.textContent = openNow ? 'свернуть' : 'показать целиком';
      more.setAttribute('aria-expanded', String(openNow));
    });
    return h('div', { class: 'n-reply' },
      h('b', null, `${e.author === 'agent' ? 'Ответ агента' : authorWords(e).replace(/^./, (ch) => ch.toUpperCase())}${e.time ? `, ${when(e.time)}` : ''}`),
      text, more);
  });
  const replying = S.reply && S.reply.id === n.id;
  const ask = (kind) => () => { S.reply = { id: n.id, kind }; S.sigs.notes = null; renderNotes(); const ta = $('replyText'); if (ta) ta.focus(); };
  let actions = null;
  if (replying) actions = replyForm(n);
  else if (String(n.id).startsWith('new-')) actions = null;            // только что сохранена: ждём настоящий номер от студии
  else if (n.status === 'fixed') actions = h('div', { class: 'n-actions' },
    // запрос не прошёл (нет связи, предел правок): кнопка снова работает, а не остаётся серой
    h('button', { class: 'btn good', type: 'button', onclick: async (e) => { const b = e.currentTarget; b.disabled = true; const ok = await patchNote(n.id, { status: 'verified' }, 'Принято'); if (!ok) b.disabled = false; } }, 'Принято'),
    h('button', { class: 'btn', type: 'button', onclick: ask('reopen') }, 'Не исправлено'));
  else if (n.status === 'verified') actions = h('div', { class: 'n-actions' }, h('button', { class: 'btn quiet small', type: 'button', onclick: ask('reopen') }, 'Вернуть в работу'));
  else actions = h('div', { class: 'n-actions' }, h('button', { class: 'btn quiet small', type: 'button', onclick: ask('comment') }, 'Добавить уточнение'));
  // кадр не загрузился (файл убрали): карточка остаётся без картинки, а не с битым значком
  const lost = (e) => { const card = e.currentTarget.closest('.note'); e.currentTarget.closest('.n-thumb').remove(); if (card) card.classList.add('noimg'); };
  return h('article', { class: `note ${n.status}${n.imageUrl ? '' : ' noimg'}${S.hiNote === n.id ? ' hi' : ''}`, id: `note-${n.id}` },
    n.imageUrl ? h('button', { class: 'n-thumb', type: 'button', title: 'Перейти к этому месту ролика', onclick: go }, h('img', { src: n.imageUrl, alt: 'Кадр правки', loading: 'lazy', onerror: lost })) : null,
    h('div', { class: 'n-body' },
      h('div', { class: 'n-top' },
        x.at != null ? h('button', { class: 'n-time', type: 'button', title: 'Перейти к этому месту ролика', onclick: go }, fmtT(x.at)) : h('span', { class: 'n-noplace' }, x.general ? (n.scene ? 'ролика нет' : 'общая правка') : 'без места в ролике'),
        h('span', { class: `chip ${STATUS_CHIP[n.status] || 'grey'}` }, STATUS[n.status] || n.status)),
      where ? h('div', { class: 'n-place' }, where) : null,
      h('div', { class: 'n-text' }, n.text),
      n.human ? h('div', { class: `n-human ${n.human.kind}` }, humanLine(n.human), n.human.kind === 'ready' && x.at != null ? h('button', { class: 'n-more', type: 'button', onclick: go }, 'смотреть это место') : null) : null,
      h('div', { class: 'n-by' }, `Написал: ${authorWords(n)}${n.created ? `, ${when(n.created)}` : ''}`),
      replies,
      actions));
}

function renderNotes() {
  const v = cur();
  const list = isGeneral() ? general() : v ? notesFor(v, S.site.notes) : [];
  const title = isGeneral() ? 'Общие правки (без ролика)' : 'Правки к этому ролику';
  if ($('notesTitle').textContent !== title) $('notesTitle').textContent = title;
  const counts = { all: list.length, open: list.filter((x) => FILTERS.open(x.n)).length, fixed: list.filter((x) => FILTERS.fixed(x.n)).length };
  once('filter', [counts, S.filter], () => {
    const names = { all: 'Все', open: 'Открытые', fixed: 'Исправленные' };
    for (const b of $('filter').querySelectorAll('button')) {
      const f = b.dataset.filter;
      b.textContent = `${names[f]} ${counts[f]}`;
      b.classList.toggle('on', f === S.filter);
      b.setAttribute('aria-pressed', String(f === S.filter));
    }
  });
  // пачка: пока человек пишет правки одну за другой, исправлять по ним не начинают (lib/notes.mjs, settling): говорим
  // ему об этом, чтобы он не ждал переделки после каждой
  {
    // (что правка ещё в пачке, говорит студия: human.kind 'writing' и время, до которого ждут; кнопка «Я закончил правки»
    // закрывает пачку сразу: правки уходят исполнителям, не дожидаясь трёх минут)
    const me = S.site.me || {}, mine = (S.site.notes || []).filter((n) => n.human?.kind === 'writing' && (me.role === 'owner' ? n.author === 'owner' : n.author === 'manager' && n.by === me.name));
    const until = Math.max(0, ...mine.map((n) => n.human.time || 0)), open = mine.length > 0 && Date.now() < until;
    const el = $('batchInfo');
    once('batch', [open, mine.length, until, S.settling], () => {
      el.hidden = !open;
      if (!open) { el.replaceChildren(); return; }
      el.replaceChildren(
        h('span', null, `Ваши правки приняты (${mine.length}). Пишите спокойно: исправлять начнут все сразу, когда вы закончите. Если ничего не добавите, передадим их в работу в ${clock(until)}.`),
        h('button', { class: 'btn good small batch-done', type: 'button', disabled: !!S.settling, onclick: settleBatch }, S.settling ? 'Передаём...' : 'Я закончил правки: передать в работу сейчас'));
    });
  }
  // пока человек пишет ответ в списке, список не перестраиваем: текст не должен пропасть
  if (S.reply && $('replyText') && S.sigs.notes != null) return;
  const shown = list.filter((x) => FILTERS[S.filter](x.n));
  const data = [S.selId, S.filter, S.hiNote, S.reply, shown.map((x) => [x.n.id, x.at, x.n.status, x.n.text, x.n.imageUrl && String(x.n.imageUrl).slice(0, 120), x.n.human && [x.n.human.kind, x.n.human.time], x.n.author, x.n.by, x.n.created, (x.n.history || []).length, x.lost?.scene]), new Date().getDate()];
  once('notes', data, () => {
    const box = $('noteList');
    if (!v && !isGeneral()) { box.replaceChildren(); return; }
    if (!shown.length) {
      const text = !list.length ? (isGeneral() ? 'Общих правок нет.' : 'К этому ролику пока нет правок. Остановите ролик на нужном месте и нажмите «Написать правку».')
        : S.filter === 'open' ? 'Открытых правок нет: всё исправлено или проверено.' : 'Исправленных правок пока нет.';
      box.replaceChildren(h('div', { class: 'note-empty' }, text));
      return;
    }
    box.replaceChildren(...shown.map((x) => noteCard(x, v)));
  });
}

// ---------- события страницы
function initReview() {
  video = $('video');
  video.addEventListener('timeupdate', () => seqTick());
  video.addEventListener('ended', () => seqTick(true));
  $('tabWait').addEventListener('click', () => goHome('wait'));
  $('tabRel').addEventListener('click', () => goHome('releases'));
  $('tabMore').addEventListener('click', () => goHome('video'));
  // досмотрели ролик: решение по его сценам сразу под глазами (список инженера, п. 10: кнопки решения в конце просмотра)
  video.addEventListener('ended', () => {
    const b = $('scenesBox');
    if (b && !b.hidden && b.querySelector('button.good')) { b.scrollIntoView({ behavior: 'smooth', block: 'center' }); b.classList.add('flash'); setTimeout(() => b.classList.remove('flash'), 2500); }
  });

  // как пользоваться: закрыли один раз, и подсказка больше не показывается сама
  const help = $('help');
  help.hidden = true;   // справка открывается кнопкой, сама место на экране не занимает
  $('helpClose').addEventListener('click', () => { help.hidden = true; store.set('review.help', 'closed'); });
  $('helpBtn').addEventListener('click', () => { help.hidden = !help.hidden; if (help.hidden) store.set('review.help', 'closed'); else help.scrollIntoView({ block: 'nearest' }); });

  $('logoutBtn').addEventListener('click', async () => { try { await api('POST', '/api/logout', {}); } catch { /* всё равно на вход */ } location.replace('/login'); });

  $('whoMore').addEventListener('click', () => { S.showAllWorkers = !S.showAllWorkers; renderWorkers(); });
  $('whoToggle').addEventListener('click', () => {
    const open = $('who').classList.toggle('open');
    $('whoToggle').setAttribute('aria-expanded', String(open));
  });
  $('videosToggle').addEventListener('click', () => {
    const open = $('videosPanel').classList.toggle('open');
    $('videosToggle').textContent = open ? 'Свернуть' : 'Выбрать другой';
    $('videosToggle').setAttribute('aria-expanded', String(open));
  });

  $('filter').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-filter]');
    if (!b) return;
    S.filter = b.dataset.filter; S.reply = null; S.sigs.notes = null;
    renderNotes();
  });

  // перемотка и скорость
  document.querySelector('.steps-row').addEventListener('click', (e) => {
    const b = e.target.closest('button');
    if (!b) return;
    if (b.dataset.seek) seek(video.currentTime + Number(b.dataset.seek));
    else if (b.dataset.frame) stepFrames(Number(b.dataset.frame));
  });
  $('speed').addEventListener('click', (e) => {
    const b = e.target.closest('button[data-speed]');
    if (!b) return;
    video.playbackRate = Number(b.dataset.speed);
    for (const x of $('speed').querySelectorAll('button')) x.classList.toggle('on', x === b);
  });

  // шкала: нажать или провести пальцем
  const tl = $('timeline');
  let drag = false;
  const seekAt = (e) => { const r = tl.getBoundingClientRect(); if (r.width > 0) seek(((e.clientX - r.left) / r.width) * dur()); };
  tl.addEventListener('pointerdown', (e) => { if (e.button > 0) return; drag = true; try { tl.setPointerCapture(e.pointerId); } catch { /* */ } seekAt(e); });
  tl.addEventListener('pointermove', (e) => { if (drag) seekAt(e); });
  const stop = () => { drag = false; };
  tl.addEventListener('pointerup', stop); tl.addEventListener('pointercancel', stop);

  // плеер
  let raf = 0;
  const loop = () => { tick(); raf = video.paused || video.ended ? 0 : requestAnimationFrame(loop); };
  video.addEventListener('play', () => { if (!raf) raf = requestAnimationFrame(loop); });
  for (const ev of ['timeupdate', 'seeked', 'seeking', 'pause', 'durationchange']) video.addEventListener(ev, tick);
  video.addEventListener('error', () => { if (video.getAttribute('src')) $('videoError').hidden = false; });
  video.addEventListener('loadeddata', () => { $('videoError').hidden = true; });
  $('newVersionBtn').addEventListener('click', () => { const v = cur(); if (v && !v.pending && !S.gone) loadVideo(v, video.currentTime || 0); });
  // правка к прежней версии: открыть новую версию с того же места (ролик целиком или ролик сцены)
  $('cOldBtn').addEventListener('click', () => {
    const c = S.composer;
    if (!c?.old) return;
    if ($('cText').value.trim()) { toast('Сначала сохраните или отмените начатую правку', true); return; }
    const { old, t, place } = c;
    closeComposer();
    if (old.kind === 'new') { const v = cur(); if (v && !v.pending && !S.gone) loadVideo(v, t); return; }
    if (old.kind === 'scene' && old.id) {
      selectVideo(old.id);
      const to = () => seek(place.time || 0);
      if (S.loadedId === old.id && video?.readyState >= 1) to(); else video?.addEventListener('loadedmetadata', to, { once: true });
    }
  });

  // правка
  $('noteBtn').addEventListener('click', openComposer);
  $('noteOver').addEventListener('click', openComposer);
  $('cSave').addEventListener('click', saveComposer);
  $('cCancel').addEventListener('click', closeComposer);
  $('cText').addEventListener('keydown', (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); saveComposer(); } });

  // клавиши: пробел, стрелки, запятая и точка, N
  document.addEventListener('keydown', (e) => {
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.altKey) return;
    const el = e.target;
    const typing = el instanceof HTMLElement && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT' || el.isContentEditable);
    if (e.code === 'Escape') { if (S.composer) closeComposer(); return; }
    if (typing || !cur()) return;
    const onVideo = el === video;                                         // у самого плеера пробел и стрелки свои
    const onControl = el instanceof HTMLElement && !!el.closest('button, summary, a');
    if (e.code === 'Space') { if (onVideo || onControl) return; e.preventDefault(); if (video.paused) video.play().catch(() => {}); else video.pause(); }
    else if (e.code === 'ArrowLeft' || e.code === 'ArrowRight') {
      if (onVideo) return;
      e.preventDefault();
      const sign = e.code === 'ArrowLeft' ? -1 : 1;
      if (e.shiftKey) stepFrames(sign); else seek(video.currentTime + sign * 5);
    }
    else if (e.code === 'Comma') { e.preventDefault(); stepFrames(-1); }
    else if (e.code === 'Period') { e.preventDefault(); stepFrames(1); }
    else if (e.code === 'KeyN') { e.preventDefault(); openComposer(); }
  });

  // ссылка на ролик (#v=<id>) открыта в уже открытой странице или адрес поменяли руками
  window.addEventListener('hashchange', () => {
    const rid = hashRelease();
    if (rid && (S.view !== 'release' || S.rel !== rid)) { S.view = 'release'; S.rel = rid; S.sigs.releases = null; render(); return; }
    const id = hashVideo();
    if (id && S.view !== 'video') { S.view = 'video'; render(); }
    if (!id || id === S.selId || !S.site) return;
    if (id === GENERAL || (S.site.videos || []).some((v) => v.id === id)) selectVideo(id);
  });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
  window.addEventListener('beforeunload', (e) => { if ((S.composer && $('cText').value.trim()) || ($('replyText') && $('replyText').value.trim())) { e.preventDefault(); e.returnValue = ''; } });
  refresh();
}

if (typeof document !== 'undefined') {
  const page = document.body.dataset.page;
  if (page === 'login') initLogin();
  else if (page === 'review') initReview();
}
