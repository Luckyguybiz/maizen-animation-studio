// Проверка кадров на OpenAI до владельца (координатор 26.11.2026, ключ и согласие владельца: «меньше правок»).
// Каждый кадр листа сцены уходит в модель с картинкой (detail high); ответ — найденные ошибки по классам. Видеокарту не
// занимает. В запросе только кадр и подсказка: ни имён, ни названия проекта. Ключ берётся из окружения (OPENAI_API_KEY)
// или из переменной пользователя в реестре (HKCU\Environment: процессы, запущенные раньше, её не видят); ключ никуда не
// пишется: ни в файлы, ни в журналы, ни в ответы.
// Проба координатора на 10 кадрах правок владельца (gpt-6.2-sol): нашла 8 из 10, одна ложная тревога; ~3 с и ~2,8 тыс.
// токенов на кадр.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { DATA, readJson, writeJsonAtomic } from './common.mjs';
import { machineConfig } from './machine.mjs';

/**
 * Проверка кадров моделью OpenAI включена? Решение владельца 26.11.2026: OpenAI больше не используем (кредиты кончились,
 * пополнять не будет). Флаг: studio/machine.json, models.openai (по умолчанию false). Пока он выключен:
 * - студия в OpenAI не ходит совсем: ни листы, ни раскадровка, ни повтор раз в 30 минут;
 * - в «Ждёт тебя» нет «Пополнить счёт OpenAI»;
 * - листы не пишут «модель не смотрела», и сдачу это не держит: проверяют глаза аниматора и правила движка.
 * Код, отчёты *.ai.json и замеры точности оставлены; включить снова — "openai": true.
 */
export function openaiEnabled() { try { return machineConfig().models.openai === true; } catch { return false; } }
export const OFF_WHY = 'проверка кадров моделью OpenAI выключена (решение владельца 26.11.2026; флаг studio/machine.json, models.openai)';

// OpenAI отказал совсем (кончились кредиты на счёте владельца, 26.11.2026 ~09:20): отметка на 30 минут, пока она стоит,
// студия модель не зовёт, а листы показывают «модель не смотрела» с причиной (пополнить счёт может только владелец)
const DOWN = path.join(DATA, 'ai', 'openai-down.json');
export function openaiDown() { if (!openaiEnabled()) return null; const d = readJson(DOWN, null); return d && Date.now() - Date.parse(d.at) < 30 * 60000 ? d : null; }
function markDown(why) { try { fs.mkdirSync(path.dirname(DOWN), { recursive: true }); writeJsonAtomic(DOWN, { at: new Date().toISOString(), why }); } catch { /* отметка не обязательна */ } }

// модель по замеру на 80 кадрах правок владельца и менеджера (studio/tools/oai-measure.mjs, 26.11.2026): gpt-6.2-astra
// поймала 64% при 1,4 находки на кадр, gpt-6.2-sol 63% при 1,5, gpt-5.5 51%
export const MODEL = process.env.MAIZEN_OAI_MODEL || 'gpt-6.2-astra';
// классы модели -> классы листа кадров (lib/sheets.mjs CHECKS)
export const TO_CHECK = { grip: 'grip', float: 'float', faces: 'faces', fore: 'heads', boring: 'empty', pose: 'action', skin: 'look' };
export const PROMPT = `You review one still frame of a blocky Minecraft-style 3D cartoon (characters are Minecraft player models). Check it like a strict animation director. Defect classes:
grip - a held item must sit in the character's fist at the end of the arm (not floating beside the arm, not stuck in the middle of the arm, not oversized);
float - characters, mobs and objects must stand on the ground, sand, a block or sit in water; nothing hovers in the air (cartoon effects such as sweat drops, hearts, exclamation or question marks, stars, crosses, notes and speech icons float by design, and so do flying creatures such as bats, birds, bees, ghosts and the phantom: never report them);
faces - characters who act or talk should show their faces to the camera, not only backs or flat side views;
fore - no body, head or object near the camera covering a big part of the frame;
boring - nothing happens, characters just stand, empty or unreadable composition;
pose - broken pose (lying when should crawl, sitting without legs, twisted body);
skin - texture artifacts on the skin (black stripes on face or eyes, holes).
Answer ONLY JSON: {"ok": true|false, "issues": [{"class": "...", "what": "short, concrete, in Russian"}]}. Report only defects you can actually see.`;

let cachedKey;
/** ключ OpenAI или null (не печатать, не писать) */
export function apiKey() {
  if (cachedKey !== undefined) return cachedKey;
  cachedKey = process.env.OPENAI_API_KEY || null;
  if (!cachedKey && process.platform === 'win32') {
    try {
      const out = execFileSync('reg', ['query', 'HKCU\\Environment', '/v', 'OPENAI_API_KEY'], { encoding: 'utf8', windowsHide: true, stdio: ['ignore', 'pipe', 'ignore'] });
      const m = /OPENAI_API_KEY\s+REG_(?:EXPAND_)?SZ\s+(\S+)/.exec(out);
      cachedKey = m ? m[1] : null;
    } catch { cachedKey = null; }
  }
  return cachedKey;
}

/** один кадр: { issues: [{ class, what, check }], ok, tokens, sec } или { error } */
export async function lookFrame(file, { model = MODEL, key = apiKey(), timeoutMs = 90000 } = {}) {
  if (!key) return { error: 'нет ключа OpenAI (OPENAI_API_KEY)' };
  const b64 = fs.readFileSync(file).toString('base64');
  const body = { model, messages: [{ role: 'user', content: [{ type: 'text', text: PROMPT }, { type: 'image_url', image_url: { url: `data:image/jpeg;base64,${b64}`, detail: 'high' } }] }] };
  const t0 = Date.now();
  for (let attempt = 0; attempt < 3; attempt++) {
    try {
      const r = await fetch('https://api.openai.com/v1/chat/completions', { method: 'POST', headers: { Authorization: `Bearer ${key}`, 'Content-Type': 'application/json' }, body: JSON.stringify(body), signal: AbortSignal.timeout(timeoutMs) });
      const j = await r.json().catch(() => ({}));
      if (r.status === 429 && (j.error?.code === 'credit_balance_exhausted' || j.error?.type === 'insufficient_quota')) {
        const why = 'у OpenAI кончились кредиты (пополнить счёт может владелец)';
        markDown(why);
        return { error: why, fatal: true };
      }
      if (r.status === 429 || r.status >= 500) { await new Promise((res) => setTimeout(res, 2000 * (attempt + 1))); continue; }
      if (!r.ok) return { error: `OpenAI ${r.status}: ${String(j.error?.message || '').slice(0, 160)}` };
      const txt = String(j.choices?.[0]?.message?.content || '');
      const m = /\{[\s\S]*\}/.exec(txt);
      let parsed = null;
      try { parsed = m ? JSON.parse(m[0]) : null; } catch { parsed = null; }
      if (!parsed) return { error: `ответ модели не разобран: ${txt.slice(0, 120)}`, tokens: j.usage?.total_tokens || 0, sec: (Date.now() - t0) / 1000 };
      const issues = (Array.isArray(parsed.issues) ? parsed.issues : []).filter((x) => x && TO_CHECK[x.class]).map((x) => ({ class: x.class, check: TO_CHECK[x.class], what: String(x.what || '').slice(0, 300) }));
      return { ok: !issues.length, issues, tokens: j.usage?.total_tokens || 0, sec: (Date.now() - t0) / 1000 };
    } catch (e) {
      if (attempt === 2) return { error: `OpenAI: ${e.name === 'TimeoutError' ? 'нет ответа' : e.message}` };
      await new Promise((res) => setTimeout(res, 2000 * (attempt + 1)));
    }
  }
  return { error: 'OpenAI: занято, три попытки' };
}

/** много кадров параллельно (по parallel за раз): [{ ...item, ...ответ }] в том же порядке */
export async function lookMany(items, { parallel = 8, model = MODEL } = {}) {
  if (!openaiEnabled()) return items.map((x) => ({ ...x, error: OFF_WHY, fatal: true, off: true }));   // выключено: ни одного запроса
  const out = new Array(items.length);
  let next = 0, fatal = openaiDown();
  // отказ совсем (кредиты): остальные кадры не отправляются, у них та же причина
  const worker = async () => { for (;;) { const i = next++; if (i >= items.length) return; if (fatal) { out[i] = { ...items[i], error: fatal.why, fatal: true }; continue; } const r = await lookFrame(items[i].file, { model }); if (r.fatal) fatal = { why: r.error }; out[i] = { ...items[i], ...r }; } };
  await Promise.all(Array.from({ length: Math.min(parallel, items.length) }, worker));
  return out;
}
