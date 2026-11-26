// Episode 1, a rehearsal of the fit by takes in memory: every scene of the script is built by the stager itself
// (stagekit.buildScene) with the takes as they are and with made-up v4 takes for every line, and the staging is
// compared by the studio's own beatStaging/stagingDiff. Nothing is written: no plan, no wanted.json, no review.
//   node ep1-fitsim.mjs [fill|all]     fill: only the lines without a take get one; all: every JJ, Mikey and sister line
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { pathToFileURL } from 'node:url';
const ROOT = 'E:/Манйкрафт Анимации Майзен', EP = path.join(ROOT, 'series/episode1'), mode = process.argv[2] ?? 'all';
const kit = await import(pathToFileURL(path.join(ROOT, 'series/tools/stagekit.mjs')).href);
const { beatStaging, stagingDiff } = await import(pathToFileURL(path.join(ROOT, 'studio/lib/review.mjs')).href);
const J = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));
const takes = J(path.join(EP, 'voice/takes.json'));
// the pace of the v4 takes there are (JJ and Mikey, 25.11): seconds = a + b * letters, least squares
const v4 = [...Object.values(J(path.join(EP, 'voice/v4-jj.json'))), ...Object.values(J(path.join(EP, 'voice/v4-mikey.json')))].map((v) => [v.text.length, v.seconds]);
const n = v4.length, sx = v4.reduce((s, p) => s + p[0], 0), sy = v4.reduce((s, p) => s + p[1], 0), sxx = v4.reduce((s, p) => s + p[0] * p[0], 0), sxy = v4.reduce((s, p) => s + p[0] * p[1], 0);
const b = (n * sxy - sx * sy) / (n * sxx - sx * sx), a = (sy - b * sx) / n;
const jitter = (key) => 0.85 + (parseInt(crypto.createHash('sha1').update(key).digest('hex').slice(0, 6), 16) / 0xffffff) * 0.3;
const fake = (key, text) => ({ file: Object.values(takes)[0].file, seconds: Math.round(Math.max(0.45, (a + b * text.length) * jitter(key)) * 1000) / 1000, alignment: null, sim: true });
console.log(`темп v4 по ${n} дублям: ${a.toFixed(2)} с + ${b.toFixed(3)} с на букву (${(1 / b).toFixed(1)} буквы в секунду); прогон: ${mode}`);
const whole = (p) => ({ shot0: 1, shot1: p.shots.length, t0: 0, t1: p.shots.reduce((t, s) => t + s.dur, 0) + 1, beatOf: p._beatOf });
const dir = path.join(EP, 'script'), rows = [];
let repro = 0, total = 0;
for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.txt')).sort()) {
  for (const sc of kit.parseScript(fs.readFileSync(path.join(dir, f), 'utf8'), path.join(dir, f))) {
    total++;
    const diskFile = path.join(EP, 'scenes', sc.id, 'plan.json'), diskText = fs.existsSync(diskFile) ? fs.readFileSync(diskFile, 'utf8') : null, disk = diskText ? JSON.parse(diskText) : null;
    let A;
    try { A = kit.buildScene(sc, takes); } catch (e) { rows.push({ id: sc.id, err: `сборка с нынешними дублями: ${e.message.slice(0, 160)}` }); continue; }
    const same = diskText !== null && JSON.stringify(A.plan, null, 1) === diskText;
    if (same) repro++;
    // every line of the scene by its key: a build with no takes lists them all as wanted
    const every = kit.buildScene(sc, {}).wanted, sim = { ...takes };
    for (const w of every) {
      if (w.voice === 'villager') continue;
      if (mode === 'all' || !takes[w.key]) sim[w.key] = fake(w.key, w.text);
    }
    let B;
    try { B = kit.buildScene(sc, sim); } catch (e) { rows.push({ id: sc.id, same, err: `сборка с дублями: ${e.message.slice(0, 160)}` }); continue; }
    const base = disk ?? A.plan, d = (p) => p.shots.reduce((t, s) => t + s.dur, 0);
    rows.push({ id: sc.id, same, diskVsA: disk ? stagingDiff(beatStaging(disk, whole(disk)), beatStaging(A.plan, whole(A.plan))) : ['плана сцены нет на диске'], diff: stagingDiff(beatStaging(base, whole(base)), beatStaging(B.plan, whole(B.plan))),
      shots: [base.shots.length, B.plan.shots.length], dur: [d(base), d(B.plan)], lines: B.plan.lines.length, noTakeNow: A.wanted.length, noTakeSim: B.wanted.filter((w) => w.voice !== 'villager').length, beats: new Set(B.plan._beatOf ?? []).size, hasBeatOf: Array.isArray(base._beatOf) && base._beatOf.length === base.shots.length });
  }
}
const ok = rows.filter((r) => !r.err && !r.diff.length), bad = rows.filter((r) => r.err || r.diff.length);
console.log(`сцен сценария ${total}; план на диске совпадает со сборкой stagekit из сценария и правок: ${repro} из ${total}`);
for (const r of rows.filter((x) => !x.err && !x.same)) console.log(`  не воспроизводится: ${r.id}${r.diskVsA.length ? `; постановка диска и сборки разная: ${r.diskVsA.join('; ')}` : ' (постановка та же, отличаются длины или мелочи)'}`);
console.log(`подгонка: постановка та же у ${ok.length} сцен из ${rows.length}, отличается у ${bad.length}`);
for (const r of bad) console.log(`  ${r.id}: ${r.err ?? r.diff.join('; ')}${r.shots ? ` (планов ${r.shots[0]} -> ${r.shots[1]})` : ''}`);
const sum = (k, i) => rows.filter((r) => !r.err).reduce((s, r) => s + r[k][i], 0);
console.log(`планов ${sum('shots', 0)} -> ${sum('shots', 1)}; длина сцен сценария ${(sum('dur', 0) / 60).toFixed(2)} -> ${(sum('dur', 1) / 60).toFixed(2)} мин; реплик ${rows.reduce((s, r) => s + (r.lines ?? 0), 0)}; без дубля сейчас ${rows.reduce((s, r) => s + (r.noTakeNow ?? 0), 0)}, в прогоне ${rows.reduce((s, r) => s + (r.noTakeSim ?? 0), 0)}`);
console.log(`сцен без карты битов (_beatOf): ${rows.filter((r) => !r.err && !r.hasBeatOf).map((r) => r.id).join(', ') || 'нет'}`);
const grew = rows.filter((r) => !r.err && r.shots[1] !== r.shots[0]).map((r) => `${r.id} ${r.shots[0]}->${r.shots[1]}`);
console.log(`число планов меняется в ${grew.length} сценах: ${grew.slice(0, 30).join(', ')}`);
// (WHY=<scene>: the beat that differs, both sides, and the scene's fixes)
if (process.env.WHY) {
  for (const f of fs.readdirSync(dir).filter((x) => x.endsWith('.txt')).sort()) for (const sc of kit.parseScript(fs.readFileSync(path.join(dir, f), 'utf8'), path.join(dir, f))) {
    if (sc.id !== process.env.WHY) continue;
    const disk = J(path.join(EP, 'scenes', sc.id, 'plan.json')), sim = { ...takes };
    for (const w of kit.buildScene(sc, {}).wanted) if (w.voice !== 'villager' && (mode === 'all' || !takes[w.key])) sim[w.key] = fake(w.key, w.text);
    const B = kit.buildScene(sc, sim).plan, x = beatStaging(disk, whole(disk)), y = beatStaging(B, whole(B));
    const bi = x.beats.findIndex((v, i) => JSON.stringify(v) !== JSON.stringify(y.beats[i]));
    console.log(`\n${sc.id}: бит ${bi + 1}\n  было : ${JSON.stringify(x.beats[bi])}\n  стало: ${JSON.stringify(y.beats[bi])}`);
    console.log('  _beatOf было :', JSON.stringify(disk._beatOf), '\n  _beatOf стало:', JSON.stringify(B._beatOf));
    const fx = path.join(EP, 'fix', `${sc.id}.json`);
    console.log('  правки сцены:', fs.existsSync(fx) ? fs.readFileSync(fx, 'utf8').replace(/\s+/g, ' ').slice(0, 1500) : 'нет');
  }
}
