// Одобренная анимация: что fix.mjs может менять в правке бита, не меняя постановку.
//
// Аниматор эпизода 1, 27.11.2026: после дублей fix.mjs сменил объектив первого плана бита (s17c, бит 0: medium → full,
// проба 11), и `review.mjs fit` отказал: «постановка изменилась». Постановка бита для одобрения это первый план бита:
// на ком камера, рецепт объектива (cam.rig), свет, герои (поза, лицо, место, реквизит): studio/lib/review.mjs,
// beatStaging. Сторона камеры (az), второй ракурс длинной реплики (cut) и жизнь героев (wake) в неё не входят.
// Поэтому, пока у фильма стоит решение «одобрено», правка бита меняет только сторону камеры, а всё остальное в ней
// остаётся: свой объектив бита, замороженное решение правила лиц (lensRule, lensFor: stagekit.mjs --freeze-lens),
// второй ракурс, жизнь. Раньше новая проба собирала правку заново и теряла lensRule: правило лиц решало иначе.
//
//   node --test series/tools/fix-keep.test.mjs

/** стороны камеры из таблицы проб: пробы без своего объектива, по порядку */
export const azOf = (tries) => tries.filter((t) => t.lens === undefined).map((t) => t.az);

/** стороны камеры, которые у бита уже были: нынешняя и пробы до его _try (у бита без своего объектива _try идёт по тем же сторонам) */
export function triedAz(f, AZ) {
  return new Set([...(f?.az !== undefined ? [f.az] : []), ...(f?.lens === undefined && (f?._try ?? -1) >= 0 ? AZ.slice(0, f._try + 1) : [])]);
}

/** следующая сторона камеры бита; undefined: стороны кончились */
export const nextAz = (tried, AZ) => AZ.find((a) => !tried.has(a));

/** Малые шаги от одобренной стороны идут первыми, таблица потом (аниматор эпизода 1, 27.11.2026: кадр меньше уходит от
 *  того, что видел владелец; s17b: руками -55 при одобренной -65, а таблица дала -90). Сначала сама одобренная сторона
 *  (бит мог уйти с неё раньше), потом на 10 и на 20 градусов в обе стороны. */
export const NUDGES = [0, 10, -10, 20, -20];
const wrap = (a) => { const x = (((a + 180) % 360) + 360) % 360 - 180; return x === -180 ? 180 : x; };
/** порядок сторон бита: шаги от одобренной стороны, потом стороны таблицы; без одобренной стороны одна таблица */
export function azOrder(base, AZ) {
  return [...new Set([...(Number.isFinite(base) ? NUDGES.map((d) => wrap(base + d)) : []), ...AZ])];
}
/** одобренная сторона камеры бита: первый план бита в копии одобренного плана фильма; undefined: копии, сцены или стороны нет */
export function approvedAz(approved, id, b) {
  const sc = approved?._scenes?.find((x) => x.id === id);
  const i = Array.isArray(sc?.beatOf) ? sc.beatOf.indexOf(Number(b)) : -1;
  const az = i < 0 ? undefined : approved.shots?.[sc.shot0 - 1 + i]?.cam?.az;
  return Number.isFinite(az) ? az : undefined;
}

/** правка бита с другой стороной камеры: всё остальное остаётся (объектив, lensRule, lensFor, cut, wake, where, doors);
 *  заметка прохода --crowd говорила про прежнюю сторону и убирается; у бита без своего объектива _try идёт дальше */
export function keepTry(f, az, AZ) {
  const { crowd: _old, ...rest } = f ?? { _try: -1 };
  return { ...rest, az, ...(rest.lens === undefined && AZ.includes(az) ? { _try: AZ.indexOf(az) } : {}) };
}

/** постановка собранной сцены против одобренного плана фильма (копия одобренного: studio/data/review-snap/<фильм>/film.json);
 *  review: { beatStaging, stagingDiff } из studio/lib/review.mjs. [] та же; null: сверить не с чем */
export function sceneStagingDiff(review, approved, id, plan) {
  const sc = approved?._scenes?.find((x) => x.id === id);
  if (!sc || !review) return null;
  const now = { shot0: 1, shot1: plan.shots.length, beatOf: plan._beatOf, t0: 0, t1: Infinity };
  return review.stagingDiff(review.beatStaging(approved, sc), review.beatStaging(plan, now));
}
