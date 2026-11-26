#!/usr/bin/env node
// Подгонка одной сцены по дублям (список инженера 26.11.2026, п. 11; lib/scenefit.mjs). Студия зовёт её сама после
// «голоса сцены готовы» (bin/scene-voices.mjs) и повторяет отложенную, когда сессия сняла удержание; руками — для повтора.
//   node studio/bin/scenefit.mjs --ep episode1 --scene s04 [--session ИМЯ]   пересобрать план сцены под дубли, сверить постановку
//   node studio/bin/scenefit.mjs status                                       последние подгонки и отложенные
// Коды: 0 план пересобран (одобрение сохранено или решения не было), 3 постановка изменилась (одобрение устарело),
// 4 подгонка ждёт (сцена удержана сессией), 1 не собралось, 2 неверный вызов.
import { parseArgv, sendEvent, sessionName } from '../lib/common.mjs';
import { refitScene, fitLine, fitRuns, pendingFits } from '../lib/scenefit.mjs';

const a = parseArgv(process.argv.slice(2), ['help']);
const cmd = a._?.[0];
const say = (m) => process.stdout.write(`${m}\n`);

if (cmd === 'status') {
  const runs = fitRuns(Date.now() - 7 * 86400000);
  say(`подгонок за 7 дней: ${runs.length}; одобрение сохранено: ${runs.filter((r) => r.ok && r.changed && r.carried).length}; постановка изменилась: ${runs.filter((r) => r.ok && r.changed && r.approvedBefore && !r.carried).length}; не собралось: ${runs.filter((r) => !r.ok && !r.pending && !r.skip).length}`);
  for (const r of runs.slice(-10)) say(`  ${new Date(r.at).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' })} ${fitLine(r)}`);
  const p = Object.entries(pendingFits());
  if (p.length) { say(`отложены (${p.length}):`); for (const [k, x] of p) say(`  ${k}: ${x.why} (с ${new Date(x.since).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' })})`); }
  process.exit(0);
}
const ep = typeof a.ep === 'string' ? a.ep : '', scene = typeof a.scene === 'string' ? a.scene.split('/').pop() : '';
if (a.help || !/^[\w-]+$/.test(ep) || !/^[\w-]+$/.test(scene)) { say('node studio/bin/scenefit.mjs --ep FILM --scene SCENE [--session ИМЯ] | status'); process.exit(a.help ? 0 : 2); }
const r = await refitScene(ep, scene, { by: typeof a.session === 'string' ? sessionName(a.session) : 'студия: подгонка по дублям' });
const line = fitLine(r);
say(line);
if (!r.skip) await sendEvent({ stage: 'plan', status: r.ok ? 'done' : r.pending ? 'progress' : 'error', scene: `${ep}/${scene}`, session: typeof a.session === 'string' ? sessionName(a.session) : 'Студия: подгонка сцены', message: line, source: 'agent' }).catch(() => {});
process.exit(r.skip ? 0 : r.pending ? 4 : !r.ok ? 1 : r.changed && r.approvedBefore && !r.carried ? 3 : 0);
