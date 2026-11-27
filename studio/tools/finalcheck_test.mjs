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
import { parseCheck, whereIn, tellCheck, marksOf, saveMarks } from '../lib/finalcheck.mjs';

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
console.log('finalcheck_test: прошёл (разбор вывода движка, места, отметки «сцена и бит», файл отметок, film.py)');
