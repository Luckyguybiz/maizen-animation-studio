// Проверка машин студии (studio/lib/machines.mjs): node studio/tools/machines_test.mjs
// Две машины с одним репозиторием не выдают один номер заметки; голоса заказывает одна машина.
import assert from 'node:assert/strict';
import { nextNoteId, thisMachine, machineId, machines, noteMachine, NOTE_SPAN } from '../lib/machines.mjs';

const all = machines();
assert.ok(all.pc && all.mac, 'в studio/machines.json названы pc и mac');
// блоки номеров машин не пересекаются
const bases = Object.values(all).map((m) => Number(m.noteBase) || 0).sort((a, b) => a - b);
for (let i = 1; i < bases.length; i++) assert.ok(bases[i] - bases[i - 1] >= NOTE_SPAN, 'блоки номеров заметок двух машин пересекаются');
// голоса заказывает ровно одна машина: журнал трат и суточный лимит одни
assert.equal(Object.values(all).filter((m) => m.voices === true).length, 1, 'голоса должна заказывать ровно одна машина');

assert.equal(machineId({}, 'win32'), 'pc');
assert.equal(machineId({}, 'darwin'), 'mac');
assert.equal(machineId({ STUDIO_MACHINE: ' Mac ' }, 'win32'), 'mac');

const pc = thisMachine({}, 'win32'), mac = thisMachine({}, 'darwin');
const notes = [{ id: 1 }, { id: 235 }, { id: '17' }];
assert.equal(nextNoteId(notes, pc.noteBase), 236);
assert.equal(nextNoteId(notes, mac.noteBase), mac.noteBase + 1);
// заметки второй машины, пришедшие через git, не сдвигают счёт первой
const both = [...notes, { id: mac.noteBase + 1 }, { id: mac.noteBase + 7 }];
assert.equal(nextNoteId(both, pc.noteBase), 236);
assert.equal(nextNoteId(both, mac.noteBase), mac.noteBase + 8);
assert.equal(noteMachine(235), 'pc');
assert.equal(noteMachine(mac.noteBase + 8), 'mac');
// машина, которой нет в файле: свой блок выше названных, голоса не заказывает
const s = thisMachine({ STUDIO_MACHINE: 'laptop' }, 'linux');
assert.ok(!s.known && !s.voices && s.noteBase > Math.max(...bases) && s.noteBase % NOTE_SPAN === 0, JSON.stringify(s));
console.log('машины студии: все проверки прошли');
