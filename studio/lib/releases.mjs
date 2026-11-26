// Выпуски — первый экран сайта проверки и вкладки «Готовое» (просьба владельца 26.11.2026: «визуал непонятный, куча
// сцен и приложений; нужно чётко: готовятся 2 выпуска — какие, как называются, что я сейчас проверяю»). По каждому
// выпуску (studio/releases.json): название для человека и YouTube (titles.json, вариант A), длина, одна строка «что нужно
// от вас сейчас», «одобрено N из M», сцены по порядку сюжета с названиями из сценария и статусом для человека (ждёт вас,
// одобрено, нужны правки, правится) и полоса шагов выпуска: Сценарий → Анимация → Ваша проверка → Голоса → Финал →
// Монтаж → Проверка монтажа → Выпуск (сделано, сейчас, дальше). Решения и правки идут прежним путём (/api/review,
// /api/notes): здесь только то, что показать.
import fs from 'node:fs';
import path from 'node:path';
import { STUDIO, PROJECT, SERIES, readJson } from './common.mjs';
import { pipelineState } from './pipeline.mjs';

const CONFIG = path.join(STUDIO, 'releases.json');
const STEPS = [
  { id: 'script', name: 'Сценарий', from: ['script'] },
  { id: 'animation', name: 'Анимация', from: ['animation'] },
  { id: 'review', name: 'Ваша проверка', from: ['animation_ok'] },
  { id: 'voices', name: 'Голоса', from: ['voices'] },
  { id: 'final', name: 'Финал', from: ['final'] },
  { id: 'montage', name: 'Монтаж', from: ['montage'] },
  { id: 'montage_ok', name: 'Проверка монтажа', from: ['montage_ok'] },
  { id: 'release', name: 'Выпуск', from: ['release'] },
];
const mmss = (t) => `${Math.floor(t / 60)}:${String(Math.round(t % 60)).padStart(2, '0')}`;
const plural = (n, one, few, many) => { const a = Math.abs(n) % 100, b = a % 10; return a > 10 && a < 20 ? many : b > 1 && b < 5 ? few : b === 1 ? one : many; };

/** названия сцен из сценария: у частей пляжа — заголовки «## part12 «Акула»» в series/<фильм>/script/*.md */
const titleCache = new Map();
function scriptTitles(film) {
  const dir = path.join(SERIES, film, 'script');
  let stamp = '';
  try { stamp = fs.readdirSync(dir).map((f) => `${f}:${fs.statSync(path.join(dir, f)).mtimeMs}`).join('|'); } catch { return {}; }
  const hit = titleCache.get(film);
  if (hit && hit.stamp === stamp) return hit.map;
  const map = {};
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.md'))) {
    for (const m of fs.readFileSync(path.join(dir, f), 'utf8').matchAll(/^#{1,3}\s+([\w-]+)\s+«([^»]+)»/gmu)) if (!map[m[1]]) map[m[1]] = m[2];
  }
  titleCache.set(film, { stamp, map });
  return map;
}

function youtubeTitle(file) {
  const j = readJson(path.join(PROJECT, file || ''), null);
  const a = (j?.pairs || []).find((p) => p.id === 'A') || j?.pairs?.[0];
  return a?.title ? String(a.title).replace(/\s+-\s+Minecraft Animation.*$/i, '') : null;
}

/** статус сцены для человека */
function statusOf(s) {
  if (s.state === 'approved') return { status: 'approved', statusRu: s.withNotes ? 'одобрено с правками' : 'одобрено' };
  if (s.state === 'waiting') return { status: 'waiting', statusRu: 'ждёт вас' };
  if (s.state === 'changes') return { status: 'changes', statusRu: 'нужны правки: правится' };
  return { status: 'work', statusRu: 'правится' };
}

let pipeCache = { at: 0, v: null };
function pipeline() {
  if (Date.now() - pipeCache.at > 30000) { try { pipeCache = { at: Date.now(), v: pipelineState() }; } catch { pipeCache = { at: Date.now(), v: null }; } }
  return pipeCache.v;
}

/**
 * Выпуски для первого экрана. films: { [фильм]: [сцены sceneReviews с watch] } (сервер берёт их из того же, что
 * отдаёт сайту); videoUrl(id): адрес ролика по id ролика сайта (сцена пляжа, кусок черновика эп.1).
 */
export function releasesBody({ films = {}, videoUrl = () => null, now = Date.now() } = {}) {
  const cfg = readJson(CONFIG, null)?.releases || [];
  const pipe = pipeline();
  return cfg.map((r) => {
    const raw = films[r.id] || [];
    const titles = scriptTitles(r.id);
    const scenes = raw.map((s, i) => {
      const dur = Math.max(0, (Number(s.t1) || 0) - (Number(s.t0) || 0));
      // где смотреть: часть пляжа — свой ролик с начала; сцена эп.1 — кусок черновика с её секунды
      const watchId = s.watch?.id || (videoUrl(s.key) ? s.key : null);
      const t = s.watch ? Number(s.watch.t) || 0 : 0;
      const url = watchId ? videoUrl(watchId) : null;
      return {
        n: i + 1, id: s.id, key: s.key, title: titles[s.id] || (s.title && s.title !== s.id ? s.title : `Сцена ${i + 1}`), code: s.id,
        dur: Math.round(dur * 10) / 10, durText: mmss(dur), ...statusOf(s), stateRu: s.stateRu,
        watch: url ? { id: watchId, url, t, end: t + dur } : null,
      };
    });
    const count = (st) => scenes.filter((x) => x.status === st).length;
    const waiting = scenes.filter((x) => x.status === 'waiting' && x.watch), work = count('work') + count('changes'), approved = count('approved');
    const waitMin = Math.max(1, Math.round(waiting.reduce((a, x) => a + x.dur, 0) / 60));
    const seconds = scenes.reduce((a, x) => a + x.dur, 0);
    let need;
    if (scenes.length && approved === scenes.length) need = 'Все сцены одобрены: дальше голоса и финал, вас позовём на проверку монтажа';
    else if (waiting.length && !work) need = `Посмотрите и одобрите ${waiting.length} ${plural(waiting.length, 'сцену', 'сцены', 'сцен')}, ≈ ${waitMin} мин`;
    else if (waiting.length) need = `Посмотрите и одобрите ${waiting.length} ${plural(waiting.length, 'сцену', 'сцены', 'сцен')} (≈ ${waitMin} мин); ещё ${work} правят аниматоры — придут к вам волнами`;
    else need = `Сейчас от вас ничего: аниматоры правят ${work} ${plural(work, 'сцену', 'сцены', 'сцен')}, к вам придут волнами`;
    // шаги выпуска по конвейеру (lib/pipeline.mjs): сделано, сейчас, дальше
    const pf = pipe?.films?.find((f) => f.id === r.id);
    const st = (id) => pf?.steps?.find((x) => x.id === id)?.state || 'wait';
    const steps = STEPS.map((x) => {
      const s = st(x.from[0]);
      let state = s === 'done' ? 'done' : s === 'now' || s === 'begun' ? 'now' : 'next';
      if (x.id === 'review') state = approved === scenes.length && scenes.length ? 'done' : waiting.length || approved ? 'now' : state;
      if (x.id === 'release' && st('montage_ok') !== 'done') state = 'next';   // файлы публикации готовят заранее: это ещё не выпуск
      return { id: x.id, name: x.name, state, stateRu: { done: 'сделано', now: 'сейчас', next: 'дальше' }[state] };
    });
    return { id: r.id, title: r.title, youtube: youtubeTitle(r.titles), seconds: Math.round(seconds), lengthText: mmss(seconds), need, total: scenes.length, approved, waiting: waiting.length, work, due: r.due || null, steps, scenes };
  });
}
