// Правка к устаревшей сборке (список инженера 26.11.2026, п. 15, Р15: 47 правок из 289 написаны к версии, которая уже
// была перерисована). Сайт проверки шлёт с правкой, что смотрел автор: { video: id ролика, url: адрес загруженной версии
// с ?v=<время файла> }. Студия сверяет его с нынешними роликами сайта (server.mjs siteHeavy): у этого ролика есть версия
// новее или ролик сцены этого места (часть фильма) перерисован после него — правка написана к прежней версии; к сцене
// после неё исправлены правки — они названы. Тогда правка помнит это (note.seen) и студия отвечает автору под правкой:
// посмотрите новую версию. Правка остаётся в работе: студия не решает за автора, что исправлено.
const STALE_MS = 2000;

/** время версии из адреса ролика (/files/...?v=<мс>); null — не известно */
export function versionOf(url) {
  const m = /[?&]v=(\d{9,})/.exec(String(url || ''));
  return m ? Number(m[1]) : null;
}

const fixedAt = (n) => (n.history || []).filter((e) => e && (e.status === 'fixed' || e.status === 'verified')).map((e) => Date.parse(e.time)).filter(Number.isFinite).pop() ?? null;

/**
 * Что автор смотрел и устарело ли оно. seen: { video, url } от сайта; scene: сцена правки; videos: ролики сайта
 * ({ id, kind, url, updated }); notes: все правки (для «после неё исправлены»). Возвращает { video, url, at, old,
 * redrawn, fixed: [id], pending } или null (сайт не прислал, что смотрел).
 */
export function seenCheck({ seen, scene, videos = [], notes = [], self = null }) {
  if (!seen || typeof seen !== 'object') return null;
  const video = typeof seen.video === 'string' ? seen.video.slice(0, 160) : '';
  const url = typeof seen.url === 'string' && seen.url.startsWith('/files/') ? seen.url.slice(0, 500) : '';
  const watched = versionOf(url);
  if (!video || !watched) return null;
  let newer = null, what = null;
  // ролик сцены этого места новее того, что смотрел автор (часть пляжа перерисована после сборки фильма): время сцены
  if (scene && scene !== video) {
    const sv = videos.find((v) => v.kind === 'scene' && v.id === scene);
    const at = sv ? Date.parse(sv.updated) : NaN;
    if (at > watched + STALE_MS) { newer = at; what = 'scene'; }
  }
  // та же запись ролика, только новее (кусок черновика перерисован, сборка пересобрана)
  const cur = videos.find((v) => v.id === video);
  const curAt = cur ? Date.parse(cur.updated) : NaN;
  if (!newer && cur && cur.url !== url && curAt > watched + STALE_MS) { newer = curAt; what = video === scene ? 'scene' : 'video'; }
  // правки этой сцены, исправленные после версии, которую смотрел автор: fixed — до новой перерисовки (они в новой
  // версии), later — после неё (новый ролик с ними ещё рисуется)
  const after = scene ? notes.filter((n) => n && n.scene === scene && String(n.id) !== String(self ?? '') && (fixedAt(n) ?? 0) > watched) : [];
  const fixed = newer ? after.filter((n) => fixedAt(n) <= newer).map((n) => n.id).slice(-8) : [];
  const later = after.filter((n) => fixedAt(n) > (newer ?? watched)).map((n) => n.id).slice(-8);
  return {
    video, url, at: new Date(watched).toISOString(),
    ...(newer ? { old: true, redrawn: new Date(newer).toISOString(), what } : {}),
    ...(fixed.length ? { fixed } : {}),
    ...(later.length ? { later } : {}),
    ...(!newer && later.length ? { pending: true } : {}),
  };
}

const hhmm = (iso) => { const d = new Date(iso); return Number.isFinite(d.getTime()) ? d.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }) : '?'; };

/** ответ студии автору под правкой; null — версия была свежая */
export function seenReply(s, notes = []) {
  if (!s || (!s.old && !s.pending)) return null;
  const words = (ids) => (ids || []).map((id) => { const n = notes.find((x) => String(x.id) === String(id)); return n ? `#${id} «${String(n.text || '').replace(/\s+/g, ' ').slice(0, 50)}»` : `#${id}`; }).join(', ');
  const later = s.later?.length ? `; ещё исправлены ${words(s.later)}, ролик с ними рисуется` : '';
  if (s.old) {
    return `Вы смотрели версию от ${hhmm(s.at)}, а ${s.what === 'video' ? 'этот ролик уже перерисован' : 'эта сцена уже перерисована'} в ${hhmm(s.redrawn)}${s.fixed?.length ? `; в новой версии исправлены правки ${words(s.fixed)}` : ''}${later}. Посмотрите новую версию: если это всё ещё нужно исправить, правка остаётся в работе; если уже исправлено, отметьте её проверенной.`;
  }
  return `После версии, которую вы смотрели (${hhmm(s.at)}), к этой сцене уже исправлены правки ${words(s.later)}; новый ролик ещё рисуется. Если правка о том же, дождитесь новой версии; если о другом, она остаётся в работе.`;
}

/** пометка для списка правок аниматора (notes.mjs list) */
export function seenTag(n) {
  const s = n?.seen;
  if (!s) return '';
  if (s.old) return ` [к прежней версии: ${s.what === 'video' ? 'ролик' : 'сцена'} перерисован${s.what === 'video' ? '' : 'а'} ${hhmm(s.redrawn)}, сначала проверь в новой]`;
  if (s.pending) return ` [после той версии исправлены ${(s.later || []).map((x) => `#${x}`).join(', ')}: проверь, не о том же ли]`;
  return '';
}
