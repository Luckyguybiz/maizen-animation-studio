// Одобренная анимация: правка бита в fix.mjs меняет сторону камеры, а постановка остаётся (fix-keep.mjs).
//   node --test series/tools/fix-keep.test.mjs
// Эпизод 1, 27.11.2026: после дублей fix.mjs сменил объектив бита s17c (medium → full, проба 11), а при смене стороны
// терял замороженное решение правила лиц (lensRule); review.mjs fit отказал: «постановка изменилась».
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { buildScene, parseScript } from './stagekit.mjs';
import { beatStaging, stagingDiff } from '../../studio/lib/review.mjs';
import { azOf, triedAz, nextAz, keepTry, sceneStagingDiff, azOrder, approvedAz } from './fix-keep.mjs';

// (таблица проб fix.mjs: десять сторон, потом пробы со своим объективом)
const TRIES = [{ az: 60 }, { az: -60 }, { az: 120 }, { az: -120 }, { az: 30 }, { az: -30 }, { az: 160 }, { az: 90 }, { az: -90 }, { az: -160 }, { lens: 'medium', az: 40 }, { lens: 'full', az: -40 }];
const AZ = azOf(TRIES);

test('стороны камеры: только пробы без своего объектива', () => {
  assert.deepEqual(AZ, [60, -60, 120, -120, 30, -30, 160, 90, -90, -160]);
});

test('бит без своего объектива: стороны идут дальше его _try, объектив не появляется', () => {
  const f = { az: -60, _try: 1, cut: false, wake: { JJ: [1.2] }, lensRule: 'keep', lensFor: 'face' };
  const tried = triedAz(f, AZ);
  assert.deepEqual([...tried].sort((a, b) => a - b), [-60, 60]);
  const az = nextAz(tried, AZ);
  assert.equal(az, 120);
  assert.deepEqual(keepTry(f, az, AZ), { az: 120, _try: 2, cut: false, wake: { JJ: [1.2] }, lensRule: 'keep', lensFor: 'face' });
});

test('бит со своим объективом (одобрен таким): объектив и _try остаются, меняется сторона', () => {
  const f = { lens: 'medium', az: 40, _try: 10, crowd: '31% -> 8%' };
  const tried = triedAz(f, AZ);
  assert.deepEqual([...tried], [40]);
  assert.deepEqual(keepTry(f, nextAz(tried, AZ), AZ), { lens: 'medium', az: 60, _try: 10 });
});

test('малые шаги от одобренной стороны идут первыми, таблица потом (s17b: одобрена -65, руками -55)', () => {
  const order = azOrder(-65, AZ);
  assert.deepEqual(order.slice(0, 5), [-65, -55, -75, -45, -85]);
  assert.deepEqual(order.slice(5), AZ);
  const f = { lens: 'medium', az: -65, _try: 13, lensPick: 'medium az -100: back -> medium az -65: чисто' };
  const tried = triedAz(f, AZ);
  const az = nextAz(tried, order);
  assert.equal(az, -55, 'первая проба: шаг на 10 градусов, как аниматор поставил руками');
  assert.deepEqual(keepTry(f, az, AZ), { lens: 'medium', az: -55, _try: 13, lensPick: f.lensPick });
});

test('бит ушёл с одобренной стороны раньше: первой пробуется она сама; сторона таблицы в порядке не повторяется', () => {
  const order = azOrder(-60, AZ);
  assert.equal(nextAz(triedAz({ az: -120, _try: 3 }, AZ), order), -50, 'одобренная -60 уже была среди проб таблицы: дальше шаг от неё');
  assert.equal(nextAz(triedAz({ lens: 'close', az: -120, _try: 14 }, AZ), order), -60, 'у бита со своим объективом одобренная сторона ещё не бралась');
  assert.equal(order.filter((a) => a === -60).length, 1);
  assert.deepEqual(azOrder(175, AZ).slice(0, 5), [175, -175, 165, -165, 155], 'шаг через 180 градусов заворачивается');
  assert.deepEqual(azOrder(undefined, AZ), AZ, 'одобренной стороны нет: одна таблица');
});

test('одобренная сторона бита берётся из первого плана бита в одобренном плане фильма', () => {
  const film = { shots: [{ cam: { az: 5 } }, { cam: { az: 40 } }, { cam: { az: 99 } }, { cam: { az: -65 } }, { cam: {} }],
    _scenes: [{ id: 'a', shot0: 1, shot1: 1, beatOf: [0] }, { id: 'b', shot0: 2, shot1: 5, beatOf: [0, 0, 1, 2] }] };
  assert.equal(approvedAz(film, 'b', 0), 40);
  assert.equal(approvedAz(film, 'b', '1'), -65, 'ключ бита в правках строка');
  assert.equal(approvedAz(film, 'b', 2), undefined, 'у плана нет стороны');
  assert.equal(approvedAz(film, 'b', 7), undefined);
  assert.equal(approvedAz(null, 'b', 0), undefined);
});

test('стороны кончились: пробы нет, объектив не трогается', () => {
  const tried = triedAz({ az: -160, _try: 9 }, AZ);
  assert.equal(nextAz(tried, AZ), undefined);
});

// постановка по битам, как у review.mjs fit: сторона камеры, второй ракурс и жизнь в неё не входят, объектив входит
const SCRIPT = `=== t01 | Проба сторон | light=blocky-plain
cast JJ MIK
put JJ 0,0,180 stand_neutral calm
put MIK 3,0,180 stand_neutral calm
beat wide JJ | JJ: Line number one, friend.
beat medium JJ | JJ: Line number two, friend, and it is a long one to say.
beat face MIK | MIK: Line number three, friend.
beat medium JJ | JJ: Line number four, friend.
`;
const scene = () => parseScript(SCRIPT, 'test.txt')[0];
const build = (fixes) => buildScene(scene(), {}, { fixes }).plan;
const review = { beatStaging, stagingDiff };
/** одобренный план фильма из одной сцены */
const filmOf = (plan) => ({ ...plan, _scenes: [{ id: 't01', shot0: 1, shot1: plan.shots.length, beatOf: plan._beatOf, t0: 0, t1: 1e9 }] });

test('другая сторона камеры и бит без второго ракурса постановку не меняют; другой объектив меняет', () => {
  const base = { 1: { az: 60, _try: 0 } };
  const approved = filmOf(build(base));
  assert.deepEqual(sceneStagingDiff(review, approved, 't01', build(base)), []);
  const turned = { 1: { ...keepTry(base[1], nextAz(triedAz(base[1], AZ), AZ), AZ), cut: false } };
  assert.equal(turned[1].az, -60);
  assert.deepEqual(sceneStagingDiff(review, approved, 't01', build(turned)), [], 'сторона и рез: постановка та же');
  const lens = sceneStagingDiff(review, approved, 't01', build({ 1: { lens: 'full', az: -40, _try: 11 } }));
  assert.ok(lens.length && /бит 2/.test(lens[0]), `объектив бита: постановка другая (${lens[0]})`);
});

test('сверить не с чем: нет копии одобренного плана или сцены в ней', () => {
  assert.equal(sceneStagingDiff(review, null, 't01', build({})), null);
  assert.equal(sceneStagingDiff(review, filmOf(build({})), 'zz', build({})), null);
});
