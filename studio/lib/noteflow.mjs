// Путь правки, понятный человеку (задача владельца 26.11.2026: «я дал правки, сколько ждать, когда их подхватят?
// Сделать так, чтобы было понятно людям, а не агентам»).
//
// Было: пачка закрывалась через 3 минуты, будильник будил координатора (ещё до 5 минут), координатор пересылал
// аниматору. Автор правки видел только слово «открыто».
// Стало:
//   1. Раздача. Пачка закрылась (сама через 3 минуты или кнопкой «Я закончил правки»): студия сама находит хозяина
//      каждой правки (сцена -> чей файл плана по studio/roles.json -> сессия этой зоны, которая работала последней;
//      правка про голос или звук -> монтажёр) и пишет его в правку (assigned). Сессия-хозяин узнаёт сама:
//      `node studio/bin/notes.mjs wait --session "ИМЯ"` в фоне выходит, как только ей передали правки.
//      Координатору остаётся сводка: `node studio/bin/notes.mjs dispatch`.
//   2. Статус для человека у каждой правки, со временем (humanStatus): принята и ждём конца пачки -> передана
//      кому -> в работе -> исправлено и перерисовывается (когда будет, по очереди рендера) -> готово, смотреть.
import path from 'node:path';
import { PROJECT } from './common.mjs';
import * as N from './notes.mjs';
import * as R from './roles.mjs';
import { noteClass } from './soft.mjs';

const ROLE_RU = { animator: 'аниматор', editor: 'монтажёр', engineer: 'инженер студии', writer: 'сценарист', coordinator: 'координатор' };
const isLive = (n) => /^вживую/i.test(String(n.group || ''));
const fromPeople = (n) => n && (n.author === 'owner' || n.author === 'manager') && !isLive(n);
const cap = (s) => String(s || '').replace(/^./, (c) => c.toUpperCase());

/** файл плана сцены правки: по нему роли говорят, чья это сцена */
export function planFileOf(scene) {
  const [film, part] = String(scene || '').split('/');
  if (!film) return null;
  if (/^scene\d+$/i.test(film)) return `series/scenes/${film}/plan.json`;
  return part ? `series/${film}/scenes/${part}/plan.json` : `series/${film}/plan.json`;
}

/**
 * Кому правка: { role, roleRu, session, sessions, what }.
 * ctx.partAt(film, time): часть фильма на этой секунде (у правки к фильму целиком); ctx.lastSeen: { сессия: мс } когда
 * сессия последний раз что-то делала (из ленты событий); ctx.filmTitle(film): имя фильма для человека.
 */
export function noteOwner(note, ctx = {}) {
  const roles = ctx.roles || R.loadRoles();
  const [film, part0] = String(note.scene || '').split('/');
  const coordinator = Object.entries(roles.sessions).find(([, s]) => s.role === 'coordinator')?.[0] || null;
  const title = (ctx.filmTitle && ctx.filmTitle(film)) || film || '';
  // из сессий зоны берётся та, что сейчас работает (была в ленте за последние три часа от самой свежей), среди них та,
  // чья зона уже (сцена прямо названа), потом та, что была последней
  let file = null;
  const spec = (name) => Math.max(0, ...(roles.sessions[name]?.scope || []).filter((g) => file && R.globRe(g).test(file)).map((g) => g.replace(/[*?]/g, '').length));
  const pick = (names) => {
    const seen = (n) => ctx.lastSeen?.[n] || 0, newest = Math.max(0, ...names.map(seen));
    const live = (n) => (seen(n) && newest - seen(n) < 3 * 3600000 ? 1 : 0);
    return [...names].sort((a, b) => live(b) - live(a) || spec(b) - spec(a) || seen(b) - seen(a))[0] || null;
  };
  const out = (role, sessions, what) => ({ role, roleRu: ROLE_RU[role] || role, session: pick(sessions) || coordinator, sessions, what: what || title });
  // голос, речь, звук, музыка: монтажёр (класс заметки от разметки или пометка вида)
  const cls = noteClass(note);
  if (cls === 'voice' || cls === 'sound' || /голос|звук|музык/i.test(String(note.kind || ''))) {
    return out('editor', Object.entries(roles.sessions).filter(([, s]) => s.role === 'editor').map(([n]) => n), `${title}: голос и звук`.replace(/^: /, ''));
  }
  const part = part0 || (film && note.time != null && ctx.partAt ? ctx.partAt(film, Number(note.time)) : null);
  file = planFileOf(part ? `${film}/${part}` : film);
  const o = file ? R.ownerOf(path.join(PROJECT, file)) : { kind: 'none' };
  if (o.kind === 'owned') {
    // сцена в зоне одной из сессий роли; у правки к фильму целиком без части зоны нет: все сессии роли этого фильма
    let names = o.sessions;
    if (!names.length) names = Object.entries(roles.sessions).filter(([, s]) => s.role === o.role && (s.scope || []).some((g) => g.startsWith(`series/${film}/`))).map(([n]) => n);
    const s = pick(names);
    return out(o.role, names, s && roles.sessions[s]?.what ? cap(roles.sessions[s].what) : title);
  }
  return out('coordinator', coordinator ? [coordinator] : [], title);
}

/**
 * Раздать правки, пачка которых закрылась: пишет в правку assigned { session, role, what, at }. Правку, которую
 * вернули в работу после передачи, передаёт заново. Возвращает переданные сейчас: [{ note, to }].
 */
export function dispatch(notes, ctx = {}, now = Date.now()) {
  const held = new Set(N.settling(notes, now).flatMap((b) => b.ids.map(String)));
  const out = [];
  for (const n of notes) {
    // (правка без сцены, общая, в пачку не входит и уходит координатору: хозяина у неё нет)
    if (!fromPeople(n) || n.status !== 'open' || held.has(String(n.id))) continue;
    const reopened = (n.history || []).filter((e) => e.status === 'open').map((e) => Date.parse(e.time)).filter(Boolean).pop() || 0;
    if (n.assigned && !(reopened > Date.parse(n.assigned.at || 0))) continue;
    const to = noteOwner(n, ctx);
    n.assigned = { session: to.session, role: to.role, what: to.what, at: new Date(now).toISOString(), ...(n.assigned ? { again: true } : {}) };
    out.push({ note: n, to });
  }
  return out;
}

/** переданные сессии правки, о которых ей ещё не сказано (notes.mjs wait) */
export function untold(notes, session, now = Date.now()) {
  const held = new Set(N.settling(notes, now).flatMap((b) => b.ids.map(String)));
  return notes.filter((n) => n.assigned?.session === session && n.status === 'open' && !n.assigned.told && !held.has(String(n.id)));
}

/** сводка раздачи для координатора: кому сколько открытых переданных правок */
export function summary(notes) {
  const by = new Map();
  for (const n of notes) {
    if (!n.assigned || (n.status !== 'open' && n.status !== 'in_progress')) continue;
    const k = n.assigned.session || '?';
    (by.get(k) || by.set(k, []).get(k)).push(n);
  }
  return [...by.entries()].map(([session, list]) => ({ session, role: list[0].assigned.role, open: list.filter((n) => n.status === 'open').length, working: list.filter((n) => n.status === 'in_progress').length, untold: list.filter((n) => n.status === 'open' && !n.assigned.told).length, ids: list.map((n) => n.id) }));
}

const lastOf = (n, status) => (n.history || []).filter((e) => e.status === status).map((e) => Date.parse(e.time)).filter(Boolean).pop() || null;

/**
 * Статус правки словами для человека: { kind, text, time }. В тексте время time стоит меткой, его подставляет тот, кто
 * показывает (страница в часах зрителя, команда в часах машины): %t голые часы «04:31» (для «до» и «около»), %T с
 * предлогом и днём «в 04:31», «вчера в 19:55», «25.11 в 12:58».
 * ctx.videoOf(scene) -> { mtime (мс), url } ролика этой сцены или фильма; ctx.etaOf(scene) -> мс, когда очередь
 * дорисует его (null: в очереди нет); ctx.batches: открытые пачки (N.settling).
 */
export function humanStatus(n, ctx = {}, now = Date.now()) {
  if (!fromPeople(n)) return null;
  const role = n.assigned?.role ? ROLE_RU[n.assigned.role] || n.assigned.role : '';
  const who = n.assigned ? (n.assigned.what ? `${n.assigned.what}${role ? ` (${role})` : ''}` : role) : '';
  if (n.status === 'verified') return { kind: 'verified', text: 'Проверено и принято' };
  if (n.status === 'fixed') {
    const fixedAt = lastOf(n, 'fixed') || Date.parse(n.updated || 0) || 0;
    const v = ctx.videoOf ? ctx.videoOf(n.scene) : null;
    if (v && v.mtime > fixedAt) return { kind: 'ready', text: 'Готово, ролик перерисован %T: смотрите', time: v.mtime, link: { scene: n.scene, time: n.time ?? null } };
    const eta = ctx.etaOf ? ctx.etaOf(n.scene) : null;
    if (eta) return { kind: 'rendering', text: 'Исправлено, перерисовывается: будет в ролике около %t', time: eta };
    return { kind: 'fixed', text: 'Исправлено %T. В ролик попадёт со следующей перерисовкой', time: fixedAt || null };
  }
  if (n.status === 'in_progress') return { kind: 'working', text: `В работе${who ? `: ${who}` : ''} (начата %T)`, time: lastOf(n, 'in_progress') || Date.parse(n.updated || 0) || null };
  const batch = (ctx.batches || N.settling(ctx.notes || [n], now)).find((b) => b.ids.map(String).includes(String(n.id)));
  if (batch) return { kind: 'writing', text: 'Принята. Ещё пишете: ждём, пока закончите (до %t), потом передадим все сразу', time: batch.until };
  if (n.assigned) return { kind: 'sent', text: `${n.assigned.again ? 'Возвращена в работу и передана' : 'Передана'} %T: ${who}`, time: Date.parse(n.assigned.at) || null };
  return { kind: 'accepted', text: 'Принята, передаём исполнителю' };
}

/** время словами: сегодня «в 04:31», вчера «вчера в 19:55», раньше «25.11 в 12:58» */
export function timePhrase(ms, now = Date.now()) {
  const d = new Date(ms), n = new Date(now), hm = d.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
  const day = (x) => new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime(), diff = Math.round((day(n) - day(d)) / 86400000);
  return diff === 0 ? `в ${hm}` : diff === 1 ? `вчера в ${hm}` : `${String(d.getDate()).padStart(2, '0')}.${String(d.getMonth() + 1).padStart(2, '0')} в ${hm}`;
}
/** текст статуса с подставленным временем (часы этой машины) */
export function humanText(h, now = Date.now()) {
  if (!h) return '';
  const clock = h.time ? new Date(h.time).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }) : '';
  return h.text.replace('%t', clock).replace('%T', h.time ? timePhrase(h.time, now) : '').replace(/ \(до \)| \(начата \)|(?<=Передана|перерисован|Исправлено) (?=[:.])/g, '');
}
