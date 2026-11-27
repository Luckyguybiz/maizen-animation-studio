// Выпуски первого экрана («Ждёт тебя», «Готовое», сайт проверки): шаг «Голоса» и текст под кнопками решения берутся из
// состояния фильма (studio/lib/releases.mjs: releasesBody).
//   node studio/tools/releases_voices_test.mjs
// Слово владельца 27.11.2026: «что мне нужно сейчас делать?». У пляжа шаг «Голоса» стоял «дальше», а под кнопками было
// «голоса заказываются сами», хотя дубль был у всех 325 реплик: после одобрения там сразу монтаж. Проба читает настоящие
// файлы (только читает) и сверяет слова выпуска с числом дублей по планам (review.mjs voicesState).
import assert from 'node:assert/strict';
import { releasesBody, waitingFor } from '../lib/releases.mjs';
import { voicesState } from '../lib/review.mjs';

const t0 = performance.now();
const rels = releasesBody({});
const ms = performance.now() - t0;
assert.ok(rels.length >= 2, 'в studio/releases.json два выпуска');
assert.deepEqual(rels.slice(0, 2).map((r) => [r.id, r.title]), [['ep2-beach', 'Видео 1: Пляж'], ['episode1', 'Видео 2: Свадьба']], 'названия владельца, пляж первым');
for (const r of rels) {
  const v = voicesState(r.id);
  const step = r.steps.find((x) => x.id === 'voices');
  const ready = v.lines > 0 && v.voiced >= v.lines;
  assert.deepEqual(r.voices, { lines: v.lines, voiced: v.voiced, ready }, r.id);
  if (ready) {
    assert.deepEqual([step.state, step.stateRu], ['done', `готовы, ${v.voiced} из ${v.lines}`], r.id);
    assert.ok(/монтаж соберётся сам, потом вы его посмотрите/.test(r.after.line) && !/заказыва/.test(r.after.line + r.after.notes), r.after.line);
  } else {
    if (v.voiced > 0) assert.ok(step.stateRu.endsWith(`${v.voiced} из ${v.lines}`) && step.state !== 'done', `${r.id}: ${step.stateRu}`);
    else assert.ok(['дальше', 'сейчас', 'сделано'].includes(step.stateRu), `${r.id}: ${step.stateRu}`);
    assert.ok(/голоса заказываются сами/.test(r.after.line) && /голоса заказываются сразу/.test(r.after.notes), r.after.line);
  }
  // остальные шаги говорят по-прежнему
  for (const x of r.steps.filter((s) => s.id !== 'voices')) assert.ok(['сделано', 'сейчас', 'дальше'].includes(x.stateRu), `${r.id} ${x.id}: ${x.stateRu}`);
  console.log(`${r.id}: «${r.title}», голоса ${v.voiced} из ${v.lines} → шаг «${step.stateRu}» (${step.state}); после одобрения: ${r.after.line.split(';')[0]}`);
}
// карточки «Ждёт тебя» называют выпуск его названием
for (const it of waitingFor(rels).items.filter((x) => x.ep)) assert.ok(it.title.includes(`«${rels.find((r) => r.id === it.ep).title}»`), it.title);
// черновик назван «черновик анимации»: владелец 27.11.2026 принял черновик пляжа за монтаж («не хватает звуков»)
for (const it of waitingFor(rels).items.filter((x) => x.kind === 'draft')) assert.ok(/^Черновик анимации «.+» — посмотреть картинку и одобрить$/.test(it.title), it.title);
console.log(`releases_voices_test: прошёл; выпуски считаются ${ms.toFixed(0)} мс`);
