// Части фильма из частей: один разбор списка series/<фильм>/scenes/film-list.txt на всю студию.
//
// Проверка уроков 28.11.2026, причина 6: студия знала вид «фильм из частей» по имени одной папки (ep2-beach) и по
// одному виду списка. Третий фильм (series/ep3-wolves) устроен иначе, и с ним вышло бы то же, что со свадьбой 28.11:
// карточка есть, а ролик «ещё собирается». Список частей читали десять мест студии, каждое своим выражением.
//
// Два вида списка:
//   file '<...>/scenes/<часть>/<ролик>.mp4'   строки ffmpeg concat (пляж): ролик части лежит в её папке;
//   scenes/<сцена>/plan.json                  строки планов (третий фильм): ролик сцены это film/parts/<сцена>.mp4,
//                                             его пишет series/<фильм>/tools/render-film.sh.
// Ролик всего фильма у обоих: series/<фильм>/film/<фильм>.mp4 (у пляжа с версией в имени, lib/join.mjs).
import fs from 'node:fs';
import path from 'node:path';
import { SERIES } from './common.mjs';

/** части фильма по порядку списка: [{ id, plan, video, byPlan }]; списка нет: [] */
export function filmParts(film) {
  let text; try { text = fs.readFileSync(path.join(SERIES, film, 'scenes', 'film-list.txt'), 'utf8'); } catch { return []; }
  const out = [], dir = path.join(SERIES, film);
  for (const l of text.split(/\r?\n/)) {
    const m = /scenes[\\/]([^\\/]+)[\\/]([^\\/']+\.mp4)/i.exec(l);
    if (m) { out.push({ id: m[1], plan: path.join(dir, 'scenes', m[1], 'plan.json'), video: path.join(dir, 'scenes', m[1], m[2]), byPlan: false }); continue; }
    const p = /^\s*(?:file\s+')?scenes[\\/]([^\\/]+)[\\/]plan\.json'?\s*$/i.exec(l);
    if (p) out.push({ id: p[1], plan: path.join(dir, 'scenes', p[1], 'plan.json'), video: path.join(dir, 'film', 'parts', `${p[1]}.mp4`), byPlan: true });
  }
  return out;
}

/** фильм из частей: есть список частей и нет плана всего фильма (render/film.json) */
export const isPartsFilm = (film) => fs.existsSync(path.join(SERIES, film, 'scenes', 'film-list.txt')) && !fs.existsSync(path.join(SERIES, film, 'render', 'film.json'));

/** папки фильмов из частей в series/ (имя папки фильма: episodeN или epN-имя) */
export function partsFilms() {
  try { return fs.readdirSync(SERIES, { withFileTypes: true }).filter((d) => d.isDirectory() && /^(episode\d+|ep\d+-[\w-]+)$/i.test(d.name) && isPartsFilm(d.name)).map((d) => d.name); } catch { return []; }
}

/**
 * Сборка фильма, нарисованного в Blender (blender-engine/blender_film.py): series/<фильм>/film-blender/<фильм>-blender-
 * draft.<время>.mp4 или <фильм>-blender.<время>.mp4, самая новая по времени файла; копии для телефона (.tel, .phone) не
 * в счёт. Нет такой: null. Координатор 04.12.2026: владелец одобрил в чате ролики 3 и 5, нарисованные в Blender, а
 * студия знала только сборку частей film/<фильм>.mp4 и отвечала «одобрять нечего».
 */
export function blenderFilm(film) {
  const dir = path.join(SERIES, film, 'film-blender');
  const re = new RegExp(`^${film}-blender(?:-draft)?(?:\\.\\d{8}-\\d{6})?\\.mp4$`, 'i');   // имя папки фильма: [\w-]
  let best = null, bestT = 0;
  try {
    for (const f of fs.readdirSync(dir)) {
      if (!re.test(f)) continue;
      const t = fs.statSync(path.join(dir, f)).mtimeMs;
      if (t > bestT) { best = path.join(dir, f); bestT = t; }
    }
  } catch { /* папки нет */ }
  return best;
}
