// Проверка пути правки (studio/lib/noteflow.mjs, пачка в lib/notes.mjs): node studio/tools/noteflow_test.mjs
// Файлы студии не трогает: работает на своём списке правок.
import assert from 'node:assert/strict';
import * as N from '../lib/notes.mjs';
import * as F from '../lib/noteflow.mjs';

const T0 = Date.parse('2026-11-26T10:00:00Z'), min = 60000, iso = (ms) => new Date(ms).toISOString();
const note = (id, at, more = {}) => ({ id, created: iso(at), updated: iso(at), author: 'owner', scene: 'ep2-beach/part3', time: 5, text: `правка ${id}`, status: 'open', ...more });
const HOUR = 3600000;
const ctx = { lastSeen: { 'Ночь: пляж, правки': 100 * HOUR, 'Ночь: пляж, новые сцены': 100 * HOUR - 60000, 'Анимация параллельно с сессией': 100 * HOUR - 30000 }, filmTitle: (f) => ({ 'ep2-beach': 'Пляж', episode1: 'Эпизод 1' }[f] || f) };

// --- пачка: пока автор пишет, правки ждут; через три минуты пачка закрыта
let notes = [note(1, T0), note(2, T0 + 1 * min), note(3, T0 + 2 * min)];
let now = T0 + 3 * min;
assert.deepEqual(N.settling(notes, now).map((b) => b.ids), [[1, 2, 3]]);
assert.equal(F.dispatch(notes, ctx, now).length, 0, 'пока пачка пишется, правки не раздаются');
let h = F.humanStatus(notes[0], { notes }, now);
assert.equal(h.kind, 'writing'); assert.equal(h.time, T0 + 5 * min); assert.match(F.humanText(h), /^Принята\. Ещё пишете: ждём, пока закончите \(до \d\d:\d\d\)/);

// --- кнопка «Я закончил правки»: пачка закрывается сразу и правки раздаются
assert.deepEqual(N.settleBatch(notes, { author: 'manager', by: 'Аким' }, null, now), [], 'чужую пачку кнопка не закрывает');
assert.deepEqual(N.settleBatch(notes, { author: 'owner' }, 'ep2-beach', now), ['1', '2', '3']);
assert.equal(N.settling(notes, now).length, 0);
let sent = F.dispatch(notes, ctx, now);
assert.equal(sent.length, 3);
assert.equal(notes[0].assigned.session, 'Ночь: пляж, правки', 'сцена part3 в зоне этой сессии, и она работала последней');
assert.equal(notes[0].assigned.role, 'animator');
h = F.humanStatus(notes[0], { notes }, now);
assert.equal(h.kind, 'sent'); assert.match(F.humanText(h, now), /^Передана в \d\d:\d\d: Пляж, части 1-9 \(аниматор\)\. Вместе с #2, #3 \(сцена part3\): поправят одним заходом$/);
assert.deepEqual(notes[1].assigned.with, [1, 3], 'правки одной сцены, переданные разом, знают друг о друге');
assert.equal(F.dispatch(notes, ctx, now + min).length, 0, 'второй раз та же правка не раздаётся');
// после закрытой пачки новая правка начинает новую пачку, старые в неё не входят
notes.push(note(4, now + 30000));
assert.deepEqual(N.settling(notes, now + min).map((b) => b.ids), [[4]]);

// --- сессия-хозяин узнаёт о переданных правках один раз
assert.deepEqual(F.untold(notes, 'Ночь: пляж, правки', now).map((n) => n.id), [1, 2, 3]);
for (const n of F.untold(notes, 'Ночь: пляж, правки', now)) n.assigned.told = iso(now);
assert.equal(F.untold(notes, 'Ночь: пляж, правки', now).length, 0);
assert.equal(F.untold(notes, 'Монтажёр', now).length, 0);

// --- дальше по пути: в работе, исправлено и перерисовывается, готово
notes[0].status = 'in_progress'; notes[0].history = [{ time: iso(now + 2 * min), author: 'agent', from: 'open', status: 'in_progress' }];
h = F.humanStatus(notes[0], { notes }, now + 3 * min);
assert.equal(h.kind, 'working'); assert.match(F.humanText(h, now + 3 * min), /^В работе: Пляж, части 1-9 \(аниматор\) \(начата в \d\d:\d\d\), ≈ 14 мин$/, 'сколько ещё: обычное время правки (15 мин без истории) от начала');
assert.equal(F.typicalFix([{ history: [{ time: iso(T0), status: 'in_progress' }, { time: iso(T0 + 40 * min), status: 'fixed' }] }]), 40 * min);
assert.match(F.humanText(h, now + 26 * 3600000), /\(начата вчера в \d\d:\d\d\), идёт дольше обычного$/, 'вчерашнее время названо со словом «вчера»');
assert.match(F.humanText(h, now + 20 * min), /, вот-вот$/, 'чуть дольше обычного: вот-вот');
assert.match(F.humanText(h, now + 80 * 3600000), /\(начата \d\d\.\d\d в \d\d:\d\d\), идёт дольше обычного$/);
notes[0].status = 'fixed'; notes[0].history.push({ time: iso(now + 10 * min), author: 'agent', from: 'in_progress', status: 'fixed' });
const old = { mtime: now - 60 * min, url: '/x.mp4' };
h = F.humanStatus(notes[0], { notes, videoOf: () => old, etaOf: () => now + 25 * min }, now + 11 * min);
assert.equal(h.kind, 'rendering'); assert.equal(h.time, now + 25 * min); assert.match(F.humanText(h), /будет в ролике около \d\d:\d\d$/);
h = F.humanStatus(notes[0], { notes, videoOf: () => old, etaOf: () => null }, now + 11 * min);
assert.equal(h.kind, 'fixed');
h = F.humanStatus(notes[0], { notes, videoOf: () => ({ mtime: now + 20 * min, url: '/x.mp4' }) }, now + 21 * min);
assert.equal(h.kind, 'ready'); assert.deepEqual(h.link, { scene: 'ep2-beach/part3', time: 5 });
notes[0].status = 'verified';
assert.equal(F.humanStatus(notes[0], { notes }, now).kind, 'verified');

// --- «Не исправлено»: правка возвращена в работу и передаётся заново
notes[1].status = 'fixed'; notes[1].history = [{ time: iso(now + 5 * min), author: 'agent', status: 'fixed' }];
notes[1].status = 'open'; notes[1].history.push({ time: iso(now + 40 * min), author: 'owner', from: 'fixed', status: 'open' });
sent = F.dispatch(notes, ctx, now + 41 * min);
assert.deepEqual(sent.map((x) => x.note.id), [2, 4], 'возвращённая правка и правка 4, чья пачка за это время закрылась сама'); assert.equal(notes[1].assigned.again, true); assert.ok(!notes[1].assigned.told);
assert.match(F.humanText(F.humanStatus(notes[1], { notes }, now + 41 * min), now + 41 * min), /^Возвращена в работу и передана в \d\d:\d\d: /);
// общая правка без сцены: координатору, без пустых скобок
{ const g = [note(20, T0, { scene: undefined })]; F.dispatch(g, ctx, T0 + 10 * min); assert.equal(g[0].assigned.role, 'coordinator'); assert.match(F.humanText(F.humanStatus(g[0], { notes: g }, T0 + 10 * min), T0 + 10 * min), /^Передана в \d\d:\d\d: координатор$/); }

// --- кому: голос монтажёру, новая сцена пляжа своей сессии, правка к фильму целиком по секунде, вживую никому
const o = (n, c = ctx) => F.noteOwner(n, c);
assert.equal(o(note(9, T0, { soft: { guess: { cls: 'voice' } } })).role, 'editor');
assert.equal(o(note(9, T0, { scene: 'ep2-beach/x05' })).session, 'Ночь: пляж, новые сцены');
assert.equal(o(note(9, T0, { scene: 'episode1/s04' })).role, 'animator');
// сессия, которая давно молчит, уступает работающей, даже если её зона уже
assert.equal(o(note(9, T0, { scene: 'ep2-beach/x05' }), { ...ctx, lastSeen: { 'Ночь: пляж, новые сцены': 90 * HOUR, 'Анимация параллельно с сессией': 100 * HOUR } }).session, 'Анимация параллельно с сессией');
assert.equal(o(note(9, T0, { scene: 'ep2-beach', time: 300 }), { ...ctx, partAt: (film, t) => (film === 'ep2-beach' && t === 300 ? 'x05' : null) }).session, 'Ночь: пляж, новые сцены');
assert.equal(o(note(9, T0, { scene: 'ep2-beach', time: 300 })).role, 'animator', 'без места в фильме: аниматорам этого фильма');
assert.equal(F.dispatch([note(9, T0, { group: 'вживую, для «Ночь: эпизод 1», план 3' })], ctx, T0 + 10 * min).length, 0, 'правки «вживую» правят сразу, их не раздают');
assert.equal(F.humanStatus(note(9, T0, { author: 'agent' }), {}, T0), null, 'заметке агента статус для человека не нужен');
console.log('путь правки: все проверки прошли');
