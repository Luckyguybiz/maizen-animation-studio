// Живая сцена: любой plan.json вживую, без рендера. Рисует класс World движка (packages/render/src/browser/world.ts,
// тот же, что рисует кадры ролика), состояние каждого мгновения ставит ядро движка на сервере (/api/stage/frames:
// evaluate и слои render-blocky). Камера плана или свободная, подписи героев, реплика под картинкой, шкала с планами,
// репликами и заметками, список планов. Файл плана изменился: вид перезагружается сам, место в сцене сохраняется.
import * as THREE from 'three';
import * as WorldMod from '@sancho/render/browser/world.ts';
const { World } = WorldMod;
const ENGINE_PRESETS = WorldMod.ENGINE_PRESETS || {};
import { $, $$, h, fill, icon, api, toast, fmtT, fmtDur, clock, when, ago, plural, sessionChip, STATUS, STATUS_COLOR, lbImage, lbText } from './util.js';

const CHUNK_SEC = 1;          // кадры приходят пачками по секунде
const AHEAD = 3;              // при воспроизведении держим 3 секунды впереди
const SPEEDS = [0.25, 0.5, 1, 1.5, 2];

export function createStageView(root, ctx) {
  const P = {
    plans: [], rel: null, meta: null, version: null, t: 0, playing: false, speed: 1, fps: 30, last: 0,
    cache: new Map(), inflight: new Map(), drawn: -1, drawBusy: false, drawAgain: false, raf: 0, visible: false,
    world: null, worldLib: null, worldReady: null, worldError: null, canvas: null,
    cam: 'plan', orbit: null, labels: true, sound: true, buffering: false, reloads: 0, lastReload: null, error: null,
    compose: null, gaps: [], engineChanged: false, frameMs: 0, fetchMs: 0,
    follow: true, lastFollow: null, history: [], agents: {}, abOn: true, ab: null, pendingFollow: null, followJump: null, loop: null, jumping: false,
  };
  try { P.follow = localStorage.getItem('stage-follow') !== '0'; P.abOn = localStorage.getItem('stage-ab') !== '0'; } catch { /* */ }
  const audio = new Map();   // url -> Audio
  window.__stage = P;        // для отладки из консоли окна: состояние живой сцены

  // ---------------------------------------------------------------- разметка
  const planSel = h('select', { class: 'stg-plan', title: 'какой план смотреть', onchange: () => ctx.go(`stage/${planSel.value}`) });
  const metaEl = h('span', { class: 'meta' });
  const reloadChip = h('span', { class: 'chip', hidden: true });
  const camSeg = h('div', { class: 'seg', title: 'камера (C)' },
    h('button', { class: 'on', dataset: { cam: 'plan' }, onclick: () => setCam('plan') }, 'камера плана'),
    h('button', { dataset: { cam: 'free' }, onclick: () => setCam('free') }, 'свободная'));
  let liveEngine = 'auto';
  const setLiveEngine = (mode) => {
    liveEngine = mode;
    for (const b of engSeg.querySelectorAll('button')) b.classList.toggle('on', b.dataset.eng === mode);
    if (P.world && ENGINE_PRESETS[mode] && typeof P.world.setTune === 'function') {
      P.world.setTune(ENGINE_PRESETS[mode]);
      P.drawn = -1;
      draw();
      toast(`Живой предпросмотр: движок ${mode === 'v2' ? 'v2 (шейдеры Blender/Ligabka)' : 'v1 (классика Takuto)'}`, 'ok');
    } else if (P.world) {
      toast('Переключение v2 шейдеров доступно на ветке движка work/v2-styles', 'info');
    }
  };
  const engSeg = h('div', { class: 'seg', title: 'живое переключение шейдеров v1 ↔ v2 прямо в сцене' },
    h('button', { dataset: { eng: 'v1' }, onclick: () => setLiveEngine('v1') }, 'v1'),
    h('button', { dataset: { eng: 'v2' }, onclick: () => setLiveEngine('v2') }, 'v2 шейдеры'));
  const labelsChk = h('input', { type: 'checkbox', checked: true, onchange: () => { P.labels = labelsChk.checked; drawOverlay(); } });
  const soundChk = h('input', { type: 'checkbox', checked: true, onchange: () => { P.sound = soundChk.checked; if (!P.sound) stopAudio(); } });
  const followChk = h('input', { type: 'checkbox', checked: P.follow, onchange: () => setFollow(followChk.checked) });
  const followLbl = h('label', { class: `chk stg-follow-chk ${P.follow ? 'on' : ''}`, title: 'агент правит plan.json (или пишет event.mjs --stage plan): вид сам открывает этот план, встаёт на изменённый план и крутит его по кругу' }, followChk, 'следить за агентом');
  const abChk = h('input', { type: 'checkbox', checked: P.abOn, onchange: () => { P.abOn = abChk.checked; try { localStorage.setItem('stage-ab', P.abOn ? '1' : '0'); } catch { /* */ } } });
  const abLbl = h('label', { class: 'chk muted', title: 'при правке плана сначала один раз прежняя версия этого плана (БЫЛО), потом новая по кругу (СТАЛО)' }, abChk, 'было → стало');
  const head = h('div', { class: 'sv-head stg-head' }, planSel, metaEl, h('span', { class: 'grow' }), followLbl, abLbl, reloadChip, engSeg, camSeg,
    h('label', { class: 'chk muted', title: 'имена героев над головами (L)' }, labelsChk, 'имена'),
    h('label', { class: 'chk muted', title: 'дубли голоса, если у реплик они есть' }, soundChk, 'голос'));

  P.canvas = h('canvas', { class: 'stg-canvas' });
  const labelsEl = h('div', { class: 'stg-labels' });
  const capsEl = h('div', { class: 'stg-caps' });
  const statusEl = h('div', { class: 'stg-status', hidden: true });
  const camHint = h('div', { class: 'stg-camhint', hidden: true }, 'свободная камера: тянуть мышью, колесо: ближе, правая кнопка или Shift: сдвиг, двойной щелчок: камера плана');
  const flash = h('div', { class: 'flash' });
  const gapsEl = h('div', { class: 'stg-gaps', hidden: true, title: 'чего нет в библиотеке мира для этого кадра (рисуется заглушкой)' });
  const followEl = h('div', { class: 'stg-follow', hidden: true });
  const followInfo = h('div', { class: 'fl-info' });
  const abEl = h('div', { class: 'stg-ab', hidden: true });
  const workEl = h('div', { class: 'panel stg-work', hidden: true });
  const engineBanner = h('div', { class: 'banner', hidden: true }, h('span', null, 'Код рисования движка изменился.'), h('button', { class: 'btn small', onclick: () => { remember(); location.reload(); } }, 'Обновить вид'));
  const view = h('div', { class: 'stg-view' }, P.canvas, labelsEl, capsEl, statusEl, gapsEl, camHint, followEl, abEl, flash, engineBanner);
  const subEl = h('div', { class: 'stg-sub' });
  const segs = h('div', { class: 'segs' }), played = h('div', { class: 'played' }), speech = h('div', { class: 'speech' }), marks = h('div', { class: 'marks' }), headEl = h('div', { class: 'playhead' }), tip = h('div', { class: 'tip', hidden: true });
  const scrub = h('div', { class: 'scrub' }, segs, played, speech, marks, headEl, tip);
  const playBtn = h('button', { class: 'icon-btn', title: 'пуск и пауза (пробел)', onclick: (e) => { e.currentTarget.blur(); toggle(); } }, icon('play'));
  const timeEl = h('span', { class: 'time' }, '--:-- / --:--');
  const shotEl = h('span', { class: 'shot' });
  const speedSel = h('select', { class: 'speed-sel', title: 'скорость', onchange: () => { P.speed = Number(speedSel.value); } }, SPEEDS.map((s) => h('option', { value: String(s) }, `${String(s).replace('.', ',')}x`)));
  speedSel.value = '1';
  const perfEl = h('span', { class: 'muted stg-perf', title: 'сколько времени уходит на кадр: ядро на сервере и рисование в окне' });
  const noteBtn = h('button', { class: 'btn primary', title: 'пауза, снимок кадра и заметка с этим временем (N)', onclick: (e) => { e.currentTarget.blur(); openComposer(); } }, h('span', { class: 'lbl-long' }, 'Заметка на этом месте'), h('span', { class: 'lbl-short' }, 'Заметка'), h('kbd', null, 'N'));
  const controls = h('div', { class: 'controls' },
    h('button', { class: 'icon-btn', title: 'кадр назад (стрелка влево, с Shift на секунду)', onclick: (e) => { e.currentTarget.blur(); step(-1); } }, icon('back')),
    playBtn,
    h('button', { class: 'icon-btn', title: 'кадр вперёд (стрелка вправо, с Shift на секунду)', onclick: (e) => { e.currentTarget.blur(); step(1); } }, icon('fwd')),
    timeEl, shotEl, h('span', { class: 'grow' }), perfEl, speedSel,
    h('button', { class: 'icon-btn', title: 'во весь экран (F)', onclick: (e) => { e.currentTarget.blur(); fullscreen(); } }, icon('full')),
    noteBtn);
  const composer = h('div', { class: 'composer', hidden: true });
  const player = h('div', { class: 'player stg-player' }, view, subEl, scrub, controls, composer);
  const shotsHead = h('div', { class: 'side-head' });
  const shotsList = h('div', { class: 'stg-shots' });
  const side = h('div', { class: 'side stg-side' }, shotsHead, shotsList);
  const info = h('div', { class: 'info-grid' });
  const errBox = h('div', { class: 'stg-error', hidden: true });
  const grid = h('div', { class: 'sv-grid stg-grid' }, player, side);
  root.replaceChildren(h('div', { class: 'stg' }, head, errBox, grid, workEl, info));

  // ---------------------------------------------------------------- список планов
  async function loadPlans() {
    try {
      const r = await api('GET', '/api/stage/plans');
      P.plans = r.plans;
      if (r.status?.agents) P.agents = r.status.agents;
      for (const x of r.status?.followHistory || []) addHistory(x);
      if (!P.lastFollow) {
        // вкладку открыли впервые: последняя правка плана (сервер) или событие агента --stage plan из ленты, что свежее
        const ev = (ctx.events?.() || []).filter((e) => e.stage === 'plan' && e.scene && e.source !== 'owner' && e.source !== 'manager').sort((a, b) => b.id - a.id)[0];
        const fromEv = ev ? followFromEvent(ev) : null;
        const fromFile = r.status?.follow || null;
        const best = [fromEv, fromFile].filter(Boolean).sort((a, b) => Date.parse(b.time) - Date.parse(a.time))[0];
        if (best) {
          P.lastFollow = best; showFollow();
          if (P.follow && Date.now() - Date.parse(best.time) < 10 * 60 * 1000) {
            if (P.visible && !document.hidden && P.meta && !P.loop) applyFollow(best, { reload: false });
            else P.pendingFollow = best;
          }
        }
      }
      const groups = new Map();
      for (const p of P.plans) { if (p.group === 'stage-prev') continue; if (!groups.has(p.groupTitle)) groups.set(p.groupTitle, []); groups.get(p.groupTitle).push(p); }
      planSel.replaceChildren(...[...groups].map(([g, list]) => h('optgroup', { label: g }, list.map((p) => h('option', { value: p.rel }, `${p.name}${p.title ? ': ' + p.title : ''}${p.broken ? ' (не читается)' : `, ${fmtDur(p.duration)}`}`)))));
      if (P.rel) planSel.value = P.rel;
    } catch (e) { toast(`Список планов: ${e.message}`, 'bad'); }
  }

  // ---------------------------------------------------------------- открыть план
  async function open(rel, seekTo) {
    if (!rel) {
      if (!P.plans.length) await loadPlans();
      let saved = null; try { saved = localStorage.getItem('stage-plan'); } catch { /* */ }
      const fresh = P.follow && P.lastFollow && Date.now() - Date.parse(P.lastFollow.time) < 10 * 60 * 1000 ? P.lastFollow : null;
      if (fresh && P.plans.some((p) => p.rel === fresh.plan)) { P.followJump = fresh; ctx.go(`stage/${fresh.plan}`); return; }
      const pick = P.plans.find((p) => p.rel === saved) || P.plans.find((p) => p.group.startsWith('episode')) || P.plans[0];
      if (!pick) { showError('Планов пока нет: series/scenes/*/plan.json и series/<эпизод>/scenes/*/plan.json пусты.'); return; }
      ctx.go(`stage/${pick.rel}`);
      return;
    }
    if (P.rel === rel && P.meta) { if (seekTo != null) seek(seekTo); return; }
    pause();
    P.loop = null;
    P.rel = rel; P.meta = null; P.version = null; P.cache.clear(); P.inflight.clear(); P.drawn = -1; P.orbit = null;
    try { localStorage.setItem('stage-plan', rel); } catch { /* */ }
    if (!P.plans.some((p) => p.rel === rel)) await loadPlans();
    planSel.value = rel;
    let keep = null;
    try { const k = JSON.parse(sessionStorage.getItem('stage-keep') || 'null'); sessionStorage.removeItem('stage-keep'); if (k?.rel === rel) keep = k; } catch { /* */ }
    setStatus('Читаю план и ставлю сцену ядром движка...');
    const tok = P.openTok = (P.openTok || 0) + 1;   // вид зовёт open много раз, пока план читается: доводит последний вызов
    const ok = await loadMeta();
    if (!ok || tok !== P.openTok) return;
    P.t = seekTo != null ? seekTo : keep ? keep.t : 0;
    if (keep?.cam === 'free' && keep.orbit) { P.orbit = keep.orbit; setCam('free'); }
    const jump = P.followJump?.plan === rel ? P.followJump : P.follow && P.pendingFollow?.plan === rel ? P.pendingFollow : null;
    P.followJump = null;
    if (jump && jump === P.pendingFollow) P.pendingFollow = null;
    renderAll();
    if (jump) { await jumpToShot(jump.shot, { once: !!jump.once }); showFollow(); }
    else { abBadge(); ensureWorld().then(() => { request(frameAt(P.t)); draw(); }); }
  }
  async function loadMeta(reason) {
    const rel = P.rel;
    try {
      const m = await api('GET', `/api/stage/meta?plan=${encodeURIComponent(rel)}`);
      if (P.rel !== rel) return false;
      const changed = P.meta && P.version !== m.version;
      P.meta = m; P.version = m.version; P.fps = m.fps || 30; P.error = null;
      errBox.hidden = true;
      if (changed || reason) { P.cache.clear(); P.inflight.clear(); P.drawn = -1; }
      P.t = Math.min(P.t, Math.max(0, m.duration - 1 / P.fps));
      return true;
    } catch (e) {
      P.error = e.message;
      showError(`План не открылся: ${e.message}${e.body?.errors?.length ? '\n' + e.body.errors.slice(0, 8).join('\n') : ''}`);
      setStatus(null);
      return false;
    }
  }
  function showError(text) { errBox.hidden = false; errBox.textContent = text; }

  // ---------------------------------------------------------------- мир движка (один на библиотеку)
  async function ensureWorld() {
    const lib = P.meta?.lib?.url;
    if (!lib) return null;
    if (P.world && P.worldLib === lib) return P.worldReady;
    if (P.world) { try { P.world.renderer.dispose(); } catch { /* */ } const c = h('canvas', { class: 'stg-canvas' }); P.canvas.replaceWith(c); P.canvas = c; bindCanvas(); }
    P.worldLib = lib; P.worldError = null;
    const W = P.meta.width || 1280, H = P.meta.height || 720;
    P.canvas.width = W; P.canvas.height = H;
    setStatus(`Открываю мир: библиотека ${P.meta.lib.name}...`);
    P.worldReady = (async () => {
      const w = new World(P.canvas, { width: W, height: H, library: lib, preview: true });
      await w.init();
      P.world = w;
      P.backend = w.renderer.backend?.isWebGPUBackend ? 'WebGPU' : 'WebGL2';
      if (liveEngine !== 'auto' && ENGINE_PRESETS[liveEngine] && typeof w.setTune === 'function') w.setTune(ENGINE_PRESETS[liveEngine]);
      else {
        const isV2 = (w.tune?.toneMapping === 'agx') || ((w.tune?.aoBoost ?? 0) > 0.5);
        for (const b of engSeg.querySelectorAll('button')) b.classList.toggle('on', b.dataset.eng === (isV2 ? 'v2' : 'v1'));
      }
      return w;
    })().catch((e) => { P.worldError = e.message; setStatus(`Мир движка не открылся: ${e.message}`, true); console.error(e); return null; });
    return P.worldReady;
  }

  // ---------------------------------------------------------------- кадры с сервера
  const maxFrame = () => Math.max(0, Math.ceil((P.meta?.duration || 0) * P.fps) - 1);
  const frameAt = (t) => Math.max(0, Math.min(maxFrame(), Math.floor(t * P.fps + 1e-6)));
  function request(idx) {
    if (!P.meta) return null;
    const size = Math.round(CHUNK_SEC * P.fps);
    const from = Math.floor(idx / size) * size;
    if (P.cache.has(from) && P.cache.has(Math.min(maxFrame(), from + size - 1))) return null;
    if (P.inflight.has(from)) return P.inflight.get(from);
    const rel = P.rel, version = P.version, t0 = performance.now();
    const pr = fetch(`/api/stage/frames?plan=${encodeURIComponent(rel)}&v=${version}&from=${from}&count=${size}`).then((r) => r.json().then((j) => { if (!r.ok) throw new Error(j.error || `HTTP ${r.status}`); return j; })).then((j) => {
      if (P.rel !== rel) return;
      if (j.stale) { reloadPlan('кадры от прежней версии'); return; }
      if (j.version !== P.version) return;
      j.frames.forEach((f, i) => P.cache.set(j.from + i, f));
      P.fetchMs = Math.round((performance.now() - t0) / Math.max(1, j.count) * 10) / 10;
      P.serverMs = Math.round(j.ms / Math.max(1, j.count) * 10) / 10;
      if (j.warnings?.length) P.meta.warnings = [...new Set([...(P.meta.warnings || []), ...j.warnings])];
      trim();
      if (!P.playing) draw();
    }).catch((e) => { if (P.rel === rel) setStatus(`Кадры не пришли: ${e.message}`, true); }).finally(() => { P.inflight.delete(from); });
    P.inflight.set(from, pr);
    return pr;
  }
  function trim() {
    if (P.cache.size < 1500) return;
    const cur = frameAt(P.t), keepBack = 8 * P.fps, keepFwd = 12 * P.fps;
    for (const k of P.cache.keys()) if (k < cur - keepBack || k > cur + keepFwd) P.cache.delete(k);
  }
  function nearest(idx) {
    if (P.cache.has(idx)) return { s: P.cache.get(idx), exact: true };
    for (let d = 1; d < P.fps; d++) { if (P.cache.has(idx - d)) return { s: P.cache.get(idx - d), exact: false }; }
    return null;
  }

  // ---------------------------------------------------------------- рисование
  function lookAt(eye, target) {
    const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]], norm = (v) => { const l = Math.hypot(...v) || 1; return v.map((x) => x / l); };
    const f = norm(sub(target, eye)), r = norm([-f[2], 0, f[0]]), u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
    return [eye[0], eye[1], eye[2], r[0], u[0], -f[0], r[1], u[1], -f[1], r[2], u[2], -f[2]];
  }
  function orbitEye(o) { return [o.target[0] + o.dist * Math.cos(o.pitch) * Math.sin(o.yaw), o.target[1] + o.dist * Math.sin(o.pitch), o.target[2] + o.dist * Math.cos(o.pitch) * Math.cos(o.yaw)]; }
  function orbitFrom(cam) {
    const cf = cam.cf, eye = [cf[0], cf[1], cf[2]];
    const fwd = [-cf[5], -cf[8], -cf[11]];
    const target = cam.target || [eye[0] + fwd[0] * 15, eye[1] + fwd[1] * 15, eye[2] + fwd[2] * 15];
    const d = [eye[0] - target[0], eye[1] - target[1], eye[2] - target[2]], dist = Math.max(3, Math.hypot(...d));
    return { target: [...target], dist, yaw: Math.atan2(d[0], d[2]), pitch: Math.asin(Math.max(-0.99, Math.min(0.99, d[1] / dist))), fov: cam.fovY || 50 };
  }
  async function draw() {
    if (!P.visible || !P.meta) return;
    if (P.drawBusy) { P.drawAgain = true; return; }
    const w = P.world;
    const idx = frameAt(P.t);
    const got = nearest(idx);
    if (!got) { request(idx); if (!w) return; setStatus(P.playing ? 'буферизация...' : 'ставлю кадр...'); return; }
    if (!w) return;
    P.drawBusy = true;
    const t0 = performance.now();
    try {
      let s = got.s;
      if (P.cam === 'free') {
        P.orbit ||= orbitFrom(s.camera);
        const o = P.orbit;
        s = { ...s, camera: { ...s.camera, cf: lookAt(orbitEye(o), o.target), fovY: o.fov, target: o.target } };
      }
      await w.setState(s);
      w.present();
      if (P.compose === 'snap') { P.snap = P.canvas.toDataURL('image/jpeg', 0.9); P.compose = null; }
      P.drawn = idx; P.drawnState = s;
      P.gaps = w.frameGaps || [];
      if (statusEl.dataset.kind !== 'error') setStatus(null);
      drawOverlay();
    } catch (e) {
      console.error(e);
      setStatus(`Кадр не нарисован: ${e.message}`, true);
    } finally {
      P.frameMs = Math.round(performance.now() - t0);
      P.drawBusy = false;
      if (P.drawAgain) { P.drawAgain = false; requestAnimationFrame(() => draw()); }
    }
  }
  function drawOverlay() {
    const s = P.drawnState, w = P.world;
    // подписи героев: точка над головой в кадре камеры движка
    if (!P.labels || !s || !w) labelsEl.replaceChildren();
    else {
      const out = [];
      for (const a of s.actors) {
        const hd = a.parts?.Head;
        if (!a.visible || !hd) continue;
        const v = new THREE.Vector3(hd[0], hd[1] + 1.5 * (a.scale || 1), hd[2]).project(w.camera);
        if (v.z > 1 || v.z < -1 || v.x < -1.05 || v.x > 1.05 || v.y < -1.05 || v.y > 1.1) continue;
        const cast = P.meta.cast[a.id] || {};
        const speaking = P.meta.lines.some((l) => l.who === a.id && P.t >= l.t && P.t < l.t + l.dur);
        out.push(h('div', { class: `stg-label ${speaking ? 'speaking' : ''}`, style: { left: `${((v.x + 1) / 2) * 100}%`, top: `${((1 - v.y) / 2) * 100}%`, borderColor: cast.color || '#9aa4b5' } },
          h('b', { style: { color: cast.color || '#fff' } }, a.id), cast.role && cast.role.toLowerCase() !== a.id.toLowerCase() ? h('span', null, cast.role) : null));
      }
      labelsEl.replaceChildren(...out);
    }
    gapsEl.hidden = !P.gaps.length;
    gapsEl.textContent = P.gaps.length ? `в кадре не хватает: ${P.gaps.slice(0, 4).join(', ')}${P.gaps.length > 4 ? ` и ещё ${P.gaps.length - 4}` : ''}` : '';
    const t = P.t;
    capsEl.replaceChildren(...(P.meta?.captions || []).filter((c) => t >= c.t0 && t < c.t1).map((c) => h('div', { class: `stg-cap ${c.at === 'top' ? 'top' : ''}`, style: { color: c.color || '#fff' } }, c.text)));
  }

  // ---------------------------------------------------------------- время
  function setStatus(text, isError = false) {
    statusEl.hidden = !text;
    statusEl.textContent = text || '';
    statusEl.dataset.kind = isError ? 'error' : '';
    statusEl.classList.toggle('err', !!isError);
  }
  function loop(now) {
    if (!P.playing) return;
    // время идёт по часам: медленное рисование пропускает кадры, а не замедляет сцену (окно в фоне: до 0,5 с за шаг)
    const dt = Math.min(0.5, Math.max(0, (now - P.last) / 1000));
    P.last = now;
    const idx = frameAt(P.t);
    for (let k = 0; k <= AHEAD; k++) request(Math.min(maxFrame(), idx + Math.round(k * CHUNK_SEC * P.fps)));
    const next = frameAt(P.t + dt * P.speed);
    if (P.loop) {
      if (Date.now() > P.loop.until) { P.loop = null; pause(); showFollow(); return; }
      if (P.t + dt * P.speed >= P.loop.to - 1 / P.fps) request(frameAt(P.loop.from));
    }
    if (P.cache.has(next)) {
      P.buffering = false;
      P.t += dt * P.speed;
      if (P.loop?.once && P.t >= P.loop.to - 1 / P.fps) { finishOld(); return; }
      if (P.loop && P.t >= P.loop.to - 1 / P.fps) { P.t = P.loop.from; stopAudio(); }
      else if (P.t >= P.meta.duration - 1 / P.fps) { P.t = P.meta.duration - 1 / P.fps; pause(); }
    } else P.buffering = true;
    if (frameAt(P.t) !== P.drawn || P.cam === 'free') draw();
    tick();
    syncAudio();
    P.raf = requestAnimationFrame(loop);
  }
  function play() {
    if (!P.meta || !P.world) return;
    if (P.t >= P.meta.duration - 2 / P.fps) P.t = 0;
    P.playing = true; P.last = performance.now();
    playBtn.replaceChildren(icon('pause'));
    cancelAnimationFrame(P.raf);
    P.raf = requestAnimationFrame(loop);
  }
  function pause() {
    P.playing = false;
    cancelAnimationFrame(P.raf);
    playBtn.replaceChildren(icon('play'));
    stopAudio();
    tick();
  }
  function toggle() { if (P.playing) pause(); else play(); }
  function seek(t) {
    if (!P.meta) return;
    if (!P.jumping && P.loop) { P.loop = null; showFollow(); }   // владелец сам перемотал: повтор плана снят
    P.t = Math.max(0, Math.min(t, P.meta.duration - 1 / P.fps));
    stopAudio();
    request(frameAt(P.t));
    draw(); tick();
  }
  function step(dir) { pause(); seek(P.t + dir * (window.event?.shiftKey ? 1 : 1 / P.fps)); }
  function fullscreen() { if (document.fullscreenElement) document.exitFullscreen(); else view.requestFullscreen?.(); }

  const shotIdxAt = (t) => { const sh = P.meta?.shots || []; let i = 0; while (i + 1 < sh.length && t >= sh[i + 1].start - 1e-6) i++; return i; };
  let lastShot = -1;
  function tick() {
    const m = P.meta; if (!m) return;
    const d = m.duration || 1, t = P.t, p = Math.min(100, (t / d) * 100);
    headEl.style.left = `${p}%`; played.style.width = `${p}%`;
    timeEl.textContent = `${fmtT(t)} / ${fmtT(d)}`;
    const si = shotIdxAt(t);
    abBadge();
    shotEl.textContent = `план ${si + 1} из ${m.shots.length}${P.loop ? `, повтор плана ${P.loop.n}` : ''}${P.buffering ? ', буферизация' : ''}`;
    perfEl.textContent = P.frameMs ? `кадр ${P.frameMs} мс${P.serverMs != null ? `, ядро ${P.serverMs} мс` : ''}${P.backend ? `, ${P.backend}` : ''}` : '';
    if (si !== lastShot) {
      lastShot = si;
      for (const el of shotsList.children) el.classList.toggle('now', Number(el.dataset.i) === si);
      const cur = shotsList.children[si];
      if (cur && !shotsList.matches(':hover')) {
        const top = cur.offsetTop, bottom = top + cur.offsetHeight;   // список с position: relative: отсчёт от него
        if (top < shotsList.scrollTop) shotsList.scrollTop = top - 4;
        else if (bottom > shotsList.scrollTop + shotsList.clientHeight) shotsList.scrollTop = bottom - shotsList.clientHeight + 4;
      }
    }
    // реплика под картинкой
    const now = m.lines.filter((l) => t >= l.t && t < l.t + l.dur);
    if (now.length) fill(subEl, now.map((l) => h('div', { class: 'stg-line' }, h('b', { style: { color: l.color } }, `${l.who}:`), ' ', l.text, l.take ? null : h('span', { class: 'muted' }, ' (без дубля)'))));
    else {
      const next = m.lines.find((l) => l.t > t);
      fill(subEl, h('div', { class: 'stg-line dim' }, next ? `дальше через ${fmtDur(next.t - t)}: ${next.who}: ${next.text}` : 'реплик дальше нет'));
    }
    for (const el of $$('.ln', info)) el.classList.toggle('now', t >= Number(el.dataset.t0) && t < Number(el.dataset.t1));
    if (!P.playing) drawOverlay();
  }

  // ---------------------------------------------------------------- голос: дубли реплик в такт
  function syncAudio() {
    if (!P.sound || !P.playing || P.speed !== 1) { stopAudio(); return; }
    const t = P.t;
    for (const l of P.meta.lines) {
      if (!l.voiceUrl) continue;
      const on = t >= l.t && t < l.t + l.dur;
      let a = audio.get(l.voiceUrl);
      if (on) {
        if (!a) { a = new Audio(l.voiceUrl); a.preload = 'auto'; audio.set(l.voiceUrl, a); }
        if (a.paused) { try { a.currentTime = Math.max(0, t - l.t); } catch { /* */ } a.play().catch(() => {}); }
      } else if (a && !a.paused) a.pause();
    }
  }
  function stopAudio() { for (const a of audio.values()) if (!a.paused) a.pause(); }

  // ---------------------------------------------------------------- шкала, планы, реплики, сведения
  function renderAll() {
    const m = P.meta;
    if (!m) return;
    const p = P.plans.find((x) => x.rel === P.rel);
    fill(metaEl, `${m.id || ''}${m.title ? ': ' + m.title : ''}, ${fmtDur(m.duration)}, ${m.shots.length} ${plural(m.shots.length, 'план', 'плана', 'планов')}, ${m.lines.length} ${plural(m.lines.length, 'реплика', 'реплики', 'реплик')}, ${m.width}x${m.height} ${m.fps} к/с`);
    showFollow();
    drawTrack();
    fill(shotsHead, h('h3', { style: { margin: 0 } }, `Планы (${m.shots.length})`), h('span', { class: 'muted' }, 'щелчок: к началу плана'));
    shotsList.replaceChildren(...m.shots.map((s, i) => h('div', { class: 'stg-shot', dataset: { i: String(i) }, onclick: () => { pause(); seek(s.start + 0.001); } },
      h('div', { class: 'stg-shot-h' }, h('b', null, `${s.n}`), h('span', { class: 'mono muted' }, fmtT(s.start)), h('span', { class: 'muted' }, fmtDur(s.dur)), h('span', { class: 'grow' }), s.cam.move ? h('span', { class: 'tag' }, s.cam.move) : null, s.light ? h('span', { class: 'tag', title: 'свет плана' }, s.light.replace('blocky-', '')) : null),
      h('div', { class: 'stg-shot-b' }, s.actors.length ? s.actors.join(', ') : h('span', { class: 'dim' }, 'без героев'), s.cam.on ? h('span', { class: 'muted' }, `, камера на ${s.cam.on}`) : null, s.fx.length ? h('span', { class: 'muted' }, `, эффекты: ${s.fx.join(' ')}`) : null))));
    lastShot = -1;
    renderInfo(p);
    tick();
  }
  function drawTrack() {
    const m = P.meta; if (!m) return;
    const d = m.duration || 1, at = (x) => `${Math.max(0, Math.min(100, (x / d) * 100))}%`, wid = (x) => `${Math.max(0, (x / d) * 100)}%`;
    segs.replaceChildren(...m.shots.map((s) => h('div', { class: 'seg-shot', style: { left: at(s.start), width: wid(s.dur) }, title: `план ${s.n}: ${fmtT(s.start)}, ${fmtDur(s.dur)}${s.actors.length ? ', ' + s.actors.join(' ') : ''}` }, (s.dur / d) * 100 > 2.2 ? h('span', null, s.n) : null)));
    speech.replaceChildren(...m.lines.map((l) => h('i', { style: { left: at(l.t), width: wid(l.dur), background: l.color || '#8a93a4' }, title: `${l.who}: ${l.text}` })));
    const notes = notesHere();
    marks.replaceChildren(...notes.filter((n) => n.time != null).map((n) => h('div', { class: 'mark', dataset: { id: String(n.id) }, style: { left: at(n.time), background: STATUS_COLOR[n.status] }, title: `#${n.id} ${STATUS[n.status]}: ${n.text}`, onclick: (e) => { e.stopPropagation(); pause(); seek(n.time); } })));
  }
  // на «было» заметка всё равно к настоящей сцене
  const noteScene = () => { const pl = P.meta?.plan; if (pl?.group !== 'stage-prev') return pl?.noteScene; const of = pl.name.replace(/__/g, '/'); return P.plans.find((x) => x.rel === of)?.noteScene || of; };
  const notesHere = () => ctx.notes().filter((n) => n.scene && n.scene === noteScene());
  function renderInfo(p) {
    const m = P.meta;
    const lines = h('div', { class: 'lines' }, m.lines.map((l) => h('div', { class: 'ln', dataset: { t0: String(l.t), t1: String(l.t + l.dur) }, onclick: () => { pause(); seek(l.t + 0.001); } },
      h('span', { class: 't' }, fmtT(l.t)), h('span', { class: 'who', style: { color: l.color } }, l.who), h('span', null, l.text, l.take ? null : h('span', { class: 'dim' }, ' (без дубля)')))));
    const notes = notesHere().sort((a, b) => (a.time ?? 1e9) - (b.time ?? 1e9));
    const warn = [...(m.warnings || [])];
    fill(info,
      h('div', { class: 'panel' }, h('h3', null, `Реплики (${m.lines.length})`), m.lines.length ? lines : h('div', { class: 'muted' }, 'в плане реплик нет')),
      h('div', { class: 'panel' }, h('h3', null, `Заметки сцены (${notes.length})`),
        notes.length ? h('div', { class: 'stg-notes' }, notes.map((n) => h('div', { class: `stg-note s-${n.status}`, onclick: () => { if (n.time != null) { pause(); seek(n.time); } } },
          n.imageUrl ? h('img', { src: n.imageUrl, alt: '', loading: 'lazy', onclick: (e) => { e.stopPropagation(); lbImage(n.imageUrl, `#${n.id}: ${n.text}`); } }) : null,
          h('div', null, h('div', { class: 'note-head' }, h('b', null, `#${n.id}`), n.time != null ? h('span', { class: 'mono muted' }, fmtT(n.time)) : null, h('span', { class: 'chip', style: { borderColor: STATUS_COLOR[n.status] } }, STATUS[n.status])), h('div', { class: 'note-text' }, n.text)))))
          : h('div', { class: 'muted' }, 'Заметок к этой сцене нет. Пауза в нужном месте и «Заметка на этом месте».')),
      h('div', { class: 'panel' }, h('h3', null, 'План и мир'),
        h('dl', { class: 'kv' },
          h('dt', null, 'файл'), h('dd', { class: 'mono' }, m.plan.file),
          h('dt', null, 'группа'), h('dd', null, m.plan.groupTitle),
          h('dt', null, 'библиотека'), h('dd', { class: 'mono' }, m.lib.name),
          h('dt', null, 'версия'), h('dd', { class: 'mono' }, `${m.version}${P.lastReload ? `, перечитан ${clock(P.lastReload)}` : ''}${P.reloads ? `, перезагрузок ${P.reloads}` : ''}`),
          h('dt', null, 'свет'), h('dd', null, `${m.lighting === 'game' ? 'как в игре' : 'кино'}${m.life ? ', жизнь в паузах' : ''}${m.steps ? ', шаги' : ''}`),
          h('dt', null, 'рисует'), h('dd', null, P.backend ? `World движка, ${P.backend}` : P.worldError ? `ошибка: ${P.worldError}` : 'World движка')),
        h('div', { class: 'muted', style: { fontSize: '12px', marginTop: '6px' } }, 'Позы, лица, место, предметы, рот по репликам и частицы ставит ядро движка, как для рендера. Надписи игры поверх кадра и звук плана здесь не рисуются.'),
        warn.length ? h('ul', { class: 'misses' }, warn.slice(0, 12).map((x) => h('li', null, x))) : null,
        h('div', { class: 'links' }, m.plan.url ? h('button', { class: 'btn small', onclick: () => lbText(m.plan.url, m.plan.file) }, 'plan.json') : null)),
      m.steps?.length ? h('div', { class: 'panel' }, h('h3', null, `Шаги сценария (${m.steps.length})`), h('div', { class: 'lines' }, m.steps.map((s) => h('div', { class: 'ln', onclick: () => { pause(); seek(s.t + 0.001); } }, h('span', { class: 't' }, fmtT(s.t)), h('span', { class: 'mono' }, s.id), h('span', null, ''))))) : null);
  }

  // ---------------------------------------------------------------- свободная камера
  function setCam(mode) {
    P.cam = mode;
    for (const b of camSeg.children) b.classList.toggle('on', b.dataset.cam === mode);
    camHint.hidden = mode !== 'free';
    view.classList.toggle('free', mode === 'free');
    if (mode === 'plan') P.orbit = null;
    else if (!P.orbit && P.drawnState) P.orbit = orbitFrom(P.drawnState.camera);
    draw();
  }
  function bindCanvas() {
    let drag = null;
    P.canvas.addEventListener('pointerdown', (e) => {
      if (P.cam !== 'free') { if (e.button === 0) toggle(); return; }
      P.orbit ||= P.drawnState ? orbitFrom(P.drawnState.camera) : null;
      if (!P.orbit) return;
      drag = { x: e.clientX, y: e.clientY, pan: e.button === 2 || e.shiftKey, o: { ...P.orbit, target: [...P.orbit.target] } };
      P.canvas.setPointerCapture(e.pointerId);
    });
    P.canvas.addEventListener('pointermove', (e) => {
      if (!drag) return;
      const dx = e.clientX - drag.x, dy = e.clientY - drag.y, o = P.orbit;
      if (drag.pan) {
        const k = drag.o.dist * 0.0018, eye = orbitEye(drag.o), cf = lookAt(eye, drag.o.target);
        const right = [cf[3], cf[6], cf[9]], up = [cf[4], cf[7], cf[10]];
        o.target = drag.o.target.map((v, i) => v - right[i] * dx * k + up[i] * dy * k);
      } else {
        o.yaw = drag.o.yaw - dx * 0.008;
        o.pitch = Math.max(-0.25, Math.min(1.5, drag.o.pitch + dy * 0.006));
      }
      draw();
    });
    P.canvas.addEventListener('pointerup', () => { drag = null; });
    P.canvas.addEventListener('contextmenu', (e) => { if (P.cam === 'free') e.preventDefault(); });
    P.canvas.addEventListener('wheel', (e) => { if (P.cam !== 'free' || !P.orbit) return; e.preventDefault(); P.orbit.dist = Math.max(2, Math.min(600, P.orbit.dist * (e.deltaY > 0 ? 1.12 : 0.89))); draw(); }, { passive: false });
    P.canvas.addEventListener('dblclick', () => { if (P.cam === 'free') setCam('plan'); else setCam('free'); });
  }
  bindCanvas();

  // ---------------------------------------------------------------- шкала: мышь
  const xTime = (e) => { const r = scrub.getBoundingClientRect(); return Math.max(0, Math.min(1, (e.clientX - r.left) / r.width)) * (P.meta?.duration || 0); };
  let dragging = false;
  scrub.addEventListener('pointerdown', (e) => { if (e.target.closest('.mark')) return; dragging = true; scrub.setPointerCapture(e.pointerId); pause(); seek(xTime(e)); });
  scrub.addEventListener('pointermove', (e) => {
    if (!P.meta) return;
    if (dragging) seek(xTime(e));
    const t = xTime(e), r = scrub.getBoundingClientRect(), si = shotIdxAt(t);
    const l = P.meta.lines.find((x) => t >= x.t && t < x.t + x.dur);
    tip.hidden = false;
    tip.style.left = `${Math.max(60, Math.min(r.width - 60, e.clientX - r.left))}px`;
    tip.textContent = `${fmtT(t)}, план ${si + 1}${l ? `, ${l.who}: ${l.text.slice(0, 40)}` : ''}`;
  });
  scrub.addEventListener('pointerup', () => { dragging = false; });
  scrub.addEventListener('pointerleave', () => { tip.hidden = true; });

  // ---------------------------------------------------------------- заметка с места
  async function openComposer() {
    if (!P.meta) return;
    pause();
    while (P.drawBusy) await new Promise((r) => setTimeout(r, 16));
    P.compose = 'snap'; P.snap = null;
    P.drawn = -1;
    await draw();
    const image = P.snap;
    flash.classList.add('go');
    requestAnimationFrame(() => requestAnimationFrame(() => flash.classList.remove('go')));
    const t = P.t, si = shotIdxAt(t);
    const where = `${P.meta.plan.name}${P.meta.title ? ' (' + P.meta.title + ')' : ''}, ${fmtT(t)}, план ${si + 1}`;
    P.composeData = { t, shot: si + 1, image, where };
    const ta = h('textarea', {
      placeholder: 'Что здесь не так? Например: рука проходит сквозь тело, герой смотрит мимо, камера режет голову.',
      onkeydown: (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); save(ta); } if (e.key === 'Escape') { e.preventDefault(); closeComposer(); } },
    });
    fill(composer,
      image ? h('img', { src: image, alt: 'кадр' }) : h('div', { class: 'empty' }, 'кадр не снят'),
      h('div', null, h('div', { class: 'where' }, `Новая заметка: ${where}`), ta,
        h('div', { class: 'row' },
          h('button', { class: 'btn primary', onclick: () => save(ta) }, 'Сохранить', h('kbd', null, 'Ctrl+Enter')),
          h('button', { class: 'btn', onclick: closeComposer }, 'Отмена'),
          h('span', { class: 'muted' }, `кадр вида${P.cam === 'free' ? ' (свободная камера)' : ''}, время и план сохранятся вместе с текстом`))));
    composer.hidden = false;
    ta.focus();
  }
  function closeComposer() { composer.hidden = true; composer.replaceChildren(); P.composeData = null; P.compose = null; }
  async function save(ta) {
    const c = P.composeData; if (!c) return;
    const text = ta.value.trim();
    if (!text) { ta.focus(); toast('Напишите, что не так', 'bad'); return; }
    const body = { text: P.cam === 'free' ? `${text} [кадр со свободной камеры]` : text, author: 'owner', scene: noteScene(), time: Math.round(c.t * 1000) / 1000, shot: c.shot, image: c.image || undefined };
    try {
      const r = await api('POST', '/api/notes', body);
      ctx.upsertNote(r.note);
      closeComposer();
      toast(`Заметка #${r.note.id} сохранена: ${c.where}`, 'ok');
    } catch (e) { toast(`Заметка не сохранена: ${e.message}`, 'bad'); }
  }

  // ---------------------------------------------------------------- перезагрузка плана
  async function reloadPlan(why, d) {
    const keepT = P.t, was = P.playing;
    pause();
    const ok = await loadMeta('reload');
    if (!ok) return;
    P.t = Math.min(keepT, P.meta.duration - 1 / P.fps);
    P.reloads++; P.lastReload = new Date().toISOString();
    loadPlans();
    const lag = d?.changedAt ? (Date.now() - Date.parse(d.changedAt)) / 1000 : null;
    reloadChip.hidden = false;
    reloadChip.className = 'chip ok';
    const byEngine = /движ/.test(why || '');
    reloadChip.textContent = byEngine ? `ядро движка обновлено ${clock(P.lastReload)}` : `план обновлён ${clock(P.lastReload)}${lag != null && lag < 30 ? `, через ${String(lag.toFixed(1)).replace('.', ',')} с после записи` : ''}`;
    reloadChip.title = why || '';
    view.classList.add('reloaded'); setTimeout(() => view.classList.remove('reloaded'), 900);
    renderAll();
    await ensureWorld();
    request(frameAt(P.t));
    await draw();
    if (was) play();
  }
  // ---------------------------------------------------------------- следить за агентом
  const FOLLOW_LOOP_MS = 3 * 60 * 1000;   // повтор плана крутится 3 мин после последней правки, потом пауза (видеокарта общая)
  function setFollow(on) {
    P.follow = on; followChk.checked = on; followLbl.classList.toggle('on', on);
    try { localStorage.setItem('stage-follow', on ? '1' : '0'); } catch { /* */ }
    if (on && P.lastFollow && Date.now() - Date.parse(P.lastFollow.time) < 10 * 60 * 1000) applyFollow(P.lastFollow, { reload: P.lastFollow.plan === P.rel });
    if (!on && P.loop) { P.loop = null; tick(); }
    showFollow();
  }
  function addHistory(d) {
    if (!d?.plan || !d.time) return;
    if (P.history.some((x) => x.time === d.time && x.plan === d.plan)) return;
    P.history.push(d);
    P.history.sort((a, b) => Date.parse(b.time) - Date.parse(a.time));
    P.history.length = Math.min(P.history.length, 30);
  }
  const shortPlan = (rel) => { const p = P.plans.find((x) => x.rel === rel); return p ? p.noteScene : rel; };
  const planTitle = (rel) => { const p = P.plans.find((x) => x.rel === rel); return p ? `${p.noteScene}${p.title ? ' (' + p.title + ')' : ''}` : rel; };
  const VIA = { plan: 'агент сам сказал: event.mjs --stage plan', scene: 'по событию этой сессии по этой сцене за 20 мин', recent: 'вероятно: эта сессия работала над этой сценой за последние 6 ч', group: 'вероятно: эта сессия работала над этой серией за последние 6 ч' };
  const agentOfD = (d) => d.agent || (d.session ? P.agents[d.session] : null);
  const detailsOf = (d, shot = d.shot) => (d.details || []).find((x) => x.shot === shot)?.items || [];
  const isHere = (d) => d.plan === P.rel || (d.prev && d.prev === P.rel);
  function showFollow() {
    const d = P.lastFollow;
    followEl.hidden = !d && !P.meta;
    followInfo.hidden = !d;
    renderWork();
    if (!d) return;
    const here = isHere(d);
    const age = (Date.now() - Date.parse(d.time)) / 1000;
    followEl.classList.toggle('old', age > 120);
    followEl.classList.toggle('quiet', age > 600);
    if (age > 600) {
      // давно никто не правит: тихая строка, а не «правит ... 50 мин назад» поверх чужой сцены
      fill(followInfo, h('div', { class: 'fl-quiet' }, h('span', { class: 'dot' }), h('span', null, 'Сейчас агенты планы не правят. Последняя правка: '),
        d.session ? sessionChip(d.session) : h('span', { class: 'muted' }, 'агент не назвался'), h('span', { class: 'muted' }, ` ${shortPlan(d.plan)}${d.shot ? ', план ' + d.shot : ''}, ${ago(d.time)}`)));
      return;
    }
    const more = d.changedCount > 1 ? `, изменено планов: ${d.changedCount}` : '';
    const what = d.viaEvent ? 'ставит' : d.fresh ? 'создал' : 'правит';
    const shotTxt = d.shot ? `план ${d.shot}${more}` : 'весь план';
    const extra = !d.viaEvent && !d.fresh ? [d.shotsAfter !== d.shotsBefore ? `планов было ${d.shotsBefore}, стало ${d.shotsAfter}` : null, d.other && !d.changedCount ? 'общие поля плана' : null].filter(Boolean).join(', ') : '';
    const ag = agentOfD(d), items = detailsOf(d);
    fill(followInfo,
      h('div', { class: 'fl-agent' }, h('span', { class: `dot ${age < 60 ? 'live' : ''}` }),
        d.session ? h('span', { class: 'fl-who' }, sessionChip(d.session, { full: true })) : h('span', { class: 'fl-who unknown', title: 'агент не отметился в студии по этой сцене: пусть пишет event.mjs --session ... --stage plan --scene ...' }, 'агент не назвался'),
        d.session && !d.sessionSure ? h('span', { class: 'tag', title: VIA[d.sessionVia] || '' }, 'вероятно') : null),
      ag && (ag.tool || ag.model) ? h('div', { class: 'fl-model', title: d.session ? VIA[d.sessionVia] || '' : '' }, [ag.tool, ag.model].filter(Boolean).join(' · ')) : null,
      h('div', { class: 'fl-head' }, h('span', null, `${what} ${planTitle(d.plan)}`)),
      h('div', { class: 'fl-sub' }, h('b', null, shotTxt), extra ? h('span', { class: 'muted' }, `, ${extra}`) : null,
        h('span', { class: 'muted', title: d.time }, ` · ${clock(d.time)}, ${ago(d.time)}`),
        here && P.loop ? h('span', { class: 'tag' }, P.loop.once ? 'было' : 'по кругу') : null),
      items.length ? h('ul', { class: 'fl-what' }, items.map((x) => h('li', null, x))) : null,
      d.message ? h('div', { class: 'fl-msg' }, d.message) : null,
      h('div', { class: 'fl-row' },
        d.prev && d.shot ? h('button', { class: 'btn small', title: 'прежняя версия этого плана один раз, потом новая по кругу', onclick: (e) => { e.stopPropagation(); applyFollow(d, { reload: d.plan === P.rel, ab: true }); } }, 'было → стало') : null,
        !P.follow || !here ? h('button', { class: 'btn small', onclick: (e) => { e.stopPropagation(); applyFollow(d, { reload: here, ab: false }); } }, here ? `к плану ${d.shot || 1}` : 'открыть') : null,
        !P.follow ? h('span', { class: 'muted' }, 'слежка выключена') : null));
  }
  setInterval(() => { if (P.visible && !document.hidden && P.lastFollow) showFollow(); }, 5000);

  // лента «Ход работы»: все правки и события агентов по шагам, щелчок: то место
  let workKey = '';
  function renderWork() {
    const list = P.history.slice(0, 15);
    const key = list.map((x) => x.time + x.plan).join('|') + `|${Math.floor(Date.now() / 30000)}|${P.rel}`;
    if (key === workKey) return;
    workKey = key;
    workEl.hidden = !list.length;
    if (!list.length) return;
    fill(workEl, h('div', { class: 'side-head' }, h('h3', { style: { margin: 0 } }, 'Ход работы агентов'), h('span', { class: 'muted' }, 'каждая запись плана и каждое «ставлю ...» по шагам; щелчок: показать это место')),
      h('div', { class: 'stg-work-list' }, list.map((x) => {
        const ag = agentOfD(x), items = detailsOf(x);
        return h('div', { class: `stg-step ${isHere(x) ? 'here' : ''}`, onclick: () => applyFollow(x, { reload: x.plan === P.rel, ab: false }) },
          h('div', { class: 'st-h' }, h('span', { class: 'mono muted' }, clock(x.time)), x.session ? sessionChip(x.session) : h('span', { class: 'muted' }, 'агент не назвался'),
            ag?.model ? h('span', { class: 'muted' }, ag.model) : null,
            h('b', null, `${x.viaEvent ? 'ставит' : x.fresh ? 'создал' : 'правит'} ${shortPlan(x.plan)}${x.shot ? ', план ' + x.shot : ''}`),
            x.changedCount > 1 ? h('span', { class: 'muted' }, `(изменено планов: ${x.changedCount})`) : null,
            x.prev && x.shot ? h('button', { class: 'btn small', onclick: (e) => { e.stopPropagation(); applyFollow(x, { reload: x.plan === P.rel, ab: true }); } }, 'было → стало') : null),
          items.length ? h('div', { class: 'st-what' }, items.join('; ')) : null,
          x.message ? h('div', { class: 'st-msg' }, x.message) : null);
      })));
  }

  // «было → стало»: прежняя версия плана один проход (метка БЫЛО), потом новая по кругу (метка СТАЛО)
  function abBadge() {
    const old = P.meta?.plan?.group === 'stage-prev';
    const fresh = !old && P.ab?.phase === 'new' && P.ab.d.plan === P.rel && Date.now() < P.ab.until;
    abEl.hidden = !old && !fresh;
    abEl.className = `stg-ab ${old ? 'was' : 'now'}`;
    abEl.textContent = old ? 'БЫЛО' : 'СТАЛО';
  }
  function finishOld() {
    const d = P.ab?.d;
    P.loop = null; pause();
    if (!d) return;
    P.ab = { d, phase: 'new', until: Date.now() + 6000 };
    P.followJump = d;
    ctx.go(`stage/${d.plan}`);
  }
  async function jumpToShot(n, { once = false } = {}) {
    if (!P.meta?.shots?.length) return;
    const i = Math.max(0, Math.min(P.meta.shots.length - 1, (Number(n) || 1) - 1));
    const sh = P.meta.shots[i];
    P.loop = { from: sh.start, to: sh.start + sh.dur, n: sh.n ?? i + 1, until: Date.now() + FOLLOW_LOOP_MS, once };
    P.jumping = true; pause(); seek(sh.start + 0.001); P.jumping = false;
    abBadge();
    const w = await ensureWorld();
    if (w && P.visible && !document.hidden) play();
  }
  async function applyFollow(d, { reload = true, ab = P.abOn } = {}) {
    P.pendingFollow = null;
    if (ab && d.prev && d.shot && !d.fresh && !d.viaEvent) {
      P.ab = { d, phase: 'old' };
      const old = { ...d, plan: d.prev, once: true };
      if (P.rel === d.prev) { const ok = await loadMeta(); if (!ok) return; renderAll(); await jumpToShot(d.shot, { once: true }); showFollow(); return; }
      P.followJump = old; ctx.go(`stage/${d.prev}`); return;
    }
    if (d.plan !== P.rel) { P.followJump = d; ctx.go(`stage/${d.plan}`); return; }
    if (reload) {
      const old = P.version;
      const ok = await loadMeta();
      if (!ok) return;
      if (P.version !== old) { P.cache.clear(); P.inflight.clear(); P.drawn = -1; P.reloads++; P.lastReload = new Date().toISOString(); view.classList.add('reloaded'); setTimeout(() => view.classList.remove('reloaded'), 900); loadPlans(); }
      renderAll();
    }
    await jumpToShot(d.shot || (shotIdxAt(P.t) + 1));
    showFollow();
  }
  function onFollow(d) {
    addHistory(d);
    P.lastFollow = d;
    showFollow();
    if (!P.follow || P.composeData) return;            // слежка выключена или владелец пишет заметку: не дёргаем
    if (!P.visible || document.hidden) { P.pendingFollow = d; return; }   // вкладку не видно: ни мира, ни кадров
    applyFollow(d, { reload: !d.viaEvent });
  }
  /** событие агента event.mjs --stage plan --scene X --shot N: план открывается без правки файла */
  function planOfScene(sc) {
    sc = String(sc || '');
    if (!sc) return null;
    return P.plans.find((p) => p.noteScene === sc || p.rel === sc) || (P.plans.filter((p) => p.name === sc).length === 1 ? P.plans.find((p) => p.name === sc) : null);
  }
  function followFromEvent(ev) {
    const p = planOfScene(ev.scene);
    if (!p) return null;
    const shot = ev.shot != null && Number.isFinite(Number(ev.shot)) ? Number(ev.shot) : null;
    const ag = ev.session ? P.agents[ev.session] : null;
    return { follow: true, viaEvent: true, plan: p.rel, shot, changed: shot ? [shot] : [], changedCount: shot ? 1 : 0, session: ev.session || null, sessionVia: 'plan', sessionSure: !!ev.session, agent: ag || null, message: ev.message || null, time: ev.time || new Date().toISOString() };
  }
  async function onAgent(ev) {
    if (!ev.scene) return;
    if (!planOfScene(ev.scene)) await loadPlans();
    const d = followFromEvent(ev);
    if (d) onFollow(d);
  }

  // ---------------------------------------------------------------- комментарий агенту прямо во время показа
  // Строка в плашке: Enter сохраняет заметку на этом месте (кадр, время, план) с пометкой, какой сессии она.
  // Агент читает её через notes.mjs list --open, как любую заметку владельца. Вид не останавливается надолго.
  const quickInput = h('input', {
    type: 'text', class: 'fl-input', placeholder: 'Комментарий агенту прямо сейчас: что не так в этом месте (Enter)',
    onkeydown: (e) => { e.stopPropagation(); if (e.key === 'Enter') { e.preventDefault(); sendQuick(); } if (e.key === 'Escape') { quickInput.value = ''; quickInput.blur(); } },
  });
  const quickBtn = h('button', { class: 'btn small primary', onclick: (e) => { e.stopPropagation(); sendQuick(); } }, 'Отправить');
  const quickRow = h('div', { class: 'fl-quick' }, quickInput, quickBtn);
  followEl.append(followInfo, quickRow);
  async function sendQuick() {
    const text = quickInput.value.trim();
    if (!text) { quickInput.focus(); return; }
    if (!P.meta) return;
    const was = P.playing, loop = P.loop;
    P.jumping = true; pause(); P.jumping = false;
    P.loop = loop;
    while (P.drawBusy) await new Promise((r) => setTimeout(r, 16));
    P.compose = 'snap'; P.snap = null; P.drawn = -1;
    await draw();
    const image = P.snap; P.compose = null;
    flash.classList.add('go'); requestAnimationFrame(() => requestAnimationFrame(() => flash.classList.remove('go')));
    const t = P.t, si = shotIdxAt(t), d = P.lastFollow;
    const to = d?.plan === P.rel && d.session ? ` [вживую, для «${d.session}», план ${si + 1}]` : ` [вживую, план ${si + 1}]`;
    quickBtn.disabled = true;
    try {
      const r = await api('POST', '/api/notes', { text: `${text}${P.cam === 'free' ? ' [кадр со свободной камеры]' : ''}${to}`, author: 'owner', scene: noteScene(), time: Math.round(t * 1000) / 1000, shot: si + 1, image: image || undefined });
      ctx.upsertNote(r.note);
      quickInput.value = '';
      toast(`Комментарий #${r.note.id} отправлен${d?.session && d.plan === P.rel ? ` сессии «${d.session}»` : ''}: ${fmtT(t)}, план ${si + 1}`, 'ok');
    } catch (e) { toast(`Комментарий не сохранён: ${e.message}`, 'bad'); }
    finally { quickBtn.disabled = false; }
    if (was) play();
  }

  function onEvent(d) {
    if (d.follow) { onFollow(d); return; }
    if (d.engine) { if (P.meta) reloadPlan('код ядра движка изменился'); return; }
    if (d.engineBrowser) { engineBanner.hidden = false; return; }
    if (!P.rel || d.plan !== P.rel) return;
    if (d.error) { reloadChip.hidden = false; reloadChip.className = 'chip bad'; reloadChip.textContent = 'план не читается'; reloadChip.title = d.error; showError(`Новая версия плана не открылась (показана прежняя): ${d.error}`); return; }
    if (d.version && d.version !== P.version) reloadPlan('файл плана изменился', d);
    else if (d.version && d.recovered) { loadPlans(); errBox.hidden = true; reloadChip.hidden = false; reloadChip.className = 'chip ok'; reloadChip.textContent = `план снова читается, ${clock(d.time)}`; }
  }

  // ---------------------------------------------------------------- клавиши
  document.addEventListener('keydown', (e) => {
    if (!P.visible || !P.meta) return;
    const tg = e.target;
    if (tg.tagName === 'INPUT' || tg.tagName === 'TEXTAREA' || tg.tagName === 'SELECT' || tg.isContentEditable) return;
    if (!$('#lightbox').hidden || e.ctrlKey || e.altKey || e.metaKey) return;
    if (document.activeElement?.tagName === 'BUTTON') document.activeElement.blur();
    if (e.code === 'Space' || e.code === 'KeyK') { e.preventDefault(); toggle(); }
    else if (e.code === 'ArrowLeft') { e.preventDefault(); pause(); seek(P.t - (e.shiftKey ? 1 : 1 / P.fps)); }
    else if (e.code === 'ArrowRight') { e.preventDefault(); pause(); seek(P.t + (e.shiftKey ? 1 : 1 / P.fps)); }
    else if (e.code === 'KeyN') { e.preventDefault(); openComposer(); }
    else if (e.code === 'KeyF') { e.preventDefault(); fullscreen(); }
    else if (e.code === 'KeyC') { e.preventDefault(); setCam(P.cam === 'free' ? 'plan' : 'free'); }
    else if (e.code === 'KeyL') { e.preventDefault(); labelsChk.checked = !labelsChk.checked; P.labels = labelsChk.checked; drawOverlay(); }
    else if (e.code === 'Home') { e.preventDefault(); seek(0); }
    else if (e.code === 'End') { e.preventDefault(); seek(P.meta.duration); }
    else if (e.code === 'PageDown' || e.code === 'PageUp') { e.preventDefault(); const si = shotIdxAt(P.t) + (e.code === 'PageDown' ? 1 : -1); const s = P.meta.shots[Math.max(0, Math.min(P.meta.shots.length - 1, si))]; pause(); seek(s.start + 0.001); }
  });
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });

  // ---------------------------------------------------------------- видеопамять: мир движка отпускается, когда на него не смотрят
  // (видеокарта на 8 ГБ одна на все сессии: рендер и озвучка важнее открытой вкладки)
  let idleTimer = null;
  function disposeWorld() {
    if (!P.world) return;
    pause();
    try { P.world.renderer.dispose(); } catch { /* */ }
    P.world = null; P.worldLib = null; P.worldReady = null; P.drawn = -1;
    const c = h('canvas', { class: 'stg-canvas' }); P.canvas.replaceWith(c); P.canvas = c; bindCanvas();
    setStatus('Мир движка выгружен, чтобы не держать видеопамять. Откроется снова сам.');
  }
  function scheduleIdle() { clearTimeout(idleTimer); idleTimer = setTimeout(disposeWorld, 90 * 1000); }
  function cancelIdle() { clearTimeout(idleTimer); idleTimer = null; }
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) { scheduleIdle(); return; }
    if (!P.visible) return;
    cancelIdle();
    if (P.follow && P.pendingFollow) { applyFollow(P.pendingFollow, { reload: !P.pendingFollow.viaEvent }); return; }
    if (!P.world && P.meta) ensureWorld().then(() => draw());
  });

  function remember() {
    if (!P.rel) return;
    try { sessionStorage.setItem('stage-keep', JSON.stringify({ rel: P.rel, t: P.t, cam: P.cam, orbit: P.orbit })); } catch { /* */ }
  }

  loadPlans();
  return {
    show(rel, t) {
      P.visible = true; cancelIdle();
      const pend = P.follow && !document.hidden ? P.pendingFollow : null;
      if (pend) {
        P.pendingFollow = null;
        if (pend.plan === P.rel && P.meta && (!rel || rel === P.rel)) { applyFollow(pend, { reload: !pend.viaEvent }); return; }
        P.followJump = pend;
        if (pend.plan !== rel) { ctx.go(`stage/${pend.plan}`); return; }
      }
      open(rel, t).then(async () => { if (!P.world && P.meta) await ensureWorld(); draw(); });
    },
    hide() { P.visible = false; pause(); scheduleIdle(); },
    onEvent,
    onAgent,
    notesChanged() { if (P.meta) { drawTrack(); renderInfo(); } },
    busy: () => !!P.composeData,
    remember,
  };
}
