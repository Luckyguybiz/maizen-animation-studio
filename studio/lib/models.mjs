// Локальные модели (studio/models.json, их ведёт bin/ai.mjs): что скачано, что сейчас в памяти. Только чтение.
// Готовность считается так же, как в ai.mjs (файлы serve или папка модели без недокачанных частей).
import fs from 'node:fs';
import path from 'node:path';
import { STUDIO, DATA, readJson } from './common.mjs';

const REG_FILE = path.join(STUDIO, 'models.json');
let cache = null;

function alive(pid) { if (!pid) return false; try { process.kill(Number(pid), 0); return true; } catch (e) { return e.code === 'EPERM'; } }

function readyOf(root, m) {
  const dir = path.join(root, m.path || '');
  if (m.serve) {
    const ok = (s) => s?.model && fs.existsSync(path.join(dir, s.model)) && (!s.mmproj || fs.existsSync(path.join(dir, s.mmproj)));
    return ok(m.serve) || ok(m.serve.alt);
  }
  if (Array.isArray(m.paths)) return m.paths.every((p) => readyOf(root, { path: p }));
  try {
    if (!fs.existsSync(dir)) return false;
    const inc = path.join(dir, '.cache', 'huggingface', 'download');
    const partial = fs.existsSync(inc) && fs.readdirSync(inc, { recursive: true }).some((f) => String(f).endsWith('.incomplete'));
    // свой загрузчик (tools/fetch_hf.py) пишет в <файл>.part и переименовывает в конце: пока такой файл есть, модель не готова
    const parts = fs.readdirSync(dir, { recursive: true }).some((f) => String(f).endsWith('.part'));
    return fs.readdirSync(dir).some((f) => !f.startsWith('.')) && !partial && !parts;
  } catch { return false; }
}

export function modelsState() {
  const st = (() => { try { return fs.statSync(REG_FILE).mtimeMs; } catch { return 0; } })();
  if (cache && cache.st === st && Date.now() - cache.at < 30000) return withRunning(cache.body);
  const reg = readJson(REG_FILE, null);
  if (!reg) return { exists: false, models: [], running: null };
  const root = reg.root || 'D:\\maizen-models';
  const models = (reg.models || []).map((m) => ({
    id: m.id, role: m.role || '', sizeGB: m.sizeGB ?? null, license: m.license || '', runtime: m.runtime || '',
    serve: m.serve ? { vision: !!m.serve.vision, needVram: m.serve.needVram ?? null, ctx: m.serve.ctx ?? null } : null,
    ready: readyOf(root, m),
  }));
  const body = { exists: true, root, models, todo: Array.isArray(reg.todo) ? reg.todo.length : 0 };
  cache = { st, at: Date.now(), body };
  return withRunning(body);
}

function withRunning(body) {
  const s = readJson(path.join(DATA, 'ai-server.json'), null);
  const running = s && alive(s.pid) ? { id: s.id, pid: s.pid, url: s.url, started: s.started, lastUsed: s.lastUsed || null } : null;
  return { ...body, running };
}
