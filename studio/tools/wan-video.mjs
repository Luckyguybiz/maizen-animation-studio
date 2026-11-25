#!/usr/bin/env node
// Ролик из текста (и, если нужно, из первой картинки) моделью Wan 2.2 TI2V-5B через ComfyUI.
//   node studio/tools/wan-video.mjs --prompt "..." --out D:/maizen-models/out/video/test.mp4
//        [--image first.png] [--width 832] [--height 480] [--frames 25] [--steps 20] [--cfg 5] [--seed 7] [--fps 24]
//        [--negative "..."] [--keep-server]
// Сам поднимает ComfyUI на 127.0.0.1:8188 (если не запущен), ставит задачу, ждёт кадры, собирает mp4 и гасит сервер.
// Запускать через очередь видеокарты: node studio/bin/gpu.mjs run --session ИМЯ --label "Wan: ..." --stage ai -- node studio/tools/wan-video.mjs ...
// Размеры кратны 32, число кадров вида 4n+1 (25, 49, 81). Родное разрешение модели 1280x704, на 8 ГБ начинай с 832x480.
import fs from 'node:fs';
import path from 'node:path';
import { spawn, execFileSync } from 'node:child_process';

const COMFY = 'D:/maizen-models/runtimes/ComfyUI';
const PY = path.join(COMFY, '.venv/Scripts/python.exe');
const URL = 'http://127.0.0.1:8188';
const a = {}; const argv = process.argv.slice(2);
for (let i = 0; i < argv.length; i++) if (argv[i].startsWith('--')) { const k = argv[i].slice(2); a[k] = argv[i + 1] && !argv[i + 1].startsWith('--') ? argv[++i] : true; }
if (!a.prompt || !a.out) { console.error('нужны --prompt и --out; остальное см. в начале файла'); process.exit(2); }
const num = (k, d) => (Number(a[k]) > 0 ? Number(a[k]) : d);
const W = Math.round(num('width', 832) / 32) * 32, H = Math.round(num('height', 480) / 32) * 32;
const FRAMES = Math.floor((num('frames', 25) - 1) / 4) * 4 + 1;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const say = (m) => console.error(`[wan] ${m}`);
const get = async (p) => { const r = await fetch(URL + p, { signal: AbortSignal.timeout(8000) }); if (!r.ok) throw new Error(`${p}: ${r.status}`); return r.json(); };
const up = async () => { try { await get('/system_stats'); return true; } catch { return false; } };

let server = null;
if (!(await up())) {
  const log = fs.openSync(path.join('D:/maizen-models/logs', 'comfyui.log'), 'a');
  server = spawn(PY, ['main.py', '--listen', '127.0.0.1', '--port', '8188', '--disable-auto-launch'], { cwd: COMFY, stdio: ['ignore', log, log], windowsHide: true, env: { ...process.env, HF_HOME: 'D:/maizen-models/.hf-home' } });
  say(`запускаю ComfyUI (pid ${server.pid}), журнал D:/maizen-models/logs/comfyui.log`);
  const t0 = Date.now();
  while (!(await up())) {
    if (server.exitCode != null) { console.error('ComfyUI не запустился, см. журнал'); process.exit(1); }
    if (Date.now() - t0 > 180000) { console.error('ComfyUI не ответил за 3 минуты'); server.kill(); process.exit(1); }
    await sleep(2000);
  }
  say(`ComfyUI готов за ${Math.round((Date.now() - t0) / 1000)} с`);
}
const stop = () => { if (server && !a['keep-server']) { try { execFileSync('taskkill', ['/PID', String(server.pid), '/T', '/F'], { stdio: 'ignore', windowsHide: true }); } catch { /* */ } } };

try {
  const prefix = `maizen/wan-${Date.now().toString(36)}`;
  const wf = {
    1: { class_type: 'UnetLoaderGGUF', inputs: { unet_name: 'Wan2.2-TI2V-5B-Q8_0.gguf' } },
    2: { class_type: 'CLIPLoaderGGUF', inputs: { clip_name: 'umt5-xxl-encoder-Q5_K_M.gguf', type: 'wan' } },
    3: { class_type: 'VAELoader', inputs: { vae_name: 'Wan2.2_VAE.safetensors' } },
    4: { class_type: 'CLIPTextEncode', inputs: { clip: ['2', 0], text: String(a.prompt) } },
    5: { class_type: 'CLIPTextEncode', inputs: { clip: ['2', 0], text: typeof a.negative === 'string' ? a.negative : 'blurry, low quality, distorted, watermark, text, static, jpeg artifacts, deformed' } },
    6: { class_type: 'Wan22ImageToVideoLatent', inputs: { vae: ['3', 0], width: W, height: H, length: FRAMES, batch_size: 1 } },
    7: { class_type: 'ModelSamplingSD3', inputs: { model: ['1', 0], shift: 8.0 } },
    8: { class_type: 'KSampler', inputs: { model: ['7', 0], positive: ['4', 0], negative: ['5', 0], latent_image: ['6', 0], seed: num('seed', 7), steps: num('steps', 20), cfg: num('cfg', 5), sampler_name: 'uni_pc', scheduler: 'simple', denoise: 1.0 } },
    9: { class_type: 'VAEDecode', inputs: { samples: ['8', 0], vae: ['3', 0] } },
    10: { class_type: 'SaveImage', inputs: { images: ['9', 0], filename_prefix: prefix } },
  };
  if (typeof a.image === 'string') {
    const name = `maizen-start-${Date.now().toString(36)}${path.extname(a.image) || '.png'}`;
    fs.mkdirSync(path.join(COMFY, 'input'), { recursive: true });
    fs.copyFileSync(a.image, path.join(COMFY, 'input', name));
    wf[11] = { class_type: 'LoadImage', inputs: { image: name } };
    wf[12] = { class_type: 'ImageScale', inputs: { image: ['11', 0], upscale_method: 'lanczos', width: W, height: H, crop: 'center' } };
    wf[6].inputs.start_image = ['12', 0];
  }
  const t0 = Date.now();
  const r = await fetch(URL + '/prompt', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ prompt: wf, client_id: 'maizen-studio' }) });
  const j = await r.json();
  if (!r.ok || !j.prompt_id) throw new Error(`ComfyUI не принял задачу: ${JSON.stringify(j).slice(0, 900)}`);
  say(`задача ${j.prompt_id}: ${W}x${H}, кадров ${FRAMES}, шагов ${num('steps', 20)}`);
  let hist = null, last = 0;
  for (;;) {
    await sleep(5000);
    const h = await get(`/history/${j.prompt_id}`).catch(() => ({}));
    if (h[j.prompt_id]) { hist = h[j.prompt_id]; break; }
    if (server && server.exitCode != null) throw new Error('ComfyUI упал во время работы, см. D:/maizen-models/logs/comfyui.log');
    if (Date.now() - last > 60000) { say(`идёт ${Math.round((Date.now() - t0) / 1000)} с`); last = Date.now(); }
  }
  if (hist.status?.status_str !== 'success') throw new Error(`ComfyUI: ${JSON.stringify(hist.status).slice(0, 1200)}`);
  const images = Object.values(hist.outputs || {}).flatMap((o) => o.images || []);
  if (!images.length) throw new Error('кадров на выходе нет');
  const dir = path.join(COMFY, 'output', images[0].subfolder || '');
  const stem = images[0].filename.replace(/_\d+_\.png$/, '');
  const pattern = path.join(dir, `${stem}_%05d_.png`);
  fs.mkdirSync(path.dirname(path.resolve(a.out)), { recursive: true });
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(num('fps', 24)), '-start_number', '1', '-i', pattern, '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17', path.resolve(a.out)], { windowsHide: true });
  for (const im of images) fs.rmSync(path.join(COMFY, 'output', im.subfolder || '', im.filename), { force: true });
  const sec = Math.round((Date.now() - t0) / 1000);
  say(`готово за ${sec} с: ${images.length} кадров -> ${path.resolve(a.out)}`);
  console.log(JSON.stringify({ out: path.resolve(a.out), frames: images.length, width: W, height: H, seconds: sec }));
} catch (e) {
  console.error(`wan: ${e.message}`);
  process.exitCode = 1;
} finally {
  stop();
}
