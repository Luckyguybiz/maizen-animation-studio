// Сбор листа героев и реквизита сохраняет одобрение при том же составе (studio/lib/assets.mjs: collectSheet).
//   node studio/tools/assets_approved_test.mjs
// Проверка уроков 28.11.2026, причина 3: assets.mjs collect писал лист без отметки approved даже при том же составе;
// движок читает отметку из файла, поэтому правило asset молчало у всех фильмов. Проба на настоящих фильмах, только
// чтение: лист собирается в памяти, в файл ничего не пишется.
import assert from 'node:assert/strict';
import { collectSheet, loadSheet, sheetPrint } from '../lib/assets.mjs';

let checked = 0;
for (const ep of ['ep3-wolves', 'episode1', 'ep2-beach']) {
  const now = loadSheet(ep);
  if (!now) continue;
  const fresh = collectSheet(ep, { old: now });
  const print = sheetPrint(fresh);
  const mark = { print, by: 'owner-chat', time: '2026-11-26T00:08:39.273Z' };
  // тот же состав: отметка остаётся слово в слово
  const kept = collectSheet(ep, { old: { ...fresh, approved: mark } });
  assert.deepEqual(kept.approved, mark, `${ep}: тот же состав остаётся одобренным`);
  assert.equal(sheetPrint(kept), print);
  // одобрен другой состав: отметки нет
  assert.equal(collectSheet(ep, { old: { ...fresh, approved: { ...mark, print: '0000000000000000' } } }).approved, undefined, `${ep}: одобрение другого состава не переносится`);
  // предмет добавился после одобрения (в одобренном листе его не было): отметки нет
  const used = (fresh.items || []).filter((x) => !x.unused);
  if (used.length) {
    const less = { ...fresh, items: fresh.items.filter((x) => x !== used[0]) };
    const before = { ...less, approved: { ...mark, print: sheetPrint(less) } };
    const after = collectSheet(ep, { old: before });
    assert.ok(after.items.some((x) => x.kind === used[0].kind), `${ep}: сбор вернул предмет ${used[0].kind} из планов`);
    assert.equal(after.approved, undefined, `${ep}: новый предмет ${used[0].kind} одобрение снимает`);
  }
  // листа без отметки сбор не одобряет
  assert.equal(collectSheet(ep, { old: fresh }).approved, undefined);
  checked++;
  console.log(`${ep}: отпечаток ${print}, предметов ${(fresh.items || []).length}; отметка в файле сейчас: ${now.approved?.print || 'нет'}${now.approved?.print && now.approved.print !== print ? ' (другой состав)' : ''}`);
}
assert.ok(checked >= 1, 'ни у одного фильма нет листа');
console.log(`assets_approved_test: прошёл на ${checked} фильмах (тот же состав хранит одобрение, другой состав и новый предмет его снимают)`);
