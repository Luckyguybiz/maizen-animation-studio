#!/usr/bin/env node
// Запуски дочерних процессов, которые не прячут окно консоли (studio/lib/nowindow.mjs).
//   node studio/tools/nowindow-check.mjs            все инструменты студии и серии; код 3, если есть
//   node studio/tools/nowindow-check.mjs ФАЙЛ ...   только эти файлы
import fs from 'node:fs';
import path from 'node:path';
import { PROJECT } from '../lib/common.mjs';
import { windowIssues } from '../lib/nowindow.mjs';

const SKIP = new Set(['node_modules', 'data', '.cache', '__pycache__', 'textures', 'render', 'scenes', 'voice', 'sounds', 'assets', 'ui', 'fonts', 'night', 'learn']);
function walk(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    // (a built library of a world is a folder with a manifest: thousands of files, no code of ours)
    if (e.isDirectory()) { if (!SKIP.has(e.name) && !fs.existsSync(path.join(dir, e.name, 'manifest.json'))) walk(path.join(dir, e.name), out); }
    else if (/\.(mjs|cjs|js|ts|py)$/.test(e.name)) out.push(path.join(dir, e.name));
  }
  return out;
}
const named = process.argv.slice(2).filter((x) => !x.startsWith('--'));
const files = named.length ? named.map((f) => path.resolve(f)) : [...walk(path.join(PROJECT, 'studio')), ...walk(path.join(PROJECT, 'series'))];
let n = 0;
for (const f of files) {
  for (const i of windowIssues(f)) { n++; console.log(`${path.relative(PROJECT, f).replace(/\\/g, '/')}:${i.line}: ${i.what}`); }
}
console.log(n ? `запусков, которые не прячут окно консоли: ${n} (как чинить: шапка studio/lib/nowindow.mjs)` : `окно консоли прячут все запуски (файлов ${files.length})`);
process.exitCode = n ? 3 : 0;
