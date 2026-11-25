// Машины студии (studio/machines.json): какая это машина и что ей можно.
// Две машины работают с одним репозиторием (решение владельца 26.11.2026: Mac рядом с Windows-ПК). Всё, что раньше
// считалось «на этой машине» и попадает в общие файлы, должно различать машины:
//   - номера заметок: у каждой машины свой миллион номеров (noteBase), иначе обе выдали бы #236 разным заметкам,
//     а на номер заметки ссылаются кадр (frames/<номер>-...jpg), набор случаев (studio/learn) и очередь «Софт»;
//   - заказ голосов ElevenLabs: журнал трат лежит в данных студии одной машины, суточный лимит считается по нему,
//     поэтому заказывает одна машина (voices: true), остальным ворота отказывают.
// Какая это машина: STUDIO_MACHINE в окружении, иначе по системе (Windows: pc, macOS: mac).
import path from 'node:path';
import { STUDIO, readJson } from './common.mjs';

export const NOTE_SPAN = 1000000;

export function machineId(env = process.env, platform = process.platform) {
  const e = String(env.STUDIO_MACHINE || '').trim().toLowerCase();
  if (e) return e;
  return platform === 'win32' ? 'pc' : platform === 'darwin' ? 'mac' : 'other';
}

export function machines() {
  const all = readJson(path.join(STUDIO, 'machines.json'), null) || {};
  return Object.fromEntries(Object.entries(all).filter(([k, v]) => !k.startsWith('_') && v && typeof v === 'object'));
}

/** a machine the file does not name still gets numbers of its own: a block picked by its name, above the named ones */
function strangerBase(id) {
  let h = 0;
  for (const c of id) h = (h * 31 + c.charCodeAt(0)) % 997;
  return (100 + h) * NOTE_SPAN;
}

export function thisMachine(env = process.env, platform = process.platform) {
  const id = machineId(env, platform), m = machines()[id];
  return m ? { id, known: true, title: m.title || id, noteBase: Number(m.noteBase) || 0, voices: m.voices === true }
    : { id, known: false, title: id, noteBase: strangerBase(id), voices: false };
}

/** the next number of a note on this machine: one more than its largest number inside this machine's own block */
export function nextNoteId(notes, base = thisMachine().noteBase) {
  let most = 0;
  for (const n of notes) {
    const id = Number(n.id) || 0;
    if (id > base && id < base + NOTE_SPAN) most = Math.max(most, id - base);
  }
  return base + most + 1;
}

/** which machine a note's number belongs to (for a listing) */
export function noteMachine(id) {
  const n = Number(id) || 0;
  for (const [k, m] of Object.entries(machines())) if (n > (Number(m.noteBase) || 0) && n < (Number(m.noteBase) || 0) + NOTE_SPAN) return k;
  return null;
}
