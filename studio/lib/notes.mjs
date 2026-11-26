// Заметки владельца, менеджера (с сайта проверки: author 'manager', by: имя) и агента: studio/data/notes.json (массив), снимки кадров в data/frames.
import fs from 'node:fs';
import path from 'node:path';
import {
  SERIES, DATA, FRAMES, NOTES_FILE, NOTES_TRASH, STATUSES, PROJECT,
  readJson, writeJsonAtomic, saveDataUrl, copyInto, fileUrl, statSafe, isInside,
} from './common.mjs';
import { applySoft, cleanSoftPatch } from './soft.mjs';
import { nextNoteId, thisMachine } from './machines.mjs';

export const STATUS_RU = { open: 'открыто', in_progress: 'в работе', fixed: 'исправлено', verified: 'проверено' };
/** кто написал заметку или запись её истории: «агент», «владелец», «менеджер ИМЯ» (менеджер пишет с сайта проверки) */
export function authorRu(x) {
  if (x?.author === 'agent') return 'агент';
  if (x?.author === 'manager') return x.by ? `менеджер ${x.by}` : 'менеджер';
  return 'владелец';
}
const AUTHORS = ['owner', 'agent', 'manager'];
const byOf = (author, by) => (author === 'manager' && by != null && String(by).trim() ? String(by).trim().slice(0, 80) : undefined);

export function loadNotes() {
  const v = readJson(NOTES_FILE, null);
  if (Array.isArray(v)) return v;
  if (v && Array.isArray(v.notes)) return v.notes;
  return [];
}

export function saveNotes(notes) {
  fs.mkdirSync(DATA, { recursive: true });
  writeJsonAtomic(NOTES_FILE, notes);
}

// the number of a new note: the next one in this machine's own block of numbers (machines.mjs). It was «the largest
// number plus one»: two machines with one repository gave the same number to two notes.
// A number is never given twice (26.11.2026: a trial made and deleted notes #236 and #237, the owner's next two notes
// got the same numbers, and it looked as if the trial had replaced them): the largest number ever given is kept in
// data/notes-seq.json, and a deleted note leaves its number behind it.
export const NOTES_SEQ = path.join(DATA, 'notes-seq.json');
/** every note as it was made, one line each: a note can be brought back from here if notes.json is ever damaged */
export const NOTES_LOG = path.join(DATA, 'notes-log.jsonl');
function nextId(notes) {
  const base = thisMachine().noteBase, seq = readJson(NOTES_SEQ, {}) || {};
  const id = Math.max(nextNoteId(notes, base), (Number(seq[base]) || 0) + 1);
  try { fs.mkdirSync(DATA, { recursive: true }); writeJsonAtomic(NOTES_SEQ, { ...seq, [base]: id }); } catch { /* the number is still unique among the notes there are */ }
  return id;
}
const clean = (o) => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== undefined && v !== null && v !== ''));

/** строки "N. текст" из series/notes-review-*.md; заголовки "Раздел:" становятся group */
export function parseReview(text, file) {
  const items = [];
  let group;
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith('#')) continue;
    const m = /^(\d+)\.\s+(.+)$/.exec(line);
    if (m) {
      const n = Number(m[1]), body = m[2].trim();
      const sc = /^Сцена\s+(\d+)(?:\s*,\s*план\s+(\d+))?\s*:/i.exec(body);
      const done = /(^|[\s.;:(])сделано(?![\p{L}\p{N}])/iu.test(body);   // "Сделано 24.11" в строке обзора: уже исправлено
      items.push(clean({ n, text: body, group, scene: sc ? `scene${sc[1]}` : undefined, shot: sc && sc[2] ? Number(sc[2]) : undefined, source: `${file}#${n}`, done: done || undefined }));
    } else if (line.endsWith(':')) {
      group = line.slice(0, -1).replace(/\s*\([^)]*\)\s*$/, '').trim();
    }
  }
  return items;
}

/** добавляет строки обзоров, которых ещё нет (связь по source), остальное не трогает */
export function importReviewFiles(notes) {
  const added = [];
  let files = [];
  try { files = fs.readdirSync(SERIES).filter((f) => /^notes-review-.*\.md$/i.test(f)).sort((a, b) => a.localeCompare(b, 'ru', { numeric: true })); } catch { return added; }
  const have = new Set(notes.map((n) => n.source).filter(Boolean));
  for (const f of files) {
    const full = path.join(SERIES, f);
    const st = statSafe(full);
    let text; try { text = fs.readFileSync(full, 'utf8'); } catch { continue; }
    for (const it of parseReview(text, f)) {
      if (have.has(it.source)) continue;
      const created = new Date(st ? st.mtimeMs : Date.now()).toISOString();
      const note = clean({
        id: nextId(notes), created, author: 'owner',
        scene: it.scene, shot: it.shot, group: it.group, text: it.text, status: it.done ? 'fixed' : 'open', source: it.source,
        history: it.done ? [{ time: created, author: 'agent', from: 'open', status: 'fixed', msg: `отмечено «Сделано» в ${f}` }] : undefined,
      });
      notes.push(note); added.push(note); have.add(it.source);
    }
  }
  return added;
}

function storeImage(image, id, scene, time) {
  if (!image) return undefined;
  const base = `${id}-${scene || 'note'}${time != null ? '-' + Number(time).toFixed(2) : ''}`;
  let file;
  if (String(image).startsWith('data:')) file = saveDataUrl(String(image), FRAMES, base);
  else {
    const src = path.resolve(PROJECT, String(image));
    if (isInside(src, FRAMES)) file = src;
    else { if (!statSafe(src)) throw new Error(`нет файла картинки: ${src}`); file = copyInto(src, FRAMES, base); }
  }
  return path.relative(DATA, file).split(path.sep).join('/');
}

const numOrUndef = (v) => (v === null || v === undefined || v === '' ? undefined : Number.isFinite(Number(v)) ? Math.round(Number(v) * 1000) / 1000 : undefined);

/** что смотрел автор правки (сайт проверки, lib/seen.mjs, список инженера п. 15): только известные поля */
function cleanSeen(s) {
  if (!s || typeof s !== 'object') return undefined;
  const str = (v, n) => (typeof v === 'string' && v ? v.slice(0, n) : undefined);
  const out = clean({ video: str(s.video, 160), url: str(s.url, 500), at: str(s.at, 40), old: s.old === true ? true : undefined, redrawn: str(s.redrawn, 40), what: s.what === 'video' || s.what === 'scene' ? s.what : undefined,
    fixed: Array.isArray(s.fixed) && s.fixed.length ? s.fixed.slice(0, 8).map(String) : undefined, later: Array.isArray(s.later) && s.later.length ? s.later.slice(0, 8).map(String) : undefined, pending: s.pending === true ? true : undefined });
  return out.video && out.url ? out : undefined;
}

export function createNote(notes, input) {
  const text = String(input.text ?? '').trim();
  if (!text) throw new Error('нужен текст заметки');
  const status = input.status ?? 'open';
  if (!STATUSES.includes(status)) throw new Error(`status: одно из ${STATUSES.join(', ')}`);
  const author = AUTHORS.includes(input.author) ? input.author : 'owner';
  const id = nextId(notes);
  const now = new Date().toISOString();
  const time = numOrUndef(input.time);
  const scene = input.scene ? String(input.scene) : undefined;
  const note = clean({
    id, created: now, updated: now, author, by: byOf(author, input.by), scene, time, shot: numOrUndef(input.shot), episodeTime: numOrUndef(input.episodeTime),
    group: input.group ? String(input.group) : undefined, text, status,
    image: storeImage(input.image, id, scene, time), seen: cleanSeen(input.seen),
  });
  notes.push(note);
  try { fs.appendFileSync(NOTES_LOG, JSON.stringify(note) + '\n'); } catch { /* журнал не обязателен для записи заметки */ }
  return note;
}

/**
 * Список в памяти и список на диске, если файл за это время записал кто-то ещё (команда без сервера, другая
 * программа): заметки, которых в памяти нет, добавляются; у заметки, что есть в обоих, берётся та, что правлена
 * позже. `gone`: номера, удалённые в памяти (их с диска не возвращаем). Меняет `mem` на месте, возвращает число взятых
 * с диска.
 */
export function mergeNotes(mem, disk, gone = new Set()) {
  const at = new Map(mem.map((n, i) => [String(n.id), i]));
  let taken = 0;
  for (const d of disk) {
    const k = String(d.id);
    if (gone.has(k)) continue;
    if (!at.has(k)) { mem.push(d); at.set(k, mem.length - 1); taken++; continue; }
    const m = mem[at.get(k)];
    if (Date.parse(d.updated || d.created || 0) > Date.parse(m.updated || m.created || 0)) { mem[at.get(k)] = d; taken++; }
  }
  return taken;
}

/** меняет поля заметки; смена статуса и сообщение пишутся в history */
export function patchNote(notes, id, patch) {
  const note = notes.find((n) => String(n.id) === String(id));
  if (!note) { const e = new Error(`нет заметки ${id}`); e.status = 404; throw e; }
  const who = AUTHORS.includes(patch.author) ? patch.author : 'owner';
  const entry = clean({ time: new Date().toISOString(), author: who, by: byOf(who, patch.by) });
  let changed = false;
  if (patch.status !== undefined && patch.status !== note.status) {
    if (!STATUSES.includes(patch.status)) { const e = new Error(`status: одно из ${STATUSES.join(', ')}`); e.status = 400; throw e; }
    entry.from = note.status; entry.status = patch.status; note.status = patch.status; changed = true;
  }
  if (patch.text !== undefined && String(patch.text).trim() && String(patch.text).trim() !== note.text) { note.text = String(patch.text).trim(); entry.edited = true; changed = true; }
  for (const k of ['scene', 'group']) if (patch[k] !== undefined) { if (patch[k] === null || patch[k] === '') delete note[k]; else note[k] = String(patch[k]); changed = true; }
  for (const k of ['time', 'shot']) if (patch[k] !== undefined) { const v = numOrUndef(patch[k]); if (v === undefined) delete note[k]; else note[k] = v; changed = true; }
  if (patch.image !== undefined) { note.image = storeImage(patch.image, note.id, note.scene, note.time); changed = true; }
  const msg = patch.msg ?? patch.message;
  if (msg != null && String(msg).trim()) { entry.msg = String(msg).trim().slice(0, 4000); changed = true; }
  // очередь «Софт» (lib/soft.mjs): класс от ИИ и пометка «общая»; время правки заметки и её история от этого не меняются,
  // чтобы разметка сторожа не перетасовывала доску и не шла в ленту
  if (patch.soft !== undefined) { const softChanged = applySoft(note, cleanSoftPatch(patch.soft)); if (!changed) return { note, entry, statusChanged: false, softChanged }; }
  if (changed) {
    note.updated = entry.time;
    if (entry.status || entry.msg || entry.edited) (note.history ||= []).push(entry);
  }
  return { note, entry, statusChanged: !!entry.status };
}

export function deleteNote(notes, id) {
  const i = notes.findIndex((n) => String(n.id) === String(id));
  if (i < 0) { const e = new Error(`нет заметки ${id}`); e.status = 404; throw e; }
  const [note] = notes.splice(i, 1);
  fs.appendFileSync(NOTES_TRASH, JSON.stringify({ ...note, deleted: new Date().toISOString() }) + '\n');
  return note;
}

/** для ответа API: адрес и полный путь кадра */
export function decorate(note) {
  if (!note) return note;
  const out = { ...note };
  if (note.image) {
    const abs = path.join(DATA, ...note.image.split('/'));
    out.imagePath = abs;
    out.imageUrl = fileUrl(abs);
  }
  return out;
}

export function filterNotes(notes, q = {}) {
  return notes.filter((n) => {
    if (q.open && !(n.status === 'open' || n.status === 'in_progress')) return false;
    if (q.status && !String(q.status).split(',').includes(n.status)) return false;
    if (q.scene && (q.scene === 'none' ? n.scene : n.scene !== q.scene)) return false;
    if (q.author && n.author !== q.author) return false;
    return true;
  });
}

export function countNotes(notes) {
  const c = { total: notes.length, open: 0, in_progress: 0, fixed: 0, verified: 0 };
  for (const n of notes) c[n.status] = (c[n.status] || 0) + 1;
  return c;
}

// ------------------------------------------------------------------ пачка правок
// Менеджер 25.11.2026 (через владельца): «когда пишешь правку, он начинает генерить её моментально; делаешь новую
// через пару секунд — он снова сразу переделывает всё; дублируется действие». Человек смотрит ролик и пишет правки
// одну за другой; агент, который бросается править по первой, переделывает и перерисовывает на каждую. Правки с сайта
// проверки и из студии собираются в пачку: пока автор пишет к тому же фильму (от прошлой его правки меньше
// SETTLE_MS), пачка открыта, и агенты по ней не правят и не перерисовывают. Заметки «вживую» (владелец смотрит, как
// агент ставит сцену, и поправляет по ходу) в пачку не идут: их правят сразу.
export const SETTLE_MS = 3 * 60000;
/** фильм заметки: ep2-beach/part3 -> ep2-beach, episode1/s04 -> episode1 */
export const filmOfNote = (n) => String(n.scene || '').split('/')[0] || '';
const isLive = (n) => /^вживую/i.test(String(n.group || ''));
/** открытые пачки: [{ film, author, by, until (мс), last (мс), ids }] */
export function settling(notes, now = Date.now()) {
  const groups = new Map();
  for (const n of notes) {
    if (!n || isLive(n) || (n.author !== 'manager' && n.author !== 'owner') || !filmOfNote(n)) continue;
    const key = `${n.author}|${n.by || ''}|${filmOfNote(n)}`;
    (groups.get(key) || groups.set(key, []).get(key)).push(n);
  }
  const out = [];
  for (const list of groups.values()) {
    list.sort((p, q) => Date.parse(p.created) - Date.parse(q.created));
    const last = Date.parse(list.at(-1).created);
    if (!(now - last < SETTLE_MS)) continue;
    // автор сам закрыл пачку кнопкой «Я закончил правки» (settleBatch): ждать три минуты незачем
    if (list.at(-1).settled) continue;
    // пачка: последние правки автора, между которыми не было перерыва длиннее SETTLE_MS
    const ids = [];
    for (let i = list.length - 1; i >= 0; i--) {
      if (i < list.length - 1 && Date.parse(list[i + 1].created) - Date.parse(list[i].created) >= SETTLE_MS) break;
      if (list[i].settled) break;   // (закрытая раньше пачка: новая начинается после неё)
      ids.unshift(list[i].id);
    }
    const n = list.at(-1);
    out.push({ film: filmOfNote(n), author: n.author, by: n.by || '', last, until: last + SETTLE_MS, ids });
  }
  return out;
}

/**
 * Автор закончил писать правки (кнопка «Я закончил правки»): его открытые пачки закрываются сразу, не дожидаясь
 * SETTLE_MS. who: { author: 'owner' | 'manager', by: имя менеджера }, film: только к этому фильму (иначе ко всем).
 * Возвращает номера правок закрытых пачек.
 */
export function settleBatch(notes, who, film = null, now = Date.now()) {
  const mine = settling(notes, now).filter((b) => b.author === who.author && (b.by || '') === (who.by || '') && (!film || b.film === film));
  const ids = new Set(mine.flatMap((b) => b.ids.map(String)));
  const at = new Date(now).toISOString();
  for (const n of notes) if (ids.has(String(n.id))) n.settled = at;
  return [...ids];
}
