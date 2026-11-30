// Тесты движка в воротах слияния (studio/lib/enginetests.mjs).
//   node studio/tools/enginetests_test.mjs
// Проверка уроков 28.11.2026, причина 2: тесты при слиянии не гонялись, красный тест стоял сутками. Проба на выдуманной
// копии движка в песочнице: зелёный набор пропускает, красный останавливает и называет тест, итог помнится по вершине.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { parseTests, runEngineTests, testsFor, testsVerdict, TEST_GLOBS } from '../lib/enginetests.mjs';

const box = fs.mkdtempSync(path.join(os.tmpdir(), 'enginetests-'));
try {
  const dir = path.join(box, 'engine'), put = (rel, text) => { fs.mkdirSync(path.dirname(path.join(dir, rel)), { recursive: true }); fs.writeFileSync(path.join(dir, rel), text); };
  const head = "import { test } from 'node:test';\nimport assert from 'node:assert/strict';\n";
  put('packages/core/test/sum.test.ts', `${head}test('sum works', () => { const n: number = 1 + 1; assert.equal(n, 2); });\n`);
  put('packages/backends/own/test/stage.test.ts', `${head}test('the stage stands', () => { assert.ok(true); });\ntest('a second one', () => { assert.ok(true); });\n`);
  put('tests/regressions/plan.test.ts', `${head}test('the standard on a plan', () => { assert.equal('frozen A: план 3', 'frozen A: план 3'); });\n`);
  assert.deepEqual(TEST_GLOBS.length, 3);

  // зелёный набор: все три места набора найдены, слияние можно
  const green = runEngineTests(dir);
  assert.deepEqual([green.ran, green.ok, green.tests, green.pass, green.fail, green.failing], [true, true, 4, 4, 0, []], JSON.stringify(green));
  assert.equal(testsVerdict({ ...green, head: 'abc1234' }).ok, true);
  assert.match(testsVerdict({ ...green, head: 'abc1234' }).lines[0], /тесты движка \(abc1234\): всего 4, проходят 4, падают 0/);

  // красный тест останавливает и назван вместе с файлом
  put('tests/regressions/plan.test.ts', `${head}test('the standard on a plan', () => { assert.equal('frozen A: план 3', 'frozen A: план 1'); });\n`);
  const red = runEngineTests(dir);
  assert.deepEqual([red.ran, red.ok, red.tests, red.pass, red.fail], [true, false, 4, 3, 1], JSON.stringify(red));
  assert.equal(red.failing.length, 1);
  assert.match(red.failing[0], /^the standard on a plan \(.*tests\/regressions\/plan\.test\.ts:\d+\)$/);
  const v = testsVerdict({ ...red, head: 'abc1234' });
  assert.equal(v.ok, false);
  assert.ok(v.lines.some((l) => /красные тесты, слияние не сделано \(1\)/.test(l)) && v.lines.some((l) => l.includes('the standard on a plan')));

  // итог помнится по вершине ветки: тот же коммит второй раз не гонится; другая вершина гонится
  let runs = 0;
  const run = (d) => { runs++; return runEngineTests(d); };
  const cache = path.join(box, 'cache');
  const first = testsFor(dir, 'abc1234', cache, { run });
  const again = testsFor(dir, 'abc1234', cache, { run });
  assert.deepEqual([first.cached, again.cached, runs, again.fail, again.failing.length], [false, true, 1, 1, 1]);
  testsFor(dir, 'def5678', cache, { run });
  testsFor(dir, 'abc1234', cache, { run, again: true });
  assert.equal(runs, 3, 'другая вершина и прогон заново (--tests) гонят тесты');

  // набор не запустился или пуст: это не «зелёный»
  assert.equal(testsVerdict({ head: 'x', ...parseTests('Error: Cannot find module') }).ok, false);
  const empty = runEngineTests(path.join(box, 'nothing'));
  assert.equal(empty.ok, false, 'папки нет: не зелёный');
  assert.deepEqual(parseTests('ℹ tests 0\nℹ pass 0\nℹ fail 0\n').ran, true);
  assert.equal(testsVerdict({ head: 'x', ...parseTests('ℹ tests 0\nℹ pass 0\nℹ fail 0\n'), seconds: 1 }).ok, false, 'ни одного теста: не зелёный');
  console.log('enginetests_test: прошёл (зелёный набор, красный тест с именем и файлом, память по вершине, пустой набор не зелёный)');
} finally { fs.rmSync(box, { recursive: true, force: true }); }
