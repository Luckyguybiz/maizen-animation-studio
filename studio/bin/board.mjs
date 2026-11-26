#!/usr/bin/env node
// Раскадровка до полного рендера (lib/board.mjs): кадр из середины каждого плана сцены без ролика, лист раскадровки,
// проверка кадров моделью. Аниматор правит план до рендера. Студия делает её сама после правки плана (сервер);
// руками — так:
//   node studio/bin/board.mjs make --scene ep2-beach/x05 [--three] [--no-ai]   (--three: три кадра на план)
//   node studio/bin/board.mjs show --scene ep2-beach/x05                       где лист и что нашла модель
//   node studio/bin/board.mjs status --film ep2-beach
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync, execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { parseArgv, sendEvent, sessionName, writeJsonAtomic } from '../lib/common.mjs';
import * as B from '../lib/board.mjs';
import { openaiEnabled, OFF_WHY } from '../lib/oaicheck.mjs';

const STUDIO = path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const ENGINE = path.join(path.dirname(STUDIO), 'sancho-engine');
const a = parseArgv(process.argv.slice(2), ['three', 'no-ai', 'help', 'json']);
const cmd = a._[0];
const say = (s) => process.stdout.write(`${s}\n`);
const key = typeof a.scene === 'string' ? a.scene : '';

/** находки модели по планам: одна строка на план и класс */
function findingsText(ai) {
  const seen = new Map();
  for (const x of ai?.findings || []) { const k = `${x.check}|${x.shot}`; if (!seen.has(k)) seen.set(k, x); }
  const by = {};
  for (const x of [...seen.values()].sort((p, q) => p.shot - q.shot)) (by[x.check] ||= []).push(`план ${x.shot}: ${x.what}`);
  return by;
}

/** кадры раскадровки в модель (lib/oaicheck.mjs), отчёт <сцена>.ai.json по отпечатку плана раскадровки */
async function aiStep(meta) {
  const f = B.boardFiles(key);
  const { lookMany, MODEL } = await import('../lib/oaicheck.mjs');
  const t1 = Date.now();
  const res = await lookMany(meta.frames.filter((x) => fs.existsSync(path.join(f.frames, x.file))).map((x) => ({ ...x, file: path.join(f.frames, x.file) })));
  const findings = [], errors = [];
  for (const x of res) { if (x.error) errors.push(`план ${x.shot}: ${x.error}`); else for (const i of x.issues) findings.push({ shot: x.shot, film: x.film, check: i.check, class: i.class, what: i.what }); }
  writeJsonAtomic(f.ai, { key, sig: meta.sig, model: MODEL, at: new Date().toISOString(), frames: res.length, sec: Math.round((Date.now() - t1) / 100) / 10, findings, errors });
  const by = findingsText({ findings });
  say(`  модель ${MODEL}: находок ${findings.length}${errors.length ? `, без ответа ${errors.length}` : ''}${Object.keys(by).length ? `: ${Object.entries(by).map(([k, l]) => `${k} ${l.length}`).join(', ')}` : ''}`);
}

async function make() {
  const tg = B.boardTarget(key, { three: !!a.three });
  if (!tg) { console.error(`нет сцены ${key} (план не найден)`); return 2; }
  const f = B.boardFiles(key), tmp = path.join(f.dir, `.${tg.id}-${process.pid}`);
  fs.mkdirSync(tmp, { recursive: true });
  const t0 = Date.now();
  try {
    // кадры движком через очередь видеокарты (короткая задача: секунды на кадр); 1920x1080: модель ловит больше, чем на 960x540
    const r = spawnSync(process.execPath, [path.join(STUDIO, 'bin', 'gpu.mjs'), 'run', '--session', sessionName(a.session) || 'Студия: раскадровка', '--label', `раскадровка ${key} (${tg.at.length} кадров)`, '--stage', 'board', '--scene', key, '--no-progress', '--',
      process.execPath, 'packages/backends/own/tools/render-blocky.ts', tg.plan, path.join(tmp, 'none.mp4'), '--lib', tg.lib, '--stills', tmp, '--at', tg.at.join(','), '--size', '1920x1080'],
    { cwd: ENGINE, encoding: 'utf8', windowsHide: true, timeout: 30 * 60000, maxBuffer: 32 * 1024 * 1024, env: { ...process.env, NODE_NO_WARNINGS: '1' } });
    const pngs = tg.at.map((m) => path.join(tmp, `t${m.toFixed(2).replace('.', '_')}.png`));
    const got = pngs.filter((p) => fs.existsSync(p));
    if (r.status !== 0 || !got.length) { console.error(`${key}: кадры не нарисованы (код ${r.status}): ${`${r.stdout || ''}${r.stderr || ''}`.trim().split('\n').slice(-2).join(' / ').slice(0, 300)}`); return r.status === 8 ? 8 : 1; }
    // кадры для модели и листа: jpg рядом с листом (прежние убираются)
    fs.rmSync(f.frames, { recursive: true, force: true });
    fs.mkdirSync(f.frames, { recursive: true });
    const frames = [];
    tg.shots.forEach((s, i) => {
      if (!fs.existsSync(pngs[i])) return;
      const name = `p${String(s.n).padStart(3, '0')}-${Math.round(s.q * 100)}.jpg`;
      execFileSync('ffmpeg', ['-hide_banner', '-loglevel', 'error', '-y', '-i', pngs[i], '-q:v', '3', path.join(f.frames, name)], { windowsHide: true, stdio: 'ignore', timeout: 60000 });
      frames.push({ shot: s.n, film: s.film, t: s.t, file: name });
    });
    B.composeBoard({ ...tg, shots: tg.shots.filter((s, i) => fs.existsSync(pngs[i])) }, frames.map((x) => path.join(f.frames, x.file)));
    const meta = { key, title: tg.title, sig: tg.sig, three: !!a.three, made: new Date().toISOString(), shots: new Set(tg.shots.map((s) => s.n)).size, frames, sec: Math.round((Date.now() - t0) / 1000) };
    writeJsonAtomic(f.meta, meta);
    say(`${key}: раскадровка ${f.image} (${frames.length} кадров, ${meta.sec} с)`);
    if (!a['no-ai'] && openaiEnabled()) await aiStep(meta);
    await sendEvent({ stage: 'board', status: 'done', scene: key, session: sessionName(a.session) || 'Студия: раскадровка', message: `${key}: раскадровка по нынешнему плану (${frames.length} кадров, ${Math.round((Date.now() - t0) / 1000)} с): node studio/bin/board.mjs show --scene ${key}`, image: f.image, source: 'agent' }).catch(() => {});
  } finally { fs.rmSync(tmp, { recursive: true, force: true }); }
  return 0;
}

if (cmd === 'make' || cmd === 'ai') {
  // ошибка пишется в ленту: процесс студии без окна, иначе её никто не увидит
  let code;
  try {
    if (cmd === 'make') code = await make();
    else {
      const st = B.boardState(key);
      if (!st.meta) { console.error(`${key}: раскадровки нет: board.mjs make --scene ${key}`); code = 2; }
      else if (!openaiEnabled()) { console.log(OFF_WHY); code = 0; }   // выключено: прежний отчёт модели не перезаписывается
      else { await aiStep(st.meta); code = 0; }
    }
  } catch (e) {
    console.error(`${key}: ${e.message}`);
    await sendEvent({ stage: 'board', status: 'error', scene: key, session: sessionName(a.session) || 'Студия: раскадровка', message: `${key}: раскадровка не вышла: ${String(e.message).slice(0, 240)}`, source: 'agent' }).catch(() => {});
    code = 1;
  }
  process.exit(code);
}
if (cmd === 'show') {
  const st = B.boardState(key);
  say(`${key}: ${st.stateRu}`);
  if (st.meta) say(`лист: ${B.boardFiles(key).image} (${st.meta.frames.length} кадров, ${new Date(st.meta.made).toLocaleString('ru-RU')})`);
  if (st.ai) { const by = findingsText(st.ai); say(Object.keys(by).length ? Object.entries(by).map(([k, l]) => `  модель (${st.ai.model}), ${k}: ${l.join('; ')}`).join('\n') : '  модель ничего не нашла'); }
  else if (st.meta) say('  модель раскадровку ещё не смотрела');
  if (st.state !== 'fresh') say(`сделать: node studio/bin/board.mjs make --scene ${key}`);
  process.exit(0);
}
if (cmd === 'status') {
  const film = typeof a.film === 'string' ? a.film : '';
  const dir = path.join(path.dirname(STUDIO), 'series', film);
  let ids = [];
  const fp = path.join(dir, 'render', 'film.json');
  if (fs.existsSync(fp)) ids = (JSON.parse(fs.readFileSync(fp, 'utf8'))._scenes || []).map((s) => s.id);
  else try { ids = fs.readFileSync(path.join(dir, 'scenes', 'film-list.txt'), 'utf8').split(/\r?\n/).map((l) => /scenes[\\/]([^\\/]+)[\\/]/.exec(l)?.[1]).filter(Boolean); } catch { /* */ }
  for (const id of ids) { const st = B.boardState(`${film}/${id}`); say(`  ${id.padEnd(8)} ${st.stateRu}${st.ai ? `, находок модели ${st.ai.findings.length}` : ''}`); }
  process.exit(0);
}
say('node studio/bin/board.mjs make --scene F/S [--three] [--no-ai] | ai --scene F/S | show --scene F/S | status --film F');
process.exit(2);
