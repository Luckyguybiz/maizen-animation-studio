#!/usr/bin/env node
// Слияние ветки движка в рабочий движок (sancho-engine, ветка work/win) одной командой и только когда на нём никто
// не рисует. Урок 25.11.2026: слияние посреди рендера даёт кадры двух версий; инженер посчитал процессы рендера,
// увидел три и всё равно слил (замер инженера рендера пришлось повторить). Проверка теперь в софте.
//
//   node studio/tools/engine-merge.mjs work/<тема>              слить (только перемотка вперёд) и отправить на origin
//   node studio/tools/engine-merge.mjs work/<тема> --dry        только проверить: можно ли сейчас
//   node studio/tools/engine-merge.mjs work/<тема> --wait 20    ждать до 20 минут, пока движок освободится, и слить в ту же секунду
//   node studio/tools/engine-merge.mjs --busy                   кто сейчас рисует на рабочем движке
//   node studio/tools/engine-merge.mjs work/<тема> --tests      прогнать тесты движка на вершине ветки заранее (без слияния)
//   node studio/tools/engine-merge.mjs work/<тема> --barrier [--picture "кто сказал и что"] [--dry]
//        сверка и слияние одним билетом очереди: команда встаёт в очередь, в свой черёд (место одно, значит никто не
//        рисует) сама гонит прогон парой рабочим движком и копией ветки и сливает, если ни один план не перестал
//        проходить, пропусков не прибавилось и на картинку есть слово. Окно искать не нужно, прогон не устаревает.
//        Фильм, который рисуется кусками (жив render-film или render-parts), слиянию барьером не мешает: кусок это
//        отдельный билет и отдельный запуск движка, внутри куска версии не смешаются; куски после слияния выйдут на
//        новом движке, а изменённые планы прежних кусков перерисует следующий прогон (их число команда печатает).
//   node studio/tools/engine-merge.mjs work/<тема> --live
//        то же одним обычным билетом, рядом с идущими рендерами: для правки, которую идущий рендер не подхватит.
//        Узел рендера грузит весь свой код при старте (ядро, инструменты, ключи), а страница рендера берёт свои файлы
//        по ходу работы. Поэтому команда отказывает, только если правка трогает файл страницы (список даёт сам движок:
//        rendererSources): тогда нужен барьер. Картинка меняется: нужно то же слово --picture. Барьер ждёт пустую
//        очередь (26.11.2026: за 12 билетами автоперерисовки); идущий рендер дорисует свой ролик прежним движком.
//
// Отказ (код 4), если: на sancho-engine идёт render-blocky без --check (рендер, кадры, сборка); в очереди видеокарты идёт
// или ждёт билет, чья команда или метка называет sancho-engine (без суффикса); рабочая копия движка не чистая; ветка не
// продолжает work/win (нужен перенос). Проверка плана (--check) слиянию не мешает: она не рисует.
// Перед слиянием прогон всех планов обязателен (engine-check.mjs на обоих движках одновременно): команда спрашивает
// файл сравнения ключом --checked <after.json> и отказывает, если он старше 30 минут или снят не с этой вершины ветки
// (или с коммита с тем же содержимым файлов: откат правки проверен прогоном коммита, к которому он возвращает).
// Тесты (30.11.2026, проверка уроков: тесты при слиянии никто не гонял, standard-plan.test.ts стоял красным с 26.11):
// перед слиянием гонятся тесты движка в копии, где выложена ветка (lib/enginetests.mjs, набор как у npm test). Красный
// тест слияние останавливает. Итог помнится по вершине ветки: --tests гонит их заранее, чтобы барьер не держал очередь.
// Картинка: прогон парой (engine-check --pair) сверяет ключи кусков каждого плана на обоих движках. Если слияние меняет
// картинку нынешних фильмов, команда печатает, какие планы перерисуются, и отказывает (код 4) без слова, для каких
// роликов правка: --picture "кто сказал и что" (26.11.2026: правка нормы прошла сверку промахов и сменила 161 план
// фильма, который уже рисовался).
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync, spawnSync } from 'node:child_process';
import { PROJECT, DATA, parseArgv, sendEvent, sessionName, readJson } from '../lib/common.mjs';
import { viaQueue } from '../lib/heavy.mjs';
import { queueState } from '../lib/gpuq.mjs';
import { pictureVerdict, pairBroke } from '../lib/enginekeys.mjs';
import { testsFor, testsVerdict } from '../lib/enginetests.mjs';
import { ownPackages, tellOwn } from '../lib/enginecopy.mjs';

const a = parseArgv(process.argv.slice(2), ['dry', 'busy', 'help', 'no-push', 'barrier', 'live', 'tests']);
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
  // (26.11.2026: строка, которая сама запускает это слияние, не рендер. Оболочка с «git commit -- …/render-blocky.ts &&
  // node engine-merge.mjs» несла имя рендера как путь файла, и слияние отказало само себе: «процесс render-blocky»)
  const mine = rows.filter((p) => p && typeof p.CommandLine === 'string' && /render-blocky|cli-blocky|render-film|render-parts/.test(p.CommandLine) && !/sancho-engine-[a-z]/i.test(p.CommandLine) && !/--check(\s|$|")/.test(p.CommandLine) && !/engine-merge\.mjs/.test(p.CommandLine));
  // (draws: сам рендер. Не рисуют: постановщик кусков, который между кусками только ждёт очередь; билет в ожидании
  // (gpu.mjs и run.mjs держат команду рендера в своей строке, пока ждут место); раскладка по кэшу --cache-plan, которой
  // ждущий билет уточняет свою оценку)
  const draws = (c) => /render-blocky|cli-blocky/.test(c) && !/[\\/]bin[\\/](gpu|run)\.mjs/.test(c) && !/--cache-plan(\s|$|")/.test(c);
  return { list: mine.map((p) => ({ pid: p.ProcessId, draws: draws(p.CommandLine), what: p.CommandLine.replace(/^.*?(render-blocky|cli-blocky|render-film)[^ ]*\s*/, '$1 ').slice(0, 140) })) };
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
if (!branch) { console.error('какую ветку сливать: node studio/tools/engine-merge.mjs work/<тема> [--dry] --checked <после.json> | --barrier'); process.exit(2); }
const fail = (code, msg) => { console.error(msg); process.exit(code); };
if (R.error) fail(4, `${R.error}: без списка процессов не сливаю`);
const treeOf = (x) => { try { return git('rev-parse', `${x}^{tree}`); } catch { return null; } };
// the branch must be checked out in a copy of the engine (its tests and the second half of the pair run there): told
// at once, not at the ticket's turn. 1 Dec 2026: the engineer switched the copy to another branch while work/tint
// waited 42 minutes for its place, and the merge failed in its first second there («сверять нечем»)
if (!git('worktree', 'list', '--porcelain').split(/\r?\n\r?\n/).some((b) => /^branch (.+)$/m.exec(b)?.[1] === `refs/heads/${branch}`)) {
  fail(2, `ветка ${branch} не выложена ни в одну копию движка (git worktree): выложи её (git -C <копия> checkout ${branch}) и не переключай копию, пока билет слияния ждёт очереди`);
}

/** ветка есть, рабочий движок на work/win и чистый, ветка его продолжает -> { tip, head } (или выход) */
function gitChecks() {
  if (git('rev-parse', '--abbrev-ref', 'HEAD') !== 'work/win') fail(2, `рабочий движок не на ветке work/win, а на ${git('rev-parse', '--abbrev-ref', 'HEAD')}`);
  const dirty = git('status', '--porcelain', '--untracked-files=no');
  if (dirty) fail(4, `рабочая копия движка не чистая:\n${dirty}`);
  let tip;
  try { tip = git('rev-parse', '--short', branch); } catch { fail(2, `нет ветки ${branch}`); }
  const head = git('rev-parse', '--short', 'HEAD');
  if (tip === head) { console.log(`work/win уже на ${head}: сливать нечего`); process.exit(0); }
  try { git('merge-base', '--is-ancestor', 'HEAD', branch); } catch { fail(4, `${branch} не продолжает work/win (${head}): сначала перенос (git rebase work/win в своей копии) и прогон заново`); }
  return { tip, head };
}
/** слить, отправить, сказать студии */
async function merge({ head, pic, word, note = '' }) {
  // (между проверкой и слиянием прошли миллисекунды: ещё раз, вдруг рендер только что стартовал)
  const again = renders();
  if (!a.live && (again.error || (again.list || []).some((p) => p.draws || !a.barrier))) fail(4, 'за секунду до слияния на движке стартовал рендер: не сливаю');
  console.log(git('merge', '--ff-only', branch).split('\n').slice(-1)[0]);
  if (!a['no-push']) { try { console.log(execFileSync('git', ['-C', ENGINE, 'push', 'origin', 'work/win'], { encoding: 'utf8', windowsHide: true, stdio: ['ignore', 'pipe', 'pipe'] }).trim() || 'отправлено на origin'); } catch (e) { console.error(`слито, но не отправлено: ${String(e.stderr || e.message).split('\n').slice(-2).join(' ')}`); } }
  try { await sendEvent({ session: sessionName(a), stage: 'engine', status: 'done', message: `движок: work/win ${head} -> ${git('rev-parse', '--short', 'HEAD')} (${branch})${pic ? `; картинка изменится в ${pic.changed} планах из ${pic.total}${word ? ` (${word})` : ''}` : ''}${note}` }); } catch { /* студия не запущена */ }
  console.log(`слито: work/win = ${git('rev-parse', '--short', 'HEAD')}`);
}
const word = typeof a.picture === 'string' ? a.picture.trim() : '';
/** копия движка, где выложена ветка (git worktree) */
const copyOf = () => { const w = git('worktree', 'list', '--porcelain').split(/\r?\n\r?\n/).map((b) => ({ dir: /^worktree (.+)$/m.exec(b)?.[1], ref: /^branch (.+)$/m.exec(b)?.[1] })).find((x) => x.ref === `refs/heads/${branch}`); return w?.dir ? path.resolve(w.dir) : null; };
/**
 * Копия ветки работает своими пакетами движка, а не пакетами рабочего движка (lib/enginecopy.mjs, 30.11.2026: копии
 * делили node_modules рабочего движка, и всё, что зовётся по имени пакета, шло из work/win).
 */
function ownCode(copy) {
  if (!copy) return;
  try { const line = tellOwn(copy, ownPackages(copy, ENGINE)); if (line) console.log(line); } catch (e) { fail(4, `копия ${path.basename(copy)}: свои пакеты движка не подключены (${String(e.message).split(/\r?\n/)[0]}): тесты и сверка шли бы кодом рабочего движка`); }
}
/** ворота тестов: тесты движка на вершине ветки (в её копии) зелёные, иначе выход с кодом 4 */
function testsGate(copy, tip, again = false) {
  if (!copy) fail(2, `ветка ${branch} не выложена ни в одну копию движка (git worktree): тесты гнать не на чем`);
  if (execFileSync('git', ['-C', copy, 'status', '--porcelain', '--untracked-files=no'], { encoding: 'utf8', windowsHide: true }).trim()) fail(4, `в копии ${path.basename(copy)} есть незакоммиченные правки: закоммить, потом тесты`);
  if (execFileSync('git', ['-C', copy, 'rev-parse', '--short', 'HEAD'], { encoding: 'utf8', windowsHide: true }).trim() !== tip) fail(4, `копия ${path.basename(copy)} стоит не на вершине ${branch} (${tip})`);
  ownCode(copy);
  const r = testsFor(copy, tip, path.join(DATA, 'engine-check'), { again });
  const v = testsVerdict(r);
  for (const l of v.lines) console.log(l);
  if (!v.ok) process.exit(4);
}
// --tests: только тесты вершины ветки, заранее (процессор на минуты: через очередь, как прогон планов)
if (a.tests) {
  let tip; try { tip = git('rev-parse', '--short', branch); } catch { fail(2, `нет ветки ${branch}`); }
  if (viaQueue({ label: `тесты движка ${branch} (${tip})`, stage: 'engine' })) await new Promise(() => {});
  testsGate(copyOf(), tip, true);
  process.exit(0);
}

// ------------------------------------------------------------------ барьер: сверка и слияние одним билетом очереди
if (a.barrier || a.live) {
  const { tip, head } = gitChecks();
  if (a.live) {
    // рядом с рендерами: только то, что идущий рендер не подхватит. Страница рендера читает свои файлы по ходу работы:
    // их список даёт движок ветки (те же файлы входят в ключ каждого куска кэша)
    let pageFiles;
    try {
      const wtLive = git('worktree', 'list', '--porcelain').split(/\r?\n\r?\n/).map((b) => ({ dir: /^worktree (.+)$/m.exec(b)?.[1], ref: /^branch (.+)$/m.exec(b)?.[1] })).find((w) => w.ref === `refs/heads/${branch}`)?.dir || ENGINE;
      if (path.resolve(wtLive) !== path.resolve(ENGINE)) ownCode(path.resolve(wtLive));
      const out = execFileSync(process.execPath, ['--no-warnings', '--input-type=module', '-e', "import('./packages/backends/own/src/video.ts').then((v) => console.log(JSON.stringify(v.rendererSources())))"], { cwd: wtLive, encoding: 'utf8', windowsHide: true });
      pageFiles = new Set(JSON.parse(out.slice(out.indexOf('['))).map((f) => path.relative(wtLive, f).split(path.sep).join('/').toLowerCase()));
    } catch (e) { fail(4, `--live: список файлов страницы рендера не получен (${String(e.message).split('\n')[0]}): сливай барьером`); }
    const page = git('diff', '--name-only', `${head}..${tip}`).split(/\r?\n/).filter((f) => f && pageFiles.has(f.toLowerCase()));
    if (page.length) fail(4, `--live нельзя: правка меняет файлы страницы рендера (${page.slice(0, 6).join(', ')}): идущий рендер подхватил бы их на ходу. Сливай барьером: --barrier.`);
  }
  // копия, где выложена ветка: её движком идёт вторая половина прогона
  const wt = git('worktree', 'list', '--porcelain').split(/\r?\n\r?\n/).map((b) => ({ dir: /^worktree (.+)$/m.exec(b)?.[1], ref: /^branch (.+)$/m.exec(b)?.[1] })).find((w) => w.ref === `refs/heads/${branch}`);
  if (!wt?.dir) fail(2, `ветка ${branch} не выложена ни в одну копию движка (git worktree): сверять нечем`);
  const copy = path.resolve(wt.dir);
  ownCode(copy);
  const gitCopy = (...args) => execFileSync('git', ['-C', copy, ...args], { encoding: 'utf8', windowsHide: true }).trim();
  if (gitCopy('status', '--porcelain', '--untracked-files=no')) fail(4, `в копии ${path.basename(copy)} есть незакоммиченные правки: закоммить, потом сливай`);
  // (вес больше любого числа мест: барьер занимает очередь целиком. 26.11.2026 мест стало два, и первый барьер встал
  // рядом с идущей сверкой: отказ через секунду)
  if (viaQueue({ label: `слияние движка ${branch}: сверка парой и слияние (${a.live ? 'рядом с рендерами' : 'барьер'})`, stage: 'engine', ...(a.live ? {} : { weight: 99 }) })) await new Promise(() => {});
  // внутри билета: очередь занята им целиком, значит рисовать может только задача мимо очереди
  const me = process.env.MAIZEN_GPU_TICKET;
  const others = (() => { try { return queueState({ clean: false }).running.filter((t) => t.id !== me && t.stage !== 'ai'); } catch { return []; } })();
  const drawing = (R.list || []).filter((p) => p.draws), drivers = (R.list || []).filter((p) => !p.draws);
  if (!a.live && (others.length || drawing.length)) fail(4, `на рабочем движке рисуют мимо барьера, слияние дало бы кадры двух версий:\n  ${[...others.map((t) => `билет ${t.id}: ${t.label}`), ...drawing.map((p) => `процесс ${p.pid}: ${p.what}`)].join('\n  ')}`);
  if (drivers.length) console.log(`фильм рисуется кусками (${drivers.length} постановщиков живы): куски после слияния выйдут на новом движке, изменённые планы прежних кусков перерисует следующий прогон`);
  const dir = path.join(DATA, 'engine-check');
  fs.mkdirSync(dir, { recursive: true });
  const before = path.join(dir, `merge-${tip}-before.json`), after = path.join(dir, `merge-${tip}-after.json`);
  const check = spawnSync(process.execPath, [path.join(PROJECT, 'studio', 'tools', 'engine-check.mjs'), '--engine', ENGINE, '--out', before, '--pair', copy, '--out-b', after, '--quiet', '--jobs', '2'], { stdio: 'inherit', windowsHide: true });   // (по два плана сразу: барьер держит единственное место очереди, каждая его минута это ожидание всех рендеров; с полуночи 26.11 прогоны движка заняли 52 минуты места из 215)
  if (check.status !== 0) fail(4, `прогон парой не прошёл (код ${check.status}): слияние не сделано`);
  const B = readJson(before, null), F = readJson(after, null);
  if (!B || !F || F.engine?.head !== tip || B.engine?.head !== head) fail(4, 'прогон парой снят не с тех коммитов (движок сдвинулся во время прогона?): слияние не сделано');
  // что считается поломкой: движок упал на плане, план проходил и перестал, пропусков стало больше
  const { broke, missPlus } = pairBroke(B, F);
  console.log(`прогон парой: планов ${Object.keys(F.plans || {}).length}, сломалось ${broke.length}, промахов норм прибавилось ${missPlus} (подробно: node studio/tools/engine-check.mjs --diff "${before}" "${after}")`);
  if (broke.length) fail(4, `сверка нашла поломку, слияние не сделано:\n  ${broke.join('\n  ')}`);
  testsGate(copy, tip);
  const verdict = pictureVerdict(F.picture, { sameBase: F.picture?.base === head, word });
  for (const l of verdict.lines) console.log(l);
  if (!verdict.ok) fail(4, verdict.why);
  if (a.dry) { console.log(`можно сливать: work/win ${head} -> ${tip} (${branch})`); process.exit(0); }
  console.log(`сливаю ${a.live ? 'рядом с рендерами' : 'барьером'}: work/win ${head} -> ${tip} (${branch})`);
  await merge({ head, pic: F.picture, word, note: drivers.length ? '; слито между кусками фильма' : '' });
  process.exit(0);
}

// ------------------------------------------------------------------ обычное слияние: по готовому прогону, на свободном движке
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
if (busy.length) fail(4, `на рабочем движке рисуют, слияние дало бы кадры двух версий:\n  ${busy.join('\n  ')}\nДождись конца, договорись с хозяином рендера или сливай барьером (--barrier: сверка и слияние одним билетом очереди).`);
const { tip, head } = gitChecks();
// прогон всех планов этой вершиной
const checked = typeof a.checked === 'string' ? path.resolve(a.checked) : null;
if (!checked || !fs.existsSync(checked)) fail(4, 'нужен прогон всех планов этой веткой: node studio/tools/engine-check.mjs --engine <копия> --out после.json (одновременно с прогоном рабочего движка), затем --checked после.json');
const run = JSON.parse(fs.readFileSync(checked, 'utf8'));
const ageMin = (Date.now() - fs.statSync(checked).mtimeMs) / 60000;
// (прогон годится и тогда, когда снят с другого коммита с тем же содержимым файлов: откат правки возвращает дерево
// уже проверенного коммита, а новый прогон это ещё восемь минут процессора; 26.11.2026, откат af47405)
const sameFiles = !!run.engine?.head && treeOf(run.engine.head) !== null && treeOf(run.engine.head) === treeOf(tip);
if (run.engine?.head !== tip && !sameFiles) fail(4, `прогон ${path.basename(checked)} снят с ${run.engine?.head || '?'}, а вершина ${branch} это ${tip}: прогони заново`);
if (run.engine?.dirty) fail(4, `прогон ${path.basename(checked)} снят с незакоммиченными правками: закоммить и прогони заново`);
if (ageMin > 30) fail(4, `прогон ${path.basename(checked)} старше 30 минут (${Math.round(ageMin)} мин): планы сцен за это время изменились, прогони заново`);
testsGate(copyOf(), tip);
const errors = Object.entries(run.plans || {}).filter(([, p]) => p.error).map(([id]) => id);
if (errors.length) fail(4, `в прогоне движок упал на планах: ${errors.join(', ')}`);
// картинка: в каких планах сменятся ключи кусков. Откат к уже проверенному дереву идёт без этой сверки: он возвращает
// картинку, которую то дерево рисовало (и ключи её кусков уже в кэше)
const pic = run.picture;
const verdict = pictureVerdict(pic, { sameBase: !pic || pic.base === head || (treeOf(pic.base) !== null && treeOf(pic.base) === treeOf(head)), revert: sameFiles && run.engine?.head !== tip, word });
for (const l of verdict.lines) console.log(l);
if (!verdict.ok) fail(4, verdict.why);

console.log(`${a.dry ? 'можно сливать' : 'сливаю'}: work/win ${head} -> ${tip} (${branch}); на движке никто не рисует; прогон ${path.basename(checked)} ${Math.round(ageMin)} мин назад, планов ${Object.keys(run.plans || {}).length}`);
if (a.dry) process.exit(0);
await merge({ head, pic, word });
