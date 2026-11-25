// Вкладка «Готовое»: все ролики, которые уже есть на диске, одним списком по группам, и плеер, который идёт по ним подряд.
// Владелец, 2026-11-25: «чтобы я мог смотреть что уже готово, вот прям всё». Данные: /api/state (episodes и scenes).
import { h, fmtDur, when } from './util.js';

const V = { root: null, video: null, list: null, head: null, items: [], cur: null, auto: true, go: null };

/** ролики из состояния студии: группы в порядке «что смотреть первым» */
function collect(st) {
  const groups = [];
  const add = (title, hint, items) => { if (items.length) groups.push({ title, hint, items }); };
  const ofEp = (e, title) => ({ id: e.id, title: title || e.title, url: e.video?.url || null, duration: e.video?.duration ?? e.duration ?? null, updated: e.video?.mtime || e.updated, rendering: !!e.rendering, progress: e.progress ?? null, critic: e.critic || null });
  const pieces = st.episodes.filter((e) => e.piece);
  const epNames = [...new Set(pieces.map((e) => e.piece.episode))];
  for (const ep of epNames) {
    const n = /\d+/.exec(ep)?.[0] || '';
    const of = (kind) => pieces.filter((e) => e.piece.episode === ep && e.piece.kind === kind);
    const short = (e) => ofEp(e, e.title.replace(/^Эпизод \d+: [^,]+, /, '').replace(/^кусок/, 'Кусок'));
    const film = st.episodes.find((e) => e.id === `${ep}-film`);
    // свой черновик-склейка (render/preview/<эп>-draft-whole.mp4: куски подряд без перерисовки), пока движок не собрал film-draft.mp4
    const isWhole = (e) => /draft-whole/i.test(e.piece.name);
    const glued = film ? null : of('preview').find(isWhole);
    const drafts = of('draft');
    const stale = glued && drafts.some((e) => e.video && Date.parse(e.video.mtime) > Date.parse(glued.video?.mtime || 0));
    const whole = (film ? [ofEp(film, 'Весь черновик одним видео')] : glued ? [ofEp(glued, stale ? 'Весь черновик одним видео (куски уже новее)' : 'Весь черновик одним видео')] : []).map((x) => ({ ...x, whole: true }));
    add(`Эпизод ${n}: черновик`, whole.length ? 'весь эпизод одним видео, ниже он же кусками по 2 минуты; ждёт вашего одобрения' : 'куски по 2 минуты, одним видео ещё не склеен; ждёт вашего одобрения', [...whole, ...drafts.map(short)]);
    const film4k = st.episodes.find((e) => e.id === `${ep}-film4k`);
    add(`Эпизод ${n}: финал`, film4k ? 'финальный фильм' : 'старые куски прежнего финала в 4K', [...(film4k ? [{ ...ofEp(film4k, 'Весь финальный фильм'), whole: true }] : []), ...of('4k').map(short)]);
    add(`Эпизод ${n}: превью`, 'короткие сборки для показа', of('preview').filter((e) => !isWhole(e)).map(short));
  }
  const used = new Set(pieces.map((e) => e.id));
  for (const e of st.episodes) {
    if (used.has(e.id) || /-film(4k)?$/.test(e.id) || !e.video) continue;
    const sceneIds = new Set((e.parts || []).map((p) => p.scene));
    const parts = st.scenes.filter((s) => s.video && (sceneIds.has(s.id) || s.id.startsWith(`${e.id}/`)));
    for (const s of parts) used.add(s.id);
    // монтаж (на одобрение идёт он): один ролик, части в нём порезаны; склейка частей аниматорами: ролик и его части для проверки
    if (e.montage) { add(e.title, e.early ? 'собран до принятого финала анимации: не на одобрение (правило владельца: монтаж только после него)' : 'монтаж фильма после принятого финала анимации: его смотрят и одобряют владелец и менеджер', [{ ...ofEp(e, 'Монтаж целиком'), whole: true }]); continue; }
    add(/^episode\d+$/i.test(e.id) ? `${e.title}: ранняя проба из сцен` : e.title, e.join ? 'сборка частей, по которой анимацию приняли, и сами части' : e.film ? 'сборка всех частей аниматорами: по ней владелец и менеджер одобряют анимацию; ниже сами части' : 'ролик целиком и его части', [{ ...ofEp(e, e.join ? 'Склейка целиком' : 'Весь ролик целиком'), whole: true }, ...parts.map((s) => ({ id: s.id, title: s.title, url: s.video.url, duration: s.video.duration ?? s.duration, updated: s.video.mtime }))]);
  }
  add('Остальные сцены', '', st.scenes.filter((s) => s.video && !used.has(s.id)).map((s) => ({ id: s.id, title: s.title, url: s.video.url, duration: s.video.duration ?? s.duration, updated: s.video.mtime })));
  return groups;
}

/** итог автопроверки кадров: только по этой версии файла; сомнения это «посмотри сам», а не ошибка */
function checkChip(c) {
  if (!c || !c.fresh) return null;
  const tip = `автопроверка кадров: ошибок ${c.problem}, сомнений ${c.unsure}, без замечаний ${c.ok}`;
  if (c.problem) return h('span', { class: 'chip bad', title: tip }, `ошибок ${c.problem}`);
  return h('span', { class: 'chip ok', title: tip }, c.unsure ? `проверен, сомнений ${c.unsure}` : 'проверен');
}

function play(item, autoplay = true) {
  if (!item?.url) return;
  V.cur = item.id;
  const base = (u) => String(u).split('?')[0];
  if (base(V.video.getAttribute('src') || '') !== base(item.url)) { V.video.src = item.url; V.video.load(); }
  if (autoplay) V.video.play().catch(() => {});
  try { localStorage.setItem('studio-ready-cur', item.id); } catch { /* */ }
  paint();
}

function next(step = 1) {
  const flat = V.items.filter((x) => x.url);
  const i = flat.findIndex((x) => x.id === V.cur);
  const n = flat[i + step];
  if (n) play(n);
}

function paint() {
  const cur = V.items.find((x) => x.id === V.cur);
  V.head.replaceChildren(
    h('b', null, cur ? `${cur.group}: ${cur.title}` : 'Выберите ролик слева'),
    cur ? h('span', { class: 'muted' }, ` ${fmtDur(cur.duration)}${cur.updated ? `, обновлено ${when(cur.updated)}` : ''}`) : null,
    h('span', { class: 'grow' }),
    h('button', { class: 'btn small ghost', onclick: () => next(-1), title: 'предыдущий ролик' }, 'назад'),
    h('button', { class: 'btn small ghost', onclick: () => next(1), title: 'следующий ролик' }, 'дальше'),
    h('label', { class: 'ready-auto', title: 'после конца ролика сам включается следующий' }, h('input', { type: 'checkbox', checked: V.auto, onchange: (e) => { V.auto = e.target.checked; } }), ' подряд'),
    cur ? h('button', { class: 'btn small', onclick: () => V.go(`scenes/${cur.id}`), title: 'открыть этот ролик во вкладке «Сцены»: там можно оставить правку на нужной секунде' }, 'Оставить правку') : null);
  for (const el of V.list.querySelectorAll('.ready-item')) el.classList.toggle('on', el.dataset.id === V.cur);
}

export function show(root, st, go) {
  V.go = go;
  if (V.root !== root || !root.contains(V.video)) {
    V.root = root;
    V.video = h('video', { controls: true, playsinline: true, preload: 'metadata' });
    V.video.addEventListener('ended', () => { if (V.auto) next(1); });
    V.head = h('div', { class: 'ready-head' });
    V.list = h('div', { class: 'ready-list' });
    root.replaceChildren(h('div', { class: 'ready' }, V.list, h('div', { class: 'ready-main' }, V.head, h('div', { class: 'ready-video' }, V.video))));
  }
  const groups = collect(st);
  V.items = groups.flatMap((g) => g.items.map((x) => ({ ...x, group: g.title })));
  const sumOf = (items) => { const parts = items.filter((x) => x.url && !x.whole); return (parts.length ? parts : items.filter((x) => x.url)).reduce((a, x) => a + (x.duration || 0), 0); };
  const total = groups.reduce((a, g) => a + sumOf(g.items), 0);
  const top = V.list.scrollTop;
  V.list.replaceChildren(
    h('div', { class: 'ready-sum' }, `Всего готово: ${fmtDur(total)}`),
    ...groups.map((g) => h('div', { class: 'ready-group' },
      h('div', { class: 'ready-gt' }, h('b', null, g.title), h('span', { class: 'muted' }, ` ${fmtDur(sumOf(g.items))}`)),
      g.hint ? h('div', { class: 'ready-hint muted' }, g.hint) : null,
      ...g.items.map((x) => h('button', { class: `ready-item ${x.url ? '' : 'off'}`, 'data-id': x.id, disabled: !x.url, onclick: () => play(V.items.find((y) => y.id === x.id)) },
        h('span', { class: 'ready-t' }, x.title),
        x.rendering ? h('span', { class: 'chip warn' }, `рисуется${x.progress != null ? ` ${Math.round(x.progress * 100)}%` : ''}`) : null,
        checkChip(x.critic),
        h('span', { class: 'muted' }, x.url ? fmtDur(x.duration) : 'файла ещё нет'))))));
  if (!groups.length) V.list.append(h('div', { class: 'empty' }, 'Готовых роликов пока нет'));
  V.list.scrollTop = top;
  if (!V.cur) {
    let last = null; try { last = localStorage.getItem('studio-ready-cur'); } catch { /* */ }
    const first = V.items.find((x) => x.id === last && x.url) || V.items.find((x) => x.url);
    if (first) play(first, false);
  }
  paint();
}

export function hide() { if (V.video && !V.video.paused) V.video.pause(); }
