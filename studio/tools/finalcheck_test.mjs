// Проверка плана финала целиком и ответы подгонки, которые доходят до плана (studio/lib/finalcheck.mjs).
//   node studio/tools/finalcheck_test.mjs
// Эпизод 1, 27.11.2026: финал дважды вставал на куске 1 из 13 (движок проверяет только планы куска), а ответ
// `review.mjs fit --std "silence=..."` до плана финала не доходил. Проба без движка: разбор его вывода, места промахов,
// отметки «сцена и бит» в форме FILM_ACCEPT и файл отметок (в песочнице).
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseCheck, whereIn, tellCheck, marksOf, saveMarks, planMotion, planMotionMisses, motionGoals, tellMotion } from '../lib/finalcheck.mjs';

const OUT = `план ep1-film: пропуски (3: lens 1, blocked 1, slide 1):
  lens в блоке: план 6 с 1.66 по 1.66 с; план 9 с 0.23 по 0.23 с
  blocked JJ: план 3, героя плана 0.60 с закрывает тело MIK (с 0.00 с плана): объектив за чужой спиной или в чужом теле
  slide MIK: план 8, ступни проехали по земле 0.39 стада на ногу при пути тела 0.22
ступни: больше всего проехали у MIK в плане 8: 0.39 стада на ногу при пути тела 0.22
стандарт: промахи (6: hang 1, silence 2, face 1, air 1, still 1):
  hang MIKS: план 4, реплика «Party time! The cake is ALL MINE!» 3.1 с на лице без жеста (движение тела 0.89 стада в секунду, жест от 1)
  silence: план 2, 6.2 с без речи и без действия
  silence: план 7, 5.0 с без речи и без действия
  face art mikey_suit: 1 замечаний к лицам (sick: тон меняется на 79% кожи лица, нужно от 80%)
  air: планы 5 и 6, смена музыки: рядом речь
  still PRI: неподвижен 11% своего времени, норма до 10%
стандарт: предупреждения (2: grip 1, jerk 1; правила на пробе, не останавливают ни черновик, ни финал):
  grip JJ: план 1, предмет в руке
  jerk JJ: план 2, рывок
`;
const c = parseCheck(OUT);
assert.equal(c.ran, true);
assert.deepEqual(c.gaps.map((g) => [g.name, g.rule, g.who, g.shots]), [['lens в блоке', 'lens', 'в блоке', [6, 9]], ['blocked JJ', 'blocked', 'JJ', [3]], ['slide MIK', 'slide', 'MIK', [8]]]);
assert.deepEqual(c.misses.map((m) => [m.name, m.rule, m.shots]), [['hang MIKS', 'hang', [4]], ['silence', 'silence', [2]], ['silence', 'silence', [7]], ['face art mikey_suit', 'face art', []], ['air', 'air', [5, 6]], ['still PRI', 'still', []]],
  'промахи: имя для accept, правило (и из двух слов), планы; предупреждения на пробе в список не идут');
assert.deepEqual([parseCheck('план x: 3 планов, 9.0 с, пропусков нет\nстандарт: выполнен\n').gaps.length, parseCheck('план x: 3 планов, 9.0 с, пропусков нет\nстандарт: выполнен\n').ran], [0, true]);
assert.equal(parseCheck('Error: ENOENT no such file').ran, false, 'сбой запуска не читается как чистый план');

// план фильма: сцена по сценарию (биты), сцена ручной постановки (без битов), смена музыки на стыке a -> hand
const plan = { _scenes: [{ id: 'a', shot0: 1, shot1: 5, beatOf: [0, 0, 1, 2, 3] }, { id: 'hand', shot0: 6, shot1: 9 }], _music: [{ scenes: ['a'] }, { scenes: ['hand'] }] };
assert.deepEqual(whereIn(plan, 4), { scene: 'a', shot: 4, beat: 2 });
assert.deepEqual(whereIn(plan, 7), { scene: 'hand', shot: 2, beat: null });
assert.equal(whereIn(plan, 99), null);
const told = tellCheck({ ...c, plan });
assert.ok(told.includes('[пропуск] a#3(бит 1): blocked JJ') && told.includes('[стандарт] весь фильм: still PRI') && told.includes('[пропуск] hand#1 hand#4: lens в блоке'), told);

// ответы подгонки: отметки «сцена и бит», у ручной сцены её план, смена музыки сценой новой пьесы, мера фильма без места
const marks = marksOf(plan, c.misses, { silence: 'немые растяжки режет монтаж', air: 'смена музыки на склейке сцен', still: 'стоит у алтаря', face: 'лицо не показывается' });
assert.deepEqual(marks, [
  { gap: 'silence', scene: 'a', beat: 0, why: 'немые растяжки режет монтаж' },
  { gap: 'silence', scene: 'hand', shot: 2, why: 'немые растяжки режет монтаж' },
  { gap: 'face art mikey_suit', why: 'лицо не показывается' },
  { gap: 'air', scene: 'hand', why: 'смена музыки на склейке сцен' },
  { gap: 'still PRI', why: 'стоит у алтаря' },
], 'hang без ответа отметки не получает; номера плана фильма в отметках нет');
assert.ok(marks.every((m) => !/@\d+$/.test(m.gap)));

// файл отметок: дописывается, то же место не двоится, новая причина заменяет прежнюю
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'finalcheck-'));
try {
  const file = path.join(dir, 'film-accept.json');
  assert.equal(saveMarks('toy', marks, { file }), 5);
  assert.equal(saveMarks('toy', [{ gap: 'silence', scene: 'a', beat: 0, why: 'другая причина' }, { gap: 'hang MIKS', scene: 'a', beat: 2, why: 'жест в конце' }], { file }), 1);
  const list = JSON.parse(fs.readFileSync(file, 'utf8'));
  assert.equal(list.length, 6);
  assert.equal(list.find((x) => x.gap === 'silence' && x.scene === 'a').why, 'другая причина');
  // film.py читает этот файл вместе с FILM_ACCEPT и ставит отметки на планы фильма нынешней сборки
  const tools = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'series', 'tools');
  const py = `import sys, json, importlib\nsys.path.insert(0, sys.argv[1])\nfilm = importlib.import_module('film')\nscenes = json.loads(sys.argv[2])\nout, lost = film.film_accepts(scenes, ['hand'])\nprint(json.dumps({'out': [x for x in out if x.get('why') in ('другая причина', 'немые растяжки режет монтаж', 'смена музыки на склейке сцен', 'жест в конце', 'стоит у алтаря')], 'lost': lost}, ensure_ascii=False))`;
  const said = execFileSync('python', ['-c', py, tools, JSON.stringify(plan._scenes)], { encoding: 'utf8', env: { ...process.env, FILM_ACCEPT_FILE: file, PYTHONIOENCODING: 'utf-8' } });
  const got = JSON.parse(said.trim().split(/\r?\n/).pop());
  assert.deepEqual(got.out.map((x) => x.gap).sort(), ['air@5', 'air@6', 'hang MIKS@4', 'silence@1', 'silence@2', 'silence@7', 'still PRI'].sort(), 'film.py: отметки файла стали отметками планов фильма');
} finally { fs.rmSync(dir, { recursive: true, force: true }); }

// темп по длинам планов, как его увидит мера готового файла (кадр каждые четверть секунды): 28.11.2026, финал эпизода 1
// нарисовался целиком, собирался 34 минуты и не был принят: «склеек в минуту 28, цель от 30; медиана плана 2 с»
const g = motionGoals();
assert.deepEqual(g, { cutsPerMin: 30, shotMedian: 1.8, shotP90: 3.5 }, 'цели стандарта движка читаются из standard.ts');
const film = (durs) => ({ shots: durs.map((dur) => ({ dur })) });
const fast = planMotion(film(Array(120).fill(1.5)));   // 3 минуты планов по полторы секунды
assert.deepEqual([fast.cutsPerMin, fast.shotMedian, fast.shotP90], [39.7, 1.5, 1.5]);
assert.deepEqual(planMotionMisses(fast, g), []);
const slow = planMotion(film(Array(90).fill(2)));      // те же 3 минуты планами по две секунды
assert.deepEqual([slow.cutsPerMin, slow.shotMedian], [29.7, 2]);
assert.deepEqual(planMotionMisses(slow, g), ['склеек в минуту 29.7, цель от 30', 'медиана плана 2 с, цель до 1.8'], 'те же слова, что у движка');
// склейки в подряд идущих парах кадров мера файла считает одной: четыре склейки за 0,75 с и ещё одна дают две,
// как у плана [2.75, 2, 2]
const burst = planMotion(film([2, 0.25, 0.25, 0.25, 2, 2]));
assert.equal(burst.shots, 6);
assert.equal(burst.cutsPerMin, planMotion(film([2.75, 2, 2])).cutsPerMin);
assert.equal(planMotion(film([])).cutsPerMin, null);
// промах темпа с отметкой motion в плане финал не держит: это предупреждение, у фильма с монтажным листом с адресом меры
const note = tellMotion({ motion: { ...slow, misses: planMotionMisses(slow, g), accepted: true, montage: true, holds: false } }, 'episode1');
assert.ok(/предупреждение/.test(note) && /review\.mjs motion --ep episode1/.test(note), note);
assert.equal(tellMotion({ motion: { ...slow, misses: planMotionMisses(slow, g), accepted: false, montage: false, holds: true } }, 'episode1'), '', 'без отметки это строка списка отказа, а не предупреждение');
assert.equal(tellMotion({ motion: { ...fast, misses: [], accepted: false, montage: false, holds: false } }, 'episode1'), '');
// ответ --std "motion=почему" становится отметкой всего фильма
assert.deepEqual(marksOf(plan, [{ name: 'motion', rule: 'motion', who: '', shots: [], text: 'motion: ...' }], { motion: 'темп по сценарию' }), [{ gap: 'motion', why: 'темп по сценарию' }]);
// film.py: фильм с монтажным листом принимает motion сам; уже записанная отметка остаётся как есть
{
  const tools = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'series', 'tools');
  const py = `import sys, os, json, importlib\nsys.path.insert(0, sys.argv[1])\nfilm = importlib.import_module('film')\nhas = os.path.exists(os.path.join(film.EP, 'edit', 'edl.json'))\nprint(json.dumps({'edl': has, 'auto': [a['gap'] for a in film.montage_accepts([])], 'kept': film.montage_accepts([{'gap': 'motion', 'why': 'рукой'}])}))`;
  const got = JSON.parse(execFileSync('python', ['-c', py, tools], { encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf-8' } }).trim().split(/\r?\n/).pop());
  assert.deepEqual(got.auto, got.edl ? ['motion'] : [], 'монтажный лист есть: отметка motion ставится сама');
  assert.deepEqual(got.kept, []);
}
console.log('finalcheck_test: прошёл (разбор вывода движка, места, отметки «сцена и бит», файл отметок, film.py, темп по длинам планов)');
