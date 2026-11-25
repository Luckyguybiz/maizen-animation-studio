// Роли студии (studio/roles.json, описание: studio/ROLES.md): кто что делает, чьи файлы, конвейер фильма.
// Читают: bin/roles.mjs (кто владелец файла, проверка «чужие файлы»), bin/session.mjs hello (роль сессии),
// lib/sessions.mjs (роль на полосе сессии), сервер (конвейер фильма).
import fs from 'node:fs';
import path from 'node:path';
import { STUDIO, PROJECT, readJson } from './common.mjs';

export const ROLES_FILE = path.join(STUDIO, 'roles.json');
let cache = null;
export function loadRoles() {
  let mt = 0; try { mt = fs.statSync(ROLES_FILE).mtimeMs; } catch { /* */ }
  if (cache && cache.mt === mt) return cache.v;
  const v = readJson(ROLES_FILE, null) || {};
  const out = { pipeline: v.pipeline || [], common: v.common || [], shared: v.shared || [], roles: v.roles || {}, sessions: v.sessions || {} };
  cache = { mt, v: out };
  return out;
}

/** шаблон пути -> RegExp: ** любая глубина (и пусто), * внутри имени, ? один знак; без учёта регистра, как в Windows */
export function globRe(glob) {
  let re = '';
  const g = String(glob).replace(/\\/g, '/');
  for (let i = 0; i < g.length; i++) {
    const c = g[i];
    if (c === '*' && g[i + 1] === '*') { re += '.*'; i++; if (g[i + 1] === '/') i++; }
    else if (c === '*') re += '[^/]*';
    else if (c === '?') re += '[^/]';
    else re += c.replace(/[.+^${}()|[\]\\]/g, '\\$&');
  }
  return new RegExp(`^${re}$`, 'i');
}
/** насколько шаблон точен: число букв вне звёздочек (точнее шаблон, сильнее его слово) */
const weight = (glob) => String(glob).replace(/[*?]/g, '').length;
const res = new Map();
const match = (glob, file) => { let r = res.get(glob); if (!r) { r = globRe(glob); res.set(glob, r); } return r.test(file); };

/** путь от корня проекта с прямыми косыми */
export function relPath(file) {
  const abs = path.isAbsolute(file) ? file : path.resolve(PROJECT, file);
  return path.relative(PROJECT, abs).split(path.sep).join('/');
}

/** роль сессии: из roles.json по имени, иначе из того, что сессия назвала при hello (agents.json) */
export function sessionRole(session, agents = null) {
  const R = loadRoles();
  const s = R.sessions[session];
  if (s?.role && R.roles[s.role]) return { role: s.role, name: R.roles[s.role].name, what: s.what || '', scope: s.scope || [], from: 'roles.json' };
  const a = agents?.[session];
  if (a?.role && R.roles[a.role]) return { role: a.role, name: R.roles[a.role].name, what: a.what || '', scope: [], from: 'hello' };
  return null;
}
/** подпись роли для полосы сессии: «Аниматор: эпизод 1» */
export function roleLabel(session, agents = null) {
  const r = sessionRole(session, agents);
  return r ? `${r.name}${r.what ? `: ${r.what}` : ''}` : '';
}

/**
 * Чей файл. { kind: 'common' } всем; { kind: 'shared', roles, rule } названным ролям по согласию;
 * { kind: 'owned', role, glob, sessions } роль-владелец (самый точный шаблон) и сессии этой роли, в чью зону он входит;
 * { kind: 'none' } никто не назван.
 */
export function ownerOf(file) {
  const R = loadRoles(), f = relPath(file);
  if (R.common.some((g) => match(g, f))) return { kind: 'common', file: f };
  const sh = R.shared.filter((x) => match(x.glob, f)).sort((a, b) => weight(b.glob) - weight(a.glob))[0];
  let best = null;
  for (const [role, def] of Object.entries(R.roles)) for (const g of def.owns || []) if (match(g, f) && (!best || weight(g) > weight(best.glob))) best = { role, glob: g };
  if (sh && (!best || weight(sh.glob) >= weight(best.glob))) return { kind: 'shared', file: f, roles: sh.roles, rule: sh.rule || '', glob: sh.glob };
  if (!best) return { kind: 'none', file: f };
  const sessions = Object.entries(R.sessions).filter(([, s]) => s.role === best.role && (s.scope || []).some((g) => match(g, f))).map(([n]) => n);
  return { kind: 'owned', file: f, role: best.role, name: R.roles[best.role].name, glob: best.glob, sessions };
}

/**
 * Проверка «чужие файлы»: что из списка сессия может править.
 * ok свои и общие; ask общие по согласию и файлы другой сессии той же роли; foreign файлы другой роли; none ничьи.
 */
export function check(session, files, agents = null) {
  const R = loadRoles(), me = sessionRole(session, agents);
  const out = { session, role: me, ok: [], ask: [], foreign: [], none: [] };
  for (const file of files) {
    const o = ownerOf(file);
    if (o.kind === 'common') { out.ok.push({ ...o }); continue; }
    if (o.kind === 'none') { out.none.push({ ...o }); continue; }
    if (!me) { out.ask.push({ ...o, why: 'роль сессии не названа: session.mjs hello --role' }); continue; }
    if (o.kind === 'shared') {
      if (o.roles.includes(me.role)) out.ask.push({ ...o, why: `общий файл${o.rule ? `: ${o.rule}` : ''}` });
      else out.foreign.push({ ...o, why: `общий файл ролей: ${o.roles.map((r) => R.roles[r]?.name || r).join(', ')}` });
      continue;
    }
    if (o.role !== me.role) { out.foreign.push({ ...o, why: `владелец: ${o.name}${o.sessions.length ? ` (${o.sessions.join(', ')})` : ''}` }); continue; }
    // та же роль: у аниматоров зоны по роликам и частям
    if (me.scope.length && !me.scope.some((g) => match(g, o.file)) && o.sessions.length && !o.sessions.includes(session)) out.ask.push({ ...o, why: `зона другой сессии той же роли: ${o.sessions.join(', ')}` });
    else out.ok.push({ ...o });
  }
  return out;
}

/** роль словами, для hello и для ROLES.md */
export function roleText(roleId, session = null) {
  const R = loadRoles(), d = R.roles[roleId];
  if (!d) return '';
  const s = session ? R.sessions[session] : null;
  const lines = [`Роль: ${d.name}${s?.what ? ` (${s.what})` : ''}.`];
  if (d.does?.length) lines.push(`Делает: ${d.does.join('; ')}.`);
  if (d.not?.length) lines.push(`Не делает: ${d.not.join('; ')}.`);
  if (s?.scope?.length) lines.push(`Твоя зона: ${s.scope.join(', ')}.`);
  if (d.in) lines.push(`На входе: ${d.in}.`);
  if (d.out) lines.push(`На выходе: ${d.out}.`);
  if (d.done) lines.push(`Готово, когда: ${d.done}.`);
  if (d.handover) lines.push(`Сдача: ${d.handover}.`);
  if (d.ask) lines.push(`Кого спрашивать: ${d.ask}.`);
  lines.push('Перед коммитом: node studio/bin/roles.mjs check --session "<имя>" (чужие файлы не правь, проси их хозяина). Все роли: studio/ROLES.md.');
  return lines.join('\n');
}
