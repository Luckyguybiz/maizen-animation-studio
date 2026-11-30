// Тесты движка в воротах слияния (studio/tools/engine-merge.mjs).
//
// Проверка уроков 28.11.2026, главная причина 2: при слиянии ветки в рабочий движок тесты никто не гонял, хуков и CI
// нет. tests/regressions/standard-plan.test.ts стоял красным с 26.11 07:40 (правило frozen поменяли, тест нет): если бы
// нормы faces, face pair или hang снова замолчали, он бы этого не показал, и никто бы не заметил. На рабочем движке
// держалось 12–14 красных тестов сутками. Теперь тесты ветки гонятся перед слиянием, красный тест слияние останавливает.
//
//   runEngineTests(dir)          node --test по набору движка (как npm test) в копии, где выложена ветка
//   testsFor(dir, tip, cacheDir) итог для этой вершины ветки: из файла прошлого прогона того же коммита, иначе прогон
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { readJson, writeJsonAtomic } from './common.mjs';

/** набор тестов движка: те же шаблоны, что у npm test в его package.json */
export const TEST_GLOBS = ['packages/*/test/**/*.test.ts', 'packages/backends/*/test/**/*.test.ts', 'tests/**/*.test.ts'];

/** разбор вывода node --test: { tests, pass, fail, skipped, failing: ['имя (файл:строка)'], ran } */
export function parseTests(out) {
  const text = String(out || ''), num = (k) => { const m = new RegExp(`^ℹ ${k} (\\d+)`, 'm').exec(text); return m ? Number(m[1]) : null; };
  const res = { tests: num('tests'), pass: num('pass'), fail: num('fail'), skipped: num('skipped'), failing: [] };
  const at = text.indexOf('✖ failing tests:');
  if (at >= 0) {
    let where = '';
    for (const line of text.slice(at).split(/\r?\n/)) {
      const w = /^test at (.+)$/.exec(line.trim());
      if (w) { where = w[1].replace(/\\/g, '/').replace(/:\d+$/, ''); continue; }
      const m = /^✖ (.+?) \(\d+(?:\.\d+)?ms\)\s*$/.exec(line);
      if (m) { res.failing.push(`${m[1]}${where ? ` (${where})` : ''}`); where = ''; }
    }
  }
  res.ran = res.tests !== null && res.pass !== null && res.fail !== null;
  return res;
}

/** окружение тестов: без того, что очередь студии ставит своим задачам. 30.11.2026: ворота гонят тесты внутри билета
 *  очереди, очередь даёт детям SANCHO_HEAVY_SLOTS, и два теста замка тяжёлой задачи («одно место, когда не задано»)
 *  падали только в воротах, а поодиночке проходили */
function testEnv() {
  const env = { ...process.env, NODE_NO_WARNINGS: '1' };
  for (const k of ['SANCHO_HEAVY_SLOTS', 'SANCHO_LOCK_DIR']) delete env[k];
  return env;
}

/** прогон тестов движка в папке dir: { ok, ran, tests, pass, fail, skipped, failing, seconds, tail } */
export function runEngineTests(dir, { globs = TEST_GLOBS, timeoutMin = 45 } = {}) {
  const t0 = Date.now();
  const r = spawnSync(process.execPath, ['--test', ...globs], { cwd: dir, encoding: 'utf8', windowsHide: true, maxBuffer: 1 << 28, timeout: timeoutMin * 60000, env: testEnv() });
  const out = `${r.stdout || ''}\n${r.stderr || ''}`, p = parseTests(out);
  return { ...p, ok: p.ran && p.fail === 0 && p.tests > 0, seconds: Math.round((Date.now() - t0) / 1000), at: new Date().toISOString(),
    tail: p.ran ? '' : (r.error ? String(r.error.message) : out.split(/\r?\n/).filter(Boolean).slice(-3).join(' | ')).slice(0, 400) };
}

/**
 * Итог тестов для вершины ветки tip (короткий хэш) в копии dir. Прошлый прогон той же вершины годится: коммит тот же,
 * значит и код тот же (барьер держит единственное место очереди, каждая его минута это ожидание всех рендеров:
 * тесты можно прогнать заранее, `engine-merge.mjs <ветка> --tests`). Возвращает итог с полем cached.
 */
export function testsFor(dir, tip, cacheDir, opts = {}) {
  const file = path.join(cacheDir, `tests-${tip}.json`);
  const was = readJson(file, null);
  if (was && was.head === tip && was.ran && !opts.again) return { ...was, cached: true };
  const res = { head: tip, ...(opts.run || runEngineTests)(dir, opts) };
  fs.mkdirSync(cacheDir, { recursive: true });
  if (res.ran) writeJsonAtomic(file, res);
  return { ...res, cached: false };
}

/** что сказать и можно ли сливать: { ok, lines } */
export function testsVerdict(r) {
  if (!r.ran) return { ok: false, lines: [`тесты движка не запустились или не дошли до конца (${r.tail || 'вывода нет'}): слияние не сделано`] };
  const head = `тесты движка (${r.head}): всего ${r.tests}, проходят ${r.pass}, падают ${r.fail}${r.skipped ? `, пропущено ${r.skipped}` : ''}, ${r.seconds} с${r.cached ? ' (итог прогона этой же вершины)' : ''}`;
  if (r.fail || !r.tests) return { ok: false, lines: [head, `красные тесты, слияние не сделано (${r.fail}):`, ...r.failing.map((x) => `  ${x}`), 'Почини код или тест в ветке и прогони заново (--tests). Красный тест на рабочем движке чинится в тот же день, а не копится.'] };
  return { ok: true, lines: [head] };
}
