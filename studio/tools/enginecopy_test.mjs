// A copy of the engine (git worktree) runs its own packages, not the working engine's (studio/lib/enginecopy.mjs).
//   node studio/tools/enginecopy_test.mjs
// 30.11.2026: the copies shared the working engine's node_modules by a link, so every import by a package name
// (@sancho/…) ran the code of work/win: a branch's regression tests and pair runs were half the working engine.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { foreignPackages, ownPackages } from '../lib/enginecopy.mjs';

const root = fs.mkdtempSync(path.join(os.tmpdir(), 'enginecopy-'));
const main = path.join(root, 'engine'), copy = path.join(root, 'engine-topic');
const put = (f, text) => { fs.mkdirSync(path.dirname(f), { recursive: true }); fs.writeFileSync(f, text); };
// two engines: package `a` says who it is, package `b` asks `a` by its name
for (const [dir, who] of [[main, 'main'], [copy, 'copy']]) {
  put(path.join(dir, 'packages/a/package.json'), JSON.stringify({ name: '@sancho/a', type: 'module', exports: './index.mjs' }));
  put(path.join(dir, 'packages/a/index.mjs'), `export const who = '${who}';\n`);
  put(path.join(dir, 'packages/backends/b/package.json'), JSON.stringify({ name: '@sancho/b', type: 'module', exports: './index.mjs' }));
  put(path.join(dir, 'packages/backends/b/index.mjs'), "import { who } from '@sancho/a';\nimport { lib } from 'outer';\nconsole.log(who + ' ' + lib);\n");
}
put(path.join(main, 'packages/gone/package.json'), JSON.stringify({ name: '@sancho/gone', type: 'module' }));   // the branch has no such package
put(path.join(main, 'node_modules/outer/package.json'), JSON.stringify({ name: 'outer', type: 'module', exports: './index.mjs' }));
put(path.join(main, 'node_modules/outer/index.mjs'), "export const lib = 'lib';\n");
put(path.join(main, 'node_modules/.package-lock.json'), '{}');
fs.mkdirSync(path.join(main, 'node_modules/@sancho'), { recursive: true });
fs.symlinkSync(path.join(main, 'packages/a'), path.join(main, 'node_modules/@sancho/a'), 'junction');
fs.symlinkSync(path.join(main, 'packages/backends/b'), path.join(main, 'node_modules/@sancho/b'), 'junction');
fs.symlinkSync(path.join(main, 'packages/gone'), path.join(main, 'node_modules/@sancho/gone'), 'junction');
// the copy as they were made: node_modules is a link to the working engine's
fs.symlinkSync(path.join(main, 'node_modules'), path.join(copy, 'node_modules'), 'junction');
const run = (dir) => execFileSync(process.execPath, [path.join(dir, 'packages/backends/b/index.mjs')], { encoding: 'utf8', windowsHide: true }).trim();

assert.equal(run(main), 'main lib');
assert.equal(run(copy), 'main lib', 'the defect: the copy asks package a by its name and gets the working engine');
assert.deepEqual(foreignPackages(copy, main).map((x) => x.name).sort(), ['a', 'b', 'gone']);

const r = ownPackages(copy, main);
assert.equal(r.changed, true);
assert.deepEqual(r.own.sort(), ['a', 'b']);
assert.deepEqual(r.missing, ['gone']);
assert.equal(run(copy), 'copy lib', 'the copy runs its own package, the outer library is still found');
assert.equal(run(main), 'main lib', 'the working engine is as it was');
assert.deepEqual(foreignPackages(copy, main).map((x) => x.name), ['gone'], 'only the package the branch does not have is not its own');
assert.ok(fs.existsSync(path.join(main, 'node_modules/outer/index.mjs')) && fs.existsSync(path.join(main, 'node_modules/@sancho/a/index.mjs')), 'nothing of the working engine was removed');
assert.equal(fs.lstatSync(path.join(copy, 'node_modules')).isSymbolicLink(), false);
assert.ok(fs.existsSync(path.join(copy, 'node_modules/.package-lock.json')));

const again = ownPackages(copy, main);
assert.equal(again.changed, false, 'the second call changes nothing');
assert.deepEqual(ownPackages(main, main), { changed: false, own: [], missing: [] }, 'the working engine itself is left alone');

// links first, then the folders: nothing of the working engine is behind them
for (const d of [path.join(copy, 'node_modules/@sancho'), path.join(copy, 'node_modules'), path.join(main, 'node_modules/@sancho')]) for (const e of fs.readdirSync(d)) { try { if (fs.lstatSync(path.join(d, e)).isSymbolicLink()) { try { fs.unlinkSync(path.join(d, e)); } catch { fs.rmdirSync(path.join(d, e)); } } } catch { /* gone */ } }
fs.rmSync(root, { recursive: true, force: true });
console.log('enginecopy: ok (the copy ran the working engine, now its own; the working engine untouched; idempotent)');
