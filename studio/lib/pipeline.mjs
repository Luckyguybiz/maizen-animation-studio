// Конвейер фильма (правило владельца 25.11.2026: «монтаж делается только после принятого финального рендера анимации»;
// голос после одобрения черновика анимации и до финала; studio/ROLES.md): Сценарий → Анимация → Одобрение анимации →
// Голоса → Подгонка и финал анимации → Монтаж и звук → Одобрение монтажа → Выпуск. Где каждый фильм сейчас, считается по файлам ролика, по решениям (lib/review.mjs) и по событиям:
//   сценарист сдал сценарий:  событие --stage script --status done --scene <ролик>
//   аниматор сдал в монтаж:   событие --stage montage --status done --scene <фильм> от сессии с ролью «аниматор»
// Шаги и роли берутся из studio/roles.json (pipeline). Показ: вкладка «Эпизод», полоса «Конвейер»; GET /api/pipeline.
import fs from 'node:fs';
import path from 'node:path';
import { SERIES, EVENTS_FILE, statSafe, readJson } from './common.mjs';
import { loadRoles, sessionRole, globRe } from './roles.mjs';
import { loadAgents } from './agents.mjs';
import { loadNotes } from './notes.mjs';
import { filmReview, animationFinal, montageReview, assetsReview, voicesState } from './review.mjs';
import { sheetState } from './assets.mjs';

const FILM_DIR = /^(episode\d+|ep\d+-[\w-]+)$/i;
const TITLES = { episode1: 'Эпизод 1', 'ep2-beach': 'Пляж', 'ep3-wolves': 'Волки', 'ep4-pandas': 'Панды', 'ep5-golem': 'Голем' };

// ---- события сдачи: лента только дописывается, поэтому читаем её с того места, где остановились
const scan = { offset: 0, script: new Map(), voice: new Map(), toMontage: new Map(), toMontagePart: new Map(), montage: new Map() };
function handovers() {
  let st; try { st = fs.statSync(EVENTS_FILE); } catch { return scan; }
  if (st.size < scan.offset) { scan.offset = 0; scan.script.clear(); scan.voice.clear(); scan.toMontage.clear(); scan.toMontagePart.clear(); scan.montage.clear(); }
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
      if (!line.includes('"done"') || !(line.includes('"montage"') || line.includes('"script"') || line.includes('"voice"'))) continue;
      let e; try { e = JSON.parse(line); } catch { continue; }
      if (e.status !== 'done' || !e.scene) continue;
      const film = String(e.scene).split('/')[0];
      const rec = { time: e.time, session: e.session || '', message: String(e.message || '').slice(0, 200) };
      if (e.stage === 'script') scan.script.set(film, rec);
      else if (e.stage === 'voice' && sessionRole(e.session || '', agents)?.role === 'editor') scan.voice.set(film, rec);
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

function filmState(id) {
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

  // два решения по фильму и ворота монтажа (lib/review.mjs): одобрение анимации, финал анимации, одобрение монтажа
  let rv = null, fin = { accepted: false, why: '' }, mr = { state: 'none', stateRu: '' };
  try { rv = filmReview(id); fin = animationFinal(id); mr = montageReview(id); } catch { /* решений ещё нет */ }
  const montageCounts = !!montageVideo && !mr.early;   // монтаж, собранный до принятого финала анимации, не в счёт

  // реплики и их дубли: по плану фильма или по планам сцен (у реплики с дублем есть поле voice)
  let linesAll = 0, linesVoiced = 0;
  const countLines = (file) => { const pl = readJson(file, null); for (const l of pl?.lines || []) { if (!l || typeof l.text !== 'string' || !l.text.trim()) continue; linesAll++; if (l.voice) linesVoiced++; } };
  if (filmPlan) countLines(path.join(dir, 'render', 'film.json')); else for (const d of sceneDirs) countLines(path.join(dir, 'scenes', d.name, 'plan.json'));

  // части фильма: чья (сессия-аниматор, в чью зону входит план), нарисована ли, принята ли в анимации, стоит ли в монтаже
  const R0 = loadRoles();
  const clips = montageCounts ? readJson(path.join(dir, 'edit', `${id}-montage.map.json`), null)?.clips || [] : [];
  const newer = new Set(rv?.newer || []);
  const parts = sceneDirs.filter((d) => statSafe(path.join(dir, 'scenes', d.name, 'plan.json'))).map((d) => {
    const rel = `series/${id}/scenes/${d.name}/plan.json`;
    const owner = Object.entries(R0.sessions).filter(([, x]) => x.role === 'animator' && (x.scope || []).some((g) => globRe(g).test(rel))).map(([n]) => n);
    const video = newest(ls(path.join(dir, 'scenes', d.name)).filter((f) => f.isFile() && /\.mp4$/i.test(f.name) && !/draft|\.new\.mp4$/i.test(f.name)).map((f) => path.join(dir, 'scenes', d.name, f.name)));
    const inMontage = clips.filter((c) => c.src === d.name).length;
    const state = inMontage ? 'montage' : rv?.approved ? 'approved' : video || (filmPlan && pieces) ? 'drawn' : 'planned';
    return { id: d.name, owner: owner[0] || null, state, clips: inMontage, redrawn: newer.has(d.name) };
  });

  const steps = {};
  const voiceDone = h.voice.get(id);
  // 1. сценарий
  steps.script = { done: !!h.script.get(id) || planned > 0, started: scriptFiles > 0, note: scriptFiles ? `файлов сценария ${scriptFiles}${h.script.get(id) ? ', сдан' : planned ? '' : ', не сдан'}` : 'сценария ещё нет' };
  // подготовка: герои и реквизит (аниматор): лист фильма с карточками, одобряет владелец (правило владельца 26.11.2026)
  {
    let ss = { exists: false }, ar = { state: 'none', approved: false, stateRu: '' };
    try { ss = sheetState(id); ar = assetsReview(id); } catch { /* листа ещё нет */ }
    steps.assets = { done: !!ar.approved && !(ss.misses || []).length, started: !!ss.exists, at: ar.approved ? ar.record?.time : null,
      note: !ss.exists ? 'листа героев и реквизита ещё нет' : `костюмов ${ss.counts.heroes}, предметов ${ss.counts.items}, мобов ${ss.counts.mobs}; карточек ${ss.cards.have} из ${ss.cards.need}; ${ar.stateRu}${ss.misses.length ? `; в планах вне листа ${ss.misses.length}` : ''}` };
  }
  // голоса (монтажёр): после одобрения анимации и до финала, только одобренные реплики
  const vs = (() => { try { return voicesState(id); } catch { return { lines: linesAll, voiced: linesVoiced, complete: false }; } })();
  steps.voices = { done: !!rv?.approved && vs.complete, started: !!rv?.approved && (vs.voiced > 0 || !!voiceDone), note: vs.lines ? `реплик ${vs.lines}, с дублем ${vs.voiced}${vs.lines > vs.voiced ? `, без дубля ${vs.lines - vs.voiced}` : ''}${rv?.approved ? '' : '; новые дубли после одобрения анимации'}` : 'реплик в планах ещё нет' };
  // 3. анимация: готова, когда её сборка ждёт решения или уже одобрена
  const submitted = !!rv && (rv.state === 'waiting' || rv.approved);
  steps.animation = { done: submitted, started: planned > 0 || !!filmPlan, note: planned || filmPlan ? `сцен с планом ${planned}, ${filmPlan ? `кусков черновика ${pieces}` : `нарисовано ${drawn}`}${rv ? `; ${rv.stateRu}` : '; сборки на одобрение ещё нет'}` : 'сцен ещё нет' };
  // 4. одобрение анимации
  steps.animation_ok = { done: !!rv?.approved, started: !!rv && (rv.state === 'waiting' || rv.state === 'changes'), note: rv?.approved ? `одобрена (${rv.by})` : rv?.state === 'changes' ? `нужны правки (${rv.by})${openNotes ? `, открытых заметок ${openNotes}` : ''}` : rv?.state === 'waiting' ? `ждёт решения владельца или менеджера${openNotes ? `, открытых заметок ${openNotes}` : ''}` : openNotes ? `открытых заметок ${openNotes}; ждёт сборку анимации` : 'ждёт сборку анимации', at: rv?.approved ? rv.record?.time : null };
  // 5. финал анимации
  steps.final = { done: fin.accepted, started: !!rv?.approved && vs.complete, note: fin.accepted ? (rv?.kind === 'parts' ? 'принят: части нарисованы по подогнанным планам в финальном размере' : 'финальный рендер готов') : rv?.approved ? (vs.complete ? (fin.why || 'подгонка и финальный рендер') : 'ждёт голоса') : rv?.staleApproval && vs.complete ? 'планы изменились после одобрения: записать подгонку (review.mjs fit)' : 'после одобрения анимации и голосов', at: fin.at || null };
  // 6. монтаж и звук: только после принятого финала анимации
  steps.montage = { done: montageCounts && (mr.state === 'waiting' || mr.approved), started: fin.accepted && (!!edl || montageCounts), note: !fin.accepted ? (montageVideo ? 'ждёт финал анимации; собранный раньше монтаж не в счёт' : 'ждёт финал анимации') : montageCounts ? `монтаж собран${montageSec ? `, ${dur(montageSec)}` : ''}` : montageVideo ? 'монтаж собран до принятого финала: пересобрать из финального материала' : edl ? 'лист решений есть, монтаж не собран' : 'финал анимации принят, монтаж не начат', at: montageCounts ? new Date(montageVideo.st.mtimeMs).toISOString() : null };
  // 7. одобрение монтажа
  steps.montage_ok = { done: !!mr.approved, started: montageCounts && (mr.state === 'waiting' || mr.state === 'changes'), note: mr.approved ? `одобрен (${mr.by})` : montageCounts ? (mr.state === 'changes' ? `нужны правки (${mr.by})` : 'ждёт решения владельца или менеджера') : 'ждёт монтаж', at: mr.approved ? mr.record?.time : null };
  // 8. выпуск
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
export function pipelineState() {
  const films = ls(SERIES).filter((d) => d.isDirectory() && FILM_DIR.test(d.name)).map((d) => d.name)
    .sort((a, b) => Number(/\d+/.exec(a)?.[0] || 0) - Number(/\d+/.exec(b)?.[0] || 0));
  const R = loadRoles();
  return { stages: R.pipeline.map((s) => ({ id: s.id, name: s.name, role: s.who || R.roles[s.role]?.name || s.role, out: s.out, next: s.next })), films: films.map((id) => { try { return filmState(id); } catch (e) { return { id, title: TITLES[id] || id, error: e.message, steps: [] }; } }) };
}
