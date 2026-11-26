// Вкладка «Скорость» (цель ночи 26.11.2026: каждая доработка ускоряет работу; видно, что ускоряет и что тормозит).
// Данные: /api/speed?hours=N (studio/lib/speed.mjs): правки от «написана» до «передана», «исправлена» и до перерисованного
// ролика; очередь видеокарты (работа и ожидание по видам задач); решения по сценам; где ждём дольше всего.
import { h } from './util.js';

const V = { root: null, hours: 24, data: null, at: 0, loading: false, error: null };
const m = (x) => (x == null ? '—' : x < 90 ? `${Math.round(x)} мин` : `${(x / 60).toFixed(1)} ч`);
// цели владельца (план ночи 26.11.2026): правка до исправленной сцены на сайте не дольше 30 минут
const GOAL_FIX = 30;

function kpi(title, value, sub, bad) {
  return h('div', { class: `speed-kpi${bad ? ' bad' : ''}` }, h('div', { class: 'speed-kpi-v' }, value), h('div', { class: 'speed-kpi-t' }, title), sub ? h('div', { class: 'speed-kpi-s' }, sub) : null);
}

function render() {
  if (!V.root) return;
  const r = V.data;
  const head = h('div', { class: 'speed-head' },
    h('b', null, 'Скорость'),
    h('span', { class: 'muted' }, ' что ускоряет и что тормозит: правки, очередь, решения'),
    h('span', { class: 'grow' }),
    ...[6, 24, 72].map((x) => h('button', { class: `btn small${V.hours === x ? '' : ' ghost'}`, onclick: () => { V.hours = x; V.at = 0; load(); } }, x === 72 ? '3 дня' : `${x} ч`)));
  if (!r) { V.root.replaceChildren(head, h('div', { class: 'muted speed-pad' }, V.error ? `Не загрузилось: ${V.error}` : 'Считаю...')); return; }
  const n = r.notes, q = r.queue, d = r.decisions;
  const kpis = h('div', { class: 'speed-kpis' },
    kpi('правка до «исправлено»', m(n.total), `у 90% не дольше ${m(n.totalP90)}; цель ${GOAL_FIX} мин`, n.total != null && n.total > GOAL_FIX),
    kpi('правка до перерисованного ролика', m(n.toVideo), 'первый успешный рендер сцены после исправления', n.toVideo != null && n.toVideo > GOAL_FIX),
    kpi('до передачи исполнителю', m(n.toHanded), 'пачка правок закрывается сама или кнопкой', n.toHanded != null && n.toHanded > 10),
    kpi('правок', String(n.count), `владелец ${n.owner}, менеджер ${n.manager}; исправлено ${n.fixed}; вернулись ${n.reopened}`),
    kpi('очередь: работа / ожидание', `${m(q.runMin)} / ${m(q.waitMin)}`, `задач ${q.count}, сбоев ${q.fails}`, q.waitMin > q.runMin),
    kpi('решения по сценам', `${d.approved} / ${d.changes}`, 'одобрено / нужны правки'),
    r.fails?.n ? kpi('падение перерисовки: хозяин узнал через', m(r.fails.toldMin), `падений ${r.fails.n}, узнал ${r.fails.told}${r.fails.waiting ? `, ещё не узнал ${r.fails.waiting} (дольше всего ${r.fails.oldestUntoldMin} мин)` : ''}; строка «ТЕБЕ ПЕРЕДАНО» в его командах`, r.fails.waiting > 0) : null,
    r.limit ? kpi('лимит подписки за неделю', `${r.limit.used}% / ${r.limit.week}%`, `лимита / прошедшей недели; к сбросу в этом темпе ${r.limit.projected ?? '—'}%${r.limit.mode === 'production' ? '; ТОЛЬКО ПРОИЗВОДСТВО' : ''}${r.limit.ageMin > 360 ? `; показание ${Math.round(r.limit.ageMin / 60)} ч назад` : ''}`, r.limit.mode !== 'ok') : null,
    r.perScene ? kpi('правок людей на нарисованную сцену', r.perScene.perDrawn == null ? '—' : String(r.perScene.perDrawn), `нарисовано сцен ${r.perScene.drawn}; на сцену с правками ${r.perScene.perNoted ?? '—'}; цель ≤0,5`, r.perScene.perDrawn != null && r.perScene.perDrawn > 0.5) : null,
    r.manual ? kpi('ручных задач аниматоров', String(r.manual.byHand), `рендеров руками ${r.manual.renderByHand}; сами студией ${r.manual.auto}`, r.manual.byHand > r.manual.auto) : null,
    r.decisionWait?.n ? kpi('ожидание решения по сцене', m(r.decisionWait.median), `от проверенного листа до решения; у 90% не дольше ${m(r.decisionWait.p90)}; решений ${r.decisionWait.n}`, r.decisionWait.median > 60) : null,
    r.softMarks && r.softMarks.commits != null ? kpi('правки софта со строкой до/после', `${r.softMarks.marked} / ${r.softMarks.commits}`, 'node studio/bin/speed.mjs mark --what … --before … --after … --commit SHA; цель — все', r.softMarks.marked < r.softMarks.commits) : null,
    r.seen?.known ? kpi('правки к прежней версии ролика', `${r.seen.old} / ${r.seen.known}`, `автор смотрел уже перерисованную версию (цель 0); «исправлено, ролик рисуется» ${r.seen.pending}`, r.seen.old > 0) : null,
    r.fits && (r.fits.runs || r.fits.failed || r.fits.reapproved) ? kpi('подгонка сцен по дублям', `${r.fits.carried} / ${r.fits.runs}`, `одобрение сохранено само / подгонок студии; постановка изменилась ${r.fits.refused}, не собралось ${r.fits.failed}; повторных одобрений после дублей ${r.fits.reapproved} (цель 0); медиана ${r.fits.sec ?? '—'} с`, r.fits.reapproved > 0 || r.fits.failed > 0) : null,
    r.marks?.marks ? kpi('точность модели (отметки аниматоров)', `${Math.round(100 * Object.values(r.marks.byClass).reduce((a, v) => a + v.tp, 0) / Math.max(1, Object.values(r.marks.byClass).reduce((a, v) => a + v.n, 0)))}%`, Object.entries(r.marks.byClass).filter(([, v]) => v.n).map(([k, v]) => `${k} ${Math.round(v.precision * 100)}%/${v.n}${v.muted ? ' приглушён' : ''}`).join(', '), Object.values(r.marks.byClass).reduce((a, v) => a + v.tp, 0) < 0.7 * Object.values(r.marks.byClass).reduce((a, v) => a + v.n, 0)) : null,
    r.marks?.checks ? kpi('разметка листа аниматором', m(r.marks.markMin), `от отчёта модели до записанной проверки, листов ${r.marks.checks}; цель 3 мин`, r.marks.markMin > 3) : null,
    r.ai?.length ? kpi('модель ловит правок владельца', `${r.ai[0].recall}%`, `${r.ai[0].model}: ${r.ai[0].caught} из ${r.ai[0].answered} кадров правок; находок на кадр ${r.ai[0].issuesPerFrame}; ложные тревоги: ${r.ai[0].falseAlarms ?? 'нет одобренных сцен для замера'}`, r.ai[0].recall < 80) : null,
    r.renders ? kpi('рендер: планы из кэша', r.renders.cacheShare == null ? '—' : `${r.renders.cacheShare}%`, `прогонов ${r.renders.runs}, всего ${m(r.renders.totalMin)}; ${r.renders.msPerFrame ?? '—'} мс на нарисованный кадр`, r.renders.cacheShare != null && r.renders.cacheShare < 90) : null,
    r.renders ? kpi('звук сведён заново / из кэша', `${r.renders.soundMixed} / ${r.renders.soundCached}`, `на звук ушло ${m((r.renders.phases.find((x) => x.phase === 'звук') || {}).min)}`, r.renders.soundMixed > r.renders.soundCached) : null);
  const phases = r.renders?.phases?.length ? h('div', { class: 'speed-list' }, h('div', { class: 'speed-list-t' }, 'Где уходит время рендера (сумма по прогонам)'),
    h('table', { class: 'speed-table' }, h('tbody', null, ...r.renders.phases.map((x) => h('tr', null, h('td', null, x.phase), h('td', null, m(x.min))))))) : null;
  const stages = h('table', { class: 'speed-table' },
    h('thead', null, h('tr', null, ...['вид задачи', 'задач', 'работа', 'ожидание', 'медиана ожидания', 'сбои'].map((x) => h('th', null, x)))),
    h('tbody', null, ...q.stages.map((s) => h('tr', null, h('td', null, s.stage), h('td', null, String(s.count)), h('td', null, m(s.runMin)), h('td', { class: s.waitMin > s.runMin ? 'warn' : '' }, m(s.waitMin)), h('td', null, m(s.medianWait)), h('td', { class: s.fails ? 'warn' : '' }, String(s.fails))))));
  const list = (title, items, fmt) => h('div', { class: 'speed-list' }, h('div', { class: 'speed-list-t' }, title), items.length ? h('ol', null, ...items.map((x) => h('li', null, fmt(x)))) : h('div', { class: 'muted' }, 'нет'));
  V.root.replaceChildren(head,
    h('div', { class: 'muted speed-pad' }, `за ${r.hours} ч, с ${new Date(r.since).toLocaleString('ru-RU')}; посчитано ${new Date(r.now).toLocaleTimeString('ru-RU')}`),
    kpis,
    h('div', { class: 'speed-cols' },
      h('div', null, h('div', { class: 'speed-list-t' }, 'Очередь видеокарты по видам задач'), stages, phases,
        list('Дольше всего ждали в очереди', q.longestWaits, (x) => `${x.label}: ${m(x.min)}${x.session ? ` («${x.session}»)` : ''}`)),
      h('div', null,
        list('Правки без исполнителя (ждут передачи)', n.waitingHand, (x) => `#${x.id} ${x.scene || ''}: ${m(x.min)}`),
        list('Дольше всего в работе', n.longWork, (x) => `#${x.id} ${x.scene || ''}: ${m(x.min)}${x.who ? ` (${x.who})` : ''}`),
        list('Больше всего правок (сцена ставится хуже всего)', n.scenes, (x) => `${x.scene}: ${x.n}`),
        list('Сцены, вернувшиеся с «нужны правки»', d.scenes, (x) => `${x.scene}: ${x.changes}`),
        list('Правки софта: до → после', r.softMarks?.marks || [], (x) => `${x.what}: ${x.before ? `${x.before} → ` : ''}${x.after}${x.commit ? ` (${x.commit})` : ''}`),
        list('Правки софта без строки до/после', r.softMarks?.unmarked || [], (x) => `${x.commit} ${x.subject}`))));
}

function load() {
  if (V.loading) return;
  V.loading = true;
  fetch(`/api/speed?hours=${V.hours}`).then((r) => (r.ok ? r.json() : Promise.reject(new Error(`код ${r.status}`))))
    .then((x) => { V.data = x; V.error = null; V.at = Date.now(); }).catch((e) => { V.error = e.message; })
    .finally(() => { V.loading = false; render(); });
}

export function show(root) {
  V.root = root;
  render();
  if (Date.now() - V.at > 60000) load();
}
