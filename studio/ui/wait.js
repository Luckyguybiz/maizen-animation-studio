// Вкладка «Ждёт тебя» студии (просьба владельца 26.11.2026): первая, со счётчиком на ярлыке; только то, что ждёт решения
// или действия владельца, по одному пункту, крупно, с кнопкой — черновик выпуска целиком (смотрится и одобряется на сайте
// проверки), монтаж выпуска на одобрение, его собственные дела (пополнить счёт OpenAI, разрешить автозапуск студии).
// Пусто — «Сейчас от вас ничего не нужно, следующее: … около ЧЧ:ММ». Ничего поштучного и технического.
// Данные: /api/releases (studio/lib/releases.mjs waitingFor).
import { h } from './util.js';

const V = { root: null, data: null, at: 0 };

/** число пунктов для ярлыка вкладки (app.js renderBadges) */
export const count = () => V.data?.waiting?.count || 0;

export function load(onDone) {
  if (Date.now() - V.at < 15000) return;
  V.at = Date.now();
  fetch('/api/releases').then((r) => (r.ok ? r.json() : null)).then((x) => { if (x) { V.data = x; render(); onDone?.(); } }).catch(() => {});
}

function render() {
  if (!V.root || !V.data) return;
  const w = V.data.waiting || { items: [], count: 0 }, rels = V.data.releases || [];
  const item = (x) => h('article', { class: `wait-card ${x.kind}` },
    h('div', { class: 'wait-card-t' }, x.title),
    x.sub ? h('div', { class: 'muted' }, x.sub) : null,
    x.kind === 'draft' ? h('a', { class: 'btn wait-go', href: `/review/#r=${encodeURIComponent(x.ep)}&draft=1`, target: '_blank', rel: 'noopener' }, x.button || 'Смотреть') : null,
    x.kind === 'montage' ? h('a', { class: 'btn wait-go', href: `/review/#r=${encodeURIComponent(x.ep)}`, target: '_blank', rel: 'noopener' }, x.button || 'Смотреть') : null);
  V.root.replaceChildren(h('div', { class: 'wait-tab' },
    h('h1', null, w.count ? 'Ждёт вас' : 'Сейчас от вас ничего не нужно'),
    w.count ? h('div', { class: 'wait-cards' }, ...w.items.map(item)) : h('div', { class: 'wait-next' }, w.next ? `Следующее: ${w.next}.` : 'Когда что-то будет готово, оно появится здесь.'),
    h('div', { class: 'wait-rels' }, ...rels.map((r) => h('div', null, h('b', null, r.title), ` — готов на ${r.percent}%. `, h('span', { class: 'muted' }, r.left))))));
}

export function show(root, onCount) {
  V.root = root;
  render();
  load(onCount);
}
