// Сборка фильма из частей без перекодирования (цели ночи 26.11.2026: сборка сама после перерисовки части; время правки
// к сборке точное). Части пляжа одного формата (h264 High 1920x1080 30 к/с, aac 48 кГц, громкость уже сведена движком),
// поэтому склейка копированием потоков идёт секунды, а не 15 минут libx264, и студия делает её сама после каждой
// перерисовки части. Рядом с роликом карта сборки film/<фильм>.parts.json: какая часть с какой секунды, по длинам тех
// самых роликов, из которых склеено. По ней сайт переводит место правки в сцену и время внутри неё точно, даже когда
// часть потом перерисована (раньше карта считалась по нынешним длинам частей и после перерисовки отбрасывалась:
// аниматоры искали план по кадру).
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { SERIES, readJson, writeJsonAtomic, statSafe } from './common.mjs';

const r3 = (x) => Math.round(x * 1000) / 1000;
export const filmVideo = (film) => path.join(SERIES, film, 'film', `${film}.mp4`);
export const mapFile = (film) => path.join(SERIES, film, 'film', `${film}.parts.json`);

/** части по film-list.txt: [{ id, file }] (только те, у которых есть ролик) */
export function listParts(film) {
  let text = '';
  try { text = fs.readFileSync(path.join(SERIES, film, 'scenes', 'film-list.txt'), 'utf8'); } catch { return null; }
  const out = [];
  for (const l of text.split(/\r?\n/)) {
    const m = /^file '(.+)'$/.exec(l.trim());
    if (!m) continue;
    const file = m[1];
    if (statSafe(file)) out.push({ id: path.basename(path.dirname(file)), file });
  }
  return out;
}

function probe(file) {
  const out = execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels', '-of', 'json', file], { encoding: 'utf8', windowsHide: true, timeout: 60000 });
  const j = JSON.parse(out);
  const v = (j.streams || []).find((s) => s.codec_type === 'video'), a = (j.streams || []).find((s) => s.codec_type === 'audio');
  return { dur: Number(j.format?.duration) || 0, kind: [v?.codec_name, v?.width, v?.height, v?.r_frame_rate, a?.codec_name, a?.sample_rate, a?.channels].join('|') };
}

/** нужна ли новая сборка: ролик какой-нибудь части новее ролика фильма (или фильма нет) */
export function joinDue(film) {
  const parts = listParts(film);
  if (!parts || !parts.length) return null;
  const fv = statSafe(filmVideo(film));
  const newest = Math.max(...parts.map((p) => statSafe(p.file)?.mtimeMs || 0));
  return { due: !fv || newest > fv.mtimeMs + 1000, newest, parts: parts.length };
}

/** склеить фильм копированием потоков и записать карту сборки; бросает ошибку, если части разного формата */
export function joinFilm(film) {
  const parts = listParts(film);
  if (!parts || !parts.length) throw new Error(`${film}: нет scenes/film-list.txt или роликов частей`);
  const info = parts.map((p) => ({ ...p, ...probe(p.file), mtime: statSafe(p.file).mtimeMs }));
  const kinds = new Set(info.map((x) => x.kind));
  if (kinds.size > 1) throw new Error(`${film}: части разного формата, без перекодирования не склеить: ${[...kinds].join(' / ')}`);
  const out = filmVideo(film), dir = path.dirname(out);
  fs.mkdirSync(dir, { recursive: true });
  const list = path.join(dir, `.join-${process.pid}.txt`), tmp = path.join(dir, `.${film}.join-${process.pid}.part`);   // не .mp4: студия не примет недописанный ролик за фильм
  fs.writeFileSync(list, info.map((x) => `file '${x.file.replace(/\\/g, '/').replace(/'/g, "'\\''")}'`).join('\n') + '\n');
  try {
    execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', '-movflags', '+faststart', '-f', 'mp4', tmp], { windowsHide: true, stdio: 'ignore', timeout: 20 * 60000 });
    // ролик меняется одним переименованием: смотрящий прежнюю версию не ломается посреди записи
    fs.renameSync(tmp, out);
  } finally { fs.rmSync(list, { force: true }); fs.rmSync(tmp, { force: true }); }
  const st = statSafe(out);
  let t = 0;
  const map = {
    film, video: path.basename(out), mtimeMs: st.mtimeMs, size: st.size, made: new Date().toISOString(), how: 'склейка копированием потоков (studio/lib/join.mjs)',
    parts: info.map((x) => { const p = { scene: `${film}/${x.id}`, file: x.file, start: r3(t), dur: r3(x.dur), mtimeMs: x.mtime }; t += x.dur; return p; }),
  };
  writeJsonAtomic(mapFile(film), map);
  return map;
}

/** карта сборки, если она про этот самый ролик фильма (тот же размер и время файла), иначе null */
export function mapFor(film, video) {
  const m = readJson(mapFile(film), null);
  const st = video ? statSafe(video) : statSafe(filmVideo(film));
  if (!m || !st || m.size !== st.size || Math.abs(m.mtimeMs - st.mtimeMs) > 2000) return null;
  return m;
}
