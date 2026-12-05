// Вкладка «Стили / v2»: переключение версий движка (v1 Классика <-> v2 Шейдеры Blender/Ligabka)
// и отдельный раздел выбора текстур-паков для каждого эпизода.
import { h, fill, api, toast } from './util.js';

let rootEl = null;
let state = null;
let selectedEp = 'ep6-prison';
let busy = false;

async function refresh() {
  try {
    state = await api('GET', '/api/styles');
    if (state.episodes.length && !state.episodes.some((e) => e.ep === selectedEp)) {
      selectedEp = state.episodes.find((e) => e.ep === 'ep6-prison')?.ep || state.episodes[0].ep;
    }
    render();
  } catch (e) {
    if (rootEl) rootEl.replaceChildren(h('div', { class: 'empty' }, `Не удалось загрузить стили: ${e.message}`));
  }
}

async function applyStyle(ep, patch, rebuild = false) {
  if (busy) return;
  busy = true;
  render();
  try {
    toast(rebuild ? `Пересобираю мир ${ep} под новые текстуры...` : `Переключаю стиль ${ep}...`, 'info');
    const r = await api('POST', '/api/styles', { ep, ...patch, rebuild });
    state = r.styles;
    toast(rebuild ? `Готово! Мир ${ep} пересобран (${r.applied.engine} / ${r.applied.pack}).` : `Стиль ${ep}: ${r.applied.engine} / ${r.applied.pack} применён!`, 'ok');
  } catch (e) {
    toast(`Ошибка переключения стиля: ${e.message}`, 'bad');
  } finally {
    busy = false;
    render();
  }
}

function render() {
  if (!rootEl || !state) return;
  const cur = state.episodes.find((e) => e.ep === selectedEp) || state.episodes[0];

  const epSel = h('select', {
    class: 'sty-ep-sel',
    onchange: (e) => { selectedEp = e.target.value; render(); },
  }, state.episodes.map((e) => h('option', { value: e.ep, selected: e.ep === selectedEp }, `${e.ep} (${e.engine} · ${e.pack})`)));

  const header = h('div', { class: 'sv-head' },
    h('h2', null, 'Стили движка и текстур-паки'),
    h('span', { class: 'meta' }, 'Переключение между классическим v1 (Takuto) и кино-шейдерами v2 (Ligabka / Blender)'),
    h('span', { class: 'grow' }),
    h('label', { class: 'muted', style: { display: 'flex', alignItems: 'center', gap: '8px' } }, 'Эпизод:', epSel),
  );

  // 1. Версия движка (v1 / v2)
  const engineCards = state.engines.map((eng) => {
    const active = cur?.engine === eng.id;
    return h('div', { class: `panel sty-card ${active ? 'sty-on' : ''}` },
      h('div', { class: 'sty-card-head' },
        h('b', null, eng.name),
        h('span', { class: `chip ${active ? 'ok' : 'info'}` }, active ? `Активен · ${eng.id}` : eng.badge),
      ),
      h('p', { class: 'muted', style: { margin: '6px 0 10px', fontSize: '13px' } }, eng.desc),
      h('div', { class: 'chips', style: { marginBottom: '12px' } }, eng.features.map((f) => h('span', { class: 'tag' }, f))),
      h('div', { style: { display: 'flex', gap: '8px', alignItems: 'center' } },
        h('button', {
          class: `btn ${active ? '' : 'primary'}`,
          disabled: busy || !cur,
          onclick: () => applyStyle(cur.ep, { engine: eng.id }, false),
        }, active ? `Уже включён (${eng.id})` : `Переключить ${cur?.ep || ''} на ${eng.id}`),
        h('span', { class: 'muted', style: { fontSize: '12px' } }, 'Применяется мгновенно (также работает живой тумблер v1/v2 во вкладке «Вживую»)'),
      ),
    );
  });

  // 2. Раздел текстур-паков
  const packCards = state.packs.map((pk) => {
    const active = cur?.pack === pk.id;
    return h('div', { class: `panel sty-card ${active ? 'sty-on' : ''}` },
      h('div', { class: 'sty-card-head' },
        h('b', null, pk.name),
        h('span', { class: `chip ${active ? 'ok' : ''}` }, active ? 'Выбран' : `${pk.resolution}×${pk.resolution}`),
      ),
      h('p', { class: 'muted', style: { margin: '6px 0 10px', fontSize: '12.5px' } }, pk.desc),
      h('div', { class: 'sty-tiles' }, pk.previews.map((pr) =>
        h('img', { src: pr.url, alt: pr.tile, title: pr.tile }),
      )),
      h('div', { style: { display: 'flex', gap: '8px', alignItems: 'center', marginTop: '12px' } },
        h('button', {
          class: `btn ${active ? '' : 'primary'} small`,
          disabled: busy || !cur || !pk.ready || !cur.world,
          onclick: () => applyStyle(cur.ep, { pack: pk.id }, true),
        }, busy ? 'Пересборка...' : active ? 'Пересобрать мир с этим паком' : `Применить «${pk.id}» и пересобрать мир`),
        !cur?.world ? h('span', { class: 'muted', style: { fontSize: '11.5px' } }, 'нет world/*.json') : null,
      ),
    );
  });

  const epTable = h('div', { class: 'panel', style: { marginTop: '16px' } },
    h('h3', null, 'Сводка по эпизодам'),
    h('div', { class: 'sty-ep-list' }, state.episodes.map((e) =>
      h('div', { class: `sty-ep-row ${e.ep === selectedEp ? 'on' : ''}`, onclick: () => { selectedEp = e.ep; render(); } },
        h('b', null, e.ep),
        h('span', { class: `chip ${e.engine === 'v2' ? 'ok' : 'info'}` }, `движок ${e.engine}`),
        h('span', { class: 'chip' }, `текстуры: ${e.pack}`),
        h('span', { class: 'muted mono', style: { fontSize: '12px' } }, e.hasLib ? `lib: ${e.libEngine || '?'}` : 'lib не собран'),
      ),
    )),
    h('p', { class: 'muted', style: { margin: '10px 0 0', fontSize: '12.5px' } },
      'Свой текстур-пак (Bare Bones, Faithful 32×32, любой ресурс-пак Minecraft): просто положи PNG-блоки в папку ',
      h('code', { class: 'mono' }, `${state.packsFolder}/<имя_пака>/block/`),
      ' — он автоматически появится здесь и сможет собирать атлас (32×32 и 64×64 сжимаются автоматически).',
    ),
  );

  fill(rootEl, [
    header,
    h('h3', { style: { marginTop: '14px' } }, '1. Версия движка (рендер и шейдеры)'),
    h('div', { class: 'sty-grid-2' }, engineCards),
    h('h3', { style: { marginTop: '20px' } }, '2. Текстур-паки блоков'),
    h('div', { class: 'sty-grid-3' }, packCards),
    epTable,
  ]);
}

export function show(el) {
  rootEl = el;
  if (!state) {
    rootEl.replaceChildren(h('div', { class: 'empty' }, 'Загружаю стили движка и текстур-паки...'));
  }
  refresh();
}
