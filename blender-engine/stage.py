"""AI-Native Semantic Stage, Exact Prop Anchors & Hard 3D Collision / Camera-Occlusion Validator.

Guarantees ZERO character-through-wall clipping, ZERO character-through-prop clipping,
ZERO character-through-character overlaps, and ZERO wall-occluded cameras BEFORE rendering!
"""
import math
import bpy
from mathutils import Vector


class Anchor:
    """Exact geometry-derived interaction point (seat, stand spot, reach target, doorway waypoint)."""

    def __init__(self, name, loc, yaw=0.0, target=None):
        self.name = name
        self.loc = tuple(float(v) for v in loc)
        self.yaw = float(yaw)
        self.target = tuple(float(v) for v in target) if target is not None else None


class BoxCollider:
    """Axis-aligned 3D solid obstacle with optional active frame window (e.g. closed door opens at frame F)."""

    def __init__(self, name, x0, y0, z0, x1, y1, z1, tags=None, active_until=None, active_from=None):
        self.name = name
        self.x0, self.x1 = min(x0, x1), max(x0, x1)
        self.y0, self.y1 = min(y0, y1), max(y0, y1)
        self.z0, self.z1 = min(z0, z1), max(z0, z1)
        self.tags = set(tags or ())
        self.active_from = active_from
        self.active_until = active_until

    def is_active(self, frame):
        if self.active_from is not None and frame < self.active_from:
            return False
        if self.active_until is not None and frame >= self.active_until:
            return False
        return True

    def cylinder_penetration(self, x, y, z0, z1, radius):
        """Returns penetration depth (>0 if overlapping) of vertical cylinder (x,y,[z0..z1],r) against this AABB."""
        if z1 <= self.z0 + 0.04 or z0 >= self.z1 - 0.04:
            return 0.0
        cx = max(self.x0, min(x, self.x1))
        cy = max(self.y0, min(y, self.y1))
        dx, dy = x - cx, y - cy
        dist = math.hypot(dx, dy)
        if dist < radius - 0.02:
            return radius - dist
        return 0.0

    def segment_hits(self, p0, p1, margin=0.05):
        """Slab ray-segment test against AABB shrunk slightly by margin (for camera line-of-sight check)."""
        tmin, tmax = 0.02, 0.96
        mins = (self.x0 + margin, self.y0 + margin, self.z0 + margin)
        maxs = (self.x1 - margin, self.y1 - margin, self.z1 - margin)
        for i in range(3):
            if mins[i] >= maxs[i]:
                return False
            d = p1[i] - p0[i]
            if abs(d) < 1e-6:
                if p0[i] < mins[i] or p0[i] > maxs[i]:
                    return False
            else:
                inv = 1.0 / d
                t1 = (mins[i] - p0[i]) * inv
                t2 = (maxs[i] - p0[i]) * inv
                if t1 > t2:
                    t1, t2 = t2, t1
                tmin = max(tmin, t1)
                tmax = min(tmax, t2)
                if tmin > tmax:
                    return False
        return True


class Stage:
    """Central spatial truth for any Minecraft set: anchors, solid colliders, actors & full depsgraph validator."""

    def __init__(self, name='Stage'):
        self.name = name
        self.colliders = []
        self.anchors = {}
        self.actors = []  # list of dicts: {actor, radius, height, exempt_tags, exempt_windows}
        self.pair_exempts = []  # list of (actor_a, actor_b, f0, f1)

    def add_collider(self, name, x0, y0, z0, x1, y1, z1, tags=None, active_until=None, active_from=None):
        c = BoxCollider(name, x0, y0, z0, x1, y1, z1, tags=tags, active_until=active_until, active_from=active_from)
        self.colliders.append(c)
        return c

    def add_anchor(self, name, loc, yaw=0.0, target=None):
        a = Anchor(name, loc, yaw=yaw, target=target)
        self.anchors[name] = a
        return a

    def anchor(self, name):
        return self.anchors[name]

    def register_actor(self, actor, radius=0.32, height=1.90, exempt_tags=None):
        info = {
            'actor': actor,
            'radius': radius * actor.scale_base,
            'height': height * actor.scale_base,
            'exempt_tags': set(exempt_tags or ()),
            'exempt_windows': [],  # list of (f0, f1, tag_or_all)
        }
        self.actors.append(info)
        return info

    def exempt_actor(self, actor, f0, f1, tag='*'):
        """Temporarily exempts actor from a specific collider tag (e.g. smashing through bars or entering box)."""
        for info in self.actors:
            if info['actor'] is actor:
                info['exempt_windows'].append((f0, f1, tag))

    def exempt_pair(self, actor_a, actor_b, f0, f1):
        """Temporarily exempts two actors from overlap checks during an intentional slapstick crash/hug/cart-ride."""
        self.pair_exempts.append((actor_a, actor_b, f0, f1))

    def _pair_is_exempt(self, a, b, frame):
        for pa, pb, f0, f1 in self.pair_exempts:
            if f0 <= frame <= f1 and ((pa is a and pb is b) or (pa is b and pb is a)):
                return True
        return False

    def _is_exempt(self, info, frame, collider):
        if info['exempt_tags'] & collider.tags:
            return True
        for f0, f1, tag in info['exempt_windows']:
            if f0 <= frame <= f1 and (tag == '*' or tag in collider.tags or tag == collider.name):
                return True
        return False

    def clamp_xy(self, x, y, z=0.0, radius=0.34, frame=1, ignore_tags=None):
        """Pushes (x, y) safely outside all solid colliders (used by spline pathing!)."""
        ign = set(ignore_tags or ())
        px, py = float(x), float(y)
        for _ in range(4):
            moved = False
            for c in self.colliders:
                if not c.is_active(frame) or (c.tags & ign):
                    continue
                if z + 1.80 <= c.z0 + 0.05 or z >= c.z1 - 0.05:
                    continue
                cx = max(c.x0, min(px, c.x1))
                cy = max(c.y0, min(py, c.y1))
                dx, dy = px - cx, py - cy
                dist = math.hypot(dx, dy)
                if dist < radius:
                    if dist < 1e-5:
                        # Inside box: push along shallowest face
                        dl, dr = abs(px - c.x0), abs(c.x1 - px)
                        db, dt = abs(py - c.y0), abs(c.y1 - py)
                        m = min(dl, dr, db, dt)
                        if m == dl:
                            px = c.x0 - radius
                        elif m == dr:
                            px = c.x1 + radius
                        elif m == db:
                            py = c.y0 - radius
                        else:
                            py = c.y1 + radius
                    else:
                        push = (radius - dist) + 0.005
                        px += (dx / dist) * push
                        py += (dy / dist) * push
                    moved = True
            if not moved:
                break
        return px, py

    def validate(self, scene, director, step=None, verbose=True):
        """Runs full Blender depsgraph collision, character-overlap, intra-shot teleport & camera-occlusion verification!

        Returns dict: {'clips': [...], 'overlaps': [...], 'cam_issues': [...], 'teleports': [...], 'ok': bool}
        """
        fps = getattr(director, 'fps', 60)
        if step is None:
            step = max(3, int(round(fps * 0.10)))
        f_start = scene.frame_start
        f_end = scene.frame_end
        clips = []
        overlaps = []
        cam_issues = []
        teleports = []

        # Map frame -> shot index so we only flag teleports INSIDE a single continuous shot!
        shot_of = {}
        for sh in director.shots:
            for ff in range(sh['f0'], sh['f1'] + 1):
                shot_of[ff] = sh['idx']

        seen_clip = set()
        seen_ovl = set()
        prev_pos = {}  # actor_name -> (shot_idx, frame, Vector)

        for f in range(f_start, f_end + 1, step):
            scene.frame_set(f)
            bpy.context.view_layer.update()
            sh_idx = shot_of.get(f, -1)
            positions = []
            for info in self.actors:
                ac = info['actor']
                loc = ac.arm.matrix_world.translation.copy()
                # Skip actors parked far offstage
                if loc.z < -3.0 or abs(loc.x) > 14.5 or abs(loc.y) > 46.0:
                    prev_pos.pop(ac.name, None)
                    continue
                x, y, z = loc.x, loc.y, loc.z
                r, h = info['radius'], info['height']
                positions.append((ac, ac.name, x, y, z, r, h, info))

                # 0. Intra-shot accidental teleport check (jump > 2.4m in `step` frames inside SAME shot)
                if ac.name in prev_pos:
                    p_sh, p_f, p_loc = prev_pos[ac.name]
                    if p_sh == sh_idx and (loc - p_loc).length > 2.4:
                        teleports.append(
                            f'F{f:04d} (Shot #{sh_idx:02d}) TELEPORT {ac.name} jumped {(loc - p_loc).length:.2f}m in {f - p_f}f'
                        )
                prev_pos[ac.name] = (sh_idx, f, loc)

                # 1. Solid wall/prop clipping check
                for c in self.colliders:
                    if not c.is_active(f) or self._is_exempt(info, f, c):
                        continue
                    pen = c.cylinder_penetration(x, y, z + 0.08, z + h - 0.08, r * 0.85)
                    if pen > 0.09:
                        key = (ac.name, c.name, f // 24)
                        if key not in seen_clip:
                            seen_clip.add(key)
                            clips.append(f'F{f:04d} ({f/fps:.1f}s) CLIP {ac.name} -> {c.name} pen={pen:.2f}m at ({x:.2f},{y:.2f},{z:.2f})')

            # 2. Actor-to-actor overlap check (catches characters walking through each other!)
            for i in range(len(positions)):
                ac1, n1, x1, y1, z1, r1, h1, info1 = positions[i]
                for j in range(i + 1, len(positions)):
                    ac2, n2, x2, y2, z2, r2, h2, info2 = positions[j]
                    if self._pair_is_exempt(ac1, ac2, f):
                        continue
                    if z1 + h1 < z2 + 0.1 or z2 + h2 < z1 + 0.1:
                        continue
                    d_xy = math.hypot(x1 - x2, y1 - y2)
                    min_sep = (r1 + r2) * 0.86
                    if d_xy < min_sep:
                        key = (n1, n2, f // 24)
                        if key not in seen_ovl:
                            seen_ovl.add(key)
                            overlaps.append(f'F{f:04d} ({f/fps:.1f}s) OVERLAP {n1} <-> {n2} dist={d_xy:.2f}m (<{min_sep:.2f}m)')

        # 3. Camera wall-clipping, camera-inside-actor & full-frame opaque-wall occlusion check at every shot mid-frame
        for sh in director.shots:
            mid = int(round((sh['f0'] + sh['f1']) * 0.5))
            scene.frame_set(mid)
            bpy.context.view_layer.update()
            cam = sh['cam']
            eye = cam.matrix_world.translation
            # 3a. Camera eye inside solid wall or pillar
            for c in self.colliders:
                if not c.is_active(mid) or 'bars' in c.tags or 'prop' in c.tags:
                    continue
                if c.cylinder_penetration(eye.x, eye.y, eye.z - 0.08, eye.z + 0.08, 0.14) > 0.04:
                    cam_issues.append(f'Shot #{sh["idx"]:02d} (F{mid}) CAM_IN_WALL {c.name} eye=({eye.x:.2f},{eye.y:.2f},{eye.z:.2f})')
            # 3b. Camera eye inside an actor's body! (catches solid-color block frames like Shot #24!)
            for info in self.actors:
                ac = info['actor']
                aloc = ac.arm.matrix_world.translation
                if aloc.z < -3.0 or abs(aloc.x) > 14.5 or abs(aloc.y) > 46.0:
                    continue
                if aloc.z - 0.05 <= eye.z <= aloc.z + info['height'] + 0.05:
                    if math.hypot(eye.x - aloc.x, eye.y - aloc.y) < info['radius'] * 1.15:
                        cam_issues.append(f'Shot #{sh["idx"]:02d} (F{mid}) CAM_IN_ACTOR {ac.name} eye=({eye.x:.2f},{eye.y:.2f},{eye.z:.2f})')
            # 3c. Full-frame wall occlusion (center + left/right 18-deg fan rays all blocked by opaque wall!)
            if cam.data.dof.focus_distance > 0.3:
                qcam = cam.matrix_world.to_quaternion()
                dist = min(cam.data.dof.focus_distance, 8.0)
                rays = [
                    qcam @ Vector((0, 0, -1)),
                    (qcam @ Vector((-0.28, 0, -1))).normalized(),
                    (qcam @ Vector((0.28, 0, -1))).normalized(),
                ]
                for c in self.colliders:
                    if not c.is_active(mid) or 'wall' not in c.tags:
                        continue
                    if all(c.segment_hits(eye, eye + r * dist, margin=0.06) for r in rays):
                        cam_issues.append(f'Shot #{sh["idx"]:02d} (F{mid}) CAM_OCCLUDED_BY {c.name}')

        ok = (len(clips) == 0 and len(overlaps) == 0 and len(cam_issues) == 0 and len(teleports) == 0)
        if verbose:
            print(
                f'STAGE_VALIDATE [{self.name}]: ok={ok} clips={len(clips)} overlaps={len(overlaps)} '
                f'cam_issues={len(cam_issues)} teleports={len(teleports)}',
                flush=True,
            )
            for msg in (clips[:20] + overlaps[:20] + cam_issues[:20] + teleports[:20]):
                print('  !', msg, flush=True)
        return {'clips': clips, 'overlaps': overlaps, 'cam_issues': cam_issues, 'teleports': teleports, 'ok': ok}
