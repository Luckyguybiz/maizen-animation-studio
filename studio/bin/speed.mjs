#!/usr/bin/env node
// «Скорость»: что ускоряет и что тормозит работу (lib/speed.mjs; во вкладке студии «Скорость» то же самое).
//   node studio/bin/speed.mjs [--hours 24] [--json]
// Правки (от «написана» до «передана», «исправлена» и до перерисованного ролика), очередь видеокарты (работа и ожидание
// по видам задач, самые долгие ожидания), решения по сценам (одобрения и «нужны правки»), сцены с наибольшим числом правок.
import { parseArgv } from '../lib/common.mjs';
import { speedReport, speedText } from '../lib/speed.mjs';

const a = parseArgv(process.argv.slice(2), ['json', 'help']);
if (a.help) { console.log('node studio/bin/speed.mjs [--hours 24] [--json]'); process.exit(0); }
const r = speedReport({ hours: Number(a.hours) > 0 ? Number(a.hours) : 24 });
console.log(a.json ? JSON.stringify(r, null, 1) : speedText(r));
