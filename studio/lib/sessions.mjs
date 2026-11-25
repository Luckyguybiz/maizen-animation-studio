// Сессии Claude в студии: полоса на каждую сессию (что делает, ход, последние события, её тяжёлые задачи и билеты
// очереди GPU). Сессия события: поле session (ключ --session у event.mjs, run.mjs, gpu.mjs или MAIZEN_SESSION).
import { KNOWN_SESSIONS, NO_SESSION } from './common.mjs';
import { loadAgents } from './agents.mjs';
import { roleLabel } from './roles.mjs';

const QUIET_MS = 10 * 60 * 1000;

/** номер процесса -> чья это задача (события run.mjs и gpu.mjs несут pid и childPid) */
export function makePidIndex() {
  const map = new Map();
  return {
    map,
    add(ev) {
      if (!ev || (ev.pid == null && ev.childPid == null)) return;
      const who = { session: ev.session || NO_SESSION, stage: ev.stage, scene: ev.scene, run: ev.run, time: ev.time };
      for (const k of ['pid', 'childPid']) if (ev[k] != null && Number.isFinite(Number(ev[k]))) map.set(Number(ev[k]), who);
      if (map.size > 3000) for (const k of [...map.keys()].slice(0, 1000)) map.delete(k);
    },
    withTickets(tickets) {
      const m = new Map(map);
      for (const t of tickets) for (const k of ['pid', 'runPid', 'childPid']) if (t[k]) m.set(Number(t[k]), { session: t.session, stage: t.stage, scene: t.scene, label: t.label, ticket: t.id });
      return m;
    },
  };
}

export function buildLanes({ events, running, jobs = [], queue = null, deadlines = {}, now = Date.now() }) {
  const names = new Map(KNOWN_SESSIONS.map((s) => [s.name, { name: s.name, role: s.role, known: true }]));
  const work = events.filter((e) => e.stage !== 'notes');
  // сессия с открытым сроком видна всегда
  for (const n of Object.keys(deadlines)) if (!names.has(n)) names.set(n, { name: n, role: '', known: false });
  for (const e of work) {
    const n = e.session || NO_SESSION;
    if (!names.has(n)) {
      // чужие имена и события без сессии показываются, пока они свежие: без сессии 12 часов, другое имя 2 часа
      if (now - Date.parse(e.time) > (n === NO_SESSION ? 12 : 2) * 3600 * 1000) continue;
      names.set(n, { name: n, role: n === NO_SESSION ? 'события без --session и без MAIZEN_SESSION' : '', known: false });
    }
  }
  const tickets = queue ? [...queue.running, ...queue.waiting] : [];
  const lanes = [];
  // роль сессии из studio/roles.json (или названная при hello): «Аниматор: эпизод 1», «Монтажёр»
  const agents = loadAgents();
  for (const meta of names.values()) { const r = roleLabel(meta.name, agents); if (r) meta.role = r; }
  for (const meta of names.values()) {
    const mine = (x) => (x.session || NO_SESSION) === meta.name;
    const evs = work.filter(mine).sort((a, b) => b.id - a.id);
    const runs = running.filter(mine);
    const active = runs.filter((r) => !r.ended);
    const myJobs = jobs.filter((j) => j.session === meta.name);
    const myTickets = tickets.filter((t) => t.session === meta.name);
    const last = evs[0]?.time || null;
    const current = active.find((r) => !r.stale) || active[0] || runs[0] || null;
    let state = 'idle', stateText = 'событий нет';
    if (myTickets.some((t) => t.state !== 'running')) { state = 'waiting'; stateText = 'ждёт видеокарту'; }
    if (active.some((r) => !r.stale)) { state = 'busy'; stateText = 'работает'; }
    else if (myJobs.length) { state = 'busy'; stateText = 'идёт тяжёлая задача'; }
    else if (state !== 'waiting') {
      if (!last) { state = 'none'; stateText = 'пока ничего не сообщала'; }
      else if (now - Date.parse(last) > QUIET_MS) { state = 'quiet'; stateText = 'тихо'; }
      else { state = 'idle'; stateText = 'между задачами'; }
    }
    if (current?.status === 'error' && current.ended && now - Date.parse(current.ended) < 5 * 60000 && state !== 'busy') { state = 'error'; stateText = 'ошибка'; }
    lanes.push({
      ...meta, state, stateText, last, deadline: deadlines[meta.name] || null,
      current: current ? { stage: current.stage, scene: current.scene, shot: current.shot, status: current.status, progress: current.progress, message: current.message, started: current.started, updated: current.updated, ended: current.ended || null, stale: !!current.stale, imageUrl: current.imageUrl || null, label: current.label || null } : null,
      active: active.map((r) => ({ stage: r.stage, scene: r.scene, progress: r.progress, message: r.message, updated: r.updated, stale: !!r.stale, started: r.started })),
      // последние дела: по одной строке на запуск (ход одного рендера не забивает список)
      events: (() => {
        const seen = new Map();
        for (const e of evs) { const k = e.run || `${e.stage}|${e.scene || ''}|${e.status === 'start' ? e.id : ''}`; const x = seen.get(k); if (x) x.updates++; else if (seen.size < 8) seen.set(k, { id: e.id, time: e.time, stage: e.stage, scene: e.scene, status: e.status, progress: e.progress, message: e.message, imageUrl: e.imageUrl, updates: 1 }); }
        return [...seen.values()];
      })(),
      eventCount: evs.length,
      jobs: myJobs,
      tickets: myTickets.map((t) => ({ id: t.id, state: t.state, label: t.label, position: t.position, created: t.created, started: t.started, why: t.why })),
    });
  }
  // известные сессии первыми, по их порядку; дальше остальные по свежести
  const order = KNOWN_SESSIONS.map((s) => s.name);
  lanes.sort((a, b) => {
    const ia = order.indexOf(a.name), ib = order.indexOf(b.name);
    if (ia >= 0 || ib >= 0) return (ia < 0 ? 99 : ia) - (ib < 0 ? 99 : ib);
    if (a.name === NO_SESSION) return 1;
    if (b.name === NO_SESSION) return -1;
    return String(b.last || '').localeCompare(String(a.last || ''));
  });
  return lanes;
}
