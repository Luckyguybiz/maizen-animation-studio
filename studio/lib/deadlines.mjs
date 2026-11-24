// Сроки работы сессий (решение владельца 24.11.2026: «чтобы работа не велась бесконечно, у неё был предел по
// времени»). У каждой сессии одна текущая задача со сроком: что она делает, когда начала, сколько минут дала себе,
// сколько раз и почему продлевала. Студия показывает остаток и просрочку; агент сверяется со сроком командой
// deadline.mjs check и по истечении останавливается и отчитывается, а не продолжает молча.
// Файл: studio/data/deadlines.json, { "<сессия>": {task, started, minutes, deadline, extended: [...], done, doneAt, result} }.
import fs from 'node:fs';
import path from 'node:path';
import { DATA } from './common.mjs';

export const DEADLINES_FILE = path.join(DATA, 'deadlines.json');
/** задача без срока не бывает: сколько минут даётся, если агент не назвал (час) */
export const DEFAULT_MINUTES = 60;
/** самое долгое, что можно дать себе разом (3 часа); больше дробится на задачи */
export const MAX_MINUTES = 180;

export function readDeadlines() {
  try { return JSON.parse(fs.readFileSync(DEADLINES_FILE, 'utf8')) || {}; } catch { return {}; }
}

export function writeDeadlines(all) {
  fs.mkdirSync(path.dirname(DEADLINES_FILE), { recursive: true });
  const tmp = `${DEADLINES_FILE}.tmp`;
  fs.writeFileSync(tmp, JSON.stringify(all, null, 1));
  fs.renameSync(tmp, DEADLINES_FILE);
}

/** как дела у срока сейчас: осталось минут (меньше нуля: просрочено), доля прошедшего, состояние */
export function deadlineState(d, now = Date.now()) {
  if (!d) return null;
  const start = Date.parse(d.started), end = Date.parse(d.deadline);
  const left = (end - now) / 60000;
  const share = Math.max(0, Math.min(1, (now - start) / Math.max(1, end - start)));
  let state = 'ok';
  if (d.done) state = 'done';
  else if (left < 0) state = 'over';
  else if (left < Math.max(5, 0.15 * (end - start) / 60000)) state = 'soon';
  return { ...d, left: Math.round(left * 10) / 10, share, state, extendedCount: (d.extended || []).length };
}

/** сроки для полос студии: только незакрытые и закрытые за последние 2 часа */
export function deadlinesForLanes(now = Date.now()) {
  const all = readDeadlines(), out = {};
  for (const [k, d] of Object.entries(all)) {
    if (d.done && now - Date.parse(d.doneAt || d.deadline) > 2 * 3600 * 1000) continue;
    out[k] = deadlineState(d, now);
  }
  return out;
}
