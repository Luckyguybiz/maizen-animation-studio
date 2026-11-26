#!/usr/bin/env node
// Замер проверки кадров моделью OpenAI (lib/oaicheck.mjs) на наших правках: кадр правки владельца или менеджера
// (studio/data/frames/<id>-*.jpg) и её класс (разметка заметок, soft) -> нашла ли модель ошибку того же класса.
// Итог: доля пойманных по классам и всего, сколько находок на кадр (шум), секунды и токены; пишется в
// studio/data/ai-measure/<модель>.json, его показывает вкладка «Скорость».
//   node studio/tools/oai-measure.mjs [--model gpt-6.2-sol] [--limit 80]
// Ложные тревоги считаются на кадрах сцен, которые владелец одобрил (их пока нет: тогда «—»).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { lookMany, MODEL } from '../lib/oaicheck.mjs';

const STUDIO = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const DATA = process.env.STUDIO_DATA_DIR ? path.resolve(process.env.STUDIO_DATA_DIR) : path.join(STUDIO, 'data');
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const model = arg('--model', MODEL), limit = Number(arg('--limit', 80));
// класс правки (разметка заметок) -> классы модели, любой из которых считается попаданием
const WANT = { held: ['grip'], float: ['float'], skin: ['skin'], camera: ['faces', 'fore'], gaze: ['faces'], frozen: ['boring', 'pose'] };

const raw = JSON.parse(fs.readFileSync(path.join(DATA, 'notes.json'), 'utf8'));
const notes = (Array.isArray(raw) ? raw : raw.notes || []).filter((n) => n.author === 'owner' || n.author === 'manager');
const frames = fs.readdirSync(path.join(DATA, 'frames'));
const items = [];
for (const n of notes) {
  const cls = n.soft?.cls || n.soft?.guess?.cls;
  if (!WANT[cls]) continue;
  const f = frames.find((x) => x.startsWith(`${n.id}-`) && /\.(jpe?g|png)$/i.test(x));
  if (!f) continue;
  items.push({ id: n.id, cls, file: path.join(DATA, 'frames', f) });
}
const pick = items.slice(-limit);
const t0 = Date.now();
const res = await lookMany(pick, { model });
const by = {};
let caught = 0, done = 0, issues = 0, tokens = 0, errors = 0;
for (const r of res) {
  if (r.error) { errors++; continue; }
  done++; tokens += r.tokens || 0; issues += r.issues.length;
  const hit = r.issues.some((i) => WANT[r.cls].includes(i.class));
  if (hit) caught++;
  const b = (by[r.cls] ||= { n: 0, caught: 0, missed: [] });
  b.n++; if (hit) b.caught++; else b.missed.push(r.id);
}
const out = { model, at: new Date().toISOString(), frames: pick.length, answered: done, errors, caught, recall: done ? Math.round((100 * caught) / done) : null, issuesPerFrame: done ? Math.round((issues / done) * 10) / 10 : null, falseAlarms: null, sec: Math.round((Date.now() - t0) / 1000), tokens, byClass: by };
fs.mkdirSync(path.join(DATA, 'ai-measure'), { recursive: true });
fs.writeFileSync(path.join(DATA, 'ai-measure', `${model}.json`), JSON.stringify(out, null, 1));
console.log(`${model}: поймано ${caught} из ${done} (${out.recall}%), находок на кадр ${out.issuesPerFrame}, без ответа ${errors}, ${out.sec} с, токенов ${tokens}`);
for (const [k, v] of Object.entries(by)) console.log(`  ${k.padEnd(7)} ${v.caught}/${v.n}${v.missed.length ? `  пропущены #${v.missed.slice(0, 8).join(', #')}` : ''}`);
