// A survey before the montage of the beach (a dry run, nothing written into the series): the 24 scenes of the film's
// order against their videos, the editor's list of decisions (edit/edl.json) against what the scenes are now, the
// lines that are sounds of a body written as words, the music the list names, the chapters.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
const ROOT = 'E:/Манйкрафт Анимации Майзен', EP = path.join(ROOT, 'series/ep2-beach'), SC = path.join(EP, 'scenes');
const dur = (f) => Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f]).toString());
const hm = (t) => new Date(t).toLocaleTimeString('ru-RU', { hour12: false }).slice(0, 5);
const day = (t) => new Date(t).toLocaleDateString('ru-RU').slice(0, 5);
const order = fs.readFileSync(path.join(SC, 'film-order.txt'), 'utf8').split(/\r?\n/).map((s) => s.trim()).filter((s) => s && !s.startsWith('#'));
const edl = JSON.parse(fs.readFileSync(path.join(EP, 'edit/edl.json'), 'utf8'));
console.log(`порядок фильма: ${order.length} сцен; лист монтажа от ${day(fs.statSync(path.join(EP, 'edit/edl.json')).mtimeMs)} ${hm(fs.statSync(path.join(EP, 'edit/edl.json')).mtimeMs)}: источников ${Object.keys(edl.sources).length}, клипов ${edl.clips.length}, музыки ${edl.music.length}, вставок ${(edl.inserts ?? []).length}`);
console.log(`в порядке есть, в листе нет: ${order.filter((s) => !edl.sources[s]).join(', ') || 'нет'}; в листе есть, в порядке нет: ${Object.keys(edl.sources).filter((s) => !order.includes(s)).join(', ') || 'нет'}`);
let total = 0, shotsAll = 0;
const info = {}, bad = [];
for (const id of order) {
  const plan = path.join(SC, id, 'plan.json'), video = path.join(SC, id, `${id}.mp4`);
  const p = fs.existsSync(plan) ? JSON.parse(fs.readFileSync(plan, 'utf8')) : null;
  const pl = p ? p.shots.reduce((t, s) => t + s.dur, 0) : 0, v = fs.existsSync(video) ? dur(video) : null;
  const frozen = path.join(EP, 'edit/plans', `${id}.json`), fz = fs.existsSync(frozen) ? JSON.parse(fs.readFileSync(frozen, 'utf8')) : null;
  info[id] = { shots: p?.shots.length ?? 0, plan: pl, video: v, lines: p?.lines ?? [] };
  total += v ?? 0; shotsAll += p?.shots.length ?? 0;
  const off = v === null ? 'НЕТ РОЛИКА' : Math.abs(pl - v) > 2.5 / 30 ? `ПЛАН ${pl.toFixed(2)} != РОЛИК ${v.toFixed(2)} (${(v - pl >= 0 ? '+' : '') + (v - pl).toFixed(2)} с; план ${hm(fs.statSync(plan).mtimeMs)}, ролик ${hm(fs.statSync(video).mtimeMs)})` : '';
  if (off) bad.push(`${id}: ${off}`);
  const fzNote = fz ? `; замороженный план монтажёра: ${fz.shots.length} планов, ${fz.shots.reduce((t, s) => t + s.dur, 0).toFixed(2)} с` : '';
  if (off || fz) console.log(`  ${id}: планов ${p?.shots.length}, план ${pl.toFixed(2)} с, ролик ${v?.toFixed(2) ?? '-'} с ${off ? '!! ' + off : ''}${fzNote}`);
}
console.log(`всего по роликам ${total.toFixed(1)} с (${Math.floor(total / 60)}:${String(Math.round(total % 60)).padStart(2, '0')}), планов ${shotsAll}; источников, где план и ролик расходятся: ${bad.length} из ${order.length}`);
// the clips of the list against the scenes as they are now
const stale = [];
for (const [i, c] of edl.clips.entries()) {
  const s = info[c.src];
  if (!s) { stale.push(`клип ${i + 1}: источника ${c.src} нет в порядке фильма`); continue; }
  if (c.shots && c.shots[1] > s.shots) stale.push(`клип ${i + 1} (${c.src} планы ${c.shots.join('-')}): в сцене теперь ${s.shots} планов`);
  if (c.out !== undefined && s.video !== null && c.out > s.video + 0.05) stale.push(`клип ${i + 1} (${c.src} ${c.in}-${c.out} с): ролик теперь ${s.video.toFixed(2)} с`);
}
const was = edl._plans ?? {};
console.log(`клипы листа за пределами нынешних сцен: ${stale.length}${stale.length ? '\n  ' + stale.join('\n  ') : ''}`);
const used = {}; for (const c of edl.clips) used[c.src] = (used[c.src] ?? 0) + 1;
const moved = Object.keys(edl.sources).filter((id) => info[id] && fs.existsSync(path.join(EP, 'edit/plans', `${id}.json`))).map((id) => { const fz = JSON.parse(fs.readFileSync(path.join(EP, 'edit/plans', `${id}.json`), 'utf8')); return fz.shots.length !== info[id].shots ? `${id} ${fz.shots.length}->${info[id].shots}` : null; }).filter(Boolean);
console.log(`сцены, где число планов с заморозки монтажёра изменилось (номера планов в клипах поехали): ${moved.length}: ${moved.join(', ') || 'нет'}`);
// sounds of a body written as words
const SOUND = /^(z{2,}|a+choo+|mmm+|hic|snore|ah+choo)\b|z{3,}/i;
const words = [];
for (const id of order) for (const l of info[id].lines) if (SOUND.test(String(l.text ?? '').trim())) words.push(`${id} ${l.who}: «${String(l.text).slice(0, 40)}»${l.voice ? '' : ' (без дубля)'}`);
console.log(`реплики-звуки тела словами (#180, #184): ${words.length}${words.length ? '\n  ' + words.join('\n  ') : ''}`);
// music
const km = path.join(ROOT, 'series/sounds/music-km'), files = fs.existsSync(km) ? fs.readdirSync(km) : [];
const tracks = [...new Set(edl.music.map((m) => m.track))];
const missing = tracks.filter((t) => !files.some((f) => f.toLowerCase().replace(/[^a-z0-9]/g, '').includes(t.toLowerCase().replace(/[^a-z0-9]/g, ''))));
console.log(`музыка листа: ${tracks.length} треков, в music-km файлов ${files.length}, не найдено: ${missing.join(', ') || 'нет'}`);
for (const f of ['publish/chapters.txt', 'publish/description.md', 'publish/META.md']) { const p = path.join(EP, f); console.log(`${f}: ${fs.existsSync(p) ? `${day(fs.statSync(p).mtimeMs)} ${hm(fs.statSync(p).mtimeMs)}` : 'нет файла'}`); }
const ch = path.join(EP, 'publish/chapters.txt');
if (fs.existsSync(ch)) console.log('главы:\n  ' + fs.readFileSync(ch, 'utf8').split(/\r?\n/).filter(Boolean).slice(0, 16).join('\n  '));
