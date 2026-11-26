#!/usr/bin/env node
// Тест сверки картинки перед слиянием движка (studio/lib/enginekeys.mjs): node studio/tools/enginekeys_test.mjs
import assert from 'node:assert/strict';
import { changedShots, pictureSum, pictureLines, pictureVerdict } from '../lib/enginekeys.mjs';

// другой ключ, другое число кадров, плана нет на одном из движков: картинка другая
const ka = new Map([['1', '10:aa'], ['2', '20:bb'], ['3', '5:cc'], ['10', '7:dd']]);
const kb = new Map([['1', '10:aa'], ['2', '20:zz'], ['3', '6:cc'], ['11', '7:dd']]);
assert.deepEqual(changedShots(ka, kb), [2, 3, 10, 11]);
assert.deepEqual(changedShots(ka, ka), []);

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
console.log('enginekeys: ок');
