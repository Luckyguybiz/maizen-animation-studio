// Музыка описания против монтажа в списке «Выпуск» (studio/lib/production.mjs: montageMusic, publishState):
//   node studio/tools/publish_music_test.mjs
// Слово координатора 27.11.2026: описание пляжа называло треки частей, а монтаж положил поверх ещё четыре; лицензия
// CC BY 4.0 просит назвать каждый трек, который звучит. Трек карты монтажа, которого нет в описании, это отказ с его
// названием. Проба идёт в своей папке series (STUDIO_SERIES_DIR), настоящие файлы не читаются.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const box = fs.mkdtempSync(path.join(os.tmpdir(), 'publish-music-'));
process.env.STUDIO_SERIES_DIR = path.join(box, 'series');
const { montageMusic, publishState } = await import('../lib/production.mjs');

const ep = path.join(box, 'series', 'toy');
fs.mkdirSync(path.join(ep, 'publish'), { recursive: true });
fs.mkdirSync(path.join(ep, 'edit'), { recursive: true });
const desc = (tracks) => ['Title', '', 'Chapters:', '0:00 One', '0:15 Two', '1:05 Three', '', 'Music:', 'Music by Kevin MacLeod (incompetech.com)', ...tracks.map((t) => `"${t}" Kevin MacLeod (incompetech.com)`), '', 'Fan-made.'].join('\n');
const write = (f, text, at) => { fs.writeFileSync(f, text); if (at) fs.utimesSync(f, at, at); };
const music = (state) => state.checks.filter((c) => /трек/.test(c.text));
const t0 = new Date('2026-11-25T12:00:00Z'), t1 = new Date('2026-11-26T12:00:00Z'), t2 = new Date('2026-11-27T12:00:00Z');
const edl = { music: [{ clip: 1, track: 'Sneaky Snitch' }, { clip: 2, track: 'Run Amok' }, { clip: 3, track: 'Fluffing a Duck' }] };
const map = { edl: 'series\\toy\\edit\\edl.json', video: 'series\\toy\\edit\\toy.mp4', music: [{ track: 'Sneaky Snitch', t0: 0, t1: 55 }, { track: 'Run Amok', t0: 55, t1: 80 }, { track: 'Sneaky Snitch', t0: 80, t1: 90 }, { track: 'Hyperfun', t0: 90, t1: 90 }], clips: [] };

try {
  // монтаж не собирался: сверять не с чем, строки про музыку нет
  write(path.join(ep, 'publish', 'description.md'), desc(['Sneaky Snitch']));
  assert.equal(montageMusic('toy'), null);
  assert.deepEqual(music(publishState('toy')), []);

  // карта свежее листа: треки карты (трек дважды назван раз, кусок без длины не звучит), пропуск трека это отказ
  write(path.join(ep, 'edit', 'edl.json'), JSON.stringify(edl), t0);
  write(path.join(ep, 'edit', 'toy.map.json'), JSON.stringify(map), t1);
  assert.deepEqual(montageMusic('toy'), { from: 'map', name: 'toy.map.json', tracks: ['Sneaky Snitch', 'Run Amok'] });
  let st = publishState('toy');
  assert.equal(music(st).length, 1);
  assert.equal(music(st)[0].ok, false);
  assert.ok(!music(st)[0].warn && /Run Amok/.test(music(st)[0].text) && !/Sneaky Snitch/.test(music(st)[0].text.split(': ')[1]), music(st)[0].text);
  assert.ok(st.problems.some((p) => /Run Amok/.test(p)) && st.ready === false, 'трек, не названный в описании, держит выпуск');

  // описание называет все треки карты: строка в порядке, отказа нет
  write(path.join(ep, 'publish', 'description.md'), desc(['Sneaky Snitch', 'Run Amok']));
  st = publishState('toy');
  assert.equal(music(st)[0].ok, true);
  assert.ok(!st.problems.some((p) => /трек/.test(p)));

  // лист новее карты (монтаж ещё не пересобран): треки листа, сверка это совет, выпуск она не держит
  write(path.join(ep, 'edit', 'edl.json'), JSON.stringify(edl), t2);
  assert.deepEqual(montageMusic('toy'), { from: 'list', name: 'edl.json', tracks: ['Sneaky Snitch', 'Run Amok', 'Fluffing a Duck'] });
  st = publishState('toy');
  assert.equal(music(st)[0].ok, false);
  assert.ok(music(st)[0].warn === true && /Fluffing a Duck/.test(music(st)[0].text) && /не пересобран/.test(music(st)[0].text), music(st)[0].text);
  assert.ok(!st.problems.some((p) => /трек/.test(p)), 'совет по листу в отказы не идёт');

  // из двух карт берётся та, что записана позже
  write(path.join(ep, 'edit', 'toy-v2.map.json'), JSON.stringify({ ...map, music: [{ track: 'E:/x/series/sounds/music-km/Carefree.mp3', t0: 0, t1: 90 }] }), new Date('2026-11-28T12:00:00Z'));
  assert.deepEqual(montageMusic('toy'), { from: 'map', name: 'toy-v2.map.json', tracks: ['Carefree'] });
  console.log('publish_music_test: 5 случаев прошли');
} finally {
  fs.rmSync(box, { recursive: true, force: true });
}
