#!/usr/bin/env node
// Порядок фильма (решения владельца 25.11.2026): анимация (черновик по расчётной длине реплик) -> одобрение анимации ->
// голоса (только одобренные реплики) -> подгонка по дублям и финальный рендер анимации -> монтаж и звук -> одобрение
// монтажа. Монтаж делается только после принятого финала анимации.
//   node studio/bin/review.mjs gate --ep episode1 --for voices    код 0: анимация одобрена, голоса заказывать можно; код 6: нельзя
//   node studio/bin/review.mjs gate --ep ep2-beach --for voices --scene part5   то же для одной сцены (решение владельца 26.11.2026:
//                                                                 сцена доводится целиком; голоса её реплик по одобрению этой сцены)
//   node studio/bin/review.mjs scenes --ep episode1 [--json]      сцены фильма и решение по каждой (одобрена, ждёт решения, ...)
//   node studio/bin/review.mjs owner-said --ep ep2-beach --scene part5 --quote "..."   одобрение одной сцены словами владельца
//   node studio/bin/review.mjs fit --ep episode1                  планы пересобраны под длины дублей: перенести одобрение на них
//                                                                 (проверяется: постановка та же, у всех реплик дубли) и начать финал
//   node studio/bin/review.mjs gate --ep ep2-beach --for montage   код 0: финал анимации принят, монтировать можно;
//                                                                   код 6: нельзя (и почему). Это ворота series/tools/cut.py.
//   node studio/bin/review.mjs owner-said --ep ep2-beach --what montage --quote "..."   одобрение монтажа словами владельца
// Одобрение черновика анимации (порядок: черновик -> одобрение владельца или менеджера -> чистовой, он запускается сам).
//   node studio/bin/review.mjs status [--ep episode1] [--json]   что нарисовано, что решили и как идёт финальный рендер
//   node studio/bin/review.mjs gate [--ep episode1] [--print P]  код 0: чистовой можно; код 6: нельзя (и почему)
//   node studio/bin/review.mjs owner-said --ep episode1 --quote "слова владельца из чата"
//        одобрение, данное владельцем словами в чате, а не кнопкой: цитата обязательна и видна в студии.
//        Агент сам себе одобрение не ставит; без слов владельца эта команда не применяется.
// Одобряет владелец (вкладка «Эпизод» или страница /review) или менеджер (сайт проверки) кнопкой «Всё готово: запустить
// финальный рендер 4K». После одобрения сервер студии сам запускает чистовой (lib/finalrun.mjs): второй раз руками его
// запускать не надо. Подробно: studio/README.md, раздел «Черновик, одобрение и финальный рендер».
import path from 'node:path';
import { parseArgv, api, PROJECT, SERIES } from '../lib/common.mjs';
import { filmReview, decide, byRu, animationFinal, montageReview, assetsReview, voicesState, fit, sameStaging, sceneReviews, decideScene } from '../lib/review.mjs';
import { sheetMisses } from '../lib/assets.mjs';
import { sessionName } from '../lib/common.mjs';
import { finalState, finalWords } from '../lib/finalrun.mjs';

const a = parseArgv(process.argv.slice(2), ['json', 'help', 'all']);

/**
 * Промахи по времени речи (wpm, speech, silence) при сдаче сцены без дублей откладываются до подгонки (lib/sheets.mjs);
 * держит их подгонка (координатор 26.11.2026): после пересборки планов по дублям фильм проверяется стандартом, и
 * одобрение не переносится, пока такие промахи есть и не отмечены --std «правило=почему так оставлено». true — держат.
 */
/**
 * С 27.11.2026 подгонку держит проверка всего плана финала (lib/finalcheck.mjs; координатор, заметки #325 и #326): финал
 * эпизода 1 дважды вставал на куске 1 из 13, потому что движок при рендере проверяет только планы своего куска. Здесь
 * весь план проверяется теми же ключами, что у финала, до переноса одобрения; пропуски и промахи называются сразу все.
 * Ответ --std «правило=почему» теперь доходит до плана финала: отметки пишутся в series/<фильм>/film-accept.json, план
 * пересобирается (film.py читает их вместе с FILM_ACCEPT) и проверяется ещё раз. Пропуск (blocked, lens, slide) ответом
 * --std не снимается: его чинит план сцены (fix.mjs). true — держит.
 */
async function finalHolds() {
  const { finalCheck, tellCheck, tellMotion, marksOf, saveMarks, marksFile } = await import('../lib/finalcheck.mjs');
  let c;
  try { c = await finalCheck(ep); } catch (e) { console.error(`подгонка: одобрение не перенесено, стандарт финала не проверен: ${e.message}`); return true; }
  if (!c) return false;   // фильм из частей: плана фильма нет, отдельного финала тоже
  if (!c.ran) { console.error(`подгонка: одобрение не перенесено, проверка всего плана движком не прошла: ${c.tail}`); return true; }
  const answers = {};
  const argv = process.argv.slice(2);
  for (let i = 0; i < argv.length; i++) {
    const v = argv[i] === '--std' ? argv[++i] : argv[i].startsWith('--std=') ? argv[i].slice(6) : null;
    const m = v ? /^\s*([a-z]+)\s*=\s*([\s\S]+)$/.exec(v) : null;
    if (m) answers[m[1]] = m[2].trim();
  }
  const answered = c.misses.filter((x) => answers[x.rule.split(' ')[0]]);
  if (answered.length) {
    const marks = marksOf(c.plan, answered, answers), added = saveMarks(ep, marks, { by: `review.mjs fit --std (${sessionName(typeof a.session === 'string' ? a.session : undefined)})` });
    for (const [rule, why] of Object.entries(answers)) { const n = answered.filter((x) => x.rule.split(' ')[0] === rule).length; if (n) console.log(`стандарт финала, ${rule}: оставлено (${why}), промахов ${n}`); }
    console.log(`ответы --std записаны отметками плана: ${path.relative(PROJECT, marksFile(ep))} (отметок ${marks.length}, новых ${added}); план фильма пересобирается с ними`);
    const { execFileSync } = await import('node:child_process');
    try {
      const said = execFileSync('python', [path.join('series', 'tools', 'film.py'), '--size', `${c.plan.width}x${c.plan.height}`], { cwd: PROJECT, encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf-8' }, stdio: ['ignore', 'pipe', 'pipe'] });
      console.log(`  ${said.split(/\r?\n/).filter((l) => /^фильм: /.test(l)).pop() || 'film.py: план собран'}`);
    } catch (e) { console.error(`подгонка: одобрение не перенесено, план с отметками не собрался (python series/tools/film.py): ${String(e.stderr || e.message).trim().split(/\r?\n/).pop()}`); return true; }
    c = await finalCheck(ep);
    if (!c?.ran) { console.error(`подгонка: одобрение не перенесено, проверка пересобранного плана не прошла: ${c?.tail || ''}`); return true; }
  }
  if (tellMotion(c, ep)) console.log(tellMotion(c, ep));
  if (c.ok) { console.log(`стандарт финала: весь план чист (план ${c.print}, ${c.plan.shots.length} планов, проверка ${c.seconds} с)`); return false; }
  console.error(`подгонка: одобрение не перенесено, финал на этом плане не начнётся или не будет принят: пропусков ${c.gaps.length}, промахов стандарта ${c.misses.length} (весь план ${c.print}, проверка ${c.seconds} с):\n${tellCheck(c)}\n`
    + 'Пропуски чинит план сцены (node series/tools/fix.mjs <сцены> --film). Промах стандарта исправь в плане или оставь с причиной: --std "правило=почему так" (отметка дойдёт до плана финала).');
  return true;
}
const [cmd] = a._;
const ep = typeof a.ep === 'string' ? a.ep : 'episode1';

/**
 * Ворота голосов держит реплика без дубля, в тексте которой не речь (lib/speechtext.mjs; заметки #180, #184: «Zzz»
 * голос читает буквами, «ACHOO» не похож на чих). Ворота заказа отказали бы ей в момент её заказа, посреди прохода;
 * здесь все такие реплики фильма (или сцен scenes) называются до первого заказа, со звуком игры на замену. Текст
 * отказа или null.
 */
async function voiceTextHolds(scenes) {
  const { speechTextMisses, tellSpeechText } = await import('../lib/speechtext.mjs');
  const bad = speechTextMisses(ep, scenes ? { scenes } : {});
  if (!bad.length) return null;
  return `голоса не заказываются: в тексте ${bad.length} ${bad.length === 1 ? 'реплики' : 'реплик'} без дубля не речь (голос прочтёт это буквами):\n${tellSpeechText(bad)}\n`
    + 'Убери звук тела из текста реплики (слова рядом остаются речью) и поставь его звуком игры в это место; ремарку в звёздочках перенеси в постановку. Весь список: node studio/bin/review.mjs lines --ep ' + ep;
}

function tellMontage() {
  const fin = animationFinal(ep), m = montageReview(ep), v = voicesState(ep);
  return [`  голоса: реплик ${v.lines}, с дублем ${v.voiced}${v.complete ? '' : `, без дубля ${v.lines - v.voiced}`}`,
    `  финал анимации: ${fin.accepted ? 'ПРИНЯТ' : 'не принят'} (${fin.why})`,
    `  монтаж: ${m.stateRu}${m.record && !m.early ? `; решение: ${m.record.status === 'approved' ? `одобрен ${byRu(m.record.by, true)}` : `нужны правки (${byRu(m.record.by)})`} ${new Date(m.record.time).toLocaleString('ru-RU')}` : ''}`].join('\n');
}
function tell(r) {
  if (!r) return `${ep}: нет ни плана фильма (render/film.json), ни списка частей (scenes/film-list.txt)`;
  if (r.kind === 'parts') {
    const out = [`${ep}: анимация (${r.blender ? `фильм Blender, ${r.parts} сцен` : `сборка ${r.parts} частей`}): ${r.stateRu} (отпечаток ${r.print})`];
    if (r.draft) out.push(`  сборка: ${r.draft.name}, ${new Date(r.draft.mtime).toLocaleString('ru-RU')}`);
    if (r.record) out.push(`  решение: ${r.record.status === 'approved' ? `одобрено ${byRu(r.record.by, true)}` : `нужны правки (${byRu(r.record.by)})`} ${new Date(r.record.time).toLocaleString('ru-RU')}${r.staleApproval ? ' (части изменились после одобрения: оно устарело)' : ''}`);
    return out.join('\n');
  }
  const out = [`${ep}: ${r.stateRu} (план ${r.print})`];
  if (r.draft) out.push(`  черновик: ${r.draft.name}, ${new Date(r.draft.mtime).toLocaleString('ru-RU')}${r.draftFresh ? ', по текущему плану' : `, по старому плану ${r.draft.source || '?'}`}`);
  if (r.pieces.length) out.push(`  кусков черновика: ${r.pieces.length}`);
  if (r.record) out.push(`  решение: ${r.record.status === 'approved' ? `одобрено ${byRu(r.record.by, true)}` : `нужны правки (${byRu(r.record.by)})`} ${new Date(r.record.time).toLocaleString('ru-RU')}${r.record.quote ? `: «${r.record.quote}»` : ''} по плану ${r.record.source}${r.staleApproval ? ', план с тех пор изменён' : ''}`);
  if (r.approved) out.push(`  ${finalWords(finalState(ep, { print: r.print }))}`);
  return out.join('\n');
}

if (!cmd || a.help) {
  console.log('node studio/bin/review.mjs status|gate [--ep episode1] [--json]\nnode studio/bin/review.mjs owner-said --ep episode1 --quote "слова владельца"');
  process.exitCode = cmd ? 0 : 2;
} else if (cmd === 'status') {
  const r = filmReview(ep);
  console.log(a.json ? JSON.stringify({ animation: r, animationFinal: animationFinal(ep), montage: montageReview(ep) }, null, 1) : `${tell(r)}\n${tellMontage()}`);
} else if (cmd === 'gate' && a.for === 'animation') {
  // ворота анимации (правило владельца 26.11.2026): ставить и рисовать сцены можно, когда лист героев и реквизита
  // одобрен и планы используют только то, что в листе
  const rv = assetsReview(ep), misses = rv.state === 'none' ? [] : sheetMisses(ep);
  if (rv.approved && !misses.length) { console.log(`анимацию ставить можно: ${rv.stateRu} ${byRu(rv.record.by, true)}, в планах только то, что в листе`); process.exitCode = 0; }
  else {
    console.error(`анимация не начинается: ${rv.stateRu}${misses.length ? `; в планах есть то, чего нет в листе (${misses.length}):\n  ${misses.slice(0, 12).map((x) => x.text).join('\n  ')}` : ''}.\n` +
      'Порядок (правило владельца 26.11.2026): сценарий -> подготовка: лист героев, костюмов и предметов с карточками (node studio/tools/assets.mjs) -> владелец одобряет лист -> анимация.');
    process.exitCode = 6;
  }
} else if (cmd === 'scenes') {
  // сцены фильма и решение по каждой (одобрение по сценам, решение владельца 26.11.2026)
  const r = sceneReviews(ep);
  if (a.json) console.log(JSON.stringify(r, null, 1));
  else {
    for (const x of r.scenes) console.log(`  ${x.approved ? 'ок ' : x.state === 'waiting' ? '?  ' : '   '} ${x.id.padEnd(8)} ${x.stateRu}${x.by ? ` (${x.by}${x.time ? `, ${new Date(x.time).toLocaleString('ru-RU')}` : ''})` : ''}  ${x.title}`);
    console.log(`${ep}: одобрено сцен ${r.approved} из ${r.total}, ждут решения ${r.scenes.filter((x) => x.state === 'waiting' || x.state === 'changes').length}`);
  }
} else if (cmd === 'gate' && a.for === 'voices' && typeof a.scene === 'string') {
  // ворота голосов одной сцены: её реплики заказываются, когда одобрена эта сцена (а не весь фильм)
  const id = a.scene.includes('/') ? a.scene.split('/').pop() : a.scene;
  const sc = sceneReviews(ep).scenes.find((x) => x.id === id);
  const notSaid = sc?.approved ? await voiceTextHolds([id]) : null;
  if (notSaid) { console.error(notSaid); process.exitCode = 6; }
  else if (sc?.approved) { console.log(`голоса сцены ${ep}/${id} заказывать можно: сцена одобрена (${sc.by}${sc.time ? `, ${new Date(sc.time).toLocaleString('ru-RU')}` : ''})`); process.exitCode = 0; }
  else {
    console.error(`голоса сцены ${ep}/${id} не заказываются: ${sc ? `сцена ${sc.stateRu}` : 'такой сцены у фильма нет (review.mjs scenes --ep ' + ep + ')'}.\n` +
      'Порядок (решение владельца 26.11.2026): сцена нарисована -> лист кадров и самопроверка -> владелец или менеджер одобряет сцену -> голоса её реплик.');
    process.exitCode = 6;
  }
} else if (cmd === 'gate' && a.for === 'voices') {
  // ворота заказа голосов: дубли заказываются только для фильма с одобренной анимацией (одобренные реплики)
  const r = filmReview(ep);
  const allowed = r?.approved || (r?.record?.status === 'approved' && !sameStaging(ep).length);
  const notSaid = allowed ? await voiceTextHolds(null) : null;
  if (notSaid) { console.error(notSaid); process.exitCode = 6; }
  else if (allowed) { console.log(`голоса заказывать можно: анимация ${ep} одобрена ${byRu(r.record.by, true)}`); process.exitCode = 0; }
  else {
    console.error(`голоса не заказываются: анимация ${ep} ещё не одобрена (${r ? r.stateRu : 'нет плана фильма'}).\n` +
      'Порядок (решение владельца 25.11.2026): черновик анимации по расчётной длине реплик -> одобрение анимации -> голоса только для одобренных реплик -> подгонка и финал.');
    process.exitCode = 6;
  }
} else if (cmd === 'lines') {
  // реплики фильма, в тексте которых не речь (звук тела, ремарка): до заказа голосов; --all: и уже озвученные
  const { speechTextMisses, tellSpeechText } = await import('../lib/speechtext.mjs');
  const bad = speechTextMisses(ep, { all: !!a.all });
  if (a.json) console.log(JSON.stringify(bad, null, 1));
  else if (!bad.length) console.log(`${ep}: в тексте реплик${a.all ? '' : ' без дубля'} только речь`);
  else console.error(`${ep}: не речь в тексте ${bad.length} ${bad.length === 1 ? 'реплики' : 'реплик'}${a.all ? '' : ' без дубля'}:\n${tellSpeechText(bad)}`);
  process.exitCode = bad.some((x) => !x.voiced) ? 7 : 0;
} else if (cmd === 'final-check') {
  // весь план финала теми же ключами, что у чистового рендера: что остановит финал, списком и до его запуска
  const { finalCheck, tellCheck, tellMotion } = await import('../lib/finalcheck.mjs');
  const c = await finalCheck(ep);
  if (a.json) console.log(JSON.stringify(c ? { ok: c.ok, ran: c.ran, print: c.print, seconds: c.seconds, gaps: c.gaps, misses: c.misses, motion: c.motion } : null, null, 1));
  else if (!c) console.log(`${ep}: плана фильма нет (фильм из частей): отдельного финала и проверки его плана нет`);
  else if (!c.ran) console.error(`${ep}: проверка всего плана движком не прошла: ${c.tail}`);
  else if (c.ok) console.log(`${ep}: финал начнётся: весь план чист (план ${c.print}, ${c.plan.shots.length} планов, проверка ${c.seconds} с)`);
  else console.error(`${ep}: финал на этом плане не начнётся или не будет принят: пропусков ${c.gaps.length}, промахов стандарта ${c.misses.length} (план ${c.print}, проверка ${c.seconds} с):\n${tellCheck(c)}`);
  if (c && !a.json && tellMotion(c, ep)) console.log(tellMotion(c, ep));
  process.exitCode = !c || c.ok ? 0 : c.ran ? 7 : 5;
} else if (cmd === 'motion') {
  // Движение готового ролика мерой движка (та же, что у финала): у фильма с монтажным листом темп делает монтаж, и
  // норма меряется на нём, а не на финале анимации (координатор 27.11.2026). --file: другой ролик.
  const { fileMotion } = await import('../lib/finalcheck.mjs');
  const mr = montageReview(ep);
  const file = typeof a.file === 'string' ? path.resolve(a.file) : mr?.draft?.name ? path.join(SERIES, ep, 'edit', mr.draft.name) : null;
  if (!file) { console.error(`${ep}: монтажа ещё нет (series/${ep}/edit/${ep}-montage.mp4): мерить нечего; другой ролик: --file <путь>`); process.exitCode = 5; }
  else {
    let r; try { r = await fileMotion(file); } catch (e) { console.error(`движение не измерено: ${e.message}`); process.exitCode = 5; }
    if (r) {
      const s = r.stats;
      if (a.json) console.log(JSON.stringify({ file, ...r }, null, 1));
      else console.log(`${ep}: ${path.basename(file)}, ${Math.round(s.seconds)} с: склеек в минуту ${s.cutsPerMin}, медиана плана ${s.shotLen.median} с, 90% планов короче ${s.shotLen.p90} с, изменение кадра ${s.diff.p50}, неподвижных участков ${s.stillRuns}\n`
        + (r.misses.length ? `  норму движения не держит: ${r.misses.join('; ')}` : '  норму движения держит'));
      process.exitCode = r.misses.length ? 7 : 0;
    }
  }
} else if (cmd === 'fit' && await finalHolds()) {
  process.exitCode = 6;
} else if (cmd === 'fit') {
  // планы пересобраны под длины дублей: перенос одобрения на них; сервер после этого сам начинает финальный рендер
  let r, viaServer = false;
  try { const res = await api('POST', '/api/review', { ep, action: 'fit', by: sessionName(typeof a.session === 'string' ? a.session : undefined) }); r = res.review; viaServer = true; if (res.finalStart) console.log(res.finalStart.started ? 'Финальный рендер запущен студией.' : `Финальный рендер не запущен: ${res.finalStart.why || res.finalStart.reason || ''}`); }
  catch (e) { if (e.http) { console.error(e.message); process.exitCode = 6; } else { try { r = fit(ep, { by: sessionName(typeof a.session === 'string' ? a.session : undefined) }); } catch (e2) { console.error(e2.message); process.exitCode = 6; } } }
  if (r) { console.log(tell(r)); console.log(tellMontage()); if (!viaServer) console.log('Сервер студии не отвечает: подгонка записана в файл, финальный рендер сам не начался.'); }
} else if (cmd === 'gate' && a.for === 'piece') {
  // ворота финала одного куска (список инженера 26.11.2026, п. 12; слово координатора): все сцены куска одобрены (в том
  // числе «с правками» и подогнанные по дублям) и у всех их реплик есть дубли. Финал фильма целиком — общие ворота ниже.
  //   node studio/bin/review.mjs gate --ep episode1 --for piece --scenes s04,s05
  const ids = String(typeof a.scenes === 'string' ? a.scenes : '').split(',').map((x) => x.trim().split('/').pop()).filter(Boolean);
  const all = sceneReviews(ep).scenes, bad = [];
  for (const id of ids) {
    const sc = all.find((x) => x.id === id);
    if (!sc) bad.push(`${id}: такой сцены у фильма нет`);
    else if (!sc.approved) bad.push(`${id}: ${sc.stateRu}`);
    else if (sc.voiced && sc.voiced.voiced < sc.voiced.lines) bad.push(`${id}: дубли у ${sc.voiced.voiced} реплик из ${sc.voiced.lines}`);
  }
  // стандарт планов куска (холостой прогон 26.11.2026): render-blocky --final не начнёт план с промахом без accept в
  // плане; ворота говорят это до очереди, со строкой, которую вписать
  let std = [];
  if (ids.length && !bad.length) {
    try {
      const Sh = await import('../lib/sheets.mjs');
      const plan = JSON.parse((await import('node:fs')).readFileSync((await import('node:path')).join((await import('../lib/common.mjs')).SERIES, ep, 'render', 'film.json'), 'utf8'));
      const mine = (plan._scenes || []).filter((s) => ids.includes(s.id));
      if (mine.length) {
        await Sh.filmStdFull(ep);   // кэш проверки всего фильма по нынешнему film.json (около полутора минут, если устарел)
        std = Sh.finalMisses(ep, Math.min(...mine.map((s) => s.shot0)), Math.max(...mine.map((s) => s.shot1))) || [];
        if (std.length) bad.push(`стандарт: ${std.length} промахов без accept в плане — render-blocky --final их не пропустит:\n  ${Sh.acceptHints(ep, std).join('\n  ')}`);
      }
    } catch (e) { console.error(`стандарт куска не проверен: ${e.message}`); }
  }
  if (!ids.length) { console.error('--scenes: сцены куска через запятую'); process.exitCode = 2; }
  else if (!bad.length) { console.log(`финал куска можно: сцены ${ids.join(', ')} одобрены, у реплик есть дубли, стандарт без промахов`); process.exitCode = 0; }
  else { console.error(`финал куска не начат: ${bad.join('; ')}`); process.exitCode = 6; }
} else if (cmd === 'gate' && a.for === 'montage') {
  // ворота монтажа: монтировать можно только фильм, у которого принят финал анимации
  const fin = animationFinal(ep);
  if (fin.accepted) { console.log(`монтировать можно: ${ep}: ${fin.why}`); process.exitCode = 0; }
  else {
    console.error(`монтаж не начат: у фильма ${ep} не принят финал анимации (${fin.why}).\n` +
      'Порядок (правило владельца 25.11.2026): аниматор собирает анимацию -> владелец или менеджер одобряет её на сайте проверки -> финальный рендер анимации -> монтаж и звук -> одобрение монтажа.');
    process.exitCode = 6;
  }
} else if (cmd === 'gate') {
  const r = filmReview(ep);
  // --print: the print the caller is about to draw (render-film.py) must be the approved one
  const want = typeof a.print === 'string' ? a.print : null;
  if (r?.approved && want && want !== r.print) { console.error(`чистовой 4K не начат: рисуется отпечаток ${want}, одобрен ${r.print}`); process.exitCode = 6; }
  else if (r?.approved && !voicesState(ep).complete) {
    const v = voicesState(ep);
    console.error(`чистовой не начат: анимация одобрена, но дублей нет у ${v.lines - v.voiced} реплик из ${v.lines} (${v.missing.slice(0, 3).join('; ')}). Сначала голоса (монтажёр), потом подгонка (review.mjs fit) и финал.`);
    process.exitCode = 6;
  }
  else if (r?.approved) { console.log(`чистовой можно: черновик плана ${r.print} одобрен ${byRu(r.record.by, true)}, ${new Date(r.record.time).toLocaleString('ru-RU')}, у всех реплик дубли`); process.exitCode = 0; }
  else {
    console.error(`чистовой 4K не начат: черновик текущего плана ещё не одобрен ни владельцем, ни менеджером.\n${tell(r)}\n` +
      'Порядок: черновик (python series/tools/render-film.py --quality draft) -> владелец или менеджер смотрит его и жмёт «Всё готово: запустить финальный рендер 4K» -> чистовой запускается сам.');
    process.exitCode = 6;
  }
} else if (cmd === 'owner-said' && typeof a.scene === 'string') {
  // одобрение одной сцены словами владельца из чата: цитата обязательна, решение идёт через сервер (лента, сайт)
  const quote = typeof a.quote === 'string' ? a.quote.trim() : '';
  const id = a.scene.includes('/') ? a.scene.split('/').pop() : a.scene;
  if (quote.length < 3) { console.error('нужна цитата владельца: --quote "..."'); process.exitCode = 2; }
  else {
    let r;
    try { r = (await api('POST', '/api/review', { ep, scene: id, action: 'approve', by: 'owner-chat', quote })).scenes; }
    catch (e) { if (e.http) { console.error(e.message); process.exitCode = 1; } else { try { r = decideScene(ep, id, 'approve', { by: 'owner-chat', note: `«${quote.slice(0, 300)}»` }); } catch (e2) { console.error(e2.message); process.exitCode = 1; } } }
    if (r?.scene) console.log(`${ep}/${id}: ${r.scene.stateRu}; одобрено сцен ${r.approved} из ${r.total}`);
  }
} else if (cmd === 'owner-said') {
  const quote = typeof a.quote === 'string' ? a.quote.trim() : '';
  if (quote.length < 3) { console.error('нужна цитата владельца: --quote "..."'); process.exitCode = 2; }
  else {
    let r, viaServer = false;
    const what = a.what === 'montage' ? 'montage' : a.what === 'assets' ? 'assets' : 'animation';
    try { r = (await api('POST', '/api/review', { ep, action: 'approve', by: 'owner-chat', quote, what })).review; viaServer = true; }
    catch (e) {
      // сервер студии на коде до фильмов Blender (04.12.2026) отвечает 409 «одобрять нечего»: если этот код одобрение
      // принимает (фильм Blender), оно пишется в файл тем же decide; финал sancho оно не запускает (kind 'parts')
      const bl = e.http && what === 'animation' ? filmReview(ep) : null;
      if (bl?.blender && bl.draftFresh) { r = decide(ep, 'approve', { by: 'owner-chat', quote, what }); console.log('Сервер студии ещё на старом коде (до фильмов Blender): одобрение записано в файл напрямую.'); }
      else if (e.http) { console.error(e.message); process.exitCode = 1; } else r = decide(ep, 'approve', { by: 'owner-chat', quote, what });
    }
    if (r && (what === 'montage' || what === 'assets')) { console.log(`${ep}: ${r.stateRu}`); r = null; }
    if (r && r.kind === 'parts' && r.blender) { console.log(tell(r)); console.log('Анимация одобрена (фильм Blender): финальный рендер sancho не запускается, голоса сами не заказываются. Ворота голосов (gate --for voices) теперь «можно», но заказывает голоса только тот, кому владелец дал слово на расход.'); r = null; }
    if (r && r.kind === 'parts') { console.log(tell(r)); console.log('Анимация одобрена: части уже в финальном размере, фильм можно монтировать.'); r = null; }
    if (r) console.log(tell(r));
    if (r && viaServer) console.log('Финальный рендер 4K сервер студии запускает сам сразу после одобрения: второй раз его запускать не надо.');
    else if (r) console.log('Сервер студии не отвечает: одобрение записано в файл, финальный рендер сам не начался (python series/tools/render-film.py --quality final).');
  }
} else { console.error(`нет команды ${cmd}`); process.exitCode = 2; }
