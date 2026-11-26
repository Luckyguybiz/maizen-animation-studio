#!/usr/bin/env node
// Срок задачи сессии: студия показывает, сколько осталось, и красным, когда срок вышел (решение владельца 24.11.2026:
// работа не должна идти бесконечно).
//   node studio/bin/deadline.mjs set --session "ИМЯ" --task "что делаю" --minutes 45
//   node studio/bin/deadline.mjs check --session "ИМЯ"            остаток; код 5, если срок вышел
//   node studio/bin/deadline.mjs extend --session "ИМЯ" --minutes 20 --why "почему не успел"
//   node studio/bin/deadline.mjs done --session "ИМЯ" --msg "что вышло"
//   node studio/bin/deadline.mjs list
// Правило: перед работой больше пары минут ставь срок; сверяйся с ним между шагами; вышел срок: останови работу,
// отчитайся владельцу, что сделано и что нет. Продлевать можно только с причиной, и студия показывает, сколько раз.
import { parseArgv, sessionName, sendEvent } from '../lib/common.mjs';
import { readDeadlines, writeDeadlines, deadlineState, DEFAULT_MINUTES, MAX_MINUTES } from '../lib/deadlines.mjs';

const a = parseArgv(process.argv.slice(2), ['help', 'json', 'quiet']);
const cmd = a._[0];
const USAGE = 'deadline.mjs set --session NAME --task TEXT --minutes N | check --session NAME | extend --session NAME --minutes N --why TEXT | done --session NAME [--msg TEXT] | list';
if (a.help || !cmd) { console.log(USAGE); process.exit(a.help ? 0 : 2); }

const fmt = (min) => {
  const m = Math.round(Math.abs(min));
  return m >= 60 ? `${Math.floor(m / 60)} ч ${m % 60} мин` : `${m} мин`;
};
const clock = (iso) => new Date(iso).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
const say = (d) => d.state === 'done' ? `закрыт ${clock(d.doneAt)}: ${d.task}${d.result ? ` (${d.result})` : ''}`
  : `${d.task}: ${d.left >= 0 ? `осталось ${fmt(d.left)}` : `СРОК ВЫШЕЛ ${fmt(d.left)} назад`} (до ${clock(d.deadline)}${d.extendedCount ? `, продлён ${d.extendedCount} раз` : ''})`;
async function tell(session, status, message) {
  try { await sendEvent({ stage: 'deadline', session, status, message, source: 'agent' }); } catch { /* студия покажет из файла */ }
}

const all = readDeadlines();
const now = new Date();

if (cmd === 'list') {
  const rows = Object.entries(all).map(([k, d]) => `${k}: ${say(deadlineState(d))}`);
  console.log(rows.length ? rows.join('\n') : 'сроков нет');
  process.exit(0);
}

const session = sessionName(a.session);
if (!session) { console.error('нужна --session или MAIZEN_SESSION'); process.exit(2); }

if (cmd === 'set') {
  const task = a.task ?? a.msg;
  if (!task || task === true) { console.error('нужна --task: что за задача'); process.exit(2); }
  let minutes = Number(a.minutes ?? DEFAULT_MINUTES);
  if (!Number.isFinite(minutes) || minutes <= 0) { console.error('--minutes: число минут'); process.exit(2); }
  if (minutes > MAX_MINUTES) { console.error(`больше ${MAX_MINUTES} минут разом не даётся: раздели задачу`); process.exit(2); }
  all[session] = { task: String(task), started: now.toISOString(), minutes, deadline: new Date(now.getTime() + minutes * 60000).toISOString(), extended: [], done: false };
  writeDeadlines(all);
  const d = deadlineState(all[session]);
  console.log(`срок поставлен: ${say(d)}`);
  await tell(session, 'start', `срок ${minutes} мин (до ${clock(d.deadline)}): ${task}`);
} else if (cmd === 'check') {
  // переданные сессии правки печатаются и здесь: срок сессия проверяет между шагами (Р16)
  try { await (await import('../lib/noteflow.mjs')).tellHanded(session); } catch { /* правки не прочитались */ }
  // лимит подписки (lib/limit.mjs, п. 19): тесно — беречь расход; с 95% только производство
  try {
    const [{ limitWarning }, { sessionRole }] = await Promise.all([import('../lib/limit.mjs'), import('../lib/roles.mjs')]);
    let agents = null; try { agents = (await import('../lib/agents.mjs')).loadAgents(); } catch { /* */ }
    const role = sessionRole(session, agents)?.role || null;
    const w = limitWarning(role);
    if (w) console.log(w);
    // ворота монтажа открыты (lib/montagegate.mjs, п. 23): монтажёру один раз
    try { (await import('../lib/montagegate.mjs')).tellEditor(session, role, { out: (s) => console.log(s) }); } catch { /* */ }
  } catch { /* лимит не прочитан */ }
  const d = deadlineState(all[session]);
  if (!d) { console.log('срока нет: поставь его командой set перед работой'); process.exit(3); }
  if (a.json) console.log(JSON.stringify(d)); else console.log(say(d));
  if (d.state === 'over') {
    if (!a.quiet) console.log('Срок вышел: останови работу, отчитайся владельцу, что сделано и что осталось. Продлить можно только с причиной (extend --why).');
    process.exit(5);
  }
} else if (cmd === 'extend') {
  const d = all[session];
  if (!d || d.done) { console.error('нет открытого срока'); process.exit(3); }
  const why = a.why;
  if (!why || why === true) { console.error('продление только с причиной: --why "..."'); process.exit(2); }
  const minutes = Number(a.minutes);
  if (!Number.isFinite(minutes) || minutes <= 0 || minutes > MAX_MINUTES) { console.error(`--minutes: от 1 до ${MAX_MINUTES}`); process.exit(2); }
  const base = Math.max(Date.parse(d.deadline), now.getTime());
  d.extended = [...(d.extended || []), { at: now.toISOString(), minutes, why: String(why) }];
  d.deadline = new Date(base + minutes * 60000).toISOString();
  writeDeadlines(all);
  console.log(`срок продлён на ${minutes} мин (${d.extended.length}-й раз): ${say(deadlineState(d))}`);
  await tell(session, 'progress', `срок продлён на ${minutes} мин (${d.extended.length}-й раз, до ${clock(d.deadline)}): ${why}`);
} else if (cmd === 'done') {
  const d = all[session];
  if (!d) { console.error('срока нет'); process.exit(3); }
  d.done = true; d.doneAt = now.toISOString();
  if (a.msg && a.msg !== true) d.result = String(a.msg);
  writeDeadlines(all);
  const late = (now.getTime() - Date.parse(d.deadline)) / 60000;
  console.log(`срок закрыт ${late > 0 ? `с опозданием ${fmt(late)}` : `за ${fmt(-late)} до конца`}: ${d.task}`);
  await tell(session, 'done', `задача закрыта ${late > 0 ? `с опозданием ${fmt(late)}` : 'в срок'}: ${d.task}${d.result ? `. ${d.result}` : ''}`);
} else {
  console.error(USAGE);
  process.exit(2);
}
