// The tool that puts back the heroes a shot lost (vanish-fix.mjs): the record it writes, the lines of a check it reads.
//   node --test series/tools/vanish-fix.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { MARK, backRecord, faceTo, inLens, itemsOf, lastOf, looksWrong, shotsOf, stripAuto } from './vanish-fix.mjs';

const plan = () => ({
  shots: [
    { dur: 3, cam: { on: 'JJ' }, actors: {
      JJ: { place: [-92.5, 3.25, 0], pose: 'stand_smile', face: 'joy', act: [{ t: 0, walk: [[-92.5, -3.25]], dur: 2.8 }, { t: 2.9, pose: 'cheer', face: 'laugh' }, { t: 3.4, pose: 'late' }] },
      SIS: { place: [-91, -2.25, 0], pose: 'stand_smile', face: 'joy' },
      SLEEPER: { place: [-80, -6, 90, 0.4], pose: 'sleep_back', face: 'closed', act: [{ t: 0, do: 'snore', ddur: 3, lying: true }], props: [{ kind: 'spade', hand: 'Right' }, { kind: 'cup', hand: 'Left', t1: 1 }] },
    } },
    { dur: 2.2, cam: { on: 'SIS' }, actors: { SIS: { place: [-87, -5.25, 160], pose: 'stand_smile', face: 'joy' } } },
  ],
});

test('the last pose and face of a record within its shot', () => {
  const jj = plan().shots[0].actors.JJ;
  assert.equal(lastOf(jj, 'pose', 3), 'cheer', 'поза последнего действия в плане; действие после конца плана не считается');
  assert.equal(lastOf(jj, 'face', 3), 'laugh');
  assert.equal(lastOf(plan().shots[0].actors.SIS, 'pose', 3), 'stand_smile', 'без действий: поза записи');
});

test('the turn that faces a point: a body at 0 looks along -z', () => {
  assert.equal(faceTo(0, 0, 0, -5), 0);
  assert.equal(faceTo(0, 0, 0, 5), 180);
  assert.equal(faceTo(0, 0, -5, 0), 90);
  assert.equal(faceTo(0, 0, 5, 0), -90);
});

test('a hero put back: who stands, calm and with the face to the hero of the shot', () => {
  const p = plan(), rec = backRecord(p, { id: 'JJ', shot: 2, from: 1, branch: 'stood', at: [-92.53, 2.81, -3.22], yaw: 0, tall: 0.72, posture: 'stand' }, 'stand_neutral');
  assert.equal(rec.auto, MARK);
  assert.equal(rec.pose, 'stand_neutral', 'спокойная поза, не поза последнего действия');
  assert.equal(rec.face, 'laugh', 'лицо, с которым стоял в конце плана');
  assert.deepEqual(rec.place.slice(0, 2), [-92.53, -3.22], 'точка, которую назвал движок');
  assert.equal(rec.place[2], faceTo(-92.53, -3.22, -87, -5.25), 'лицом к герою плана');
  assert.equal(rec.act, undefined, 'стоит без действий: дышит и моргает сам');
  assert.equal(backRecord(p, { id: 'JJ', shot: 2, from: 1, branch: 'stood', at: [-92.53, 2.81, -3.22], yaw: 0, tall: 0.72, posture: 'stand' }).pose, 'cheer', 'без спокойной позы в библиотеке: последняя поза');
  assert.equal(backRecord(p, { id: 'NOBODY', shot: 2, from: 1, branch: 'stood', at: [0, 0, 0], yaw: 0, tall: 1, posture: 'stand' }), null, 'героя нет в плане-источнике');
});

test('a hero put back: who lies stays as it lay, at its height, with what it held', () => {
  const rec = backRecord(plan(), { id: 'SLEEPER', shot: 2, from: 1, branch: 'stood', at: [-80, 0.9, -6], yaw: 90, tall: 0.4, posture: 'lie' }, 'stand_neutral');
  assert.equal(rec.pose, 'sleep_back');
  assert.deepEqual(rec.place, [-80, -6, 90, 0.4], 'поворот и высота прежние');
  assert.deepEqual(rec.act, [{ t: 0, do: 'snore', ddur: 2.2, lying: true }], 'храпит дальше, на всю длину нового плана');
  assert.deepEqual(rec.props, [{ kind: 'spade', hand: 'Right' }], 'предмет руки без срока остаётся, предмет со сроком нет');
});

test('a second run takes out what the first one added', () => {
  const p = plan();
  p.shots[1].actors.JJ = { place: [0, 0, 0], pose: 'stand_neutral', auto: MARK };
  assert.equal(stripAuto(p), 1);
  assert.deepEqual(Object.keys(p.shots[1].actors), ['SIS']);
  assert.equal(stripAuto(p), 0);
});

test('the lines of a check as items of a shot each', () => {
  const text = ['план x: 3 плана', 'стандарт: промахи (2):', '  wall JJ: план 3 с 0.10 по 0.50 (Torso, до 0.40 стада); план 5 с 1.00 по 1.20 (Head, до 0.30 стада)', '  hand MIK: план 5, лицо героя плана 0.17 с закрыто до 20% (MIK Right Arm; с 0.20 с плана), норма до 10%', '  face pair: планы 7 и 8: два плана лица подряд', '  wpm: 46 слов в минуту'].join('\n');
  const items = itemsOf(text);
  assert.equal(items.length, 5, 'заголовки без отступа не строки проверки');
  assert.deepEqual(items.slice(0, 2).map(shotsOf), [[3], [5]], 'список мест одного пропуска разложен по планам');
  assert.ok(items[1].startsWith('wall JJ: план 5'));
  assert.deepEqual(shotsOf(items[3]), [7, 8]);
  assert.deepEqual(shotsOf(items[4]), [], 'мерка по всему ролику без плана');
});

test('where a point stands in the lens of a plan', () => {
  const cam = { eye: [0, 3, 12], look: [0, 3, 0], fov: 40 };
  const mid = inLens(cam, [0, 3, 0], 16 / 9);
  assert.ok(Math.abs(mid.x) < 1e-9 && Math.abs(mid.y) < 1e-9 && Math.abs(mid.depth - 12) < 1e-9);
  assert.ok(inLens(cam, [3, 3, 0], 16 / 9).x > 0, 'правее середины: объектив смотрит вдоль -z, право это +x');
  assert.ok(inLens(cam, [0, 5, 0], 16 / 9).y > 0, 'выше середины');
  assert.equal(inLens(cam, [0, 3, 20], 16 / 9), null, 'за спиной объектива');
  assert.equal(inLens({ on: 'JJ', recipe: 'close' }, [0, 3, 0], 16 / 9), null, 'объектив задан рецептом: не меряется');
});

test('a hero put back must not look like a fault of the frame', () => {
  const plan = { width: 1920, height: 1080, shots: [{ dur: 2, cam: { on: 'SIS', eye: [0, 3, 12], look: [0, 3, 0], fov: 40 }, actors: { SIS: { place: [0, 0, 0], pose: 'stand_smile' } } }] };
  const f = (x, z) => ({ id: 'JJ', shot: 1, from: 1, branch: 'stood', at: [x, 2.8, z], yaw: 0, tall: 0.5, posture: 'stand' });
  assert.equal(looksWrong(plan, f(4, 0)), null, 'рядом с героем плана, в кадре целиком');
  assert.match(looksWrong(plan, f(7.4, 0)), /у края кадра/, 'у самого края: полоска тела');
  assert.match(looksWrong(plan, f(0.5, 4)), /встанет перед SIS/, 'между объективом и героем плана');
  assert.match(looksWrong(plan, f(0.5, -4)), /наполовину за SIS/, 'за героем плана, видна часть');
  assert.equal(looksWrong(plan, f(2.2, 0.5)), null, 'плечом к плечу на одной глубине: друг друга не закрывают');
  assert.equal(looksWrong(plan, f(2.5, -4)), null, 'за героем плана, но в стороне: виден целиком');
  assert.equal(looksWrong({ ...plan, shots: [{ ...plan.shots[0], cam: { on: 'SIS' } }] }, f(0.5, 4)), null, 'объектив без глаза и взгляда: не меряется, решает проверка движка');
});
