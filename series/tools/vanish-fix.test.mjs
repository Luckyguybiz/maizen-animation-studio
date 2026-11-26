// The tool that puts back the heroes a shot lost (vanish-fix.mjs): the record it writes, the lines of a check it reads.
//   node --test series/tools/vanish-fix.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { MARK, backRecord, faceTo, inLens, itemsOf, lastOf, leftByStory, looksWrong, lyingSize, shotsOf, stripAuto, talkNear, thingPokes } from './vanish-fix.mjs';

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

// The coordinator's look of 27.11.2026 at the 65 shots of the beach the tool had put heroes back into (45 good, 13 fair,
// 7 bad: studio/night/2026-11-27-readded-heroes-qa.md). The records below are those of the bad shots (main 868fa06b).
const stood = (id, shot, from, x, z, more = {}) => ({ id, shot, from, branch: 'stood', at: [x, 2.8, z], yaw: 0, tall: 0.5, posture: 'stand', ...more });

test('whom the story took away: it ran to its point and is seen next somewhere else (x09 shot 7)', () => {
  // (shots 6-9 of x09: Mikey runs past the two, the sister asks «Was that... Mikey?», he is next seen 8 studs on)
  const x09 = (last) => ({ shots: [
    { dur: 3.35, cam: { on: 'MIK' }, actors: { MIK: { place: [-34, -2, 90], pose: 'run_happy', act: [{ t: 0, walk: [[-58, -2]], dur: 2, run: true }, { t: 2, pose: 'stand_smile', dur: 0.25 }] } } },
    { dur: 1.87, cam: { on: 'SIS', eye: [-67.064, 4.7, -3.688], look: [-59, 3.85, -1], fov: 42 }, actors: { JJ: { place: [-60, 2, -18.4], pose: 'shocked_freeze' }, SIS: { place: [-58, -4, 161.6], pose: 'shocked_freeze' } } },
    { dur: 2.39, cam: { on: 'JJ' }, actors: { JJ: { place: [-60, 2, -18.4], pose: 'shocked_freeze' } } },
    { dur: 2.31, cam: { on: 'BOSS' }, actors: last },
  ] });
  const f = stood('MIK', 2, 1, -58, -1.96);
  assert.match(leftByStory(x09({ MIK: { place: [-50, -4, 84.3], pose: 'run_happy', act: [{ t: 0, walk: [[-64, -6]], dur: 0.9, run: true }] } }), f), /в плане 4 он уже в 8\.\d стада отсюда: по сюжету бежит дальше/);
  assert.equal(leftByStory(x09({ MIK: { place: [-58, -2, 90], pose: 'stand_smile' } }), f), null, 'дальше стоит на той же точке: прибежал и остался');
  assert.equal(leftByStory(x09({}), f), null, 'дальше в сцене его нет: прибежал и стоит (part6 пл. 28, ведущий)');
  const walked = x09({ MIK: { place: [-50, -4, 84.3], pose: 'stand_smile' } });
  delete walked.shots[0].actors.MIK.act[0].run;
  assert.equal(leftByStory(walked, f), null, 'пришёл шагом: следующее место решает постановка, не бегство');
  const film = { ...x09({ MIK: { place: [-50, -4, 84.3], pose: 'run_happy' } }), _scenes: [{ shot0: 1, shot1: 3 }, { shot0: 4, shot1: 4 }] };
  assert.equal(leftByStory(film, f), null, 'где герой стоит в следующей сцене фильма, об этой ничего не говорит');
  const auto = x09({ MIK: { place: [-50, -4, 84.3], pose: 'stand_neutral', auto: MARK } });
  assert.equal(leftByStory(auto, f), null, 'герой, которого вписал сам инструмент, не свидетельство');
});

test('whom the story took away: a hero of the shot runs to that very point (x08 shot 28)', () => {
  // (shots 25 and 28 of x08: the robbers flee to the shore, «After them!», JJ and the sister run in after them)
  const plan = { shots: [
    { dur: 3.65, cam: { on: 'P1' }, actors: { BOSS: { place: [73.5, 17, 1.8], pose: 'stand_worried', act: [{ t: 0.3, walk: [[72, 1]], dur: 2, run: true }, { t: 0.3, pose: 'run_scared' }, { t: 3.2, pose: 'cower', dur: 0.35 }] }, P1: { place: [76.5, 18, 11.6], pose: 'stand_worried', act: [{ t: 0.45, walk: [[74, 1]], dur: 2, run: true }] } } },
    { dur: 1.8, cam: { on: 'JJ', eye: [53, 6, 3], look: [74, 3, 10], fov: 54 }, actors: {
      JJ: { place: [73, 15, 0], pose: 'run_happy', act: [{ t: 0.1, walk: [[73, -1]], dur: 1.6, run: true }] },
      SIS: { place: [75, 15, 8.1], pose: 'angry_fists', act: [{ t: 0.25, walk: [[75, -1]], dur: 1.6, run: true }] },
      MIK: { place: [77, 15, 15.9], pose: 'angry_fists', act: [{ t: 0.4, walk: [[77, -1]], dur: 1.6, run: true }] },
    } },
  ] };
  assert.match(leftByStory(plan, stood('BOSS', 2, 1, 72, 0.62)), /в это место в плане идёт JJ: вбежит в героя/);
  assert.match(leftByStory(plan, stood('P1', 2, 1, 74.01, 0.97)), /в это место в плане идёт (JJ|SIS)/);
  assert.equal(leftByStory(plan, stood('BOSS', 2, 1, 66, 0.62)), null, 'в шести стадах от пути бегущих: стоит в стороне');
  const turn = JSON.parse(JSON.stringify(plan));
  turn.shots[1].actors.JJ.act = [{ t: 0.1, move: [0.4, 0], dur: 0.3 }];
  turn.shots[1].actors.JJ.place = [72.5, 2.2, 0];
  turn.shots[1].actors.SIS.act = turn.shots[1].actors.MIK.act = [];
  assert.equal(leftByStory(turn, stood('BOSS', 2, 1, 72, 0.62)), null, 'шаг на месте рядом с героем не путь в него');
});

test('whom the story took away: a blow in the shot and a hero who would stand calm through it (part6 shot 22)', () => {
  // (the tower falls at 0.8 s on the boss and P1 who stood under it; in shot 23 they are in the heap)
  const plan = { shots: [
    { dur: 1.85, cam: { on: 'BOSS' }, actors: { BOSS: { place: [97, 13, 60], pose: 'look_up_at_giant', face: 'shout', act: [{ t: 0.3, pose: 'scared_hands_up' }] } } },
    { dur: 2.45, cam: { on: 'SIS', eye: [76.5, 9, 31.5], look: [96.5, 4, 7.5], fov: 54, shake: 0.5, shake_t: 0.8 }, actors: { SIS: { place: [54.5, 24.5, -60], pose: 'hands_hips' } } },
  ] };
  assert.match(leftByStory(plan, stood('BOSS', 2, 1, 97.27, 13.13)), /в плане удар \(объектив трясётся\)/);
  assert.equal(leftByStory(plan, stood('BOSS', 2, 1, 97.27, 13.13, { posture: 'lie' })), null, 'кто лежит, лежит и при ударе');
  delete plan.shots[1].cam.shake;
  assert.equal(leftByStory(plan, stood('BOSS', 2, 1, 97.27, 13.13)), null, 'без удара герой стоит как стоял');
});

test('a hero put back near who speaks: whom the line is said to, and does the hero take it (x05 shot 34)', () => {
  // (V1 says «I mean... congratulations, neighbor!» to the sister 7.1 studs away; V2 stood 3.4 studs away in shot 33)
  const plan = { shots: [{ dur: 3.39, cam: { on: 'V1', eye: [6.615, 4.7, 5.452], look: [7.5, 4.15, 13], fov: 40 }, gaze: { on: 'V1', who: ['SIS'] }, actors: { V1: { place: [7.5, 13, 53.9], pose: 'wave_hi' }, SIS: { place: [0.5, 11.6, -101.3], pose: 'arms_crossed' } } }],
    lines: [{ t: 0.12, who: 'V1', text: 'I mean... congratulations, neighbor!', dur: 2.88 }, { t: 3.51, who: 'HOST', text: 'The score!', dur: 4.4 }] };
  const near = talkNear(plan, stood('V2', 1, 1, 10.09, 10.8));
  assert.deepEqual(near.map(({ who, to, takes }) => ({ who, to, takes })), [{ who: 'V1', to: 'SIS', takes: true }], 'реплика HOST начинается после плана и не считается');
  assert.deepEqual(talkNear(plan, stood('V2', 1, 1, 16.5, 13)).map((x) => x.takes), [false], 'дальше сестры: рядом с говорящим, но разговор не берёт');
  assert.deepEqual(talkNear(plan, stood('V2', 1, 1, 30, 13)), [], 'дальше 14 стадов от говорящего: метка не нужна');
  assert.deepEqual(talkNear(plan, stood('V2', 1, 1, 10.09, 10.8, { posture: 'lie' })), [], 'кто лежит, тому не говорят');
  plan.shots[0].actors.SIS.pose = 'sleep_back';
  assert.deepEqual(talkNear(plan, stood('V2', 1, 1, 10.09, 10.8)).map(({ to, takes }) => ({ to, takes })), [{ to: null, takes: false }], 'сестра лежит: говорить было не с кем, вписанный никого не теснит');
});

test('who lies is measured as it lies (part2v shot 36)', () => {
  // (the boss lies on his back 28 studs from the lens, feet to it, between JJ and the sister who talk at 6.5 studs)
  const plan = { width: 1920, height: 1080, shots: [{ dur: 2.01, cam: { on: 'JJ', eye: [-262.5, 4.4, 35.5], look: [-262.5, 4, 29], fov: 42 }, actors: { JJ: { place: [-263.9, 29, -90], pose: 'stand_smile' }, SIS: { place: [-261.1, 29, 90], pose: 'stand_smile' } } }] };
  const boss = { id: 'BOSS', shot: 1, from: 1, branch: 'stood', at: [-262.5, 0.9, 7.36], yaw: 180, tall: 0.23, posture: 'lie' };
  const far = lyingSize(plan, boss);
  assert.ok(far > 0.05 && far < 1 / 6, `ногами к объективу в 28 стадах: ${far.toFixed(3)} высоты кадра, пятно`);
  const close = lyingSize(plan, { ...boss, at: [-262.5, 0.9, 25], yaw: 90, tall: 0.62 });
  assert.ok(close > 0.5, `поперёк кадра в 10 стадах: ${close.toFixed(3)} высоты кадра, виден во весь рост`);
  assert.equal(lyingSize({ ...plan, shots: [{ ...plan.shots[0], cam: { on: 'JJ' } }] }, boss), null, 'объектив без глаза и взгляда: не меряется');
});

test('a thing in a hand of a hero put back must not point into another hero (x08 shot 5)', () => {
  // (Mikey stood with the golden spade 4.1 studs from the sister; put back turned to her, its blade was at her arm)
  const plan = { shots: [
    { dur: 3.39, cam: { on: 'MIK' }, actors: { MIK: { place: [76, 33.4, 107], pose: 'hold_item_forward', face: 'joy', props: [{ kind: 'spade_gold', hand: 'Right' }] } } },
    { dur: 4.15, cam: { on: 'SIS', eye: [69.541, 4.7, 40.491], look: [72, 4.15, 33.3], fov: 40 }, actors: { SIS: { place: [72, 33.3, 115.8], pose: 'lean_in' }, JJ: { place: [68.5, 32.5, -102.9], pose: 'stand_worried' } } },
  ] };
  const f = stood('MIK', 2, 1, 76.05, 33.42), rec = backRecord(plan, f, 'stand_neutral');
  assert.deepEqual(rec.props, [{ kind: 'spade_gold', hand: 'Right' }]);
  const poke = thingPokes(plan, f, rec);
  assert.ok(poke && poke.id === 'SIS' && Math.abs(poke.d - 4.05) < 0.05 && poke.kind === 'spade_gold', JSON.stringify(poke));
  assert.equal(thingPokes(plan, f, { ...rec, props: undefined }), null, 'с пустыми руками стоять рядом можно');
  assert.equal(thingPokes(plan, f, { ...rec, place: [76.75, 33.42, rec.place[2]] }), null, 'в 4,7 стада предмет не достаёт (x04 пл. 8: хорошо)');
  assert.equal(thingPokes(plan, f, { ...rec, place: [76.05, 33.42, -90] }), null, 'спиной к соседу: предмет смотрит от него');
  assert.equal(thingPokes({ shots: [plan.shots[0], { ...plan.shots[1], actors: {} }] }, f, rec, { more: [{ id: 'V1', place: [73, 33.4, 0] }] })?.id, 'V1', 'и в того, кого вернул тот же проход');
});
