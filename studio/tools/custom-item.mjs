#!/usr/bin/env node
// Свои предметы для библиотеки, собранные как предметы игры (заметка владельца #206, 25.11.2026: вместо золотого
// самородка нужно настоящее кольцо). Предмет лежит в studio/tools/custom-items/<имя>/ тремя файлами, как в распакованной
// игре: items/<имя>.json, models/item/<имя>.json, item/<имя>.png (картинка 16x16, своя, не из игры и не из интернета).
// Команда кладёт их в папку распакованной игры, из которой собирается библиотека (та, что над папкой --textures):
//   node studio/tools/custom-item.mjs <папка игры> [имя ...]     без имён: все предметы
//   пример (город): node studio/tools/custom-item.mjs sancho-engine/.cache/blocky/textures-26.3
//   пример (пляж):  node studio/tools/custom-item.mjs series/ep2-beach/textures ring
// После этого в списке реквизита мира: 'ring': {'item': 'ring'}. Держится и рисуется как плоский предмет игры
// (item/generated). Кэш игры пересобран заново: запусти команду ещё раз (сборка библиотеки скажет «нет модели item/ring»).
// Имя, которое уже есть у предмета игры, не перезаписывается.
// --from ПАПКА: предметы фильма из его папки в git вместо studio/tools/custom-items (04.12.2026: свои предметы ролика 3
// лежат в series/ep3-wolves/items, их пишет tools/make-skins.py; без них сборка lib падает «нет модели item/baby_shoe»):
//   node studio/tools/custom-item.mjs sancho-engine/.cache/blocky/textures-26.3 --from series/ep3-wolves/items
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const argv = process.argv.slice(2), fromAt = argv.indexOf('--from');
const HERE = fromAt >= 0 ? path.resolve(argv[fromAt + 1] ?? '') : path.join(path.dirname(fileURLToPath(import.meta.url)), 'custom-items');
if (fromAt >= 0) argv.splice(fromAt, 2);
if (!fs.existsSync(HERE)) { console.error(`${HERE}: нет папки своих предметов`); process.exit(2); }
const [gameArg, ...names] = argv;
if (!gameArg) { console.error('node studio/tools/custom-item.mjs <папка распакованной игры> [имя ...]'); process.exit(2); }
const game = path.resolve(gameArg);
if (!fs.existsSync(path.join(game, 'models', 'item'))) { console.error(`${game}: это не папка распакованной игры (нет models/item)`); process.exit(2); }
const all = fs.readdirSync(HERE).filter((n) => fs.statSync(path.join(HERE, n)).isDirectory());
let code = 0;
for (const name of names.length ? names : all) {
  const src = path.join(HERE, name), files = [`items/${name}.json`, `models/item/${name}.json`, `item/${name}.png`];
  if (!all.includes(name) || files.some((f) => !fs.existsSync(path.join(src, f)))) { console.error(`${name}: нет своего предмета (нужны ${files.join(', ')} в ${src})`); code = 1; continue; }
  // (не своё имя: у игры есть такой предмет, а нашей метки рядом нет)
  const mark = path.join(game, 'items', `${name}.custom`);
  if (fs.existsSync(path.join(game, files[0])) && !fs.existsSync(mark)) { console.error(`${name}: у игры уже есть предмет с этим именем, не перезаписываю`); code = 1; continue; }
  for (const f of files) { fs.mkdirSync(path.dirname(path.join(game, f)), { recursive: true }); fs.copyFileSync(path.join(src, f), path.join(game, f)); }
  fs.writeFileSync(mark, `свой предмет студии: ${path.relative(process.cwd(), HERE).split(path.sep).join('/') || HERE}\n`);
  console.log(`${name}: положен в ${game} (в реквизите мира: {'item': '${name}'})`);
}
process.exit(code);
