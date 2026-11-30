// Копия движка (git worktree) работает своим кодом, а не кодом рабочего движка.
//
// 30.11.2026: копии веток (sancho-engine-<тема>) делались с папкой node_modules ссылкой на node_modules рабочего движка.
// В ней пакеты движка (@sancho/schema, assets, render, staging, pipeline …) это ссылки на папки рабочего движка. Значит
// в копии своим был только пакет, из которого запущена команда (его файлы зовутся относительным путём), а всё, что
// зовётся по имени пакета, шло из work/win: тест ветки в tests/regressions проверял код рабочего движка, прогон парой
// не увидел бы правку в другом пакете, а список файлов страницы рендера (--live) называл файлы рабочего движка.
// Нашлось по следу ошибки: тест из sancho-engine-pack упал в sancho-engine/packages/pipeline/src/build.ts.
// Пакет слияния 28.11 (work/pack) правит один пакет backends/own: его сверка этим не задета.
//
//   foreignPackages(copy, main)   пакеты, которые копия берёт не из себя: [{ name, from }]
//   ownPackages(copy, main)       дать копии свои пакеты: node_modules копии становится папкой, чужие библиотеки в ней
//                                 ссылками на библиотеки рабочего движка, @sancho/* ссылками на папки самой копии
import fs from 'node:fs';
import path from 'node:path';

const real = (p) => { try { return fs.realpathSync.native(p); } catch { return null; } };
const within = (p, dir) => { const a = path.resolve(p).toLowerCase(), b = path.resolve(dir).toLowerCase(); return a === b || a.startsWith(b + path.sep); };
const isLink = (p) => { try { return fs.lstatSync(p).isSymbolicLink(); } catch { return false; } };
/** убрать саму ссылку, никогда не то, на что она ведёт (обе команды не рекурсивны: папку с файлами они не тронут) */
function dropLink(p) { try { fs.unlinkSync(p); } catch { fs.rmdirSync(p); } }
const SCOPE = '@sancho';

/** пакеты движка, которые копия copy берёт не из себя (main это рабочий движок): [{ name, from }] */
export function foreignPackages(copy, main) {
  const me = real(copy) || path.resolve(copy);
  let names = []; try { names = fs.readdirSync(path.join(main, 'node_modules', SCOPE)); } catch { /* нет пакетов: нечего сверять */ }
  return names.map((name) => ({ name, from: real(path.join(copy, 'node_modules', SCOPE, name)) })).filter((x) => !x.from || !within(x.from, me));
}

/**
 * Даёт копии copy свои пакеты движка. Возвращает { changed, own: [имена], missing: [имена, которых в копии нет] }.
 * Рабочему движку (copy === main) ничего не делает.
 */
export function ownPackages(copy, main) {
  const res = { changed: false, own: [], missing: [] };
  const me = real(copy) || path.resolve(copy), base = real(main) || path.resolve(main);
  if (me.toLowerCase() === base.toLowerCase()) return res;
  const mainNm = path.join(base, 'node_modules'), nm = path.join(me, 'node_modules');
  if (!fs.existsSync(path.join(mainNm, SCOPE))) return res;
  // the cache is one for all the copies (the engine's rule: `.cache` of a tree is a link to the working engine's cache,
  // its keys are by content). 30.11.2026: a copy with its own packages looked for the cache in itself, found none, and
  // the pair run said the picture changes in 1356 plans of 1356. What a copy gathered of its own is set aside, not removed
  const cache = path.join(me, '.cache'), mainCache = path.join(base, '.cache');
  if (fs.existsSync(mainCache) && !isLink(cache)) {
    if (fs.existsSync(cache)) fs.renameSync(cache, `${me}.cache-own-${Date.now()}`);   // (beside the copy, not in its tree)
    fs.symlinkSync(mainCache, cache, 'junction');
    res.changed = true;
  }
  if (isLink(nm)) { dropLink(nm); res.changed = true; }
  fs.mkdirSync(nm, { recursive: true });
  for (const e of fs.readdirSync(mainNm, { withFileTypes: true })) {
    if (e.name === SCOPE) continue;
    const to = path.join(nm, e.name), from = path.join(mainNm, e.name);
    if (fs.existsSync(to) || isLink(to)) continue;
    if (fs.statSync(from).isDirectory()) fs.symlinkSync(from, to, 'junction'); else fs.copyFileSync(from, to);
    res.changed = true;
  }
  const scope = path.join(nm, SCOPE);
  if (isLink(scope)) { dropLink(scope); res.changed = true; }
  fs.mkdirSync(scope, { recursive: true });
  for (const name of fs.readdirSync(path.join(mainNm, SCOPE))) {
    const target = real(path.join(mainNm, SCOPE, name));
    if (!target || !within(target, base)) continue;                       // (не пакет движка: не наше дело)
    const mine = path.join(me, path.relative(base, target)), link = path.join(scope, name);
    if (!fs.existsSync(mine)) { res.missing.push(name); if (isLink(link)) { dropLink(link); res.changed = true; } continue; }
    const now = real(link);
    if (now && now.toLowerCase() === (real(mine) || mine).toLowerCase()) { res.own.push(name); continue; }
    if (isLink(link)) dropLink(link);
    else if (fs.existsSync(link)) throw new Error(`${link}: не ссылка, а папка: копию движка не трогаю`);
    fs.symlinkSync(mine, link, 'junction');
    res.own.push(name); res.changed = true;
  }
  return res;
}

/** одна строка для журнала команды: что сделано с копией */
export function tellOwn(copy, r) {
  if (!r.changed) return '';
  return `копия ${path.basename(copy)}: пакеты движка (${SCOPE}/*, ${r.own.length}) теперь её собственные; раньше брались из рабочего движка${r.missing.length ? `; в ветке нет: ${r.missing.join(', ')}` : ''}`;
}
