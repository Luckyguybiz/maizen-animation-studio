#!/usr/bin/env node
// Лист кадров сцены и самопроверка аниматора перед сдачей (studio/lib/sheets.mjs; задача владельца 26.11.2026: «глаза до
// владельца»: аниматор сам смотрит каждый план до того, как ролик увидит владелец).
//
//   node studio/bin/sheet.mjs make --scene ep2-beach/part5         снять лист сцены (три кадра на план, одна картинка)
//   node studio/bin/sheet.mjs make --film episode1                 листы всех сцен фильма (снимаются только устаревшие)
//   node studio/bin/sheet.mjs show --scene ep2-beach/part5         где картинка и что на ней проверять
//   node studio/bin/sheet.mjs check --scene ep2-beach/part5 --session "ИМЯ" --ok all     (или --ok faces,action,grip,float,empty,heads)
//        [--issue "grip=план 5: лопата в спине"] [--known "empty=план 2: пауза перед криком, так задумано"]
//   node studio/bin/sheet.mjs status --film episode1 [--json]      по каждой сцене: лист, проверка, открытые ошибки
//   node studio/bin/sheet.mjs gate --film episode1                 можно ли сдавать анимацию (код 0 да, 6 нет)
//
// Порядок аниматора: нарисовал сцену -> make -> открой картинку (Read) и пройди КАЖДЫЙ план по классам ниже -> check.
// Нашёл ошибку: --issue, исправь план, перерисуй, снова make и check. Сдача анимации (event.mjs --stage animation
// --status done --scene <фильм>) не принимается, пока у каждой сцены нет свежей проверки без --issue.
// Лист снимается сам: студия снимает его после каждого нового ролика сцены (сервер, раз в минуту). Проверка без
// --issue сама сдаёт сцену (событие animation/done со сценой), и сцена идёт к владельцу на решение.
// Классы: faces (лица видны), action (действие понятно), grip (предмет в кисти), float (никто не висит и не пропал),
// empty (нет пустых и скучных кадров), heads (нет чужих голов у объектива).
import { parseArgv, sessionName, sendEvent } from '../lib/common.mjs';
import * as S from '../lib/sheets.mjs';
import { openaiEnabled, OFF_WHY } from '../lib/oaicheck.mjs';
import { viaQueue } from '../lib/heavy.mjs';

const a = parseArgv(process.argv.slice(2), ['json', 'help', 'force', 'no-ai']);
const cmd = a._[0];
const list = (v) => (v === undefined || v === true ? [] : Array.isArray(v) ? v : [v]);
const say = (s) => process.stdout.write(`${s}\n`);

function usage(code = 2) {
  say(`node studio/bin/sheet.mjs make --scene FILM/SCENE | --film FILM [--force]
node studio/bin/sheet.mjs show --scene FILM/SCENE
node studio/bin/sheet.mjs check --scene FILM/SCENE --session NAME --ok all|${S.CHECKS.map((c) => c.id).join(',')} [--issue "класс=план N: что не так"] [--known "класс=план N: почему так оставлено"]
node studio/bin/sheet.mjs status --film FILM [--json]
node studio/bin/sheet.mjs gate --film FILM
Классы: ${S.CHECKS.map((c) => `${c.id} (${c.ru})`).join(', ')}`);
  return code;
}

/** 1 строка, 2 строки, 5 строк */
const lines = (n) => (n % 10 === 1 && n % 100 !== 11 ? 'строка' : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 10 || n % 100 >= 20) ? 'строки' : 'строк');

async function aiOf(sc) {
  try {
    const r = await S.aiCheck(sc);
    const by = S.aiByClass(r);
    say(`  модель ${r.model}: кадров ${r.frames}, находок ${r.findings.length}${r.errors.length ? `, без ответа ${r.errors.length}` : ''} (${r.sec} с)${Object.keys(by).length ? `: ${Object.entries(by).map(([k, l]) => `${k} ${l.length}`).join(', ')}` : ''}`);
  } catch (e) { say(`  проверка моделью не вышла: ${e.message.split('\n')[0]}`); }
}

async function main() {
  if (!cmd || a.help) return usage(a.help ? 0 : 2);
  // переданные сессии правки печатаются и здесь (Р16)
  if (typeof a.session === 'string') try { await (await import('../lib/noteflow.mjs')).tellHanded(sessionName(a.session)); } catch { /* */ }
  if (cmd === 'make') {
    // --scenes k1,k2: несколько сцен одним запуском (сервер студии снимает так листы, которым нужна проверка моделью)
    const scenes = typeof a.scenes === 'string' ? a.scenes.split(',').map((k) => S.sceneOf(k.trim())) : typeof a.scene === 'string' ? [S.sceneOf(a.scene)] : typeof a.film === 'string' ? S.filmScenes(a.film) : [];
    if (!scenes.length || scenes.some((x) => !x)) { console.error(`нет сцены: ${a.scene || a.film} (status --film покажет сцены фильма)`); return 2; }
    // лист сцены это ~2 с ffmpeg (кадры из куска ролика): до 12 сцен снимаются сразу, не ожидая видеокарты за рендерами
    // (26.11.2026: 11 листов эпизода 1 стояли в очереди за рендерами больше 6 минут); больше — через очередь
    const stale = scenes.filter((sc) => { const st = S.sceneState(sc); return st.state !== 'novideo' && (a.force || !st.sheet?.fresh); });
    if (stale.length > 12 && viaQueue({ label: `листы кадров ${a.film || a.scene}: ${stale.length} сцен`, stage: 'sheet', scene: a.film || a.scene, session: typeof a.session === 'string' ? a.session : undefined })) return new Promise(() => {});
    let made = 0, kept = 0;
    for (const sc of scenes) {
      const st = S.sceneState(sc);
      if (st.state === 'novideo') { say(`${sc.key}: ролика нет, пропущено`); continue; }
      if (!a.force && st.sheet?.fresh) { kept++; continue; }
      const t = Date.now();
      try { const m = await S.makeSheet(sc); made++; say(`${sc.key}: лист ${m.image} (${m.shots} планов, ${((Date.now() - t) / 1000).toFixed(1)} с)`); }
      catch (e) { console.error(`${sc.key}: лист не снят: ${e.message.split('\n')[0]}`); process.exitCode = 1; continue; }
      // стандарт финала по плану сцены (render-blocky --check, секунды процессора): промахи ложатся рядом с листом
      try { const r = await S.stdCheck(sc); if (r) say(`  стандарт: промахов ${r.misses.length}${r.misses.length ? ` (${Object.entries(S.stdByRule(r)).map(([k, l]) => `${k} ${l.length}`).join(', ')})` : ''}, предупреждений ${r.warnings.length}`); }
      catch (e) { say(`  стандарт не проверен: ${e.message.split('\n')[0]}`); }
      // «висит в воздухе»: красная рамка у кадра и подпись с номером строки на листе
      try { const k = await S.markAir(sc); if (k) say(`  правила на пробе: ${k} ${lines(k)} — на листе у кадра; при сдаче слово по каждой (sheet.mjs show)`); } catch (e) { say(`  метки правил на пробе не легли: ${e.message.split('\n')[0]}`); }
      // темп сцены против эталона (п. 20): совет, сдачу не держит
      for (const l of S.tempoLines(S.sceneTempo(sc))) say(`  ${l}`);
      // проверка кадров листа моделью OpenAI (lib/oaicheck.mjs): находки ложатся в лист, check потребует их отметить
      if (!a['no-ai'] && openaiEnabled()) await aiOf(sc);
    }
    if (scenes.length > 1) say(`снято ${made}, свежих уже было ${kept}`);
    if (scenes.length === 1 && made) say(`Открой картинку, пройди каждый план по классам (sheet.mjs show), запиши: sheet.mjs check --scene ${scenes[0].key} ...`);
    return process.exitCode || 0;
  }
  // air: метки «висит в воздухе» на уже снятые листы (фильм или сцена), без пересъёмки
  if (cmd === 'air') {
    const scenes = typeof a.scene === 'string' ? [S.sceneOf(a.scene)] : typeof a.film === 'string' ? S.filmScenes(a.film) : [];
    if (!scenes.length || scenes.some((x) => !x)) { console.error('нужно --scene FILM/SCENE или --film FILM'); return 2; }
    let total = 0, sheets = 0;
    for (const sc of scenes) { try { const k = await S.markAir(sc); if (k) { total += k; sheets++; say(`${sc.key}: ${k}`); } } catch (e) { say(`${sc.key}: ${e.message.split('\n')[0]}`); } }
    say(`метки «висит в воздухе»: ${total} ${lines(total)}, листов ${sheets}`);
    return 0;
  }
  // trial: счёт точности правил на пробе по словам аниматоров и сколько их строк стоит в свежих листах
  if (cmd === 'trial') {
    const prec = S.airPrecision(), seen = S.trialSeen(typeof a.film === 'string' ? a.film : null);
    const rules = [...new Set([...Object.keys(prec), ...Object.keys(seen)])].sort((x, y) => (seen[y] || 0) - (seen[x] || 0));
    say(`Правила на пробе: слова аниматоров по строкам (исправлю и задумано: правило право; ложная: правило ошиблось). Точное: от ${S.TRIAL_READY.min} слов и ложных до ${S.TRIAL_READY.falseShare * 100}%; шумит: от ${S.TRIAL_MUTE.min} слов и ложных от ${S.TRIAL_MUTE.falseShare * 100}%.`);
    for (const r of rules) {
      const b = prec[r] || { words: 0, falses: 0, fix: 0, known: 0 };
      const verdict = b.ready ? 'ТОЧНОЕ: снять с пробы (инженеру, standard.ts)' : b.muted ? 'ШУМИТ: слово не просится, правило править (инженеру)' : b.words >= S.TRIAL_READY.min ? 'слов хватает, но правило ни точное, ни шумное: остаётся на пробе, ложные строки разобрать (инженеру)' : `мало слов: нужно ещё ${S.TRIAL_READY.min - b.words}`;
      say(`  ${r.padEnd(11)} строк в свежих листах ${String(seen[r] || 0).padStart(4)}; слов ${String(b.words).padStart(3)}: исправлю ${b.fix}, задумано ${b.known}, ложная ${b.falses}${b.words ? ` (ложных ${Math.round((b.falses / b.words) * 100)}%)` : ''}; ${verdict}`);
    }
    return 0;
  }
  if (cmd === 'ai') {
    const sc = typeof a.scene === 'string' ? S.sceneOf(a.scene) : null;
    if (!sc) { console.error(`нет сцены ${a.scene}`); return 2; }
    if (!openaiEnabled()) { say(OFF_WHY); return 0; }
    await aiOf(sc);
    return 0;
  }
  if (cmd === 'show') {
    const sc = typeof a.scene === 'string' ? S.sceneOf(a.scene) : null;
    if (!sc) { console.error(`нет сцены ${a.scene}`); return 2; }
    const st = S.sceneState(sc);
    say(`${sc.key} «${sc.title}»: ${st.stateRu}`);
    say(st.sheet ? `лист: ${st.sheet.image}${st.sheet.fresh ? '' : ' (УСТАРЕЛ: ролик перерисован, сними заново: make)'}` : `листа нет: node studio/bin/sheet.mjs make --scene ${sc.key}`);
    say('Строка листа = план (подпись: номер плана, секунды в сцене, длина), три кадра: начало, середина, конец. Проверь каждый план:');
    for (const c of S.CHECKS) say(`  ${c.id.padEnd(7)} ${c.ru}: ${c.hint}`);
    if (st.std) for (const [rule, list] of Object.entries(st.std.byRule)) say(`  стандарт, ${rule}${st.std.deferred.includes(rule) ? ` (проверится при подгонке: у ${st.std.unvoiced} реплик сцены ещё нет дублей, сдачу не держит)` : ''}: ${list.join('; ')}`);
    const prec = S.aiPrecision().byClass;
    if (st.ai) for (const [k, list] of Object.entries(st.ai.byClass)) say(`  модель (${st.ai.model}) нашла, ${k}${prec[k]?.muted ? ` (приглушено: точность ${Math.round(prec[k].precision * 100)}% на ${prec[k].n} отметках, сдачу не держит)` : ''}: ${list.join('; ')}`);
    else if (st.aiFailed) say(`  модель лист НЕ смотрела: без ответа ${st.aiFailed.errors} кадров из ${st.aiFailed.frames} (${st.aiFailed.why}); проверь лист глазами, модель потом: sheet.mjs ai --scene ${sc.key}`);
    else if (st.sheet && openaiEnabled()) say('  модель лист ещё не смотрела (sheet.mjs ai --scene ...)');
    if (st.std?.air?.length) {
      const prec = S.airPrecision(), words = st.check?.fresh ? st.check.items?.air || {} : {};
      const need = st.std.air.filter((l) => !l.muted);
      say(`правила на пробе: ${st.std.air.length} ${lines(st.std.air.length)} (красная рамка на листе у кадра)${need.length < st.std.air.length ? `, слово нужно по ${need.length}` : ''}. По каждой при сдаче слово: --air "N=исправлю: что поправлю" (сдача закрыта до перерисовки) | --air "N=задумано: почему так" | --air "N=ложная: почему". Несколько строк: --air "3,5=..."; всё правило сцены: --air "jerk=ложная: почему"`);
      for (const l of st.std.air) { const w = S.wordOf(words, l); say(`  ${String(l.n).padStart(2)}. [${l.rule}] ${l.ru}, ${l.text}${l.muted ? '   (правило шумит: слово не нужно)' : ''}${w ? `   [слово: ${w.text}]` : ''}`); }
      const pr = Object.entries(prec).map(([r, b]) => `${r}: ложных ${b.falses} из ${b.words} слов${b.muted ? ' (шумит)' : b.ready ? ' (точное)' : ''}`).join('; ');
      if (pr) say(`  точность правил по словам аниматоров: ${pr}`);
      if (st.check?.fresh && need.some((l) => !S.wordOf(words, l))) say('  (сцена сдана до этого списка: слово понадобится при следующей сдаче)');
    }
    for (const l of S.tempoLines(st.tempo)) say(l);
    if (st.check) say(`прошлая проверка ${st.check.time} («${st.check.session || '?'}»)${st.check.fresh ? '' : ', по прежнему листу'}: ${st.check.open.length ? `открыто: ${st.check.open.map((x) => `${x.id}: ${x.text}`).join('; ')}` : 'без открытых ошибок'}`);
    return 0;
  }
  if (cmd === 'check') {
    if (typeof a.scene !== 'string') return usage();
    const items = {};
    const okList = String(a.ok === true ? '' : a.ok || '').split(',').map((x) => x.trim()).filter(Boolean);
    for (const id of okList.includes('all') ? S.CHECKS.map((c) => c.id) : okList) items[id] = { state: 'ok' };
    // повторы ключа (--issue A --issue B, --issue и --known подряд): parseArgv держит одно значение на ключ, и из
    // нескольких засчитывался последний (26.11.2026: в s01 потерялось --issue heads, сцена с ошибкой ушла владельцу).
    // Все значения берутся из argv; на один класс issue главнее known, тексты одного вида складываются
    const every = (flag) => { const v = [], argv = process.argv.slice(2); for (let i = 0; i < argv.length; i++) { if (argv[i] === `--${flag}` && i + 1 < argv.length) v.push(argv[++i]); else if (argv[i].startsWith(`--${flag}=`)) v.push(argv[i].slice(flag.length + 3)); } return v; };
    const take = (vals, state) => {
      for (const x of vals) {
        const m = /^\s*([a-z]+)\s*=\s*([\s\S]+)$/.exec(String(x));
        if (!m) throw new Error(`«${x}»: нужно класс=текст`);
        const prev = items[m[1]], text = m[2].trim();
        if (state === 'known' && prev?.state === 'issue') continue;
        items[m[1]] = prev && prev.state === state && prev.text ? { state, text: `${prev.text}; ${text}` } : { state, text };
      }
    };
    try {
      take(every('known'), 'known'); take(every('issue'), 'issue');
      // --std «правило=почему так»: промах стандарта финала оставлен с причиной (или ложный: «ложный: ...»)
      for (const x of every('std')) {
        const m = /^\s*([a-z]+)\s*=\s*([\s\S]+)$/.exec(String(x));
        if (!m) throw new Error(`«${x}»: нужно правило=почему так оставлено`);
        (items.std ||= {})[m[1]] = m[2].trim();
      }
      // --air «N=исправлю: …» | «N=задумано: …» | «N=ложная: …»: слово по строке «висит в воздухе» (N или N,M)
      for (const x of every('air')) {
        const m = /^\s*([\d,\s]+?|[a-z][a-z ]*?)\s*=\s*([\s\S]+)$/.exec(String(x));
        const w = m ? S.airWord(m[2]) : null;
        if (!m || !w) throw new Error(`«${x}»: нужно N=исправлю: что поправлю | N=задумано: почему так | N=ложная: почему (N: номер строки, несколько через запятую, или правило: jerk=...)`);
        for (const n of m[1].split(',').map((y) => y.trim()).filter(Boolean)) (items.air ||= {})[n] = { ...w };
      }
      // --false «класс=план N, план M»: находка модели на этих планах ложная (по ним студия считает точность модели)
      for (const x of every('false')) {
        const m = /^\s*([a-z]+)\s*=\s*([\s\S]+)$/.exec(String(x));
        if (!m) throw new Error(`«${x}»: нужно класс=план N, план M`);
        const nums = [...m[2].matchAll(/\d+/g)].map((y) => Number(y[0]));
        if (!nums.length) throw new Error(`«${x}»: нужны номера планов`);
        const it = (items[m[1]] ||= { state: 'ok' });
        it.false = [...new Set([...(it.false || []), ...nums])];
      }
      const st = S.recordCheck(a.scene, { session: sessionName(a.session), items });
      say(`${a.scene}: проверка записана: ${st.stateRu}`);
      // ответ --std в листе финал не пропустит (render-blocky --final: обход только accept в плане): строка для плана
      if (items.std && Object.keys(items.std).length) {
        try {
          const sc = S.sceneOf(a.scene), nums = (sc?.shots || []).map((x) => x.film).filter(Boolean);
          const miss = nums.length ? (S.finalMisses(sc.film, Math.min(...nums), Math.max(...nums)) || []).filter((m) => items.std[m.rule] != null) : [];
          if (miss.length) say(`внимание: ответ --std держит лист, но не финал — render-blocky --final не начнёт план с промахом без accept в плане. Впиши:\n  ${S.acceptHints(sc.film, miss).join('\n  ')}`);
        } catch { /* план фильма не прочитан */ }
      }
      await sendEvent({ stage: 'sheet', status: st.state === 'checked' ? 'done' : 'error', scene: a.scene, session: sessionName(a.session), message: `лист кадров ${a.scene}: ${st.stateRu}`, image: st.sheet?.image, source: 'agent' }).catch(() => {});
      // проверка чистая: сцена сдана сама (отдельной команды сдачи не нужно), она идёт к владельцу на решение
      if (st.state === 'checked') {
        const sent = await sendEvent({ stage: 'animation', status: 'done', scene: a.scene, session: sessionName(a.session), message: `${a.scene}: сцена сдана, лист кадров проверен; ждёт решения владельца`, source: 'agent' }).then(() => true, () => false);
        say(sent ? `${a.scene}: сцена сдана сама, теперь она у владельца на решение` : `${a.scene}: студия не ответила, сдай рукой: node studio/bin/event.mjs --stage animation --status done --scene ${a.scene}`);
      }
      return st.state === 'checked' ? 0 : 6;
    } catch (e) { console.error(e.message); return 2; }
  }
  if (cmd === 'status' || cmd === 'gate') {
    if (typeof a.film !== 'string') return usage();
    const g = S.gate(a.film);
    if (a.json) { say(JSON.stringify(g, null, 1)); return g.ok ? 0 : 6; }
    if (cmd === 'status') for (const r of g.scenes) say(`  ${r.state === 'checked' ? 'ок ' : '!! '} ${r.key.padEnd(22)} ${String(r.shots).padStart(3)} планов  ${r.stateRu}${r.check?.items ? Object.entries(r.check.items).filter(([, v]) => v.state === 'known').map(([k, v]) => `; оставлено ${k}: ${v.text}`).join('') : ''}`);
    say(`${a.film}: ${g.ok ? 'можно сдавать анимацию' : 'сдавать нельзя'}: ${g.why}`);
    return g.ok ? 0 : 6;
  }
  return usage();
}

process.exitCode = await main();
