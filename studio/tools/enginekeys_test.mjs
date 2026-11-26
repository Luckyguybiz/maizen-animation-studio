#!/usr/bin/env node
// Тест сверки картинки перед слиянием движка (studio/lib/enginekeys.mjs): node studio/tools/enginekeys_test.mjs
import assert from 'node:assert/strict';
import { changedShots, sameSegment, pictureSum, pictureLines, pictureVerdict, pairBroke } from '../lib/enginekeys.mjs';

// другой ключ, другое число кадров, плана нет на одном из движков: картинка другая
const K = (count, key, legacy) => ({ count, key, ...(legacy ? { legacy } : {}) });
const ka = new Map([['1', K(10, 'aa')], ['2', K(20, 'bb')], ['3', K(5, 'cc')], ['10', K(7, 'dd')]]);
const kb = new Map([['1', K(10, 'aa')], ['2', K(20, 'zz')], ['3', K(6, 'cc')], ['11', K(7, 'dd')]]);
assert.deepEqual(changedShots(ka, kb), [2, 3, 10, 11]);
assert.deepEqual(changedShots(ka, ka), []);
// движок сменил формулу ключа и называет прежний ключ того же куска: картинка та же, план не перерисуется
const kn = new Map([['1', K(10, 'n1', 'aa')], ['2', K(20, 'n2', 'bb')], ['3', K(5, 'n3', 'xx')], ['10', K(8, 'n4', 'dd')]]);
assert.deepEqual(changedShots(ka, kn), [3, 10]);
assert.deepEqual(changedShots(kn, ka), [3, 10]);
assert.equal(sameSegment(K(4, 'p', 'old'), K(4, 'q', 'old')), true);
assert.equal(sameSegment(K(4, 'p'), undefined), false);

const pic = { base: 'abc1234', ...pictureSum({ 'ep2-beach/part12': { shots: 39, changed: [6, 20] }, episode1: { shots: 732, changed: [] } }) };
assert.equal(pic.changed, 2);
assert.equal(pic.total, 771);
assert.match(pictureLines(pic)[0], /картинка изменится в 2 планах из 771/);
assert.match(pictureLines(pic).join('\n'), /ep2-beach\/part12: 2 из 39 планов: 6, 20/);
assert.match(pictureLines(pictureSum({ a: { shots: 5, changed: [] } }))[0], /картинка не меняется/);

// картинка меняется: без слова отказ, со словом можно
assert.equal(pictureVerdict(pic).ok, false);
assert.match(pictureVerdict(pic).why, /--picture/);
assert.equal(pictureVerdict(pic, { word: '   ' }).ok, false);
assert.equal(pictureVerdict(pic, { word: 'координатор 26.11: колени пляжа' }).ok, true);
// картинка не меняется: слово не нужно
assert.equal(pictureVerdict({ base: 'x', ...pictureSum({ a: { shots: 5, changed: [] } }) }).ok, true);
// прогон без ключей: отказ; откат к проверенному дереву идёт без них
assert.equal(pictureVerdict(null).ok, false);
assert.equal(pictureVerdict(null, { revert: true }).ok, true);
// ключи сверены не с той вершиной рабочего движка, ключи сняты не у всех планов: отказ даже со словом
assert.equal(pictureVerdict(pic, { sameBase: false, word: 'да' }).ok, false);
assert.equal(pictureVerdict({ base: 'x', ...pictureSum({ a: { error: 'упал' } }) }, { word: 'да' }).ok, false);
// прогон парой: поломка это упавший движок, план, который проходил и перестал, и новые пропуски; новые промахи норм нет
const run = (plans) => ({ plans });
const ok = { code: 0, gaps: [], misses: [{}, {}] };
assert.deepEqual(pairBroke(run({ a: ok, b: ok }), run({ a: ok, b: { ...ok, misses: [{}, {}, {}, {}] } })), { broke: [], missPlus: 2 });
assert.match(pairBroke(run({ a: ok }), run({ a: { code: 1, gaps: [{}], misses: [] } })).broke[0], /a: проходил и перестал/);
assert.match(pairBroke(run({ a: { code: 1, gaps: [{}], misses: [] } }), run({ a: { code: 1, gaps: [{}, {}], misses: [] } })).broke[0], /пропусков 1 -> 2/);
assert.match(pairBroke(run({ a: ok }), run({ a: { code: 1, gaps: [], misses: [], error: 'TypeError: x' } })).broke[0], /движок упал/);
// план, который и раньше не проходил с теми же пропусками, слиянию не мешает
assert.deepEqual(pairBroke(run({ a: { code: 1, gaps: [{}], misses: [] } }), run({ a: { code: 1, gaps: [{}], misses: [] } })).broke, []);
console.log('enginekeys: ок');
