#!/usr/bin/env node
// Слияние ветки движка в рабочий движок (sancho-engine, ветка work/win) одной командой и только когда на нём никто
// не рисует. Урок 25.11.2026: слияние посреди рендера даёт кадры двух версий; инженер посчитал процессы рендера,
// увидел три и всё равно слил (замер инженера рендера пришлось повторить). Проверка теперь в софте.
//
//   node studio/tools/engine-merge.mjs work/<тема>              слить (только перемотка вперёд) и отправить на origin
//   node studio/tools/engine-merge.mjs work/<тема> --dry        только проверить: можно ли сейчас
//   node studio/tools/engine-merge.mjs work/<тема> --wait 20    ждать до 20 минут, пока движок освободится, и слить в ту же секунду
//   node studio/tools/engine-merge.mjs --busy                   кто сейчас рисует на рабочем движке
//
// Отказ (код 4), если: на sancho-engine идёт render-blocky без --check (рендер, кадры, сборка); в очереди видеокарты идёт
// или ждёт билет, чья команда или метка называет sancho-engine (без суффикса); рабочая копия движка не чистая; ветка не
// продолжает work/win (нужен перенос). Проверка плана (--check) слиянию не мешает: она не рисует.
// Перед слиянием прогон всех планов обязателен (engine-check.mjs на обоих движках одновременно): команда спрашивает
// файл сравнения ключом --checked <after.json> и отказывает, если он старше 30 минут или снят не с этой вершины ветки
// (или с коммита с тем же содержимым файлов: откат правки проверен прогоном коммита, к которому он возвращает).
// Картинка: прогон парой (engine-check --pair) сверяет ключи кусков каждого плана на обоих движках. Если слияние меняет
// картинку нынешних фильмов, команда печатает, какие планы перерисуются, и отказывает (код 4) без слова, для каких
// роликов правка: --picture "кто сказал и что" (26.11.2026: правка нормы прошла сверку промахов и сменила 161 план
// фильма, который уже рисовался).
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { PROJECT, parseArgv, sendEvent, sessionName } from '../lib/common.mjs';
import { queueState } from '../lib/gpuq.mjs';
import { pictureVerdict } from '../lib/enginekeys.mjs';

const a = parseArgv(process.argv.slice(2), ['dry', 'busy', 'help', 'no-push']);
if (a.help) { console.log(fs.readFileSync(new URL(import.meta.url), 'utf8').split('\n').filter((l) => l.startsWith('//')).map((l) => l.slice(3)).join('\n')); process.exit(0); }
const ENGINE = path.join(PROJECT, 'sancho-engine');
const git = (...args) => execFileSync('git', ['-C', ENGINE, ...args], { encoding: 'utf8', windowsHide: true }).trim();

/** процессы рендера на рабочем движке: render-blocky.ts из папки sancho-engine (не sancho-engine-<тема>), без --check */
function renders() {
  let rows = [];
  try {
    const out = execFileSync('powershell', ['-NoProfile', '-Command', "Get-CimInstance Win32_Process -Filter \"Name='node.exe' OR Name='python.exe' OR Name='python3.exe' OR Name='bash.exe' OR Name='sh.exe'\" | Select-Object ProcessId, CommandLine | ConvertTo-Json -Compress"], { encoding: 'utf8', windowsHide: true, maxBuffer: 1 << 26 });
    const j = JSON.parse(out || '[]');
    rows = Array.isArray(j) ? j : [j];
  } catch (e) { return { error: `процессы не прочитаны: ${String(e.message).split('\n')[0]}` }; }
  // (рендер часто запускают из папки движка относительным путём, без её имени в команде: всё, что не названо копией
  // sancho-engine-<тема>, считается рабочим движком)
  // (26.11.2026: смотрим и python, и bash. Фильм рисуется кусками: render-film.py и render-parts.sh ставят в очередь
  // по одному куску, и между кусками нет ни билета, ни render-blocky; слияние в такую щель дало бы один ролик на двух
  // версиях движка. Сам постановщик кусков жив всё это время: он и есть признак «рисуют»)
  const mine = rows.filter((p) => p && typeof p.CommandLine === 'string' && /render-blocky|cli-blocky|render-film|render-parts/.test(p.CommandLine) && !/sancho-engine-[a-z]/i.test(p.CommandLine) && !/--check(\s|$|")/.test(p.CommandLine));
  return { list: mine.map((p) => ({ pid: p.ProcessId, what: p.CommandLine.replace(/^.*?(render-blocky|cli-blocky|render-film)[^ ]*\s*/, '$1 ').slice(0, 140) })) };
}
/** билеты очереди видеокарты, которые рисуют на рабочем движке */
function tickets() {
  try {
    const q = queueState({ clean: false });
    // (билет рисует на рабочем движке, если он не модель (stage ai) и не назван копией sancho-engine-<тема>: метка
    // «пляж: перерисовка 12 частей» движка не называет, а рисует именно на нём)
    const text = (t) => `${t.label || ''} ${Array.isArray(t.cmd) ? t.cmd.join(' ') : t.cmd || ''}`;
    const onEngine = (t) => t.stage !== 'ai' && !/^LLM |критик|модель /i.test(t.label || '') && !/sancho-engine-[a-z]/i.test(text(t));
    return [...q.running.map((t) => ({ ...t, state: 'идёт' })), ...q.waiting.map((t) => ({ ...t, state: 'ждёт' }))].filter(onEngine).map((t) => ({ id: t.id, state: t.state, label: t.label, session: t.session }));
  } catch { return []; }
}
let R = renders(), T = tickets();
const busyOf = () => [...(R.list || []).map((p) => `процесс ${p.pid}: ${p.what}`), ...T.map((t) => `билет ${t.id} ${t.state}: ${t.label} («${t.session || '?'}»)`)];
let busy = busyOf();
if (a.busy) { console.log(R.error || (busy.length ? busy.join('\n') : 'на рабочем движке сейчас никто не рисует')); process.exit(busy.length ? 4 : 0); }

const branch = a._[0];
if (!branch) { console.error('какую ветку сливать: node studio/tools/engine-merge.mjs work/<тема> [--dry] --checked <после.json>'); process.exit(2); }
const fail = (code, msg) => { console.error(msg); process.exit(code); };
if (R.error) fail(4, `${R.error}: без списка процессов не сливаю`);
// --wait МИНУТ: окно между рендерами короткое (очередь занята почти всегда), руками в него не попасть. Команда ждёт,
// пока на рабочем движке никто не рисует и не ждёт, и сливает в ту же секунду; остальные проверки идут после ожидания
const waitMin = Number(a.wait) || 0;
if (busy.length && waitMin > 0) {
  const until = Date.now() + waitMin * 60000;
  let said = 0;
  while (busy.length && Date.now() < until) {
    if (Date.now() - said > 60000) { said = Date.now(); console.log(`жду свободный движок до ${new Date(until).toLocaleTimeString('ru-RU')}: занят (${busy.length}), первый: ${busy[0].slice(0, 150)}`); }
    await new Promise((r) => setTimeout(r, 5000));
    R = renders(); T = tickets();
    if (R.error) fail(4, `${R.error}: без списка процессов не сливаю`);
    busy = busyOf();
  }
}
if (busy.length) fail(4, `на рабочем движке рисуют, слияние дало бы кадры двух версий:\n  ${busy.join('\n  ')}\nДождись конца или договорись с хозяином рендера.`);
if (git('rev-parse', '--abbrev-ref', 'HEAD') !== 'work/win') fail(2, `рабочий движок не на ветке work/win, а на ${git('rev-parse', '--abbrev-ref', 'HEAD')}`);
const dirty = git('status', '--porcelain', '--untracked-files=no');
if (dirty) fail(4, `рабочая копия движка не чистая:\n${dirty}`);
let tip;
try { tip = git('rev-parse', '--short', branch); } catch { fail(2, `нет ветки ${branch}`); }
const head = git('rev-parse', '--short', 'HEAD');
if (tip === head) { console.log(`work/win уже на ${head}: сливать нечего`); process.exit(0); }
try { git('merge-base', '--is-ancestor', 'HEAD', branch); } catch { fail(4, `${branch} не продолжает work/win (${head}): сначала перенос (git rebase work/win в своей копии) и прогон заново`); }
// прогон всех планов этой вершиной
const checked = typeof a.checked === 'string' ? path.resolve(a.checked) : null;
if (!checked || !fs.existsSync(checked)) fail(4, 'нужен прогон всех планов этой веткой: node studio/tools/engine-check.mjs --engine <копия> --out после.json (одновременно с прогоном рабочего движка), затем --checked после.json');
const run = JSON.parse(fs.readFileSync(checked, 'utf8'));
const ageMin = (Date.now() - fs.statSync(checked).mtimeMs) / 60000;
// (прогон годится и тогда, когда снят с другого коммита с тем же содержимым файлов: откат правки возвращает дерево
// уже проверенного коммита, а новый прогон это ещё восемь минут процессора; 26.11.2026, откат af47405)
const treeOf = (x) => { try { return git('rev-parse', `${x}^{tree}`); } catch { return null; } };
const sameFiles = !!run.engine?.head && treeOf(run.engine.head) !== null && treeOf(run.engine.head) === treeOf(tip);
if (run.engine?.head !== tip && !sameFiles) fail(4, `прогон ${path.basename(checked)} снят с ${run.engine?.head || '?'}, а вершина ${branch} это ${tip}: прогони заново`);
if (run.engine?.dirty) fail(4, `прогон ${path.basename(checked)} снят с незакоммиченными правками: закоммить и прогони заново`);
if (ageMin > 30) fail(4, `прогон ${path.basename(checked)} старше 30 минут (${Math.round(ageMin)} мин): планы сцен за это время изменились, прогони заново`);
const errors = Object.entries(run.plans || {}).filter(([, p]) => p.error).map(([id]) => id);
if (errors.length) fail(4, `в прогоне движок упал на планах: ${errors.join(', ')}`);
// картинка: в каких планах сменятся ключи кусков. Откат к уже проверенному дереву идёт без этой сверки: он возвращает
// картинку, которую то дерево рисовало (и ключи её кусков уже в кэше)
const pic = run.picture, word = typeof a.picture === 'string' ? a.picture.trim() : '';
const verdict = pictureVerdict(pic, { sameBase: !pic || pic.base === head || (treeOf(pic.base) !== null && treeOf(pic.base) === treeOf(head)), revert: sameFiles && run.engine?.head !== tip, word });
for (const l of verdict.lines) console.log(l);
if (!verdict.ok) fail(4, verdict.why);

console.log(`${a.dry ? 'можно сливать' : 'сливаю'}: work/win ${head} -> ${tip} (${branch}); на движке никто не рисует; прогон ${path.basename(checked)} ${Math.round(ageMin)} мин назад, планов ${Object.keys(run.plans || {}).length}`);
if (a.dry) process.exit(0);
// (между проверкой и слиянием прошли миллисекунды: ещё раз, вдруг рендер только что стартовал)
const again = renders();
if (again.error || (again.list || []).length) fail(4, 'за секунду до слияния на движке стартовал рендер: не сливаю');
console.log(git('merge', '--ff-only', branch).split('\n').slice(-1)[0]);
if (!a['no-push']) { try { console.log(execFileSync('git', ['-C', ENGINE, 'push', 'origin', 'work/win'], { encoding: 'utf8', windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] }).trim() || 'отправлено на origin'); } catch (e) { console.error(`слито, но не отправлено: ${String(e.stderr || e.message).split('\n').slice(-2).join(' ')}`); } }
try { await sendEvent({ session: sessionName(a), stage: 'engine', status: 'done', message: `движок: work/win ${head} -> ${git('rev-parse', '--short', 'HEAD')} (${branch})${pic ? `; картинка изменится в ${pic.changed} планах из ${pic.total}${word ? ` (${word})` : ''}` : ''}` }); } catch { /* студия не запущена */ }
console.log(`слито: work/win = ${git('rev-parse', '--short', 'HEAD')}`);
