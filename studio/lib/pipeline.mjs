// Конвейер фильма (решение владельца 25.11.2026, studio/ROLES.md): Сценарий → Анимация → Монтаж и звук → Одобрение →
// Финал → Выпуск. Где каждый фильм сейчас, считается по файлам ролика и по событиям сдачи:
//   сценарист сдал сценарий:  событие --stage script --status done --scene <ролик>
//   аниматор сдал в монтаж:   событие --stage montage --status done --scene <фильм> от сессии с ролью «аниматор»
// Шаги и роли берутся из studio/roles.json (pipeline). Показ: вкладка «Эпизод», полоса «Конвейер»; GET /api/pipeline.
import fs from 'node:fs';
import path from 'node:path';
import { SERIES, EVENTS_FILE, statSafe, readJson } from './common.mjs';
import { loadRoles, sessionRole, globRe } from './roles.mjs';
import { loadAgents } from './agents.mjs';
import { loadNotes } from './notes.mjs';

const FILM_DIR = /^(episode\d+|ep\d+-[\w-]+)$/i;
const TITLES = { episode1: 'Эпизод 1', 'ep2-beach': 'Пляж', 'ep3-wolves': 'Волки', 'ep4-pandas': 'Панды', 'ep5-golem': 'Голем' };

// ---- события сдачи: лента только дописывается, поэтому читаем её с того места, где остановились
const scan = { offset: 0, script: new Map(), toMontage: new Map(), toMontagePart: new Map(), montage: new Map() };
function handovers() {
  let st; try { st = fs.statSync(EVENTS_FILE); } catch { return scan; }
  if (st.size < scan.offset) { scan.offset = 0; scan.script.clear(); scan.toMontage.clear(); scan.toMontagePart.clear(); scan.montage.clear(); }
  if (st.size === scan.offset) return scan;
  const fd = fs.openSync(EVENTS_FILE, 'r');
  try {
    const buf = Buffer.alloc(st.size - scan.offset);
    fs.readSync(fd, buf, 0, buf.length, scan.offset);
    const text = buf.toString('utf8'), end = text.lastIndexOf('\n');
    if (end < 0) return scan;
    scan.offset += Buffer.byteLength(text.slice(0, end + 1));
    const agents = loadAgents();
    for (const line of text.slice(0, end).split('\n')) {
      if (!line.includes('"done"') || !(line.includes('"montage"') || line.includes('"script"'))) continue;
      let e; try { e = JSON.parse(line); } catch { continue; }
      if (e.status !== 'done' || !e.scene) continue;
      const film = String(e.scene).split('/')[0];
      const rec = { time: e.time, session: e.session || '', message: String(e.message || '').slice(0, 200) };
      if (e.stage === 'script') scan.script.set(film, rec);
      else if (e.stage === 'montage') {
        const role = sessionRole(e.session || '', agents)?.role;
        // сдать можно весь фильм (--scene ep2-beach) или одну часть (--scene ep2-beach/x05)
        if (role === 'editor') scan.montage.set(film, rec);
        else if (String(e.scene).includes('/')) scan.toMontagePart.set(String(e.scene), rec);
        else scan.toMontage.set(film, rec);
      }
    }
  } finally { fs.closeSync(fd); }
  return scan;
}

const ls = (dir) => { try { return fs.readdirSync(dir, { withFileTypes: true }); } catch { return []; } };
const newest = (files) => files.map((f) => ({ f, st: statSafe(f) })).filter((x) => x.st).sort((a, b) => b.st.mtimeMs - a.st.mtimeMs)[0] || null;
const dur = (sec) => (sec == null ? '' : `${Math.floor(sec / 60)}:${String(Math.round(sec % 60)).padStart(2, '0')}`);

function filmState(id, { review }) {
  const dir = path.join(SERIES, id), h = handovers();
  const scriptFiles = ls(path.join(dir, 'script')).filter((d) => d.isFile()).length + ['storyboard.md', 'story-for-review.txt', 'script.json'].filter((f) => statSafe(path.join(dir, f))).length;
  const sceneDirs = ls(path.join(dir, 'scenes')).filter((d) => d.isDirectory());
  const planned = sceneDirs.filter((d) => statSafe(path.join(dir, 'scenes', d.name, 'plan.json'))).length;
  const drawn = sceneDirs.filter((d) => ls(path.join(dir, 'scenes', d.name)).some((f) => f.isFile() && /\.mp4$/i.test(f.name))).length;
  const filmPlan = statSafe(path.join(dir, 'render', 'film.json'));
  // фильм, который рисуется одним планом (эпизод 1): нарисованное это куски черновика, а не ролики сцен
  const pieces = ls(path.join(dir, 'render', 'pieces-draft')).filter((f) => f.isFile() && /^piece-\d+\.mp4$/i.test(f.name)).length;
  const edl = statSafe(path.join(dir, 'edit', 'edl.json'));
  const montageVideo = newest(ls(path.join(dir, 'edit')).filter((f) => f.isFile() && /\.mp4$/i.test(f.name)).map((f) => path.join(dir, 'edit', f.name)));
  const montagePlan = readJson(path.join(dir, 'edit', 'montage-plan.json'), null);
  const montageSec = montagePlan?.shots ? montagePlan.shots.reduce((s, x) => s + (Number(x.dur) || 0), 0) : null;
  const finalVideo = newest([path.join(dir, 'render', 'film-4k.mp4'), path.join(dir, 'render', 'film-final.mp4'), path.join(dir, 'edit', 'final.mp4'), ...ls(path.join(dir, 'film')).filter((f) => /final/i.test(f.name) && /\.mp4$/i.test(f.name)).map((f) => path.join(dir, 'film', f.name))]);
  const publish = ls(path.join(dir, 'publish')).filter((f) => f.isFile());
  const released = statSafe(path.join(dir, 'publish', 'released.txt'));
  const notes = loadNotes().filter((n) => (n.author === 'owner' || n.author === 'manager') && n.scene && String(n.scene).split('/')[0] === id);
  const openNotes = notes.filter((n) => n.status === 'open' || n.status === 'in_progress').length;
  const rv = review ? review(id) : null;
  const approved = rv?.state === 'approved' || rv?.status === 'approved' || !!statSafe(path.join(dir, 'edit', 'approved.json'));

  // части фильма: чья (сессия-аниматор, в чью зону входит план), нарисована ли, сдана ли в монтаж, стоит ли в монтаже
  const R0 = loadRoles();
  const clips = readJson(path.join(dir, 'edit', `${id}-montage.map.json`), null)?.clips || [];
  const handedFilm = h.toMontage.get(id);
  const parts = sceneDirs.filter((d) => statSafe(path.join(dir, 'scenes', d.name, 'plan.json'))).map((d) => {
    const rel = `series/${id}/scenes/${d.name}/plan.json`;
    const owner = Object.entries(R0.sessions).filter(([, s]) => s.role === 'animator' && (s.scope || []).some((g) => globRe(g).test(rel))).map(([n]) => n);
    const video = newest(ls(path.join(dir, 'scenes', d.name)).filter((f) => f.isFile() && /\.mp4$/i.test(f.name) && !/draft|\.new\.mp4$/i.test(f.name)).map((f) => path.join(dir, 'scenes', d.name, f.name)));
    const handedPart = h.toMontagePart.get(`${id}/${d.name}`);
    const handedAt = handedPart?.time || (handedFilm && video && video.st.mtimeMs <= Date.parse(handedFilm.time) + 60000 ? handedFilm.time : null);
    const inMontage = clips.filter((c) => c.src === d.name).length;
    const state = inMontage ? 'montage' : handedAt ? 'handed' : video || (filmPlan && pieces) ? 'drawn' : 'planned';
    return { id: d.name, owner: owner[0] || null, state, clips: inMontage, redrawn: !!(handedFilm && video && !handedPart && video.st.mtimeMs > Date.parse(handedFilm.time) + 60000) };
  });

  const steps = {};
  // 1. сценарий
  steps.script = { done: !!h.script.get(id) || planned > 0, started: scriptFiles > 0, note: scriptFiles ? `файлов сценария ${scriptFiles}${h.script.get(id) ? ', сдан аниматору' : planned ? '' : ', аниматору не сдан'}` : 'сценария ещё нет' };
  // 2. анимация
  const handed = h.toMontage.get(id);
  steps.animation = { done: !!handed, started: planned > 0 || !!filmPlan, note: planned || filmPlan ? `сцен с планом ${planned}, ${filmPlan ? `кусков черновика ${pieces}` : `нарисовано ${drawn}`}${handed ? `; сдано в монтаж (${handed.session})` : '; в монтаж не сдано'}` : 'сцен ещё нет', at: handed?.time || null };
  // 3. монтаж и звук
  steps.montage = { done: !!montageVideo && (approved || !!finalVideo), started: !!edl || !!montageVideo, note: montageVideo ? `монтаж собран${montageSec ? `, ${dur(montageSec)}` : ''}` : edl ? 'лист решений есть, ролик монтажа не собран' : handed ? 'материал сдан, монтаж не начат' : 'ждёт материал', at: montageVideo ? new Date(montageVideo.st.mtimeMs).toISOString() : null };
  // 4. одобрение
  steps.approval = { done: approved, started: !!montageVideo || !!rv, note: approved ? 'одобрено' : openNotes ? `открытых заметок ${openNotes}` : montageVideo ? 'ждёт решения владельца или менеджера' : 'ждёт черновик монтажа' };
  // 5. финал
  steps.final = { done: !!finalVideo && approved, started: !!finalVideo, note: finalVideo ? `финальный ролик есть (${new Date(finalVideo.st.mtimeMs).toLocaleDateString('ru-RU')})` : approved ? 'одобрено, финал не нарисован' : 'после одобрения' };
  // 6. выпуск
  steps.release = { done: !!released, started: publish.length > 0, note: released ? 'выпущен' : publish.length ? `к выпуску готово файлов ${publish.length}` : 'обложек и описания ещё нет' };

  const order = loadRoles().pipeline;
  let current = null;
  const list = order.map((s) => {
    const x = steps[s.id] || { done: false, started: false, note: '' };
    // первый несделанный шаг идёт сейчас; несделанный шаг после него, по которому уже есть файлы, начат заранее
    const state = x.done ? 'done' : !current ? 'now' : x.started ? 'begun' : 'wait';
    if (state === 'now') current = s.id;
    return { id: s.id, name: s.name, role: s.who || loadRoles().roles[s.role]?.name || s.role, state, note: x.note, at: x.at || null };
  });
  return { id, title: TITLES[id] || id, current, steps: list, openNotes, parts };
}

/** все фильмы серии и их место на конвейере; review(ep): решение по черновику, если есть (lib/review.mjs filmReview) */
export function pipelineState({ review = null } = {}) {
  const films = ls(SERIES).filter((d) => d.isDirectory() && FILM_DIR.test(d.name)).map((d) => d.name)
    .sort((a, b) => Number(/\d+/.exec(a)?.[0] || 0) - Number(/\d+/.exec(b)?.[0] || 0));
  const R = loadRoles();
  return { stages: R.pipeline.map((s) => ({ id: s.id, name: s.name, role: s.who || R.roles[s.role]?.name || s.role, out: s.out, next: s.next })), films: films.map((id) => { try { return filmState(id, { review }); } catch (e) { return { id, title: TITLES[id] || id, error: e.message, steps: [] }; } }) };
}
