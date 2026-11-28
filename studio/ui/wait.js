// Вкладка «Ждёт тебя» студии (просьба владельца 26.11.2026): первая, со счётчиком на ярлыке; только то, что ждёт решения
// или действия владельца, по одному пункту, крупно, с кнопкой — черновик выпуска целиком, монтаж выпуска на одобрение,
// его собственные дела (пополнить счёт OpenAI, разрешить автозапуск студии).
// Пусто — «Сейчас от вас ничего не нужно, следующее: … около ЧЧ:ММ». Ничего поштучного и технического.
//
// Просмотр внутри студии (владелец 26.11.2026: «вкладка "Ждёт тебя" будто открывает другое приложение — всё должно быть
// в одном приложении, локально»): черновик целиком и монтаж смотрятся прямо в этой вкладке (#wait/draft/<выпуск>,
// #wait/montage/<выпуск>), под шапкой и вкладками студии. В просмотре:
//   - плеер и шкала сцен с названиями и правками людей;
//   - «Правка здесь» к месту: кадр, сцена, время и план, как в окне сцен;
//   - решение по всему ролику.
// Решения и правки идут прежним путём: POST /api/review (на порту студии решает владелец) и POST /api/notes. Сайт проверки
// (/review) остаётся для менеджера снаружи; со студии, открытой через ворота, кнопки ведут туда.
// Данные: /api/releases (studio/lib/releases.mjs waitingFor), ролики и части — /api/state (episodes).
import { h, api, toast } from './util.js';

/** время для человека: 2:11, 24:10 (без долей секунды) */
const mmss = (sec) => { const s = Math.max(0, Math.floor(Number(sec) || 0)); return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; };

const V = { root: null, data: null, at: 0, ctx: {}, view: null, onCount: null };
let W = { key: null };   // открытый просмотр

/** число пунктов для ярлыка вкладки (app.js renderBadges) */
export const count = () => V.data?.waiting?.count || 0;

export function load(onDone, force = false) {
  if (!force && Date.now() - V.at < 15000) return;
  V.at = Date.now();
  fetch('/api/releases').then((r) => (r.ok ? r.json() : null)).then((x) => { if (x) { V.data = x; render(); onDone?.(); } }).catch(() => {});
}

/** вид вкладки из адреса: #wait — список; #wait/draft/<выпуск>, #wait/montage/<выпуск> — просмотр */
const parseView = (s) => { const m = /^(draft|montage)\/([\w-]+)$/.exec(String(s || '')); return m ? { kind: m[1], ep: m[2] } : null; };

export function show(root, onCount, ctx = {}) {
  V.root = root; V.onCount = onCount; V.ctx = ctx;
  const view = parseView(ctx.view);
  V.view = view && !ctx.guest ? view : null;
  render();
  load(onCount);
}
/** вкладку закрыли: ролик на паузу */
export function hide() { try { W.video?.pause(); } catch { /* */ } }
/** Черновик везде назван «черновик анимации», и под заголовком просмотра крупно сказано, что в нём оценивать: владелец
 *  27.11.2026 принял черновик пляжа за монтаж («тут просто тишина, не хватает звуков. Это же всё-таки монтаж»). */
const DRAFT_WHAT = 'Это черновик анимации: оцениваете картинку. Звук черновой. Музыку, звуки и резы делает монтаж после одобрения.';
const draftName = (title) => `Черновик анимации «${title}»`;

/** начата правка: окно не перезагружается само (app.js, событие reload) */
export const busy = () => !!(W.compose && W.composer?.querySelector('textarea')?.value.trim());
/** перед перезагрузкой окна: место в ролике, чтобы вернуться туда же */
export function remember() { try { if (W.video && W.key) sessionStorage.setItem('studio-watch', JSON.stringify({ key: W.key, t: W.video.currentTime })); } catch { /* */ } }

function render() {
  if (!V.root) return;
  if (V.view) { renderWatch(); return; }
  closeWatch();
  if (!V.data) return;
  const w = V.data.waiting || { items: [], count: 0 }, rels = V.data.releases || [];
  const open = (kind, ep) => {
    // студия, открытая через ворота (менеджер или владелец снаружи): смотреть и решать на сайте проверки
    if (V.ctx.guest) { location.href = `/review/#r=${encodeURIComponent(ep)}${kind === 'draft' ? '&draft=1' : ''}`; return; }
    V.ctx.go?.(`wait/${kind}/${ep}`);
  };
  // карточку черновика называет страница: так название видно без перезапуска студии; сервер говорит то же (releases.mjs: waitingFor)
  const cardTitle = (x) => (x.kind === 'draft' ? `${draftName(rels.find((r) => r.id === x.ep)?.title || x.ep)} — посмотреть картинку и одобрить` : x.title);
  const item = (x) => h('article', { class: `wait-card ${x.kind}` },
    h('div', { class: 'wait-card-t' }, cardTitle(x)),
    x.sub ? h('div', { class: 'muted' }, x.sub) : null,
    x.kind === 'draft' || x.kind === 'montage' ? h('button', { class: 'btn wait-go', type: 'button', onclick: () => open(x.kind, x.ep) }, x.button || 'Смотреть') : null);
  V.root.replaceChildren(h('div', { class: 'wait-tab' },
    h('h1', null, w.count ? 'Ждёт вас' : 'Сейчас от вас ничего не нужно'),
    w.count ? h('div', { class: 'wait-cards' }, ...w.items.map(item)) : h('div', { class: 'wait-next' }, w.next ? `Следующее: ${w.next}.` : 'Когда что-то будет готово, оно появится здесь.'),
    h('div', { class: 'wait-rels' }, ...rels.map((r) => h('div', null, h('b', null, r.title), ` — готов на ${r.percent}%. `, h('span', { class: 'muted' }, r.left))))));
}

// ==================================================================== просмотр черновика целиком и монтажа
/** ролик просмотра в студии: черновик — сборка фильма (пляж) или черновик фильма (эп.1), монтаж — ролик монтажа */
function episodeOf(q, r) {
  const eps = V.ctx.episodes?.() || [];
  if (q.kind === 'montage') return eps.find((e) => e.montage && (e.film === q.ep || e.id === `${q.ep}-montage`)) || null;
  // сначала черновик фильма одним планом (<эп>-film): у эпизода 1 под id «episode1» лежит старый ролик трёх сцен
  // (episode1-scenes1-3-r3.mp4), и по r.draft.id панель играла его вместо черновика 22:42 (26.11.2026)
  return eps.find((e) => !e.piece && !e.montage && e.id === `${q.ep}-film`)
    || eps.find((e) => r?.draft?.id && e.id === r.draft.id)
    || eps.find((e) => !e.piece && !e.montage && e.id === q.ep && e.film === q.ep) || null;
}
/** сцены на шкале: у монтажа подряд идущие клипы одной части — один отрезок */
function segsOf(epi, r, kind) {
  const byKey = new Map((r?.scenes || []).map((s) => [s.key, s]));
  const out = [];
  for (const p of epi.parts || []) {
    const last = out.at(-1);
    if (kind === 'montage' && last && last.scene === p.scene && Math.abs(last.start + last.dur - p.start) < 0.05) { last.dur = p.start + p.dur - last.start; continue; }
    const s = byKey.get(p.scene);
    out.push({ scene: p.scene, start: p.start, dur: p.dur, n: s?.n ?? null, title: s?.title || p.title || V.ctx.sceneById?.(p.scene)?.title || String(p.scene).split('/').pop() });
  }
  return out;
}
function shotAt(sc, t) {
  for (const s of sc?.shots || []) if (t >= s.start - 1e-6 && t < s.start + s.dur) return s.n;
  return sc?.shots?.length ? sc.shots.at(-1).n : null;
}
const segName = (s) => (s ? `${s.n ? `${s.n}. ` : ''}«${s.title}»` : '');
/** где время ролика: сцена (часть), время от её начала, план; у монтажа клип может начинаться не с начала части (at) */
function whereAt(time) {
  const parts = W.epi.parts || [];
  const end = parts.length ? parts.at(-1).start + parts.at(-1).dur : 0;
  const p = parts.find((x) => time >= x.start - 1e-6 && time < x.start + x.dur) || (parts.length && time >= end - 0.05 ? parts.at(-1) : null);
  if (!p) return { scene: 'episode', time, episodeTime: time, seg: null, label: `ролик, ${mmss(time)}` };
  const st = Math.max(0, time - p.start) + (p.at || 0);
  // (на самой последней секунде время чуть больше конца отрезка: тогда последний отрезок этой сцены, начавшийся раньше)
  const seg = W.segs.find((s) => s.scene === p.scene && time >= s.start - 1e-6 && time < s.start + s.dur + 1e-6)
    || W.segs.filter((s) => s.scene === p.scene && s.start <= time).at(-1) || null;
  const shot = shotAt(V.ctx.sceneById?.(p.scene), st);
  return { scene: p.scene, time: st, episodeTime: time, shot, seg, label: `сцена ${segName(seg) || p.scene}, ${mmss(st)} от её начала${shot ? `, план ${shot}` : ''} (в ролике ${mmss(time)})` };
}
/** место правки в ролике (как noteTimeIn окна сцен): часть той же сцены, в чьё время попадает правка */
function noteAt(n) {
  if (n.scene === 'episode') return n.episodeTime ?? n.time ?? null;
  let st = n.time;
  if (st == null && n.shot != null) { const sc = V.ctx.sceneById?.(n.scene); if (sc?.shots?.[n.shot - 1]) st = sc.shots[n.shot - 1].start + 0.05; }
  const p = (W.epi.parts || []).find((x) => x.scene === n.scene && (st == null || (st >= (x.at || 0) - 1e-6 && st < (x.at || 0) + x.dur + 1e-6)));
  return p ? p.start + (st == null ? 0 : st - (p.at || 0)) : null;
}

function renderWatch() {
  const q = V.view;
  const r = (V.data?.releases || []).find((x) => x.id === q.ep) || null;
  const epi = episodeOf(q, r);
  const key = `${q.kind}/${q.ep}/${epi?.video?.url || ''}`;
  if (W.key === key && W.el && V.root.contains(W.el)) { W.r = r; drawHead(); drawDecide(); drawMarks(); return; }
  // Собрана новая сборка того же ролика (адрес ролика сменился, 28.11.2026: владелец часами видел прежний монтаж):
  // просмотр берёт её сам и остаётся на том же месте. Пока пишется правка, ролик под ней не меняется.
  const same = !!W.key && W.q?.kind === q.kind && W.q?.ep === q.ep && !!W.video && !!epi?.video?.url && V.root.contains(W.el);
  if (same && busy()) return;
  const newBuild = same ? { t: W.video.currentTime || 0, paused: W.video.paused } : null;
  closeWatch();
  if (!epi?.video?.url) {
    V.root.replaceChildren(h('div', { class: 'wait-tab' }, backButton(),
      h('h1', null, q.kind === 'montage' ? 'Монтаж ещё собирается' : 'Черновик ещё собирается'),
      h('div', { class: 'muted' }, V.data ? 'Когда ролик соберётся, он откроется здесь.' : 'Загружаю...')));
    return;
  }
  buildWatch(q, r, epi, key, newBuild);
}
function backButton() {
  return h('button', { class: 'btn small ghost watch-back', type: 'button', onclick: () => leave() }, '← Ждёт тебя');
}
function leave() {
  if (busy()) { toast('Сначала сохраните или отмените начатую правку', 'bad'); W.composer?.querySelector('textarea')?.focus(); return; }
  closeWatch();
  V.ctx.go?.('wait');
}
function closeWatch() {
  if (!W.key) return;
  try { W.video?.pause(); } catch { /* */ }
  W = { key: null };
}

function buildWatch(q, r, epi, key, newBuild = null) {
  const segs = segsOf(epi, r, q.kind);
  const total = Number(epi.duration) || (segs.length ? segs.at(-1).start + segs.at(-1).dur : 0);
  const title = r?.title || q.ep;
  const video = h('video', { class: 'watch-video', src: epi.video.url, controls: true, preload: 'auto', playsinline: true });
  const strip = h('div', { class: 'watch-strip', title: 'сцены по порядку: щелчок — перейти к месту' });
  const play = h('div', { class: 'watch-play' });
  const marks = h('div', { class: 'watch-marks' });
  const nowEl = h('div', { class: 'watch-now-t' });
  const composer = h('div', { class: 'watch-compose', hidden: true });
  const decide = h('div', { class: 'watch-decide' });
  const pct = (t) => `${total ? Math.max(0, Math.min(100, (t / total) * 100)) : 0}%`;
  const segEls = segs.map((s) => h('div', { class: 'watch-seg', style: { left: pct(s.start), width: pct(s.dur) }, title: `${segName(s)}: с ${mmss(s.start)}, ${mmss(s.dur)}` }, h('span', null, segName(s))));
  strip.append(...segEls, marks, play);
  strip.addEventListener('click', (e) => {
    if (e.target.closest('.watch-mark')) return;
    const b = strip.getBoundingClientRect();
    if (!total || !b.width) return;
    video.currentTime = Math.max(0, Math.min(total - 0.05, ((e.clientX - b.left) / b.width) * total));
  });
  const el = h('div', { class: 'wait-tab watch' },
    h('div', { class: 'watch-top' }, backButton(),
      h('h1', { class: 'watch-title' }, q.kind === 'montage' ? `Монтаж «${title}»` : `${draftName(title)} целиком`),
      h('span', { class: 'muted watch-meta' }, '')),
    q.kind === 'draft' ? h('div', { class: 'watch-what' }, DRAFT_WHAT) : null,
    video, strip,
    h('div', { class: 'watch-now' }, nowEl,
      h('button', { class: 'btn primary watch-note', type: 'button', title: 'пауза, кадр и место в ролике сохранятся вместе с текстом', onclick: () => openComposer() }, 'Правка здесь')),
    composer, decide,
    h('div', { class: 'muted watch-hint' }, 'Правки пишите прямо по ходу, к месту: аниматор получит их со сценой, временем и кадром. Решение — внизу, можно и не досматривая.'));
  V.root.replaceChildren(el);
  W = { key, q, r, epi, segs, total, el, video, strip, play, marks, nowEl, composer, decide, segEls, opened: Date.now(), ended: false, compose: null, sure: null };
  const tick = () => {
    const t = video.currentTime || 0;
    play.style.left = pct(t);
    const w = whereAt(t);
    nowEl.textContent = `Сейчас: ${w.seg ? `сцена ${segName(w.seg)}, ${mmss(w.time)}` : mmss(t)} · ${mmss(t)} из ${mmss(total)}`;
    segEls.forEach((x, i) => x.classList.toggle('now', segs[i] === w.seg));
  };
  video.addEventListener('timeupdate', tick);
  video.addEventListener('seeked', tick);
  video.addEventListener('ended', () => { W.ended = true; drawDecide(); decide.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); });
  // вернуться на то же место после перезагрузки окна; иначе с начала и сразу смотреть (щелчок по кнопке уже был)
  let back = null;
  try { const x = JSON.parse(sessionStorage.getItem('studio-watch') || 'null'); if (x?.key === key) back = x.t; sessionStorage.removeItem('studio-watch'); } catch { /* */ }
  video.addEventListener('loadedmetadata', () => {
    const at = back ?? V.ctx.at;
    if (at != null && Number.isFinite(Number(at))) video.currentTime = Number(at);
    tick();
    if (newBuild) { video.currentTime = Math.max(0, Math.min(newBuild.t, (video.duration || newBuild.t) - 0.5)); tick(); }
    if (newBuild ? !newBuild.paused : back == null) video.play().catch(() => { /* без звука браузер может не дать начать сам: кнопка плеера */ });
  }, { once: true });
  drawHead(); drawMarks(); drawDecide(); tick();
  if (newBuild) toast(q.kind === 'montage' ? 'Собран новый монтаж: показан он, место то же' : 'Собран новый ролик: показан он, место то же');
}

/** заголовок: название выпуска приходит с /api/releases, и по прямой ссылке (#wait/draft/...) — позже ролика */
function drawHead() {
  if (!W.key) return;
  const title = W.r?.title || W.q.ep;
  W.el.querySelector('.watch-title').textContent = W.q.kind === 'montage' ? `Монтаж «${title}»` : `${draftName(title)} целиком`;
  W.el.querySelector('.watch-meta').textContent = `${mmss(W.total)} · сцен ${new Set(W.segs.map((s) => s.scene)).size}${W.r?.percent != null ? ` · выпуск готов на ${W.r.percent}%` : ''}`;
  // номера и названия сцен по сценарию — тоже из выпуска: шкала, построенная до него, получает их на месте
  if (W.r && !W.named) {
    W.named = true;
    const fresh = segsOf(W.epi, W.r, W.q.kind);
    if (fresh.length === W.segs.length) W.segs.forEach((s, i) => {
      s.n = fresh[i].n; s.title = fresh[i].title;
      W.segEls[i].title = `${segName(s)}: с ${mmss(s.start)}, ${mmss(s.dur)}`;
      W.segEls[i].firstChild.textContent = segName(s);
    });
  }
}
/** правки людей (владельца и менеджера), открытые и в работе: точки на шкале, щелчок — перейти к месту */
function drawMarks() {
  if (!W.key) return;
  const notes = (V.ctx.notes?.() || []).filter((n) => (n.author === 'owner' || n.author === 'manager') && (n.status === 'open' || n.status === 'in_progress'));
  const ids = new Set(W.segs.map((s) => s.scene));
  const list = notes.filter((n) => n.scene === 'episode' || ids.has(n.scene)).map((n) => ({ n, t: noteAt(n) })).filter((x) => x.t != null && x.t >= 0 && x.t <= W.total + 0.5);
  W.marks.replaceChildren(...list.map(({ n, t }) => h('button', {
    class: 'watch-mark', type: 'button', style: { left: `${W.total ? (t / W.total) * 100 : 0}%` },
    title: `правка #${n.id}: ${String(n.text || '').slice(0, 160)}`,
    onclick: (e) => { e.stopPropagation(); W.video.currentTime = Math.max(0, t - 0.5); W.video.pause(); toast(`Правка #${n.id}: ${String(n.text || '').slice(0, 200)}`); },
  })));
}

/** решение по всему ролику: черновик — «Одобрить весь черновик» / «Одобрить с правками», монтаж — «Одобрить монтаж» /
 *  «Нужны правки». Одобрение заказывает голоса (кредиты ElevenLabs), поэтому кнопка срабатывает со второго нажатия. */
function drawDecide() {
  if (!W.key) return;
  const { q, r } = W;
  W.decide.classList.toggle('ended', !!W.ended);
  const onWait = q.kind === 'draft' ? !!r?.draft : !!r?.montage;
  if (!onWait) {
    W.decide.replaceChildren(h('div', { class: 'watch-decide-t' }, q.kind === 'draft' ? 'Черновик сейчас не на вашем решении.' : 'Монтаж сейчас не на вашем решении.'), r?.need ? h('div', { class: 'muted' }, r.need) : '');
    return;
  }
  const btn = (id, label, cls, title, body, done) => h('button', {
    class: `btn ${cls}${W.sure === id ? ' sure' : ''}`, type: 'button', title, disabled: !!W.deciding,
    onclick: () => {
      if (W.sure !== id) { W.sure = id; drawDecide(); setTimeout(() => { if (W.sure === id) { W.sure = null; drawDecide(); } }, 5000); return; }
      W.sure = null; decideAll(body, done);
    },
  }, W.sure === id ? `${label}: нажмите ещё раз` : label);
  const head = h('div', { class: 'watch-decide-t' }, W.ended ? 'Досмотрели. Ваше решение по всему ролику:' : 'Ваше решение по всему ролику:');
  if (q.kind === 'draft') {
    W.decide.replaceChildren(head, h('div', { class: 'row' },
      btn('all', 'Одобрить весь черновик', 'primary', 'одобряет все сцены разом; сцены с вашими открытыми правками — «с правками»', { action: 'approve_draft' }, (x) => `Черновик одобрен: сцен ${x.approved ?? '?'}${x.withNotes ? `, из них с правками ${x.withNotes}` : ''}`),
      btn('notes', 'Одобрить с правками', '', r?.after?.notes || 'все сцены «с правками»: правки картинки вносятся без нового одобрения', { action: 'approve_draft_notes' }, (x) => `Черновик одобрен с правками: сцен ${x.approved ?? '?'}`)),
    // что будет после одобрения, сервер говорит по состоянию фильма (lib/releases.mjs: голоса готовы → монтаж, нет → голоса)
    h('div', { class: 'muted' }, r?.after?.line || 'Правки картинки аниматоры вносят без нового одобрения.'));
    return;
  }
  W.decide.replaceChildren(head, h('div', { class: 'row' },
    btn('ok', 'Одобрить монтаж', 'primary', 'монтаж одобрен: дальше выпуск', { action: 'approve', what: 'montage' }, () => 'Монтаж одобрен'),
    btn('changes', 'Нужны правки', '', 'монтажёр получит ваши правки и пересоберёт монтаж', { action: 'changes', what: 'montage' }, () => 'Монтаж: нужны правки')));
}
async function decideAll(body, done) {
  if (W.deciding) return;
  W.deciding = true; drawDecide();
  const ep = W.q.ep;
  try {
    const res = await api('POST', '/api/review', { ep, ...body, sinceOpen: Math.round((Date.now() - W.opened) / 1000) });
    toast(done(res || {}), 'ok');
    closeWatch();
    load(V.onCount, true);
    V.ctx.go?.('wait');
  } catch (e) { W.deciding = false; drawDecide(); toast(`Не сохранилось: ${e.message}`, 'bad'); }
}

// ---- «Правка здесь»: пауза, кадр, место в ролике (сцена, время от её начала, план), текст — POST /api/notes, как окно сцен
function openComposer() {
  if (!W.key) return;
  const v = W.video;
  v.pause();
  const time = v.currentTime || 0;
  let image = null;
  if (v.readyState >= 2 && v.videoWidth) {
    try { const c = document.createElement('canvas'); c.width = v.videoWidth; c.height = v.videoHeight; c.getContext('2d').drawImage(v, 0, 0); image = c.toDataURL('image/jpeg', 0.9); } catch (e) { console.warn('кадр не снят', e); }
  }
  const where = whereAt(time);
  W.compose = { time, image, where };
  const ta = h('textarea', {
    placeholder: 'Что здесь не так? Например: рука проходит сквозь тело, герой у края кадра, рот не двигается.',
    onkeydown: (e) => {
      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); saveComposer(ta); }
      if (e.key === 'Escape') { e.preventDefault(); closeComposer(); }
    },
  });
  W.composer.replaceChildren(
    image ? h('img', { src: image, alt: 'кадр' }) : h('div', { class: 'muted' }, 'кадр не снят: ролик ещё не загружен'),
    h('div', { class: 'watch-compose-f' },
      h('div', { class: 'where' }, `Правка к месту: ${where.label}`),
      ta,
      h('div', { class: 'row' },
        h('button', { class: 'btn primary', type: 'button', onclick: () => saveComposer(ta) }, 'Сохранить правку'),
        h('button', { class: 'btn', type: 'button', onclick: closeComposer }, 'Отмена'),
        h('span', { class: 'muted' }, 'Ctrl+Enter — сохранить, Esc — отмена'))));
  W.composer.hidden = false;
  ta.focus();
  W.composer.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
}
function closeComposer() { if (!W.key) return; W.composer.hidden = true; W.composer.replaceChildren(); W.compose = null; }
async function saveComposer(ta) {
  const c = W.compose;
  if (!c || c.saving) return;   // второй щелчок, пока первая запись ещё идёт, ничего не делает
  const text = ta.value.trim();
  if (!text) { ta.focus(); toast('Напишите, что не так', 'bad'); return; }
  c.saving = true;
  const w = c.where;
  const body = { text, author: 'owner', scene: w.scene, time: Math.round(w.time * 1000) / 1000, image: c.image || undefined };
  if (w.shot != null) body.shot = w.shot;
  if (w.episodeTime != null) body.episodeTime = Math.round(w.episodeTime * 1000) / 1000;
  try {
    const r = await api('POST', '/api/notes', body);
    V.ctx.upsertNote?.(r.note);
    closeComposer();
    drawMarks();
    toast(`Правка #${r.note.id} сохранена: ${w.label}`, 'ok');
  } catch (e) { c.saving = false; toast(`Правка не сохранена: ${e.message}`, 'bad'); }
}
