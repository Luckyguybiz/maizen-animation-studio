#!/usr/bin/env node
// Перенос готовых кусков кэша под новый ключ, когда правка движка меняет формулу ключа, а не картинку.
//
//   node studio/tools/cache-rekey.mjs --new sancho-engine-<тема> [--engine sancho-engine] [--dry] [--only part3,episode1]
//        [--since tests/town/lib=2026-11-25T22:11:45]
//
// Зачем (26.11.2026): ключ куска не видел зону (мир) библиотеки: состояние плана называет место координатами, и файлы
// мира в ключ не попадали. Правка мира не сбрасывала куски: на пляже три плана держали убранные столбы. Исправленный
// движок кладёт мир в ключ, и ключи всех кусков обоих фильмов становятся другими. Перерисовывать всё незачем: кусок,
// нарисованный после последней правки мира своей библиотеки, верен. Движок этого знать не может (в имени куска нет,
// с каким миром он нарисован), студия знает: подмены библиотек оставляют папки `<lib>-old-ГГГГММДД-ЧЧММСС`.
//
// Правило. Для библиотеки берётся момент, с которого её мир такой, как сейчас: время самой поздней прежней библиотеки,
// у которой мир другой (её сменили на нынешний мир); если у всех прежних мир тот же, время самой ранней из них (до неё
// мир неизвестен); прежних нет: кусков не переносим. Кусок старше этого момента не переносится и рисуется заново.
// Перенос это жёсткая ссылка `<новый ключ>.mp4` на `<старый ключ>.mp4` (место на диске не тратится).
// --since <часть пути библиотеки>=<время>: момент назван руками, когда он известен из замера, а папки прежней
// библиотеки уже нет (подмена хранит две последние). 26.11.2026: мир города сверен у трёх библиотек, одинаков с
// подмены 25.11 22:11:45; к прогону папка той подмены уже была убрана следующей подменой.
// Запускать до слияния правки, пока рабочий движок считает старые ключи. Кадров не рисует; идёт через очередь.
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { PROJECT, SERIES, parseArgv } from '../lib/common.mjs';
import { viaQueue } from '../lib/heavy.mjs';
import { filmPlans, keysOf } from '../lib/enginekeys.mjs';

const a = parseArgv(process.argv.slice(2), ['dry']);
if (!a.new) { console.error('node studio/tools/cache-rekey.mjs --new sancho-engine-<тема> [--engine sancho-engine] [--dry] [--only ...]'); process.exit(2); }
const OLD = path.resolve(PROJECT, String(a.engine ?? 'sancho-engine')), NEW = path.resolve(PROJECT, String(a.new));
const only = a.only ? new Set(String(a.only).split(',')) : null;
if (viaQueue({ label: `перенос кэша кусков под ключ ${path.basename(NEW)}`, stage: 'check' })) await new Promise(() => {});

// (кэш кусков один, у рабочего движка: у копии движка своя папка .cache может быть пустой, а не ссылкой на общий кэш;
// 26.11.2026 второй проход с копией в роли прежнего движка не нашёл ни одного куска из 2740)
const segments = process.env.SANCHO_SEGMENTS ? path.resolve(process.env.SANCHO_SEGMENTS) : path.join(PROJECT, 'sancho-engine', '.cache', 'segments');
const { libraryDeps } = await import(pathToFileURL(path.join(NEW, 'packages/backends/own/src/library-deps.ts')).href);
/** текст зависимостей мира библиотеки (все куски мира) по новому движку */
const worldOf = (lib) => { try { return libraryDeps(lib)?.of(['zone:at:0,0,0']) ?? null; } catch { return null; } };
/** момент, с которого мир библиотеки такой, как сейчас (мс), или null: переносить нельзя */
const sinceMemo = new Map();
function worldSince(lib) {
  if (sinceMemo.has(lib)) return sinceMemo.get(lib);
  const now = worldOf(lib), dir = path.dirname(lib), base = path.basename(lib);
  const olds = fs.readdirSync(dir).map((n) => ({ n, m: new RegExp(`^${base}-old-(\\d{4})(\\d{2})(\\d{2})-(\\d{2})(\\d{2})(\\d{2})$`).exec(n) })).filter((x) => x.m)
    .map((x) => ({ dir: path.join(dir, x.n), at: new Date(+x.m[1], +x.m[2] - 1, +x.m[3], +x.m[4], +x.m[5], +x.m[6]).getTime() })).sort((p, q) => q.at - p.at);
  let since = null, why = 'прежних библиотек нет: мир до нынешней неизвестен';
  const said = [a.since].flat().filter(Boolean).map((x) => String(x).split('=')).find(([part]) => lib.split(path.sep).join('/').includes(part));
  if (said && Number.isFinite(Date.parse(said[1]))) { since = Date.parse(said[1]); why = 'момент назван в --since'; }
  else if (now && olds.length) {
    const other = olds.find((o) => worldOf(o.dir) !== now);
    since = (other ?? olds[olds.length - 1]).at;
    why = other ? `мир сменился при подмене ${path.basename(other.dir)}` : `мир тот же у всех ${olds.length} прежних библиотек, раньше ${path.basename(olds[olds.length - 1].dir)} неизвестен`;
  }
  console.log(`${path.relative(PROJECT, lib)}: ${since ? `куски новее ${new Date(since).toLocaleString('ru-RU')} переносятся (${why})` : `куски не переносятся (${why})`}`);
  sinceMemo.set(lib, since);
  return since;
}

// планы: фильмы и сцены эпизода 1 (их куски те же или свои: оба случая берутся по ключам)
const plans = filmPlans(SERIES);
// (черновик фильма эпизода 1 рисуется по своему плану в своём размере: его куски под своими ключами)
for (const p of [...plans]) { const draft = path.join(path.dirname(p.plan), 'film-draft.json'); if (path.basename(p.plan) === 'film.json' && fs.existsSync(draft)) plans.push({ ...p, id: `${p.id}/draft`, plan: draft }); }
const ep1 = path.join(SERIES, 'episode1', 'scenes');
if (fs.existsSync(ep1)) for (const d of fs.readdirSync(ep1)) { const plan = path.join(ep1, d, 'plan.json'); if (fs.existsSync(plan)) plans.push({ id: `episode1/${d}`, plan, lib: path.join(SERIES, 'tests', 'town', 'lib') }); }
const list = plans.filter((p) => !only || only.has(p.id) || only.has(p.id.split('/').pop()));

let linked = 0, same = 0, old = 0, none = 0, have = 0, failed = 0, next = 0;
const worker = async () => {
  while (next < list.length) {
    const p = list[next++];
    try {
      const since = worldSince(p.lib);
      const [was, now] = await Promise.all([keysOf(OLD, p), keysOf(NEW, p)]);
      let l = 0, o = 0, n = 0;
      for (const [shot, k] of now) {
        const w = was.get(shot);
        if (!w || w.count !== k.count) { n++; continue; }
        if (w.key === k.key) { same++; continue; }
        const from = path.join(segments, `${w.key}.mp4`), to = path.join(segments, `${k.key}.mp4`);
        if (fs.existsSync(to)) { have++; continue; }
        if (!fs.existsSync(from)) { n++; continue; }
        if (since === null || fs.statSync(from).mtimeMs <= since) { o++; continue; }
        if (!a.dry) { try { fs.linkSync(from, to); } catch { fs.copyFileSync(from, to, fs.constants.COPYFILE_EXCL); } }
        l++;
      }
      linked += l; old += o; none += n;
      console.log(`  ${p.id}: перенесено ${l}, старше смены мира ${o}, нет куска ${n} (планов ${now.size})`);
    } catch (e) { failed++; console.log(`  ${p.id}: ключи не сняты: ${String(e.message).slice(0, 120)}`); }
  }
};
await Promise.all([worker(), worker()]);
console.log(`${a.dry ? 'проба, ничего не записано: ' : ''}перенесено кусков ${linked}; уже под новым ключом ${have}; ключ не менялся ${same}; старше смены мира (нарисуются заново) ${old}; без готового куска ${none}; планов с ошибкой ${failed}`);
process.exit(failed ? 1 : 0);
