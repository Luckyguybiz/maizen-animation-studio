// Производство эпизода по файлам на диске: сценарий, голоса, планы и проверки, черновые рендеры, чистовой 4K, мастер,
// публикация. Папка эпизода: series/episode1 (script.json или script/*.txt, scenes/sNN/plan.json и sNN*.mp4, voice/,
// master/, publish/). Любой папки может не быть: шаг тогда просто «не начат».
import fs from 'node:fs';
import path from 'node:path';
import { execFile } from 'node:child_process';
import { SERIES, DATA, TAKES, EXT, readJson, fileInfo, statSafe } from './common.mjs';
import { parseCheck } from './state.mjs';
import { filmReview, byRu, FILM_ID, montageReview } from './review.mjs';
import { finalState, finalWords } from './finalrun.mjs';

export const TARGET_SECONDS = 22 * 60;
const natural = (a, b) => a.localeCompare(b, 'ru', { numeric: true, sensitivity: 'base' });
const readText = (f) => { try { return fs.readFileSync(f, 'utf8'); } catch { return null; } };
const r2 = (x) => Math.round(x * 100) / 100;
const list = (dir) => { try { return fs.readdirSync(dir, { withFileTypes: true }); } catch { return []; } };

// Папки фильмов: эпизоды (episode1) и фильмы из частей (ep2-beach). Раньше брались только episodeN, и у пляжа не было
// ни вкладки «Эпизод», ни списка выпуска: проверки выпуска для него не считались вовсе (27.11.2026).
export function episodeDirs() {
  return list(SERIES).filter((d) => d.isDirectory() && FILM_ID.test(d.name)).map((d) => d.name).sort(natural);
}

// ---------------------------------------------------------------- ffprobe: длительность и размер кадра
const probeCache = new Map();
export function probeVideo(file) {
  const st = statSafe(file);
  if (!st) return Promise.resolve(null);
  const key = `${file}|${st.mtimeMs}|${st.size}`;
  if (probeCache.has(key)) return probeCache.get(key);
  const p = new Promise((resolve) => {
    execFile('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,codec_name,r_frame_rate:format=duration,bit_rate', '-of', 'json', file], { timeout: 10000, windowsHide: true }, (err, out) => {
      if (err) return resolve(null);
      try {
        const j = JSON.parse(out);
        const s = j.streams?.[0] || {};
        const [a, b] = String(s.r_frame_rate || '').split('/').map(Number);
        resolve({ width: s.width || null, height: s.height || null, codec: s.codec_name || null, fps: a && b ? r2(a / b) : null, duration: j.format?.duration ? r2(Number(j.format.duration)) : null, bitrate: Number(j.format?.bit_rate) || null });
      } catch { resolve(null); }
    });
  });
  probeCache.set(key, p);
  if (probeCache.size > 600) probeCache.delete(probeCache.keys().next().value);
  return p;
}

// ---------------------------------------------------------------- размер картинки по заголовку (PNG, JPEG, WebP)
export function imageSize(file) {
  let fd;
  try {
    fd = fs.openSync(file, 'r');
    const buf = Buffer.alloc(65536);
    const n = fs.readSync(fd, buf, 0, buf.length, 0);
    const b = buf.subarray(0, n);
    if (b.length > 24 && b.readUInt32BE(0) === 0x89504e47) return { type: 'png', width: b.readUInt32BE(16), height: b.readUInt32BE(20) };
    if (b.length > 4 && b[0] === 0xff && b[1] === 0xd8) {
      let i = 2;
      while (i + 9 < b.length) {
        if (b[i] !== 0xff) { i++; continue; }
        const m = b[i + 1];
        if (m >= 0xc0 && m <= 0xcf && m !== 0xc4 && m !== 0xc8 && m !== 0xcc) return { type: 'jpeg', width: b.readUInt16BE(i + 7), height: b.readUInt16BE(i + 5) };
        i += 2 + b.readUInt16BE(i + 2);
      }
      return { type: 'jpeg', width: null, height: null };
    }
    if (b.length > 30 && b.toString('ascii', 0, 4) === 'RIFF' && b.toString('ascii', 8, 12) === 'WEBP') {
      const kind = b.toString('ascii', 12, 16);
      if (kind === 'VP8X') return { type: 'webp', width: 1 + b.readUIntLE(24, 3), height: 1 + b.readUIntLE(27, 3) };
      if (kind === 'VP8 ') return { type: 'webp', width: b.readUInt16LE(26) & 0x3fff, height: b.readUInt16LE(28) & 0x3fff };
      return { type: 'webp', width: null, height: null };
    }
    if (b.length > 10 && b.toString('ascii', 0, 3) === 'GIF') return { type: 'gif', width: b.readUInt16LE(6), height: b.readUInt16LE(8) };
    return { type: null, width: null, height: null };
  } catch { return null; } finally { if (fd != null) try { fs.closeSync(fd); } catch { /* */ } }
}

// ---------------------------------------------------------------- сценарий
/** script.json (scenes[] с lines[]) или script/*.txt (заголовки "=== sNN | название" и реплики "КТО: текст") */
export function readScript(epDir) {
  const jf = path.join(epDir, 'script.json');
  const j = readJson(jf, null);
  if (j) {
    const scenes = Array.isArray(j.scenes) ? j.scenes : Array.isArray(j.acts) ? j.acts.flatMap((a) => a.scenes || [a]) : Array.isArray(j) ? j : [];
    const out = scenes.map((s, i) => {
      const lines = Array.isArray(s.lines) ? s.lines : Array.isArray(s.beats) ? s.beats.flatMap((b) => b.lines || (b.text && b.who ? [b] : [])) : [];
      return { id: String(s.id ?? s.scene ?? `s${String(i + 1).padStart(2, '0')}`), title: s.title || s.name || '', lines: lines.length, seconds: Number(s.seconds ?? s.dur) || null };
    });
    return { file: fileInfo(jf), kind: 'json', title: j.title || '', scenes: out, lines: out.reduce((a, s) => a + s.lines, 0), files: [fileInfo(jf)] };
  }
  const sdir = path.join(epDir, 'script');
  const txts = list(sdir).filter((d) => d.isFile() && /\.(txt|md)$/i.test(d.name)).map((d) => path.join(sdir, d.name)).sort(natural);
  if (!txts.length) return null;
  const scenes = [];
  for (const f of txts) {
    const text = readText(f) || '';
    let cur = null;
    for (const raw of text.split(/\r?\n/)) {
      const m = /^===\s*(\S+)\s*\|\s*([^|]*)/.exec(raw);
      if (m) { cur = { id: m[1], title: m[2].trim(), lines: 0, seconds: null }; scenes.push(cur); continue; }
      if (cur && /^\s*beat\b/.test(raw)) cur.lines += (raw.match(/\|\s*[A-Za-z][\w]*\s*:\s/g) || []).length;
    }
  }
  return { file: fileInfo(txts[0]), kind: 'txt', title: '', scenes, lines: scenes.reduce((a, s) => a + s.lines, 0), files: txts.map(fileInfo).filter(Boolean) };
}

// ---------------------------------------------------------------- голоса
function walkFiles(dir, depth = 3, out = []) {
  for (const d of list(dir)) {
    const f = path.join(dir, d.name);
    if (d.isDirectory()) { if (depth > 0) walkFiles(f, depth - 1, out); } else out.push(f);
  }
  return out;
}
function voiceStatus(epDir, plans) {
  const wantedFile = path.join(epDir, 'voice', 'wanted.json');
  const raw = readJson(wantedFile, null);
  const wanted = Array.isArray(raw) ? raw : Array.isArray(raw?.lines) ? raw.lines : [];
  const audio = walkFiles(path.join(epDir, 'voice')).filter((f) => EXT.audio.has(path.extname(f).toLowerCase()));
  let takeNames = [];
  // the takes of every episode: E:\ai-voice\work\takes and E:\ai-voice\work\ep<N>\takes (voice-ep1.py)
  const epTakes = path.join(path.dirname(TAKES), epDir.match(/episode(\d+)$/) ? `ep${epDir.match(/episode(\d+)$/)[1]}` : '-', 'takes');
  for (const d of [TAKES, epTakes]) { try { takeNames.push(...fs.readdirSync(d).filter((f) => EXT.audio.has(path.extname(f).toLowerCase()))); } catch { /* */ } }
  const bases = new Set([...audio.map((f) => path.basename(f).replace(/\.[^.]+$/, '').toLowerCase()), ...takeNames.map((f) => f.replace(/\.[^.]+$/, '').toLowerCase())]);
  const hasTake = (w) => [w.key, w.id, w.take && path.basename(String(w.take)).replace(/\.[^.]+$/, '')].filter(Boolean).some((k) => bases.has(String(k).toLowerCase()));
  // реплики планов, у которых голос уже стоит (поле voice с существующим файлом)
  let planLines = 0, planVoiced = 0;
  for (const p of plans) for (const l of p.raw?.lines || []) { planLines++; if (l.voice && statSafe(l.voice)) planVoiced++; }
  const byScene = {};
  for (const w of wanted) { const s = w.scene || '?'; byScene[s] ||= { wanted: 0, have: 0 }; byScene[s].wanted++; if (hasTake(w)) byScene[s].have++; }
  const have = wanted.filter(hasTake).length;
  return { wantedFile: fileInfo(wantedFile), wanted: wanted.length, have, audioFiles: audio.length, planLines, planVoiced, byScene, voices: [...new Set(wanted.map((w) => w.voice).filter(Boolean))] };
}

// ---------------------------------------------------------------- сцены эпизода
async function sceneRow(epName, epDir, id, report) {
  const dir = path.join(epDir, 'scenes', id);
  const planFile = path.join(dir, 'plan.json');
  const raw = readJson(planFile, null);
  const pst = statSafe(planFile);
  let duration = 0;
  for (const s of raw?.shots || []) duration += Number(s.dur) || 0;
  const vids = [];
  for (const d of list(dir)) if (d.isFile() && EXT.video.has(path.extname(d.name).toLowerCase())) vids.push(path.join(dir, d.name));
  // the renders of assemble.py: render/<id>.mp4 (a scene of the film with its voices and music)
  const rendered = path.join(epDir, 'render', `${id}.mp4`);
  if (statSafe(rendered)) vids.push(rendered);
  const videos = [];
  for (const f of vids) {
    const fi = fileInfo(f);
    const pr = await probeVideo(f);
    videos.push({ ...fi, ...(pr || {}), fresh: pst ? Date.parse(fi.mtime) >= pst.mtimeMs - 2000 : true, uhd: (pr?.height || 0) >= 2160 });
  }
  videos.sort((a, b) => b.mtime.localeCompare(a.mtime));
  const check = parseCheck(readText(path.join(dir, 'check.log')));
  const rep = Array.isArray(report) ? report.find((r) => r.id === id) : null;
  const gaps = check.found ? check.gaps + check.misses : rep ? (rep.gaps || []).length : null;
  return {
    id, ep: epName, rel: `${epName}/scenes/${id}`, noteScene: `${epName}/${id}`, title: raw?.title || '', plan: pst ? { mtime: new Date(pst.mtimeMs).toISOString(), url: fileInfo(planFile)?.url } : null,
    planError: pst && !raw ? 'plan.json не читается (пишется?)' : null,
    shots: raw?.shots?.length || 0, lines: raw?.lines?.length || 0, duration: r2(duration),
    check: check.found ? { source: 'check.log', ok: check.ok, gaps: check.gaps, misses: check.misses, summary: check.summary, lines: [...check.gapLines, ...check.missLines].slice(0, 12) }
      : rep ? { source: 'fix/report.json', ok: (rep.gaps || []).length === 0, gaps: (rep.gaps || []).length, misses: 0, lines: (rep.gaps || []).map((g) => g.text || g.kind).slice(0, 12) } : null,
    gaps,
    draft: videos.find((v) => !v.uhd) || null,
    final: videos.find((v) => v.uhd) || null,
    videos: videos.slice(0, 6),
    raw,
  };
}

/** события, которые относятся к эпизоду: сцена sNN или episodeN/... */
const epEvent = (epName) => (e) => e.scene && (e.scene === epName || /^s\d+$/i.test(e.scene) || e.scene.startsWith(`${epName}/`) || e.scene.startsWith(`${epName}-`));

export async function productionState(epName = 'episode1', { events = [], running = [] } = {}) {
  const epDir = path.join(SERIES, epName);
  const exists = !!statSafe(epDir);
  const script = exists ? readScript(epDir) : null;
  const report = exists ? readJson(path.join(epDir, 'fix', 'report.json'), null) : null;
  const ids = list(path.join(epDir, 'scenes')).filter((d) => d.isDirectory()).map((d) => d.name).sort(natural);
  const scenes = [];
  for (const id of ids) scenes.push(await sceneRow(epName, epDir, id, report));
  const withPlan = scenes.filter((s) => s.plan);
  const voice = exists ? voiceStatus(epDir, withPlan) : { wanted: 0, have: 0, audioFiles: 0, planLines: 0, planVoiced: 0, byScene: {}, voices: [] };
  for (const s of scenes) { const v = voice.byScene[s.id]; s.voice = v || null; }
  const scriptScenes = script?.scenes?.length || 0;
  const sceneTotal = Math.max(scriptScenes, scenes.length);
  const planSeconds = r2(withPlan.reduce((a, s) => a + s.duration, 0));
  const checked = withPlan.filter((s) => s.check);
  const checkOk = checked.filter((s) => s.check.ok);
  const drafts = withPlan.filter((s) => s.draft);
  const freshDrafts = drafts.filter((s) => s.draft.fresh);
  const finals = withPlan.filter((s) => s.final);
  const freshFinals = finals.filter((s) => s.final.fresh);

  // мастер
  const masterDir = path.join(epDir, 'master');
  const masterFiles = list(masterDir).filter((d) => d.isFile() && EXT.video.has(path.extname(d.name).toLowerCase())).map((d) => path.join(masterDir, d.name));
  const masters = [];
  for (const f of masterFiles) masters.push({ ...fileInfo(f), ...((await probeVideo(f)) || {}) });
  masters.sort((a, b) => b.mtime.localeCompare(a.mtime));
  const master = masters[0] || null;
  // the plan of the whole film and the last check of it (film.py, film-check.py)
  let film = null;
  const filmFile = path.join(epDir, 'render', 'film.json'), fst = statSafe(filmFile);
  if (fst) {
    const fj = readJson(filmFile, null);
    const rep = readJson(path.join(epDir, 'render', 'film-report.json'), null);
    if (fj) film = { mtimeMs: fst.mtimeMs, width: fj.width, height: fj.height, shots: fj.shots.length, seconds: fj.shots.reduce((t, x) => t + (Number(x.dur) || 0), 0), scenes: (fj._scenes || []).length,
      gaps: Array.isArray(rep) ? rep.filter((x) => x.mode === 'gap').length : null, misses: Array.isArray(rep) ? rep.filter((x) => x.mode === 'norm').length : null };
  }

  const pub = exists ? publishState(epName) : null;
  const rv = film ? filmReview(epName) : null;
  // финальный рендер, который сервер запускает сам после одобрения (lib/finalrun.mjs)
  const fin = rv?.approved ? finalState(epName, { print: rv.print }) : null;
  const evs = events.filter(epEvent(epName));
  const lastOf = (stages) => evs.filter((e) => stages.includes(String(e.stage === 'gpu' && e.kind ? e.kind : e.stage).toLowerCase())).sort((a, b) => b.id - a.id)[0] || null;
  const stageOf = (r) => String(r.stage === 'gpu' && r.kind ? r.kind : r.stage).toLowerCase();   // ожидание видеокарты относится к своему этапу
  const runOf = (stages) => running.filter((r) => !r.ended && !r.stale && epEvent(epName)(r) && stages.includes(stageOf(r)));

  const step = (key, title, o) => {
    const stages = o.stages || [];
    const runs = runOf(stages);
    const last = lastOf(stages);
    let status = o.status;
    if (runs.length && status !== 'done') status = 'active';
    return { key, title, status, progress: o.progress != null ? Math.max(0, Math.min(1, o.progress)) : null, summary: o.summary, details: o.details || [], warn: o.warn || null, running: runs.map((r) => ({ stage: r.stage, scene: r.scene, progress: r.progress, message: r.message, session: r.session, updated: r.updated })), review: o.review || null, last: last ? { time: last.time, stage: last.stage, scene: last.scene, status: last.status, message: last.message, session: last.session } : null };
  };
  const frac = (a, b) => (b ? a / b : 0);
  const steps = [
    step('script', 'Сценарий', {
      stages: ['script', 'story', 'write'],
      status: script && scriptScenes ? 'done' : script ? 'active' : 'todo',
      progress: script ? 1 : 0,
      summary: script ? `${scriptScenes} ${plural(scriptScenes, 'сцена', 'сцены', 'сцен')}, ${script.lines} ${plural(script.lines, 'реплика', 'реплики', 'реплик')}${script.kind === 'txt' ? ' (черновик script/*.txt, script.json ещё нет)' : ''}` : 'script.json ещё нет',
      details: script ? script.files.map((f) => f.name) : [],
    }),
    step('voices', 'Голоса', {
      stages: ['voice', 'voices', 'tts', 'audio', 'lipsync'],
      // wanted.json holds only the lines still without a take (stagekit.mjs), so the lines of the plans with a voice count
      status: voice.planLines && voice.planVoiced >= voice.planLines && voice.have >= voice.wanted ? 'done' : voice.planVoiced || voice.have || voice.audioFiles ? 'active' : 'todo',
      progress: voice.planLines ? frac(voice.planVoiced, voice.planLines) : voice.wanted ? frac(voice.have, voice.wanted) : null,
      summary: voice.planLines ? `с голосом ${voice.planVoiced} из ${voice.planLines} реплик планов${voice.wanted > voice.have ? `, ждут озвучки ${voice.wanted - voice.have}` : ''}` : voice.wanted ? `дублей ${voice.have} из ${voice.wanted}${voice.voices.length ? ', голоса: ' + voice.voices.join(', ') : ''}` : voice.audioFiles ? `файлов звука: ${voice.audioFiles}` : 'список реплик для озвучки (voice/wanted.json) ещё нет',
      details: voice.planLines ? [`в планах реплик ${voice.planLines}, с голосом ${voice.planVoiced}`] : [],
    }),
    step('plans', 'Планы и проверки', {
      stages: ['plan', 'generate', 'check', 'fix'],
      status: !withPlan.length ? 'todo' : withPlan.length >= sceneTotal && checked.length === withPlan.length && checkOk.length === withPlan.length ? 'done' : checked.length && checkOk.length < checked.length ? 'warn' : 'active',
      progress: sceneTotal ? frac(withPlan.length, sceneTotal) : null,
      summary: `${withPlan.length} из ${sceneTotal || '?'} планов, проверка чистая у ${checkOk.length} из ${checked.length}${checked.length < withPlan.length ? ` (не проверено ${withPlan.length - checked.length})` : ''}`,
      details: [`длительность по планам ${fmtMin(planSeconds)} из ${fmtMin(TARGET_SECONDS)} (цель 22 мин)`],
      warn: checked.length && checkOk.length < checked.length ? `с пропусками: ${checked.filter((s) => !s.check.ok).map((s) => s.id).join(', ')}` : null,
    }),
    // the film drawn as one plan (series/tools/film.py: render/film.json): a draft in 1280x720 first, the owner's
    // approval of it in the studio, only then the 4K (lib/review.mjs; render-film.py --quality final refuses without it)
    ...(film ? [
      step('drafts', 'Черновик фильма', {
        stages: ['render', 'draft', 'stills', 'sheet', 'film'],
        status: rv?.draftFresh ? 'done' : 'active',
        progress: rv?.draftFresh ? 1 : null,
        summary: `render/film.json: ${film.shots} планов, ${fmtMin(film.seconds)}, ${film.scenes} сцен${film.misses !== null ? `; проверка: пропусков ${film.gaps}, промахов стандарта ${film.misses}` : ''}`,
        details: [rv?.draftFresh ? `черновик 1280x720 по текущему плану: ${rv.draft.name}` : rv?.draft ? `черновик ${rv.draft.name} нарисован по старому плану: нужен новый (изменённые планы перерисуются, остальные из кэша)` : 'черновика ещё нет: python series/tools/render-film.py --quality draft',
          ...(rv?.pieces?.length && !rv.draftFresh ? [`готово кусков черновика: ${rv.pieces.length}`] : [])],
      }),
      step('review', 'Одобрение (владелец или менеджер)', {
        stages: ['review'],
        status: rv?.approved ? 'done' : rv?.state === 'changes' ? 'warn' : rv?.draftFresh ? 'active' : 'todo',
        progress: rv?.approved ? 1 : null,
        summary: rv?.approved ? `черновик одобрен ${byRu(rv.record.by, true)} ${new Date(rv.record.time).toLocaleString('ru-RU')}${rv.record.by === 'owner-chat' ? ` («${rv.record.quote}»)` : ''}` : rv?.state === 'changes' ? `${byRu(rv.record?.by)} просит правки: заметки на вкладке «Заметки», потом новый черновик` : rv?.draftFresh ? 'черновик готов: владелец или менеджер смотрит его и запускает финальный рендер или пишет заметки по месту в ролике' : 'ждёт черновика',
        warn: rv?.staleApproval ? 'план изменён после одобрения: нужен новый черновик и новое одобрение' : null,
        review: rv,
      }),
    ] : [step('drafts', 'Черновые рендеры', {
      stages: ['render', 'draft', 'stills', 'sheet'],
      status: withPlan.length && freshDrafts.length >= withPlan.length ? 'done' : drafts.length ? 'active' : 'todo',
      progress: withPlan.length ? frac(freshDrafts.length, withPlan.length) : null,
      summary: `${freshDrafts.length} из ${withPlan.length} сцен с видео по последнему плану${drafts.length > freshDrafts.length ? `, устарело ${drafts.length - freshDrafts.length}` : ''}`,
    })]),
    film ? step('final', 'Чистовой 4K', {
      stages: ['final', 'render4k', 'uhd'],
      // пока идёт финальный рендер, запущенный студией, шаг «в работе», даже если прошлый файл 4K ещё лежит
      status: fin?.state === 'running' ? 'active' : rv?.final && rv.approved && Date.parse(rv.final.mtime) >= film.mtimeMs - 2000 ? 'done' : rv?.approved ? 'active' : 'todo',
      progress: fin?.state === 'running' ? (fin.pieces ? (fin.phase === 'join' ? fin.pieces : (fin.piece || 1) - 1) / (fin.pieces + 1) : null)
        : rv?.final && rv.approved && Date.parse(rv.final.mtime) >= film.mtimeMs - 2000 ? 1 : null,
      summary: rv?.approved
        ? (fin?.state === 'running' ? `${finalWords(fin)} (${film.width}x${film.height}, запущен студией после одобрения)`
          : rv.final && Date.parse(rv.final.mtime) >= film.mtimeMs - 2000 ? `render/${rv.final.name}: ${film.width}x${film.height}`
            : fin?.state === 'error' ? `${finalWords(fin)} (запущен студией после одобрения)`
              : `можно рисовать ${film.width}x${film.height}: python series/tools/render-film.py --quality final`)
        : 'начнётся сам после одобрения черновика владельцем или менеджером',
      warn: fin?.state === 'error' ? 'финальный рендер остановился с ошибкой: журнал render/render-final.log' : null,
    }) : step('final', 'Чистовой 4K', {
      stages: ['final', 'render4k', 'uhd'],
      // the scenes drawn in 1080p and the film brought to 4K by the master (assemble.py master) count as 4K too
      status: (withPlan.length && freshFinals.length >= withPlan.length) || (master && (master.height || 0) >= 2160) ? 'done' : finals.length ? 'active' : 'todo',
      progress: master && (master.height || 0) >= 2160 ? 1 : withPlan.length ? frac(freshFinals.length, withPlan.length) : null,
      summary: finals.length ? `${freshFinals.length} из ${withPlan.length} сцен в 3840x2160` : master && (master.height || 0) >= 2160 ? `4K: ${master.name}, ${master.width}x${master.height}` : 'чистовых 4K ещё нет',
    }),
    step('master', 'Мастер', {
      stages: ['join', 'episode', 'master', 'mix'],
      status: film && rv && !rv.approved ? 'todo' : master ? ((master.height || 0) >= 2160 ? 'done' : 'warn') : 'todo',
      progress: master ? 1 : 0,
      summary: master ? `${master.name}: ${master.width || '?'}x${master.height || '?'}, ${fmtMin(master.duration)}, ${(master.size / 1024 ** 3).toFixed(2)} ГБ` : 'master/ ещё нет',
      warn: master && (master.height || 0) < 2160 ? 'мастер не в 4K' : null,
    }),
    step('publish', 'Публикация', {
      stages: ['publish', 'thumbs', 'thumbnail', 'upload'],
      status: pub && pub.ready ? 'done' : pub && pub.present ? 'active' : 'todo',
      progress: pub ? frac(pub.present, pub.total) : 0,
      summary: pub ? `готово ${pub.present} из ${pub.total}: обложки, названия, описание, теги, главы` : 'publish/ ещё нет',
      warn: pub?.problems?.length ? pub.problems.slice(0, 3).join('; ') : null,
    }),
  ];
  // первый не сделанный шаг: «текущий», если по нему ничего не идёт
  const cur = steps.find((s) => s.status !== 'done');
  if (cur) cur.current = true;
  return {
    episode: epName, exists, dir: epDir, episodes: episodeDirs(), target: TARGET_SECONDS, planSeconds,
    script: script ? { kind: script.kind, title: script.title, scenes: script.scenes, lines: script.lines, files: script.files } : null,
    scenes: scenes.map(({ raw, ...s }) => s), sceneTotal, voice, master, masters, steps,
  };
}

function fmtMin(sec) {
  if (sec == null || !Number.isFinite(sec)) return '?';
  const m = Math.floor(sec / 60), s = Math.round(sec % 60);
  return `${m} мин ${String(s).padStart(2, '0')} с`;
}
function plural(n, one, few, many) { const a = Math.abs(n) % 100, b = a % 10; if (a > 10 && a < 20) return many; if (b > 1 && b < 5) return few; return b === 1 ? one : many; }

// ---------------------------------------------------------------- публикация
const THUMB_NAMES = ['a', 'b', 'c'];
function findThumb(dir, k) {
  for (const ext of ['png', 'jpg', 'jpeg', 'webp']) { const f = path.join(dir, `thumb-${k}.${ext}`); if (statSafe(f)) return f; }
  return null;
}
/** titles.json: ["...", "...", "..."], {a, b, c}, [{id|key, title}], {titles: [...]} или {pairs: [{id, title, thumbnail}]}.
 *  Возвращает { a: { title, thumb, extra }, b: ..., c: ... }: thumb это имя файла обложки, если пара его называет. */
function readTitles(file) {
  const j = readJson(file, null);
  if (j == null) return null;
  const arr = Array.isArray(j) ? j : Array.isArray(j.pairs) ? j.pairs : Array.isArray(j.titles) ? j.titles : Array.isArray(j.variants) ? j.variants : null;
  const out = { a: null, b: null, c: null };
  const one = (x) => {
    if (typeof x === 'string') return { title: x, thumb: null, extra: null };
    if (!x || typeof x !== 'object') return null;
    const extra = Object.fromEntries(Object.entries(x).filter(([k, v]) => !['id', 'key', 'variant', 'title', 'text', 'thumbnail', 'thumb', 'image'].includes(k) && (typeof v === 'number' || typeof v === 'string')));
    return { title: x.title ?? x.text ?? null, thumb: x.thumbnail ?? x.thumb ?? x.image ?? null, extra: Object.keys(extra).length ? extra : null };
  };
  if (arr) arr.slice(0, 3).forEach((x, i) => {
    const key = typeof x === 'object' && x ? String(x.id ?? x.key ?? x.variant ?? THUMB_NAMES[i]).toLowerCase().replace(/^thumb-/, '') : THUMB_NAMES[i];
    out[THUMB_NAMES.includes(key) ? key : THUMB_NAMES[i]] = one(x);
  });
  else for (const k of THUMB_NAMES) out[k] = one(j[k] ?? j[k.toUpperCase()] ?? j[`thumb-${k}`]);
  return out;
}
function parseChapters(text) {
  const out = [];
  for (const raw of (text || '').split(/\r?\n/)) {
    const m = /^\s*(?:(\d+):)?(\d{1,2}):(\d{2})\s*[-:.)]?\s*(.*)$/.exec(raw);
    if (!m) continue;
    const t = (Number(m[1] || 0) * 3600) + Number(m[2]) * 60 + Number(m[3]);
    out.push({ t, label: raw.trim().slice(0, 140), title: m[4].trim() });
  }
  return out;
}

// Треки, которые звучат в монтаже фильма (слово координатора 27.11.2026: лицензия CC BY 4.0 просит назвать в описании
// каждый; в пляже описание называло треки частей, а монтаж положил поверх ещё четыре). Источник: самая свежая карта
// монтажа cut.py (series/<фильм>/edit/*.map.json, music[].track). Лист монтажа новее карты (монтаж ещё не пересобран):
// треки берутся из листа, и сверка по ним это совет, а не отказ (кусок музыки нулевой длины cut.py выбросит). Карты
// нет: монтаж не собирался, сверять не с чем (null).
export function montageMusic(epName) {
  const edit = path.join(SERIES, epName, 'edit');
  const maps = list(edit).filter((d) => d.isFile() && d.name.endsWith('.map.json'))
    .map((d) => ({ name: d.name, file: path.join(edit, d.name), st: statSafe(path.join(edit, d.name)) })).filter((m) => m.st)
    .sort((a, b) => b.st.mtimeMs - a.st.mtimeMs);
  const names = (pieces) => {
    const out = [];
    for (const p of Array.isArray(pieces) ? pieces : []) {
      let t = String(p?.track || '');
      if (/[\\/]/.test(t)) t = path.basename(t.replace(/\\/g, '/')).replace(/\.[^.]+$/, '');
      if (t && !(p.t1 <= p.t0) && !out.includes(t)) out.push(t);
    }
    return out;
  };
  const m = maps[0];
  const map = m ? readJson(m.file) : null;
  if (!map) return null;
  const mapTracks = names(map.music);
  // Лист новее карты ещё не значит, что музыка другая: cut.py --freeze переписывает лист при каждом запуске, даже без
  // изменений. Лист берётся вместо карты, только если он читается и играет другой набор треков. Иначе ролик это
  // по-прежнему карта, и трек карты, которого нет в описании, держит выпуск (лист без музыки или недописанный её не снимает).
  const edlFile = map.edl ? path.resolve(path.dirname(SERIES), String(map.edl).replace(/\\/g, '/')) : null;
  const edlSt = edlFile ? statSafe(edlFile) : null;
  if (edlSt && edlSt.mtimeMs > m.st.mtimeMs) {
    const listTracks = names(readJson(edlFile)?.music);
    if (listTracks.length && (listTracks.length !== mapTracks.length || listTracks.some((t) => !mapTracks.includes(t)))) return { from: 'list', name: path.basename(edlFile), map: m.name, tracks: listTracks };
  }
  return { from: 'map', name: m.name, tracks: mapTracks };
}

/** Ролик на выпуск: мастер из master/, а без него одобренный монтаж (mr: review.mjs montageReview). Монтаж, который не
 *  одобрен (собран до финала анимации, ждёт решения, нужны правки), не в счёт, и строка говорит почему. */
/**
 * Строка «Проверка монтажа» списка выпуска: итог studio/tools/montage_check.py по ролику монтажа фильма (громкость,
 * тишина, чёрное, главы, музыка описания, реплики монтажа; монтажёр запускает проверку последним шагом сборки).
 * Итог годится, только если он про этот самый ролик (размер и время файла те же): после новой сборки прежний итог
 * ничего не говорит. Проблемы выпуск держат; не проверенный ролик это совет с командой. null: ролика монтажа нет.
 */
export function montageCheckRow(epName) {
  const st = statSafe(path.join(SERIES, epName, 'edit', `${epName}-montage.mp4`));
  if (!st) return null;
  const cmd = `python studio/tools/montage_check.py ${epName}`;
  const r = readJson(path.join(DATA, 'montage-check', `${epName}.json`), null);
  const same = !!r && r.size === st.size && Math.abs(Number(r.mtime) * 1000 - st.mtimeMs) < 2000;
  if (!same) return { ok: false, warn: true, text: `монтаж после сборки не проверен${r ? ' (итог есть, но от прежней сборки ролика)' : ''}: ${cmd} (длина против карты, громкость, тишина, чёрное, главы, музыка описания, реплики монтажа)` };
  if (!r.ok) return { ok: false, text: `проверка монтажа нашла проблемы (${r.problems.length}): ${r.problems.slice(0, 4).join('; ')}${r.problems.length > 4 ? ' ...' : ''}. После правки и сборки: ${cmd}` };
  const f = r.facts || {};
  return { ok: true, text: `монтаж после сборки проверен, чисто: громкость ${f.lufs} LUFS, пик ${f.peak} dBFS, тишины и чёрного нет, глав ${f.chapters}, треков ${f.tracks}${r.notes?.length ? `; ${r.notes[0]}` : ''}` };
}
export function releaseVideo(mfile, mr) {
  const gb = (f) => `${(f.size / 1024 ** 3).toFixed(2)} ГБ`;
  if (mfile) return { video: mfile, text: `мастер: ${mfile.name}, ${gb(mfile)}` };
  if (mr?.approved && mr.draft) return { video: mr.draft, text: `ролик на выпуск: одобренный монтаж ${mr.draft.name}, ${gb(mr.draft)}` };
  return { video: null, text: `мастера в master/ ещё нет${mr?.draft ? `; монтаж ${mr.draft.name} не в счёт: ${mr.stateRu}` : ''}` };
}

export function publishState(epName = 'episode1') {
  const dir = path.join(SERIES, epName, 'publish');
  const exists = !!statSafe(dir);
  const titlesFile = path.join(dir, 'titles.json');
  const titles = readTitles(titlesFile);
  const variants = THUMB_NAMES.map((k) => {
    // обложка: та, что названа в titles.json, иначе thumb-a.png/.jpg
    const named = titles?.[k]?.thumb ? path.join(dir, path.basename(String(titles[k].thumb))) : null;
    const f = named && statSafe(named) ? named : findThumb(dir, k);
    const fi = f ? fileInfo(f) : null;
    const sz = f ? imageSize(f) : null;
    const title = titles?.[k]?.title ?? null;
    const extra = titles?.[k]?.extra ?? null;
    const checks = [];
    if (fi) {
      checks.push({ ok: sz?.width === 1280 && sz?.height === 720, text: `размер ${sz?.width || '?'}x${sz?.height || '?'} (нужно 1280x720)` });
      checks.push({ ok: fi.size < 2 * 1024 * 1024, text: `файл ${(fi.size / 1048576).toFixed(2)} МБ (нужно меньше 2 МБ)` });
      checks.push({ ok: ['png', 'jpeg', 'gif'].includes(sz?.type), text: `формат ${sz?.type?.toUpperCase() || '?'} (JPG, PNG или GIF)` });
    } else checks.push({ ok: false, text: `нет файла thumb-${k}.png или .jpg` });
    if (title != null) {
      const len = [...title].length;
      checks.push({ ok: len > 0 && len <= 100, text: `название ${len} знаков (не больше 100)` });
      checks.push({ ok: len <= 70, warn: true, text: len <= 70 ? 'название видно целиком в выдаче (до 70 знаков)' : 'длиннее 70 знаков: в выдаче обрежется' });
      checks.push({ ok: !/[<>]/.test(title), text: 'без знаков < и >' });
    } else checks.push({ ok: false, text: 'нет названия в titles.json' });
    return { key: k, thumb: fi ? { ...fi, ...sz } : null, title, extra, checks, ok: checks.filter((c) => !c.warn).every((c) => c.ok) };
  });
  const descFile = path.join(dir, 'description.md');
  const desc = readText(descFile);
  const tagsFile = path.join(dir, 'tags.txt');
  const tagsText = readText(tagsFile);
  const tags = tagsText == null ? null : tagsText.split(/[,\n]/).map((x) => x.trim()).filter(Boolean);
  const chapFile = path.join(dir, 'chapters.txt');
  const chapText = readText(chapFile);
  const chapters = chapText == null ? null : parseChapters(chapText);
  const checks = [];
  const add = (group, ok, text, extra = {}) => checks.push({ group, ok, text, ...extra });
  // обложки и названия
  for (const v of variants) add('Обложки и названия', v.ok, `вариант ${v.key.toUpperCase()}: ${v.ok ? 'обложка и название в порядке' : v.checks.filter((c) => !c.ok && !c.warn).map((c) => c.text).join('; ')}`);
  const tset = variants.map((v) => v.title).filter(Boolean);
  add('Обложки и названия', tset.length === 3 && new Set(tset).size === 3, 'три разных названия для теста A/B/C');
  // описание
  if (desc == null) add('Описание', false, 'нет description.md');
  else {
    const bytes = Buffer.byteLength(desc, 'utf8');
    add('Описание', bytes <= 5000, `описание ${bytes} байт (не больше 5000)`);
    add('Описание', !/[<>]/.test(desc), 'в описании нет знаков < и >');
    const first = desc.split(/\r?\n/).find((l) => l.trim()) || '';
    add('Описание', first.length > 0 && first.length <= 160, `первая строка видна в выдаче: ${first.length} знаков (лучше до 160)`, { warn: true });
    const hasChapters = parseChapters(desc).length >= 3;
    add('Описание', !!(hasChapters || (chapters && chapters.length >= 3)), hasChapters ? 'главы есть в самом описании' : 'главы не вставлены в описание (вставить из chapters.txt при загрузке)', { warn: true });
    // музыка: каждый трек монтажа назван в описании (название в кавычках, как его пишут chapters.py и film.py)
    const played = montageMusic(epName);
    if (played && played.tracks.length) {
      const lost = played.tracks.filter((t) => !desc.includes(`"${t}"`));
      const byMap = played.from === 'map';
      const by = byMap ? `карта монтажа ${played.name}` : `лист монтажа ${played.name}, монтаж ещё не пересобран`;
      // Что делать, зависит от источника. По карте: описание переписывает chapters.py по этой же карте. По листу карта
      // старая: запуск chapters.py по ней вернул бы в описание и META старые главы и музыку, поэтому его не советуем.
      const fix = byMap ? `python series/tools/chapters.py ${epName} --map series/${epName}/edit/${played.name}`
        : `допиши их в description.md руками или пересобери монтаж и перепиши описание по новой карте. chapters.py --map по старой карте ${played.map} не запускай: она вернёт старые главы и музыку`;
      add('Описание', !lost.length, lost.length ? `в описании нет треков, которые звучат в монтаже (${by}): ${lost.join(', ')}. Лицензия музыки просит назвать каждый: ${fix}` : `все ${played.tracks.length} треков монтажа названы в описании (${by})`, byMap ? {} : { warn: true });
    }
  }
  // теги
  if (tags == null) add('Теги', false, 'нет tags.txt');
  else {
    const total = tags.reduce((a, t) => a + [...t].length + (/\s/.test(t) ? 2 : 0), 0) + Math.max(0, tags.length - 1);
    add('Теги', total <= 500, `теги ${total} знаков с запятыми (не больше 500)`);
    add('Теги', tags.length >= 5, `тегов ${tags.length} (лучше от 5)`, { warn: true });
    const long = tags.filter((t) => [...t].length > 100);
    add('Теги', !long.length, long.length ? `слишком длинные теги: ${long.length}` : 'нет тегов длиннее 100 знаков');
  }
  // главы
  if (chapters == null) add('Главы', false, 'нет chapters.txt');
  else {
    add('Главы', chapters.length >= 3, `глав ${chapters.length} (нужно от 3)`);
    add('Главы', chapters[0]?.t === 0, 'первая глава с 0:00');
    let asc = true, short = 0;
    for (let i = 1; i < chapters.length; i++) { if (chapters[i].t <= chapters[i - 1].t) asc = false; if (chapters[i].t - chapters[i - 1].t < 10) short++; }
    add('Главы', asc, 'время глав идёт по возрастанию');
    add('Главы', short === 0, short ? `глав короче 10 с: ${short}` : 'каждая глава не короче 10 с');
  }
  // мастер
  const mdir = path.join(SERIES, epName, 'master');
  const mfile = list(mdir).filter((d) => d.isFile() && EXT.video.has(path.extname(d.name).toLowerCase())).map((d) => fileInfo(path.join(mdir, d.name))).sort((a, b) => b.mtime.localeCompare(a.mtime))[0];
  // У фильма из частей (пляж) папки master/ нет: его ролик на выпуск это одобренный монтаж. Без этого строка «мастера
  // нет» держала бы выпуск пляжа всегда, и после одобрения монтажа тоже (ложная тревога).
  // Одобрение монтажа читается, только когда мастера нет, а файл монтажа есть: у фильма без монтажа список не дорожает.
  const mr = !mfile && statSafe(path.join(SERIES, epName, 'edit', `${epName}-montage.mp4`)) ? montageReview(epName) : null;
  const rv = releaseVideo(mfile, mr);
  add('Видео', !!rv.video, rv.text);
  if (rv.video) add('Видео', rv.video.size < 256 * 1024 ** 3, 'файл меньше 256 ГБ');
  const mc = montageCheckRow(epName);
  if (mc) add('Проверка монтажа', mc.ok, mc.text, mc.warn ? { warn: true } : {});
  // вручную: решает владелец
  for (const t of ['Указать, сделано ли видео для детей (решает владелец)', 'Проверить права на музыку и звуки', 'Выбрать время публикации', 'Включить тест обложек A/B/C в YouTube Studio']) add('Вручную при загрузке', null, t, { manual: true });
  // готовность: три обложки, названия, описание, теги, главы
  const present = variants.filter((v) => v.thumb).length + (titles ? 1 : 0) + (desc != null ? 1 : 0) + (tags != null ? 1 : 0) + (chapters != null ? 1 : 0);
  const total = 7;
  const problems = checks.filter((c) => c.ok === false && !c.warn).map((c) => c.text);
  const known = new Set(['titles.json', 'description.md', 'tags.txt', 'chapters.txt', ...variants.map((v) => v.thumb?.name).filter(Boolean)]);
  const otherFiles = list(dir).filter((d) => d.isFile() && !known.has(d.name)).map((d) => fileInfo(path.join(dir, d.name))).filter(Boolean).sort((a, b) => a.name.localeCompare(b.name));
  return {
    episode: epName, episodes: episodeDirs(), dir, exists, variants, otherFiles,
    titlesFile: fileInfo(titlesFile), titlesRaw: titles,
    description: desc == null ? null : { ...fileInfo(descFile), text: desc.slice(0, 6000), bytes: Buffer.byteLength(desc, 'utf8') },
    tags: tags == null ? null : { ...fileInfo(tagsFile), list: tags },
    chapters: chapters == null ? null : { ...fileInfo(chapFile), list: chapters },
    master: mfile || null,
    checks, problems, present, total, ready: present === total && !problems.length,
  };
}
