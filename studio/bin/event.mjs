#!/usr/bin/env node
// Одно событие в живую ленту студии.
//   node studio/bin/event.mjs --session "Minecraft Maizen видео генератор" --stage render --scene scene1 --status progress --progress 0.42 --msg "кадр 500 из 1170" [--image PATH]
// Поля: --stage (обязательно), --session ИМЯ (сессия Claude; по умолчанию переменная MAIZEN_SESSION, иначе «без имени»),
// --status start|progress|done|error (по умолчанию progress), --scene, --shot,
// --progress (0.42, 42%, 500/1170), --msg (или текст без ключа), --image/--video/--audio PATH, --run ID.
// Сервер не отвечает: событие пишется прямо в studio/data/events.jsonl, студия покажет его при запуске.
import { sendEvent, parseArgv, sessionName } from '../lib/common.mjs';

const a = parseArgv(process.argv.slice(2), ['file', 'quiet', 'json', 'help']);
if (a.help || !a.stage) {
  console.log('node studio/bin/event.mjs --stage STAGE [--session NAME] [--status start|progress|done|error] [--scene ID] [--shot N] [--progress 0.42|42%|500/1170] [--msg TEXT] [--image PATH] [--video PATH] [--audio PATH] [--run ID]');
  process.exit(a.help ? 0 : 2);
}
const input = {
  stage: a.stage, session: sessionName(a.session), status: a.status || 'progress', scene: a.scene, shot: a.shot, progress: a.progress,
  message: a.msg ?? a.message ?? (a._.length ? a._.join(' ') : undefined),
  image: a.image, video: a.video, audio: a.audio, run: a.run, source: 'agent',
};
for (const k of Object.keys(input)) if (input[k] === undefined || input[k] === true) delete input[k];
input.stage = String(a.stage);
// сдача анимации только с проверенными листами кадров (lib/sheets.mjs): проверяет и сервер, здесь то же для записи в
// файл, когда сервер не отвечает
if (input.stage === 'animation' && input.status === 'done' && input.scene) {
  const S = await import('../lib/sheets.mjs');
  const key = String(input.scene);
  const g = key.includes('/') ? (() => { const sc = S.sceneOf(key); const st = sc && S.sceneState(sc); return { ok: st?.state === 'checked', why: st ? `${key}: ${st.stateRu}` : `нет сцены ${key}` }; })() : S.gate(key);
  if (!g.ok) {
    console.error(`сдача анимации не принята: ${g.why}
Листы кадров: node studio/bin/sheet.mjs status --film ${key.split('/')[0]}; снять: sheet.mjs make, посмотреть, записать: sheet.mjs check`);
    process.exit(6);
  }
}
try {
  const r = await sendEvent(input, { preferFile: !!a.file });
  if (a.json) console.log(JSON.stringify(r.event));
  else if (!a.quiet) {
    const e = r.event;
    const pct = e.progress != null ? ` ${Math.round(e.progress * 100)}%` : '';
    console.log(`событие ${r.via === 'api' ? 'в студии' : a.file ? 'записано в events.jsonl' : 'записано в events.jsonl (сервер не отвечает)'}: «${e.session || ''}» [${e.stage}${e.scene ? ' ' + e.scene : ''}] ${e.status}${pct}${e.message ? ': ' + e.message : ''}${e.imageUrl ? ' +картинка' : ''}${e.videoUrl ? ' +видео' : ''}${e.audioUrl ? ' +звук' : ''}`);
    for (const k of ['image', 'video', 'audio']) if (e[`${k}Missing`]) console.error(`нет файла: ${e[k]}`);
  }
} catch (e) {
  console.error(`событие не принято: ${e.message}`);
  process.exitCode = 1;
}
