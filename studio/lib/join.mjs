// Сборка фильма из частей без перекодирования (цели ночи 26.11.2026: сборка сама после перерисовки части; время правки
// к сборке точное). Части пляжа одного формата (h264 High 1920x1080 30 к/с, aac 48 кГц, громкость уже сведена движком),
// поэтому склейка копированием потоков идёт секунды, а не 15 минут libx264, и студия делает её сама после каждой
// перерисовки части. Рядом с роликом карта сборки film/<фильм>.parts.json: какая часть с какой секунды, по длинам тех
// самых роликов, из которых склеено. По ней сайт переводит место правки в сцену и время внутри неё точно, даже когда
// часть потом перерисована (раньше карта считалась по нынешним длинам частей и после перерисовки отбрасывалась:
// аниматоры искали план по кадру).
//
// Каждая сборка пишет НОВЫЙ файл с версией в имени: film/<фильм>.ГГГГММДД-ЧЧММСС.mp4, а карта сборки (поле video)
// указывает, какой ролик нынешний (координатор 26.11.2026: сборка пляжа с 19:58 каждые 5 минут падала на «EPERM:
// operation not permitted, rename …part -> …ep2-beach.mp4». Прежний ролик держал открытым сам сервер студии: он отдавал
// его смотрящим, а Windows не даёт заменить открытый файл; фильм стоял от 18:57, черновик ушёл из «Ждёт тебя»).
// Свой адрес у каждой версии: смотрящий прежнюю досматривает её, а не куски нового ролика по старым смещениям. Прежние
// версии убирает сервер, когда их никто не смотрит (server.mjs cleanOldFilms).
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { SERIES, DATA, readJson, writeJsonAtomic, statSafe, stamp } from './common.mjs';

const r3 = (x) => Math.round(x * 1000) / 1000;
const filmDir = (film) => path.join(SERIES, film, 'film');
export const mapFile = (film) => path.join(filmDir(film), `${film}.parts.json`);
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
/** свой ролик фильма: прежнее имя <фильм>.mp4 или версия <фильм>.ГГГГММДД-ЧЧММСС.mp4 (не превью и не копии рядом) */
export const isFilmVideo = (film, name) => new RegExp(`^${esc(film)}(\\.\\d{8}-\\d{6})?\\.mp4$`, 'i').test(name);

/** свои ролики фильма, свежие первыми: [{ name, file, mtimeMs, size }] */
export function filmVersions(film) {
  let names = [];
  try { names = fs.readdirSync(filmDir(film)).filter((n) => isFilmVideo(film, n)); } catch { return []; }
  return names.map((name) => { const file = path.join(filmDir(film), name), st = statSafe(file); return st?.isFile() ? { name, file, mtimeMs: st.mtimeMs, size: st.size } : null; })
    .filter(Boolean).sort((a, b) => b.mtimeMs - a.mtimeMs);
}
/** нынешний ролик фильма: на который указывает карта сборки; ролик новее карты (сборка руками, build-film.sh --join)
 *  или карты нет — самый свежий свой ролик. null, если роликов нет */
export function currentVideo(film, list = filmVersions(film)) {
  if (!list.length) return null;
  const m = readJson(mapFile(film), null);
  const ptr = m?.video ? list.find((x) => x.name === m.video) : null;
  return ptr && !(list[0].mtimeMs > ptr.mtimeMs + 2000) ? ptr : list[0];
}
/** путь нынешнего ролика фильма (роликов нет: прежнее имя <фильм>.mp4) */
export const filmVideo = (film) => currentVideo(film)?.file || path.join(filmDir(film), `${film}.mp4`);
/** прежние свои ролики (кроме нынешнего); since — когда их сменил нынешний (его время) */
export function oldVersions(film) {
  const list = filmVersions(film), cur = currentVideo(film, list);
  return cur ? list.filter((x) => x !== cur).map((x) => ({ ...x, since: cur.mtimeMs, current: cur.name })) : [];
}

/** итог последней сборки фильма: data/join.json { [фильм]: { ok, at, video?, sec?, error?, newest, session? } } */
const STATE = () => path.join(DATA, 'join.json');
export const joinState = (film) => (readJson(STATE(), {}) || {})[film] || null;
export function recordJoin(film, rec) {
  const all = readJson(STATE(), {}) || {};
  all[film] = rec;
  fs.mkdirSync(DATA, { recursive: true });
  writeJsonAtomic(STATE(), all);
}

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

/** нужна ли новая сборка: ролик какой-нибудь части новее нынешнего ролика фильма (или фильма нет) */
export function joinDue(film) {
  const parts = listParts(film);
  if (!parts || !parts.length) return null;
  const fv = currentVideo(film);
  const newest = Math.max(...parts.map((p) => statSafe(p.file)?.mtimeMs || 0));
  return { due: !fv || newest > fv.mtimeMs + 1000, newest, parts: parts.length };
}

/** склеить фильм копированием потоков в новый файл с версией в имени и записать карту сборки (она же указатель на
 *  нынешний ролик); бросает ошибку, если части разного формата или ffmpeg не справился */
export function joinFilm(film) {
  const parts = listParts(film);
  if (!parts || !parts.length) throw new Error(`${film}: нет scenes/film-list.txt или роликов частей`);
  const info = parts.map((p) => ({ ...p, ...probe(p.file), mtime: statSafe(p.file).mtimeMs }));
  const kinds = new Set(info.map((x) => x.kind));
  if (kinds.size > 1) throw new Error(`${film}: части разного формата, без перекодирования не склеить: ${[...kinds].join(' / ')}`);
  const dir = filmDir(film);
  fs.mkdirSync(dir, { recursive: true });
  let out = path.join(dir, `${film}.${stamp()}.mp4`);
  if (fs.existsSync(out)) out = path.join(dir, `${film}.${stamp(new Date(Date.now() + 1000))}.mp4`);
  const list = path.join(dir, `.join-${process.pid}.txt`), tmp = path.join(dir, `.${film}.join-${process.pid}.part`);   // не .mp4: студия не примет недописанный ролик за фильм
  fs.writeFileSync(list, info.map((x) => `file '${x.file.replace(/\\/g, '/').replace(/'/g, "'\\''")}'`).join('\n') + '\n');
  try {
    try {
      execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', list, '-c', 'copy', '-movflags', '+faststart', '-f', 'mp4', tmp], { windowsHide: true, stdio: ['ignore', 'ignore', 'pipe'], timeout: 20 * 60000 });
    } catch (e) {
      const said = String(e.stderr || '').trim().split(/\r?\n/).filter(Boolean).slice(-2).join(' / ');
      throw new Error(`ffmpeg не склеил: ${said || e.message.split('\n')[0]}`);
    }
    // в свободное имя: прежний ролик не трогается (его могут смотреть прямо сейчас), переименованию нечему мешать
    fs.renameSync(tmp, out);
  } finally { fs.rmSync(list, { force: true }); fs.rmSync(tmp, { force: true }); }
  const st = statSafe(out);
  let t = 0;
  const map = {
    film, video: path.basename(out), mtimeMs: st.mtimeMs, size: st.size, made: new Date().toISOString(), how: 'склейка копированием потоков (studio/lib/join.mjs)',
    parts: info.map((x) => { const p = { scene: `${film}/${x.id}`, file: x.file, start: r3(t), dur: r3(x.dur), mtimeMs: x.mtime }; t += x.dur; return p; }),
  };
  // указатель на нынешний ролик: с этой записи студия, сайт и одобрение смотрят новую версию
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
