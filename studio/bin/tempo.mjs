#!/usr/bin/env node
// Темп монтажа против эталона конкурентов (решение владельца 25.11.2026: «монтажёр следит именно за темпом; темп,
// качество, динамика лучше, чем у лучших выпусков конкурентов»).
//   node studio/bin/tempo.mjs build                         studio/tempo/raw/*.json -> studio/tempo/benchmark.json
//   node studio/bin/tempo.mjs series/episode1/render/film.json [--save NAME] [--json]
//   node studio/bin/tempo.mjs series/episode1/render/film-draft.mp4 [--plan film-draft.shown.json] [--scene 0.3]
//   node studio/bin/tempo.mjs studio/tempo/raw/<id>.json  один выпуск эталона
// Что меряет: склейки в минуту (всего и по каждой минуте), медиана и p90 длины плана (всего и по типу плана:
// d диалог, a действие, c погоня, g шутка, r реакция, e место), хук 0-30 с, слова в минуту; список минут, где мы
// медленнее эталона (меньше склеек, чем медиана минут эталона), с сценами этих минут.
// План фильма (film.json) даёт точные склейки и тип плана по постановке; ролик (mp4) даёт склейки по ffmpeg
// (scene detect, порог --scene), с --plan ещё и проверку: сколько настоящих склеек детектор нашёл.
// --save NAME пишет замер в studio/tempo/history/<дата>-<NAME>.json: история темпа для правил MONTAGE 3.2.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { STUDIO, parseArgv } from '../lib/common.mjs';

const a = parseArgv(process.argv.slice(2), ['json', 'help']);
const USAGE = 'tempo.mjs build | <film.json | video.mp4 | raw.json> [--plan film.json] [--scene 0.3] [--save NAME] [--json]';
if (a.help || !a._[0]) { console.log(USAGE); process.exit(a.help ? 0 : 2); }
const TEMPO = path.join(STUDIO, 'tempo');
const RAW = path.join(TEMPO, 'raw');
const BENCH = path.join(TEMPO, 'benchmark.json');
const KIND = { d: 'диалог', a: 'действие', c: 'погоня', g: 'шутка', r: 'реакция', e: 'место' };

const q = (arr, p) => { const b = [...arr].sort((x, y) => x - y); return b.length ? b[Math.min(b.length - 1, Math.floor(p * b.length))] : null; };
const r1 = (x) => x == null ? null : Math.round(x * 10) / 10;
const r2 = (x) => x == null ? null : Math.round(x * 100) / 100;
const mmss = (t) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
const sec = (s) => { const [m, x] = s.split(':'); return +m * 60 + +x; };
const stamp = () => { const d = new Date(), p = (x) => String(x).padStart(2, '0'); return `${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}`; };
const wordsOf = (t) => (t.replace(/\[[^\]]*\]/g, ' ').match(/[A-Za-z']+/g) || []).length;

// shots: [{t, dur, lens, kind}] over [0, end); lines: [{t, words}] or null
function measure({ shots, end, lines, scenes }) {
  const durs = shots.map((s) => s.dur);
  const minutes = [];
  for (let m = 0; m * 60 + 60 <= end + 0.5; m++) {
    const inMin = shots.filter((s) => s.t >= m * 60 && s.t < m * 60 + 60);
    const row = { m, cuts: inMin.length, median: r2(q(inMin.map((s) => s.dur), 0.5)) };
    if (lines) row.words = lines.filter((l) => l.t >= m * 60 && l.t < m * 60 + 60).reduce((x, l) => x + l.words, 0);
    if (scenes) row.scenes = [...new Set(scenes.filter((c) => c.t1 > m * 60 && c.t0 < m * 60 + 60).map((c) => c.id))];
    minutes.push(row);
  }
  const byKind = {};
  for (const k of Object.keys(KIND)) {
    const d = shots.filter((s) => s.kind === k).map((s) => s.dur);
    if (d.length) byKind[k] = { n: d.length, median: r2(q(d, 0.5)), p90: r2(q(d, 0.9)) };
  }
  const hook = shots.filter((s) => s.t < 30);
  const out = {
    seconds: r1(end), shots: shots.length,
    cuts_per_min: r1(shots.length / end * 60),
    median: r2(q(durs, 0.5)), p90: r2(q(durs, 0.9)), over_4s: durs.filter((d) => d > 4).length,
    minute_cuts: { p25: q(minutes.map((x) => x.cuts), 0.25), median: q(minutes.map((x) => x.cuts), 0.5), min: Math.min(...minutes.map((x) => x.cuts)) },
    by_kind: byKind,
    hook_30s: { shots: hook.length, median: r2(q(hook.map((s) => s.dur), 0.5)), first: shots[0] ? `${shots[0].lens}${shots[0].kind} ${r1(shots[0].dur)} с` : null },
    minutes,
  };
  if (lines) out.wpm = r1(lines.reduce((x, l) => x + l.words, 0) / end * 60);
  return out;
}

function fromRaw(file) {
  const j = JSON.parse(fs.readFileSync(file, 'utf8'));
  const end = j.covered ? j.covered[1] : j.duration;
  const list = j.shots.split('|').map((x) => x.trim()).filter(Boolean).map((x) => {
    const [t, code] = x.split(/\s+/);
    return { t: sec(t), lens: code[0], kind: code[1] };
  }).filter((s) => s.t < end).sort((p, n) => p.t - n.t);
  list.forEach((s, i) => { s.dur = (i + 1 < list.length ? list[i + 1].t : end) - s.t; });
  const m = measure({ shots: list, end, lines: null });
  if (j.speech) { m.wpm = j.speech.wpm; m.interjection_share = j.speech.interjection_share; }
  return { id: j.id, channel: j.channel, views: j.views, source: j.source, acts: j.acts, ...m };
}

// our plan: the lens by the camera rig, the kind by the beat: a line starts in it -> d, wide -> e, face/close -> r, else a
function fromPlan(file) {
  const f = JSON.parse(fs.readFileSync(file, 'utf8'));
  let t = 0;
  const shots = f.shots.map((s) => { const x = { t, dur: s.dur, cam: s.cam || {} }; t += s.dur; return x; });
  const lines = (f.lines || []).map((l) => ({ t: l.t, words: wordsOf(l.text || '') }));
  for (const s of shots) {
    const rig = s.cam.rig || s.cam.lens || '';
    const talk = (f.lines || []).some((l) => l.t >= s.t - 0.05 && l.t < s.t + s.dur);
    s.lens = /wide|establish/.test(rig) ? 'W' : /face|close/.test(rig) ? 'C' : /point/.test(rig) ? 'I' : 'M';
    s.kind = talk ? 'd' : s.lens === 'W' ? 'e' : s.lens === 'C' ? 'r' : 'a';
  }
  const scenes = (f._scenes || []).map((c) => ({ id: c.id, t0: c.t0, t1: c.t1 }));
  return { id: path.basename(file), ...measure({ shots, end: t, lines, scenes }), _cuts: shots.map((s) => s.t) };
}

function fromVideo(file, plan, thr) {
  const r = spawnSync('ffmpeg', ['-hide_banner', '-nostats', '-i', file, '-an', '-vf', `scale=320:-2,select='gt(scene,${thr})',showinfo`, '-f', 'null', '-'],
    { encoding: 'utf8', maxBuffer: 1 << 28, windowsHide: true });
  const cuts = [...r.stderr.matchAll(/pts_time:([\d.]+)/g)].map((m) => +m[1]);
  const pr = spawnSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', file], { encoding: 'utf8', windowsHide: true });
  const end = +pr.stdout.trim();
  const starts = [0, ...cuts.filter((c) => c > 0.2)];
  const shots = starts.map((t0, i) => ({ t: t0, dur: (i + 1 < starts.length ? starts[i + 1] : end) - t0, lens: '?', kind: '?' }));
  let lines = null, scenes = null, check = null;
  if (plan) {
    const p = fromPlan(plan);
    const f = JSON.parse(fs.readFileSync(plan, 'utf8'));
    lines = (f.lines || []).map((l) => ({ t: l.t, words: wordsOf(l.text || '') }));
    scenes = (f._scenes || []).map((c) => ({ id: c.id, t0: c.t0, t1: c.t1 }));
    const real = p._cuts.slice(1);
    const hit = real.filter((c) => cuts.some((d) => Math.abs(d - c) < 0.15)).length;
    const extra = cuts.filter((d) => !real.some((c) => Math.abs(d - c) < 0.15)).length;
    check = { plan_cuts: real.length, found: hit, recall: r2(hit / Math.max(1, real.length)), false_cuts: extra };
  }
  return { id: path.basename(file), ...measure({ shots, end, lines, scenes }), detector: { scene: thr, ...check } };
}

function build() {
  const raws = fs.readdirSync(RAW).filter((x) => x.endsWith('.json')).map((x) => [x, JSON.parse(fs.readFileSync(path.join(RAW, x), 'utf8'))]);
  const vids = raws.filter(([, j]) => !j.speech_only).map(([x, j]) => ({ ...fromRaw(path.join(RAW, x)), style: j.style }));
  // words: only the videos where the heroes talk (style dialogue); the mumbling styles have no words to compare with
  const talk = raws.filter(([, j]) => j.style === 'dialogue' && j.speech).map(([, j]) => ({ id: j.id, wpm: j.speech.wpm,
    talking_minutes: j.speech.words_per_minute.filter((w) => w >= 10).length / j.speech.words_per_minute.length,
    minute_wpm: q(j.speech.words_per_minute.filter((w) => w >= 10), 0.5) }));
  const precise = vids.filter((v) => !/0\.5 с/.test(v.source || ''));
  const pool = (key) => precise.flatMap((v) => v.minutes.map((m) => m[key]));
  const cpm = precise.map((v) => v.cuts_per_min);
  const bench = {
    made: new Date().toISOString(),
    note: 'склейки по разметке vidiq_video_watch (нижняя граница: модель может пропускать планы короче ~1 с); слова по субтитрам YouTube только у выпусков с диалогом (нижняя граница, около -20%). Цель минуты: не меньше медианы минут эталона; хук: не меньше медианы планов за 30 с.',
    videos: vids.map(({ minutes, ...v }) => ({ ...v, minute_cuts_list: minutes.map((m) => m.cuts) })),
    target: {
      cuts_per_min: { median: r1(q(cpm, 0.5)), best: r1(Math.max(...cpm)) },
      minute_cuts: { p25: q(pool('cuts'), 0.25), median: q(pool('cuts'), 0.5), p75: q(pool('cuts'), 0.75) },
      median_shot: r2(q(precise.map((v) => v.median), 0.5)),
      p90_shot: r2(q(precise.map((v) => v.p90), 0.5)),
      by_kind: Object.fromEntries(Object.keys(KIND).map((k) => {
        const m = precise.map((v) => v.by_kind[k]).filter(Boolean);
        const share = Math.round(q(precise.map((v) => (v.by_kind[k]?.n || 0) / v.shots * 100), 0.5));
        return [k, m.length ? { share, median: r2(q(m.map((x) => x.median), 0.5)), p90: r2(q(m.map((x) => x.p90), 0.5)) } : null];
      })),
      hook_30s_shots: q(precise.map((v) => v.hook_30s.shots), 0.5),
      wpm: { median: r1(q(talk.map((v) => v.wpm), 0.5)), max: r1(Math.max(...talk.map((v) => v.wpm))), minute_median: q(talk.map((v) => v.minute_wpm), 0.5),
        talking_minutes: r2(q(talk.map((v) => v.talking_minutes), 0.5)), videos: talk,
        note: 'только выпуски с диалогом; счёт по блокам субтитров занижает слова примерно на 20% (MSToons AtrWORlBZ5g: 50.9 против 64 в standard.ts)' },
      precise_videos: precise.map((v) => v.id),
    },
  };
  fs.writeFileSync(BENCH, JSON.stringify(bench, null, 1));
  return bench;
}

function report(m, bench) {
  const t = bench.target;
  const L = [];
  L.push(`${m.id}: ${mmss(m.seconds)}, планов ${m.shots}`);
  L.push(`  склеек в минуту ${m.cuts_per_min} (эталон: медиана ${t.cuts_per_min.median}, лучший ${t.cuts_per_min.best})`);
  L.push(`  медиана плана ${m.median} с, p90 ${m.p90} с, длиннее 4 с: ${m.over_4s} (эталон: медиана ${t.median_shot}, p90 ${t.p90_shot})`);
  if (m.wpm != null) L.push(`  слов в минуту ${m.wpm} (эталон: медиана ${t.wpm.median}, максимум ${t.wpm.max})`);
  L.push(`  хук 0-30 с: ${m.hook_30s.shots} планов, медиана ${m.hook_30s.median} с (эталон: ${t.hook_30s_shots} планов)`);
  L.push('  по типу плана (доля планов, медиана / p90; эталон в скобках):');
  for (const [k, v] of Object.entries(m.by_kind)) {
    const b = t.by_kind[k];
    L.push(`    ${KIND[k].padEnd(9)} ${String(v.n).padStart(4)} пл ${String(Math.round(v.n / m.shots * 100)).padStart(3)}%  ${v.median} / ${v.p90} с${b ? `  (${b.share ?? '-'}%, ${b.median} / ${b.p90})` : ''}`);
  }
  const goal = t.minute_cuts.median;
  L.push(`  минуты (склеек; цель от ${goal}, медиана минут эталона; # = одна склейка, | = цель):`);
  for (const x of m.minutes) {
    const bar = '#'.repeat(x.cuts).padEnd(Math.max(goal, x.cuts));
    const mark = bar.slice(0, goal) + '|' + bar.slice(goal);
    L.push(`    ${mmss(x.m * 60).padStart(5)} ${String(x.cuts).padStart(3)} ${mark}${x.words != null ? `  слов ${x.words}` : ''}${x.cuts < goal ? '  МЕДЛЕННЕЕ' : ''}`);
  }
  const slow = m.minutes.filter((x) => x.cuts < goal);
  L.push(`  медленнее эталона: ${slow.length} из ${m.minutes.length} минут`);
  for (const x of slow) L.push(`    ${mmss(x.m * 60)}: ${x.cuts} склеек (цель ${goal}), медиана плана ${x.median} с${x.scenes ? `, сцены ${x.scenes.join(' ')}` : ''}`);
  if (m.detector) L.push(`  детектор склеек ffmpeg (scene ${m.detector.scene})${m.detector.recall != null ? `: нашёл ${m.detector.found} из ${m.detector.plan_cuts} склеек плана (${Math.round(m.detector.recall * 100)}%), лишних ${m.detector.false_cuts}` : ''}`);
  return L.join('\n');
}

if (a._[0] === 'build') {
  const b = build();
  console.log(`эталон: ${b.videos.length} выпусков, точных ${b.target.precise_videos.length}; ${BENCH}`);
  for (const v of b.videos) console.log(`  ${v.channel.padEnd(28)} ${String(v.cuts_per_min).padStart(5)} скл/мин, медиана ${v.median} с, p90 ${v.p90} с, хук ${v.hook_30s.shots} пл/30 с, слов/мин ${v.wpm ?? '-'}`);
  console.log(`цель: минута от ${b.target.minute_cuts.median} склеек, медиана плана ${b.target.median_shot} с, p90 ${b.target.p90_shot} с, хук ${b.target.hook_30s_shots} планов за 30 с`);
  process.exit(0);
}
const file = path.resolve(a._[0]);
if (!fs.existsSync(BENCH)) build();
const bench = JSON.parse(fs.readFileSync(BENCH, 'utf8'));
const m = /\.(mp4|mov|mkv)$/i.test(file) ? fromVideo(file, a.plan ? path.resolve(a.plan) : null, a.scene || 0.3)
  : file.startsWith(RAW) ? fromRaw(file) : fromPlan(file);
delete m._cuts;
if (a.save) {
  fs.mkdirSync(path.join(TEMPO, 'history'), { recursive: true });
  const out = path.join(TEMPO, 'history', `${stamp()}-${String(a.save).replace(/[^\w.-]+/g, '_')}.json`);
  fs.writeFileSync(out, JSON.stringify({ source: path.relative(path.dirname(STUDIO), file), measured: new Date().toISOString(), ...m }, null, 1));
  console.error(`записано: ${out}`);
}
console.log(a.json ? JSON.stringify(m, null, 1) : report(m, bench));
