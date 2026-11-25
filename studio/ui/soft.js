// Блок «Софт: что чинится» во вкладке «Заметки»: общие ошибки, причину которых сессия «Инженер студии» чинит в движке,
// инструментах и студии, чтобы они не повторялись (studio/ENGINEER.md). Данные: GET /api/soft (lib/soft.mjs);
// обновляется по событиям notes и soft. Класс заметки ставит ИИ сторожа (ai-watch), общей её помечают сессии:
// node studio/bin/notes.mjs engine <id> --why "...".
import { h, fill, when, api, STATUS, STATUS_COLOR } from './util.js';

const KEY = 'studio-soft-open';
const V = { el: null, data: null, timer: null, onPick: null, onNames: null, open: localStorage.getItem(KEY) !== '0', showSug: false };
const SOFT_COLOR = { open: '#f2b54b', in_progress: '#5ea8ff', fixed: '#5fca6b', verified: '#7d8796' };

/** элемент блока (один на страницу); onPick(id): показать заметку на доске; onNames(): имена классов пришли, перерисовать метки карточек */
export function block(onPick, onNames) {
  V.onPick = onPick; V.onNames = onNames;
  if (!V.el) V.el = h('section', { class: 'soft' });
  if (!V.data) refresh(0); else render();
  return V.el;
}
/** перечитать очередь (после правки заметок или статуса класса) */
export function refresh(delay = 400) {
  if (!V.el) return;
  clearTimeout(V.timer);
  V.timer = setTimeout(load, delay);
}
async function load() {
  const hadNames = !!V.data?.classes;
  try { V.data = await api('GET', '/api/soft'); } catch (e) { V.data = { error: e.message }; }
  render();
  if (!hadNames && V.data?.classes) V.onNames?.();
}

const clsName = (id) => V.data?.classes?.[id]?.name || id;
/** метка класса на карточке заметки: «Софт: класс» (помечена общей) или «ИИ: класс, может повториться» (предложение) */
export function chip(n) {
  const g = n.soft?.general, s = n.soft?.guess;
  if (g) return h('span', { class: 'tag soft-g', title: `общая ошибка, в очереди «Софт»${g.why ? `: ${g.why}` : ''}${g.by ? ` (${g.by})` : ''}` }, `Софт: ${clsName(g.cls)}`);
  if (s) return h('span', { class: `tag soft-s${s.recur ? ' recur' : ''}`, title: `${s.by || 'ИИ'} предлагает класс${s.why ? `: ${s.why}` : ''}` }, `${s.by || 'ИИ'}: ${clsName(s.cls)}${s.recur ? ', может повториться' : ''}`);
  return null;
}

function noteChip(n, kind) {
  return h('button', {
    class: `soft-note ${kind}`, style: { borderColor: STATUS_COLOR[n.status] || '' },
    title: `#${n.id} ${STATUS[n.status] || n.status}${n.scene ? `, ${n.scene}` : ''}: ${n.text}${n.why ? `\n${kind === 'sug' ? (n.guessBy || 'ИИ') : `почему общая${n.markedBy ? ` (${n.markedBy})` : ''}`}: ${n.why}` : ''}`,
    onclick: () => V.onPick?.(n.id),
  }, `#${n.id}`);
}

function head(items) {
  const marked = items ? items.reduce((s, it) => s + it.notes.length, 0) : 0;
  const working = items ? items.filter((it) => it.status === 'in_progress').length : 0;
  return h('div', { class: 'soft-head', onclick: () => { V.open = !V.open; localStorage.setItem(KEY, V.open ? '1' : '0'); render(); } },
    h('span', { class: 'soft-arrow' }, V.open ? '▾' : '▸'),
    h('h3', null, 'Софт: что чинится'),
    items ? h('span', { class: 'muted' }, `общих заметок ${marked}${working ? `, чинится классов ${working}` : ''}`) : null,
    h('span', { class: 'grow' }),
    h('span', { class: 'muted soft-hint' }, 'общие ошибки: причину чинит «Инженер студии» в движке и инструментах, чтобы они не повторялись'));
}

function render() {
  if (!V.el) return;
  const d = V.data;
  if (!d) return fill(V.el, head(null), h('div', { class: 'muted soft-body' }, 'загружаю…'));
  if (d.error) return fill(V.el, head(null), h('div', { class: 'muted soft-body' }, `не загрузилось: ${d.error}`));
  const items = d.items || [];
  if (!V.open) return fill(V.el, head(items));
  const queue = items.filter((it) => it.notes.length || it.status !== 'open');
  const sug = items.filter((it) => it.suggested.length && !it.notes.length && it.status === 'open');
  const sugCount = items.reduce((s, it) => s + it.suggested.length, 0);
  const st = d.stats || { classes: [] };
  const table = queue.length
    ? h('table', { class: 'soft-table' },
      h('thead', null, h('tr', null, ['Класс', 'Статус', 'Заметки', 'Ловит (правило)', 'Урок', 'Инженер'].map((x) => h('th', null, x)))),
      h('tbody', null, queue.map((it) => h('tr', null,
        h('td', null, h('b', null, it.name)),
        h('td', null, h('span', { class: 'soft-st', style: { color: SOFT_COLOR[it.status] } }, it.statusRu || it.status)),
        h('td', { class: 'soft-notes' }, it.notes.map((n) => noteChip(n, 'gen')),
          it.suggested.length ? h('span', { class: 'muted soft-more', title: 'ИИ предлагает ещё (может повториться, никто не пометил)' }, `+${it.suggested.length} предлагает ИИ`) : null),
        h('td', { class: 'soft-rule' }, it.rule || h('span', { class: 'muted' }, 'нет: ловится глазами')),
        h('td', { class: 'soft-lesson' }, it.lesson ? `«${it.lesson}»` : h('span', { class: 'muted' }, 'ещё нет')),
        h('td', { class: 'soft-eng' }, [it.msg, it.commit ? `коммит ${it.commit}` : ''].filter(Boolean).join('; ') || h('span', { class: 'muted' }, '—'),
          it.updated ? h('div', { class: 'muted' }, when(it.updated)) : null)))))
    : h('div', { class: 'muted soft-empty' }, 'Общих заметок пока нет. Сессия помечает заметку общей, если её причина может повториться: node studio/bin/notes.mjs engine <id> --why "почему".');
  const sugBlock = sugCount
    ? h('div', { class: 'soft-sug' },
      h('button', { class: 'btn small ghost', onclick: () => { V.showSug = !V.showSug; render(); } }, `${V.showSug ? '▾' : '▸'} ИИ предлагает: может повториться, никто не пометил (${sugCount})`),
      V.showSug ? h('div', { class: 'soft-sug-list' }, [...queue.filter((it) => it.suggested.length), ...sug].map((it) => h('div', null, h('b', null, `${it.name}: `), it.suggested.map((n) => noteChip(n, 'sug'))))) : null)
    : null;
  const top = st.classes.slice(0, 8);
  const freq = top.length
    ? h('div', { class: 'soft-freq muted' }, 'Чаще всего в заметках: ', top.map((r, i) => h('span', { title: `всего ${r.total}, открыто ${r.open}, может повториться ${r.recur}, помечено общими ${r.general}` }, `${i ? ', ' : ''}${r.name} ${r.total}`)),
      st.unclassified ? ` (без класса ${st.unclassified})` : '')
    : null;
  // как учатся модели студии: последний замер разметчика заметок и критика кадров (learn.mjs eval)
  const L = d.learn;
  const learn = L
    ? h('div', { class: 'soft-freq muted', title: `замер ${when(L.time)}; проверочных меток заметок ${L.gold}. Подробно: node studio/bin/learn.mjs eval` },
      'ИИ студии учится на правках: ',
      `класс заметки верен по словам ${L.words ? `${L.words.cls} из ${L.words.n}` : 'нет замера'}`,
      L.model ? `, ИИ ${L.model.cls} из ${L.model.n}` : ', ИИ ещё не размечал',
      `; проверка кадров: находок ${L.critic.finds}, настоящих ${L.critic.real}, ложных ${L.critic.false}, не сверено ${L.critic.open}`,
      L.critic.run ? `; на проверочных кадрах видит ${L.critic.run.hit} из ${L.critic.run.pos} ошибок, ложно ${L.critic.run.falseAlarm} из ${L.critic.run.neg}` : '',
      L.fewShot || L.hints ? `; прошлые случаи в подсказках: ${[L.fewShot ? 'заметки' : '', L.hints ? 'кадры' : ''].filter(Boolean).join(', ')}` : '')
    : null;
  fill(V.el, head(items), h('div', { class: 'soft-body' }, table, sugBlock, freq, learn));
}
