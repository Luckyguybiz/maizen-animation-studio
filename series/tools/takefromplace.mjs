// A hero takes a thing of the place: the thing leaves the place when it comes into the hand. Before 4 Dec 2026 `hold`
// only put a thing into the hand from the start of the beat, and the same thing kept lying where it lay (the coordinator,
// from the beach's animator: video 3 s18, Baby JJ ran to the cake on the blanket with a cake already in his hand, and the
// cake stayed on the blanket while he carried it away; render-blocky --check `lost cake ... двоится`).
//
// takeFromPlace(plan) goes through the shots of a staged plan. The first shot in which a hero holds a thing of a kind
// that also lies in the place within `reach` studs of where the hero comes during that shot is the shot of the take:
// the thing in the hand starts (t0) and the thing of the place ends (t1) at the moment the hero comes within reach,
// and the thing of the place is gone from the shots after it. A hero who holds a thing from a shot before, or who
// never comes near the same kind in the place, brought it from elsewhere: nothing changes.
// Times of a walk without `dur` are the engine's (core/src/motion.ts GAIT: walk 8, run 15 studs a second, by the size).

const GAIT = { walk: 8, run: 15 };
const r3 = (v) => Math.round(v * 1000) / 1000;
const near = (a, b, d) => Math.hypot(a[0] - b[0], a[1] - b[1]) < d;

/** where the hero is (x, z) at time t of the shot: its place, then its walks in order (even pace along each way) */
function pathOf(actor, size) {
  const start = [actor.place?.[0] ?? 0, actor.place?.[1] ?? 0];
  const legs = [];
  let from = start;
  for (const x of [...(actor.act ?? [])].filter((x) => Array.isArray(x.walk) && x.walk.length).sort((p, q) => (p.t ?? 0) - (q.t ?? 0))) {
    const pts = [from, ...x.walk.map((p) => [p[0], p[1]])];
    let L = 0;
    for (let i = 1; i < pts.length; i++) L += Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]);
    const dur = typeof x.dur === 'number' && x.dur > 0 ? x.dur : L / ((GAIT[x.gait] ?? GAIT.walk) * size || 1);
    legs.push({ t0: x.t ?? 0, dur, pts, L });
    from = pts[pts.length - 1];
  }
  return (t) => {
    let at = start;
    for (const g of legs) {
      if (t < g.t0) return at;
      const f = g.dur > 0 ? Math.min(1, (t - g.t0) / g.dur) : 1;
      let left = f * g.L;
      at = g.pts[g.pts.length - 1];
      for (let i = 1; i < g.pts.length; i++) {
        const a = g.pts[i - 1], b = g.pts[i], d = Math.hypot(b[0] - a[0], b[1] - a[1]);
        if (left <= d) { const k = d > 0 ? left / d : 1; at = [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]; break; }
        left -= d;
      }
      if (f < 1) return at;
    }
    return at;
  };
}

/** changes `plan` in place; `note(text)` hears each take. Returns the takes. */
export function takeFromPlace(plan, { reach = 3.5, fps = plan.fps ?? 30, note } = {}) {
  const takes = [], gone = [];
  let heldBefore = new Set();
  plan.shots.forEach((s, k) => {
    // the things taken in a shot before are no longer in the place
    if (gone.length && s.props) s.props = s.props.filter((p) => p.to || !gone.some((g) => g.kind === p.kind && near(g.at, [p.at[0], p.at[2]], 0.5)));
    const heldNow = new Set();
    for (const [id, a] of Object.entries(s.actors ?? {})) {
      if (id === 'CAM' || !a || !Array.isArray(a.props)) continue;
      const size = plan.cast?.[id]?.scale ?? 1;
      let where;
      for (const pr of a.props) {
        if (!pr?.kind) continue;
        const key = `${id}|${pr.kind}`;
        heldNow.add(key);
        if (heldBefore.has(key) || pr.t0 !== undefined) continue;
        const lying = (s.props ?? []).map((p, n) => ({ p, n })).filter(({ p }) => p.kind === pr.kind && !p.to && Array.isArray(p.at) && !(p.t0 > 0));
        if (!lying.length) continue;
        where ??= pathOf(a, size);
        let hit = null;
        for (let f = 0; f <= Math.round(s.dur * fps) && !hit; f++) {
          const t = f / fps, me = where(t);
          const q = lying.find(({ p }) => near(me, [p.at[0], p.at[2]], reach * Math.max(0.6, size)));
          if (q) hit = { t, q };
        }
        if (!hit) continue;
        const t = r3(hit.t), place = hit.q.p;
        // (the things of the place are often one object shared by the shots of a scene: this shot gets its own copy)
        if (t > 0.02) { pr.t0 = t; s.props = s.props.map((p) => (p === place ? { ...p, t1: Math.min(p.t1 ?? Infinity, t) } : p)); } else s.props = s.props.filter((p) => p !== place);
        gone.push({ kind: pr.kind, at: [place.at[0], place.at[2]] });
        takes.push({ shot: k + 1, who: id, kind: pr.kind, t, at: [place.at[0], place.at[2]] });
        note?.(`план ${k + 1}: ${id} берёт ${pr.kind} с места (${place.at[0]}, ${place.at[2]}) на ${t.toFixed(2)} с: в руке с этой секунды, на месте до неё`);
      }
    }
    heldBefore = heldNow;
  });
  return takes;
}
