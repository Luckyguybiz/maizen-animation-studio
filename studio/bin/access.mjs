#!/usr/bin/env node
// Кто может войти на сайт проверки (порт ворот, см. «Сайт проверки для менеджера» в studio/README.md).
//   node studio/bin/access.mjs add --name ИМЯ      новый пользователь: печатает код входа один раз
//       --role owner: вход владельца снаружи (его правки идут как правки владельца, решение по черновику тоже его)
//   node studio/bin/access.mjs list                кто есть, сколько у кого открытых входов
//   node studio/bin/access.mjs reset --name ИМЯ    новый код: старый код и все входы этого человека перестают работать
//   node studio/bin/access.mjs remove --name ИМЯ   убрать человека и все его входы
// Код хранится только отпечатком (scrypt) в data/access.json. Сам код лежит в data/access-codes/<имя>.txt, пока вы его
// не передали: потом файл лучше удалить. Сервер перечитывает файлы сам, перезапуск не нужен.
import { parseArgv } from '../lib/common.mjs';
import * as G from '../lib/gate.mjs';

const a = parseArgv(process.argv.slice(2), ['help', 'json']);
const [cmd, ...rest] = a._;
const name = typeof a.name === 'string' ? a.name : rest.join(' ');
const usage = () => console.log([
  'node studio/bin/access.mjs add --name ИМЯ [--role owner]',
  'node studio/bin/access.mjs list [--json]',
  'node studio/bin/access.mjs reset --name ИМЯ',
  'node studio/bin/access.mjs remove --name ИМЯ',
].join('\n'));
const loc = (iso) => (iso ? new Date(iso).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit' }) : '');
const grouped = (code) => code.replace(/(.{4})(?=.)/g, '$1-');

function printCode(r, what) {
  console.log(`${what}: ${r.name}`);
  console.log(`код входа: ${r.code}`);
  console.log(`  то же по четыре знака (можно вводить и так): ${grouped(r.code)}`);
  console.log(`код записан в файл: ${r.file}`);
  console.log('Передайте код человеку лично и удалите файл. Заново код не показывается: забыли, значит reset.');
}

try {
  if (!cmd || a.help) { usage(); process.exitCode = cmd ? 0 : 2; }
  else if (cmd === 'add') {
    if (!name) { usage(); process.exitCode = 2; }
    else printCode(G.addUser(name, typeof a.role === 'string' ? a.role : 'manager'), 'добавлен');
  } else if (cmd === 'reset') {
    if (!name) { usage(); process.exitCode = 2; }
    else { const r = G.resetUser(name); printCode(r, 'новый код'); console.log(`закрыто прежних входов: ${r.dropped}`); }
  } else if (cmd === 'remove' || cmd === 'rm') {
    if (!name) { usage(); process.exitCode = 2; }
    else { const r = G.removeUser(name); console.log(`убран: ${r.name}, закрыто входов: ${r.dropped}`); }
  } else if (cmd === 'list' || cmd === 'ls') {
    const users = G.listUsers();
    if (a.json) console.log(JSON.stringify(users, null, 1));
    else if (!users.length) console.log('пользователей нет: node studio/bin/access.mjs add --name ИМЯ');
    else for (const u of users) {
      console.log(`${u.name} (${u.role === 'manager' ? 'менеджер' : u.role === 'owner' ? 'владелец' : u.role})${u.disabled ? ' [выключен]' : ''}: добавлен ${loc(u.created)}${u.reset ? `, код менялся ${loc(u.reset)}` : ''}, открытых входов ${u.sessions}${u.lastLogin ? `, последний вход ${loc(u.lastLogin)}` : ''}${u.codeFile ? `\n    файл с кодом ещё лежит: ${u.codeFile}` : ''}`);
    }
  } else { usage(); process.exitCode = 2; }
} catch (e) {
  console.error(e.message);
  process.exitCode = 1;
}
