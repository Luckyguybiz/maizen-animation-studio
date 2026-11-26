#!/usr/bin/env node
// Отчёт о дисках (цель ночи 26.11.2026: тяжёлое держим на D:; удалять только по списку, который одобрил владелец).
// Только читает: размеры папок верхнего уровня C:, D:, E: и самых тяжёлых мест внутри (профиль пользователя, проект).
// Ничего не удаляет и не переносит. Итог в Markdown: studio/night/disk-report-<дата>.md (виден с любого устройства).
//   node studio/tools/disk-report.mjs [--out FILE] [--depth 2]
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const STUDIO = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const PROJECT = path.dirname(STUDIO);
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const day = new Date().toISOString().slice(0, 10);
const OUT = arg('--out', path.join(STUDIO, 'night', `disk-report-${day}.md`));
const GB = 1024 ** 3;
const gb = (b) => (b / GB).toFixed(1);

/** размер папки: все файлы внутри, ссылки и точки соединения не проходятся (чтобы не считать D: дважды) */
async function sizeOf(dir, budget) {
  let total = 0, files = 0;
  const stack = [dir];
  while (stack.length) {
    if (Date.now() > budget) return { total, files, partial: true };
    const d = stack.pop();
    let list;
    try { list = await fs.promises.readdir(d, { withFileTypes: true }); } catch { continue; }
    for (const e of list) {
      const p = path.join(d, e.name);
      if (e.isSymbolicLink()) continue;
      if (e.isDirectory()) { stack.push(p); continue; }
      if (!e.isFile()) continue;
      try { total += (await fs.promises.lstat(p)).size; files++; } catch { /* занят или нет доступа */ }
    }
  }
  return { total, files, partial: false };
}

async function children(dir, minutes) {
  let list = [];
  try { list = (await fs.promises.readdir(dir, { withFileTypes: true })).filter((e) => e.isDirectory() && !e.isSymbolicLink()); } catch { return []; }
  const budget = Date.now() + minutes * 60000;
  const out = [];
  for (const e of list) {
    if (/^(\$RECYCLE\.BIN|System Volume Information|Recovery|Config\.Msi)$/i.test(e.name)) continue;
    const r = await sizeOf(path.join(dir, e.name), budget);
    out.push({ name: e.name, ...r });
  }
  return out.sort((a, b) => b.total - a.total);
}

function free(drive) { try { const s = fs.statfsSync(`${drive}\\`); return { free: s.bavail * s.bsize, size: s.blocks * s.bsize }; } catch { return null; } }

const home = os.homedir();
const plan = [
  ['C:', 'C:\\', 8], ['D:', 'D:\\', 8], ['E:', 'E:\\', 8],
  ['профиль пользователя', home, 4], ['AppData\\Local', path.join(home, 'AppData', 'Local'), 4],
  ['проект', PROJECT, 3], ['данные студии', path.join(STUDIO, 'data'), 2],
];
const lines = [`# Отчёт о дисках, ${new Date().toLocaleString('ru-RU')}`, '',
  'Только отчёт: ничего не удалено и не перенесено. Удалять только по списку, который одобрил владелец (цель ночи 26.11.2026).', ''];
lines.push('| Диск | Свободно | Всего |', '|---|---|---|');
for (const d of ['C:', 'D:', 'E:']) { const f = free(d); lines.push(`| ${d} | ${f ? gb(f.free) : '?'} ГБ | ${f ? gb(f.size) : '?'} ГБ |`); }
lines.push('');
const t0 = Date.now();
for (const [title, dir, minutes] of plan) {
  const list = await children(dir, minutes);
  lines.push(`## ${title}: ${dir}`, '', '| Папка | ГБ | Файлов |', '|---|---|---|');
  for (const x of list.slice(0, 15)) lines.push(`| ${x.name} | ${gb(x.total)}${x.partial ? ' (не досчитано)' : ''} | ${x.files} |`);
  lines.push('');
  process.stdout.write(`${title}: ${list.slice(0, 5).map((x) => `${x.name} ${gb(x.total)} ГБ`).join(', ')}\n`);
}
lines.push(`Посчитано за ${Math.round((Date.now() - t0) / 60000)} мин.`, '');
fs.mkdirSync(path.dirname(OUT), { recursive: true });
fs.writeFileSync(OUT, lines.join('\n'));
process.stdout.write(`отчёт: ${OUT}\n`);
