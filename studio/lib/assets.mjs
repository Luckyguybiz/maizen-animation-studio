// Лист фильма: герои, костюмы, предметы, мобы и места, подготовленные ДО анимации (правило владельца 26.11.2026:
// «весь реквизит и персонажи, включая переодевания, готовятся моделями/иконками до анимации»).
//   series/<фильм>/assets.json      лист (правит аниматор; черновой список даёт сценарист)
//   series/<фильм>/assets/*.png     карточки: скин героя спереди, предмет крупно, герой с предметом в руке
// Шаг конвейера «Подготовка: герои и реквизит» между сценарием и анимацией; лист одобряет владелец отдельным решением
// (lib/review.mjs, what: 'assets'). В плане сцены можно использовать только то, что есть в листе: sheetMisses() называет
// остальное, проверка плана движка (правило asset) останавливает рендер.
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { PROJECT, SERIES, readJson } from './common.mjs';

/** где у фильма библиотека и распакованная игра (текстуры предметов) */
const FILMS = {
  episode1: { lib: 'series/tests/town/lib', game: 'sancho-engine/.cache/blocky/textures-26.3', skins: ['series/skins'] },
  'ep2-beach': { lib: 'series/ep2-beach/lib', game: 'series/ep2-beach/textures', skins: ['series/ep2-beach/skins', 'series/skins'] },
};
export function filmPaths(ep) {
  const f = FILMS[ep] || { lib: `series/${ep}/lib`, game: `series/${ep}/textures`, skins: [`series/${ep}/skins`, 'series/skins'] };
  return { dir: path.join(SERIES, ep), lib: path.join(PROJECT, f.lib), game: path.join(PROJECT, f.game), skins: f.skins.map((s) => path.join(PROJECT, s)), sheet: path.join(SERIES, ep, 'assets.json'), cards: path.join(SERIES, ep, 'assets') };
}
export const SHEET_SCHEMA = 'maizen-assets/1';
export const loadSheet = (ep) => readJson(filmPaths(ep).sheet, null);

/** планы фильма: общий план (render/film.json) или части по списку фильма (scenes/film-list.txt), иначе все сцены */
export function filmPlans(ep) {
  const dir = path.join(SERIES, ep), film = path.join(dir, 'render', 'film.json');
  if (fs.existsSync(film)) return [{ id: 'film', file: film }];
  const scenes = path.join(dir, 'scenes');
  let ids = [];
  try { ids = fs.readFileSync(path.join(scenes, 'film-list.txt'), 'utf8').split(/\r?\n/).map((l) => /scenes\/([^/]+)\//.exec(l)?.[1] || l.trim().split(/[\\/]/)[0]).filter((x) => x && !x.startsWith('#')); } catch { /* списка нет */ }
  if (!ids.length) { try { ids = fs.readdirSync(scenes, { withFileTypes: true }).filter((d) => d.isDirectory()).map((d) => d.name); } catch { /* сцен нет */ } }
  return [...new Set(ids)].map((id) => ({ id, file: path.join(scenes, id, 'plan.json') })).filter((p) => fs.existsSync(p.file));
}

// мобы игры по имени предмета сцены (у моба может быть несколько кадров: chicken_flap1, bat_mail_up)
const MOBS = /^(bat|chicken|cow|pig|sheep|wolf|cat|ocelot|fox|bee|crab|cod|salmon|fish|pufferfish|dolphin|turtle|squid|parrot|rabbit|horse|donkey|llama|panda|polar_bear|frog|axolotl|goat|villager|zombie|skeleton|creeper|spider|enderman|slime|witch|golem|iron_golem|snow_golem|allay|seagull|shark)(_|$)/i;
const FRAME = /(_flap\d*|_peck|_up|_down|_open|_shut|_walk\d*|_fly\d*|_\d+|\d+)$/i;
/** моб по имени предмета сцены: chicken_flap1, chicken_step2 это chicken; bat_mail_up это bat */
const mobOf = (kind) => MOBS.exec(kind)?.[1]?.toLowerCase() || null;

/** момент плана, когда предмет уже в кадре сцены: чуть после его появления (t0), до ухода (t1) и до конца плана */
const seenAt = (q, shot) => { const t0 = Number(q.t0) || 0, t1 = Math.min(Number.isFinite(Number(q.t1)) && q.t1 != null ? Number(q.t1) : Infinity, Number(shot.dur) || 1); return Math.round(Math.max(0, Math.min(t0 + Math.min(0.5, (t1 - t0) / 2), (Number(shot.dur) || 1) - 0.1)) * 100) / 100; };
/** что используют планы фильма: костюмы (роль и наряд, под какими именами), предметы в руке и на сцене, надетое */
export function usedByPlans(ep) {
  const costumes = new Map(), things = new Map(), scenes = [];
  const thing = (kind, use, where) => { if (!kind) return; const x = things.get(kind) || { kind, use: new Set(), plans: new Set(), first: where }; x.use.add(use); x.plans.add(where.plan); things.set(kind, x); };
  for (const p of filmPlans(ep)) {
    const plan = readJson(p.file, null);
    if (!plan?.shots) continue;
    const seen = new Set();
    plan.shots.forEach((s, si) => {
      const where = { plan: p.id, shot: si + 1 };
      for (const [id, a] of Object.entries(s.actors || {})) {
        seen.add(id);
        for (const q of a.props || []) thing(q.kind, 'hand', { ...where, who: id, t: seenAt(q, s) });
        for (const w of a.wear || []) thing(w.kind, 'worn', { ...where, who: id, t: seenAt(w, s) });
      }
      // (существо одной записью: kind это первый кадр, остальные в frames: в лист идёт каждый; 26.11.2026 после сбора
      // у мобов пляжа пропали кадры flap2, step2, down, и правило asset не пропустило бы их)
      for (const q of s.props || []) for (const k of new Set([q.kind, ...(q.frames || [])])) thing(k, 'scene', { ...where, t: seenAt(q, s) });
    });
    for (const id of seen) {
      const c = plan.cast?.[id];
      if (!c?.role) continue;
      const key = `${c.role}|${c.outfit ?? 1}`, x = costumes.get(key) || { role: c.role, outfit: c.outfit ?? 1, ids: new Set(), plans: new Set() };
      x.ids.add(id); x.plans.add(p.id); costumes.set(key, x);
    }
    for (const sc of plan._scenes || []) scenes.push({ id: sc.id, title: sc.title || '' });
    if (!plan._scenes) scenes.push({ id: p.id, title: plan.title || '' });
  }
  return { costumes: [...costumes.values()], things: [...things.values()], scenes };
}

/** Собрать или дополнить лист по нынешним планам: что уже в листе (имена, пометки, карточки), остаётся; чего в планах
 *  нет, помечается unused (из листа не выбрасывается: предмет может быть заготовлен вперёд). */
export function collectSheet(ep, { by = '', old = loadSheet(ep) || {} } = {}) {
  const P = filmPaths(ep), used = usedByPlans(ep);
  const libProps = readJson(path.join(P.lib, 'props', 'metrics.json'), {})?.props || {};
  const charName = (role) => readJson(path.join(P.lib, 'characters', `${role}.json`), null)?.name || role;
  const keep = (list, key) => new Map((list || []).map((x) => [key(x), x]));
  // герои и костюмы
  const oldH = keep(old.heroes, (x) => `${x.role}|${x.outfit ?? 1}`), heroes = [];
  for (const c of used.costumes.sort((a, b) => a.role.localeCompare(b.role))) {
    const k = `${c.role}|${c.outfit}`, o = oldH.get(k) || {};
    heroes.push({ role: c.role, outfit: c.outfit, hero: o.hero || charName(c.role), costume: o.costume || '', ids: [...c.ids].sort(), plans: c.plans.size, card: o.card || null, ...(o.note ? { note: o.note } : {}) });
    oldH.delete(k);
  }
  for (const o of oldH.values()) heroes.push({ ...o, plans: 0, unused: true });
  // предметы и мобы
  // (предмет в нескольких стадиях, sandpile1..3, castle_jj1..3, это один предмет с кадрами; у моба кадры это его движения)
  const stem = (k) => k.replace(/\d+$/, ''), stages = new Map();
  for (const t of used.things) if (/\d$/.test(t.kind)) stages.set(stem(t.kind), (stages.get(stem(t.kind)) || 0) + 1);
  const groups = new Map();
  for (const t of used.things) {
    const b = mobOf(t.kind) || ((stages.get(stem(t.kind)) || 0) >= 2 && /\d$/.test(t.kind) ? stem(t.kind).replace(/_$/, '') : t.kind), g = groups.get(b) || { kind: b, frames: new Set(), use: new Set(), plans: new Set(), first: t.first };
    if (t.kind !== b) g.frames.add(t.kind);
    for (const u of t.use) g.use.add(u);
    for (const pl of t.plans) g.plans.add(pl);
    groups.set(b, g);
  }
  const oldI = keep(old.items, (x) => x.kind), oldM = keep(old.mobs, (x) => x.kind), items = [], mobs = [];
  for (const g of [...groups.values()].sort((a, b) => a.kind.localeCompare(b.kind))) {
    const lp = libProps[g.kind], mob = !!mobOf(g.kind) || oldM.has(g.kind);
    const o = (mob ? oldM : oldI).get(g.kind) || {};
    const source = lp?.item ? (fs.existsSync(path.join(P.game, 'items', `${lp.item}.custom`)) ? 'custom' : 'game') : 'model';
    const rec = { kind: g.kind, what: (o.what && !(lp?.item && o.what === 'своя модель') ? o.what : null) || (lp?.item ? (source === 'custom' ? `свой предмет ${lp.item}` : `предмет игры ${lp.item}`) : mob ? 'моб' : 'своя модель'), source, ...(lp?.item ? { item: lp.item } : {}), use: [...g.use].sort(), ...(g.frames.size ? { frames: [...g.frames].sort() } : {}), plans: g.plans.size, first: g.first, card: o.card || null, ...(o.hand ? { hand: o.hand } : {}), ...(o.note ? { note: o.note } : {}) };
    (mob ? mobs : items).push(rec);
    (mob ? oldM : oldI).delete(g.kind);
  }
  for (const o of oldI.values()) items.push({ ...o, plans: 0, unused: true });
  for (const o of oldM.values()) mobs.push({ ...o, plans: 0, unused: true });
  // места действия: планы их не называют (у сцены нет имени места), их вписывает аниматор: { id, title, card }
  const places = old.places || [];
  const sheet = { schema: SHEET_SCHEMA, film: ep, _doc: 'Лист фильма: герои, костюмы, предметы, мобы и места, подготовленные до анимации (studio/README.md, «Лист героев и реквизита»). Правит аниматор; собрать заново из планов: node studio/tools/assets.mjs collect --film ' + ep + '. В плане сцены можно использовать только то, что есть в листе.', updated: new Date().toISOString(), ...(by ? { by } : {}), heroes, items, mobs, places };
  // Одобрение листа держится за его состав (sheetPrint), и отметку читает движок прямо из файла (sheet.ts: sheetApproved).
  // Сбор писал лист без отметки даже при том же составе: студия по своей записи считала лист одобренным, а правило
  // движка asset молчало (проверка уроков 28.11.2026, причина 3). Тот же состав остаётся одобренным; другой состав
  // (предмет добавился или ушёл) одобрение теряет, как и должен.
  if (old.approved?.print && old.approved.print === sheetPrint(sheet)) sheet.approved = old.approved;
  return sheet;
}

/** отпечаток листа для одобрения: состав (костюмы, предметы с их источником, мобы с кадрами), не имена и не пометки */
export function sheetPrint(sheet) {
  if (!sheet) return null;
  const body = { heroes: (sheet.heroes || []).map((h) => `${h.role}|${h.outfit ?? 1}`).sort(), items: (sheet.items || []).map((i) => `${i.kind}|${i.source || ''}|${i.item || ''}`).sort(), mobs: (sheet.mobs || []).map((m) => `${m.kind}|${(m.frames || []).join(',')}`).sort() };
  return crypto.createHash('sha1').update(JSON.stringify(body)).digest('hex').slice(0, 16);
}

/** Чего планы фильма используют, а в листе нет: [{ plan, shot, kind: 'hero' | 'item', what, text }]. Лист не задан: одна
 *  строка «листа нет». Только названные планы: plans (ключи частей). */
export function sheetMisses(ep, { sheet = loadSheet(ep), plans = null } = {}) {
  if (!sheet) return [{ plan: null, shot: null, kind: 'sheet', what: ep, text: `asset: у фильма ${ep} нет листа героев и реквизита (series/${ep}/assets.json): node studio/tools/assets.mjs collect --film ${ep}` }];
  const costumes = new Set((sheet.heroes || []).map((h) => `${h.role}|${h.outfit ?? 1}`));
  const kinds = new Set();
  for (const x of [...(sheet.items || []), ...(sheet.mobs || [])]) { kinds.add(x.kind); for (const f of x.frames || []) kinds.add(f); }
  const out = [], said = new Set();
  const miss = (plan, shot, kind, what, text) => { const k = `${plan}|${kind}|${what}`; if (said.has(k)) return; said.add(k); out.push({ plan, shot, kind, what, text }); };
  for (const p of filmPlans(ep)) {
    if (plans && !plans.includes(p.id)) continue;
    const plan = readJson(p.file, null);
    if (!plan?.shots) continue;
    plan.shots.forEach((s, si) => {
      for (const [id, a] of Object.entries(s.actors || {})) {
        const c = plan.cast?.[id];
        if (c?.role && !costumes.has(`${c.role}|${c.outfit ?? 1}`)) miss(p.id, si + 1, 'hero', `${c.role}|${c.outfit ?? 1}`, `asset ${id}: ${p.id === 'film' ? '' : `${p.id}, `}план ${si + 1}, костюма ${c.role} (наряд ${c.outfit ?? 1}) нет в листе фильма`);
        for (const q of [...(a.props || []), ...(a.wear || [])]) if (q.kind && !kinds.has(q.kind)) miss(p.id, si + 1, 'item', q.kind, `asset ${q.kind}: ${p.id === 'film' ? '' : `${p.id}, `}план ${si + 1}, предмета ${q.kind} у ${id} нет в листе фильма`);
      }
      for (const q of (s.props || []).flatMap((x) => [...new Set([x.kind, ...(x.frames || [])])].map((kind) => ({ kind })))) if (q.kind && !kinds.has(q.kind)) miss(p.id, si + 1, 'item', q.kind, `asset ${q.kind}: ${p.id === 'film' ? '' : `${p.id}, `}план ${si + 1}, предмета сцены ${q.kind} нет в листе фильма`);
    });
  }
  return out;
}

/** сводка листа для студии и конвейера */
export function sheetState(ep) {
  const P = filmPaths(ep), sheet = loadSheet(ep);
  if (!sheet) return { ep, exists: false, print: null, counts: null, misses: [], cards: { have: 0, need: 0 } };
  const all = [...(sheet.heroes || []), ...(sheet.items || []), ...(sheet.mobs || [])].filter((x) => !x.unused);
  const have = all.filter((x) => x.card && fs.existsSync(path.join(P.dir, x.card))).length;
  let misses = [];
  try { misses = sheetMisses(ep, { sheet }); } catch { /* планов ещё нет */ }
  return { ep, exists: true, print: sheetPrint(sheet), updated: sheet.updated || null, counts: { heroes: (sheet.heroes || []).filter((x) => !x.unused).length, items: (sheet.items || []).filter((x) => !x.unused).length, mobs: (sheet.mobs || []).filter((x) => !x.unused).length, places: (sheet.places || []).length }, misses, cards: { have, need: all.length } };
}
