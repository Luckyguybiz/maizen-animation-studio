#!/usr/bin/env node
// «Скорость»: что ускоряет и что тормозит работу (lib/speed.mjs; во вкладке студии «Скорость» то же самое).
//   node studio/bin/speed.mjs [--hours 24] [--json]
// Правки (от «написана» до «передана», «исправлена» и до перерисованного ролика), очередь видеокарты (работа и ожидание
// по видам задач, самые долгие ожидания), решения по сценам (одобрения и «нужны правки»), сцены с наибольшим числом правок.
import { parseArgv } from '../lib/common.mjs';
import { speedReport, speedText, addMark } from '../lib/speed.mjs';

const a = parseArgv(process.argv.slice(2), ['json', 'help']);
if (a.help) { console.log('node studio/bin/speed.mjs [--hours 24] [--json]\nnode studio/bin/speed.mjs mark --what "что сделано" --before "замер до" --after "замер после" [--commit SHA] [--session ИМЯ]'); process.exit(0); }
// строка «до/после» у правки софта (список инженера п. 18): видна во вкладке «Скорость», у коммита — по --commit
if (a._[0] === 'mark') {
  try { const r = addMark({ what: a.what, before: a.before, after: a.after, commit: typeof a.commit === 'string' ? a.commit : undefined, session: typeof a.session === 'string' ? a.session : undefined }); console.log(`записано: ${r.what}: ${r.before} → ${r.after}${r.commit ? ` (${r.commit})` : ''}`); process.exit(0); }
  catch (e) { console.error(e.message); process.exit(2); }
}
const r = speedReport({ hours: Number(a.hours) > 0 ? Number(a.hours) : 24 });
console.log(a.json ? JSON.stringify(r, null, 1) : speedText(r));
