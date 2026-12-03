// A beat of a script with its fix (fix/<scene>.json, { beat index: { ... } }). The fields of the fix take the beat's place,
// but `acts` and `set` are merged hero by hero: a fix that changes the acts of one hero leaves the others as the script
// has them. Before 4 Dec 2026 a fix's `acts` took the place of all the acts of its beat, silently (the coordinator, from
// the beach's animator: video 6 m09 lost the guard's waking, fright and walk and the sister's walk; video 8 v08 the
// sister's face). To take the acts of a hero away, the fix names it with an empty list: { "acts": { "SIS": [] } }.

/** the beat with its fix; `note(text)` hears which heroes' acts of the beat the fix left (a fix that named only some) */
export function withFix(b0, fx, note) {
  const f = fx ?? {}, out = { ...b0, ...f };
  if (process.env.FIX_MERGE === 'whole') return out;   // (the merge of before 4 Dec 2026: a fix's acts take all the beat's)
  for (const k of ['acts', 'set']) {
    const a = b0?.[k], b = f[k];
    if (!a || !b || typeof a !== 'object' || typeof b !== 'object' || Array.isArray(a) || Array.isArray(b)) continue;
    // (a fix that names every hero of the beat stays as it is, its order too: the plan of before to the byte)
    const kept = Object.keys(a).filter((h) => !(h in b));
    if (!kept.length) continue;
    out[k] = { ...a, ...b };
    if (note) note(`fix.${k} правит ${Object.keys(b).join(', ') || 'никого'}; ${kept.join(', ')} такта оставлены как в сценарии`);
  }
  return out;
}
