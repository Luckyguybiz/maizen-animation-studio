// Maizen Animation Studio: страница студии. Данные: GET /api/state, живой поток GET /api/events (SSE).
import {
  $, $$, h, fill, icon, STAGES, stageInfo, stageChip, STATUS, STATUS_ORDER, STATUS_COLOR, EV_ICON, sessionChip, NO_SESSION,
  pad, fmtT, fmtDur, clock, when, ago, span, plural, pct, api, openLb, closeLb, lbImage, lbText, toast,
} from './util.js';
import * as Panels from './panels.js';
import * as Ready from './ready.js';
import * as Speed from './speed.js';
import * as Wait from './wait.js';
import * as Soft from './soft.js';
import * as Styles from './styles.js';
const CHANGE = { add: 'новый', change: 'изменён', remove: 'удалён' };
const QUALITY = { draft: ['черновик', 'warn'], final: ['чистовой', 'ok'], master: ['мастер', 'ok'] };
const VOICE_NAMES = { jj: 'JJ', jjd: 'JJ (вариант D)', mikey: 'Майки', sister: 'Тёмная сестра' };

// ------------------------------------------------------------------ состояние
const S = {
  st: null, notes: [], events: new Map(), files: [], running: [], conn: false,
  tab: 'scenes', target: null, seekTo: null, feedFilter: 'all', expanded: new Set(), editing: null,
  board: { scene: '', author: '', q: '', hideVerified: false }, everConnected: false, loadedOnce: false,
};


async function loadState() {
  try {
    const st = await api('GET', '/api/state');
    const restarted = S.st && S.st.started !== st.started;
    S.st = st;
    S.notes = st.notes;
    renderBatchBar();
    S.running = st.running;
    for (const e of st.events) S.events.set(e.id, e);
    if (restarted || !S.loadedOnce) S.files = [...st.files];
    else { const have = new Set(S.files.map((f) => f.fid)); for (const f of st.files) if (!have.has(f.fid)) S.files.push(f); }
    S.loadedOnce = true;
    renderAll();
  } catch (e) {
    console.error(e);
    toast(`Не удалось получить данные: ${e.message}`, 'bad');
  }
}
let refreshTimer = null;
function scheduleRefresh(ms = 500) { clearTimeout(refreshTimer); refreshTimer = setTimeout(loadState, ms); }

// ------------------------------------------------------------------ адрес страницы: #scenes/scene1@12.5, #stage/episode1/scenes/s03@4.2, #voices ...
const TABS = ['wait', 'stage', 'ready', 'scenes', 'styles', 'episode', 'publish', 'sessions', 'machine', 'voices', 'notes', 'speed'];
function route() {
  let raw = location.hash.slice(1);
  try { raw = decodeURIComponent(raw); } catch { /* */ }
  if (!raw) { try { const last = localStorage.getItem('studio-tab'); if (last && TABS.includes(last)) raw = last; } catch { /* */ } }
  const m = /^([a-z]+)(?:\/([^@]+))?(?:@([\d.]+))?$/.exec(raw) || [];
  S.tab = TABS.includes(m[1]) ? m[1] : 'scenes';
  try { localStorage.setItem('studio-tab', S.tab); } catch { /* */ }
  if (S.tab === 'stage') { S.stagePlan = m[2] || S.stagePlan || null; S.stageSeek = m[3] != null ? Number(m[3]) : null; }
  // «Ждёт тебя»: #wait — список, #wait/draft/<выпуск>, #wait/montage/<выпуск> — просмотр внутри студии (wait.js)
  else if (S.tab === 'wait') { S.waitView = m[2] || null; S.waitAt = m[3] != null ? Number(m[3]) : null; }
  else {
    if (m[2]) S.target = m[2];
    if (m[3]) S.seekTo = Number(m[3]);
  }
  renderAll();
}
function go(hash) { if (location.hash.slice(1) === hash) route(); else location.hash = hash; }
window.addEventListener('hashchange', route);

const sceneById = (id) => S.st?.scenes.find((s) => s.id === id);
const sceneTitle = (id) => (id === 'episode' ? 'эпизод' : sceneById(id)?.title || id);
function targets() {
  if (!S.st) return [];
  return [...S.st.episodes.map((e) => ({ kind: 'episode', id: e.id, data: e })), ...S.st.scenes.map((s) => ({ kind: 'scene', id: s.id, data: s }))];
}
function currentTarget() { const all = targets(); return all.find((t) => t.id === S.target) || all.find((t) => !t.data.piece) || all[0] || null; }

// ------------------------------------------------------------------ отрисовка
function renderAll() {
  if (!S.st) return;
  for (const a of $$('#tabs a')) a.classList.toggle('on', a.dataset.tab === S.tab);
  for (const t of TABS) $(`#tab-${t}`).hidden = S.tab !== t;
  document.body.dataset.tab = S.tab;
  if (S.st.guest && !document.body.classList.contains('guest')) {   // открыто с сайта проверки: просмотр и правки, остальным управляет студия на компьютере
    document.body.classList.add('guest');
    $('#guestBack').hidden = false;
    const gm = $('#guestMe'); gm.hidden = false; gm.textContent = S.st.guest.role === 'owner' ? 'Вы: владелец, просмотр' : `Вы: ${S.st.guest.name}, просмотр`;
  }
  renderBadges();
  renderNow();
  if (S.tab !== 'scenes' && SV && !SV.video.paused) SV.video.pause();
  if (S.tab === 'scenes') { renderTimeline(); renderSceneView(); }
  if (S.tab === 'styles') Styles.show($('#tab-styles'));
  if (S.tab === 'voices') renderVoices();
  if (S.tab === 'notes') renderBoard();
  showStage(S.tab === 'stage');
  if (S.tab === 'ready') Ready.show($('#tab-ready'), S.st, go); else Ready.hide();
  if (S.tab === 'speed') Speed.show($('#tab-speed'));
  if (S.tab === 'wait') Wait.show($('#tab-wait'), renderBadges, waitCtx()); else Wait.hide();
  Panels.show(S.tab);
  renderLive();
}

/** «Ждёт тебя»: черновик целиком и монтаж смотрятся внутри студии; ролики и части — из состояния студии, правки — общие */
const waitCtx = () => ({ view: S.waitView, at: S.waitAt, go: (hash) => go(hash), episodes: () => S.st?.episodes || [], notes: () => S.notes, sceneById, upsertNote: (n) => upsertNote(n), guest: !!S.st?.guest });

// ------------------------------------------------------------------ живая сцена (модуль грузится, когда вкладку открыли впервые)
let stageMod = null, stageView = null, stageLoading = null;
const stageCtx = {
  notes: () => S.notes,
  upsertNote: (n) => upsertNote(n),
  go: (hash) => go(hash),
  sceneTitle: (id) => sceneTitle(id),
  events: () => [...S.events.values()],
};
function showStage(on) {
  const root = $('#tab-stage');
  if (!on) { stageView?.hide(); return; }
  if (stageView) { stageView.show(S.stagePlan, S.stageSeek); S.stageSeek = null; return; }
  if (stageLoading) return;
  root.replaceChildren(h('div', { class: 'empty' }, 'Загружаю живую сцену: код рисования движка...'));
  stageLoading = import('./stage.js').then((mod) => {
    stageMod = mod;
    stageView = mod.createStageView(root, stageCtx);
    if (S.tab === 'stage') { stageView.show(S.stagePlan, S.stageSeek); S.stageSeek = null; }
  }).catch((e) => {
    console.error(e);
    stageLoading = null;
    root.replaceChildren(h('div', { class: 'panel stage-fail' },
      h('h3', null, 'Живая сцена не загрузилась'),
      h('p', null, `Код рисования движка не открылся в этом окне: ${e.message}`),
      h('p', { class: 'muted' }, 'Проверьте, что папка sancho-engine на месте (node_modules/three, packages/render/src). Остальные вкладки студии работают. Видео сцен: вкладка «Сцены».'),
      h('button', { class: 'btn', onclick: () => { showStage(S.tab === 'stage'); } }, 'Попробовать ещё раз')));
  });
}

// Несданная подмена библиотеки (рядом лежит папка lib-new): пока она лежит, студия сама не перерисовывает сцены этой
// библиотеки. В шапке: какая, с какого времени и чья (26.11.2026: пробная копия пролежала 39 минут, пляж стоял).
function renderLibSwaps() {
  const el = $('#libswap');
  if (!el) return;
  const list = S.st?.libSwaps ?? [];
  el.hidden = !list.length;
  fill(el, list.map((x) => {
    const min = Math.max(x.minutes ?? 0, Math.round((Date.now() - Date.parse(x.since)) / 60000));
    const name = String(x.lib).replace(/\/lib$/, '').split('/').pop();
    return h('span', {
      class: `dl-pill ${min >= 15 ? 'dl-over' : min >= 5 ? 'dl-soon' : ''}`,
      title: `библиотека series/${x.lib}: новая лежит рядом (lib-new) с ${clock(x.since)}; ${x.who ? `чья: ${x.who}` : 'чья, неизвестно (lib-swap --check не запускали)'}.${x.held ? ` Из-за неё ждут перерисовки частей: ${x.held}.` : x.film ? ' Сцены этой библиотеки студия сама не перерисовывает, пока она лежит.' : ''} Сдать: node studio/tools/lib-swap.mjs --lib series/${x.lib}`,
    }, `подмена ${name}: ждёт ${min} мин${x.who ? `, ${x.who.split(' ')[0]}` : ''}`);
  }));
}
setInterval(renderLibSwaps, 30000);

function renderBadges() {
  renderLibSwaps();
  // «Ждёт тебя»: число пунктов на ярлыке (данные раз в 15 секунд, на любой вкладке)
  Wait.load(() => { const wb = $('#waitBadge'); if (wb) wb.textContent = Wait.count() || ''; });
  { const wb = $('#waitBadge'); if (wb) wb.textContent = Wait.count() || ''; }
  const open = S.notes.filter((n) => n.status === 'open' || n.status === 'in_progress').length;
  const nb = $('#notesBadge');
  nb.textContent = open || '';
  nb.classList.toggle('hot', S.notes.some((n) => n.status === 'open' && (n.author === 'owner' || n.author === 'manager')));
  const v = S.st.voice;
  $('#voiceBadge').textContent = v.lines.length ? `${v.takeCount}/${v.lines.length}` : '';
  const ep = S.st.episodes.at(-1);
  const total = ep ? ep.duration : S.st.scenes.reduce((a, s) => a + (s.video?.duration || s.duration), 0);
  $('#brandSub').textContent = `${ep ? ep.title + ', ' : ''}${S.st.scenes.length} ${plural(S.st.scenes.length, 'сцена', 'сцены', 'сцен')}, ${fmtDur(total)}`;
}

// ---- шапка: что агент делает сейчас
function renderNow() {
  const el = $('#now');
  const active = S.running.filter((r) => !r.ended);
  const top = active[0] || S.running[0];
  el.classList.toggle('idle', !top);
  if (!top) {
    const last = [...S.events.values()].filter((e) => e.stage !== 'notes').sort((a, b) => b.id - a.id)[0];
    fill(el, 
      h('span', { class: 'pulse' }),
      h('span', { class: 'msg' }, last ? `Сейчас ничего не идёт. Последнее: ${stageInfo(last.stage)[0]}${last.scene ? ' ' + sceneTitle(last.scene) : ''}${last.message ? ', ' + last.message : ''}` : 'Агент пока ничего не запускал'),
      last ? h('span', { class: 'ago', 'data-ago': last.time }, ago(last.time)) : null,
    );
    document.title = 'Maizen Animation Studio';
    return;
  }
  const cls = top.status === 'error' ? 'error' : top.ended ? 'done' : top.stale ? 'stale' : '';
  const indet = !top.ended && (top.progress == null || top.progress === 0);
  fill(el, 
    h('span', { class: `pulse ${top.ended ? '' : top.stale ? '' : 'on'} ${top.status === 'error' ? 'err' : ''}` }),
    stageChip(top.stage),
    top.session && top.session !== NO_SESSION ? sessionChip(top.session) : null,
    top.scene ? h('b', null, sceneTitle(top.scene)) : null,
    top.shot != null ? h('span', { class: 'muted' }, `план ${top.shot}`) : null,
    h('div', { class: `bar ${cls} ${indet ? 'indet' : ''}` }, h('i', { style: { width: pct(top.progress) } })),
    h('span', { class: 'pct' }, indet ? '' : pct(top.progress)),
    h('span', { class: 'msg', title: top.message || '' }, top.message || ''),
    active.length > 1 ? h('span', { class: 'more' }, `ещё ${active.length - 1}`) : null,
    h('span', { class: 'ago', 'data-ago': top.updated }, ago(top.updated)),
  );
  document.title = top.ended ? 'Maizen Animation Studio' : `${indet ? '' : pct(top.progress) + ' '}${stageInfo(top.stage)[0]} · Maizen Animation Studio`;
}

// ---- лента сцен
function checkChips(c) {
  if (!c || !c.found) return [h('span', { class: 'chip' }, 'проверки нет')];
  const out = [];
  out.push(c.gaps ? h('span', { class: 'chip bad', title: c.gapLines.join('\n') }, `пропуски ${c.gaps}`) : h('span', { class: 'chip ok' }, 'пропусков нет'));
  if (c.standard === 'выполнен') out.push(h('span', { class: 'chip ok' }, 'стандарт выполнен'));
  else if (c.misses) out.push(h('span', { class: 'chip bad', title: c.missLines.join('\n') }, `промахи ${c.misses}`));
  return out;
}
function qualityChip(r) {
  if (!r || !r.quality) return null;
  const [label, cls] = QUALITY[r.quality] || [r.quality, ''];
  return h('span', { class: `chip ${cls}` }, label);
}
function notesMini(list) {
  const c = { open: 0, in_progress: 0, fixed: 0, verified: 0 };
  for (const n of list) c[n.status]++;
  return h('span', { class: 'notes-mini', title: `заметки: открыто ${c.open}, в работе ${c.in_progress}, исправлено ${c.fixed}, проверено ${c.verified}` },
    c.open ? h('span', { style: { background: 'rgba(240,96,93,.2)', color: '#ffcfcd' } }, `${c.open} откр.`) : null,
    c.in_progress ? h('span', { style: { background: 'rgba(94,168,255,.2)', color: '#cfe3ff' } }, `${c.in_progress} в работе`) : null,
    c.fixed ? h('span', { style: { background: 'rgba(95,202,107,.2)', color: '#c9f2cd' } }, `${c.fixed} испр.`) : null);
}
function renderTimeline() {
  const cur = currentTarget();
  // куски фильма (черновик, финал, превью) смотрят во вкладке «Готовое»: здесь карточка есть только у открытого куска
  $('#timeline').replaceChildren(...targets().filter((t) => !t.data.piece || t.id === cur?.id).map((t) => targetCard(t, cur?.id === t.id)));
}
function targetCard(t, active) {
  const d = t.data, isEp = t.kind === 'episode';
  const ids = isEp ? new Set([...d.parts.map((p) => p.scene), 'episode']) : new Set([t.id]);
  const run = S.running.find((r) => !r.ended && (ids.has(r.scene) || (isEp && (r.stage === 'join' || r.stage === 'episode'))));
  const thumb = isEp
    ? h('div', { style: { display: 'flex', height: '100%' } }, d.parts.map((p) => { const sc = sceneById(p.scene); return sc?.sheet ? h('img', { src: sc.sheet.url, style: { width: `${100 / d.parts.length}%` }, loading: 'lazy' }) : null; }))
    : d.sheet ? h('img', { src: d.sheet.url, loading: 'lazy', alt: '' }) : h('div', { class: 'noimg' }, 'листа кадров нет');
  const ok = isEp ? d.parts.every((p) => sceneById(p.scene)?.check.ok) : d.check.ok;
  const notes = S.notes.filter((n) => ids.has(n.scene));
  return h('button', { class: `card ${active ? 'active' : ''}`, style: { borderTop: `3px solid ${ok ? 'var(--green)' : 'var(--red)'}` }, onclick: () => go(`scenes/${t.id}`), title: isEp ? 'эпизод целиком' : d.planId },
    h('div', { class: 'thumb' }, thumb,
      isEp ? h('span', { class: 'ep' }, 'весь эпизод') : null,
      run ? h('div', { class: 'live-badge' }, h('span', null, `${stageInfo(run.stage)[0]}${run.progress ? ' ' + pct(run.progress) : ''}`), h('div', { class: `bar ${run.progress ? '' : 'indet'}` }, h('i', { style: { width: pct(run.progress) } }))) : null),
    h('div', { class: 'card-body' },
      h('div', { class: 'card-title' }, h('b', null, d.title), h('span', { class: 'muted' }, isEp ? (d.video?.name || '') : d.planId)),
      h('div', { class: 'card-meta' }, isEp
        ? `${fmtDur(d.duration)}, ${d.parts.length} ${plural(d.parts.length, 'сцена', 'сцены', 'сцен')}`
        : `${fmtDur(d.video?.duration || d.duration)}, ${d.shotCount} ${plural(d.shotCount, 'план', 'плана', 'планов')}, ${d.lines.length} ${plural(d.lines.length, 'реплика', 'реплики', 'реплик')}`),
      h('div', { class: 'chips' }, isEp
        ? [h('span', { class: `chip ${ok ? 'ok' : 'bad'}` }, ok ? 'все сцены прошли проверку' : `проверка: ${d.parts.filter((p) => !sceneById(p.scene)?.check.ok).length} ${plural(d.parts.filter((p) => !sceneById(p.scene)?.check.ok).length, 'сцена', 'сцены', 'сцен')} с промахами`)]
        : [...checkChips(d.check), qualityChip(d.render)]),
      h('div', { class: 'card-foot' }, h('span', { title: d.updated || '' }, d.updated ? `обновлено ${when(d.updated)}` : ''), notesMini(notes))));
}

// ------------------------------------------------------------------ просмотр сцены или эпизода
let SV = null;
const SPEEDS = [0.25, 0.5, 1, 1.5, 2];

function renderSceneView() {
  const t = currentTarget();
  const root = $('#sceneView');
  if (!t) { root.replaceChildren(h('div', { class: 'empty' }, 'В series\\scenes пока нет сцен с plan.json')); SV = null; return; }
  if (!SV || SV.id !== t.id || !root.contains(SV.root)) buildSV(t, root);
  SV.t = t;
  updateSV();
}

function buildSV(t, root) {
  if (SV) { SV.video.pause(); SV.video.removeAttribute('src'); SV.video.load(); cancelAnimationFrame(SV.raf); }
  const sv = SV = { id: t.id, kind: t.kind, t, src: null, chosen: null, raf: 0, dragging: false, lineEls: [] };
  sv.video = h('video', { preload: 'auto', playsinline: true });
  sv.flash = h('div', { class: 'flash' });
  sv.banner = h('div', { class: 'banner', hidden: true });
  sv.nosrc = h('div', { class: 'nosrc', hidden: true }, 'Видео ещё нет');
  sv.wrap = h('div', { class: 'video-wrap' }, sv.video, sv.flash, sv.banner, sv.nosrc);
  sv.segs = h('div', { class: 'segs' });
  sv.played = h('div', { class: 'played' });
  sv.speech = h('div', { class: 'speech' });
  sv.marks = h('div', { class: 'marks' });
  sv.head = h('div', { class: 'playhead' });
  sv.tip = h('div', { class: 'tip', hidden: true });
  sv.scrub = h('div', { class: 'scrub', title: '' }, sv.segs, sv.played, sv.speech, sv.marks, sv.head, sv.tip);
  sv.playBtn = h('button', { class: 'icon-btn', title: 'Пуск и пауза (пробел)', onclick: (e) => { e.currentTarget.blur(); togglePlay(); } }, icon('play'));
  const fps = () => sv.t.kind === 'scene' ? sv.t.data.fps || 30 : 30;
  sv.timeEl = h('span', { class: 'time' }, '--:-- / --:--');
  sv.shotEl = h('span', { class: 'shot' });
  sv.speedSel = h('select', { class: 'speed-sel', title: 'Скорость', onchange: () => { sv.video.playbackRate = Number(sv.speedSel.value); } }, SPEEDS.map((s) => h('option', { value: String(s) }, `${String(s).replace('.', ',')}x`)));
  sv.speedSel.value = '1';
  sv.videoSel = h('select', { title: 'Какое видео', hidden: true, onchange: () => { sv.chosen = sv.videoSel.value; updateSV(); } });
  sv.muteBtn = h('button', { class: 'icon-btn mute-btn', title: 'Звук', onclick: (e) => { e.currentTarget.blur(); sv.video.muted = !sv.video.muted; sv.muteBtn.replaceChildren(icon(sv.video.muted ? 'mute' : 'vol')); } }, icon('vol'));
  sv.noteBtn = h('button', { class: 'btn primary', title: 'Пауза, снимок кадра и заметка с этим временем (N)', onclick: (e) => { e.currentTarget.blur(); openComposer(); } },
    h('span', { class: 'lbl-long' }, 'Заметка на этом месте'), h('span', { class: 'lbl-short' }, 'Заметка'), h('kbd', null, 'N'));
  sv.controls = h('div', { class: 'controls' },
    h('button', { class: 'icon-btn', title: 'Кадр назад (стрелка влево, с Shift на секунду)', onclick: (e) => { e.currentTarget.blur(); step(-1 / fps()); } }, icon('back')),
    sv.playBtn,
    h('button', { class: 'icon-btn', title: 'Кадр вперёд (стрелка вправо, с Shift на секунду)', onclick: (e) => { e.currentTarget.blur(); step(1 / fps()); } }, icon('fwd')),
    sv.timeEl, sv.shotEl, h('span', { class: 'grow' }), sv.speedSel, sv.muteBtn,
    h('button', { class: 'icon-btn', title: 'Во весь экран (F)', onclick: (e) => { e.currentTarget.blur(); fullscreen(); } }, icon('full')),
    sv.noteBtn);
  sv.composer = h('div', { class: 'composer', hidden: true });
  sv.player = h('div', { class: 'player' }, sv.wrap, sv.scrub, sv.controls, sv.composer);
  sv.headEl = h('div', { class: 'sv-head' });
  sv.sideHead = h('div', { class: 'side-head' });
  sv.sideList = h('div', { class: 'side-list' });
  sv.side = h('div', { class: 'side' }, sv.sideHead, sv.sideList);
  sv.info = h('div', { class: 'info-grid' });
  sv.root = h('div', null, sv.headEl, h('div', { class: 'sv-grid' }, sv.player, sv.side), sv.info);
  root.replaceChildren(sv.root);

  const v = sv.video;
  v.addEventListener('click', togglePlay);
  v.addEventListener('dblclick', fullscreen);
  v.addEventListener('loadedmetadata', () => {
    if (sv.keepTime != null) { v.currentTime = Math.min(sv.keepTime, v.duration || sv.keepTime); sv.keepTime = null; }
    applySeek();
    drawTrack();
    tick();
  });
  for (const ev of ['timeupdate', 'seeked', 'durationchange']) v.addEventListener(ev, tick);
  v.addEventListener('play', () => { sv.playBtn.replaceChildren(icon('pause')); loop(); });
  v.addEventListener('pause', () => { sv.playBtn.replaceChildren(icon('play')); tick(); });
  v.addEventListener('ended', () => sv.playBtn.replaceChildren(icon('play')));
  const loop = () => { cancelAnimationFrame(sv.raf); const f = () => { tick(); if (!v.paused) sv.raf = requestAnimationFrame(f); }; sv.raf = requestAnimationFrame(f); };

  const xTime = (e) => { const r = sv.scrub.getBoundingClientRect(); return Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * dur(); };
  sv.scrub.addEventListener('pointerdown', (e) => { if (e.target.closest('.mark')) return; sv.dragging = true; sv.scrub.setPointerCapture(e.pointerId); seek(xTime(e)); });
  sv.scrub.addEventListener('pointermove', (e) => {
    if (sv.dragging) seek(xTime(e));
    const t2 = xTime(e), r = sv.scrub.getBoundingClientRect();
    const mark = e.target.closest('.mark');
    const n = mark ? S.notes.find((x) => String(x.id) === mark.dataset.id) : null;
    sv.tip.hidden = false;
    sv.tip.style.left = `${Math.max(60, Math.min(r.width - 60, e.clientX - r.left))}px`;
    sv.tip.textContent = n ? `#${n.id} ${STATUS[n.status]}: ${n.text}` : `${fmtT(t2)}  ${whereAt(sv.t, t2).short}`;
  });
  sv.scrub.addEventListener('pointerup', () => { sv.dragging = false; });
  sv.scrub.addEventListener('pointerleave', () => { sv.tip.hidden = true; });
}

function dur() {
  const sv = SV; if (!sv) return 0;
  const vd = sv.video.duration;
  if (Number.isFinite(vd) && vd > 0) return vd;
  const d = sv.t.data;
  return (sv.t.kind === 'scene' ? (d.video?.duration || d.duration) : d.duration) || 0;
}
function seek(t) { if (!SV || !Number.isFinite(t)) return; SV.video.currentTime = Math.max(0, Math.min(t, dur() || t)); tick(); }
function step(d) { if (!SV) return; SV.video.pause(); seek(SV.video.currentTime + d); }
function togglePlay() { if (!SV || !SV.src) return; if (SV.video.paused) SV.video.play().catch(() => {}); else SV.video.pause(); }
function fullscreen() { if (!SV) return; if (document.fullscreenElement) document.exitFullscreen(); else SV.wrap.requestFullscreen?.(); }
function applySeek() {
  if (!SV || S.seekTo == null || !(SV.video.readyState >= 1)) return;
  const t = S.seekTo; S.seekTo = null;
  SV.video.pause();
  seek(t);
}

function shotAt(sc, t) {
  if (!sc || t == null) return null;
  for (const s of sc.shots) if (t >= s.start - 1e-6 && t < s.start + s.dur) return s.n;
  return sc.shots.length ? sc.shots.at(-1).n : null;
}
/** где находится время t в просматриваемом видео */
function whereAt(t, time) {
  if (t.kind === 'scene') {
    const shot = shotAt(t.data, time);
    return { scene: t.id, time, shot, short: shot ? `план ${shot}` : '', label: `${t.data.title}, ${fmtT(time)}${shot ? `, план ${shot}` : ''}` };
  }
  const p = t.data.parts.find((x) => time >= x.start - 1e-6 && time < x.start + x.dur) || (time >= dur() - 0.05 ? t.data.parts.at(-1) : null);
  if (p) {
    const sc = sceneById(p.scene), st = Math.max(0, time - p.start) + (p.at || 0), shot = shotAt(sc, st);   // at: клип монтажа начинается не с начала части
    const name = sc?.title || (p.title ? `${p.scene.split('/').pop()} ${p.title}` : p.scene);
    return { scene: p.scene, time: st, episodeTime: time, shot, short: `${name}, ${fmtT(st)}${shot ? `, план ${shot}` : ''}`, label: `${t.data.title} ${fmtT(time)}: ${name}, ${fmtT(st)}${shot ? `, план ${shot}` : ''}` };
  }
  return { scene: 'episode', time, episodeTime: time, short: '', label: `${t.data.title}, ${fmtT(time)}` };
}

function tick() {
  const sv = SV; if (!sv) return;
  const v = sv.video, d = dur(), t = v.currentTime || 0;
  const p = d ? Math.min(100, (t / d) * 100) : 0;
  sv.head.style.left = `${p}%`;
  sv.played.style.width = `${p}%`;
  sv.timeEl.textContent = `${fmtT(t)} / ${fmtT(d)}`;
  const w = whereAt(sv.t, t);
  sv.shotEl.textContent = sv.t.kind === 'scene' ? (w.shot ? `план ${w.shot} из ${sv.t.data.shotCount}` : '') : w.short;
  for (const l of sv.lineEls) l.el.classList.toggle('now', t >= l.t0 && t < l.t1);
}

// ---- заметки на шкале
function noteSceneTime(n) {
  if (n.time != null) return n.time;
  const sc = sceneById(n.scene);
  if (n.shot != null && sc?.shots[n.shot - 1]) return sc.shots[n.shot - 1].start + 0.05;
  return null;
}
function noteTimeIn(t, n) {
  if (t.kind === 'scene') return n.scene === t.id ? noteSceneTime(n) : null;
  if (n.scene === 'episode') return n.time ?? null;
  const st = noteSceneTime(n);
  // часть может стоять в ролике несколькими клипами монтажа (at: время части в начале клипа) или быть вырезана
  const p = t.data.parts.find((x) => x.scene === n.scene && (st == null || (st >= (x.at || 0) - 1e-6 && st < (x.at || 0) + x.dur + 1e-6)));
  return p && st != null ? p.start + st - (p.at || 0) : null;
}
function notesOf(t) {
  if (t.kind === 'scene') return S.notes.filter((n) => n.scene === t.id);
  const ids = new Set(t.data.parts.map((p) => p.scene));
  return S.notes.filter((n) => n.scene === 'episode' || ids.has(n.scene));
}

function drawTrack() {
  const sv = SV; if (!sv) return;
  const t = sv.t, d = dur();
  if (!d) return;
  const at = (x) => `${Math.max(0, Math.min(100, (x / d) * 100))}%`;
  const wid = (x) => `${Math.max(0, (x / d) * 100)}%`;
  if (t.kind === 'scene') {
    sv.segs.replaceChildren(...t.data.shots.map((s) => h('div', { class: 'seg-shot', style: { left: at(s.start), width: wid(s.dur) }, title: `план ${s.n}: ${fmtT(s.start)}, ${fmtDur(s.dur)}${s.actors.length ? ', ' + s.actors.join(' ') : ''}` }, (s.dur / d) * 100 > 2.2 ? h('span', null, s.n) : null)));
  } else {
    sv.segs.replaceChildren(...t.data.parts.map((p) => h('div', { class: 'seg-shot part', style: { left: at(p.start), width: wid(p.dur) }, title: `${sceneTitle(p.scene)}: ${fmtT(p.start)}, ${fmtDur(p.dur)}` }, h('span', null, sceneTitle(p.scene)))));
  }
  const colors = S.st.voice.colors || {};
  const lines = t.kind === 'scene' ? t.data.lines.map((l) => ({ ...l, off: 0 })) : t.data.parts.flatMap((p) => (sceneById(p.scene)?.lines || []).filter((l) => l.t >= (p.at || 0) - 1e-6 && l.t < (p.at || 0) + p.dur).map((l) => ({ ...l, off: p.start - (p.at || 0) })));
  sv.speech.replaceChildren(...lines.map((l) => h('i', { style: { left: at(l.off + l.t), width: wid(l.dur || 1), background: colors[l.who] || '#8a93a4' }, title: `${l.who}: ${l.text}` })));
  const marks = notesOf(t).map((n) => ({ n, time: noteTimeIn(t, n) })).filter((x) => x.time != null);
  sv.marks.replaceChildren(...marks.map(({ n, time }) => h('div', {
    // (цвет по тому, где правка сейчас: пишется, передана, в работе у кого, перерисовывается, готова; lib/noteflow.mjs)
    class: `mark${n.human ? ` k-${n.human.kind}` : ''}`, dataset: { id: String(n.id) }, style: { left: at(time), background: HUMAN_COLOR[n.human?.kind] || STATUS_COLOR[n.status] },
    title: `#${n.id} ${fmtT(time)}: ${n.human ? humanLine(n.human) : ''}
${String(n.text || '').slice(0, 140)}`,
    onclick: (e) => { e.stopPropagation(); focusNote(n, time); },
  })));
}

function focusNote(n, time) {
  if (!SV) return;
  SV.video.pause();
  if (time != null) seek(time);
  for (const el of $$('.note.hl', SV.sideList)) el.classList.remove('hl');
  for (const el of $$('.mark.hl', SV.marks)) el.classList.remove('hl');
  const card = $(`.note[data-id="${n.id}"]`, SV.sideList);
  if (card) { card.classList.add('hl'); card.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
  $(`.mark[data-id="${n.id}"]`, SV.marks)?.classList.add('hl');
}

function updateSV() {
  const sv = SV, t = sv.t, d = t.data;
  // заголовок
  fill(sv.headEl, 
    h('h2', null, d.title),
    t.kind === 'scene'
      ? h('span', { class: 'meta' }, `${d.planId}, ${fmtDur(d.video?.duration || d.duration)}, ${d.shotCount} ${plural(d.shotCount, 'план', 'плана', 'планов')}, ${d.width || '?'}x${d.height || '?'} ${d.fps} к/с, в кадре: ${Object.keys(d.cast).join(' ')}`)
      : h('span', { class: 'meta' }, `${d.video?.name || 'видео эпизода нет'}, ${fmtDur(d.duration)}, сцены: ${d.parts.map((p) => sceneTitle(p.scene)).join(', ')}`),
    h('span', { class: 'grow' }),
    sv.videoSel,
    h('span', { class: 'muted hint' }, 'пробел: пуск, стрелки: кадр, N: заметка'),
  );
  // какое видео
  const vids = d.videos || [];
  sv.videoSel.hidden = vids.length < 2;
  if (vids.length > 1) {
    const cur = sv.chosen || d.video?.name;
    sv.videoSel.replaceChildren(...vids.map((v) => h('option', { value: v.name }, `${v.name} (${when(v.mtime)})`)));
    sv.videoSel.value = cur;
  }
  const chosen = vids.find((v) => v.name === sv.chosen) || d.video;
  const url = chosen?.url || null;
  sv.nosrc.hidden = !!url;
  if (!url) { if (sv.src) { sv.video.removeAttribute('src'); sv.video.load(); sv.src = null; } }
  else if (sv.src !== url) {
    const sameFile = sv.src && sv.src.split('?')[0] === url.split('?')[0];
    if (!sv.src || !sameFile || sv.video.paused) setSrc(url, sameFile ? sv.video.currentTime : null);
    else showBanner(url, chosen);
  }
  drawTrack();
  renderSideNotes();
  renderInfo();
  tick();
  applySeek();
}

function setSrc(url, keepTime) {
  const sv = SV;
  sv.banner.hidden = true;
  sv.src = url;
  sv.keepTime = keepTime;
  sv.video.src = url;
}
function showBanner(url, v) {
  const sv = SV;
  sv.banner.hidden = false;
  sv.banner.replaceChildren(h('span', null, `Видео обновлено ${v?.mtime ? when(v.mtime) : ''}`), h('button', { class: 'btn small', onclick: () => setSrc(url, sv.video.currentTime) }, 'Показать новое'));
}

function renderSideNotes() {
  const sv = SV, t = sv.t;
  const list = notesOf(t).map((n) => ({ n, time: noteTimeIn(t, n) }))
    .sort((a, b) => (a.time ?? 1e9) - (b.time ?? 1e9) || a.n.id - b.n.id);
  const open = list.filter((x) => x.n.status === 'open' || x.n.status === 'in_progress').length;
  sv.sideHead.replaceChildren(h('h3', { style: { margin: 0 } }, `Заметки ${t.kind === 'scene' ? 'сцены' : 'эпизода'}`), h('span', { class: 'muted' }, `${list.length}, не исправлено ${open}`));
  const general = t.kind === 'episode' ? S.notes.filter((n) => !n.scene && (n.status === 'open' || n.status === 'in_progress')) : [];
  const items = list.map(({ n, time }) => noteCard(n, { time, onPick: () => focusNote(n, time) }));
  if (!items.length) items.push(h('div', { class: 'empty' }, 'Заметок пока нет. Поставьте видео на паузу в нужном месте и нажмите «Заметка на этом месте».'));
  if (general.length) {
    items.push(h('button', { class: 'btn small', style: { alignSelf: 'flex-start', marginTop: '6px' }, onclick: () => { S.showGeneral = !S.showGeneral; renderSideNotes(); } },
      `${S.showGeneral ? 'Скрыть' : 'Показать'} общие заметки без места (${general.length})`));
    if (S.showGeneral) items.push(...general.map((n) => noteCard(n, {})));
  }
  sv.sideList.replaceChildren(...items);
}

function renderInfo() {
  const sv = SV, t = sv.t, d = t.data;
  const cards = [];
  sv.lineEls = [];
  if (t.kind === 'scene') {
    const c = d.check;
    cards.push(h('div', { class: 'panel' },
      h('h3', null, 'Проверка движка'),
      h('div', { class: 'chips' }, checkChips(c)),
      c.found ? h('div', { class: 'muted', style: { marginTop: '6px', fontSize: '13px' } }, c.summary || '') : h('div', { class: 'muted' }, 'check.log не найден'),
      c.gapLines.length ? h('ul', { class: 'misses' }, c.gapLines.slice(0, 20).map((l) => h('li', null, l))) : null,
      c.missLines.length ? h('ul', { class: 'misses' }, c.missLines.slice(0, 20).map((l) => h('li', null, l))) : (c.found && !c.gaps ? h('ul', { class: 'misses' }, h('li', { class: 'ok' }, 'промахов нет')) : null),
      c.feet ? h('div', { class: 'muted', style: { fontSize: '12px', marginTop: '6px' } }, c.feet) : null,
      h('div', { class: 'links' }, c.file ? h('button', { class: 'btn small', onclick: () => lbText(c.file.url, c.file.path) }, `check.log, ${when(c.file.mtime)}`) : null)));
    const r = d.render;
    cards.push(h('div', { class: 'panel' },
      h('h3', null, 'Рендер'),
      r.found ? h('dl', { class: 'kv' },
        h('dt', null, 'качество'), h('dd', null, qualityChip(r) || '?'),
        r.size ? [h('dt', null, 'кадр'), h('dd', null, `${r.size}, ${r.fps} к/с, ${r.frames} кадров`)] : null,
        r.wallSeconds ? [h('dt', null, 'время'), h('dd', null, `${fmtDur(r.wallSeconds)}, ${r.framesPerSecond} к/с на рисование`)] : null,
        r.codec ? [h('dt', null, 'кодек'), h('dd', null, r.codec)] : null,
        r.lufs != null ? [h('dt', null, 'громкость'), h('dd', null, `${r.lufs} LUFS, пик ${r.truePeak}`)] : null,
        r.motion ? [h('dt', null, 'движение'), h('dd', null, `склеек в минуту ${r.motion.cutsPerMin}, план в среднем ${r.motion.shotMedian} с`)] : null,
        !r.complete && r.framesTotal ? [h('dt', null, 'идёт'), h('dd', null, `${r.framesDone}/${r.framesTotal} кадров`)] : null,
      ) : h('div', { class: 'muted' }, 'render.log не найден'),
      r.note ? h('div', { class: 'muted', style: { fontSize: '12.5px', marginTop: '8px' } }, r.note) : null,
      r.motion?.misses?.length ? h('ul', { class: 'misses' }, r.motion.misses.map((m) => h('li', null, m))) : null,
      h('div', { class: 'links' },
        r.file ? h('button', { class: 'btn small', onclick: () => lbText(r.file.url, r.file.path) }, `render.log, ${when(r.file.mtime)}`) : null,
        d.stillsLog ? h('button', { class: 'btn small', onclick: () => lbText(d.stillsLog.url, d.stillsLog.path) }, 'stills.log') : null,
        d.plan ? h('button', { class: 'btn small', onclick: () => lbText(d.plan.url, d.plan.path) }, 'plan.json') : null)));
    const colors = S.st.voice.colors || {};
    const linesEl = h('div', { class: 'lines' }, d.lines.map((l) => {
      const el = h('div', { class: 'ln', title: 'перейти к реплике', onclick: () => { SV.video.pause(); seek(l.t); } },
        h('span', { class: 't' }, fmtT(l.t)), h('span', { class: 'who', style: { color: colors[l.who] || 'inherit' } }, l.who), h('span', null, l.text));
      sv.lineEls.push({ el, t0: l.t, t1: l.t + (l.dur || 1) });
      return el;
    }));
    cards.push(h('div', { class: 'panel' }, h('h3', null, `Реплики (${d.lines.length})`), d.lines.length ? linesEl : h('div', { class: 'muted' }, 'в плане реплик нет')));
    cards.push(h('div', { class: 'panel' },
      h('h3', null, 'Лист кадров'),
      d.sheet ? h('img', { class: 'sheet-img', src: d.sheet.url, alt: 'лист кадров', onclick: () => lbImage(d.sheet.url, `${d.sheet.path}, ${when(d.sheet.mtime)}`) }) : h('div', { class: 'muted' }, 'sheet.jpg ещё нет'),
      d.images.length ? [h('h3', { style: { marginTop: '12px' } }, 'Кадры'), h('div', { class: 'thumbs' }, d.images.map((im) => h('img', { src: im.url, title: im.name, loading: 'lazy', onclick: () => lbImage(im.url, im.path) })))] : null));
    cards.push(h('div', { class: 'panel' },
      h('h3', null, 'Файлы сцены'),
      h('dl', { class: 'kv' },
        h('dt', null, 'папка'), h('dd', { class: 'mono' }, d.dir),
        d.generator ? [h('dt', null, 'план из'), h('dd', { class: 'mono' }, d.generator.path)] : null,
        ...d.videos.map((v) => [h('dt', null, 'видео'), h('dd', null, h('a', { href: v.url, onclick: (e) => { e.preventDefault(); sv.chosen = v.name; updateSV(); } }, v.name), h('span', { class: 'muted' }, ` ${(v.size / 1048576).toFixed(1)} МБ, ${when(v.mtime)}`))]))));
  } else {
    cards.push(h('div', { class: 'panel' },
      h('h3', null, 'Сцены в эпизоде'),
      h('div', { class: 'lines' }, d.parts.map((p) => {
        const sc = sceneById(p.scene);
        const el = h('div', { class: 'ln', style: { gridTemplateColumns: '64px 1fr auto' }, onclick: () => { SV.video.pause(); seek(p.start); } },
          h('span', { class: 't' }, fmtT(p.start)), h('span', null, h('b', null, sc?.title || p.scene), ' ', h('span', { class: 'muted' }, sc?.planId || '')),
          h('span', { class: 'chips' }, sc ? checkChips(sc.check) : null));
        sv.lineEls.push({ el, t0: p.start, t1: p.start + p.dur });
        return el;
      }))));
    cards.push(h('div', { class: 'panel' },
      h('h3', null, 'Видео эпизода'),
      d.videos.length ? h('dl', { class: 'kv' }, d.videos.map((v) => [h('dt', null, v === d.video ? 'основное' : 'ещё'), h('dd', null, h('a', { href: v.url, onclick: (e) => { e.preventDefault(); sv.chosen = v.name; updateSV(); } }, v.name), h('span', { class: 'muted' }, ` ${fmtDur(v.duration)}, ${(v.size / 1048576).toFixed(1)} МБ, ${when(v.mtime)}`))])) : h('div', { class: 'muted' }, 'файлов episode*.mp4 нет')));
    if (S.st.checks.length) cards.push(h('div', { class: 'panel' }, h('h3', null, 'Последние проверочные листы (series\\checks)'),
      h('div', { class: 'thumbs' }, S.st.checks.filter((c) => /\.(png|jpe?g)$/i.test(c.name)).slice(0, 12).map((c) => h('img', { src: c.url, title: c.name, loading: 'lazy', onclick: () => lbImage(c.url, `${c.name}, ${when(c.mtime)}`) })))));
  }
  fill(sv.info, cards);
}

// ---- заметка с места в видео
function openComposer() {
  const sv = SV; if (!sv) return;
  if (S.tab !== 'scenes') return;
  const v = sv.video;
  v.pause();
  const time = v.currentTime || 0;
  let image = null;
  if (v.readyState >= 2 && v.videoWidth) {
    try {
      const c = document.createElement('canvas');
      c.width = v.videoWidth; c.height = v.videoHeight;
      c.getContext('2d').drawImage(v, 0, 0);
      image = c.toDataURL('image/jpeg', 0.9);
    } catch (e) { console.warn('кадр не снят', e); }
  }
  sv.flash.classList.add('go');
  requestAnimationFrame(() => requestAnimationFrame(() => sv.flash.classList.remove('go')));
  const where = whereAt(sv.t, time);
  sv.compose = { time, image, where };
  const ta = h('textarea', {
    placeholder: 'Что здесь не так? Например: рука проходит сквозь тело, герой у края кадра, рот не двигается.',
    onkeydown: (e) => {
      if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); saveComposer(ta); }
      if (e.key === 'Escape') { e.preventDefault(); closeComposer(); }
    },
  });
  fill(sv.composer, 
    image ? h('img', { src: image, alt: 'кадр' }) : h('div', { class: 'empty' }, 'кадр не снят: видео ещё не загружено'),
    h('div', null,
      h('div', { class: 'where' }, `Новая заметка: ${where.label}`),
      ta,
      h('div', { class: 'row' },
        h('button', { class: 'btn primary', onclick: () => saveComposer(ta) }, 'Сохранить', h('kbd', null, 'Ctrl+Enter')),
        h('button', { class: 'btn', onclick: closeComposer }, 'Отмена'),
        h('span', { class: 'muted' }, 'кадр, время и план сохранятся вместе с текстом'))));
  sv.composer.hidden = false;
  ta.focus();
  sv.composer.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
}
function closeComposer() { if (SV) { SV.composer.hidden = true; SV.composer.replaceChildren(); SV.compose = null; } }
async function saveComposer(ta) {
  const sv = SV; if (!sv?.compose || sv.compose.saving) return;   // второй щелчок, пока первая запись ещё идёт, ничего не делает
  const text = ta.value.trim();
  if (!text) { ta.focus(); toast('Напишите, что не так', 'bad'); return; }
  sv.compose.saving = true;
  const w = sv.compose.where;
  const body = { text, author: 'owner', scene: w.scene, time: Math.round(w.time * 1000) / 1000, image: sv.compose.image || undefined };
  if (w.shot != null) body.shot = w.shot;
  if (w.episodeTime != null) body.episodeTime = Math.round(w.episodeTime * 1000) / 1000;
  try {
    const r = await api('POST', '/api/notes', body);
    upsertNote(r.note);
    closeComposer();
    toast(`Заметка #${r.note.id} сохранена: ${w.label}`, 'ok');
  } catch (e) { if (sv.compose) sv.compose.saving = false; toast(`Заметка не сохранена: ${e.message}`, 'bad'); }
}

// ------------------------------------------------------------------ карточка заметки
function statusSelect(n) {
  const sel = h('select', {
    class: `status-sel s-${n.status}`, title: 'статус заметки',
    onclick: (e) => e.stopPropagation(),
    onchange: async (e) => {
      e.stopPropagation();
      try { const r = await api('PATCH', `/api/notes/${n.id}`, { status: sel.value, author: 'owner' }); upsertNote(r.note); }
      catch (err) { toast(`Статус не изменён: ${err.message}`, 'bad'); sel.value = n.status; }
    },
  }, STATUS_ORDER.map((s) => h('option', { value: s }, STATUS[s])));
  sel.value = n.status;
  return sel;
}
function whereLink(n) {
  if (!n.scene) return null;
  const t = noteSceneTime(n);
  const label = n.scene === 'episode'
    ? `эпизод${n.time != null ? ', ' + fmtT(n.time) : ''}`
    : `${sceneTitle(n.scene)}${t != null && n.time != null ? ', ' + fmtT(n.time) : ''}${n.shot != null ? `, план ${n.shot}` : ''}`;
  const target = n.scene === 'episode' ? S.st.episodes.at(-1)?.id : n.scene;
  // сцена не из series/scenes (episode1/s03, ep2-beach/part3): место открывается в живой сцене
  if (n.scene !== 'episode' && !sceneById(n.scene) && n.scene.includes('/')) {
    const [g, name] = n.scene.split('/');
    return h('span', { class: 'where', title: 'открыть это место в живой сцене', onclick: (e) => { e.stopPropagation(); go(`stage/${g}/scenes/${name}${n.time != null ? '@' + Number(n.time).toFixed(2) : ''}`); } }, label);
  }
  return h('span', { class: 'where', title: 'открыть это место', onclick: (e) => { e.stopPropagation(); go(`scenes/${target}${t != null ? '@' + t.toFixed(2) : ''}`); } }, label);
}
const HUMAN_COLOR = { writing: '#78c8ff', accepted: '#e0b24a', sent: '#e0b24a', working: '#f2d14b', rendering: '#8fd18f', fixed: '#8fd18f', ready: '#5fca6b', verified: '#7d8796' };
/** статус правки словами для человека (считает студия: human { kind, text с %T, time, link }); lib/noteflow.mjs */
function humanLine(hs) {
  if (!hs || !hs.text) return '';
  if (!hs.time) return hs.text.replace(/ \(до %t\)| \(начата %T\)| %T/g, '').replace('%t', '');
  const d = new Date(hs.time), n = new Date(), hm = d.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
  const day = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(), diff = Math.round((day(n) - day(d)) / 86400000);
  const phrase = diff === 0 ? `в ${hm}` : diff === 1 ? `вчера в ${hm}` : `${String(d.getDate()).padStart(2, '0')}.${String(d.getMonth() + 1).padStart(2, '0')} в ${hm}`;
  const left = hs.until ? (hs.until > Date.now() ? `, ≈ ${Math.max(1, Math.round((hs.until - Date.now()) / 60000))} мин` : hs.over && Date.now() > hs.over ? ', идёт дольше обычного' : ', вот-вот') : '';
  return hs.text.replace('%t', hm).replace('%T', phrase) + (hs.kind === 'working' ? left : '');
}
/** полоска внизу окна, пока владелец пишет правки: сколько принято, когда уйдут в работу, кнопка «Я закончил правки» */
let batchBarEl = null, batchBusy = false;
function renderBatchBar() {
  const mine = (S.notes || []).filter((n) => n.author === 'owner' && n.human?.kind === 'writing');
  const until = Math.max(0, ...mine.map((n) => n.human.time || 0)), open = mine.length > 0 && Date.now() < until && !S.st?.guest;
  if (!batchBarEl) { batchBarEl = h('div', { class: 'batch-bar', hidden: true }); document.body.append(batchBarEl); setInterval(renderBatchBar, 5000); }
  batchBarEl.hidden = !open;
  if (!open) return;
  const films = [...new Set(mine.map((n) => String(n.scene || '').split('/')[0]).filter(Boolean))];
  batchBarEl.replaceChildren(
    h('span', null, `Правки приняты: ${mine.length}. Пишите спокойно, исправлять начнут все сразу, когда закончите. Сами уйдут в работу в ${new Date(until).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })}.`),
    h('button', { class: 'btn primary', disabled: batchBusy, onclick: async () => {
      batchBusy = true; renderBatchBar();
      try { const r = await api('POST', '/api/notes/settle', films.length === 1 ? { film: films[0] } : {}); toast(r.closed?.length ? `Правки переданы в работу: ${r.closed.length}` : 'Правки уже переданы', 'info'); }
      catch (err) { toast(`Не получилось: ${err.message}`, 'error'); }
      finally { batchBusy = false; renderBatchBar(); }
    } }, batchBusy ? 'Передаём...' : 'Я закончил правки'));
}
function noteCard(n, { time, onPick, board } = {}) {
  const editing = S.editing === n.id;
  const hist = (n.history || []).filter((x) => x.msg).slice(-2);
  const textEl = editing
    ? (() => {
      const ta = h('textarea', { value: n.text, onclick: (e) => e.stopPropagation() });
      setTimeout(() => ta.focus(), 0);
      return h('div', null, ta, h('div', { class: 'note-actions', style: { marginTop: '6px' } },
        h('button', { class: 'btn small primary', onclick: async (e) => { e.stopPropagation(); try { const r = await api('PATCH', `/api/notes/${n.id}`, { text: ta.value, author: 'owner' }); S.editing = null; upsertNote(r.note); } catch (err) { toast(err.message, 'bad'); } } }, 'Сохранить'),
        h('button', { class: 'btn small', onclick: (e) => { e.stopPropagation(); S.editing = null; rerenderNotes(); } }, 'Отмена')));
    })()
    : h('div', { class: 'note-text' }, n.text);
  const card = h('div', {
    class: `note s-${n.status} ${onPick ? 'click' : ''}`, dataset: { id: String(n.id) }, draggable: board ? 'true' : null,
    onclick: onPick ? () => onPick() : null,
    ondragstart: board ? (e) => { e.dataTransfer.setData('text/plain', String(n.id)); e.dataTransfer.effectAllowed = 'move'; } : null,
  },
  n.imageUrl ? h('img', { class: 'note-img', src: n.imageUrl, loading: 'lazy', alt: '', onclick: (e) => { e.stopPropagation(); lbImage(n.imageUrl, `#${n.id}: ${n.text}`); } }) : null,
  h('div', { class: 'note-main' },
    h('div', { class: 'note-head' },
      h('b', null, `#${n.id}`),
      onPick && time != null ? h('span', { class: 'mono muted' }, fmtT(time)) : whereLink(n),
      n.group ? h('span', { class: 'tag' }, n.group) : null,
      board ? Soft.chip(n) : null,
      h('span', { class: `author ${n.author}` }, n.author === 'agent' ? 'агент' : n.author === 'manager' ? `менеджер${n.by ? ' ' + n.by : ''}` : 'владелец'),
      h('span', { class: 'sp' }),
      statusSelect(n)),
    textEl,
    n.human && !editing ? h('div', { class: `note-human ${n.human.kind}` }, humanLine(n.human),
      n.human.kind === 'ready' && n.human.link ? h('span', { class: 'where', title: 'открыть это место в перерисованном ролике', onclick: (e) => { e.stopPropagation(); go(`scenes/${n.human.link.id}${n.human.link.time != null ? '@' + Number(n.human.link.time).toFixed(2) : ''}`); } }, 'смотреть') : null) : null,
    hist.map((x) => h('div', { class: `note-hist ${x.author}` }, h('b', null, `${x.author === 'agent' ? 'Агент' : x.author === 'manager' ? `Менеджер${x.by ? ' ' + x.by : ''}` : 'Владелец'}${x.status ? ', ' + STATUS[x.status] : ''}:`), x.msg)),
    board && !editing ? h('div', { class: 'note-actions' },
      h('span', { class: 'muted', style: { fontSize: '11.5px', flex: 1 } }, when(n.updated || n.created)),
      h('button', { class: 'btn small ghost', onclick: (e) => { e.stopPropagation(); S.editing = n.id; rerenderNotes(); } }, 'изменить'),
      h('button', { class: 'btn small ghost danger', onclick: async (e) => { e.stopPropagation(); if (!confirm(`Удалить заметку #${n.id}? Она уйдёт в data/notes-trash.jsonl.`)) return; try { await api('DELETE', `/api/notes/${n.id}`); removeNote(n.id); } catch (err) { toast(err.message, 'bad'); } } }, 'удалить')) : null));
  return card;
}

function upsertNote(note) {
  const i = S.notes.findIndex((n) => n.id === note.id);
  if (i >= 0) S.notes[i] = note; else S.notes.push(note);
  rerenderNotes();
}
function removeNote(id) { S.notes = S.notes.filter((n) => n.id !== id); rerenderNotes(); }
function rerenderNotes() {
  renderBadges();
  renderBatchBar();
  stageView?.notesChanged();
  Panels.notesChanged?.();
  if (S.tab === 'scenes') { renderTimeline(); if (SV) { drawTrack(); renderSideNotes(); } }
  if (S.tab === 'notes') { renderBoardCols(); Soft.refresh(); }
}
/** заметка из блока «Софт»: показать её карточку на доске (фильтры доски сбрасываются, если она скрыта ими) */
function pickBoardNote(id) {
  let card = $(`#tab-notes .board .note[data-id="${id}"]`);
  if (!card) { S.board = { scene: '', author: '', q: '', hideVerified: false }; renderBoard(); card = $(`#tab-notes .board .note[data-id="${id}"]`); }
  if (!card) return;
  card.scrollIntoView({ behavior: 'smooth', block: 'center' });
  card.classList.add('hl'); setTimeout(() => card.classList.remove('hl'), 2500);
}

// ------------------------------------------------------------------ доска заметок
let boardEls = null;
function renderBoard() {
  const root = $('#tab-notes');
  if (!boardEls) {
    const sceneSel = h('select', { onchange: () => { S.board.scene = sceneSel.value; renderBoardCols(); } });
    const authorSel = h('select', { onchange: () => { S.board.author = authorSel.value; renderBoardCols(); } },
      h('option', { value: '' }, 'все авторы'), h('option', { value: 'owner' }, 'владелец'), h('option', { value: 'manager' }, 'менеджер'), h('option', { value: 'agent' }, 'агент'));
    const q = h('input', { type: 'search', placeholder: 'поиск по тексту', oninput: () => { S.board.q = q.value.trim().toLowerCase(); renderBoardCols(); } });
    const hideV = h('label', { class: 'muted', style: { display: 'flex', gap: '6px', alignItems: 'center' } },
      h('input', { type: 'checkbox', onchange: (e) => { S.board.hideVerified = e.target.checked; renderBoardCols(); } }), 'скрыть проверенные');
    const ta = h('textarea', { placeholder: 'Новая общая заметка для агента (без места в видео)', style: { minHeight: '58px' } });
    const addScene = h('select', null);
    const add = h('div', { class: 'add-note' }, ta, h('div', { class: 'opts' }, addScene,
      h('button', { class: 'btn primary', onclick: async () => {
        const text = ta.value.trim(); if (!text) { ta.focus(); return; }
        try { const r = await api('POST', '/api/notes', { text, author: 'owner', scene: addScene.value || undefined }); ta.value = ''; upsertNote(r.note); toast(`Заметка #${r.note.id} добавлена`, 'ok'); }
        catch (e) { toast(e.message, 'bad'); }
      } }, 'Добавить заметку')));
    const cols = h('div', { class: 'board' });
    root.replaceChildren(h('div', { class: 'board-bar' }, h('h2', null, 'Заметки'), h('span', { class: 'muted', id: 'boardCount' }), h('span', { class: 'grow' }), sceneSel, authorSel, q, hideV), Soft.block(pickBoardNote, () => renderBoardCols()), add, cols);
    boardEls = { sceneSel, addScene, cols, authorSel, q, hideV };
  }
  const opts = [['', 'все сцены'], ...S.st.scenes.map((s) => [s.id, s.title]), ['episode', 'эпизод целиком'], ['none', 'без сцены']];
  boardEls.sceneSel.replaceChildren(...opts.map(([v, l]) => h('option', { value: v }, l)));
  boardEls.sceneSel.value = S.board.scene;
  boardEls.authorSel.value = S.board.author; boardEls.q.value = S.board.q; boardEls.hideV.querySelector('input').checked = S.board.hideVerified;
  const addCur = boardEls.addScene.value;
  boardEls.addScene.replaceChildren(h('option', { value: '' }, 'без сцены'), ...S.st.scenes.map((s) => h('option', { value: s.id }, s.title)));
  boardEls.addScene.value = addCur;
  renderBoardCols();
}
function renderBoardCols() {
  if (!boardEls) return;
  const f = S.board;
  const list = S.notes.filter((n) => {
    if (f.scene === 'none' ? n.scene : f.scene && n.scene !== f.scene) return false;
    if (f.author && n.author !== f.author) return false;
    if (f.q && !n.text.toLowerCase().includes(f.q) && !String(n.id).includes(f.q) && !(n.group || '').toLowerCase().includes(f.q)) return false;
    return true;
  });
  $('#boardCount').textContent = `${list.length} из ${S.notes.length}`;
  boardEls.cols.replaceChildren(...STATUS_ORDER.filter((s) => !(f.hideVerified && s === 'verified')).map((s) => {
    const items = list.filter((n) => n.status === s).sort((a, b) => (s === 'open' ? a.id - b.id : (b.updated || b.created).localeCompare(a.updated || a.created)));
    const col = h('div', {
      class: 'col', dataset: { status: s },
      ondragover: (e) => { e.preventDefault(); col.classList.add('drop'); },
      ondragleave: () => col.classList.remove('drop'),
      ondrop: async (e) => {
        e.preventDefault(); col.classList.remove('drop');
        const id = e.dataTransfer.getData('text/plain');
        const n = S.notes.find((x) => String(x.id) === id);
        if (!n || n.status === s) return;
        try { const r = await api('PATCH', `/api/notes/${id}`, { status: s, author: 'owner' }); upsertNote(r.note); } catch (err) { toast(err.message, 'bad'); }
      },
    }, h('h4', null, h('span', { style: { color: STATUS_COLOR[s] } }, STATUS[s]), h('span', null, items.length)),
    items.length ? items.map((n) => noteCard(n, { board: true })) : h('div', { class: 'muted', style: { fontSize: '12.5px', padding: '8px' } }, 'пусто'));
    return col;
  }));
}

// ------------------------------------------------------------------ голоса
const audioEls = new Map();
function sampleAudio(url) {
  if (!audioEls.has(url)) audioEls.set(url, h('audio', { controls: true, preload: 'none', src: url }));
  return audioEls.get(url);
}
const player = new Audio();
let playingKey = null;
player.addEventListener('pause', () => { playingKey = null; markPlaying(); });
player.addEventListener('ended', () => { playingKey = null; markPlaying(); });
function playBtn(url, key, title) {
  return h('button', { class: `play ${playingKey === key ? 'on' : ''}`, dataset: { key }, title: title || 'слушать', disabled: !url, onclick: () => {
    if (playingKey === key && !player.paused) { player.pause(); return; }
    for (const a of audioEls.values()) a.pause();
    player.src = url; player.play().catch((e) => toast(`Не играет: ${e.message}`, 'bad'));
    playingKey = key; markPlaying();
  } }, icon(playingKey === key ? 'pause' : 'play'));
}
function markPlaying() { for (const b of $$('.play[data-key]')) { const on = b.dataset.key === playingKey; b.classList.toggle('on', on); b.replaceChildren(icon(on ? 'pause' : 'play')); } }

function renderVoices() {
  const root = $('#tab-voices');
  const v = S.st.voice;
  const colors = v.colors || {};
  const voiceColor = {};
  for (const l of v.lines) if (!voiceColor[l.voice]) voiceColor[l.voice] = colors[l.who];
  const groups = new Map();
  const grp = (key) => { if (!groups.has(key)) groups.set(key, { samples: [], ref: null }); return groups.get(key); };
  for (const s of v.samples) grp(s.voice.split('-')[0]).samples.push(s);
  for (const r of v.refs) grp(r.voice.split('-')[0]).ref = r;
  const groupEls = [...groups].map(([key, g]) => h('div', { class: 'panel vg' },
    h('h3', null, h('span', { class: 'dot', style: { background: voiceColor[key] || colors[key.toUpperCase()] || '#8a93a4' } }), VOICE_NAMES[key] || key,
      h('span', { class: 'muted', style: { fontWeight: 400, fontSize: '12px' } }, `${v.lines.filter((l) => l.voice === key).length} ${plural(v.lines.filter((l) => l.voice === key).length, 'реплика', 'реплики', 'реплик')}`)),
    g.ref ? h('div', { class: 'smp' }, h('span', { class: 'chip ok', title: g.ref.path }, 'свой голос'), sampleAudio(g.ref.url)) : null,
    g.samples.sort((a, b) => a.voice.length - b.voice.length || a.voice.localeCompare(b.voice)).map((s) => h('div', { class: 'smp' },
      h('span', { class: 'muted', title: s.path }, s.voice === key ? 'образец' : `образец ${s.voice.slice(key.length + 1)}`), sampleAudio(s.url)))));
  const sceneIds = [...new Set(v.lines.map((l) => l.scene))];
  const tables = sceneIds.map((sid) => {
    const lines = v.lines.filter((l) => l.scene === sid);
    const have = lines.filter((l) => l.take).length;
    return h('div', { class: 'vsec' },
      h('div', { class: 'vstats', style: { marginBottom: '6px' } }, h('h3', { style: { margin: 0 } }, sceneTitle(sid)),
        h('span', { class: `chip ${have === lines.length ? 'ok' : have ? 'warn' : ''}` }, `дублей ${have} из ${lines.length}`)),
      h('table', { class: 'vtable' },
        h('thead', null, h('tr', null, h('th', null, ''), h('th', null, 'id'), h('th', null, 'время'), h('th', null, 'кто'), h('th', null, 'текст'), h('th', null, 'дубль'))),
        h('tbody', null, lines.map((l) => h('tr', null,
          h('td', null, playBtn(l.take?.url, `take:${l.id}`, l.take ? l.take.path : 'дубля ещё нет')),
          h('td', { class: 'mono' }, l.id),
          h('td', { class: 't' }, h('a', { href: `#scenes/${sid}@${l.t}`, title: 'открыть сцену на этой реплике' }, fmtT(l.t)), h('div', { class: 'muted' }, `${String(l.dur).replace('.', ',')} с`)),
          h('td', { class: 'who', style: { color: colors[l.who] || 'inherit' } }, l.who),
          h('td', null, l.text),
          h('td', { class: 'take' }, l.take
            ? [h('span', { class: 'chip ok', title: l.take.path }, l.take.name), h('div', { class: 'muted', style: { fontSize: '11.5px' } }, when(l.take.mtime)),
              l.alts.length ? h('div', { style: { display: 'flex', gap: '4px', marginTop: '4px', flexWrap: 'wrap' } }, l.alts.map((a) => playBtn(a.url, `alt:${a.name}`, a.name))) : null]
            : h('span', { class: 'dim' }, 'нет')))))));
  });
  fill(root, 
    h('div', { class: 'board-bar' }, h('h2', null, 'Голоса'),
      h('span', { class: `chip ${v.takeCount === v.lines.length && v.lines.length ? 'ok' : 'warn'}` }, `дублей ${v.takeCount} из ${v.lines.length}`),
      h('span', { class: 'grow' }),
      h('span', { class: 'muted mono', title: 'папка дублей' }, v.takesDirExists ? v.takesDir : `папки дублей ещё нет: ${v.takesDir}`)),
    h('div', { class: 'voice-groups' }, groupEls.length ? groupEls : h('div', { class: 'empty' }, 'образцов голосов нет')),
    v.extraTakes.length ? h('div', { class: 'panel', style: { marginBottom: '16px' } }, h('h3', null, `Дубли без реплики в lines.json (${v.extraTakes.length})`),
      h('div', { style: { display: 'flex', gap: '8px', flexWrap: 'wrap' } }, v.extraTakes.map((x) => h('span', { style: { display: 'inline-flex', gap: '6px', alignItems: 'center' } }, playBtn(x.url, `extra:${x.name}`, x.path), x.name)))) : null,
    tables.length ? tables : h('div', { class: 'empty' }, 'series\\voice\\lines.json пуст или не найден'));
}

// ------------------------------------------------------------------ живая панель
function renderLive() { renderRunning(); renderFeed(); }

function renderRunning() {
  const list = S.running;
  const active = list.filter((r) => !r.ended);
  $('#runCount').textContent = active.length ? `${active.length} ${plural(active.length, 'этап', 'этапа', 'этапов')}` : '';
  const el = $('#running');
  if (!list.length) { el.replaceChildren(h('div', { class: 'muted', style: { fontSize: '13px', padding: '2px 0 8px' } }, 'Сейчас ничего не запущено.')); return; }
  el.replaceChildren(...list.map((r, i) => {
    const cls = r.status === 'error' ? 'error' : r.ended ? 'done' : r.stale ? 'stale' : '';
    const showImg = r.imageUrl && !r.ended && i === list.findIndex((x) => x.imageUrl && !x.ended);   // картинка только у верхнего идущего этапа
    const indet = !r.ended && !r.progress;
    return h('div', { class: `run ${cls}` },
      h('div', { class: 'run-head' }, h('span', { class: `st-ico ${r.status}` }, EV_ICON[r.status] || '?'), stageChip(r.stage),
        r.session && r.session !== NO_SESSION ? sessionChip(r.session) : null,
        r.scene ? h('b', null, sceneTitle(r.scene)) : null, r.shot != null ? h('span', { class: 'muted' }, `план ${r.shot}`) : null,
        h('span', { class: 'grow' }),
        h('span', { class: 'muted', 'data-since': r.started, 'data-until': r.ended || '' }, span(r.started, r.ended))),
      h('div', { class: 'run-row' }, h('div', { class: `bar ${cls} ${indet ? 'indet' : ''}` }, h('i', { style: { width: pct(r.progress) } })), h('span', { class: 'pct' }, r.stale ? 'нет вестей' : indet ? '' : pct(r.progress))),
      r.message && (!r.ended || r.status === 'error') ? h('div', { class: 'run-msg', title: r.message }, r.message) : null,
      showImg && !r.ended ? h('img', { src: r.imageUrl, alt: '', onclick: () => lbImage(r.imageUrl, r.message) }) : null);
  }));
}

function buildGroups() {
  const evs = [...S.events.values()].sort((a, b) => a.id - b.id);
  const groups = [];
  const open = new Map();
  for (const e of evs) {
    if (e.stage === 'notes') { groups.push({ kind: 'note', id: `e${e.id}`, last: e.time, events: [e] }); continue; }
    const key = e.run || `${e.session || ''}|${e.stage}|${e.scene || ''}`;
    let g = open.get(key);
    if (e.status === 'start' || !g) {
      g = { kind: 'run', id: `g${e.id}`, key, stage: e.stage, scene: e.scene, session: e.session, first: e.time, events: [] };
      groups.push(g); open.set(key, g);
    }
    g.events.push(e);
    g.last = e.time; g.status = e.status;
    if (e.message) g.message = e.message;
    if (e.progress != null) g.progress = e.progress;
    if (e.shot != null) g.shot = e.shot;
    for (const k of ['imageUrl', 'videoUrl', 'audioUrl', 'logUrl']) if (e[k]) g[k] = e[k];
    if (e.seconds != null) g.seconds = e.seconds;
    if (e.status === 'done' || e.status === 'error') { open.delete(key); g.ended = e.time; }
  }
  let fg = null;
  for (const f of S.files) {
    if (fg && fg.scene === f.scene && Date.parse(f.time) - Date.parse(fg.last) < 8000) { fg.files.push(f); fg.last = f.time; }
    else { fg = { kind: 'files', id: `f${f.fid}-${S.st?.started}`, scene: f.scene, files: [f], first: f.time, last: f.time }; groups.push(fg); }
  }
  return groups.sort((a, b) => b.last.localeCompare(a.last));
}

const feedCache = new Map();
function renderFeed() {
  const flt = S.feedFilter;
  const groups = buildGroups().filter((g) => flt === 'all' || (flt === 'agent' && g.kind === 'run') || (flt === 'files' && g.kind === 'files') || (flt === 'notes' && g.kind === 'note')).slice(0, 140);
  const feed = $('#feed');
  if (!groups.length) { feed.replaceChildren(h('div', { class: 'muted', style: { fontSize: '13px' } }, 'Лента пуста. События агента и изменения файлов серии появятся здесь сами.')); feedCache.clear(); return; }
  const els = groups.map((g) => {
    const sig = `${g.last}|${g.events?.length || 0}|${g.files?.length || 0}|${S.expanded.has(g.id)}|${g.status || ''}`;
    const c = feedCache.get(g.id);
    if (c && c.sig === sig) return c.el;
    const el = feedItem(g);
    if (!c && S.feedPrimed) el.classList.add('fresh');   // плавно появляется только новая карточка
    feedCache.set(g.id, { sig, el });
    return el;
  });
  if (feedCache.size > 400) { const keep = new Set(groups.map((g) => g.id)); for (const k of feedCache.keys()) if (!keep.has(k)) feedCache.delete(k); }
  // сначала убираем лишнее, потом ставим по местам: двигаются только изменившиеся карточки
  const want = new Set(els);
  for (const ch of [...feed.childNodes]) if (!want.has(ch)) ch.remove();
  let cur = feed.firstChild;
  for (const el of els) {
    if (el === cur) { cur = cur.nextSibling; continue; }
    feed.insertBefore(el, cur);
  }
  while (cur) { const n = cur.nextSibling; cur.remove(); cur = n; }
  S.feedPrimed = true;
}

function openFile(f) {
  if (f.kind === 'image') lbImage(f.url, f.path);
  else if (f.kind === 'video') lbVideo(f.url, f.path);
  else if (f.kind === 'audio') { player.src = f.url; player.play().catch(() => {}); }
  else lbText(f.url, f.path);
}

function feedItem(g) {
  if (g.kind === 'files') {
    const byPath = new Map();
    for (const f of g.files) byPath.set(f.path, f);
    const files = [...byPath.values()];
    const img = [...files].reverse().find((f) => f.kind === 'image' && f.change !== 'remove');
    const vid = files.find((f) => f.kind === 'video' && f.change !== 'remove');
    return h('div', { class: 'fi file' },
      h('div', { class: 'fi-head' }, h('span', { class: 'st-ico file' }, '•'),
        h('span', { class: 'grow' }, `${g.scene ? sceneTitle(g.scene) + ': ' : ''}${files.length} ${plural(files.length, 'файл', 'файла', 'файлов')} ${files.every((f) => f.change === 'add') ? 'появились' : 'изменились'}`),
        h('time', null, clock(g.last))),
      h('div', { class: 'files' }, files.slice(0, 8).map((f) => h('a', { href: f.url || '#', title: f.path, onclick: (e) => { e.preventDefault(); if (f.url) openFile(f); } }, h('span', { class: 'ch' }, CHANGE[f.change] || f.change), f.root === 'voice' ? `ai-voice/${f.rel}` : f.rel)),
        files.length > 8 ? h('span', { class: 'muted' }, `и ещё ${files.length - 8}`) : null),
      img ? h('img', { src: img.url, alt: '', loading: 'lazy', onclick: () => lbImage(img.url, img.path) }) : null,
      vid ? h('div', { class: 'acts' }, h('button', { class: 'btn small', onclick: () => lbVideo(vid.url, vid.path) }, `смотреть ${vid.name}`)) : null);
  }
  if (g.kind === 'note') {
    const e = g.events[0];
    return h('div', { class: 'fi note-ev' },
      h('div', { class: 'fi-head' }, stageChip('notes'), h('span', { class: 'grow' }, e.scene ? sceneTitle(e.scene) : ''), h('time', null, clock(e.time))),
      h('div', { class: 'fi-msg', style: { cursor: 'pointer' }, onclick: () => go('notes') }, e.message),
      e.imageUrl ? h('img', { src: e.imageUrl, alt: '', loading: 'lazy', onclick: () => lbImage(e.imageUrl, e.message) }) : null);
  }
  const ended = !!g.ended, expanded = S.expanded.has(g.id);
  const indet = !ended && !g.progress;
  return h('div', { class: `fi ${g.status === 'error' ? 'error' : ''}` },
    h('div', { class: 'fi-head' }, h('span', { class: `st-ico ${g.status}` }, EV_ICON[g.status] || '?'), stageChip(g.stage),
      g.session && g.session !== NO_SESSION ? sessionChip(g.session) : null,
      h('span', { class: 'grow' }, g.scene ? h('b', null, sceneTitle(g.scene)) : '', g.shot != null ? ` план ${g.shot}` : ''),
      h('time', { title: `начато ${clock(g.first)}` }, clock(g.last))),
    g.message ? h('div', { class: `fi-msg ${expanded ? '' : 'clamp'}`, title: 'подробнее', onclick: () => { if (expanded) S.expanded.delete(g.id); else S.expanded.add(g.id); renderFeed(); } }, g.message) : null,
    !ended ? h('div', { class: 'run-row' }, h('div', { class: `bar ${indet ? 'indet' : ''}` }, h('i', { style: { width: pct(g.progress) } })), h('span', { class: 'pct' }, indet ? '' : pct(g.progress)))
      : h('div', { class: 'muted', style: { fontSize: '11.5px' } }, `${g.status === 'error' ? 'ошибка' : 'готово'}${g.events.length > 1 ? `, длилось ${span(g.first, g.ended)}` : ''}`),
    expanded && g.events.length > 1 ? h('div', { class: 'hist' }, g.events.slice(-12).map((e) => `${clock(e.time)} ${EV_ICON[e.status] || ''} ${e.progress != null ? pct(e.progress) + ' ' : ''}${e.message || ''}`).join('\n')) : null,
    g.imageUrl ? h('img', { src: g.imageUrl, alt: '', loading: 'lazy', onclick: () => lbImage(g.imageUrl, g.message) }) : null,
    (g.videoUrl || g.audioUrl || g.logUrl) ? h('div', { class: 'acts' },
      g.videoUrl ? h('button', { class: 'btn small', onclick: () => lbVideo(g.videoUrl, g.message) }, 'смотреть видео') : null,
      g.audioUrl ? playBtn(g.audioUrl, `ev:${g.id}`, 'слушать') : null,
      g.logUrl ? h('button', { class: 'btn small', onclick: () => lbText(g.logUrl, 'журнал команды') }, 'журнал') : null) : null);
}

// ------------------------------------------------------------------ окно просмотра
$('#lightbox').addEventListener('click', closeLb);
function lbVideo(url, cap) { if (SV) SV.video.pause(); openLb(h('video', { src: url, controls: true, autoplay: true }), cap); }

// ------------------------------------------------------------------ живой поток
function setConn(on) {
  S.conn = on;
  $('#conn').classList.toggle('on', on);
  $('#conn').title = on ? 'связь с сервером студии есть' : 'нет связи с сервером студии, переподключаюсь';
  $('#connText').textContent = on ? 'на связи' : 'нет связи';
}
let renderQueued = false;
function renderLiveSoon() {
  if (renderQueued) return;
  renderQueued = true;
  requestAnimationFrame(() => { renderQueued = false; renderNow(); renderLive(); if (S.tab === 'scenes') renderTimeline(); });
}

function connect() {
  const es = new EventSource('/api/events');
  es.addEventListener('hello', () => {
    setConn(true);
    if (S.everConnected) scheduleRefresh(50);
    S.everConnected = true;
  });
  es.addEventListener('activity', (m) => {
    const { event: ev, running, replay } = JSON.parse(m.data);
    Panels.onEvent('activity', ev);
    const isNew = !S.events.has(ev.id);
    S.events.set(ev.id, ev);
    if (S.events.size > 1500) { const ids = [...S.events.keys()].sort((a, b) => a - b); for (const id of ids.slice(0, 300)) S.events.delete(id); }
    S.running = running;
    renderLiveSoon();
    if (!isNew || replay) return;
    if (ev.stage === 'plan' && ev.source !== 'owner' && ev.source !== 'manager') { try { stageView?.onAgent?.(ev); } catch (e) { console.error(e); } }   // агент ставит план: «Вживую» следит
    if (ev.stage === 'notes') { if (ev.source === 'agent') toast(ev.message, 'info'); return; }
    if (ev.status === 'done') toast(`${stageInfo(ev.stage)[0]}${ev.scene ? ' ' + sceneTitle(ev.scene) : ''}: ${ev.message || 'готово'}`, 'ok');
    if (ev.status === 'error') toast(`${stageInfo(ev.stage)[0]}${ev.scene ? ' ' + sceneTitle(ev.scene) : ''}: ${ev.message || 'ошибка'}`, 'bad');
    if (ev.status === 'done' || ev.status === 'error') scheduleRefresh(800);
  });
  es.addEventListener('file', (m) => {
    const f = JSON.parse(m.data);
    S.files.push(f);
    if (S.files.length > 300) S.files.splice(0, S.files.length - 300);
    renderLiveSoon();
    scheduleRefresh(600);
  });
  es.addEventListener('notes', (m) => {
    const d = JSON.parse(m.data);
    if (d.op === 'reload') S.notes = d.notes;
    else if (d.op === 'delete') S.notes = S.notes.filter((n) => n.id !== d.id);
    else if (d.note) { const i = S.notes.findIndex((n) => n.id === d.note.id); if (i >= 0) S.notes[i] = d.note; else S.notes.push(d.note); }
    rerenderNotes();
  });
  for (const type of ['res', 'gpu', 'sessions', 'production']) es.addEventListener(type, (m) => { try { Panels.onEvent(type, JSON.parse(m.data)); } catch (e) { console.error(e); } });
  es.addEventListener('soft', () => Soft.refresh());   // инженер поменял статус класса в очереди «Софт»
  es.addEventListener('stage', (m) => { try { const d = JSON.parse(m.data); stageView?.onEvent(d); } catch (e) { console.error(e); } });
  es.addEventListener('reload', () => {
    // страницу студии поправили. Окно на виду не перезагружается само (владелец смотрит «Вживую», его не выкидываем):
    // внизу плашка «перезагрузить». Окно не на виду (свёрнуто, другая вкладка) перезагружается тихо, но не посреди записи заметки.
    const busy = () => SV?.compose || stageView?.busy() || Wait.busy() || S.editing != null || (document.activeElement?.tagName === 'TEXTAREA' && document.activeElement.value) || (document.activeElement?.tagName === 'INPUT' && document.activeElement.value);
    const doReload = () => {
      try { if (SV) sessionStorage.setItem('studio-seek', JSON.stringify({ id: SV.id, t: SV.video.currentTime })); } catch { /* */ }
      try { stageView?.remember(); } catch { /* */ }
      try { Wait.remember(); } catch { /* */ }
      location.reload();
    };
    const whenHidden = () => { if (!document.hidden) return; if (busy()) { setTimeout(whenHidden, 3000); return; } doReload(); };
    if (document.hidden) { whenHidden(); return; }
    let bar = $('#update-bar');
    if (!bar) {
      bar = h('div', { id: 'update-bar', class: 'update-bar' },
        h('span', null, 'Студия обновилась: поправили вид. Перезагрузите, когда удобно.'),
        h('button', { class: 'btn small primary', onclick: () => doReload() }, 'Перезагрузить'));
      document.body.append(bar);
      document.addEventListener('visibilitychange', whenHidden);
    }
    bar.dataset.time = clock(new Date().toISOString());
  });
  es.onerror = () => setConn(false);
}

// ------------------------------------------------------------------ клавиши, таймер, запуск
document.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && !$('#lightbox').hidden) { closeLb(); return; }
  const tg = e.target;
  if (tg.tagName === 'INPUT' || tg.tagName === 'TEXTAREA' || tg.tagName === 'SELECT' || tg.isContentEditable) return;
  if (S.tab !== 'scenes' || !SV || !$('#lightbox').hidden || e.ctrlKey || e.altKey || e.metaKey) return;
  const fps = SV.t.kind === 'scene' ? SV.t.data.fps || 30 : 30;
  if (document.activeElement?.tagName === 'BUTTON') document.activeElement.blur();
  if (e.code === 'Space' || e.code === 'KeyK') { e.preventDefault(); togglePlay(); }
  else if (e.code === 'ArrowLeft') { e.preventDefault(); step(e.shiftKey ? -1 : -1 / fps); }
  else if (e.code === 'ArrowRight') { e.preventDefault(); step(e.shiftKey ? 1 : 1 / fps); }
  else if (e.code === 'KeyN') { e.preventDefault(); openComposer(); }
  else if (e.code === 'KeyF') { e.preventDefault(); fullscreen(); }
  else if (e.code === 'Home') { e.preventDefault(); seek(0); }
  else if (e.code === 'End') { e.preventDefault(); seek(dur() - 0.05); }
});
function setLiveHidden(v) {
  $('#layout').classList.toggle('no-live', v);
  $('#liveToggle').classList.toggle('on', !v);
  $('#liveToggle').textContent = v ? 'лента ‹' : 'лента ›';
  try { localStorage.setItem('studio-live-hidden', v ? '1' : '0'); } catch { /* */ }
  window.dispatchEvent(new Event('resize'));
}
$('#liveToggle').addEventListener('click', () => setLiveHidden(!$('#layout').classList.contains('no-live')));
try { setLiveHidden(localStorage.getItem('studio-live-hidden') === '1'); } catch { setLiveHidden(false); }
for (const b of $$('#feedFilter button')) b.addEventListener('click', () => {
  S.feedFilter = b.dataset.f;
  for (const x of $$('#feedFilter button')) x.classList.toggle('on', x === b);
  renderFeed();
});
setInterval(() => {
  for (const el of $$('[data-ago]')) el.textContent = ago(el.dataset.ago);
  for (const el of $$('[data-since]')) el.textContent = span(el.dataset.since, el.dataset.until || null);
}, 1000);
setInterval(() => { if (S.running.some((r) => !r.ended)) { renderNow(); renderRunning(); } }, 15000);

Panels.init({ notes: () => S.notes, go, sceneTitle, lbVideo });
route();
try {
  const keep = JSON.parse(sessionStorage.getItem('studio-seek') || 'null');
  sessionStorage.removeItem('studio-seek');
  if (keep && (!S.target || S.target === keep.id) && S.seekTo == null) { S.target = keep.id; S.seekTo = keep.t; }
} catch { /* */ }
await loadState();
connect();
