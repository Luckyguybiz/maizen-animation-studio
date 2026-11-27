// «Не речь» в тексте реплики: один список (studio/not-speech.json) у ворот заказа (Python) и у ворот голосов студии
// (JavaScript), и обе стороны читают его одинаково.
//   node studio/tools/not_speech_test.mjs
// Заметки #180 и #184: «Zzz» голос прочёл буквами, «ACHOO» не похож на чих; правили на монтаже. Реплика находится до
// заказа, звук тела ставится звуком игры. Проба: вердикт по образцам, равенство Python и JavaScript по образцам и по
// всем репликам фильмов студии (только чтение), список реплик без дубля у выдуманного фильма.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const SAMPLES = [
  ['Zzz... so sleepy... Zzz...', 'храп буквами (Zzz)'],
  ['zZzZ', 'храп буквами (Zzz)'],
  ['Ah... ah... ACHOO!', 'чих (ACHOO)'],
  ['Aaachoooo!!', 'чих (ACHOO)'],
  ['Snrk... what? Who is there?', 'храп звукоподражанием'],
  ['Honk-shoo... mimimi...', 'храп звукоподражанием'],
  ['Хррп... хрр-пш...', 'храп звукоподражанием'],
  ['*yawns* Good morning!', 'ремарка в звёздочках'],
  ['Snore... snore...', 'храп словом вместо речи (snore)'],
  ['Sneeze!', 'чих словом вместо речи (sneeze)'],
  // речь: слова про сон и чих во фразе, пицца, жужжание без повтора z, обычные реплики
  ['He is snoring again! Wake him up!', null],
  ["Don't sneeze on the cake!", null],
  ['Pizza and jazz, my favorite!', null],
  ['Wow, that buzz is loud.', null],
  ['Ooooh, cake! Even better!', null],
  ['Что ты сказал? Привет!', null],
  ['I DO! I DO! I DO!', null],
];
// песочница до загрузки модулей студии: папки фильмов и данных читаются при загрузке
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'notspeech-'));
process.env.STUDIO_SERIES_DIR = path.join(dir, 'series');
process.env.STUDIO_DATA_DIR = path.join(dir, 'data');
const { notSpeech, speechTextMisses, tellSpeechText } = await import('../lib/speechtext.mjs');

try {
  for (const [text, why] of SAMPLES) assert.equal(notSpeech(text)?.why ?? null, why, `«${text}»`);
  assert.match(notSpeech('Zzz...').sound, /mob\/fox\/sleep/, 'храпу назван звук игры');
  assert.match(notSpeech('ACHOO!').sound, /mob\/panda/, 'чиху назван звук игры');
  assert.equal(notSpeech('*whispers* hi').sound, null, 'ремарка: постановка, звука нет');

  // Python (ворота заказа) и JavaScript (студия) читают список одинаково: образцы и все реплики настоящих фильмов
  const real = [];
  const series = path.join(HERE, '..', '..', 'series');
  for (const film of ['episode1', 'ep2-beach']) {
    const plans = [];
    const one = path.join(series, film, 'render', 'film.json');
    if (fs.existsSync(one)) plans.push(one);
    else { try { for (const d of fs.readdirSync(path.join(series, film, 'scenes'))) { const f = path.join(series, film, 'scenes', d, 'plan.json'); if (fs.existsSync(f)) plans.push(f); } } catch { /* фильма нет на этой машине */ } }
    for (const f of plans) { try { for (const l of JSON.parse(fs.readFileSync(f, 'utf8')).lines || []) if (typeof l?.text === 'string' && l.text.trim()) real.push(l.text); } catch { /* */ } }
  }
  const texts = [...SAMPLES.map((x) => x[0]), ...new Set(real)];
  const file = path.join(dir, 'texts.json');
  fs.writeFileSync(file, JSON.stringify(texts));
  const py = 'import sys, json, importlib\nsys.path.insert(0, sys.argv[1])\ng = importlib.import_module("eleven_gate")\nprint(json.dumps([bool(g.text_check(t)[0]) for t in json.load(open(sys.argv[2], encoding="utf-8"))]))';
  const said = JSON.parse(execFileSync('python', ['-c', py, HERE, file], { encoding: 'utf8', env: { ...process.env, PYTHONIOENCODING: 'utf-8' }, maxBuffer: 1 << 24 }).trim().split(/\r?\n/).pop());
  const differ = texts.filter((t, i) => !!notSpeech(t) !== said[i]);
  assert.deepEqual(differ, [], 'Python и JavaScript расходятся на этих текстах');
  const flagged = [...new Set(real)].filter((t) => notSpeech(t));

  // фильм: только реплики без дубля идут в список ворот (озвученную не закажут); --all показывает и их
  const scenes = path.join(dir, 'series', 'toy', 'scenes');
  fs.mkdirSync(path.join(scenes, 'p1'), { recursive: true });
  fs.mkdirSync(path.join(scenes, 'p2'), { recursive: true });
  fs.writeFileSync(path.join(scenes, 'film-list.txt'), "file 'series/toy/scenes/p1/p1.mp4'\nfile 'series/toy/scenes/p2/p2.mp4'\n");
  const take = path.join(dir, 'take.wav');
  fs.writeFileSync(take, 'x');
  fs.writeFileSync(path.join(scenes, 'p1', 'plan.json'), JSON.stringify({ lines: [{ who: 'JJ', t: 1, text: 'Zzz... so sleepy...', voice: take }, { who: 'MIK', t: 3, text: 'Wake up, JJ!' }] }));
  fs.writeFileSync(path.join(scenes, 'p2', 'plan.json'), JSON.stringify({ lines: [{ who: 'JJ', t: 1, text: 'Ah... ah... ACHOO!' }, { who: 'MIK', t: 2, text: 'Bless you!' }] }));
  assert.deepEqual(speechTextMisses('toy').map((m) => [m.scene, m.who, m.why]), [['p2', 'JJ', 'чих (ACHOO)']], 'реплика с дублем в список ворот не идёт');
  assert.deepEqual(speechTextMisses('toy', { all: true }).map((m) => [m.scene, m.voiced]), [['p1', true], ['p2', false]]);
  assert.deepEqual(speechTextMisses('toy', { scenes: ['p1'] }), [], 'ворота одной сцены: только её реплики');
  assert.match(tellSpeechText(speechTextMisses('toy')), /p2 JJ: «Ah\.\.\. ah\.\.\. ACHOO!»: чих \(ACHOO\) «ACHOO»; вместо текста чих звуком игры/);
  console.log(`not_speech_test: прошёл; образцов ${SAMPLES.length}, реплик настоящих фильмов ${new Set(real).size} (с «не речью» ${flagged.length}), Python и JavaScript согласны`);
} finally { fs.rmSync(dir, { recursive: true, force: true }); }
