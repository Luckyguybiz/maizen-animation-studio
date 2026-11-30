// Обзор эпизода из файлов серии: сцены, планы, проверка, рендер, видео, лист кадров, реплики и дубли.
import fs from 'node:fs';
import path from 'node:path';
import { execFile } from 'node:child_process';
import { STUDIO, SERIES, SCENES, VOICE_WORK, TAKES, EXT, readJson, fileInfo, statSafe, fileUrl } from './common.mjs';
import { filmParts, partsFilms } from './filmparts.mjs';
import { animationFinal } from './review.mjs';
import { criticReportFile } from './aiwatch.mjs';
import { mapFor, currentVideo, isFilmVideo } from './join.mjs';

/** итог автопроверки кадров ролика (отчёт сторожа): { problem, unsure, ok, reviewed, fresh }; fresh: отчёт по этой версии файла */
const criticCache = new Map();
function criticOf(key, video) {
  if (!video?.path) return null;
  const file = criticReportFile(key, video.path);
  const st = statSafe(file);
  if (!st) return null;
  const tag = String(st.mtimeMs);
  let c = criticCache.get(file);
  if (!c || c.tag !== tag) {
    const r = readJson(file, null);
    c = { tag, sum: r?.summary ? { problem: r.summary.problem || 0, unsure: r.summary.unsure || 0, ok: r.summary.ok || 0, reviewed: r.reviewed || null, size: r.videoSize, mtime: r.videoMtime } : null };
    criticCache.set(file, c);
    if (criticCache.size > 300) criticCache.delete(criticCache.keys().next().value);
  }
  if (!c.sum) return null;
  const { size, mtime, ...sum } = c.sum;
  return { ...sum, fresh: size === video.size && Math.abs(Date.parse(mtime) - Date.parse(video.mtime)) < 2000 };
}

const natural = (a, b) => a.localeCompare(b, 'ru', { numeric: true, sensitivity: 'base' });
const readText = (f) => { try { return fs.readFileSync(f, 'utf8'); } catch { return null; } };
const r2 = (x) => Math.round(x * 100) / 100;

const kinds = (s) => Object.fromEntries((s || '').split(',').map((x) => x.trim()).filter(Boolean).map((x) => { const m = /^(\S+)\s+(\d+)$/.exec(x); return m ? [m[1], Number(m[2])] : [x, 1]; }));

/** check.log движка: "план X: пропусков нет" или "пропуски (N: ...)", "стандарт: выполнен" или "промахи (N: ...)" */
export function parseCheck(text) {
  const r = { found: false, planId: null, summary: null, shots: null, seconds: null, gaps: 0, gapKinds: {}, gapLines: [], standard: null, misses: 0, missKinds: {}, missLines: [], feet: null, ok: false };
  if (!text) return r;
  let mode = null;
  for (const raw of text.split(/\r?\n/)) {
    const line = raw.replace(/\s+$/, '');
    if (!line.trim()) { mode = null; continue; }
    if (/^\s/.test(line)) {
      if (/ступни по земле/.test(line)) continue;
      if (mode === 'gaps') r.gapLines.push(line.trim());
      else if (mode === 'norms') r.missLines.push(line.trim());
      continue;
    }
    mode = null;
    let m;
    if ((m = /^план (\S+): пропуски \((\d+)(?::\s*([^)]*))?\)/.exec(line))) { r.planId = m[1]; r.gaps = Number(m[2]); r.gapKinds = kinds(m[3]); r.summary = `пропуски: ${m[2]}`; mode = 'gaps'; }
    else if ((m = /^план (\S+): (.*пропусков нет.*)$/.exec(line))) {
      r.planId = m[1]; r.summary = m[2];
      const n = /(\d+) планов, ([\d.]+) с/.exec(m[2]); if (n) { r.shots = Number(n[1]); r.seconds = Number(n[2]); }
    }
    else if ((m = /^стандарт: промахи \((\d+)(?::\s*([^)]*))?\)/.exec(line))) { r.standard = 'промахи'; r.misses = Number(m[1]); r.missKinds = kinds(m[2]); mode = 'norms'; }
    else if (/^стандарт: выполнен/.test(line)) r.standard = 'выполнен';
    else if (line.startsWith('ступни:')) r.feet = line;
  }
  r.found = r.summary != null || r.standard != null;
  r.ok = r.found && r.gaps === 0 && r.misses === 0;
  return r;
}

/** render.log: первая строка (черновик или чистовой), последние "N/M кадров", итоговый JSON */
export function parseRender(text) {
  const r = { found: false };
  if (!text) return r;
  const lines = text.split(/\r?\n/);
  const first = lines.find((l) => l.trim() && !/ExperimentalWarning|trace-warnings/.test(l));
  if (first && !first.startsWith('{')) r.note = first.trim();
  const counts = lines.map((l) => /^(\d+)\/(\d+)\s+кадр/.exec(l)).filter(Boolean);
  if (counts.length) { const c = counts.at(-1); r.framesDone = Number(c[1]); r.framesTotal = Number(c[2]); }
  const start = lines.findIndex((l) => l.trim() === '{');
  if (start >= 0) {
    try {
      const j = JSON.parse(lines.slice(start).join('\n').replace(/\}[^}]*$/, '}'));
      Object.assign(r, {
        id: j.id, quality: j.quality, size: j.size, fps: j.fps, frames: j.frames, seconds: j.seconds, shots: j.shots, codec: j.codec,
        wallSeconds: j.wallSeconds, framesPerSecond: j.framesPerSecond, lufs: j.lufs, truePeak: j.truePeak, out: j.out, sheet: j.sheet,
        motion: j.motion ? { cutsPerMin: j.motion.cutsPerMin, shotMedian: j.motion.shotMedian, diffP50: j.motion.diffP50, misses: j.motion.misses || [] } : undefined,
      });
      r.complete = true;
    } catch { /* рендер ещё идёт */ }
  }
  r.found = true;
  return r;
}

// ---- длительность видео через ffprobe, с памятью по времени изменения
const probeCache = new Map();
function probe(file, mtimeMs) {
  const key = `${file}|${mtimeMs}`;
  if (probeCache.has(key)) return probeCache.get(key);
  const p = new Promise((resolve) => {
    execFile('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'default=nw=1:nk=1', file], { timeout: 8000, windowsHide: true }, (err, out) => {
      const d = Number(String(out || '').trim());
      resolve(!err && Number.isFinite(d) && d > 0 ? r2(d) : null);
    });
  });
  probeCache.set(key, p);
  // длина не прочиталась (файл ещё пишется или ffprobe не успел на занятой машине): через 20 с спросим снова
  p.then((d) => { if (d == null) setTimeout(() => { if (probeCache.get(key) === p) probeCache.delete(key); }, 20000).unref(); });
  if (probeCache.size > 400) probeCache.delete(probeCache.keys().next().value);
  return p;
}

async function videoInfo(file) {
  const fi = fileInfo(file);
  if (!fi) return null;
  fi.duration = await probe(file, Date.parse(fi.mtime));
  return fi;
}

function walk(dir, depth, out = []) {
  let list; try { list = fs.readdirSync(dir, { withFileTypes: true }); } catch { return out; }
  for (const d of list) {
    const full = path.join(dir, d.name);
    if (d.isDirectory()) { if (depth > 0) walk(full, depth - 1, out); }
    else out.push(full);
  }
  return out;
}

export function listSceneDirs() {
  let list; try { list = fs.readdirSync(SCENES, { withFileTypes: true }); } catch { return []; }
  return list.filter((d) => d.isDirectory() && fs.existsSync(path.join(SCENES, d.name, 'plan.json'))).map((d) => d.name).sort(natural);
}

async function sceneInfo(id) {
  const dir = id.includes('/') ? path.join(SERIES, id.split('/')[0], 'scenes', id.split('/')[1]) : path.join(SCENES, id);
  const planFile = path.join(dir, 'plan.json');
  const plan = readJson(planFile, {}) || {};
  const shots = [];
  let t = 0;
  for (const [i, s] of (plan.shots || []).entries()) {
    const dur = Number(s.dur) || 0;
    shots.push({ n: i + 1, start: r2(t), dur, actors: Object.keys(s.actors || {}), on: s.cam?.on, move: s.cam?.move });
    t += dur;
  }
  const files = walk(dir, 2);
  // (сцена фильма, чей список частей назван планами: ролик сцены лежит в film/parts/<сцена>.mp4, lib/filmparts.mjs)
  if (id.includes('/')) { const pv = path.join(SERIES, id.split('/')[0], 'film', 'parts', `${id.split('/')[1]}.mp4`); if (fs.existsSync(pv)) files.push(pv); }
  const videos = (await Promise.all(files.filter((f) => EXT.video.has(path.extname(f).toLowerCase())).map(videoInfo))).filter(Boolean).sort((a, b) => b.mtime.localeCompare(a.mtime));
  const images = files.filter((f) => EXT.image.has(path.extname(f).toLowerCase()) && path.basename(f).toLowerCase() !== 'sheet.jpg')
    .map(fileInfo).filter(Boolean).sort((a, b) => b.mtime.localeCompare(a.mtime));
  const updated = files.map((f) => statSafe(f)?.mtimeMs || 0).reduce((a, b) => Math.max(a, b), 0);
  const checkFile = path.join(dir, 'check.log'), renderFile = path.join(dir, 'render.log');
  const other = id.includes('/') ? otherTitle(id.split('/')[0]) : null;
  const n = other ? null : /(\d+)$/.exec(id);
  const gen = path.join(SERIES, 'tools', `make-${id}.py`);
  return {
    id, n: n ? Number(n[1]) : null, title: other ? `${other}: ${id.split('/')[1]}` : n ? `Сцена ${n[1]}` : id, dir,
    planId: plan.id || id, plan: fileInfo(planFile), fps: plan.fps || 30, width: plan.width, height: plan.height,
    cast: Object.fromEntries(Object.entries(plan.cast || {}).map(([k, v]) => [k, v?.role || ''])),
    speakers: Object.fromEntries(Object.entries(plan.speakers || {}).map(([k, v]) => [k, v?.color || null])),
    shotCount: shots.length, duration: r2(t), shots,
    lines: (plan.lines || []).map((l) => ({ t: l.t, who: l.who, text: l.text, dur: l.dur })),
    check: { ...parseCheck(readText(checkFile)), file: fileInfo(checkFile) },
    render: { ...parseRender(readText(renderFile)), file: fileInfo(renderFile) },
    stillsLog: fileInfo(path.join(dir, 'stills.log')),
    videos, video: videos[0] || null, critic: criticOf(id, videos[0]),
    sheet: fileInfo(path.join(dir, 'sheet.jpg')),
    images: images.slice(0, 16),
    generator: fileInfo(gen),
    updated: updated ? new Date(updated).toISOString() : null,
  };
}

/** другие видео серии (series/<папка>/film/*.mp4 и scenes/film-list.txt: порядок частей), например ep2-beach */
const OTHER_TITLES = { 'ep2-beach': 'Пляж' };
/** название фильма из частей: своё, иначе из studio/releases.json без «Видео N: », иначе имя папки */
function otherTitle(g) {
  if (OTHER_TITLES[g]) return OTHER_TITLES[g];
  const t = (readJson(path.join(STUDIO, 'releases.json'), null)?.releases || []).find((r) => r.id === g)?.title;
  return t ? String(t).replace(/^Видео \d+:\s*/, '') : g;
}
/** фильмы из частей: названные выше и любая папка фильма со списком частей без плана всего фильма (lib/filmparts.mjs).
 *  28.11.2026: студия знала этот вид фильма по одному имени, ep2-beach; третий фильм (ep3-wolves) она бы не показала */
function otherVideoDirs() {
  return [...new Set([...Object.keys(OTHER_TITLES).filter((g) => fs.existsSync(path.join(SERIES, g, 'scenes'))), ...partsFilms()])];
}
function listOtherSceneIds() {
  const out = [];
  for (const g of otherVideoDirs()) {
    let list; try { list = fs.readdirSync(path.join(SERIES, g, 'scenes'), { withFileTypes: true }); } catch { continue; }
    for (const d of list) if (d.isDirectory() && fs.existsSync(path.join(SERIES, g, 'scenes', d.name, 'plan.json'))) out.push(`${g}/${d.name}`);
  }
  return out;
}
/**
 * Монтаж фильма (решение владельца 25.11.2026: на одобрение идёт монтаж, а не склейка частей аниматором):
 * series/<фильм>/edit/<фильм>-montage.mp4 и карта рядом, <имя>.map.json, clips: [{n, src, in, out, t0, t1}].
 * Часть монтажа это клип: с t0 по t1 ролика идёт источник src со своего времени in. Поле at части: время в источнике
 * в начале клипа; заметка в момент T ложится на сцену src и время at + (T - start).
 */
async function montageOf(g) {
  const file = path.join(SERIES, g, 'edit', `${g}-montage.mp4`);
  const video = await videoInfo(file);
  const map = video ? readJson(file.replace(/\.mp4$/i, '.map.json'), null) : null;
  if (!video || !Array.isArray(map?.clips) || !map.clips.length) return null;
  const r3 = (x) => Math.round(Number(x) * 1000) / 1000;
  // У фильма из частей источник клипа это часть (src: part12), она и есть сцена. У фильма с планом (эпизод 1) источник
  // один, ролик всего фильма (src: draft), а сцена клипа находится по времени источника в плане, по которому источник
  // нарисован: его называет лист монтажа (edl.json: sources[src].plan, _scenes с t0 и t1). at: время от начала сцены.
  const bySrc = sourceScenes(g, map);
  const parts = map.clips.map((c) => {
    const scenes = bySrc[c.src];
    const sc = scenes ? scenes.find((x) => c.in >= x.t0 - 1e-6 && c.in < x.t1 - 1e-6) || scenes.filter((x) => x.t0 <= c.in).at(-1) || scenes[0] : null;
    if (sc) return { scene: `${g}/${sc.id}`, start: r3(c.t0), dur: r3(c.t1 - c.t0), at: r3(Math.max(0, c.in - sc.t0)), clip: c.n, title: sc.title || sc.id, cut: c.note || undefined };
    return { scene: `${g}/${c.src}`, start: r3(c.t0), dur: r3(c.t1 - c.t0), at: r3(c.in), clip: c.n, cut: c.note || undefined };
  });
  return { video, parts, seconds: Number(map.seconds) || null };
}
/** сцены источников монтажа: { имя источника: _scenes плана, по которому он нарисован }; у источника без плана записи нет */
function sourceScenes(g, map) {
  const root = path.dirname(SERIES), at = (p) => path.resolve(root, String(p).replace(/\\/g, '/'));
  const edl = readJson(map?.edl ? at(map.edl) : path.join(SERIES, g, 'edit', 'edl.json'), null);
  const out = {};
  for (const [name, s] of Object.entries(edl?.sources || {})) {
    const scenes = s?.plan ? readJson(at(s.plan), null)?._scenes : null;
    if (Array.isArray(scenes) && scenes.length && scenes.every((x) => x && x.id && Number.isFinite(x.t0) && Number.isFinite(x.t1))) out[name] = scenes;
  }
  return out;
}
async function otherFilms(scenes) {
  const out = [];
  for (const g of otherVideoDirs()) {
    const montage = await montageOf(g);
    // Правило владельца 25.11.2026: монтаж делается только после принятого финала анимации. Пока финал анимации не
    // принят, главный ролик фильма (id фильма) это сборка аниматора, по ней одобряют анимацию; монтаж, собранный раньше,
    // не на одобрение (early). После принятого финала главный ролик это монтаж, по нему одобряют монтаж.
    let fin = { accepted: false }; try { fin = animationFinal(g); } catch { /* решений ещё нет */ }
    const onApproval = !!montage && fin.accepted && Date.parse(montage.video.mtime) >= Date.parse(fin.at);
    if (montage) out.push({ id: onApproval ? g : `${g}-montage`, film: g, n: null, title: `${otherTitle(g)}: ${onApproval ? 'монтаж' : 'СТАРЫЙ монтаж, не смотреть'}${onApproval ? '' : ' (собран до принятия анимации)'}`, videos: [montage.video], video: montage.video, duration: montage.video.duration || montage.seconds, parts: montage.parts, updated: montage.video.mtime, montage: true, ...(onApproval ? {} : { early: true }) });
    let names; try { names = fs.readdirSync(path.join(SERIES, g, 'film')).filter((f) => EXT.video.has(path.extname(f).toLowerCase()) && !/\.tmp\.mp4$/i.test(f)); } catch { continue; }
    // каждая сборка пишет новый файл с версией в имени (lib/join.mjs); прежние версии ждут, пока их досмотрят, и не
    // показываются: главный ролик фильма тот, на который указывает карта сборки
    const cur = currentVideo(g);
    names = names.filter((f) => !isFilmVideo(g, f) || f === cur?.name);
    const videos = (await Promise.all(names.map((f) => videoInfo(path.join(SERIES, g, 'film', f))))).filter(Boolean).sort((a, b) => b.mtime.localeCompare(a.mtime));
    if (!videos.length) continue;
    const main = (cur && videos.find((v) => v.name === cur.name)) || videos.find((v) => !/small|preview|proxy/i.test(v.name)) || videos[0];
    // части фильма в порядке склейки: файлы из film-list.txt (ffmpeg concat)
    const order = filmParts(g);
    let t = 0;
    let parts = [];
    // карта сборки (lib/join.mjs): части и их длины ровно те, из которых склеен этот ролик; верна и после перерисовки
    // части. Без неё длины берутся у нынешних роликов частей (после перерисовки сервер такую карту отбрасывает)
    const map = mapFor(g, path.join(SERIES, g, 'film', main.name));
    if (map) { parts = map.parts.map((x) => ({ scene: x.scene, start: r2(x.start), dur: x.dur })); t = parts.reduce((a, x) => a + x.dur, 0); }
    else for (const p of order) {
      const id = `${g}/${p.id}`;
      const v = await videoInfo(p.video);
      const s = scenes.find((x) => x.id === id);
      const dur = v?.duration || s?.duration || 0;
      parts.push({ scene: id, start: r2(t), dur });
      t += dur;
    }
    // есть монтаж: склейка частей остаётся аниматорам для проверки отдельным роликом, на одобрение идёт монтаж
    out.push(onApproval
      ? { id: `${g}-join`, film: g, n: null, title: `${otherTitle(g)}: сборка анимации (принята)`, videos, video: main, duration: main.duration || r2(t), parts, updated: videos[0].mtime, join: true }
      : { id: g, film: g, n: null, title: `${otherTitle(g)}: анимация (сборка частей)`, videos, video: main, duration: main.duration || r2(t), parts, updated: videos[0].mtime, ...(map ? { exactMap: true } : {}) });
  }
  return out;
}

/** фильм эпизода одним планом: черновик render/film-draft.mp4 (id episodeN-film) и чистовой render/film-4k.mp4
 *  (episodeN-film4k), каждый с частями по сценам того плана, по которому он нарисован (film-draft.shown.json,
 *  film-final.json): заметка по месту в ролике ложится на сцену episodeN/sNN и время в ней */
async function filmEpisodes() {
  const out = [];
  let dirs; try { dirs = fs.readdirSync(SERIES).filter((d) => /^episode\d+$/i.test(d)); } catch { return out; }
  for (const ep of dirs) {
    const render = path.join(SERIES, ep, 'render');
    const n = Number(/\d+/.exec(ep)[0]);
    for (const [id, file, planName, title] of [[`${ep}-film`, 'film-draft.mp4', 'film-draft.shown.json', 'черновик фильма'], [`${ep}-film4k`, 'film-4k.mp4', 'film-final.json', 'финальный фильм']]) {
      const video = await videoInfo(path.join(render, file));
      const plan = video ? readJson(path.join(render, planName), null) : null;
      if (!video || !plan?._scenes) continue;
      const parts = plan._scenes.map((x) => ({ scene: `${ep}/${x.id}`, start: r2(x.t0), dur: r2(x.t1 - x.t0), title: x.title || x.id }));
      out.push({ id, n, title: `Эпизод ${n}: ${title}`, videos: [video], video, duration: video.duration || r2(parts.at(-1).start + parts.at(-1).dur), parts, updated: video.mtime });
    }
    // Монтаж фильма с планом: series/<эпизод>/edit/<эпизод>-montage.mp4 с картой. 28.11.2026: монтаж эпизода 1 был готов,
    // review.mjs говорил «монтаж ждёт решения», а «Ждёт тебя» показывало «Монтаж ещё собирается»: монтаж искался только
    // у фильмов из частей (otherFilms). Правило то же: на одобрение идёт монтаж, собранный после принятого финала анимации.
    const montage = await montageOf(ep);
    if (montage) {
      let fin = { accepted: false }; try { fin = animationFinal(ep); } catch { /* решений ещё нет */ }
      const onApproval = fin.accepted && Date.parse(montage.video.mtime) >= Date.parse(fin.at);
      out.push({ id: `${ep}-montage`, film: ep, n, title: `Эпизод ${n}: ${onApproval ? 'монтаж' : 'СТАРЫЙ монтаж, не смотреть (собран до принятия анимации)'}`, videos: [montage.video], video: montage.video,
        duration: montage.video.duration || montage.seconds, parts: montage.parts, updated: montage.video.mtime, montage: true, ...(onApproval ? {} : { early: true }) });
    }
  }
  return out;
}

/** куски фильма эпизода, пока он рисуется (владелец: «все ролики, которые начаты, видны в студии», 2026-11-25):
 *  series/episodeN/render/pieces-draft (черновик), pieces (4K), preview. Кусок, который рисуется сейчас (свежий piece-NN.log
 *  без ролика или новее ролика), тоже в списке: rendering: true, ролика может ещё не быть (video: null). */
const PIECE_DIRS = [['pieces-draft', 'draft', 'черновик'], ['pieces', '4k', 'финал'], ['preview', 'preview', 'превью']];
const RENDERING_MS = 15 * 60 * 1000;   // лог куска менялся за 15 минут: кусок рисуется
async function filmPieces() {
  const out = [];
  let dirs; try { dirs = fs.readdirSync(SERIES).filter((d) => /^episode\d+$/i.test(d)); } catch { return out; }
  const now = Date.now();
  for (const ep of dirs) {
    const n = Number(/\d+/.exec(ep)[0]);
    for (const [sub, key, label] of PIECE_DIRS) {
      const dir = path.join(SERIES, ep, 'render', sub);
      let names; try { names = fs.readdirSync(dir); } catch { continue; }
      const stems = new Set(names.filter((f) => EXT.video.has(path.extname(f).toLowerCase()) || /^piece-\d+\.log$/i.test(f)).map((f) => f.replace(/\.[^.]+$/, '')));
      for (const stem of [...stems].sort(natural)) {
        const vname = names.find((f) => f.replace(/\.[^.]+$/, '') === stem && EXT.video.has(path.extname(f).toLowerCase()));
        const video = vname ? await videoInfo(path.join(dir, vname)) : null;
        const log = statSafe(path.join(dir, `${stem}.log`));
        const rendering = !!log && now - log.mtimeMs < RENDERING_MS && (!video || log.mtimeMs > Date.parse(video.mtime) + 1000);
        if (!video && !rendering) continue;   // старый лог без ролика: кусок бросили
        const pn = /^piece-(\d+)$/i.exec(stem);
        const title = `Эпизод ${n}: ${label}, ${pn ? `кусок ${Number(pn[1])}` : stem.replace(new RegExp(`^${ep}-(preview-)?`, "i"), "")}${rendering ? ' (рисуется)' : ''}`;
        // ход рисования: последняя строка «N/M кадров» в логе куска
        let progress = null;
        if (rendering) { try { const t = fs.readFileSync(path.join(dir, `${stem}.log`), 'utf8').slice(-4000); const m = [...t.matchAll(/(\d+)\/(\d+) кадров/g)].at(-1); if (m && +m[2]) progress = Math.min(1, +m[1] / +m[2]); } catch { /* лог занят */ } }
        out.push({ id: `${ep}-${key}-${stem}`, n, title, episode: ep, group: `Эпизод ${n}`, piece: { episode: ep, kind: key, name: stem }, critic: criticOf(`${ep}/film`, video), rendering,
          ...(rendering && !video ? { pending: true, progress, label: title } : rendering ? { progress, label: title } : {}), videos: video ? [video] : [], video,
          duration: video?.duration ?? null, parts: [], updated: video?.mtime || (log ? new Date(log.mtimeMs).toISOString() : null) });
      }
    }
  }
  return out;
}

async function episodes(scenes) {
  let names; try { names = fs.readdirSync(SCENES).filter((f) => /^episode.*\.(mp4|webm|mov)$/i.test(f)); } catch { names = []; }
  const groups = new Map();
  for (const name of names) {
    const m = /^episode(\d+)/i.exec(name);
    const key = m ? Number(m[1]) : 0;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(name);
  }
  const out = [];
  for (const [n, list] of [...groups].sort((a, b) => a[0] - b[0])) {
    const videos = (await Promise.all(list.map((f) => videoInfo(path.join(SCENES, f))))).filter(Boolean).sort((a, b) => b.mtime.localeCompare(a.mtime));
    const main = videos.find((v) => !/small|preview|proxy/i.test(v.name)) || videos[0];
    const rm = /scenes?(\d+)-(\d+)/i.exec(main?.name || '');
    let ids = scenes.map((s) => s.id);
    if (rm) ids = scenes.filter((s) => s.n >= Number(rm[1]) && s.n <= Number(rm[2])).map((s) => s.id);
    let t = 0;
    const parts = ids.map((id) => { const s = scenes.find((x) => x.id === id); const dur = s.video?.duration || s.duration; const p = { scene: id, start: r2(t), dur }; t += dur; return p; });
    out.push({ id: `episode${n}`, n, title: `Эпизод ${n}`, videos, video: main || null, duration: main?.duration || r2(t), parts, updated: videos[0]?.mtime || null });
  }
  return out;
}

function voice(scenes) {
  const linesFile = path.join(SERIES, 'voice', 'lines.json');
  const raw = readJson(linesFile, []) || [];
  const arr = Array.isArray(raw) ? raw : raw.lines || [];
  let takeNames = [];
  try { takeNames = fs.readdirSync(TAKES); } catch { /* папки дублей ещё нет */ }
  const takeFiles = takeNames.filter((f) => EXT.audio.has(path.extname(f).toLowerCase()));
  // дубль реплики: <id>.wav, а также <id>-2.wav, <id>_take3.wav и т.п.
  const isTakeOf = (f, id) => {
    const base = f.replace(/\.[^.]+$/, '');
    return base === id || (base.startsWith(id) && /^[-_.](?:take|v|alt)?\d+[a-z]?$/i.test(base.slice(id.length)));
  };
  const lines = arr.map((l) => {
    const names = takeFiles.filter((f) => isTakeOf(f, l.id));
    const infos = names.map((f) => fileInfo(path.join(TAKES, f))).filter(Boolean).sort((a, b) => b.mtime.localeCompare(a.mtime));
    const exact = infos.find((x) => x.name.toLowerCase() === `${l.id}.wav`.toLowerCase());
    const take = exact || infos[0] || null;
    return { ...l, take, alts: infos.filter((x) => x !== take) };
  });
  const samplesDir = path.join(SERIES, 'voice', 'samples');
  let samples = [];
  try { samples = fs.readdirSync(samplesDir).filter((f) => EXT.audio.has(path.extname(f).toLowerCase())).sort(natural).map((f) => ({ voice: f.replace(/^voice-/, '').replace(/\.[^.]+$/, ''), ...fileInfo(path.join(samplesDir, f)) })); } catch { /* нет образцов */ }
  const refDir = path.join(VOICE_WORK, 'ref');
  let refs = [];
  try { refs = fs.readdirSync(refDir).filter((f) => EXT.audio.has(path.extname(f).toLowerCase())).sort(natural).map((f) => ({ voice: f.replace(/\.[^.]+$/, ''), ...fileInfo(path.join(refDir, f)) })); } catch { /* нет своих голосов */ }
  const colors = {};
  for (const s of scenes) Object.assign(colors, Object.fromEntries(Object.entries(s.speakers).filter(([, c]) => c)));
  return {
    linesFile: fileInfo(linesFile), lines, takesDir: TAKES, takesDirExists: !!statSafe(TAKES), takeCount: lines.filter((l) => l.take).length,
    extraTakes: takeFiles.filter((f) => !lines.some((l) => l.take?.name === f || l.alts.some((a) => a.name === f))).map((f) => fileInfo(path.join(TAKES, f))).filter(Boolean),
    samples, refs, refDir, colors,
  };
}

export async function buildState() {
  const ids = [...listSceneDirs(), ...listOtherSceneIds()];
  const scenes = await Promise.all(ids.map(sceneInfo));
  return {
    series: SERIES,
    scenes,
    // другие видео первыми: интерфейс берёт последний эпизод (episodes.at(-1)) как «эпизод» серии
    episodes: [...await filmPieces(), ...await otherFilms(scenes),...await episodes(scenes.filter((s) => !s.id.includes('/'))), ...await filmEpisodes()],
    voice: voice(scenes),
    checks: (() => { try { return fs.readdirSync(path.join(SERIES, 'checks')).map((f) => fileInfo(path.join(SERIES, 'checks', f))).filter(Boolean).sort((a, b) => b.mtime.localeCompare(a.mtime)).slice(0, 24); } catch { return []; } })(),
    reviews: (() => { try { return fs.readdirSync(SERIES).filter((f) => /^notes-review-.*\.md$/i.test(f)).map((f) => fileInfo(path.join(SERIES, f))); } catch { return []; } })(),
  };
}

/** время в эпизоде -> сцена и время в ней */
export function episodeToScene(ep, t) {
  if (!ep) return null;
  for (const p of ep.parts) if (t >= p.start - 1e-6 && t < p.start + p.dur + 1e-6) return { scene: p.scene, time: r2(t - p.start + (p.at || 0)) };   // at: клип монтажа начинается не с начала части
  return null;
}

/** план сцены по времени */
export function shotAt(scene, t) {
  if (!scene || t == null) return null;
  for (const s of scene.shots) if (t >= s.start - 1e-6 && t < s.start + s.dur) return s.n;
  return scene.shots.length ? scene.shots.at(-1).n : null;
}

export { fileUrl };
