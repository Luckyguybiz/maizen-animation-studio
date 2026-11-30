// The accept marks of the third film's fixer are bound to the beat of the script, not to a shot number (stage.mjs:
// markAccept, acceptShots; fix.mjs writes them, fix.mjs --rebeat turns the older ones over).
//   node --test series/ep3-wolves/tools/accept-beats.test.mjs
// The lessons audit of 28.11.2026: all 234 marks of the film were written as `gap@N`; after a fit to the voice takes a
// long line is cut by a second angle, the shots after it move by one, and the mark sits on the next shot and hides its gap.
import { test } from 'node:test';
import assert from 'node:assert/strict';

process.env.PYTHON ??= process.platform === 'win32' ? 'python' : 'python3';
const { markAccept, acceptShots } = await import('./stage.mjs');

test('a mark is written by its beat and lands on the same shot while the beat is cut the same way', () => {
  const fixes = {}, beatOf = [0, 1, 1, 2, 3];          // beat 1 is cut in two shots (2 and 3)
  assert.equal(markAccept(fixes, beatOf, 'slide JJ', 3, 'резкая смена позы'), true);
  assert.deepEqual(fixes._accept, [{ gap: 'slide JJ', beat: 1, cut: 1, cuts: 2, why: 'резкая смена позы' }]);
  assert.deepEqual(acceptShots(fixes._accept[0], beatOf), [3]);
  assert.equal(markAccept(fixes, beatOf, 'slide JJ', 3, 'ещё раз'), false, 'the same shot is not marked twice');
  assert.equal(markAccept(fixes, beatOf, 'slide JJ', 9, 'x'), false, 'a shot past the scene is not marked');
});

test('after a fit the shots move: the mark follows its beat, a mark by number would not', () => {
  const fixes = {};
  markAccept(fixes, [0, 1, 1, 2, 3], 'wall DAD', 4, 'сидит у стены');   // beat 2 was shot 4
  const mark = fixes._accept[0];
  // the takes cut beat 0 in two: every shot after it is one further
  const fitted = [0, 0, 1, 1, 2, 3];
  assert.deepEqual(acceptShots(mark, fitted), [5], 'the mark is on the shot of beat 2, now the fifth');
  assert.deepEqual(acceptShots({ gap: 'wall DAD@4', why: 'x' }, fitted), [4], 'the older form stays on number 4: the second angle of beat 1');
  // the takes take the second angle of beat 1 away
  assert.deepEqual(acceptShots(mark, [0, 1, 2, 3]), [3]);
});

test('a beat cut another way than when the mark was made: every shot of the beat is accepted', () => {
  const fixes = {};
  markAccept(fixes, [0, 1, 1, 2], 'lens в блоке', 3, 'ракурсы перебраны');   // the second of two shots of beat 1
  assert.deepEqual(acceptShots(fixes._accept[0], [0, 1, 1, 1, 2]), [2, 3, 4], 'cut in three: all three');
  assert.deepEqual(acceptShots(fixes._accept[0], [0, 1, 2]), [2], 'cut in one: that one');
  assert.deepEqual(acceptShots(fixes._accept[0], [0, 2]), [], 'the beat is gone: nothing');
});

test('the older form: its shot while the scene has it, nothing past the end', () => {
  assert.deepEqual(acceptShots({ gap: 'slide BJJ@14', why: 'x' }, Array(13).fill(0)), []);
  assert.deepEqual(acceptShots({ gap: 'slide BJJ@13', why: 'x' }, Array(13).fill(0)), [13]);
  assert.equal(acceptShots({ gap: 'still PRI', why: 'x' }, [0, 1]), null, 'a mark without a place is the whole scene');
});
