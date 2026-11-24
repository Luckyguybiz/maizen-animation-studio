#!/usr/bin/env node
// Одобрение черновика владельцем (порядок: черновик -> одобрение владельца в студии -> чистовой 4K).
//   node studio/bin/review.mjs status [--ep episode1] [--json]   что нарисовано и что решил владелец
//   node studio/bin/review.mjs gate [--ep episode1] [--print P]  код 0: чистовой можно; код 6: нельзя (и почему)
//   node studio/bin/review.mjs owner-said --ep episode1 --quote "слова владельца из чата"
//        одобрение, данное владельцем словами в чате, а не кнопкой: цитата обязательна и видна в студии.
//        Агент сам себе одобрение не ставит; без слов владельца эта команда не применяется.
// Одобряет владелец кнопкой «Одобрить черновик» на вкладке «Эпизод». Подробно: studio/README.md, раздел «Черновик и одобрение».
import { parseArgv, api } from '../lib/common.mjs';
import { filmReview, decide } from '../lib/review.mjs';

const a = parseArgv(process.argv.slice(2), ['json', 'help']);
const [cmd] = a._;
const ep = typeof a.ep === 'string' ? a.ep : 'episode1';

function tell(r) {
  if (!r) return `${ep}: плана фильма (render/film.json) нет`;
  const out = [`${ep}: ${r.stateRu} (план ${r.print})`];
  if (r.draft) out.push(`  черновик: ${r.draft.name}, ${new Date(r.draft.mtime).toLocaleString('ru-RU')}${r.draftFresh ? ', по текущему плану' : `, по старому плану ${r.draft.source || '?'}`}`);
  if (r.pieces.length) out.push(`  кусков черновика: ${r.pieces.length}`);
  if (r.record) out.push(`  решение: ${r.record.status === 'approved' ? 'одобрено' : 'нужны правки'} ${new Date(r.record.time).toLocaleString('ru-RU')} (${r.record.by}${r.record.quote ? `: «${r.record.quote}»` : ''}) по плану ${r.record.source}${r.staleApproval ? ', план с тех пор изменён' : ''}`);
  return out.join('\n');
}

if (!cmd || a.help) {
  console.log('node studio/bin/review.mjs status|gate [--ep episode1] [--json]\nnode studio/bin/review.mjs owner-said --ep episode1 --quote "слова владельца"');
  process.exitCode = cmd ? 0 : 2;
} else if (cmd === 'status') {
  const r = filmReview(ep);
  console.log(a.json ? JSON.stringify(r, null, 1) : tell(r));
} else if (cmd === 'gate') {
  const r = filmReview(ep);
  // --print: the print the caller is about to draw (render-film.py) must be the approved one
  const want = typeof a.print === 'string' ? a.print : null;
  if (r?.approved && want && want !== r.print) { console.error(`чистовой 4K не начат: рисуется отпечаток ${want}, одобрен ${r.print}`); process.exitCode = 6; }
  else if (r?.approved) { console.log(`чистовой можно: черновик плана ${r.print} одобрен (${r.record.by}, ${new Date(r.record.time).toLocaleString('ru-RU')})`); process.exitCode = 0; }
  else {
    console.error(`чистовой 4K не начат: владелец ещё не одобрил черновик текущего плана.\n${tell(r)}\n` +
      'Порядок: черновик (python series/tools/render-film.py --quality draft) -> владелец смотрит его на вкладке «Эпизод» и жмёт «Одобрить черновик» -> чистовой.');
    process.exitCode = 6;
  }
} else if (cmd === 'owner-said') {
  const quote = typeof a.quote === 'string' ? a.quote.trim() : '';
  if (quote.length < 3) { console.error('нужна цитата владельца: --quote "..."'); process.exitCode = 2; }
  else {
    let r;
    try { r = (await api('POST', '/api/review', { ep, action: 'approve', by: 'owner-chat', quote })).review; }
    catch (e) { if (e.http) { console.error(e.message); process.exitCode = 1; } else r = decide(ep, 'approve', { by: 'owner-chat', quote }); }
    if (r) console.log(tell(r));
  }
} else { console.error(`нет команды ${cmd}`); process.exitCode = 2; }
