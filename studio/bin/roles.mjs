#!/usr/bin/env node
// Роли студии: кто что делает, чьи файлы, проверка «чужие файлы» (studio/roles.json, studio/ROLES.md).
//
//   node studio/bin/roles.mjs show [РОЛЬ | --session "ИМЯ"]     роль словами: делает, не делает, файлы, вход, выход, сдача
//   node studio/bin/roles.mjs who ФАЙЛ [ФАЙЛ...]                чей файл
//   node studio/bin/roles.mjs check --session "ИМЯ" [ФАЙЛ...]   чужие файлы среди названных; без файлов: то, что стоит в git add
//                              [--commit HEAD]                  файлы коммита; [--changed] всё изменённое в рабочей копии
//   node studio/bin/roles.mjs sessions                          сессии и их роли
//   node studio/bin/roles.mjs pipeline                          конвейер фильма: шаги, кто делает, что отдаёт
// Код выхода check: 0 чужих нет; 3 есть чужие файлы (не коммить их: попроси хозяина); 2 ошибка в ключах.
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { PROJECT, parseArgv, sessionName } from '../lib/common.mjs';
import { windowIssues } from '../lib/nowindow.mjs';
import { loadAgents } from '../lib/agents.mjs';
import * as R from '../lib/roles.mjs';

const a = parseArgv(process.argv.slice(2), ['help', 'json', 'changed', 'staged']);
const [cmd, ...rest] = a._;
const usage = () => console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').filter((l) => l.startsWith('//')).map((l) => l.slice(3)).join('\n'));
const git = (args) => { try { return execFileSync('git', ['-C', PROJECT, '-c', 'core.quotepath=false', ...args], { encoding: 'utf8', windowsHide: true }).split(/\r?\n/).filter(Boolean); } catch { return []; } };
const roles = R.loadRoles();

function ownerLine(o) {
  if (o.kind === 'common') return `${o.file}: общий, правят все`;
  if (o.kind === 'shared') return `${o.file}: общий для ролей ${o.roles.map((r) => roles.roles[r]?.name || r).join(', ')}${o.rule ? ` (${o.rule})` : ''}`;
  if (o.kind === 'owned') return `${o.file}: ${o.name}${o.sessions.length ? ` (${o.sessions.join(', ')})` : ''}  [${o.glob}]`;
  return `${o.file}: владелец не назван (спроси координатора; допиши в studio/roles.json)`;
}

if (!cmd || a.help) { usage(); process.exitCode = cmd ? 0 : 2; }
else if (cmd === 'show') {
  const session = typeof a.session === 'string' ? a.session : null;
  const sr = session ? R.sessionRole(session, loadAgents()) : null;
  const ids = session ? (sr ? [sr.role] : []) : rest[0] ? [rest[0]] : Object.keys(roles.roles);
  if (session && !sr) { console.error(`у сессии «${session}» роль не названа: node studio/bin/session.mjs hello --session "${session}" --model ... --role ${Object.keys(roles.roles).filter((r) => !roles.roles[r].human).join('|')}`); process.exitCode = 1; }
  for (const id of ids) {
    if (!roles.roles[id]) { console.error(`нет роли ${id}: ${Object.keys(roles.roles).join(', ')}`); process.exitCode = 1; continue; }
    console.log(R.roleText(id, session));
    if (!session) console.log(`Файлы: ${(roles.roles[id].owns || []).join(', ') || '—'}\n`);
  }
} else if (cmd === 'who') {
  if (!rest.length) { usage(); process.exitCode = 2; }
  for (const f of rest) { const o = R.ownerOf(f); console.log(a.json ? JSON.stringify(o) : ownerLine(o)); }
} else if (cmd === 'sessions') {
  const agents = loadAgents();
  for (const n of new Set([...Object.keys(roles.sessions), ...Object.keys(agents)])) { const r = R.sessionRole(n, agents); if (r || !n.startsWith('Студия:')) console.log(`${n}: ${r ? `${r.name}${r.what ? ` (${r.what})` : ''}` : 'роль не названа'}`); }
} else if (cmd === 'pipeline') {
  roles.pipeline.forEach((s, i) => console.log(`${i + 1}. ${s.name} (${s.who || roles.roles[s.role]?.name || s.role}): ${s.out}${s.next ? `\n     дальше: ${s.next}` : ''}`));
} else if (cmd === 'check') {
  const session = sessionName(typeof a.session === 'string' ? a.session : undefined);
  let files = rest;
  let from = 'названные файлы';
  if (!files.length) {
    if (typeof a.commit === 'string') { files = git(['diff-tree', '--no-commit-id', '--name-only', '-r', a.commit]); from = `коммит ${a.commit}`; }
    else if (a.changed) { files = git(['status', '--porcelain']).map((l) => l.slice(3).replace(/^"|"$/g, '').split(' -> ').pop()); from = 'всё изменённое в рабочей копии (там и чужая работа: рабочая копия общая)'; }
    else { files = git(['diff', '--cached', '--name-only']); from = 'стоит в git add'; }
  }
  const res = R.check(session, files, loadAgents());
  // Индекс git один на все сессии: `git commit` без путей забирает и то, что поставила в git add другая сессия
  // (25.11.2026: коммит сессии пляжа унёс семь файлов Сценариста). Чужое в индексе: предупреждение и способ коммита.
  const staged = git(['diff', '--cached', '--name-only']);
  const stagedForeign = R.check(session, staged, loadAgents()).foreign;
  if (a.json) console.log(JSON.stringify({ ...res, stagedForeign }, null, 1));
  else {
    console.log(`«${session}»: ${res.role ? `${res.role.name}${res.role.what ? ` (${res.role.what})` : ''}` : 'роль не названа'}; файлов ${files.length} (${from}): своих и общих ${res.ok.length}, по согласию ${res.ask.length}, чужих ${res.foreign.length}, без владельца ${res.none.length}`);
    for (const o of res.foreign) console.log(`  ЧУЖОЙ  ${o.file}: ${o.why}`);
    for (const o of res.ask) console.log(`  по согласию  ${o.file}: ${o.why}`);
    for (const o of res.none) console.log(`  без владельца  ${o.file}: спроси координатора`);
    if (res.foreign.length) console.log('Чужие файлы не коммить: попроси их хозяина (сообщение сессии) или координатора. Общую причину ошибки в движке и инструментах: node studio/bin/notes.mjs engine <id> --why "...".');
    if (stagedForeign.length && from !== 'стоит в git add') { console.log(`В индексе git (git add) сейчас лежат чужие файлы (${stagedForeign.length}): их поставила другая сессия.`); for (const o of stagedForeign.slice(0, 8)) console.log(`  в индексе  ${o.file}: ${o.why}`); }
    console.log('Коммить только по путям: git commit -m "..." -- <свои файлы>. Никогда `git commit` без путей: индекс один на все сессии, и коммит заберёт чужое.');
    // Окна консоли (26.11.2026): запуск программы из Node без windowsHide даёт владельцу чёрное окно поверх экрана,
    // когда этот код зовёт фоновый процесс студии (studio/lib/nowindow.mjs). Смотрим файлы, которые идут в коммит.
    const windows = files.flatMap((f) => windowIssues(path.resolve(PROJECT, f)).map((i) => `  окно консоли  ${f}:${i.line}: ${i.what}`));
    if (windows.length) { for (const w of windows) console.log(w); console.log('Запуск без windowsHide открывает владельцу окно консоли: добавь { windowsHide: true } (почему: шапка studio/lib/nowindow.mjs).'); }
  }
  if (res.foreign.length) process.exitCode = 3;
} else { usage(); process.exitCode = 2; }
