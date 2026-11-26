#!/usr/bin/env node
// Лимит подписки в студии (lib/limit.mjs; список инженера п. 19). Показание пишет сессия, у которой есть счётчик
// приложения (карточка расхода Claude, get_usage): процент недельного лимита и время его сброса.
//   node studio/bin/limit.mjs set --used 29 --resets 2026-11-30T05:00:00Z [--model Fable --model-used 33] [--session ИМЯ]
//   node studio/bin/limit.mjs show [--json]
import { parseArgv, sessionName } from '../lib/common.mjs';
import { record, limitState } from '../lib/limit.mjs';

const a = parseArgv(process.argv.slice(2), ['json', 'help']);
const cmd = a._[0];
if (a.help || !['set', 'show'].includes(cmd)) {
  console.log('node studio/bin/limit.mjs set --used N --resets ISO [--model NAME --model-used N] [--session ИМЯ] | show [--json]');
  process.exit(a.help ? 0 : 2);
}
try {
  const s = cmd === 'set' ? record({ used: a.used, resets: a.resets, model: typeof a.model === 'string' ? a.model : undefined, modelUsed: a['model-used'], session: typeof a.session === 'string' ? sessionName(a.session) : undefined }) : limitState();
  if (!s) { console.log('показания нет: node studio/bin/limit.mjs set --used N --resets ISO'); process.exit(0); }
  console.log(a.json ? JSON.stringify(s, null, 1) : `${s.line}\nрежим: ${{ ok: 'в темпе', tight: 'тесно: беречь расход', production: 'только производство (95%+)' }[s.mode]}`);
} catch (e) { console.error(e.message); process.exit(2); }
