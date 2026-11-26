// The freeze of the lenses of an approved plan (stagekit.mjs --freeze-lens; the engine: Beat.lensRule).
//   node --test series/tools/stagekit-lens.test.mjs
// Episode 1, the rehearsal of 27.11.2026: voice takes change how many shots a scene has, the engine's rules of faces
// count by shots, and after the takes a face became a medium shot (or back) in 7-11 scenes of 53: `review.mjs fit`
// would not carry the owner's approval over. With the decisions of the approved plan in the scene's fixes the staging
// by beats is the same whatever the takes are.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { buildScene, frozenFixes, lensDecisions, parseScript } from './stagekit.mjs';

// (a talk of faces: with short takes a beat is a shot and the rule lets six faces be; a take over 2 s cuts every line in
// two shots, the count of shots doubles and the rule opens the faces of the beats before)
const SCRIPT = `=== t01 | Проба объективов | light=blocky-plain
cast JJ MIK
put JJ 0,0,180 stand_neutral calm
put MIK 3,0,180 stand_neutral calm
beat wide JJ | JJ: Line number one, friend.
beat face JJ | JJ: Line number two, friend.
beat face MIK | MIK: Line number three, friend.
beat face JJ | JJ: Line number four, friend.
beat face MIK | MIK: Line number five, friend.
beat face JJ | JJ: Line number six, friend.
beat face MIK | MIK: Line number seven, friend.
beat face JJ | JJ: Line number eight, friend.
beat face MIK | MIK: Line number nine, friend.
beat medium JJ | JJ: Line number ten, friend.
`;
const scene = () => parseScript(SCRIPT, 'test.txt')[0];
const takesOf = (seconds) => Object.fromEntries(buildScene(scene(), {}, { fixes: {} }).wanted.map((w) => [w.key, { file: '/takes/x.wav', seconds, alignment: null }]));
/** the lens of the first shot of every beat */
const rigs = (plan) => plan._beatOf.map((b, i) => (i === 0 || plan._beatOf[i - 1] !== b ? plan.shots[i].cam.rig : null)).filter(Boolean);

test('the decisions of the faces of a scene: which lens the rule kept and which it opened, with its reason', () => {
  const { rules, bare } = lensDecisions(scene(), takesOf(1.4), { 3: { az: 20, lensRule: 'keep', lensFor: 'face' }, 5: { lensRule: 'medium: old', lensFor: 'face' } });
  assert.deepEqual(Object.keys(rules), ['1', '2', '3', '4', '5', '6', '7', '8'], 'только биты с объективом face или close');
  assert.ok(Object.values(rules).every((r) => r === 'keep' || /^medium: \S/.test(r)), JSON.stringify(rules));
  assert.ok(Object.values(rules).includes('keep') && Object.values(rules).some((r) => r.startsWith('medium: ')), `в сцене есть и лицо, и открытый план: ${JSON.stringify(rules)}`);
  assert.deepEqual(bare, { 3: { az: 20 } }, 'прежние решения сняты: считается заново; правка, где было только решение, уходит целиком');
});

test('the freeze changes no plan: the scene with the decisions in builds to the same bytes', () => {
  const takes = takesOf(1.4), r = frozenFixes(scene(), takes, false, { 2: { az: -30 } });
  assert.equal(r.same, true);
  assert.equal(r.fixes[2].az, -30, 'правки аниматора на месте');
  assert.ok(r.fixes[2].lensRule && r.fixes[8].lensRule);
  assert.equal(r.fixes[2].lensFor, 'face', 'решение записано вместе с объективом, для которого принято');
  assert.equal(JSON.stringify(buildScene(scene(), takes, { fixes: r.fixes }).plan), JSON.stringify(buildScene(scene(), takes, { fixes: { 2: { az: -30 } } }).plan));
  const off = frozenFixes(scene(), takes, true, r.fixes);
  assert.deepEqual(off.fixes, { 2: { az: -30 } }, 'разморозка возвращает правки как были');
});

test('after the takes the lens of every beat is the approved one', () => {
  const approved = takesOf(1.4), voiced = takesOf(3.2), frozen = frozenFixes(scene(), approved, false, {}).fixes;
  const was = buildScene(scene(), approved, { fixes: {} }).plan, loose = buildScene(scene(), voiced, { fixes: {} }).plan, held = buildScene(scene(), voiced, { fixes: frozen }).plan;
  assert.ok(held.shots.length > was.shots.length, 'длинные дубли делят реплики вторым ракурсом: планов больше');
  assert.notDeepEqual(rigs(loose), rigs(was), 'без решений правило долей лиц даёт другие объективы: об этом и правка');
  assert.deepEqual(rigs(held), rigs(was), 'с решениями одобренного плана объективы те же');
});

test('a decision holds for the lens it was taken for: a lens changed afterwards is ruled anew', () => {
  const takes = takesOf(1.4), frozen = frozenFixes(scene(), takes, false, {}).fixes;
  const i = Object.keys(frozen).find((k) => frozen[k].lensRule.startsWith('medium'));
  // (the animator turns the beat the rule had opened into a wide shot: the plan must show a wide shot, with no note of a face)
  const edited = { ...frozen, [i]: { ...frozen[i], lens: 'wide' } }, plan = buildScene(scene(), takes, { fixes: edited }).plan;
  assert.equal(plan.shots[plan._beatOf.indexOf(Number(i))].cam.rig, 'wide');
  assert.ok(!JSON.stringify(plan).includes('lensFor') && !JSON.stringify(plan).includes('lensRule'), 'поля заморозки в план не попадают');
  // (and a beat frozen as a face that is made `close`: the old decision does not hold it, the rules count again)
  const k = Object.keys(frozen).find((x) => frozen[x].lensRule === 'keep');
  const other = { ...frozen, [k]: { ...frozen[k], lens: 'close' } };
  assert.equal(JSON.stringify(buildScene(scene(), takes, { fixes: other }).plan), JSON.stringify(buildScene(scene(), takes, { fixes: { ...other, [k]: { lens: 'close' } } }).plan));
});
