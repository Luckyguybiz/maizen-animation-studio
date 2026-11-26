// Передано сессии, кроме правок (координатор 26.11.2026: автоперерисовка part2v падала с 16:20, а хозяин сцены думал,
// что она ждёт очереди). Что студия сама не смогла сделать за сессию, идёт её хозяину тем же путём, что правки: строка
// «ТЕБЕ ПЕРЕДАНО: …» в командах, которые сессия и так зовёт (lib/noteflow.mjs tellHanded: gpu.mjs run, deadline.mjs
// check, sheet.mjs), и выход будильника notes.mjs wait. Хозяин сцены — как у правки (noteOwner: зона файла плана ->
// живая сессия зоны).
//   data/handed.json  [{ id, key, kind, scene, session, text, at, told? }]  (key: одно и то же передаётся один раз)
import fs from 'node:fs';
import path from 'node:path';
import { DATA, readJson, writeJsonAtomic } from './common.mjs';
import { noteOwner } from './noteflow.mjs';

export const FILE = path.join(DATA, 'handed.json');
const load = () => { const v = readJson(FILE, []); return Array.isArray(v) ? v : []; };
const save = (list) => { fs.mkdirSync(DATA, { recursive: true }); writeJsonAtomic(FILE, list.slice(-500)); };

/** передать хозяину сцены; key — чтобы то же самое не передавать дважды. { session, item, fresh } */
export function handOver({ key, kind, scene, text }) {
  const list = load();
  const was = list.find((x) => x.key === key);
  if (was) return { session: was.session, item: was, fresh: false };
  let session = null;
  try { session = noteOwner({ scene })?.session || null; } catch { /* роли не прочитались */ }
  const item = { id: `h${Date.now().toString(36)}`, key, kind, scene, session, text: String(text || '').slice(0, 600), at: new Date().toISOString() };
  list.push(item);
  save(list);
  return { session, item, fresh: true };
}

/** не сказанные сессии передачи; mark: отметить «сказано» */
export function untoldHanded(session, { mark = false } = {}) {
  if (!session) return [];
  const list = load(), mine = list.filter((x) => x.session === session && !x.told);
  if (mark && mine.length) { const at = new Date().toISOString(); for (const x of mine) x.told = at; save(list); }
  return mine;
}

/** строка для сессии */
export const handedLine = (list) => `ТЕБЕ ПЕРЕДАНО (${list.length}): ${list.slice(0, 6).map((x) => x.text).join(' | ')}`;

/** передачи с момента since (мс): для вкладки «Скорость» (минут от передачи до «сказано») */
export function handedSince(since = 0) { return load().filter((x) => Date.parse(x.at) >= since); }
