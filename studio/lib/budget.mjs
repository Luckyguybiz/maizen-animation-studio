// Бюджет (решение владельца 25.11.2026: без лишних дублей и рендеров). Сводка заказов ElevenLabs по журналу ворот
// (studio/tools/eleven_gate.py пишет studio/data/budget/eleven.jsonl, лимиты в studio/budget.json). Показ: вкладка
// «Эпизод», блок «Бюджет»; GET /api/budget. Сводка `python studio/tools/eleven_gate.py status` считает то же самое.
import fs from 'node:fs';
import path from 'node:path';
import { DATA, STUDIO, readJson } from './common.mjs';

const JOURNAL = path.join(DATA, 'budget', 'eleven.jsonl');
const rows = () => { try { return fs.readFileSync(JOURNAL, 'utf8').split('\n').filter(Boolean).map((l) => { try { return JSON.parse(l); } catch { return null; } }).filter(Boolean); } catch { return []; } };
const localDay = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;

export function budgetState() {
  const cfg = readJson(path.join(STUDIO, 'budget.json'), null)?.eleven || null;
  const all = rows(), today = localDay();
  const paid = all.filter((r) => !r.cached && !r.refused && !r.failed);
  const byFilm = {};
  for (const r of paid) { const f = (byFilm[r.film || '?'] ||= { orders: 0, chars: 0, rerolls: 0 }); f.orders++; f.chars += Number(r.chars) || 0; if (r.reroll) f.rerolls++; }
  return {
    eleven: {
      limits: cfg ? { models: cfg.models, takesPerLine: cfg.takesPerLine, charsPerOrder: cfg.charsPerOrder, charsPerDay: cfg.charsPerDay, needsApprovedAnimation: !!cfg.needsApprovedAnimation } : null,
      orders: paid.length, chars: paid.reduce((s, r) => s + (Number(r.chars) || 0), 0),
      today: paid.filter((r) => String(r.time || '').startsWith(today)).reduce((s, r) => s + (Number(r.chars) || 0), 0),
      cached: all.filter((r) => r.cached).length, saved: all.filter((r) => r.cached).reduce((s, r) => s + (Number(r.saved) || 0), 0),
      refused: all.filter((r) => r.refused).slice(-5).reverse().map((r) => ({ time: r.time, tool: r.tool, film: r.film, why: r.refused })),
      byFilm, journal: fs.existsSync(JOURNAL),
    },
  };
}
