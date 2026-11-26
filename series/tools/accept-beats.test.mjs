// The accepts of the fix tools are named by the beat: node --test series/tools/accept-beats.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { acceptShots, markAccept } from './stagekit.mjs';

// a scene of five beats; beat 1 is cut in two shots
const NOW = [0, 1, 1, 2, 3, 4];
// the same scene after a fit to the takes: beat 0 got a second angle (its line grew past 2 s), every shot after it moved
const FITTED = [0, 0, 1, 1, 2, 3, 4];
// and one where the marked beat itself is cut another way
const RECUT = [0, 1, 1, 2, 2, 3, 4];

test('a mark holds its own shot while its beat is cut as it was', () => {
  const fixes = {};
  assert.equal(markAccept(fixes, NOW, 'frozen JJ', 4, 'сидит'), true);
  assert.deepEqual(fixes._accept, [{ gap: 'frozen JJ', beat: 2, cut: 0, cuts: 1, why: 'сидит' }]);
  assert.deepEqual(acceptShots(fixes._accept[0], NOW), [4]);
});

test('a fit that adds a shot earlier in the scene moves the mark with its beat', () => {
  const mark = { gap: 'frozen JJ', beat: 2, cut: 0, cuts: 1, why: 'сидит' };
  assert.deepEqual(acceptShots(mark, FITTED), [5]);
  // the numbered form stays on the number: after the fit shot 4 is beat 1, the beat next to the mark's own
  assert.deepEqual(acceptShots({ gap: 'frozen JJ@4', why: 'сидит' }, FITTED), [4]);
});

test('a mark of one cut of a beat: that cut; the beat cut another way: all its shots', () => {
  const fixes = {};
  markAccept(fixes, NOW, 'slide MIK', 3, 'рывок');
  assert.deepEqual(fixes._accept[0], { gap: 'slide MIK', beat: 1, cut: 1, cuts: 2, why: 'рывок' });
  assert.deepEqual(acceptShots(fixes._accept[0], NOW), [3]);
  assert.deepEqual(acceptShots(fixes._accept[0], FITTED), [4]);
  assert.deepEqual(acceptShots({ gap: 'frozen JJ', beat: 2, cut: 0, cuts: 1, why: 'x' }, RECUT), [4, 5]);
});

test('the same gap in the same shot is marked once; another hero or another shot is a mark of its own', () => {
  const fixes = { _accept: [{ gap: 'slide SIS@5', why: 'старая запись' }] };
  assert.equal(markAccept(fixes, NOW, 'slide SIS', 5, 'рывок'), false);
  assert.equal(markAccept(fixes, NOW, 'slide SIS', 6, 'рывок'), true);
  assert.equal(markAccept(fixes, NOW, 'slide SIS', 6, 'рывок'), false);
  assert.equal(markAccept(fixes, NOW, 'slide JJ', 6, 'рывок'), true);
  assert.equal(fixes._accept.length, 3);
});

test('a numbered mark past the end of its scene holds nothing; a mark of a beat that is gone holds nothing', () => {
  assert.deepEqual(acceptShots({ gap: 'slide SIS@15', why: 'x' }, NOW), []);
  assert.deepEqual(acceptShots({ gap: 'frozen JJ', beat: 9, cut: 0, cuts: 1, why: 'x' }, NOW), []);
  assert.equal(markAccept({}, NOW, 'frozen JJ', 15, 'x'), false);
  assert.equal(acceptShots({ gap: 'still JJ', why: 'спит' }, NOW), null);
});
