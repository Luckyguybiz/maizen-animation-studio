// Виды фильма из частей в студии: оба вида списка частей читаются одной функцией, и фильм виден до страницы просмотра.
//   node studio/tools/film_kinds_test.mjs
// Проверка уроков 28.11.2026, причина 6: студия знала фильм из частей по имени одной папки (ep2-beach). Третий фильм
// (ep3-wolves) хранит список планами (scenes/<сцена>/plan.json), а ролики сцен в film/parts/. Проба в песочнице:
// два выдуманных фильма, по одному на вид списка, с настоящими короткими роликами (ffmpeg).
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const box = fs.mkdtempSync(path.join(os.tmpdir(), 'filmkinds-'));
process.env.STUDIO_SERIES_DIR = path.join(box, 'series');
process.env.STUDIO_DATA_DIR = path.join(box, 'data');
fs.mkdirSync(process.env.STUDIO_DATA_DIR, { recursive: true });
const S = process.env.STUDIO_SERIES_DIR;
const put = (rel, text) => { fs.mkdirSync(path.dirname(path.join(S, rel)), { recursive: true }); fs.writeFileSync(path.join(S, rel), text); };
const video = (rel, sec) => { fs.mkdirSync(path.dirname(path.join(S, rel)), { recursive: true }); execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', `testsrc2=size=320x180:rate=30:duration=${sec}`, '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', path.join(S, rel)]); };
const plan = (id, durs, lines = []) => JSON.stringify({ id, fps: 30, shots: durs.map((dur) => ({ dur, actors: { A: { pose: 'rest' } }, cam: { on: 'A' } })), lines });

try {
  // фильм, чей список назван планами (как ep3-wolves): ролики сцен в film/parts, ролик фильма film/<фильм>.mp4
  put('ep9-toy/scenes/s01/plan.json', plan('s01', [1, 1], [{ t: 0.2, who: 'A', text: 'Hello there!' }]));
  put('ep9-toy/scenes/s02/plan.json', plan('s02', [2]));
  put('ep9-toy/scenes/film-list.txt', 'scenes/s01/plan.json\nscenes/s02/plan.json\n');
  video('ep9-toy/film/parts/s01.mp4', 2); video('ep9-toy/film/parts/s02.mp4', 2); video('ep9-toy/film/ep9-toy.mp4', 4);
  fs.writeFileSync(path.join(S, 'ep9-toy', 'film', 'joined.tmp.mp4'), 'x');
  // фильм, чей список это строки ffmpeg concat (как пляж): ролик части в её папке
  put('ep8-toy/scenes/p1/plan.json', plan('p1', [2]));
  put('ep8-toy/scenes/film-list.txt', `file '${S.replace(/\\/g, '/')}/ep8-toy/scenes/p1/p1.mp4'\n`);
  video('ep8-toy/scenes/p1/p1.mp4', 2); video('ep8-toy/film/ep8-toy.mp4', 2);
  // фильм с планом всего фильма фильмом из частей не считается
  put('episode7/render/film.json', '{"shots":[],"_scenes":[]}');
  put('episode7/scenes/film-list.txt', 'scenes/s01/plan.json\n');

  const F = await import('../lib/filmparts.mjs');
  assert.deepEqual(F.partsFilms().sort(), ['ep8-toy', 'ep9-toy']);
  assert.deepEqual(F.filmParts('ep9-toy').map((p) => [p.id, p.byPlan, path.relative(S, p.video).replace(/\\/g, '/')]), [['s01', true, 'ep9-toy/film/parts/s01.mp4'], ['s02', true, 'ep9-toy/film/parts/s02.mp4']]);
  assert.deepEqual(F.filmParts('ep8-toy').map((p) => [p.id, p.byPlan, path.relative(S, p.video).replace(/\\/g, '/')]), [['p1', false, 'ep8-toy/scenes/p1/p1.mp4']]);
  assert.deepEqual(F.filmParts('nofilm'), []);

  // решение по анимации: фильм из частей, сборка ждёт решения
  const R = await import('../lib/review.mjs');
  for (const [film, parts] of [['ep9-toy', 2], ['ep8-toy', 1]]) {
    const r = R.filmReview(film);
    assert.deepEqual([r?.kind, r?.parts, r?.state], ['parts', parts, 'waiting'], `${film}: ${r?.stateRu}`);
  }
  // реплики без дубля читаются из планов частей
  const T = await import('../lib/speechtext.mjs');
  assert.deepEqual(T.speechTextMisses('ep9-toy'), []);
  assert.equal(R.voicesState('ep9-toy').lines, 1);

  // список роликов студии: фильм с частями по сценам, у сцен свои ролики; временный файл сборки главным не берётся
  const { buildState } = await import('../lib/state.mjs');
  const st = await buildState();
  for (const [film, scenes] of [['ep9-toy', ['ep9-toy/s01', 'ep9-toy/s02']], ['ep8-toy', ['ep8-toy/p1']]]) {
    const e = st.episodes.find((x) => x.id === film && x.film === film);
    assert.ok(e, `${film}: ролика фильма нет в списке студии: ${st.episodes.map((x) => x.id).join(', ')}`);
    assert.equal(e.video.name, `${film}.mp4`);
    assert.deepEqual(e.parts.map((p) => p.scene), scenes, `${film}: части по сценам`);
    for (const id of scenes) { const sc = st.scenes.find((x) => x.id === id); assert.ok(sc?.video, `${id}: у сцены есть ролик`); assert.equal(sc.title, `${film}: ${id.split('/')[1]}`); }
  }
  const e9 = st.episodes.find((x) => x.id === 'ep9-toy');
  assert.deepEqual(e9.parts.map((p) => [p.start, p.dur]), [[0, 2], [2, 2]]);
  assert.ok(!st.episodes.some((x) => x.film === 'episode7' && !x.piece), 'фильм с планом в фильмы из частей не попал');
  console.log('film_kinds_test: прошёл (два вида списка частей: решение, реплики, ролик фильма и ролики сцен в списке студии)');
} finally { fs.rmSync(box, { recursive: true, force: true }); }
