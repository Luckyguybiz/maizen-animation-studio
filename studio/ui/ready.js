// Вкладка «Готовое»: что смотреть. Сверху то, что ждёт решения владельца или менеджера, ниже фильмы (части свёрнуты под
// фильмом), в самом низу свёрнутая группа старых версий.
// Владелец, 25.11.2026: «чтобы я мог смотреть что уже готово, вот прям всё». 26.11.2026: не мог найти, что смотреть:
// вкладка начиналась со старого черновика, старого финала и превью, а ролик на одобрение шёл после них.
// Данные: /api/state (episodes и scenes) и /api/pipeline (на каком шаге фильм: что сейчас на одобрении).
import { h, fmtDur, when, lbImage } from './util.js';

const V = { root: null, video: null, list: null, head: null, items: [], cur: null, auto: true, go: null, pipe: null, pipeAt: 0, st: null, open: new Set(), picked: false, sheets: null, sheetsAt: 0, scenes: {}, scenesAt: 0, filmKeys: [], cache: null, cacheAt: 0 };

const newer = (a, b) => Date.parse(a || 0) > Date.parse(b || 0);
/** шаг фильма из конвейера: { state, note } */
const stepOf = (film, id) => (V.pipe?.films || []).find((f) => f.id === film)?.steps?.find((s) => s.id === id) || null;
const filmTitle = (film, fallback) => (V.pipe?.films || []).find((f) => f.id === film)?.title || fallback || film;

/** ролики из состояния студии: что ждёт решения, фильмы, старые версии */
function collect(st) {
  const item = (e, title, more = {}) => ({ id: e.id, title, url: e.video?.url || null, duration: e.video?.duration ?? e.duration ?? null, updated: e.video?.mtime || e.updated, rendering: !!e.rendering, progress: e.progress ?? null, critic: e.critic || null, ...more });
  const sceneItem = (s) => ({ id: s.id, title: s.title, url: s.video.url, duration: s.video.duration ?? s.duration, updated: s.video.mtime });
  const waiting = [], soon = [], films = [], old = [];
  const used = new Set();
  const pieces = st.episodes.filter((e) => e.piece);
  for (const e of pieces) used.add(e.id);

  // ---- фильмы одним планом движка (эпизод 1): черновик целиком и его куски
  for (const ep of [...new Set(pieces.map((e) => e.piece.episode))]) {
    const name = filmTitle(ep, `Эпизод ${/\d+/.exec(ep)?.[0] || ''}`);
    const of = (kind) => pieces.filter((e) => e.piece.episode === ep && e.piece.kind === kind);
    const short = (e) => item(e, e.title.replace(/^Эпизод \d+: [^,]+, /, '').replace(/^кусок/, 'Кусок'));
    const film = st.episodes.find((e) => e.id === `${ep}-film`), film4k = st.episodes.find((e) => e.id === `${ep}-film4k`);
    for (const e of [film, film4k]) if (e) used.add(e.id);
    const drafts = of('draft').filter((e) => e.video);
    // черновик целиком устарел, если хоть один кусок нарисован после него: идёт перерисовка
    const fresh = film?.video ? drafts.filter((e) => newer(e.video.mtime, film.video.mtime)) : [];
    const stale = !!(film?.video && fresh.length);
    const ok = stepOf(ep, 'animation_ok'), anim = stepOf(ep, 'animation'), fin = stepOf(ep, 'final');
    const group = { key: ep, title: name, items: [], parts: [], partsTitle: 'Куски черновика по 2 минуты' };
    if (film?.video && !stale) {
      const it = item(film, 'Черновик целиком', { whole: true });
      group.items.push(it);
      if (ok?.state === 'begun') waiting.push({ ...it, film: name, what: 'анимация на одобрение', why: 'черновик анимации целиком' });
    }
    if (stale) {
      group.hint = `черновик перерисовывается: новых кусков ${fresh.length} из ${drafts.length}; целиком появится, когда дорисуются все`;
      soon.push(`${name}: черновик дорисовывается (новых кусков ${fresh.length} из ${drafts.length})`);
      old.push({ title: `${name}: прошлый черновик целиком`, hint: `собран ${when(film.video.mtime)}, с тех пор куски перерисованы`, items: [item(film, 'Прошлый черновик целиком', { whole: true })] });
    } else if (!film?.video && anim && anim.state !== 'done' && anim.state !== 'wait') soon.push(`${name}: анимация в работе`);
    group.parts = drafts.map((e) => ({ ...short(e), mark: stale ? (fresh.includes(e) ? 'новый' : 'прошлый') : null }));
    if (film4k?.video) {
      const it = item(film4k, 'Финал анимации целиком', { whole: true });
      group.items.push(it);
      if (fin?.state === 'begun' || fin?.state === 'now') waiting.push({ ...it, film: name, what: 'финал анимации', why: 'финальный рендер' });
    }
    if (group.items.length || group.parts.length) films.push(group);
    // прежний финал кусками, превью и склейки для показа: старые версии
    const k4 = of('4k').filter((e) => e.video);
    if (k4.length && !film4k?.video) old.push({ title: `${name}: куски прежнего финала в 4K`, hint: 'нарисованы до правок, новый финал будет после одобрения анимации', items: k4.map(short) });
    const prev = of('preview').filter((e) => e.video);
    if (prev.length) old.push({ title: `${name}: превью и пробные склейки`, hint: 'короткие сборки для показа, собраны раньше', items: prev.map(short) });
  }

  // ---- фильмы из частей (пляж) и их монтаж; ранние пробы
  for (const e of st.episodes) {
    if (used.has(e.id) || !e.video) continue;
    const film = e.film || e.id.replace(/-montage$/, '');
    const name = filmTitle(film, e.title.split(':')[0]);
    const sceneIds = new Set((e.parts || []).map((p) => p.scene));
    const parts = e.montage ? [] : st.scenes.filter((s) => s.video && (sceneIds.has(s.id) || s.id.startsWith(`${e.id}/`)));
    for (const s of parts) used.add(s.id);
    used.add(e.id);
    if (e.montage) {
      if (e.early) { old.push({ title: `${name}: монтаж, собранный до принятия анимации`, hint: 'не на одобрение: монтаж делается после принятого финала анимации', items: [item(e, 'Монтаж целиком', { whole: true })] }); continue; }
      const it = item(e, 'Монтаж целиком', { whole: true });
      let g = films.find((x) => x.key === film);
      if (!g) films.push(g = { key: film, title: name, items: [], parts: [] });
      g.items.unshift(it);
      if (stepOf(film, 'montage_ok')?.state === 'begun') waiting.push({ ...it, film: name, what: 'монтаж на одобрение', why: 'монтаж фильма' });
      continue;
    }
    if (!e.film && /^episode\d+$/i.test(e.id)) { old.push({ title: `${name}: ранняя проба из сцен`, hint: 'первые сцены, собранные до фильма', items: [item(e, 'Проба целиком', { whole: true }), ...parts.map(sceneItem)] }); continue; }
    const it = item(e, e.join ? 'Склейка частей, по которой анимацию приняли' : 'Анимация целиком', { whole: true });
    let g = films.find((x) => x.key === film);
    if (!g) films.push(g = { key: film, title: name, items: [], parts: [] });
    g.items.push(it);
    g.parts = parts.map(sceneItem);
    g.partsTitle = 'Части фильма';
    if (stepOf(film, 'animation_ok')?.state === 'begun') waiting.push({ ...it, film: name, what: 'анимация на одобрение', why: 'сборка всех частей' });
  }
  const rest = st.scenes.filter((s) => s.video && !used.has(s.id)).map(sceneItem);
  if (rest.length) old.push({ title: 'Отдельные сцены и пробы', hint: '', items: rest });
  return { waiting, soon, films, old };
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

/** следующий ролик того же списка (части фильма идут подряд; после ролика целиком дальше не идём: части его повторяют) */
function next(step = 1) {
  const cur = V.items.find((x) => x.id === V.cur);
  if (!cur) return;
  const flat = V.items.filter((x) => x.url && x.seq === cur.seq);
  const n = flat[flat.findIndex((x) => x.id === V.cur) + step];
  if (n) play(n);
}

function paint() {
  const cur = V.items.find((x) => x.id === V.cur);
  // (replaceChildren печатает null строкой: пустые места убираются)
  V.head.replaceChildren(...[
    cur?.old ? h('span', { class: 'chip bad', title: 'это прошлая версия: то, что ждёт решения, стоит слева сверху' }, 'СТАРАЯ ВЕРСИЯ, не для проверки') : null,
    h('b', null, cur ? `${cur.group}: ${cur.title}` : 'Выберите ролик слева'),
    cur ? h('span', { class: 'muted' }, ` ${fmtDur(cur.duration)}${cur.updated ? `, обновлено ${when(cur.updated)}` : ''}`) : null,
    h('span', { class: 'grow' }),
    h('button', { class: 'btn small ghost', onclick: () => next(-1), title: 'предыдущий ролик этого списка' }, 'назад'),
    h('button', { class: 'btn small ghost', onclick: () => next(1), title: 'следующий ролик этого списка' }, 'дальше'),
    h('label', { class: 'ready-auto', title: 'после конца части сама включается следующая часть' }, h('input', { type: 'checkbox', checked: V.auto, onchange: (e) => { V.auto = e.target.checked; } }), ' подряд'),
    cur ? h('button', { class: 'btn small', onclick: () => V.go(`scenes/${cur.id}`), title: 'открыть этот ролик во вкладке «Сцены»: там можно оставить правку на нужной секунде' }, 'Оставить правку') : null].filter(Boolean));
  for (const el of V.list.querySelectorAll('[data-id]')) el.classList.toggle('on', el.dataset.id === V.cur);
}

const row = (x) => h('button', { class: `ready-item ${x.url ? '' : 'off'}`, 'data-id': x.id, disabled: !x.url, onclick: () => play(V.items.find((y) => y.id === x.id)) },
  h('span', { class: 'ready-t' }, x.title),
  x.old ? h('span', { class: 'chip bad', title: 'старая версия: на одобрение не идёт' }, 'старая') : null,
  x.mark ? h('span', { class: `chip ${x.mark === 'новый' ? 'ok' : ''}` }, x.mark) : null,
  x.rendering ? h('span', { class: 'chip warn' }, `рисуется${x.progress != null ? ` ${Math.round(x.progress * 100)}%` : ''}`) : null,
  checkChip(x.critic),
  h('span', { class: 'muted' }, x.url ? fmtDur(x.duration) : 'файла ещё нет'));

/** свёрнутый список, который помнит, открыт ли он (список перерисовывается при каждом обновлении студии) */
function fold(key, summary, ...kids) {
  const d = h('details', { class: 'ready-fold' }, h('summary', null, summary), ...kids);
  d.open = V.open.has(key);
  d.addEventListener('toggle', () => { if (d.open) V.open.add(key); else V.open.delete(key); });
  return d;
}

/** листы кадров фильма (studio/bin/sheet.mjs): аниматор проверил каждую сцену до сдачи; лист открывается картинкой */
const SHEET_CHIP = { checked: ['ok', 'проверен'], issues: ['bad', 'ошибки'], unchecked: ['warn', 'не проверен'], nosheet: ['warn', 'листа нет'], novideo: ['', 'ролика нет'] };
function sheetsFold(film) {
  const f = (V.sheets?.films || []).find((x) => x.film === film);
  if (!f || !f.total) return null;
  const bad = f.scenes.filter((r) => r.state === 'issues').length;
  const head = `Листы кадров: проверено ${f.checked} из ${f.total}${bad ? `, с ошибками ${bad}` : ''}`;
  return fold(`sheets:${film}`, head,
    h('div', { class: 'ready-hint muted' }, 'три кадра на каждый план сцены; аниматор сам проходит лист по классам ошибок до сдачи, без проверки сдача не принимается'),
    ...f.scenes.map((r) => {
      const [cls, word] = SHEET_CHIP[r.state] || ['', r.state];
      const known = r.check?.items ? Object.entries(r.check.items).filter(([, v]) => v.state !== 'ok').map(([k, v]) => `${(V.sheets.checks || []).find((c) => c.id === k)?.ru || k}: ${v.text}`) : [];
      return h('div', { class: 'ready-item', title: [r.stateRu, ...known].join('\n') },
        h('span', { class: 'ready-t' }, `${r.id} ${r.title && r.title !== r.id ? r.title : ''}`),
        h('span', { class: `chip ${cls}` }, word),
        r.sheet?.url ? h('button', { class: 'btn small ghost', onclick: () => lbImage(r.sheet.url, `лист кадров ${r.id}`), title: 'открыть лист кадров сцены картинкой (здесь же, Esc — закрыть)' }, 'лист') : null);
    }));
}

/** одобрение по сценам (решение владельца 26.11.2026: сцена около 2 минут доводится как маленький фильм): сцену
 *  одобряют, как только она нарисована. Сцены фильма: /api/review/scenes?ep=; решение: POST /api/review {ep, scene, action} */
const SCENE_CHIP = { approved: 'ok', waiting: 'warn', changes: 'bad', unchecked: '', drawing: '', stale: '', none: '' };
async function decideScene(ep, sc, action) {
  try {
    const r = await fetch('/api/review', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ep, scene: sc.id, action }) });
    const x = await r.json().catch(() => ({}));
    if (!r.ok) { alert(`Не получилось: ${x.error || r.status}`); return; }
    if (x.scenes?.scenes) V.scenes[ep] = x.scenes;
  } catch (e) { alert(`Не получилось: ${e.message}`); }
  render();
}
/** посмотреть сцену: её ролик (часть фильма из частей) или черновик целиком с её начала */
function watchScene(film, sc) {
  const own = V.items.find((x) => x.id === sc.key && x.url && !x.old);
  if (own) { play(own); return; }
  // сцена эпизода нарисована в куске черновика (сборки всего черновика ещё нет): кусок с её секунды
  const piece = sc.watch && V.items.find((x) => x.id === sc.watch.id && x.url);
  if (piece) {
    play(piece);
    const go = () => { try { V.video.currentTime = sc.watch.t || 0; } catch { /* */ } };
    if (V.video.readyState >= 1 && V.cur === piece.id && String(V.video.getAttribute('src') || '').split('?')[0] === String(piece.url).split('?')[0]) go(); else V.video.addEventListener('loadedmetadata', go, { once: true });
    return;
  }
  const whole = film?.items.find((x) => x.whole && x.url);
  if (!whole) return;
  play(whole);
  const go = () => { try { V.video.currentTime = sc.t0 || 0; } catch { /* */ } };
  if (V.video.readyState >= 1) go(); else V.video.addEventListener('loadedmetadata', go, { once: true });
}
const canWatch = (film, sc) => !!(V.items.find((x) => x.id === sc.key && x.url && !x.old) || (sc.watch && V.items.find((x) => x.id === sc.watch.id && x.url)) || film?.items.find((x) => x.whole && x.url));
function sceneRow(film, ep, sc) {
  const cls = SCENE_CHIP[sc.state] ?? '';
  const who = sc.by ? `${sc.by}${sc.time ? `, ${when(sc.time)}` : ''}` : '';
  return h('div', { class: 'ready-item', title: [sc.stateRu, who, sc.note].filter(Boolean).join('\n') },
    h('span', { class: 'ready-t' }, (V.st?.scenes || []).find((x) => x.id === sc.key)?.title || sc.title || sc.id),
    h('span', { class: `chip ${cls}` }, sc.stateRu),
    canWatch(film, sc) && sc.state !== 'none' ? h('button', { class: 'btn small ghost', onclick: () => watchScene(film, sc), title: 'посмотреть эту сцену' }, 'смотреть') : null,
    sc.state === 'waiting' || sc.state === 'changes' ? h('button', { class: 'btn small', onclick: () => decideScene(ep, sc, 'approve'), title: 'сцена хороша: одобрить; когда одобрены все сцены, фильм одобряется сам' }, 'одобрить') : null,
    sc.state === 'waiting' || sc.state === 'changes' ? h('button', { class: 'btn small ghost', onclick: () => decideScene(ep, sc, 'approve_notes'), title: 'реплики утверждены: голоса заказываются сразу; мелкие правки картинки вносятся без нового одобрения' }, 'с правками') : null,
    sc.state === 'waiting' ? h('button', { class: 'btn small ghost', onclick: () => decideScene(ep, sc, 'changes'), title: 'нужны правки: напишите их на сайте проверки, у этой сцены' }, 'правки') : null,
    sc.state === 'approved' ? h('button', { class: 'btn small ghost', onclick: () => decideScene(ep, sc, 'changes'), title: 'снять одобрение: нужны правки' }, 'передумали') : null);
}
function scenesFold(film) {
  const r = V.scenes[film.key];
  if (!r?.total) return null;
  const wait = r.scenes.filter((x) => x.state === 'waiting' || x.state === 'changes').length;
  return fold(`scenes:${film.key}`, `Сцены: одобрено ${r.approved} из ${r.total}${wait ? `, ждут решения ${wait}` : ''}`,
    h('div', { class: 'ready-hint muted' }, 'каждую сцену одобряют, как только она нарисована; одобрены все сцены и сборка свежая: фильм одобряется сам'),
    ...r.scenes.map((sc) => sceneRow(film, film.key, sc)));
}
/** сцены на решение для блока «Ждёт вашего решения»: по фильму, не больше 6 строк, остальные в списке сцен под фильмом */
function scenesWaiting(films) {
  const out = [];
  for (const f of films) {
    const r = V.scenes[f.key];
    const list = (r?.scenes || []).filter((x) => x.state === 'waiting' || x.state === 'changes');
    if (!list.length) continue;
    out.push(h('div', { class: 'ready-wait-item' },
      h('div', { class: 'ready-wait-name' }, h('b', null, f.title), `: сцены на одобрение (${list.length}), одобрено ${r.approved} из ${r.total}`),
      ...list.slice(0, 6).map((sc) => sceneRow(f, f.key, sc)),
      list.length > 6 ? h('div', { class: 'muted' }, `ещё ${list.length - 6}: в списке «Сцены» под фильмом`) : null));
  }
  return out;
}

/** сколько фильма уже в кэше кадров движка (studio/bin/cache.mjs film): последний подсчёт и кнопка посчитать заново
 *  (подсчёт идёт через очередь, минута-другая процессора) */
const GB = (b) => `${(b / 1024 ** 3).toFixed(1)} ГБ`;
function cacheLine(film) {
  if (!V.cache) return null;
  const r = (V.cache.films || []).find((x) => x.ep === film.key && x.quality === 'draft') || (V.cache.films || []).find((x) => x.ep === film.key);
  const counting = (V.cache.counting || []).includes(film.key);
  const pct = r && r.frames ? Math.round((100 * r.cachedFrames) / r.frames) : null;
  const text = r ? `В кэше: ${pct}% ${r.kind === 'parts' ? 'частей' : r.quality === 'final' ? 'финала' : 'черновика'} (планов ${r.cachedShots} из ${r.shots}${r.frames > r.cachedFrames ? `, рисовать ${r.frames - r.cachedFrames} кадров` : ''}), посчитано ${when(r.at)}` : 'В кэше: ещё не считали';
  return h('div', { class: 'ready-hint muted', title: 'уже нарисованные планы лежат в кэше кадров движка и второй раз не рисуются' },
    counting ? `${text}; считаю заново (в очереди)` : text, ' ',
    counting ? null : h('button', { class: 'btn small ghost', onclick: () => countCache(film.key), title: 'посчитать заново: через очередь, минута-другая процессора' }, 'посчитать'));
}
async function countCache(ep) {
  try { await fetch('/api/cache/film', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ep }) }); } catch { /* */ }
  V.cacheAt = 0;
  if (V.cache) V.cache = { ...V.cache, counting: [...new Set([...(V.cache.counting || []), ep])] };
  render();
}
function cacheWhere() {
  const w = V.cache?.where;
  if (!w) return null;
  const low = w.disk && w.disk.free < (w.needGb || 300) * 1024 ** 3;
  return h('div', { class: `ready-hint ${low ? '' : 'muted'}`, title: w.real },
    `Кэш кадров: ${GB(w.bytes)}, планов ${w.segments}; на диске ${String(w.real).slice(0, 2)} свободно ${w.disk ? GB(w.disk.free) : '?'}${low ? ` (меньше нормы ${w.needGb || 300} ГБ)` : ''}; ничего не вытесняется`);
}

/** Выпуски первым блоком (просьба владельца 26.11.2026: «готовятся 2 выпуска — какие, как называются, что я сейчас
 *  проверяю»): данные /api/releases (studio/lib/releases.mjs). Черновик целиком и монтаж смотрятся внутри студии,
 *  во вкладке «Ждёт тебя» (wait.js; владелец: «всё должно быть в одном приложении»), все сцены — во вкладке «Сцены». */
const filmEpisode = (id) => (V.st?.episodes || []).find((e) => !e.piece && !e.montage && (e.id === `${id}-film` || (e.id === id && e.film === id)))?.id || null;
function releasesBlock() {
  const rels = V.releases || [];
  if (!rels.length) return '';   // (replaceChildren пишет null буквами)
  const n = rels.length, word = n % 10 === 1 && n % 100 !== 11 ? 'выпуск' : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 10 || n % 100 >= 20) ? 'выпуска' : 'выпусков';
  return h('div', { class: 'ready-rel' },
    h('div', { class: 'ready-rel-h' }, `Готовятся ${n} ${word}`),
    ...rels.map((r) => h('div', { class: 'ready-rel-card' },
      h('div', { class: 'ready-rel-title' }, r.title, h('span', { class: 'ready-rel-pct' }, ` ${r.percent ?? ''}%`)),
      r.youtube ? h('div', { class: 'muted' }, `На YouTube: «${r.youtube}»`) : null,
      h('div', { class: 'ready-rel-need' }, r.need),
      h('div', { class: 'muted' }, r.left || `длина ${r.lengthText}`),
      h('div', { class: 'ready-rel-steps' }, ...r.steps.map((x) => h('span', { class: `st ${x.state}`, title: x.stateRu }, x.name))),
      h('div', { class: 'ready-wait-btns' },
        r.montage ? h('a', { class: 'btn', href: `#wait/montage/${encodeURIComponent(r.id)}` }, 'Смотреть монтаж') : null,
        r.draft ? h('a', { class: 'btn', href: `#wait/draft/${encodeURIComponent(r.id)}` }, 'Смотреть черновик целиком') : h('span', { class: 'muted' }, 'Черновик ещё собирается'),
        filmEpisode(r.id) ? h('a', { class: 'btn small ghost', href: `#scenes/${encodeURIComponent(filmEpisode(r.id))}` }, 'Все сцены') : null))));
}

function render() {
  const st = V.st;
  if (!st) return;
  const { waiting, soon, films, old } = collect(st);
  V.filmKeys = films.map((f) => f.key);
  const sceneAsks = scenesWaiting(films);
  // порядок «подряд»: у каждого списка свой номер, чтобы после ролика плеер не уходил в чужой список
  let seq = 0;
  const items = [];
  const reg = (list, group, one = false) => { if (!one) seq++; for (const x of list) { if (one) seq++; items.push({ ...x, group, seq }); } };
  for (const f of films) { reg(f.items, f.title, true); reg(f.parts, f.title); }
  for (const g of old) reg(g.items.map((x) => ({ ...x, old: true })), g.title);
  V.items = items;
  const sum = (list) => list.filter((x) => x.url).reduce((a, x) => a + (x.duration || 0), 0);
  const top = V.list.scrollTop;
  V.list.replaceChildren(
    releasesBlock(),
    h('div', { class: 'ready-wait' },
      h('div', { class: 'ready-wait-t' }, 'Ждёт вашего решения'),
      ...waiting.map((w) => h('div', { class: 'ready-wait-item', 'data-id': w.id },
        h('div', { class: 'ready-wait-name' }, h('b', null, w.film), `: ${w.what}`),
        h('div', { class: 'muted' }, `${w.why}, ${fmtDur(w.duration)}${w.updated ? `, собрано ${when(w.updated)}` : ''}`),
        h('div', { class: 'ready-wait-btns' },
          h('button', { class: 'btn ready-watch', onclick: () => play(V.items.find((y) => y.id === w.id)) }, 'Смотреть'),
          h('button', { class: 'btn small ghost', onclick: () => V.go('episode'), title: 'решение (одобрить или нужны правки) во вкладке «Эпизод», блок «Конвейер»' }, 'Одобрить или вернуть')))),
      ...sceneAsks,
      waiting.length || sceneAsks.length ? null : h('div', { class: 'muted' }, 'Сейчас на одобрении ничего нет.'),
      ...soon.map((t) => h('div', { class: 'ready-soon muted' }, `Скоро: ${t}`))),
    ...films.map((f) => h('div', { class: 'ready-group' },
      h('div', { class: 'ready-gt' }, h('b', null, f.title)),
      f.hint ? h('div', { class: 'ready-hint muted' }, f.hint) : null,
      ...f.items.map(row),
      f.parts.length ? fold(`parts:${f.key}`, `${f.partsTitle || 'Части'} (${f.parts.length}, ${fmtDur(sum(f.parts))})`, ...f.parts.map(row)) : null,
      scenesFold(f),
      sheetsFold(f.key),
      cacheLine(f))),
    cacheWhere(),
    old.length ? fold('old', `Старые версии (${old.reduce((a, g) => a + g.items.length, 0)}): не смотреть`,
      h('div', { class: 'ready-hint muted' }, 'не смотреть: прошлые черновики, прежний финал, превью, ранние пробы; на одобрение не идут, правки к ним не нужны'),
      ...old.map((g) => h('div', { class: 'ready-old' },
        h('div', { class: 'ready-gt' }, h('b', null, g.title), h('span', { class: 'muted' }, ` ${fmtDur(sum(g.items))}`)),
        g.hint ? h('div', { class: 'ready-hint muted' }, g.hint) : null,
        ...g.items.map((x) => row({ ...x, old: true }))))) : null);
  if (!films.length && !old.length) V.list.append(h('div', { class: 'empty' }, 'Готовых роликов пока нет'));
  V.list.scrollTop = top;
  // первым открывается то, что ждёт решения; без него последний смотренный ролик или первый из фильмов
  if (!V.picked && (V.pipe || !V.cur)) {
    let last = null; try { last = localStorage.getItem('studio-ready-cur'); } catch { /* */ }
    const want = (waiting[0] && V.items.find((x) => x.id === waiting[0].id)) || V.items.find((x) => x.id === last && x.url && !x.old) || V.items.find((x) => x.url && !x.old) || V.items.find((x) => x.url);
    if (want && want.id !== V.cur) play(want, false);
    if (V.pipe) V.picked = true;
  }
  paint();
}

export function show(root, st, go) {
  V.go = go;
  V.st = st;
  if (V.root !== root || !root.contains(V.video)) {
    V.root = root;
    V.video = h('video', { controls: true, playsinline: true, preload: 'metadata' });
    V.video.addEventListener('ended', () => { const cur = V.items.find((x) => x.id === V.cur); if (V.auto && cur && !cur.whole) next(1); });
    V.head = h('div', { class: 'ready-head' });
    V.list = h('div', { class: 'ready-list' });
    root.replaceChildren(h('div', { class: 'ready' }, V.list, h('div', { class: 'ready-main' }, V.head, h('div', { class: 'ready-video' }, V.video))));
    V.picked = false;
  }
  render();
  // на каком шаге фильмы (что на одобрении): конвейер; не чаще раза в 15 секунд
  if (Date.now() - V.sheetsAt > 20000) {
    V.sheetsAt = Date.now();
    fetch('/api/sheets').then((r) => (r.ok ? r.json() : null)).then((x) => { if (x) { V.sheets = x; render(); } }).catch(() => {});
  }
  if (Date.now() - V.cacheAt > 30000) {
    V.cacheAt = Date.now();
    fetch('/api/cache').then((r) => (r.ok ? r.json() : null)).then((x) => { if (x) { V.cache = x; render(); } }).catch(() => {});
  }
  if (Date.now() - V.scenesAt > 20000 && V.filmKeys.length) {
    V.scenesAt = Date.now();
    Promise.all(V.filmKeys.map((ep) => fetch(`/api/review/scenes?ep=${encodeURIComponent(ep)}`).then((r) => (r.ok ? r.json() : null)).catch(() => null)))
      .then((list) => { let any = false; list.forEach((x, i) => { if (x) { V.scenes[V.filmKeys[i]] = x; any = true; } }); if (any) render(); });
  }
  if (Date.now() - (V.relAt || 0) > 15000) {
    V.relAt = Date.now();
    fetch('/api/releases').then((r) => (r.ok ? r.json() : null)).then((x) => { if (x) { V.releases = x.releases || []; render(); } }).catch(() => {});
  }
  if (Date.now() - V.pipeAt > 15000) {
    V.pipeAt = Date.now();
    fetch('/api/pipeline').then((r) => (r.ok ? r.json() : null)).then((p) => { if (p) { V.pipe = p; render(); } }).catch(() => {});
  }
}

export function hide() { if (V.video && !V.video.paused) V.video.pause(); }
