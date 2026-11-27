#!/usr/bin/env node
// Чистовой рендер фильма с проверкой всего плана до него. Студия запускает финал этой командой (lib/finalrun.mjs).
//
//   node studio/bin/final-go.mjs --ep episode1
//
// Эпизод 1, 27.11.2026: финал дважды вставал на куске 1 из 13. Движок при рендере проверяет пропуски и стандарт только
// у планов своего куска, поэтому каждое новое место находилось отдельным запуском: очередь видеокарты, отказ, правка,
// подгонка, снова запуск. Здесь весь план проверяется теми же ключами за один проход процессора (около 220 с на 741
// план, без видеокарты) и при отказе называются сразу все места. План чист: начинается render-film.py --quality final,
// его код возврата возвращается как есть. Проверка не запустилась: рендер всё равно начинается (движок проверит кусок сам).
import { spawn } from 'node:child_process';
import path from 'node:path';
import { parseArgv, PROJECT } from '../lib/common.mjs';
import { finalCheck, tellCheck, tellMotion } from '../lib/finalcheck.mjs';

const a = parseArgv(process.argv.slice(2), ['help']);
const ep = typeof a.ep === 'string' ? a.ep : 'episode1';
const stamp = () => new Date().toLocaleTimeString('ru-RU');

let c = null;
try { c = await finalCheck(ep); } catch (e) { console.log(`${stamp()} проверка всего плана не запустилась (${e.message}): рендер начинается, движок проверит каждый кусок сам`); }
if (c?.ran && !c.ok) {
  // (слова «чистовой 4K не начат» читает студия: lib/finalrun.mjs, parseFinalLog)
  console.log(`${stamp()} чистовой 4K не начат: по всему плану пропусков ${c.gaps.length}, промахов стандарта ${c.misses.length} (план ${c.print}, проверка ${c.seconds} с, видеокарта не занималась). Все места:`);
  console.log(tellCheck(c, { limit: 200 }));
  console.log('Пропуски чинит план сцены (node series/tools/fix.mjs <сцены> --film); промах стандарта правится в плане или оставляется с причиной при подгонке: node studio/bin/review.mjs fit --std "правило=почему так".');
  process.exit(7);
}
if (c?.ran) {
  console.log(`${stamp()} весь план чист (план ${c.print}, проверка ${c.seconds} с): рендер начинается`);
  if (tellMotion(c, ep)) console.log(`${stamp()} ${tellMotion(c, ep)}`);
} else if (c) console.log(`${stamp()} проверка всего плана не прошла (${c.tail}): рендер начинается, движок проверит каждый кусок сам`);

// (STUDIO_FINAL_RENDER_CMD: массив JSON, программа и аргументы вместо рендера, для проб)
let cmd = ['python', path.join('series', 'tools', 'render-film.py'), '--quality', 'final'];
if (process.env.STUDIO_FINAL_RENDER_CMD) { try { const v = JSON.parse(process.env.STUDIO_FINAL_RENDER_CMD); if (Array.isArray(v) && v.length && v.every((x) => typeof x === 'string')) cmd = v; } catch { /* */ } }
const child = spawn(cmd[0], cmd.slice(1), { cwd: PROJECT, stdio: 'inherit', windowsHide: true });
child.on('error', (e) => { console.log(`ОШИБКА запуска render-film.py: ${e.message}`); process.exit(1); });
child.on('close', (code) => process.exit(code ?? 1));
