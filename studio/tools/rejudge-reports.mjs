// Пересуд сохранённых отчётов критика по нынешним правилам (lib/critic.mjs), без модели и видеокарты.
//
//   node studio/tools/rejudge-reports.mjs [--dry]
//
// Зачем: правила сверки меняются (ложные «ошибки» становятся сомнениями), а отчёты на диске сделаны по старым и до
// нового рендера показывали бы устаревшие ошибки в студии и в `ai.mjs report`. Описания кадров модели уже сохранены в
// поле see каждого плана, поэтому решение пересчитывается кодом.
// Меняется только в сторону смягчения: «ошибка» остаётся ошибкой, только если её подтверждают и нынешние правила;
// сомнения и чистые планы не трогаются (в see нет дефектов картинки, по нему новое сомнение не вывести).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import * as C from '../lib/critic.mjs';

const STUDIO = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const ROOT = path.join(STUDIO, 'data', 'ai', 'critic');
const dry = process.argv.includes('--dry');

function reports(dir, out = []) {
  for (const d of fs.readdirSync(dir, { withFileTypes: true })) {
    if (d.isDirectory()) { if (d.name !== 'frames') reports(path.join(dir, d.name), out); }
    else if (d.name.endsWith('.json')) out.push(path.join(dir, d.name));
  }
  return out;
}
/** описания персонажей из строки see: «(внешность; поза; лицо: ...; размер)», перед скобкой бывает «похож на ID» */
const charsOf = (see) => [...String(see || '').split('. ')[0].matchAll(/\(([^;()]*);([^;()]*);\s*лицо: ([^;()]*);\s*([^)]*)\)/g)]
  .map((m) => ({ look: m[1].trim(), pose: m[2].trim(), face: m[3].trim(), size: m[4].trim() }));

let files = 0, changed = 0, down = 0, kept = 0, skipped = 0;
for (const file of reports(ROOT)) {
  let r; try { r = JSON.parse(fs.readFileSync(file, 'utf8')); } catch { continue; }
  if (r.kind === 'lines' || !Array.isArray(r.items) || !r.video) continue;
  files++;
  const bad = r.items.filter((x) => x.verdict === 'problem');
  if (!bad.length) continue;
  let plan = null;
  try { plan = C.loadPlan(r.video, r.plan); } catch { /* ролика или плана уже нет */ }
  if (!plan?.shots) { skipped++; console.log(`пропуск (нет плана): ${path.relative(ROOT, file)}`); continue; }
  let touched = false;
  for (const it of bad) {
    const sh = plan.shots.find((s) => s.n === it.shot);
    const chars = charsOf(it.see);
    if (!sh || !chars.length) { kept++; continue; }
    const w = C.intentFor(plan, sh, sh.dur * 0.6);
    const v = C.judge([{ shot: it.shot, label: `план ${it.shot}`, intent: w.text, want: w.want }], [{ chars, defects: '', effects: '', place: '' }], plan)[0];
    if (v.verdict === 'problem') { kept++; continue; }
    it.verdict = 'unsure';
    if (v.issue) { it.issue = v.issue; it.fix = v.fix || it.fix; }
    it.rejudged = new Date().toISOString();
    down++; touched = true;
  }
  if (!touched) continue;
  changed++;
  r.summary = { problem: r.items.filter((x) => x.verdict === 'problem').length, unsure: r.items.filter((x) => x.verdict === 'unsure').length, ok: r.items.filter((x) => x.verdict === 'ok').length };
  // текст отчёта (его печатает ai.mjs report) собирается заново из планов
  const verdicts = r.items.map((x) => ({ frame: { shot: x.shot, label: `план ${x.shot}`, t: x.t, intent: x.intent }, verdict: x.verdict, see: x.see, issue: x.issue, fix: x.fix }));
  const title = String(r.text || '').split('\n')[0].replace(/^==\s*/, '') || path.basename(r.video);
  r.text = `${C.formatReport(title, verdicts).text}\n(пересужено по правилам от ${new Date().toISOString().slice(0, 10)}: ложные ошибки стали сомнениями)`;
  if (!dry) fs.writeFileSync(file, JSON.stringify(r, null, 1));
  console.log(`${path.relative(ROOT, file)}: ошибок ${r.summary.problem}, сомнений ${r.summary.unsure}`);
}
console.log(`отчётов ${files}, изменено ${changed}${dry ? ' (проба, файлы не тронуты)' : ''}: ошибок стало сомнениями ${down}, ошибок подтверждено ${kept}, без плана ${skipped}`);
