// Лимит подписки в студии (список инженера 26.11.2026, п. 19: недельный лимит кончился 26.11 в 05:42, сессии встали).
// Сама студия расход подписки не видит: показание пишет сессия, у которой есть счётчик приложения (карточка расхода,
// get_usage): node studio/bin/limit.mjs set --used 29 --resets 2026-11-30T05:00:00Z. Студия сравнивает долю недельного
// лимита с долей прошедшей недели, считает, к какому проценту придёт неделя в нынешнем темпе и когда кончится лимит.
// С 95% — только производство: аниматор, монтажёр, сценарист и координатор работают, разборы и опыты (инженеры, критик)
// ждут сброса; deadline.mjs check печатает это каждой сессии между шагами.
import fs from 'node:fs';
import path from 'node:path';
import { DATA, readJson, writeJsonAtomic } from './common.mjs';

export const LIMIT_FILE = path.join(DATA, 'limit.json');
const LOG = path.join(DATA, 'limit.jsonl');
const WEEK = 7 * 86400000;
export const PRODUCTION_ROLES = new Set(['animator', 'editor', 'writer', 'coordinator']);

/** записать показание: used — процент недельного лимита (все модели), resets — когда он сбрасывается */
export function record({ used, resets, model, modelUsed, session }) {
  const u = Number(used), r = Date.parse(resets);
  if (!(u >= 0 && u <= 100)) throw new Error('--used: процент недельного лимита, 0..100');
  if (!Number.isFinite(r)) throw new Error('--resets: время сброса недели, например 2026-11-30T05:00:00Z');
  const rec = { at: new Date().toISOString(), used: u, resets: new Date(r).toISOString(), ...(model && Number.isFinite(Number(modelUsed)) ? { model: String(model).slice(0, 40), modelUsed: Number(modelUsed) } : {}), ...(session ? { session: String(session).slice(0, 100) } : {}) };
  fs.mkdirSync(DATA, { recursive: true });
  writeJsonAtomic(LIMIT_FILE, rec);
  try { fs.appendFileSync(LOG, JSON.stringify(rec) + '\n'); } catch { /* журнал не обязателен */ }
  return limitState();
}

/** { used, week (доля прошедшей недели, %), pace (used - week), projected (% к концу недели), exhaustAt, mode, ageMin, line } или null */
export function limitState(now = Date.now()) {
  const r = readJson(LIMIT_FILE, null);
  if (!r || !Number.isFinite(Date.parse(r.resets))) return null;
  const resets = Date.parse(r.resets), start = resets - WEEK, at = Date.parse(r.at);
  const week = Math.max(0, Math.min(100, ((at - start) / WEEK) * 100));
  // темп по показанию: доля лимита на долю недели; прогноз к сбросу и время, когда кончится
  const rate = week > 1 ? r.used / week : null;
  const projected = rate != null ? Math.round(rate * 100) : null;
  const exhaustAt = rate && rate > 1 ? start + (100 / rate / 100) * WEEK : null;
  const top = Math.max(r.used, Number(r.modelUsed) || 0);
  const mode = top >= 95 ? 'production' : top >= 85 || (projected != null && projected > 100 && exhaustAt && exhaustAt < resets) ? 'tight' : 'ok';
  const ageMin = Math.round((now - at) / 60000);
  const hm = (ms) => new Date(ms).toLocaleString('ru-RU', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
  const line = `лимит подписки: неделя ${r.used}%${r.model ? ` (${r.model} ${r.modelUsed}%)` : ''} при ${Math.round(week)}% прошедшей недели; в этом темпе к сбросу ${projected ?? '—'}%${exhaustAt && exhaustAt < resets ? `, кончится ${hm(exhaustAt)}` : ''}; сброс ${hm(resets)}${ageMin > 360 ? `; показание ${Math.round(ageMin / 60)} ч назад` : ''}`;
  return { ...r, week: Math.round(week), pace: Math.round(r.used - week), projected, exhaustAt: exhaustAt ? new Date(exhaustAt).toISOString() : null, mode, ageMin, line };
}

/** что сказать сессии между шагами (deadline.mjs check): null — молчать */
export function limitWarning(role, now = Date.now()) {
  const s = limitState(now);
  if (!s || s.mode === 'ok' || now > Date.parse(s.resets)) return null;
  if (s.mode === 'production') return PRODUCTION_ROLES.has(role) ? `ЛИМИТ ПОДПИСКИ ${Math.max(s.used, s.modelUsed || 0)}%: только производство; делай только свою сцену, без разборов и опытов. ${s.line}` : `ЛИМИТ ПОДПИСКИ ${Math.max(s.used, s.modelUsed || 0)}%: только производство. Разборы и опыты (роль ${role || 'не названа'}) ждут сброса недели: допиши итог и остановись. ${s.line}`;
  return `Лимит подписки тесный: ${s.line}. Береги расход: без лишних разборов.`;
}
