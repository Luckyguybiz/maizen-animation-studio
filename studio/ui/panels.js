// Вкладки «Машина», «Сессии», «Эпизод», «Публикация» и строка ресурсов в шапке. Данные: /api/resources, /api/sessions,
// /api/gpu, /api/models, /api/production, /api/publish; живые обновления по SSE (res, gpu, sessions, production).
import {
  $, h, fill, stageChip, sessionChip, sessionLook, NO_SESSION, EV_ICON, fmtT, fmtDur, clock, when, ago, span, plural, pct,
  fmtBytes, fmtRate, fmtNum, api, toast, lbImage, lbText, sparkline, svg,
} from './util.js';

const R = { res: null, hist: [], gpu: null, lanes: null, prod: null, pub: null, pipe: null, tempo: null, budget: null, models: null, tab: null, ep: null, ytMode: 'desktop', ytTheme: 'dark', loading: {} };
let CTX = { notes: () => [], go: () => {}, sceneTitle: (x) => x, lbVideo: () => {} };
const GB = 1024 ** 3;
const OURS = new Set(['machine', 'sessions', 'episode', 'publish']);

export function init(ctx) {
  CTX = { ...CTX, ...ctx };
  api('GET', '/api/resources').then((r) => { R.hist = r.history || []; if (r.latest) onRes(r.latest, false); }).catch(() => {});
  api('GET', '/api/gpu').then((g) => { R.gpu = g; renderGpuMini(); }).catch(() => {});
  api('GET', '/api/sessions').then((l) => { R.lanes = l; renderBadges(); }).catch(() => {});
  api('GET', '/api/production').then((p) => { R.prod = p; renderBadges(); }).catch(() => {});
  api('GET', '/api/publish').then((p) => { R.pub = p; renderBadges(); }).catch(() => {});
  setInterval(() => { for (const el of document.querySelectorAll('[data-since2]')) el.textContent = span(el.dataset.since2); }, 1000);
}

export function show(tab) {
  R.tab = tab;
  if (!OURS.has(tab)) return;
  if (tab === 'machine') { renderMachine(); refresh('models', '/api/models', renderMachine); refresh('downloads', '/api/downloads', renderMachine); R.dlAt = Date.now(); }
  if (tab === 'sessions') { renderSessions(); refresh('lanes', '/api/sessions', renderSessions); refresh('gpu', '/api/gpu', renderSessions); }
  if (tab === 'episode') { renderEpisode(); refresh('prod', `/api/production${R.ep ? '?ep=' + R.ep : ''}`, renderEpisode); refresh('pipe', '/api/pipeline', renderEpisode); refresh('tempo', '/api/tempo', renderEpisode); refresh('budget', '/api/budget', renderEpisode); }
  if (tab === 'publish') { renderPublish(); refresh('pub', `/api/publish${R.ep ? '?ep=' + R.ep : ''}`, renderPublish); }
}
function refresh(key, url, then) {
  if (R.loading[key]) return;
  R.loading[key] = true;
  api('GET', url).then((d) => { R[key] = d; renderBadges(); then(); }).catch((e) => { R[`${key}Error`] = e.message; then(); }).finally(() => { R.loading[key] = false; });
}

let prodTimer = null;
export function onEvent(type, d) {
  if (type === 'res') onRes(d, true);
  else if (type === 'gpu') { R.gpu = d; renderGpuMini(); if (R.tab === 'sessions') renderQueue(); }
  else if (type === 'sessions') { R.lanes = d; renderBadges(); if (R.tab === 'sessions') renderSessions(); }
  else if (type === 'production' || (type === 'activity' && d && d.scene && (/^s\d+$/i.test(d.scene) || /^episode\d+/i.test(d.scene)))) {
    // не чаще раза в 1,5 с, пока вкладка эпизода или публикации открыта, иначе раз в 20 с (для значков вкладок)
    if (prodTimer) return;
    const open = R.tab === 'episode' || R.tab === 'publish';
    prodTimer = setTimeout(() => {
      prodTimer = null;
      refresh('prod', `/api/production${R.ep ? '?ep=' + R.ep : ''}`, () => { if (R.tab === 'episode') renderEpisode(); });
      if (open) refresh('pipe', '/api/pipeline', () => { if (R.tab === 'episode') renderEpisode(); });
      refresh('pub', `/api/publish${R.ep ? '?ep=' + R.ep : ''}`, () => { if (R.tab === 'publish') renderPublish(); });
    }, open ? 1500 : 20000);
  }
}
export function notesChanged() { if (R.tab === 'episode') renderEpisode(); }

function onRes(s, live) {
  R.res = s;
  if (live) {
    R.hist.push({ t: Date.parse(s.t), cpu: s.cpu, ram: s.ram?.used, gpu: s.gpu?.util ?? null, vram: s.gpu?.used ?? null, temp: s.gpu?.temp ?? null, power: s.gpu?.power ?? null, rx: s.net?.rx ?? null, tx: s.net?.tx ?? null });
    const cut = Date.now() - 600000;
    while (R.hist.length && R.hist[0].t < cut) R.hist.shift();
  }
  renderResMini();
  renderBadges();
  if (R.tab === 'machine') {
    renderMachine();
    if (Date.now() - (R.dlAt || 0) > 10000) { R.dlAt = Date.now(); refresh('downloads', '/api/downloads', renderMachine); }
  }
}

// ------------------------------------------------------------------ шапка: ресурсы и очередь одной строкой
function renderResMini() {
  const s = R.res, el = $('#resmini');
  if (!el || !s) return;
  const c = s.disks?.find((d) => d.drive === 'C:');
  const cLow = c && !c.missing && c.free < 5 * GB;
  const vramHi = s.gpu?.used && s.gpu.total && s.gpu.used / s.gpu.total > 0.92;
  el.classList.toggle('warn', !!s.warnings?.length);
  fill(el,
    s.gpu ? h('span', { class: vramHi ? 'hot' : '' }, h('b', null, 'GPU'), ` ${Math.round(s.gpu.util ?? 0)}% `, h('span', { class: 'muted' }, `${fmtNum(s.gpu.used / GB)}/${fmtNum(s.gpu.total / GB, 0)} ГБ`)) : h('span', { class: 'muted' }, 'GPU ?'),
    h('span', null, h('b', null, 'ЦП'), ` ${s.cpu != null ? Math.round(s.cpu) : '?'}%`),
    h('span', null, h('b', null, 'ОЗУ'), ` ${fmtNum(s.ram.used / GB, 0)}/${fmtNum(s.ram.total / GB, 0)}`),
    c && !c.missing ? h('span', { class: cLow ? 'hot' : '', title: cLow ? 'на диске C: меньше 5 ГБ' : '' }, h('b', null, 'C:'), ` ${fmtNum(c.free / GB)} ГБ`) : null);
  el.title = s.warnings?.length ? s.warnings.map((w) => w.text).join('\n') : 'ресурсы машины: открыть вкладку «Машина»';
}
function renderGpuMini() {
  const g = R.gpu, el = $('#gpuqMini');
  if (!el) return;
  if (!g || (!g.running.length && !g.waiting.length)) { el.hidden = true; return; }
  el.hidden = false;
  fill(el, h('a', { href: '#sessions', title: 'очередь видеокарты: вкладка «Сессии»' },
    h('span', { class: 'gq-dot' }), `GPU: идёт ${g.running.length}${g.waiting.length ? `, ждут ${g.waiting.length}` : ''}`));
}
// ---- сроки задач (studio/bin/deadline.mjs): сколько осталось, просрочка красным, продления
const fmtLeft = (min) => { const m = Math.round(Math.abs(min)); return m >= 60 ? `${Math.floor(m / 60)} ч ${m % 60} мин` : `${m} мин`; };
function deadlineText(d) {
  if (d.state === 'done') return `закрыт ${clock(d.doneAt)}`;
  return d.left >= 0 ? `осталось ${fmtLeft(d.left)}` : `просрочен на ${fmtLeft(d.left)}`;
}
function liveDeadline(d) {
  // остаток считается здесь же по часам окна: полоса идёт и без новых событий
  if (!d || d.done) return d;
  const now = Date.now(), start = Date.parse(d.started), end = Date.parse(d.deadline), left = (end - now) / 60000;
  const state = left < 0 ? 'over' : left < Math.max(5, 0.15 * (end - start) / 60000) ? 'soon' : 'ok';
  return { ...d, left, share: Math.max(0, Math.min(1, (now - start) / Math.max(1, end - start))), state };
}
function deadlineBlock(d0) {
  const d = liveDeadline(d0);
  if (!d) return h('div', { class: 'dl dl-none' }, h('span', { class: 'chip' }, 'без срока'), h('span', { class: 'muted' }, ' задача без предела по времени: deadline.mjs set'));
  const cls = { ok: 'ok', soon: 'warn', over: 'bad', done: 'info' }[d.state];
  return h('div', { class: `dl dl-${d.state}` },
    h('div', { class: 'dl-head' }, h('span', { class: `chip ${cls}` }, d.state === 'done' ? 'срок закрыт' : 'срок'), h('b', { class: 'dl-task', title: d.task }, d.task), h('span', { class: 'grow' }),
      h('span', { class: `dl-left ${cls}` }, deadlineText(d))),
    d.state !== 'done' ? h('div', { class: `bar dl-bar ${d.state}` }, h('i', { style: { width: `${Math.round(d.share * 100)}%` } })) : null,
    h('div', { class: 'muted dl-foot' }, `с ${clock(d.started)} до ${clock(d.deadline)}, дано ${d.minutes} мин`,
      d.extended?.length ? h('span', { class: 'dl-ext', title: d.extended.map((x) => `${clock(x.at)} +${x.minutes} мин: ${x.why}`).join(' / ') }, `, продлён ${d.extended.length} раз`) : null,
      d.result ? `. ${d.result}` : null));
}
function renderDeadlines() {
  const el = $('#deadlines');
  if (!el || !R.lanes) return;
  const open = R.lanes.lanes.filter((l) => l.deadline && !l.deadline.done).map((l) => ({ l, d: liveDeadline(l.deadline) }));
  el.hidden = !open.length;
  fill(el, open.map(({ l, d }) => h('span', { class: `dl-pill dl-${d.state}`, title: `${l.name}: ${d.task}` },
    h('span', { class: 'dl-who' }, l.name.split(' ')[0]), ' ', deadlineText(d))));
}
setInterval(() => { renderDeadlines(); if (R.tab === 'sessions') document.querySelectorAll('.lane').length && renderSessions(); }, 30000);

function renderBadges() {
  renderDeadlines();
  const sb = $('#sessBadge');
  if (sb && R.lanes) { const busy = R.lanes.lanes.filter((l) => l.state === 'busy' || l.state === 'waiting').length; sb.textContent = busy ? String(busy) : ''; }
  const mb = $('#machBadge');
  if (mb) { mb.textContent = R.res?.warnings?.length ? '!' : ''; mb.classList.toggle('hot', !!R.res?.warnings?.length); }
  const eb = $('#epBadge');
  if (eb && R.prod) { const cur = R.prod.steps?.find((x) => x.current); eb.textContent = R.prod.exists ? (cur ? cur.title.toLowerCase() : 'готово') : ''; }
  const pb = $('#pubBadge');
  if (pb && R.pub) pb.textContent = R.pub.exists ? `${R.pub.present}/${R.pub.total}` : '';
}

// ------------------------------------------------------------------ Машина
const pts = (key, scale = 1) => R.hist.map((p) => ({ t: p.t, v: p[key] == null ? null : p[key] * scale }));
function tile(label, value, sub, chart, cls = '') {
  return h('div', { class: `kpi ${cls}` }, h('div', { class: 'kpi-label' }, label), h('div', { class: 'kpi-value' }, value), sub ? h('div', { class: 'kpi-sub' }, sub) : null, chart || null);
}
function statusMark(kind, text) { return h('span', { class: `status ${kind}` }, h('i', null, kind === 'critical' ? '!' : kind === 'warning' ? '!' : '✓'), text); }

let machineEls = null;
function renderMachine() {
  const root = $('#tab-machine');
  const s = R.res;
  if (!s) { root.replaceChildren(h('div', { class: 'empty' }, 'Жду первого замера ресурсов (раз в 2 с)...')); machineEls = null; return; }
  // пока мышь над графиками, они не перерисовываются (подсказка не прыгает): обновятся на следующем замере
  if (machineEls && machineEls.kpis.matches(':hover') && root.contains(machineEls.kpis)) { updateMachineTables(s); return; }
  const g = s.gpu;
  const now = Date.now();
  const vramMax = g?.total ? g.total / GB : 8;
  const kpis = h('div', { class: 'kpis' },
    tile('Видеокарта', g ? `${Math.round(g.util ?? 0)}%` : 'нет данных', g ? `${g.name.replace('NVIDIA GeForce ', '')}, ${g.pstate || ''}` : 'nvidia-smi не отвечает',
      sparkline(pts('gpu'), { max: 100, label: 'загрузка видеокарты, %', fmt: (v) => `${Math.round(v)}%`, tMax: now })),
    tile('Видеопамять', g?.used != null ? `${fmtNum(g.used / GB)} из ${fmtNum(vramMax, 0)} ГБ` : '?', g?.used != null ? `свободно ${fmtNum((g.total - g.used) / GB)} ГБ` : '',
      sparkline(pts('vram', 1 / GB), { max: vramMax, label: 'занятая видеопамять, ГБ', fmt: (v) => `${fmtNum(v)} ГБ`, tMax: now }), g?.used / g?.total > 0.92 ? 'hot' : ''),
    tile('Температура и мощность', g?.temp != null ? `${Math.round(g.temp)} °C` : '?', g ? `${Math.round(g.power ?? 0)} из ${Math.round(g.powerLimit ?? 0)} Вт, вентилятор ${g.fan ?? '?'}%` : '',
      sparkline(pts('temp'), { min: 30, max: 95, label: 'температура видеокарты, °C', fmt: (v) => `${Math.round(v)} °C`, tMax: now }), g?.temp >= 83 ? 'hot' : ''),
    tile('Процессор', s.cpu != null ? `${Math.round(s.cpu)}%` : '?', `${s.cores} потоков`,
      sparkline(pts('cpu'), { max: 100, label: 'загрузка процессора, %', fmt: (v) => `${Math.round(v)}%`, tMax: now })),
    tile('Оперативная память', `${fmtNum(s.ram.used / GB, 0)} из ${fmtNum(s.ram.total / GB, 0)} ГБ`, `свободно ${fmtNum((s.ram.total - s.ram.used) / GB)} ГБ`,
      sparkline(pts('ram', 1 / GB), { max: s.ram.total / GB, label: 'занятая память, ГБ', fmt: (v) => `${fmtNum(v)} ГБ`, tMax: now })),
    tile('Сеть', s.net ? h('span', null, h('span', { class: 'net-dn' }, `↓ ${fmtRate(s.net.rx)}`), ' ', h('span', { class: 'net-up' }, `↑ ${fmtRate(s.net.tx)}`)) : '?', h('span', { class: 'legend' }, h('i', { class: 'net-dn-sw' }), 'загрузка', h('i', { class: 'net-up-sw' }), 'отдача'),
      sparkline(null, { series: [{ points: pts('rx', 1 / 1048576), color: 'var(--viz-1)', name: 'загрузка' }, { points: pts('tx', 1 / 1048576), color: 'var(--viz-2)', name: 'отдача' }], label: 'сеть, МБ/с', fmt: (v) => `${fmtNum(v, 2)} МБ/с`, tMax: now })),
  );
  const disks = h('div', { class: 'meters' }, (s.disks || []).map((d) => {
    if (d.missing) return h('div', { class: 'meter' }, h('span', { class: 'm-name' }, d.drive), h('span', { class: 'muted' }, 'нет диска'));
    const used = 1 - d.free / d.total, low = d.drive === 'C:' ? d.free < 5 * GB : d.free < 20 * GB;
    return h('div', { class: `meter ${low ? 'low' : ''}` },
      h('span', { class: 'm-name' }, d.drive),
      h('div', { class: 'm-bar' }, h('i', { style: { width: `${Math.round(used * 100)}%` } })),
      h('span', { class: 'm-fig' }, `свободно ${fmtNum(d.free / GB)} из ${fmtNum(d.total / GB, 0)} ГБ`),
      low ? statusMark('critical', d.drive === 'C:' ? 'меньше 5 ГБ' : 'мало места') : null);
  }));
  const warns = s.warnings?.length ? h('div', { class: 'warns' }, s.warnings.map((w) => statusMark(w.kind === 'disk' && w.drive === 'C:' ? 'critical' : 'warning', w.text))) : null;
  const tables = h('div', { class: 'mach-tables' });
  machineEls = { kpis, tables };
  fill(root,
    h('div', { class: 'board-bar' }, h('h2', null, 'Машина'), h('span', { class: 'muted' }, `замер ${clock(s.t)}, каждые 2 с; графики за 10 минут`), h('span', { class: 'grow' }),
      h('span', { class: 'muted' }, 'Тяжёлое на C: не класть: там свободно мало места. Модели и рендеры живут на D: и E:.')),
    warns, kpis,
    h('div', { class: 'panel', style: { marginTop: '14px' } }, h('h3', null, 'Диски'), disks),
    tables);
  updateMachineTables(s);
}
function updateMachineTables(s) {
  if (!machineEls) return;
  const jobsT = jobsTable(s.jobs || [], { showSession: true });
  const gp = s.gpuProcs || [];
  const gpuT = gp.length ? h('table', { class: 'dtable' },
    h('thead', null, h('tr', null, h('th', null, 'что'), h('th', { class: 'num' }, 'видеопамять'), h('th', { class: 'num' }, 'GPU'), h('th', { class: 'num' }, 'pid'))),
    h('tbody', null, gp.map((p) => h('tr', { title: p.cmd || p.name }, h('td', null, h('span', { class: `kind k-${p.kind}` }), p.title), h('td', { class: 'num' }, fmtBytes(p.vram)), h('td', { class: 'num' }, `${Math.round(p.util)}%`), h('td', { class: 'num mono' }, p.pid)))))
    : h('div', { class: 'muted' }, 'список процессов ещё собирается');
  const cpuT = (s.topCpu || []).length ? h('table', { class: 'dtable' },
    h('thead', null, h('tr', null, h('th', null, 'процесс'), h('th', { class: 'num' }, 'ЦП'), h('th', { class: 'num' }, 'память'), h('th', { class: 'num' }, 'pid'))),
    h('tbody', null, s.topCpu.map((p) => h('tr', null, h('td', null, p.title), h('td', { class: 'num' }, `${fmtNum(p.cpu)}%`), h('td', { class: 'num' }, fmtBytes(p.ram)), h('td', { class: 'num mono' }, p.pid)))))
    : h('div', { class: 'muted' }, 'нет данных');
  const m = R.models;
  const modelsT = !m ? h('div', { class: 'muted' }, 'загружаю реестр моделей...') : !m.exists ? h('div', { class: 'muted' }, 'studio/models.json нет') : h('div', null,
    h('div', { class: 'muted', style: { marginBottom: '6px', fontSize: '12.5px' } },
      m.running ? h('span', null, 'Сейчас в памяти: ', h('b', null, m.running.id), `, с ${clock(m.running.started)}${m.running.lastUsed ? `, последний запрос ${ago(m.running.lastUsed)}` : ''}. Выгрузить: node studio/bin/ai.mjs down`) : 'Сейчас ни одна языковая модель не загружена (ai.mjs).',
      ` Веса: ${m.root}`),
    h('table', { class: 'dtable' },
      h('thead', null, h('tr', null, h('th', null, 'модель'), h('th', null, 'зачем'), h('th', { class: 'num' }, 'ГБ'), h('th', null, 'готова'), h('th', null, 'ai.mjs'))),
      h('tbody', null, m.models.map((x) => h('tr', { class: m.running?.id === x.id ? 'hl' : '' },
        h('td', { class: 'mono' }, x.id), h('td', { class: 'clip', title: x.role }, MODEL_RU[x.id] || x.role), h('td', { class: 'num' }, x.sizeGB != null ? fmtNum(x.sizeGB) : ''),
        h('td', null, x.ready ? h('span', { class: 'chip ok' }, 'да') : h('span', { class: 'chip' }, 'нет')),
        h('td', { class: 'muted' }, x.serve ? `${x.serve.vision ? 'текст и картинки' : 'текст'}${x.serve.needVram ? `, ждёт ${fmtNum(x.serve.needVram)} ГБ` : ''}${m.running?.id === x.id ? ', загружена' : ''}` : ''))))));
  fill(machineEls.tables,
    h('div', { class: 'panel' }, h('h3', null, 'Тяжёлые задачи на машине'), h('div', { class: 'muted', style: { fontSize: '12.5px', marginBottom: '6px' } }, 'По списку процессов: рендер, озвучка, музыка, LLM, загрузки, ffmpeg. Видны, даже если сессия о них не сообщила.'), jobsT),
    h('div', { class: 'two' },
      h('div', { class: 'panel' }, h('h3', null, 'Кто на видеокарте'), gpuT),
      h('div', { class: 'panel' }, h('h3', null, 'Процессор: самые занятые'), cpuT)),
    downloadsPanel(),
    h('div', { class: 'panel' }, h('h3', null, 'Локальные модели (models.json, ai.mjs)'), modelsT));
}

/** назначение моделей по-русски (в models.json оно по-английски); неизвестная модель показывает своё */
const MODEL_RU = {
  'qwen3-vl-8b': 'критик кадров: позы, проходы сквозь тело, рывки', 'gpt-oss-120b': 'большой мозг: сценарии, постановка, код сцен',
  'qwen3.5-122b': 'запасной большой мозг, видит картинки', 'mistral-small-4': 'второе мнение, большая модель', 'qwen3.6-35b': 'быстрый помощник, видит картинки',
  'molmo2-8b': 'следит по видео, куда идут руки и вещи', kimodo: 'движение человека из текста на риг', 'hy-motion': 'движение человека из текста (Tencent)',
  'gepo-mcskin': 'скин 64x64 из описания', 'wan2.2-5b': 'видео из текста или картинки: референсы, фоны', 'whisper-v3-turbo': 'речь в текст со временем слов: субтитры, губы',
  'espeech-ru': 'русская озвучка, клон голоса', 'qwen3-tts': 'главные голоса героев, клон за 3 секунды', voxcpm2: 'выразительный клон голоса',
  'fish-s2-pro': 'озвучка с метками эмоций', 'ace-step-1.5': 'музыка, фоновые треки', 'moss-sfx-v2': 'звуки из текста: шаги, удары, ветер', 'real-esrgan': 'апскейл кадров и обложек',
};
const KIND_RU = { render: 'рендер', tts: 'озвучка', music: 'музыка', llm: 'LLM', download: 'загрузка', ffmpeg: 'ffmpeg', videogen: 'видео', asr: 'речь', motion: 'движения', upscale: 'апскейл', skins: 'скины', python: 'Python' };
function jobsTable(jobs, { showSession = true } = {}) {
  if (!jobs.length) return h('div', { class: 'muted' }, 'Тяжёлых задач сейчас нет.');
  return h('table', { class: 'dtable jobs' },
    h('thead', null, h('tr', null, h('th', null, 'задача'), showSession ? h('th', null, 'сессия') : null, h('th', null, 'идёт'), h('th', { class: 'num' }, 'ЦП'), h('th', { class: 'num' }, 'память'), h('th', { class: 'num' }, 'видеопамять'), h('th', { class: 'num' }, 'GPU'))),
    h('tbody', null, jobs.map((j) => h('tr', { title: `pid ${j.pid}, процессов ${j.procs}\n${j.cmd}` },
      h('td', null, h('span', { class: `kind k-${j.kind}` }), h('b', null, j.title), ' ', h('span', { class: 'muted' }, KIND_RU[j.kind] || j.kind),
        j.inQueue ? h('span', { class: 'chip info', style: { marginLeft: '6px' } }, 'в очереди GPU') : j.busyGpu ? h('span', { class: 'chip warn', style: { marginLeft: '6px' }, title: 'занимает видеокарту мимо очереди gpu.mjs' }, 'мимо очереди') : null),
      showSession ? h('td', null, j.session ? sessionChip(j.session) : h('span', { class: 'dim' }, 'не сообщено')) : null,
      h('td', { class: 'mono' }, j.started ? h('span', { 'data-since2': j.started }, span(j.started)) : '?'),
      h('td', { class: 'num' }, `${fmtNum(j.cpu)}%`),
      h('td', { class: 'num' }, fmtBytes(j.ram)),
      h('td', { class: 'num' }, j.vram ? fmtBytes(j.vram) : h('span', { class: 'dim' }, '0')),
      h('td', { class: 'num' }, `${Math.round(j.gpuUtil || 0)}%`)))));
}

// ------------------------------------------------------------------ Сессии
function renderSessions() {
  const root = $('#tab-sessions');
  const L = R.lanes;
  if (!L) { root.replaceChildren(h('div', { class: 'empty' }, R.lanesError ? `Не получил сессии: ${R.lanesError}` : 'Загружаю сессии...')); return; }
  const lanes = h('div', { class: 'lanes' }, L.lanes.map(laneCard));
  const unknown = (L.jobs || []).filter((j) => !j.session);
  fill(root,
    h('div', { class: 'board-bar' }, h('h2', null, 'Сессии'), h('span', { class: 'muted' }, 'три сессии Claude работают одновременно; полоса на каждую'), h('span', { class: 'grow' }),
      h('span', { class: 'muted', title: 'как сессии подписывают свои события' }, 'подпись: --session "ИМЯ" у event.mjs, run.mjs, gpu.mjs или переменная MAIZEN_SESSION')),
    lanes,
    h('div', { class: 'panel', id: 'queuePanel', style: { marginTop: '14px' } }),
    h('div', { class: 'panel', style: { marginTop: '14px' } }, h('h3', null, 'Что тяжёлое идёт на машине сейчас'),
      h('div', { class: 'muted', style: { fontSize: '12.5px', marginBottom: '6px' } }, `По списку процессов${L.procsAt ? `, замер ${clock(L.procsAt)}` : ''}. Сессия видна, если задачу запустили через run.mjs или gpu.mjs. Без сессии: ${unknown.length}.`),
      jobsTable(L.jobs || [])));
  renderQueue();
}
function laneCard(l) {
  const [, color] = sessionLook(l.name);
  const c = l.current;
  const stateCls = { busy: 'ok', waiting: 'warn', error: 'bad', quiet: '', idle: 'info', none: '' }[l.state] || '';
  return h('div', { class: `lane st-${l.state}`, style: { borderTopColor: color } },
    h('div', { class: 'lane-head' }, h('span', { class: 'lane-dot', style: { background: color } }), h('div', { class: 'lane-name' }, h('b', null, l.name === NO_SESSION ? 'Без имени' : l.name), h('small', null, l.role || '')),
      h('span', { class: `chip ${stateCls}` }, l.stateText)),
    deadlineBlock(l.deadline),
    c ? h('div', { class: 'lane-cur' },
      h('div', { class: 'run-head' }, h('span', { class: `st-ico ${c.status}` }, EV_ICON[c.status] || '?'), stageChip(c.stage), c.scene ? h('b', null, CTX.sceneTitle(c.scene)) : null, c.shot != null ? h('span', { class: 'muted' }, `план ${c.shot}`) : null, h('span', { class: 'grow' }),
        h('span', { class: 'muted' }, c.ended ? `${c.status === 'error' ? 'ошибка' : 'готово'} ${ago(c.ended)}` : span(c.started))),
      !c.ended ? h('div', { class: 'run-row' }, h('div', { class: `bar ${c.stale ? 'stale' : ''} ${!c.progress ? 'indet' : ''}` }, h('i', { style: { width: pct(c.progress) } })), h('span', { class: 'pct' }, c.stale ? 'нет вестей' : c.progress ? pct(c.progress) : '')) : null,
      c.message ? h('div', { class: 'run-msg', title: c.message }, c.message) : null,
      c.imageUrl && !c.ended ? h('img', { class: 'lane-img', src: c.imageUrl, alt: '', onclick: () => lbImage(c.imageUrl, c.message) }) : null)
      : h('div', { class: 'muted lane-empty' }, l.state === 'none' ? 'Эта сессия ещё ничего не сообщила студии. Пусть подписывает события: --session или MAIZEN_SESSION.' : 'Сейчас ничего не идёт.'),
    l.active.length > 1 ? h('div', { class: 'muted', style: { fontSize: '12px' } }, `ещё идёт: ${l.active.slice(1).map((a) => `${a.stage}${a.scene ? ' ' + a.scene : ''}${a.progress ? ' ' + pct(a.progress) : ''}`).join(', ')}`) : null,
    l.jobs.length ? h('div', { class: 'lane-jobs' }, l.jobs.map((j) => h('div', { class: 'lane-job', title: j.cmd }, h('span', { class: `kind k-${j.kind}` }), h('b', null, j.title), h('span', { class: 'muted' }, ` ЦП ${fmtNum(j.cpu)}%, ${fmtBytes(j.ram)}${j.vram ? `, видеопамять ${fmtBytes(j.vram)}` : ''}`)))) : null,
    l.tickets.length ? h('div', { class: 'lane-jobs' }, l.tickets.map((t) => h('div', { class: 'lane-job' }, h('span', { class: `chip ${t.state === 'running' ? 'ok' : 'warn'}` }, t.state === 'running' ? 'на видеокарте' : `ждёт GPU, место ${t.position}`), ' ', t.label, t.why ? h('span', { class: 'muted' }, ` (${t.why})`) : null))) : null,
    h('div', { class: 'lane-evs' }, l.events.length ? l.events.map((e) => h('div', { class: `lane-ev ${e.status}` },
      h('time', { title: when(e.time) }, clock(e.time)), h('span', { class: `st-ico ${e.status}` }, EV_ICON[e.status] || '?'), stageChip(e.stage),
      h('span', { class: 'lane-ev-msg', title: `${e.message || ''}${e.updates > 1 ? `
сообщений по этому делу: ${e.updates}` : ''}` }, `${e.scene ? CTX.sceneTitle(e.scene) + ': ' : ''}${e.message || ''}`)))
      : h('div', { class: 'dim', style: { fontSize: '12px' } }, 'событий нет')),
    l.last ? h('div', { class: 'lane-foot muted' }, `последнее событие ${ago(l.last)}, всего ${l.eventCount}`) : null);
}

function renderQueue() {
  const el = document.getElementById('queuePanel');
  if (!el) return;
  const g = R.gpu;
  if (!g) { el.replaceChildren(h('h3', null, 'Очередь видеокарты'), h('div', { class: 'muted' }, 'загружаю...')); return; }
  const slotsSel = h('select', { title: 'сколько тяжёлых задач пускать на видеокарту сразу', onchange: async () => { try { R.gpu = await api('POST', '/api/gpu', { slots: Number(slotsSel.value) }); toast(`Мест на видеокарте: ${slotsSel.value}`, 'ok'); renderQueue(); } catch (e) { toast(e.message, 'bad'); } } },
    [1, 2, 3, 4].map((n) => h('option', { value: String(n) }, `${n} ${plural(n, 'место', 'места', 'мест')}`)));
  slotsSel.value = String(g.slots);
  const foreign = h('input', { type: 'checkbox', checked: g.foreignCounts, onchange: async () => { try { R.gpu = await api('POST', '/api/gpu', { foreign: foreign.checked }); renderQueue(); } catch (e) { toast(e.message, 'bad'); } } });
  const row = (t, waiting) => h('div', { class: `q-row ${waiting ? 'q-wait' : 'q-run'}` },
    h('span', { class: `chip ${waiting ? 'warn' : 'ok'}` }, waiting ? `ждёт, место ${t.position}` : 'идёт'),
    sessionChip(t.session), h('b', null, t.label || t.id), t.scene ? h('span', { class: 'muted' }, t.scene) : null,
    t.why ? h('span', { class: 'muted' }, `(${t.why})`) : null,
    h('span', { class: 'grow' }),
    h('span', { class: 'muted mono', title: t.cmd }, waiting ? `ждёт ${span(t.created)}` : `идёт ${span(t.started || t.created)}`),
    waiting ? h('button', { class: 'btn small ghost danger', title: 'снять с очереди (его gpu.mjs выйдет с кодом 3)', onclick: async () => {
      if (!confirm(`Снять с очереди «${t.label}» сессии «${t.session}»? Команда этой сессии не запустится.`)) return;
      try { await api('POST', '/api/gpu/cancel', { id: t.id }); toast('Снято с очереди', 'ok'); } catch (e) { toast(e.message, 'bad'); }
    } }, 'снять') : null);
  fill(el,
    h('div', { class: 'q-head' }, h('h3', { style: { margin: 0 } }, 'Очередь видеокарты'),
      h('span', { class: 'muted' }, `занято ${g.used} из ${g.slots}${g.foreignBusy ? `, ещё ${g.foreignBusy} мимо очереди` : ''}`), h('span', { class: 'grow' }),
      h('label', { class: 'muted chk' }, foreign, 'чужие тяжёлые задачи занимают место'), slotsSel),
    g.running.length || g.waiting.length ? h('div', { class: 'q-list' }, g.running.map((t) => row(t, false)), g.waiting.map((t) => row(t, true)))
      : h('div', { class: 'muted', style: { margin: '6px 0' } }, 'Очередь пуста.'),
    g.foreign?.length ? h('div', { class: 'q-list' }, h('div', { class: 'muted', style: { fontSize: '12.5px' } }, 'Мимо очереди (запущены без gpu.mjs):'),
      g.foreign.map((f) => h('div', { class: 'q-row' }, h('span', { class: 'chip' }, 'вне очереди'), f.session ? sessionChip(f.session) : h('span', { class: 'dim' }, 'сессия не сообщена'), h('b', null, f.title), h('span', { class: 'muted' }, `pid ${f.pid}, видеопамять ${fmtBytes(f.vram)}, GPU ${Math.round(f.gpuUtil || 0)}%`)))) : null,
    h('div', { class: 'q-help mono' }, 'node studio/bin/gpu.mjs run --session "ИМЯ" --label "рендер s03" [--need-vram 5] -- node packages/backends/own/tools/render-blocky.ts ...'));
}

// ------------------------------------------------------------------ Эпизод: производство по шагам
const STEP_CLS = { done: 'ok', active: 'info', warn: 'warn', todo: '' };
const STEP_RU = { done: 'готово', active: 'идёт', warn: 'есть замечания', todo: 'не начато' };
// темп против эталона конкурентов (монтажёр: studio/bin/tempo.mjs, studio/tempo): склейки по минутам, линия цели, красным
// минуты ниже цели; слова в минуту и доли типов планов против эталона; прежний замер контуром, чтобы видеть, стало ли лучше
const FILM_RU = { episode1: 'Эпизод 1', 'ep2-beach': 'Пляж', 'ep3-wolves': 'Волки', 'ep4-pandas': 'Панды', 'ep5-golem': 'Голем' };
function tempoChart(cur, prev, target) {
  const W = 620, H = 150, L = 28, B = 18, T = 8;
  const n = Math.max(cur.minutes.length, prev ? prev.minutes.length : 0, 1);
  const top = Math.max(target || 0, ...cur.minutes.map((m) => m.cuts), ...(prev ? prev.minutes.map((m) => m.cuts) : [0])) * 1.12 || 1;
  const bw = (W - L - 6) / n, y = (v) => T + (H - T - B) * (1 - v / top);
  const kids = [];
  for (const v of [0, Math.round(top / 2 / 5) * 5, Math.round(top / 1.12)]) kids.push(svg('line', { x1: L, x2: W, y1: y(v), y2: y(v), stroke: '#262c37', 'stroke-width': 1 }), svg('text', { x: L - 4, y: y(v) + 3.5, 'text-anchor': 'end', fill: '#8a93a4', 'font-size': 10 }, document.createTextNode(String(v))));
  cur.minutes.forEach((m, i) => {
    const low = target != null && m.cuts < target, x = L + i * bw + bw * 0.14;
    const r = svg('rect', { x, y: y(m.cuts), width: bw * 0.72, height: Math.max(1, y(0) - y(m.cuts)), rx: 2, fill: low ? '#f0605d' : '#5fca6b' });
    r.append(svg('title', {}, document.createTextNode(`минута ${m.m + 1}: склеек ${m.cuts}${target != null ? ` (цель от ${target})` : ''}${m.words != null ? `, слов ${m.words}` : ''}${m.scenes.length ? `\nсцены: ${m.scenes.join(', ')}` : ''}`)));
    kids.push(r);
    if (n <= 26 || i % 2 === 0) kids.push(svg('text', { x: L + i * bw + bw / 2, y: H - 5, 'text-anchor': 'middle', fill: '#8a93a4', 'font-size': 10 }, document.createTextNode(String(m.m + 1))));
  });
  if (prev) prev.minutes.forEach((m, i) => kids.push(svg('rect', { x: L + i * bw + bw * 0.06, y: y(m.cuts), width: bw * 0.88, height: Math.max(1, y(0) - y(m.cuts)), rx: 2, fill: 'none', stroke: '#e7eaf0', 'stroke-opacity': 0.55, 'stroke-dasharray': '3 2' })));
  if (target != null) kids.push(svg('line', { x1: L, x2: W, y1: y(target), y2: y(target), stroke: '#f2b54b', 'stroke-width': 1.5, 'stroke-dasharray': '6 4' }));
  return svg('svg', { viewBox: `0 0 ${W} ${H}`, class: 'tempo-svg', role: 'img' }, ...kids);
}
function tempoBlock() {
  const P = R.tempo;
  if (!P || !P.films || !Object.keys(P.films).length) return null;
  const t = P.target || {};
  const vs = (label, ours, ref, good, unit = '') => h('div', { class: `tempo-vs ${good == null ? '' : good ? 'ok' : 'bad'}` }, h('span', { class: 'muted' }, label), h('b', null, ours == null ? '—' : `${ours}${unit}`), h('span', { class: 'muted' }, ref == null ? '' : `эталон ${ref}${unit}`));
  return h('div', { class: 'panel conveyor' },
    h('div', { class: 'conveyor-head' }, h('h3', null, 'Темп против эталона'), h('span', { class: 'muted' }, 'склейки по минутам против лучших выпусков конкурентов; замер делает монтажёр после каждой сборки (studio/bin/tempo.mjs)')),
    Object.entries(P.films).map(([film, list]) => {
      const cur = list.at(-1), prev = list.length > 1 ? list.at(-2) : null;
      const slow = t.minuteCuts != null ? cur.minutes.filter((m) => m.cuts < t.minuteCuts) : [];
      const kinds = Object.keys(P.kindNames).filter((k) => (cur.kinds && cur.kinds[k]) || (t.kinds && t.kinds[k]));
      return h('div', { class: 'tempo-film' },
        h('div', { class: 'tempo-main' },
          h('div', { class: 'tempo-title' }, h('b', null, FILM_RU[film] || film), h('span', { class: 'muted' }, `замер «${cur.name}»${cur.measured ? `, ${when(cur.measured)}` : ''}, ${fmtDur(cur.seconds)}, планов ${cur.shots ?? '—'}${prev ? `; пунктиром прежний замер «${prev.name}»` : ''}`),
            t.minuteCuts != null ? h('span', { class: 'tempo-goal' }, `жёлтая линия: цель эталона, от ${t.minuteCuts} склеек в минуту`) : null),
          tempoChart(cur, prev, t.minuteCuts),
          slow.length ? h('div', { class: 'tempo-slow' }, `Минуты медленнее эталона (${slow.length}): `, slow.map((m, i) => h('span', { title: m.scenes.join(', ') }, `${i ? '; ' : ''}${m.m + 1}-я: ${m.cuts}${m.scenes.length ? ` (${m.scenes.slice(0, 4).join(', ')})` : ''}`)))
            : h('div', { class: 'tempo-fine' }, 'По склейкам ни одна минута не медленнее эталона.')),
        h('div', { class: 'tempo-side' },
          vs('склеек в минуту', cur.cutsPerMin, t.cutsPerMin, t.cutsPerMin == null ? null : cur.cutsPerMin >= t.cutsPerMin),
          vs('хук: планов за 30 с', cur.hookShots, t.hookShots, t.hookShots == null || cur.hookShots == null ? null : cur.hookShots >= t.hookShots),
          vs('медиана плана', cur.median, t.median, t.median == null ? null : cur.median <= t.median, ' с'),
          vs('слов в минуту', cur.wpm == null ? null : Math.round(cur.wpm), t.wpm == null ? null : Math.round(t.wpm), t.wpm == null || cur.wpm == null ? null : cur.wpm <= t.wpm * 1.3),
          kinds.length ? h('div', { class: 'tempo-kinds' }, h('div', { class: 'muted' }, 'типы планов, % (наш / эталон)'),
            kinds.map((k) => { const o = cur.kinds?.[k] ?? 0, e = t.kinds?.[k] ?? 0; return h('div', { class: 'tempo-kind' }, h('span', null, P.kindNames[k]), h('div', { class: 'tempo-bars' }, h('i', { class: 'ours', style: { width: `${Math.min(100, o)}%` } }), h('i', { class: 'ref', style: { width: `${Math.min(100, e)}%` } })), h('span', { class: 'mono' }, `${o} / ${e}`)); })) : null));
    }));
}

// бюджет (studio/budget.json, tools/eleven_gate.py): сколько букв заказано в ElevenLabs, лимиты, последние отказы ворот
function budgetBlock() {
  const E = R.budget?.eleven;
  if (!E || !E.limits) return null;
  const L = E.limits, share = Math.min(1, E.today / Math.max(1, L.charsPerDay));
  const films = Object.entries(E.byFilm || {});
  return h('div', { class: 'panel conveyor' },
    h('div', { class: 'conveyor-head' }, h('h3', null, 'Бюджет'), h('span', { class: 'muted' }, `голоса ElevenLabs: только ${L.models.join(', ')}, ${L.takesPerLine} дубль на реплику, только после одобрения анимации; музыка и звуки не заказываются`)),
    h('div', { class: 'budget-row' },
      h('div', { class: 'ep-len', title: 'букв заказано сегодня против суточного лимита' }, h('span', null, `сегодня ${E.today} из ${L.charsPerDay} букв`), h('div', { class: 'bar' }, h('i', { style: { width: `${share * 100}%` } }))),
      h('span', { class: 'muted' }, `всего заказов ${E.orders}, букв ${E.chars}`),
      E.cached ? h('span', { class: 'chip ok', title: 'та же реплика тем же голосом уже была заказана: взята с диска, кредиты не потрачены' }, `из кэша ${E.cached} (сбережено ${E.saved} букв)`) : null,
      films.map(([f, v]) => h('span', { class: 'chip' }, `${f}: ${v.chars} букв${v.rerolls ? `, повторных дублей ${v.rerolls}` : ''}`))),
    E.journal ? null : h('div', { class: 'muted' }, 'заказов через ворота ещё не было (инструменты озвучки подключаются)'),
    (E.refused || []).length ? h('div', { class: 'budget-refused' }, E.refused.map((r) => h('div', { class: 'step-warn', title: when(r.time) }, `отказ (${r.tool}${r.film ? `, ${r.film}` : ''}): ${r.why}`))) : null);
}
// лист героев и реквизита (lib/assets.mjs; правило владельца 26.11.2026: герои, костюмы и предметы готовятся до анимации):
// по фильму состав листа с карточками, чего планы используют мимо листа, решение владельца; данные /api/assets
const ASSET_USE = { hand: 'в руке', scene: 'на сцене', worn: 'надет' };
function loadAssets(ep) {
  if (!ep || R.loading[`assets:${ep}`]) return;
  R.loading[`assets:${ep}`] = true;
  api('GET', `/api/assets?ep=${ep}`).then((d) => { (R.assets ||= {})[ep] = d; if (R.tab === 'episode') renderEpisode(); }).catch(() => {}).finally(() => { R.loading[`assets:${ep}`] = false; });
}
function assetsBlock() {
  const films = (R.pipe?.films || []).map((f) => ({ id: f.id, title: f.title }));
  if (!films.length) return null;
  const ep = R.assetsEp && films.some((f) => f.id === R.assetsEp) ? R.assetsEp : (films.find((f) => R.assets?.[f.id]?.sheet) || films[0]).id;
  for (const f of films) if (!R.assets?.[f.id]) loadAssets(f.id);
  const A = R.assets?.[ep], sheet = A?.sheet, rv = A?.review, st = A?.state;
  const decide = async (action) => {
    if (action === 'approve' && st?.misses?.length && !confirm(`В планах есть то, чего нет в листе: ${st.misses.length}. Всё равно одобрить лист?`)) return;
    try {
      await api('POST', '/api/review', { ep, action, what: 'assets' });
      toast(action === 'approve' ? 'Лист одобрен: в планах можно использовать только то, что в нём' : 'Отмечено: по листу нужны правки', 'ok');
      delete R.assets[ep]; R.pipe = null; show('episode');
    } catch (e) { toast(`Не сохранилось: ${e.message}`, 'bad'); }
  };
  const card = (x, title, sub) => h('div', { class: `asset-card${x.unused ? ' unused' : ''}`, title: [x.note, x.first ? `впервые: ${x.first.plan === 'film' ? '' : x.first.plan + ', '}план ${x.first.shot}` : '', x.unused ? 'в нынешних планах не используется' : ''].filter(Boolean).join('\n') },
    x.cardUrl ? h('img', { src: x.cardUrl, alt: title, loading: 'lazy', onclick: () => lbImage(x.cardUrl, title) }) : h('div', { class: 'asset-none' }, 'карточки нет'),
    h('b', null, title), h('span', { class: 'muted' }, sub));
  const group = (name, list, each) => (list?.length ? h('div', { class: 'asset-group' }, h('h4', null, `${name}: ${list.filter((x) => !x.unused).length}`), h('div', { class: 'asset-grid' }, list.map(each))) : null);
  return h('div', { class: 'panel conveyor' },
    h('div', { class: 'conveyor-head' }, h('h3', null, 'Лист героев и реквизита'),
      h('span', { class: 'muted' }, 'герои, костюмы, предметы и мобы готовятся до анимации; в планах можно использовать только то, что в одобренном листе'),
      films.map((f) => h('button', { class: `btn small${f.id === ep ? ' primary' : ' ghost'}`, onclick: () => { R.assetsEp = f.id; renderEpisode(); } }, f.title))),
    !A ? h('div', { class: 'muted' }, 'загружаю лист...') : !sheet ? h('div', { class: 'muted' }, `у фильма ${ep} листа ещё нет: его собирает аниматор (node studio/tools/assets.mjs collect --film ${ep})`) : [
      h('div', { class: 'row' },
        h('span', { class: `chip ${rv.approved ? 'ok' : rv.state === 'changes' ? 'bad' : 'warn'}` }, rv.stateRu + (rv.by && rv.state !== 'waiting' ? ` (${rv.by})` : '')),
        h('span', { class: 'muted' }, `костюмов ${st.counts.heroes}, предметов ${st.counts.items}, мобов ${st.counts.mobs}, мест ${st.counts.places}; карточек ${st.cards.have} из ${st.cards.need}`),
        h('span', { class: 'grow' }),
        !rv.approved ? h('button', { class: 'btn small primary', onclick: () => decide('approve') }, 'Одобрить лист') : null,
        rv.state !== 'changes' ? h('button', { class: 'btn small', onclick: () => decide('changes') }, 'Нужны правки') : null),
      st.misses.length ? h('div', { class: 'step-warn' }, `в планах есть то, чего нет в листе (${st.misses.length}): ${st.misses.slice(0, 6).map((m) => m.text.replace(/^asset /, '')).join('; ')}${st.misses.length > 6 ? '; ...' : ''}`) : null,
      group('Герои и костюмы', sheet.heroes, (x) => card(x, x.hero || x.role, `${x.costume || x.role}${(x.ids || []).length ? ` · ${x.ids.join(', ')}` : ''}`)),
      group('Предметы', sheet.items, (x) => card(x, x.kind, `${x.what || ''}${(x.use || []).length ? ` · ${x.use.map((u) => ASSET_USE[u] || u).join(', ')}` : ''}`)),
      group('Мобы', sheet.mobs, (x) => card(x, x.kind, `${(x.frames || []).length ? `кадров ${x.frames.length}` : x.what || 'моб'}`)),
      group('Места', sheet.places, (x) => card(x, x.title || x.id, x.id)),
      sheet.places?.length ? null : h('div', { class: 'muted' }, 'места действия в листе не названы: их вписывает аниматор (places в assets.json)'),
    ]);
}
// конвейер фильма (studio/ROLES.md): по строке на фильм, шесть шагов, текущий подсвечен; данные /api/pipeline
const PIPE_RU = { done: 'готово', now: 'идёт', begun: 'начато', wait: 'ждёт' };
function pipelineBlock() {
  const P = R.pipe;
  if (!P || !P.films) return null;
  return h('div', { class: 'panel conveyor' },
    h('div', { class: 'conveyor-head' }, h('h3', null, 'Конвейер'), h('span', { class: 'muted' }, 'где каждый фильм; монтаж делается только после принятого финала анимации; кто что делает: studio/ROLES.md')),
    h('div', { class: 'tscroll' }, h('table', { class: 'conveyor-table' },
      h('thead', null, h('tr', null, h('th', null, 'Фильм'), P.stages.map((s, i) => h('th', { title: `${s.out}${s.next ? `
дальше: ${s.next}` : ''}` }, `${i + 1}. ${s.name}`, h('small', null, s.role))))),
      h('tbody', null, P.films.flatMap((f) => [h('tr', null,
        h('td', null, h('b', null, f.title), f.openNotes ? h('div', { class: 'muted' }, `открытых заметок ${f.openNotes}`) : null, f.error ? h('div', { class: 'step-warn' }, f.error) : null),
        f.steps.map((s) => h('td', { class: `cv cv-${s.state}`, title: s.at ? when(s.at) : '' }, h('span', { class: 'cv-st' }, PIPE_RU[s.state] || s.state), h('div', { class: 'cv-note' }, s.note)))),
      partsRow(f, P.stages.length)].filter(Boolean))))));
}
// части фильма под его строкой: чья часть, нарисована ли, сдана ли в монтаж, стоит ли в монтаже
const PART_RU = { planned: 'план есть, не нарисована', drawn: 'нарисована, анимация ещё не одобрена', approved: 'в одобренной анимации', montage: 'стоит в монтаже' };
function partsRow(f, cols) {
  const parts = f.parts || [];
  if (!parts.length) return null;
  const n = (st) => parts.filter((x) => x.state === st).length;
  const open = R.pipeOpen?.[f.id];
  const sum = [`частей ${parts.length}`, n('montage') ? `в монтаже ${n('montage')}` : '', n('approved') ? `анимация одобрена ${n('approved')}` : '', n('drawn') ? `нарисовано, не одобрено ${n('drawn')}` : '', n('planned') ? `только план ${n('planned')}` : '', parts.some((x) => x.redrawn) ? `перерисовано после сборки ${parts.filter((x) => x.redrawn).length}` : ''].filter(Boolean).join(', ');
  return h('tr', { class: 'cv-parts' }, h('td', { colspan: String(cols + 1) },
    h('button', { class: 'btn small ghost', onclick: () => { (R.pipeOpen ||= {})[f.id] = !open; renderEpisode(); } }, `${open ? '▾' : '▸'} ${sum}`),
    open ? h('div', { class: 'cv-chips' }, parts.map((x) => h('span', { class: `cv-chip p-${x.state}${x.redrawn ? ' redrawn' : ''}`, title: `${x.id}: ${PART_RU[x.state]}${x.clips ? ` (клипов ${x.clips})` : ''}${x.redrawn ? '; перерисована после сборки анимации: нужна новая сборка' : ''}${x.owner ? `\nаниматор: ${x.owner}` : ''}` }, x.id, x.owner ? h('small', null, x.owner.replace(/^Ночь:\s*/, '')) : null))) : null));
}

function renderEpisode() {
  const root = $('#tab-episode');
  const p = R.prod;
  if (!p) { root.replaceChildren(h('div', { class: 'empty' }, R.prodError ? `Не получил данные эпизода: ${R.prodError}` : 'Загружаю эпизод...')); return; }
  const epSel = p.episodes.length > 1 ? h('select', { onchange: (e) => { R.ep = e.target.value; R.prod = null; show('episode'); } }, p.episodes.map((x) => h('option', { value: x }, x))) : null;
  if (epSel) epSel.value = p.episode;
  if (!p.exists) {
    fill(root, h('div', { class: 'board-bar' }, h('h2', null, 'Эпизод'), epSel),
      h('div', { class: 'empty' }, `Папки series\\${p.episode} ещё нет. Когда сессия производства начнёт эпизод, здесь появятся шаги: сценарий, голоса, планы и проверки, черновые рендеры, чистовой 4K, мастер, публикация.`));
    return;
  }
  const share = p.target ? p.planSeconds / p.target : 0;
  const steps = h('div', { class: 'pipeline' }, p.steps.map((st, i) => h('div', { class: `step s-${st.status} ${st.current ? 'current' : ''}` },
    h('div', { class: 'step-head' }, h('span', { class: 'step-n' }, String(i + 1)), h('b', null, st.title), h('span', { class: 'grow' }), h('span', { class: `chip ${STEP_CLS[st.status]}` }, STEP_RU[st.status])),
    st.progress != null ? h('div', { class: 'bar' }, h('i', { style: { width: pct(st.progress) } })) : null,
    h('div', { class: 'step-sum' }, st.summary),
    st.details.map((d) => h('div', { class: 'muted step-det' }, d)),
    st.warn ? h('div', { class: 'step-warn' }, st.warn) : null,
    st.review ? reviewBox(st.review, p) : null,
    st.running.map((r) => h('div', { class: 'step-run' }, h('span', { class: 'pulse on' }), r.session ? sessionChip(r.session) : null, `${r.scene ? r.scene + ': ' : ''}${r.message || ''}`, r.progress ? ` ${pct(r.progress)}` : '')),
    st.last ? h('div', { class: 'step-last muted', title: st.last.message || '' }, `${ago(st.last.time)}: ${st.last.scene ? st.last.scene + ' ' : ''}${(st.last.message || '').slice(0, 90)}`) : null)));
  const notesOf = (id) => p.sceneNotes?.[id] || CTX.notes().filter((n) => n.scene === id).reduce((a, n) => { a[n.status] = (a[n.status] || 0) + 1; return a; }, {});
  const table = h('table', { class: 'dtable scenes-t' },
    h('thead', null, h('tr', null, ['сцена', 'название', 'планов', 'длится', 'реплик', 'голос', 'проверка', 'черновик', '4K', 'заметки', ''].map((x, i) => h('th', { class: [2, 3, 4].includes(i) ? 'num' : '' }, x)))),
    h('tbody', null, p.scenes.map((s) => {
      const nn = notesOf(s.noteScene);
      return h('tr', null,
        h('td', { class: 'mono' }, s.id),
        h('td', { class: 'clip', title: s.title }, s.title || h('span', { class: 'dim' }, 'без названия')),
        h('td', { class: 'num' }, s.shots || ''),
        h('td', { class: 'num' }, s.duration ? fmtT(s.duration) : ''),
        h('td', { class: 'num' }, s.lines || ''),
        h('td', null, s.voice ? h('span', { class: `chip ${s.voice.have >= s.voice.wanted ? 'ok' : s.voice.have ? 'warn' : ''}` }, `${s.voice.have}/${s.voice.wanted}`) : h('span', { class: 'dim' }, '')),
        h('td', null, s.planError ? h('span', { class: 'chip warn' }, 'план пишется') : s.check ? h('span', { class: `chip ${s.check.ok ? 'ok' : 'bad'}`, title: [s.check.source, ...(s.check.lines || [])].join('\n') }, s.check.ok ? 'чисто' : `пропуски ${s.check.gaps + (s.check.misses || 0)}`) : h('span', { class: 'dim' }, 'нет')),
        h('td', null, s.draft ? h('a', { href: s.draft.url, class: `chip ${s.draft.fresh ? 'ok' : 'warn'}`, title: `${s.draft.name}, ${when(s.draft.mtime)}${s.draft.fresh ? '' : ': снят до последней правки плана'}`, onclick: (e) => { e.preventDefault(); CTX.lbVideo(s.draft.url, `${s.id}: ${s.draft.name}`); } }, s.draft.fresh ? 'есть' : 'устарел') : h('span', { class: 'dim' }, 'нет')),
        h('td', null, s.final ? h('a', { href: s.final.url, class: `chip ${s.final.fresh ? 'ok' : 'warn'}`, onclick: (e) => { e.preventDefault(); CTX.lbVideo(s.final.url, `${s.id}: ${s.final.name}`); } }, s.final.fresh ? '4K' : 'устарел') : h('span', { class: 'dim' }, 'нет')),
        h('td', null, (nn.open || nn.in_progress) ? h('span', { class: 'chip bad' }, `${(nn.open || 0) + (nn.in_progress || 0)} откр.`) : nn.total ? h('span', { class: 'chip ok' }, `${nn.total}`) : ''),
        h('td', null, h('button', { class: 'btn small', title: 'смотреть план вживую, без рендера', onclick: () => CTX.go(`stage/${s.rel}`) }, 'вживую')));
    })));
  const sc = p.script;
  fill(root,
    pipelineBlock(),
    assetsBlock(),
    tempoBlock(),
    budgetBlock(),
    h('div', { class: 'board-bar' }, h('h2', null, `Эпизод ${p.episode.replace(/\D+/g, '')}: производство`), epSel,
      h('div', { class: 'ep-len', title: 'длительность всех планов против цели 22 минуты' },
        h('span', null, `по планам ${fmtT(p.planSeconds).replace(/\.\d$/, '')} из 22:00`),
        h('div', { class: 'bar' }, h('i', { style: { width: `${Math.min(100, share * 100)}%` } })), h('span', { class: 'muted' }, `${Math.round(share * 100)}%`)),
      h('span', { class: 'grow' }), h('span', { class: 'muted mono' }, p.dir)),
    steps,
    h('div', { class: 'panel', style: { marginTop: '14px' } }, h('h3', null, `Сцены (${p.scenes.length}${p.sceneTotal > p.scenes.length ? ` из ${p.sceneTotal} по сценарию` : ''})`),
      p.scenes.length ? h('div', { class: 'tscroll' }, table) : h('div', { class: 'muted' }, 'Планов сцен ещё нет (scenes/sNN/plan.json).')),
    sc ? h('div', { class: 'panel', style: { marginTop: '14px' } }, h('h3', null, `Сценарий: ${sc.kind === 'json' ? 'script.json' : 'черновик script/*.txt'}`),
      h('div', { class: 'script-list' }, sc.scenes.map((x) => h('div', { class: 'script-row' }, h('span', { class: 'mono' }, x.id), h('span', null, x.title || ''), h('span', { class: 'muted' }, `${x.lines} ${plural(x.lines, 'реплика', 'реплики', 'реплик')}`)))),
      h('div', { class: 'links' }, sc.files.map((f) => h('button', { class: 'btn small', onclick: () => lbText(f.url, f.path) }, f.name)))) : null);
}

// одобрение черновика владельцем: смотреть, одобрить, попросить правки (lib/review.mjs, POST /api/review)
function reviewBox(rv, p) {
  const watch = rv.draft ? h('button', { class: 'btn small', title: 'черновик в просмотре сцен: заметка по месту в ролике ложится на сцену и время', onclick: () => CTX.go(`scenes/${p.episode}-film`) }, rv.draftFresh ? 'Смотреть черновик' : 'Смотреть старый черновик') : null;
  const decide = async (action) => {
    if (action === 'approve' && p.openOwnerNotes && !confirm(`По фильму открыто заметок: ${p.openOwnerNotes}. Всё равно одобрить черновик?`)) return;
    try {
      await api('POST', '/api/review', { ep: p.episode, action });
      toast(action === 'approve' ? 'Черновик одобрен: можно рисовать 4K' : 'Отмечено: нужны правки. Напишите заметки по месту в черновике', 'ok');
      R.prod = null; show('episode');
    } catch (e) { toast(`Не сохранилось: ${e.message}`, 'bad'); }
  };
  const can = rv.draftFresh && !rv.approved;
  return h('div', { class: 'review-box' },
    h('div', { class: 'row' }, watch,
      can ? h('button', { class: 'btn small primary', onclick: () => decide('approve') }, 'Одобрить черновик') : null,
      can && rv.state !== 'changes' ? h('button', { class: 'btn small', onclick: () => decide('changes') }, 'Нужны правки') : null),
    p.openOwnerNotes ? h('div', { class: 'muted step-det' }, `открытых заметок владельца по фильму: ${p.openOwnerNotes}`) : null,
    !rv.draftFresh && rv.pieces?.length ? h('div', { class: 'links' }, h('span', { class: 'muted' }, 'куски черновика:'),
      rv.pieces.map((x, i) => h('button', { class: 'btn small', title: `${x.name}, ${when(x.mtime)}`, onclick: () => CTX.lbVideo(x.url, `черновик, кусок ${i + 1}`) }, String(i + 1)))) : null);
}

// ------------------------------------------------------------------ Публикация: A/B/C, описание, теги, главы, проверка
function renderPublish() {
  const root = $('#tab-publish');
  const p = R.pub;
  if (!p) { root.replaceChildren(h('div', { class: 'empty' }, R.pubError ? `Не получил данные публикации: ${R.pubError}` : 'Загружаю публикацию...')); return; }
  const need = ['thumb-a.png', 'thumb-b.png', 'thumb-c.png', 'titles.json', 'description.md', 'tags.txt', 'chapters.txt'];
  // выбор фильма: тот же, что на вкладке «Эпизод» (R.ep), чтобы список выпуска пляжа открывался прямо здесь
  const epSel = (p.episodes || []).length > 1 ? h('select', { onchange: (e) => { R.ep = e.target.value; R.pub = null; R.prod = null; show('publish'); } }, p.episodes.map((x) => h('option', { value: x }, x))) : null;
  if (epSel) epSel.value = p.episode;
  const head = h('div', { class: 'board-bar' }, h('h2', null, 'Публикация'), epSel,
    h('span', { class: `chip ${p.ready ? 'ok' : p.present ? 'warn' : ''}` }, `готово ${p.present} из ${p.total}`),
    p.problems.length ? h('span', { class: 'chip bad' }, `замечаний ${p.problems.length}`) : null,
    h('span', { class: 'grow' }), h('span', { class: 'muted mono' }, p.dir));
  if (!p.exists) {
    fill(root, head, h('div', { class: 'empty' }, h('div', null, 'Папки publish ещё нет. Сессия производства положит туда:'),
      h('div', { class: 'mono', style: { marginTop: '8px' } }, need.join(', ')),
      h('div', { style: { marginTop: '8px' } }, 'Тогда здесь будут три пары обложка + название рядом, проверка требований YouTube и макет выдачи на компьютере и телефоне.')));
    return;
  }
  const ab = h('div', { class: 'ab-grid' }, p.variants.map((v) => h('div', { class: `ab ${v.ok ? 'ok' : 'bad'}` },
    h('div', { class: 'ab-head' }, h('b', null, `Вариант ${v.key.toUpperCase()}`), h('span', { class: 'grow' }), h('span', { class: `chip ${v.ok ? 'ok' : 'bad'}` }, v.ok ? 'в порядке' : 'есть замечания')),
    v.thumb ? h('img', { class: 'ab-thumb', src: v.thumb.url, alt: `обложка ${v.key}`, onclick: () => lbImage(v.thumb.url, `${v.thumb.name}: ${v.thumb.width}x${v.thumb.height}, ${fmtBytes(v.thumb.size)}`) })
      : h('div', { class: 'ab-thumb none' }, `нет thumb-${v.key}.png`),
    h('div', { class: 'ab-title' }, v.title ?? h('span', { class: 'dim' }, 'названия нет')),
    v.title ? h('div', { class: 'muted', style: { fontSize: '12px' } }, `${[...v.title].length} знаков`) : null,
    v.thumb ? h('div', { class: 'muted', style: { fontSize: '12px' } }, `${v.thumb.name}: ${v.thumb.width}x${v.thumb.height}, ${fmtBytes(v.thumb.size)}, ${String(v.thumb.type || '').toUpperCase()}`) : null,
    v.extra ? h('div', { class: 'ab-extra' }, Object.entries(v.extra).map(([k, x]) => h('span', { class: 'tag', title: k }, `${EXTRA_RU[k] || k}: ${x}`))) : null,
    h('ul', { class: 'checks' }, v.checks.map((c) => h('li', { class: c.ok ? 'ok' : c.warn ? 'warn' : 'bad' }, h('i', null, c.ok ? '✓' : c.warn ? '!' : '✕'), c.text))))));
  // макет выдачи YouTube
  const modeSeg = h('div', { class: 'seg' }, [['desktop', 'компьютер'], ['mobile', 'телефон']].map(([k, label]) => h('button', { class: R.ytMode === k ? 'on' : '', onclick: () => { R.ytMode = k; renderPublish(); } }, label)));
  const themeSeg = h('div', { class: 'seg' }, [['dark', 'тёмная'], ['light', 'светлая']].map(([k, label]) => h('button', { class: R.ytTheme === k ? 'on' : '', onclick: () => { R.ytTheme = k; renderPublish(); } }, label)));
  const durLabel = (() => { const d = R.prod?.master?.duration || R.prod?.planSeconds; if (!d) return '22:00'; const m = Math.floor(d / 60), s = Math.round(d % 60); return `${m}:${String(s).padStart(2, '0')}`; })();
  const ytCard = (v, i) => h('div', { class: 'yt-card' },
    h('div', { class: 'yt-thumb' }, v?.thumb ? h('img', { src: v.thumb.url, alt: '' }) : h('div', { class: `yt-ph ph${i % 5}` }), h('span', { class: 'yt-dur' }, v ? durLabel : ['8:41', '12:05', '15:32', '9:58', '21:17'][i % 5])),
    h('div', { class: 'yt-meta' }, h('div', { class: `yt-av ${v ? 'ours' : ''}` }, v ? 'M' : ''),
      h('div', { class: 'yt-text' },
        h('div', { class: 'yt-title' }, v ? (v.title || 'название не задано') : h('span', { class: 'yt-ph-line' })),
        h('div', { class: 'yt-ch' }, v ? `Maizen${R.ytMode === 'mobile' ? ' · 1,2 млн просмотров · 3 часа назад' : ''}` : h('span', { class: 'yt-ph-line short' })),
        R.ytMode === 'desktop' ? h('div', { class: 'yt-ch' }, v ? '1,2 млн просмотров · 3 часа назад' : '') : null),
      v ? h('span', { class: 'yt-tag' }, v.key.toUpperCase()) : null));
  const variants = p.variants;
  const grid = R.ytMode === 'desktop'
    ? h('div', { class: 'yt-desktop' }, [variants[0], null, variants[1], null, null, variants[2], null, null].map((v, i) => ytCard(v, i)))
    : h('div', { class: 'yt-phones' }, variants.map((v) => h('div', { class: 'yt-phone' }, h('div', { class: 'yt-phone-bar' }, `вариант ${v.key.toUpperCase()}`), ytCard(v, 0), ytCard(null, 1), ytCard(null, 2))));
  const preview = h('div', { class: 'panel', style: { marginTop: '14px' } },
    h('div', { class: 'q-head' }, h('h3', { style: { margin: 0 } }, 'Как это выглядит в YouTube'), h('span', { class: 'muted' }, 'макет выдачи: наши варианты среди других видео'), h('span', { class: 'grow' }), modeSeg, themeSeg),
    h('div', { class: `yt yt-${R.ytTheme} yt-mode-${R.ytMode}` }, grid),
    h('div', { class: 'muted', style: { fontSize: '12px', marginTop: '6px' } }, 'Серые карточки: соседние чужие видео. Размеры как в выдаче: на компьютере 4 колонки, название в 2 строки; на телефоне на всю ширину.'));
  const groups = new Map();
  for (const c of p.checks) { if (!groups.has(c.group)) groups.set(c.group, []); groups.get(c.group).push(c); }
  const checklist = h('div', { class: 'panel' }, h('h3', null, 'Требования YouTube'),
    [...groups].map(([g, list]) => h('div', { class: 'chk-group' }, h('div', { class: 'chk-g' }, g),
      h('ul', { class: 'checks' }, list.map((c) => h('li', { class: c.manual ? 'manual' : c.ok ? 'ok' : c.warn ? 'warn' : 'bad' }, h('i', null, c.manual ? '○' : c.ok ? '✓' : c.warn ? '!' : '✕'), c.text))))));
  const d = p.description, tg = p.tags, ch = p.chapters;
  fill(root, head, ab, preview,
    h('div', { class: 'pub-grid' },
      h('div', { class: 'panel' }, h('h3', null, 'Описание'), d ? [h('div', { class: 'muted', style: { fontSize: '12px', marginBottom: '6px' } }, `${d.bytes} байт, ${when(d.mtime)}`), h('pre', { class: 'desc' }, d.text)] : h('div', { class: 'muted' }, 'description.md ещё нет')),
      h('div', { class: 'pub-col' },
        h('div', { class: 'panel' }, h('h3', null, `Теги${tg ? ` (${tg.list.length})` : ''}`), tg ? h('div', { class: 'tags' }, tg.list.map((t) => h('span', { class: 'tag' }, t))) : h('div', { class: 'muted' }, 'tags.txt ещё нет')),
        h('div', { class: 'panel' }, h('h3', null, `Главы${ch ? ` (${ch.list.length})` : ''}`), ch ? h('div', { class: 'chapters' }, ch.list.map((c) => h('div', { class: 'chap' }, h('span', { class: 'mono' }, fmtChapter(c.t)), h('span', null, c.title)))) : h('div', { class: 'muted' }, 'chapters.txt ещё нет')),
        checklist,
        p.otherFiles?.length ? h('div', { class: 'panel' }, h('h3', null, 'Ещё в папке publish'), h('div', { class: 'links', style: { marginTop: 0 } }, p.otherFiles.map((f) => h('button', { class: 'btn small', title: `${f.path}, ${fmtBytes(f.size)}`, onclick: () => (/\.(png|jpe?g|webp|gif)$/i.test(f.name) ? lbImage(f.url, f.name) : lbText(f.url, f.name)) }, f.name)))) : null)));
}
const EXTRA_RU = { vidiqTitleScore: 'vidIQ название', vidiqThumbScore: 'vidIQ обложка', ctr: 'CTR', score: 'оценка' };
const fmtChapter = (t) => { const hh = Math.floor(t / 3600), m = Math.floor((t % 3600) / 60), s = t % 60; return hh ? `${hh}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}` : `${m}:${String(s).padStart(2, '0')}`; };

// ---- загрузки моделей: пауза и продолжение (studio/tools/pause-downloads.ps1: процессы замораживаются, скачанное остаётся)
function downloadsPanel() {
  const d = R.downloads;
  if (!d || !d.tool) return null;
  const busy = R.dlBusy;
  const act = async (action) => {
    if (action === 'suspend' && !confirm('Поставить загрузки моделей на паузу? Скачанное не пропадёт, процессы загрузки замрут до «Продолжить».')) return;
    R.dlBusy = true; renderMachine();
    try { const r = await api('POST', '/api/downloads', { action }); R.downloads = r; toast(action === 'suspend' ? 'Загрузки на паузе' : 'Загрузки продолжены', 'ok'); }
    catch (e) { toast(`Не вышло: ${e.message}`, 'bad'); }
    finally { R.dlBusy = false; renderMachine(); }
  };
  return h('div', { class: 'panel' }, h('h3', null, 'Загрузки моделей (D:\maizen-models)'),
    h('div', { class: 'dl-row' },
      d.paused ? statusMark('warning', `на паузе с ${when(d.since)}${d.pids.length ? `, процессов ${d.pids.length}` : ''}`) : d.jobs.length ? statusMark('good', `идут: ${d.jobs.length}`) : h('span', { class: 'muted' }, 'загрузок сейчас нет'),
      h('span', { class: 'grow' }),
      d.paused ? h('button', { class: 'btn small primary', disabled: busy, onclick: () => act('resume') }, busy ? 'жду...' : 'Продолжить загрузки')
        : h('button', { class: 'btn small', disabled: busy || !d.jobs.length, title: d.jobs.length ? 'заморозить загрузки и установки, чтобы освободить сеть и диск' : 'загрузок нет', onclick: () => act('suspend') }, busy ? 'жду...' : 'Пауза загрузок')),
    d.jobs.length ? h('div', { class: 'muted', style: { fontSize: '12px', marginTop: '6px' } }, d.jobs.map((j) => `${j.title} (pid ${j.pid})`).join(', ')) : null,
    h('div', { class: 'dim', style: { fontSize: '11.5px', marginTop: '6px' } }, 'то же из консоли: pwsh -File studio\tools\pause-downloads.ps1 suspend | resume | status'));
}
