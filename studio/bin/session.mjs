#!/usr/bin/env node
// Сессия говорит студии, кто она: программа, модель, подписка, система. Видно на сайте проверки и во вкладке «Сессии».
//   node studio/bin/session.mjs hello --session "ИМЯ СЕССИИ" --model claude-fable-5-2 [--tool "Claude Code"] [--account ПОДПИСКА] [--plan "Claude Max"] [--os ...] [--host ...] [--profile ...]
//        система, компьютер, профиль и подписка Claude Code читаются сами (почта без середины); модель назови сама:
//        она написана в твоём системном сообщении («You are powered by the model named ...»). Поменялась модель: скажи ещё раз.
//   node studio/bin/session.mjs list [--json]
import { parseArgv, sessionName } from '../lib/common.mjs';
import { hello, loadAgents, agentLine } from '../lib/agents.mjs';

const a = parseArgv(process.argv.slice(2), ['json', 'help']);
const [cmd] = a._;
if (!cmd || a.help) {
  console.log('node studio/bin/session.mjs hello --session "ИМЯ" --model МОДЕЛЬ [--tool ...] [--account ...] [--plan ...] [--os ...] [--host ...] [--profile ...]\nnode studio/bin/session.mjs list [--json]');
  process.exitCode = cmd ? 0 : 2;
} else if (cmd === 'hello') {
  const name = sessionName(a.session);
  if (!name || name === 'без имени') { console.error('нужно имя сессии: --session "ИМЯ"'); process.exitCode = 2; }
  else { const rec = hello(name, a); console.log(`${name}: ${agentLine(rec)}`); if (!rec.model) console.log('модель не названа: добавь --model (она в твоём системном сообщении)'); }
} else if (cmd === 'list') {
  const all = loadAgents();
  if (a.json) console.log(JSON.stringify(all, null, 1));
  else for (const [n, r] of Object.entries(all)) console.log(`${n}: ${agentLine(r)} (${new Date(r.updated).toLocaleString('ru-RU')})`);
} else { console.error(`нет команды ${cmd}`); process.exitCode = 2; }
