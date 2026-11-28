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
process.env.STUDIO_DATA_DIR = path.join(box, 'data');
fs.mkdirSync(process.env.STUDIO_DATA_DIR, { recursive: true });
const { montageMusic, publishState, episodeDirs, releaseVideo, montageCheckRow } = await import('../lib/production.mjs');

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
  assert.ok(music(st)[0].text.includes('python series/tools/chapters.py toy --map series/toy/edit/toy.map.json'), 'по карте подсказка зовёт chapters.py по этой же карте');

  // лист пересохранён без изменений (cut.py --freeze пишет его при каждом запуске): тот же набор треков, новее карты.
  // Ролик это по-прежнему карта: задержка выпуска остаётся (проверка координатора 27.11.2026)
  const held = (why) => {
    const s = publishState('toy');
    assert.deepEqual(montageMusic('toy'), { from: 'map', name: 'toy.map.json', tracks: ['Sneaky Snitch', 'Run Amok'] }, why);
    assert.ok(music(s).length === 1 && music(s)[0].ok === false && !music(s)[0].warn && s.problems.some((p) => /Run Amok/.test(p)) && s.ready === false, why);
  };
  write(path.join(ep, 'edit', 'edl.json'), JSON.stringify({ music: [{ clip: 1, track: 'Run Amok' }, { clip: 2, track: 'Sneaky Snitch' }] }), t2);
  held('лист с тем же набором треков задержку не снимает');
  // лист недописан на середине: не читается, остаётся карта (раньше строка про музыку пропадала совсем)
  write(path.join(ep, 'edit', 'edl.json'), JSON.stringify(edl).slice(0, 40), t2);
  held('битый лист задержку не снимает');
  // лист без музыки: сверять не с чем, остаётся карта
  write(path.join(ep, 'edit', 'edl.json'), JSON.stringify({ music: [] }), t2);
  held('лист без музыки задержку не снимает');
  write(path.join(ep, 'edit', 'edl.json'), JSON.stringify(edl), t0);

  // описание называет все треки карты: строка в порядке, отказа нет
  write(path.join(ep, 'publish', 'description.md'), desc(['Sneaky Snitch', 'Run Amok']));
  st = publishState('toy');
  assert.equal(music(st)[0].ok, true);
  assert.ok(!st.problems.some((p) => /трек/.test(p)));

  // лист новее карты и играет другой набор треков (монтаж ещё не пересобран): треки листа, сверка это совет, выпуск она не держит
  write(path.join(ep, 'edit', 'edl.json'), JSON.stringify(edl), t2);
  assert.deepEqual(montageMusic('toy'), { from: 'list', name: 'edl.json', map: 'toy.map.json', tracks: ['Sneaky Snitch', 'Run Amok', 'Fluffing a Duck'] });
  st = publishState('toy');
  assert.equal(music(st)[0].ok, false);
  assert.ok(music(st)[0].warn === true && /Fluffing a Duck/.test(music(st)[0].text) && /не пересобран/.test(music(st)[0].text), music(st)[0].text);
  assert.ok(!st.problems.some((p) => /трек/.test(p)), 'совет по листу в отказы не идёт');
  // подсказка по листу не зовёт chapters.py по старой карте: он переписал бы описание и META старыми главами и музыкой
  assert.ok(!/python /.test(music(st)[0].text) && /description\.md руками/.test(music(st)[0].text) && /по старой карте toy\.map\.json не запускай/.test(music(st)[0].text), music(st)[0].text);

  // из двух карт берётся та, что записана позже
  write(path.join(ep, 'edit', 'toy-v2.map.json'), JSON.stringify({ ...map, music: [{ track: 'E:/x/series/sounds/music-km/Carefree.mp3', t0: 0, t1: 90 }] }), new Date('2026-11-28T12:00:00Z'));
  assert.deepEqual(montageMusic('toy'), { from: 'map', name: 'toy-v2.map.json', tracks: ['Carefree'] });

  // список выпуска считается и для фильмов из частей (ep2-beach), не только episodeN: папки фильмов для выбора во вкладке
  for (const d of ['ep2-toy', 'episode7', 'tools', 'sounds']) fs.mkdirSync(path.join(box, 'series', d), { recursive: true });
  assert.deepEqual(episodeDirs(), ['ep2-toy', 'episode7']);
  assert.deepEqual(publishState('ep2-toy').episodes, ['ep2-toy', 'episode7']);

  // ролик на выпуск: мастер, а у фильма из частей (папки master/ нет) одобренный монтаж; неодобренный монтаж не в счёт
  const file = { name: 'toy-montage.mp4', size: 3 * 1024 ** 3 };
  assert.deepEqual(releaseVideo({ name: 'toy.mp4', size: 1024 ** 3 }, null), { video: { name: 'toy.mp4', size: 1024 ** 3 }, text: 'мастер: toy.mp4, 1.00 ГБ' });
  assert.deepEqual(releaseVideo(null, null), { video: null, text: 'мастера в master/ ещё нет' });
  assert.deepEqual(releaseVideo(null, { approved: true, state: 'approved', draft: file }), { video: file, text: 'ролик на выпуск: одобренный монтаж toy-montage.mp4, 3.00 ГБ' });
  assert.deepEqual(releaseVideo(null, { approved: false, state: 'waiting', stateRu: 'монтаж ждёт решения', draft: file }), { video: null, text: 'мастера в master/ ещё нет; монтаж toy-montage.mp4 не в счёт: монтаж ждёт решения' });
  // в списке: монтаж без одобренной анимации (собран рано) выпуск держит, строка называет причину
  fs.writeFileSync(path.join(ep, 'edit', 'toy-montage.mp4'), 'x');
  st = publishState('toy');
  assert.ok(st.checks.some((c) => c.group === 'Видео' && c.ok === false && /toy-montage\.mp4 не в счёт/.test(c.text)), JSON.stringify(st.checks.filter((c) => c.group === 'Видео')));
  // строка «Проверка монтажа»: итог montage_check.py годится только для этого самого ролика (размер и время файла)
  const mfile = path.join(ep, 'edit', 'toy-montage.mp4'), mst = fs.statSync(mfile);
  const resFile = path.join(process.env.STUDIO_DATA_DIR, 'montage-check', 'toy.json');
  const row = () => publishState('toy').checks.find((c) => c.group === 'Проверка монтажа');
  assert.equal(montageCheckRow('ep2-toy'), null, 'нет ролика монтажа: строки нет');
  assert.ok(row().ok === false && row().warn === true && /не проверен: python studio\/tools\/montage_check\.py toy/.test(row().text), 'не проверен: совет с командой, выпуск не держит');
  fs.mkdirSync(path.dirname(resFile), { recursive: true });
  const res = { film: 'toy', ok: true, problems: [], notes: ['картинка стоит дольше 1,5 с, мест 2: 0:10 (1.8 с), 0:40 (2.0 с)'], facts: { lufs: -14.1, peak: -1.2, chapters: 9, tracks: 7 }, size: mst.size, mtime: mst.mtimeMs / 1000 };
  fs.writeFileSync(resFile, JSON.stringify(res));
  assert.ok(row().ok === true && !row().warn && /проверен, чисто: громкость -14\.1 LUFS, пик -1\.2 dBFS/.test(row().text) && /картинка стоит/.test(row().text), row().text);
  fs.writeFileSync(resFile, JSON.stringify({ ...res, ok: false, problems: ['громкость -11.2 LUFS, нужна -14', 'тишина дольше 1 с, мест 1: 3:05 (1.4 с)'] }));
  assert.ok(row().ok === false && !row().warn && /нашла проблемы \(2\): громкость -11\.2 LUFS/.test(row().text), 'проблемы держат выпуск');
  fs.writeFileSync(resFile, JSON.stringify({ ...res, size: mst.size + 5 }));
  assert.ok(row().warn === true && /от прежней сборки ролика/.test(row().text), 'итог другой сборки не годится');
  console.log('publish_music_test: 17 случаев прошли');
} finally {
  fs.rmSync(box, { recursive: true, force: true });
}
