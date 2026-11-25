// Сохранность заметок (studio/lib/notes.mjs): node studio/tools/notes_safety_test.mjs
// Работает в своей временной папке данных: живые заметки студии не читает и не пишет.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'maizen-notes-'));
process.env.STUDIO_DATA_DIR = tmp;          // до загрузки lib/common.mjs: он читает папку данных при загрузке
process.env.STUDIO_PORT = '4797';           // и не тот порт, на котором живая студия
const N = await import('../lib/notes.mjs');
assert.ok(N.NOTES_LOG.startsWith(tmp), 'проверка пишет только в свою папку');

const notes = [];
const a = N.createNote(notes, { text: 'первая', author: 'owner', scene: 'ep2-beach/part3' });
const b = N.createNote(notes, { text: 'вторая', author: 'owner', scene: 'ep2-beach/part3' });
N.deleteNote(notes, b.id); N.deleteNote(notes, a.id);
const c = N.createNote(notes, { text: 'третья', author: 'owner' });
assert.equal(c.id, b.id + 1, 'номер удалённой заметки не выдаётся повторно');
const log = fs.readFileSync(N.NOTES_LOG, 'utf8').trim().split('\n').map((l) => JSON.parse(l));
assert.deepEqual(log.map((n) => n.text), ['первая', 'вторая', 'третья'], 'каждая заметка есть в журнале, удалённые тоже');

// файл записал кто-то ещё: его запись не пропадает, удалённое сервером не возвращается, берётся более поздняя правка
const mem = [{ id: 1, text: 'a', updated: '2026-11-26T01:00:00Z' }, { id: 2, text: 'b', updated: '2026-11-26T01:00:00Z' }];
const disk = [{ id: 1, text: 'a', updated: '2026-11-26T01:00:00Z' }, { id: 2, text: 'b правлена', updated: '2026-11-26T02:00:00Z' },
  { id: 3, text: 'записана мимо сервера', updated: '2026-11-26T01:30:00Z' }, { id: 4, text: 'удалена сервером', updated: '2026-11-26T01:00:00Z' }];
assert.equal(N.mergeNotes(mem, disk, new Set(['4'])), 2);
assert.deepEqual(mem.map((n) => [n.id, n.text]), [[1, 'a'], [2, 'b правлена'], [3, 'записана мимо сервера']]);
fs.rmSync(tmp, { recursive: true, force: true });
console.log('сохранность заметок: все проверки прошли');
