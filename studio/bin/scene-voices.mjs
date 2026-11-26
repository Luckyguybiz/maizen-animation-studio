#!/usr/bin/env node
// Голоса сцены сами после её одобрения (решение владельца 26.11.2026, CLAUDE.md ea59a23): как только владелец или
// менеджер одобрил сцену, студия запускает заказ монтажёра для реплик этой сцены (series/<фильм>/voice/order-v4-isolated.py:
// только реплики сцены без дубля v4 того же текста, ворота eleven_gate с бюджетом и одобрением сцены, дубли ставит в
// takes.json только этой сцене) через run.mjs (это сеть, не видеокарта), а потом пишет аниматору в ленту «голоса сцены
// готовы, подгони». Сервер студии зовёт эту команду сам из решения по сцене; руками — для повтора.
//   node studio/bin/scene-voices.mjs --ep episode1 --scene s04 [--dry]
// Коды заказа: 0 готово, 4 ворота не пустили (ничего не заказано), 1 часть реплик без дубля (повтор закажет остальное).
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseArgv, sendEvent } from '../lib/common.mjs';
import { refitScene, fitLine } from '../lib/scenefit.mjs';

const STUDIO = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const PROJECT = path.dirname(STUDIO);
const SESSION = 'Студия: голоса сцены';
const a = parseArgv(process.argv.slice(2), ['dry', 'help']);
const ep = typeof a.ep === 'string' ? a.ep : '', scene = typeof a.scene === 'string' ? a.scene.split('/').pop() : '';
if (a.help || !/^[\w-]+$/.test(ep) || !/^[\w-]+$/.test(scene)) { console.log('node studio/bin/scene-voices.mjs --ep FILM --scene SCENE [--dry]'); process.exit(a.help ? 0 : 2); }
const key = `${ep}/${scene}`;
const tool = path.join(PROJECT, 'series', ep, 'voice', 'order-v4-isolated.py');
const say = (m) => process.stdout.write(`${m}\n`);
const event = (status, message) => sendEvent({ stage: 'voice', status, scene: key, session: SESSION, message, source: 'agent' }).catch(() => {});

if (!fs.existsSync(tool)) {
  // у фильма нет заказа по сцене (пляж: все 325 реплик уже с дублями; его заказ монтажёр делает своим инструментом)
  say(`${key}: у фильма нет заказа голосов по сцене (series/${ep}/voice/order-v4-isolated.py), голоса сами не заказываются`);
  process.exit(0);
}
const VENV = 'E:/ai-voice/.venv/Scripts/python.exe';
const py = fs.existsSync(VENV) ? VENV : 'python';
const args = [path.join(STUDIO, 'bin', 'run.mjs'), '--session', SESSION, '--stage', 'voice', '--scene', key, '--',
  py, tool, '--ep', ep, '--scene', scene, '--session', SESSION, ...(a.dry ? ['--dry'] : [])];
const t = Date.now();
const r = spawnSync(process.execPath, args, { cwd: PROJECT, encoding: 'utf8', windowsHide: true, timeout: 2 * 3600 * 1000, maxBuffer: 32 * 1024 * 1024, env: { ...process.env, PYTHONIOENCODING: 'utf-8' } });
const out = `${r.stdout || ''}${r.stderr || ''}`.trim();
const tail = out.split('\n').filter(Boolean).slice(-3).join(' / ').slice(0, 300);
const min = ((Date.now() - t) / 60000).toFixed(1);
say(out.split('\n').slice(-12).join('\n'));
if (a.dry) { say(`${key}: проба заказа, код ${r.status}`); process.exit(r.status ?? 1); }
// подгонка плана сцены под дубли сама (список инженера, п. 11): stagekit и film.py, сверка постановки по битам
const refit = async () => {
  let f;
  try { f = await refitScene(ep, scene); } catch (e) { f = { ep, scene, ok: false, why: e.message }; }
  const line = fitLine(f);
  say(line);
  if (!f.skip) await sendEvent({ stage: 'plan', status: f.ok ? 'done' : f.pending ? 'progress' : 'error', scene: key, session: 'Студия: подгонка сцены', message: line, source: 'agent' }).catch(() => {});
  return f;
};
if (r.status === 0) {
  await event('done', `${key}: голоса сцены готовы (дубли v4 в takes.json, ${min} мин); план сцены под дубли студия подгоняет сама`);
  await refit();
} else if (r.status === 4) {
  await event('error', `${key}: голоса не заказаны, ворота не пустили: ${tail}`);
} else if (r.status === 1) {
  await event('progress', `${key}: часть реплик без дубля (${tail}); повтор закажет остальное: node studio/bin/scene-voices.mjs --ep ${ep} --scene ${scene}`);
  await refit();   // пришедшие дубли уже в плане: длины по ним
} else {
  await event('error', `${key}: заказ голосов упал (код ${r.status}): ${tail}`);
}
process.exit(r.status ?? 1);
