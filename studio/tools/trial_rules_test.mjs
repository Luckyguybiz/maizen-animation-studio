// Правила на пробе: слово аниматора по каждой строке при сдаче листа и счёт точности (studio/lib/sheets.mjs).
//   node studio/tools/trial_rules_test.mjs
// Проверка уроков 28.11.2026, главная причина 1: 21 правило стандарта стоит на пробе, их строки никто не читал (в плане
// вышедшей свадьбы без ответа grip, crowd 4, back 7, jerk 89). Слово нужно по каждой строке; слово можно дать на всё
// правило сцены; шумное правило слова не просит; точное готово к снятию с пробы. Проба в песочнице данных студии.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const box = fs.mkdtempSync(path.join(os.tmpdir(), 'trial-'));
process.env.STUDIO_DATA_DIR = path.join(box, 'data');
process.env.STUDIO_SERIES_DIR = path.join(box, 'series');
fs.mkdirSync(path.join(box, 'data', 'sheets', 'toy'), { recursive: true });
const S = await import('../lib/sheets.mjs');

try {
  // строки: промахи «висит» и все предупреждения, по порядку; обычный промах стандарта в список не идёт (он отвечается --std)
  const std = {
    misses: [{ rule: 'hang', text: 'JJ: план 3, реплика на лице без жеста', shot: 3 }, { rule: 'float', text: 'CAKE: план 2 с 0.50 по 1.20 с висит, ничего не касается', shot: 2 }],
    warnings: [{ rule: 'jerk', text: 'JJ: план 1, голова прыгает', shot: 1 }, { rule: 'grip', text: 'MIKS: план 4, торт в теле до 0.71 стада', shot: 4 }, { rule: 'jerk', text: 'MIK: план 5, корень прыгает', shot: 5 },
      { rule: 'flight', text: 'BALL: план 6, предмет висит в воздухе 0.4 с', shot: 6 }, { rule: 'newrule', text: 'X: план 7', shot: 7 }],
  };
  const lines = S.airLines(std);
  assert.deepEqual(lines.map((l) => [l.n, l.rule, l.air, l.shot]), [[1, 'float', true, 2], [2, 'jerk', false, 1], [3, 'grip', false, 4], [4, 'jerk', false, 5], [5, 'flight', true, 6], [6, 'newrule', false, 7]]);
  assert.deepEqual([lines[0].ru, lines[1].ru, lines[2].ru, lines[5].ru], ['висит в воздухе', 'рывок', 'предмет не в кисти', 'newrule'], 'имя правила по-русски; незнакомое правило своим именем');
  assert.deepEqual([lines[0].from, lines[0].to], [0.5, 1.2]);
  assert.equal(S.trialLines, S.airLines);

  // слова: по номеру, по нескольким, на всё правило сцены; своё слово строки главнее слова на правило
  const w = (state, text) => ({ state, text });
  const words = S.trialWords(lines, { 1: w('known', 'задумано: торт летит'), jerk: w('false', 'ложная: голова поворачивается к говорящему'), 4: w('fix', 'исправлю: уберу подскок'), 3: w('fix', 'исправлю: торт в руки'),
    5: w('known', 'задумано: мяч брошен'), 6: w('false', 'ложная: правило новое') }, 'toy/s1');
  assert.deepEqual(Object.fromEntries(Object.entries(words).map(([n, v]) => [n, [v.state, v.rule]])), { 1: ['known', 'float'], 2: ['false', 'jerk'], 3: ['fix', 'grip'], 4: ['fix', 'jerk'], 5: ['known', 'flight'], 6: ['false', 'newrule'] });
  assert.equal(words[2].line, lines[1].text, 'у слова записан текст строки');
  // без слова лист не сдаётся: названы строки и их правила
  assert.throws(() => S.trialWords(lines, { 1: w('known', 'задумано: торт') }, 'toy/s1'), /правила на пробе: нет слова по строкам 2, 3, 4, 5, 6 из 6 \(jerk: 2, 4; grip: 3; flight: 5; newrule: 6\)/);
  assert.throws(() => S.trialWords(lines, { 9: w('known', 'задумано: x') }, 'toy/s1'), /--air 9: такой строки нет/);
  assert.throws(() => S.trialWords(lines, { crowd: w('false', 'ложная: x') }, 'toy/s1'), /строк правила crowd в этой сцене нет/);
  assert.throws(() => S.trialWords(lines, { jerk: { state: 'ok', text: 'ок' } }, 'toy/s1'), /нужно «исправлю/);
  // шумное правило слова не просит
  const muted = lines.map((l) => ({ ...l, muted: l.rule === 'jerk' }));
  assert.throws(() => S.trialWords(muted, { 1: w('known', 'задумано: торт') }, 'toy/s1'), /нет слова по строкам 3, 5, 6 из 6/);
  assert.deepEqual(Object.keys(S.trialWords(muted, { 1: w('known', 'задумано: a'), 3: w('fix', 'исправлю: b'), 5: w('known', 'задумано: c'), 6: w('false', 'ложная: d') }, 'toy/s1')), ['1', '3', '5', '6']);
  assert.deepEqual(S.trialWords([], undefined, 'toy/s1'), {}, 'строк нет: слов не нужно');

  // слово находится по тексту строки, когда номера сдвинулись
  assert.equal(S.wordOf({ 7: { state: 'false', text: 'ложная: x', line: lines[2].text } }, lines[2]).text, 'ложная: x');
  assert.equal(S.wordOf({ 3: { state: 'false', text: 'ложная: про другую строку', line: 'другая строка' } }, lines[2]), null);

  // счёт точности по словам в записанных проверках листов: точное, шумное, мало слов
  const dir = path.join(box, 'data', 'sheets', 'toy');
  const rec = (rule, falses, total) => Object.fromEntries(Array.from({ length: total }, (_, i) => [i + 1, { state: i < falses ? 'false' : i % 2 ? 'fix' : 'known', text: 'x', rule }]));
  fs.writeFileSync(path.join(dir, 'a.check.json'), JSON.stringify({ items: { air: rec('grip', 1, 20) } }));
  fs.writeFileSync(path.join(dir, 'b.check.json'), JSON.stringify({ items: { air: rec('jerk', 17, 20) } }));
  fs.writeFileSync(path.join(dir, 'c.check.json'), JSON.stringify({ items: { air: { ...rec('float', 6, 27), 99: { state: 'known', text: 'x', rule: 'crowd' } } } }));
  await new Promise((r) => setTimeout(r, 3100));   // (счёт помнится три секунды)
  const p = S.airPrecision();
  assert.deepEqual([p.grip.words, p.grip.falses, p.grip.ready, p.grip.muted], [20, 1, true, false], 'ложных 5%: точное');
  assert.deepEqual([p.jerk.words, p.jerk.falses, p.jerk.ready, p.jerk.muted], [20, 17, false, true], 'ложных 85%: шумит');
  assert.deepEqual([p.float.words, p.float.falses, p.float.ready, p.float.muted], [27, 6, false, false], 'ложных 22%: ни точное, ни шумное');
  assert.deepEqual([p.crowd.words, p.crowd.ready, p.crowd.muted], [1, false, false], 'мало слов');
  assert.equal(p.grip.fix + p.grip.known, 19);

  // сколько строк правил стоит в проверках стандартом
  fs.writeFileSync(path.join(dir, 's1.std.json'), JSON.stringify(std));
  fs.writeFileSync(path.join(dir, '_film.std.json'), JSON.stringify(std));
  assert.deepEqual(S.trialSeen('toy'), { float: 1, jerk: 2, grip: 1, flight: 1, newrule: 1 }, 'общий файл фильма (_film) дважды не считается');
  assert.deepEqual(S.trialSeen('nofilm'), {});
  console.log('trial_rules_test: прошёл (строки всех правил на пробе, слово по номеру и на правило, шумное без слова, счёт точности)');
} finally { fs.rmSync(box, { recursive: true, force: true }); }
