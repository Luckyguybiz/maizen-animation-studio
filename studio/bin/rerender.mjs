#!/usr/bin/env node
// Студия сама перерисовывает устаревшие части (lib/rerender.mjs): план новее ролика, план 10 минут не менялся, очередь
// видеокарты пуста. Сервер студии зовёт run сам; руками — статус и удержание.
//   node studio/bin/rerender.mjs status                                   что устарело и почему ждёт
//   node studio/bin/rerender.mjs hold --scene ep2-beach/x05 --session ИМЯ [--minutes 60]   «не перерисовывать сам»
//        (на время многошаговой правки; снимается сама через 60 минут, не больше 240)
//   node studio/bin/rerender.mjs release --scene ep2-beach/x05            снять удержание
//   node studio/bin/rerender.mjs run --scene ep2-beach/x05                перерисовать часть сейчас (через очередь, после всех)
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseArgv, sendEvent, sessionName, statSafe } from '../lib/common.mjs';
import * as R from '../lib/rerender.mjs';

const STUDIO = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const PROJECT = path.dirname(STUDIO), ENGINE = path.join(PROJECT, 'sancho-engine');
const SESSION = 'Студия: перерисовка';
const a = parseArgv(process.argv.slice(2), ['help', 'json']);
const cmd = a._[0] || 'status';
const say = (s) => process.stdout.write(`${s}\n`);

if (cmd === 'status') {
  const list = R.staleParts();
  if (a.json) { say(JSON.stringify(list, null, 1)); process.exit(0); }
  if (!list.length) say('устаревших частей нет: у всех ролик не старше плана');
  for (const x of list) say(`  ${x.key.padEnd(20)} ${x.reason}, тишина плана ${x.quietMin} мин: ${x.why || 'перерисуется сама, когда очередь опустеет'}`);
  const done = R.runs(Date.now() - 24 * 3600 * 1000);
  if (done.length) say(`за сутки сама перерисовала ${done.filter((x) => x.code === 0).length}, зря (план правили во время рендера) ${done.filter((x) => x.wasted).length}`);
  process.exit(0);
}
if (cmd === 'hold' || cmd === 'release') {
  const key = typeof a.scene === 'string' ? a.scene : '';
  if (!/^[\w-]+\/[\w-]+$/.test(key)) { console.error('--scene фильм/часть'); process.exit(2); }
  if (cmd === 'release') { R.release(key); say(`${key}: удержание снято`); process.exit(0); }
  const h = R.hold(key, { session: sessionName(a.session), minutes: Number(a.minutes) || 60 });
  say(`${key}: сама не перерисуется до ${new Date(h.until).toLocaleTimeString('ru-RU')} (снять раньше: rerender.mjs release --scene ${key})`);
  process.exit(0);
}
if (cmd === 'run') {
  const key = typeof a.scene === 'string' ? a.scene : '';
  const x = R.staleParts().find((p) => p.key === key);
  if (!x) { say(`${key}: часть не устарела (ролик не старше плана) или не найдена`); process.exit(0); }
  const out = path.join(path.dirname(x.video), `${x.id}.new.mp4`);
  const planMs0 = statSafe(x.plan).mtimeMs, t0 = Date.now();
  fs.rmSync(out, { force: true });
  // обычная задача рендера (старшинство и «короткие раньше» в очереди её продвигают); --plan: правка плана, пока задача
  // ждёт, снимает её (её ролик уже никому не нужен)
  const r = spawnSync(process.execPath, [path.join(STUDIO, 'bin', 'gpu.mjs'), 'run', '--session', SESSION, '--label', `сама: перерисовка ${key} (${x.reason})`, '--stage', 'render', '--scene', key, '--plan', x.plan, '--no-progress', '--',
    process.execPath, 'packages/backends/own/tools/render-blocky.ts', x.plan, out, '--lib', x.lib], { cwd: ENGINE, encoding: 'utf8', windowsHide: true, timeout: 3 * 3600 * 1000, maxBuffer: 64 * 1024 * 1024, env: { ...process.env, NODE_NO_WARNINGS: '1' } });
  const sec = Math.round((Date.now() - t0) / 1000);
  const ok = r.status === 0 && (statSafe(out)?.size || 0) > 1000;
  // ролик ставится на место одним переименованием: смотрящий прежнюю версию не ломается
  if (ok) fs.renameSync(out, x.video); else fs.rmSync(out, { force: true });
  const wasted = ok && (statSafe(x.plan)?.mtimeMs || 0) > planMs0 + 1000;
  const tail = `${r.stdout || ''}${r.stderr || ''}`.trim().split('\n').slice(-2).join(' / ').slice(0, 240);
  // падение (не снятие билета правкой плана, код 8): причина, отпечаток плана; хозяину сцены тем же путём, что правки
  const why = ok || r.status === 8 ? null : R.failWhy(`${r.stdout || ''}${r.stderr || ''}`);
  R.logRun({ at: new Date().toISOString(), key, code: r.status, sec, wasted, ...(why ? { why } : {}) });
  if (ok) R.clearFailed(key);
  else if (why) {
    R.markFailed(key, x.plan, { why, code: r.status });
    try {
      const { handOver } = await import('../lib/handed.mjs');
      const h = handOver({ key: `rerender-fail:${key}:${Math.floor(planMs0)}`, kind: 'rerender-fail', scene: key, text: `перерисовка ${key} упала: ${why}. Студия её не повторит, пока план не изменится` });
      if (h.fresh) await sendEvent({ stage: 'render', status: 'error', scene: key, session: SESSION, message: `${key}: перерисовка падает: ${why}; передано «${h.session || 'координатору'}», снова не ставится, пока план не изменится`, source: 'agent' }).catch(() => {});
    } catch { /* передача не записалась */ }
  }
  if (ok) await sendEvent({ stage: 'render', status: 'done', scene: key, session: SESSION, message: `${key}: перерисована сама (${x.reason}), ${sec} с${wasted ? '; план правили во время рендера: перерисуется ещё раз' : ''}. Лист кадров, проверка моделью и сборка фильма идут сами`, source: 'agent' }).catch(() => {});
  else if (r.status !== 8 && !why) await sendEvent({ stage: 'render', status: 'error', scene: key, session: SESSION, message: `${key}: сама не перерисовалась (код ${r.status}): ${tail}`, source: 'agent' }).catch(() => {});
  say(ok ? `${key}: перерисована за ${sec} с${wasted ? ' (зря: план правили во время рендера)' : ''}` : `${key}: не вышло, код ${r.status}: ${tail}`);
  process.exit(ok ? 0 : r.status || 1);
}
say('node studio/bin/rerender.mjs status | hold --scene F/S --session ИМЯ [--minutes 60] | release --scene F/S | run --scene F/S');
process.exit(2);
