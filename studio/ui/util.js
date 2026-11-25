// Общее для страниц студии: построение элементов, подписи этапов и сессий, время и числа, запросы, окно просмотра.
export const $ = (s, r = document) => r.querySelector(s);
export const $$ = (s, r = document) => [...r.querySelectorAll(s)];

export function h(tag, props, ...kids) {
  const el = document.createElement(tag);
  if (props) for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k === 'class') el.className = v;
    else if (k === 'style') { if (typeof v === 'string') el.style.cssText = v; else Object.assign(el.style, v); }
    else if (k.startsWith('on') && typeof v === 'function') el.addEventListener(k.slice(2), v);
    else if (k === 'dataset') Object.assign(el.dataset, v);
    else if (typeof v === 'boolean' || k === 'value') el[k] = v;
    else el.setAttribute(k, String(v));
  }
  for (const kid of kids.flat(Infinity)) if (kid != null && kid !== false && kid !== '') el.append(kid instanceof Node ? kid : String(kid));
  return el;
}
/** как replaceChildren, но раскрывает массивы и пропускает null и false */
export function fill(el, ...kids) {
  el.replaceChildren(...kids.flat(Infinity).filter((k) => k != null && k !== false && k !== '').map((k) => (k instanceof Node ? k : document.createTextNode(String(k)))));
  return el;
}
export const SVGNS = 'http://www.w3.org/2000/svg';
export function svg(tag, attrs = {}, ...kids) {
  const el = document.createElementNS(SVGNS, tag);
  for (const [k, v] of Object.entries(attrs)) if (v != null) el.setAttribute(k, String(v));
  for (const k of kids.flat()) if (k) el.append(k);
  return el;
}
const ICONS = {
  play: 'M4 2.5v11l9.5-5.5z',
  pause: 'M3.5 2.5h3.2v11H3.5zM9.3 2.5h3.2v11H9.3z',
  back: 'M12.5 2.5v11L6 8zM3.5 2.5h2v11h-2z',
  fwd: 'M3.5 2.5v11L10 8zM10.5 2.5h2v11h-2z',
  vol: 'M2 6h3l4-3.2v10.4L5 10H2zM11 4.6h1.6v6.8H11z',
  mute: 'M2 6h3l4-3.2v10.4L5 10H2zM10.6 5.6l1.1-1.1 1.6 1.6 1.6-1.6 1.1 1.1-1.6 1.6 1.6 1.6-1.1 1.1-1.6-1.6-1.6 1.6-1.1-1.1 1.6-1.6z',
  full: 'M2 2h5v2H4v3H2zM9 2h5v5h-2V4H9zM2 9h2v3h3v2H2zM12 9h2v5H9v-2h3z',
  cam: 'M2 4.5h8v7H2zM10.5 7l3.5-2v6l-3.5-2z',
  orbit: 'M8 2a6 6 0 1 0 6 6h-2a4 4 0 1 1-4-4V2zM10 1l3 2.5L10 6z',
  reload: 'M8 2.5a5.5 5.5 0 1 0 5.4 6.5h-2.1A3.5 3.5 0 1 1 8 4.5c1 0 1.9.4 2.5 1.1L8.5 7.5H14V2l-2 2A5.5 5.5 0 0 0 8 2.5z',
  side: 'M2 3h12v10H2zM10 4.5v7h2.5v-7z',
};
export function icon(name) {
  const s = document.createElementNS(SVGNS, 'svg');
  s.setAttribute('viewBox', '0 0 16 16');
  const p = document.createElementNS(SVGNS, 'path');
  p.setAttribute('d', ICONS[name]);
  s.append(p);
  return s;
}

// ------------------------------------------------------------------ подписи
export const STAGES = {
  plan: ['план', '#7cb8ff'], generate: ['план', '#7cb8ff'], script: ['сценарий', '#7cb8ff'], check: ['проверка', '#f2b54b'], fix: ['правка', '#f2b54b'],
  stills: ['кадры', '#b48cff'], render: ['рендер', '#5fca6b'], final: ['чистовой', '#5fca6b'], voice: ['голос', '#ff8fc8'], voices: ['голоса', '#ff8fc8'], tts: ['голос', '#ff8fc8'],
  audio: ['звук', '#ff8fc8'], mix: ['звук', '#ff8fc8'], lipsync: ['губы', '#ff8fc8'], join: ['сборка', '#4fd1c5'], episode: ['сборка', '#4fd1c5'], master: ['мастер', '#4fd1c5'],
  sheet: ['лист кадров', '#b48cff'], skins: ['скины', '#e0a96d'], models: ['модели', '#e0a96d'], faces: ['лица', '#e0a96d'],
  notes: ['заметки', '#f2b54b'], studio: ['студия', '#9aa4b5'], test: ['тест', '#9aa4b5'], setup: ['подготовка', '#9aa4b5'],
  gpu: ['очередь GPU', '#e8c46a'], deadline: ['срок', '#ff6b6b'], soft: ['софт', '#c9a0ff'], ai: ['ИИ', '#9fd3ff'], publish: ['публикация', '#ff9f7a'], thumbs: ['обложки', '#ff9f7a'], llm: ['LLM', '#9fd3ff'], download: ['загрузка', '#9aa4b5'],
};
export const stageInfo = (s) => STAGES[String(s || '').toLowerCase()] || [String(s || '?'), '#9aa4b5'];
export const stageChip = (s) => { const [label, color] = stageInfo(s); return h('span', { class: 'stage', style: { background: color } }, label); };
export const STATUS = { open: 'открыто', in_progress: 'в работе', fixed: 'исправлено', verified: 'проверено' };
export const STATUS_ORDER = ['open', 'in_progress', 'fixed', 'verified'];
export const STATUS_COLOR = { open: '#f0605d', in_progress: '#5ea8ff', fixed: '#5fca6b', verified: '#7d8796' };
export const EV_ICON = { start: '▶', progress: '…', done: '✓', error: '✕' };

/** сессии Claude: короткое имя и цвет полосы */
export const NO_SESSION = 'без имени';
const SESSION_LOOK = {
  'Minecraft Maizen видео генератор': ['производство', '#5fca6b'],
  'Анимация параллельно с сессией': ['параллельная', '#b48cff'],
  'Поиск LLM моделей для анимации': ['поиск LLM', '#4fd1c5'],
  'Инженер студии': ['инженер', '#c9a0ff'],
};
export function sessionLook(name) {
  if (!name || name === NO_SESSION) return ['без имени', '#7d8796'];
  if (SESSION_LOOK[name]) return SESSION_LOOK[name];
  let hsh = 0; for (const ch of name) hsh = (hsh * 31 + ch.charCodeAt(0)) >>> 0;
  return [name.length > 22 ? name.slice(0, 21) + '…' : name, ['#e0a96d', '#7cb8ff', '#ff8fc8', '#e8c46a'][hsh % 4]];
}
export function sessionChip(name, { full = false } = {}) {
  const [short, color] = sessionLook(name);
  return h('span', { class: 'sess', title: `сессия: ${name || NO_SESSION}` }, h('i', { style: { background: color } }), full ? (name || NO_SESSION) : short);
}

// ------------------------------------------------------------------ время и числа
export const pad = (n) => String(n).padStart(2, '0');
export function fmtT(sec) {
  if (sec == null || !Number.isFinite(sec)) return '--:--';
  const m = Math.floor(sec / 60), s = sec - m * 60;
  return `${pad(m)}:${s.toFixed(1).padStart(4, '0')}`;
}
export function fmtDur(sec) {
  if (sec == null || !Number.isFinite(sec)) return '';
  if (sec < 60) return `${String(Math.round(sec * 10) / 10).replace('.', ',')} с`;
  return `${Math.floor(sec / 60)} мин ${Math.round(sec % 60)} с`;
}
export function clock(iso) { const d = new Date(iso); return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`; }
export function when(iso) {
  if (!iso) return '';
  const d = new Date(iso), hm = `${pad(d.getHours())}:${pad(d.getMinutes())}`;
  return d.toDateString() === new Date().toDateString() ? `сегодня ${hm}` : `${pad(d.getDate())}.${pad(d.getMonth() + 1)} ${hm}`;
}
export function ago(iso) {
  const s = (Date.now() - Date.parse(iso)) / 1000;
  if (s < 5) return 'только что';
  if (s < 60) return `${Math.floor(s)} с назад`;
  if (s < 3600) return `${Math.floor(s / 60)} мин назад`;
  if (s < 6 * 3600) return `${Math.floor(s / 3600)} ч назад`;
  return when(iso);
}
export function span(fromIso, toIso) {
  const s = Math.max(0, ((toIso ? Date.parse(toIso) : Date.now()) - Date.parse(fromIso)) / 1000);
  return s < 60 ? `${Math.floor(s)} с` : s < 3600 ? `${Math.floor(s / 60)}:${pad(Math.floor(s % 60))}` : `${Math.floor(s / 3600)} ч ${Math.floor((s % 3600) / 60)} мин`;
}
export function plural(n, one, few, many) {
  const a = Math.abs(n) % 100, b = a % 10;
  if (a > 10 && a < 20) return many;
  if (b > 1 && b < 5) return few;
  return b === 1 ? one : many;
}
export const pct = (p) => `${Math.round((p || 0) * 100)}%`;
const comma = (s) => String(s).replace('.', ',');
/** байты по-русски: 812 МБ, 6,1 ГБ */
export function fmtBytes(b, digits = 1) {
  if (b == null || !Number.isFinite(b)) return '?';
  const u = ['Б', 'КБ', 'МБ', 'ГБ', 'ТБ'];
  let i = 0, v = b;
  while (v >= 1024 && i < u.length - 1) { v /= 1024; i++; }
  return `${comma(v >= 100 || i === 0 ? Math.round(v) : v.toFixed(digits))} ${u[i]}`;
}
export function fmtRate(bps) { return bps == null ? '?' : `${fmtBytes(bps)}/с`; }
export const fmtNum = (x, d = 1) => (x == null || !Number.isFinite(Number(x)) ? '?' : comma(Number(x).toFixed(d)));

// ------------------------------------------------------------------ запросы
export async function api(method, url, body) {
  const r = await fetch(url, { method, headers: body ? { 'content-type': 'application/json' } : {}, body: body ? JSON.stringify(body) : undefined });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) { const e = new Error(j.error || `HTTP ${r.status}`); e.status = r.status; e.body = j; throw e; }
  return j;
}

// ------------------------------------------------------------------ окно просмотра и уведомления
export function openLb(content, cap) {
  const lb = $('#lightbox');
  lb.replaceChildren(h('div', { class: 'lb-inner', onclick: (e) => e.stopPropagation() }, content,
    cap ? h('div', { class: 'lb-cap' }, h('span', null, cap)) : null,
    h('button', { class: 'lb-close', title: 'закрыть (Esc)', onclick: closeLb }, '✕')));
  lb.hidden = false;
}
export function closeLb() { const lb = $('#lightbox'); for (const m of $$('video,audio', lb)) m.pause(); lb.hidden = true; lb.replaceChildren(); }
export const lbImage = (url, cap) => openLb(h('img', { src: url, alt: '' }), cap);
export async function lbText(url, cap) {
  try { const r = await fetch(url); openLb(h('pre', null, await r.text()), cap); }
  catch (e) { toast(e.message, 'bad'); }
}
export function toast(msg, kind = 'info') {
  const el = h('div', { class: `toast ${kind}` }, msg);
  $('#toasts').append(el);
  setTimeout(() => el.classList.add('out'), 4500);
  setTimeout(() => el.remove(), 5000);
}

// ------------------------------------------------------------------ искрографик: одна мерка за 10 минут, перекрестие с подсказкой
/**
 * points: [{t, v}], opts: { max, min, color, fmt, height, label }. Возвращает svg с наведением: вертикальная линия
 * прилипает к ближайшей точке, подсказка показывает значение и время.
 */
export function sparkline(points, opts = {}) {
  const W = 240, H = opts.height || 44, pad2 = 2;
  const series = opts.series || [{ points, color: opts.color || 'var(--viz-1)', name: opts.label || '' }];
  const all = series.flatMap((s) => s.points.filter((p) => p.v != null));
  const tMax = opts.tMax || Date.now(), tMin = tMax - (opts.span || 600000);
  const vMax = opts.max ?? Math.max(1e-9, ...all.map((p) => p.v)) * 1.08;
  const vMin = opts.min ?? 0;
  const x = (t) => pad2 + ((t - tMin) / (tMax - tMin)) * (W - 2 * pad2);
  const y = (v) => H - pad2 - ((v - vMin) / ((vMax - vMin) || 1)) * (H - 2 * pad2);
  const root = svg('svg', { viewBox: `0 0 ${W} ${H}`, preserveAspectRatio: 'none', class: 'spark', role: 'img', 'aria-label': opts.label || 'график за 10 минут' });
  root.append(svg('line', { x1: 0, x2: W, y1: H - pad2, y2: H - pad2, class: 'spark-base' }));
  for (const s of series) {
    const pts = s.points.filter((p) => p.v != null && p.t >= tMin);
    if (pts.length < 2) continue;
    const d = pts.map((p, i) => `${i ? 'L' : 'M'}${x(p.t).toFixed(1)},${y(p.v).toFixed(1)}`).join('');
    if (series.length === 1) root.append(svg('path', { d: `${d}L${x(pts.at(-1).t).toFixed(1)},${H - pad2}L${x(pts[0].t).toFixed(1)},${H - pad2}Z`, class: 'spark-area', style: `fill:${s.color}` }));
    root.append(svg('path', { d, class: 'spark-line', style: `stroke:${s.color}` }));
  }
  const hair = svg('line', { y1: 0, y2: H, class: 'spark-hair', visibility: 'hidden' });
  root.append(hair);
  const wrap = h('div', { class: 'spark-wrap' }, root);
  const tip = h('div', { class: 'spark-tip', hidden: true });
  wrap.append(tip);
  const fmt = opts.fmt || ((v) => fmtNum(v));
  wrap.addEventListener('pointermove', (e) => {
    const r = root.getBoundingClientRect();
    const t = tMin + ((e.clientX - r.left) / r.width) * (tMax - tMin);
    let best = null;
    for (const p of series[0].points) if (p.v != null && (!best || Math.abs(p.t - t) < Math.abs(best.t - t))) best = p;
    if (!best) return;
    const px = x(best.t);
    hair.setAttribute('x1', px); hair.setAttribute('x2', px); hair.setAttribute('visibility', 'visible');
    const rows = series.map((s) => { const q = s.points.find((p) => p.t === best.t); return h('div', null, h('b', null, q?.v != null ? fmt(q.v) : '?'), series.length > 1 ? h('span', null, ` ${s.name}`) : null); });
    fill(tip, rows, h('div', { class: 'muted' }, clock(new Date(best.t).toISOString())));
    tip.hidden = false;
    tip.style.left = `${Math.max(0, Math.min(r.width - 110, (px / W) * r.width - 55))}px`;
  });
  wrap.addEventListener('pointerleave', () => { hair.setAttribute('visibility', 'hidden'); tip.hidden = true; });
  return wrap;
}
