"""Engine v3: 60fps Ligabka/Takuto Camera Director with Auto-Closeup Framing, Portrait Lenses & Real Ease Curves."""
import math
import bpy
from mathutils import Vector, Euler, Matrix

from . import FPS
from .rig import apply_key_ease


def look_quat(eye, look, roll_deg=0.0):
    """Computes clean Blender camera Euler rotation looking from eye -> look with optional Dutch tilt."""
    direction = Vector(look) - Vector(eye)
    if direction.length < 1e-5:
        direction = Vector((0, 1, 0))
    q = direction.to_track_quat('-Z', 'Y')
    if abs(roll_deg) > 1e-4:
        q = q @ Euler((0.0, 0.0, math.radians(roll_deg)), 'XYZ').to_quaternion()
    return q.to_euler('XYZ')


def _fov_to_lens(fv):
    return (24.0 * 0.5) / math.tan(math.radians(max(12.0, min(105.0, fv))) * 0.5)


class Director:
    """60fps Multi-Camera Blender Director with auto-closeup framing, smooth EaseOut curves & damped impact punch."""

    def __init__(self, scene=None, fps=FPS):
        self.scene = scene or bpy.context.scene
        self.fps = fps
        self.shots = []
        self.cur_frame = 1
        self.sfx_events = []

    def sec(self, s):
        return int(round(s * self.fps))

    def sfx(self, frame, name, gain_db=-4.0):
        t = max(0.0, (frame - 1) / self.fps)
        self.sfx_events.append((t, name, gain_db))

    def add_shot(self, dur_sec, eye, look, fov=46.0, roll=0.0,
                 eye_end=None, look_end=None, fov_end=None, roll_end=None,
                 dof_dist=None, dof_fstop=3.2,
                 shake=0.0, shake_at=0.0, shake_dur=0.22,
                 punch=0.0, punch_at=0.20,
                 whip_deg=0.0, whip_dur=0.14,
                 ease='QUART', easing='EASE_OUT',
                 name=None):
        """Creates a dedicated Blender camera bound cleanly to [f0..f1] via timeline_markers."""
        idx = len(self.shots) + 1
        cname = name or f'ShotCam_{idx:03d}'
        f0 = self.cur_frame
        n_frames = max(12, int(round(dur_sec * self.fps)))
        f1 = f0 + n_frames - 1

        cam_data = bpy.data.cameras.new(cname)
        cam_data.lens_unit = 'MILLIMETERS'
        cam_data.sensor_fit = 'VERTICAL'
        cam_data.sensor_height = 24.0
        cam_data.lens = _fov_to_lens(fov)
        cam_data.clip_start = 0.05
        cam_data.clip_end = 250.0

        # Crisp full-focus Mine-imator / Ligabka sharpness (NO jittered EEVEE DOF bokeh grain! OWNER-TASTE #145)
        # Keep focus_distance populated as subject-distance metadata for Stage.validate() line-of-sight checks!
        cam_data.dof.use_dof = False
        if dof_dist is not None and dof_dist > 0.1:
            cam_data.dof.focus_distance = dof_dist
        else:
            cam_data.dof.focus_distance = max(0.4, (Vector(look) - Vector(eye)).length)

        cam_obj = bpy.data.objects.new(cname, cam_data)
        self.scene.collection.objects.link(cam_obj)

        mk = self.scene.timeline_markers.new(f'M_{idx:03d}', frame=f0)
        mk.camera = cam_obj
        if idx == 1:
            self.scene.camera = cam_obj

        e0, l0 = Vector(eye), Vector(look)
        e1 = Vector(eye_end) if eye_end is not None else e0.copy()
        l1 = Vector(look_end) if look_end is not None else l0.copy()
        fv0 = float(fov)
        fv1 = float(fov_end) if fov_end is not None else fv0
        r0 = float(roll)
        r1 = float(roll_end) if roll_end is not None else r0

        has_fx = (shake > 0.0) or (punch > 0.0) or (abs(whip_deg) > 0.1)
        has_move = ((e1 - e0).length > 1e-4 or (l1 - l0).length > 1e-4 or
                    abs(r1 - r0) > 1e-3 or abs(fv1 - fv0) > 1e-3)

        if not has_fx:
            cam_obj.location = e0
            cam_obj.rotation_euler = look_quat(e0, l0, r0)
            cam_obj.keyframe_insert('location', frame=f0)
            cam_obj.keyframe_insert('rotation_euler', frame=f0)
            cam_data.lens = _fov_to_lens(fv0)
            cam_data.keyframe_insert('lens', frame=f0)

            if has_move:
                apply_key_ease(cam_obj, f0, interp=ease, easing=easing)
                apply_key_ease(cam_data, f0, interp=ease, easing=easing)
                cam_obj.location = e1
                cam_obj.rotation_euler = look_quat(e1, l1, r1)
                cam_obj.keyframe_insert('location', frame=f1)
                cam_obj.keyframe_insert('rotation_euler', frame=f1)
                cam_data.lens = _fov_to_lens(fv1)
                cam_data.keyframe_insert('lens', frame=f1)
                apply_key_ease(cam_obj, f1, interp='LINEAR')
                apply_key_ease(cam_data, f1, interp='LINEAR')
        else:
            # Smooth damped spring shake / snappy Quart-Out reaction punch / whip pan (ZERO raw noise jitter!)
            step = 2 if self.fps >= 50 else 1
            frames = list(range(f0, f1 + 1, step))
            if frames[-1] != f1:
                frames.append(f1)
            for f in frames:
                u = (f - f0) / max(1, (f1 - f0))
                t = (f - f0) / self.fps
                # Quart EaseOut base move
                sm = 1.0 - (1.0 - u) ** 3
                pos = e0.lerp(e1, sm)
                tgt = l0.lerp(l1, sm)
                rl = r0 + (r1 - r0) * sm
                fv = fv0 + (fv1 - fv0) * sm

                if punch > 0.0 and t >= punch_at:
                    pu = min(1.0, (t - punch_at) / 0.14)
                    # Snappy Expo-Out punch zoom!
                    k = 1.0 - (1.0 - pu) ** 4
                    fv *= (1.0 - punch * k)

                if abs(whip_deg) > 0.1 and t < whip_dur:
                    wu = 1.0 - (t / max(0.01, whip_dur))
                    wu = wu * wu * wu
                    dvec = tgt - pos
                    rot_m = Matrix.Rotation(math.radians(whip_deg * wu), 3, 'Z')
                    tgt = pos + (rot_m @ dvec)

                if shake > 0.0 and shake_at <= t <= shake_at + shake_dur:
                    st = t - shake_at
                    su = st / max(0.02, shake_dur)
                    env = shake * math.exp(-su * 3.8) * (1.0 - su)
                    pos = pos + Vector((
                        math.sin(st * 42.0) * env * 0.10,
                        math.cos(st * 36.0) * env * 0.06,
                        math.sin(st * 50.0 + 0.8) * env * 0.09,
                    ))
                    rl += math.sin(st * 38.0) * env * 3.8

                cam_obj.location = pos
                cam_obj.rotation_euler = look_quat(pos, tgt, rl)
                cam_obj.keyframe_insert('location', frame=f)
                cam_obj.keyframe_insert('rotation_euler', frame=f)
                cam_data.lens = _fov_to_lens(fv)
                cam_data.keyframe_insert('lens', frame=f)

        self.shots.append({'idx': idx, 'name': cname, 'f0': f0, 'f1': f1, 'dur': n_frames / self.fps, 'cam': cam_obj})
        self.cur_frame = f1 + 1
        return f0, f1

    # ------------------------------------------------------------------
    # Auto-Framing Cinema Presets (1-to-1 Takuto / Ligabka Shot Sizes!)
    # ------------------------------------------------------------------

    def shot_closeup(self, dur_sec, actor_pos, actor_yaw=0.0, scale=1.0,
                     fill=0.56, yaw_off=10.0, z_bias=0.0, eye_dz=-0.04,
                     fov=38.0, fov_end=None, roll=0.0, roll_end=None,
                     dof_fstop=2.2, punch=0.0, punch_at=0.18,
                     shake=0.0, shake_at=0.0, shake_dur=0.22,
                     whip_deg=0.0, name=None):
        """Mathematically frames a Ligabka/Takuto portrait close-up so head fills `fill` (0.50-0.65) of frame height!"""
        head_h = 0.50 * scale
        dist = head_h / (2.0 * max(0.20, fill) * math.tan(math.radians(fov) * 0.5))
        # Actor facing direction for yaw=0 is -Y = (sin(yaw), -cos(yaw))
        cam_ang = math.radians(actor_yaw + yaw_off)
        fx, fy = math.sin(cam_ang), -math.cos(cam_ang)
        head_z = actor_pos[2] + (1.72 + z_bias) * scale
        look = (actor_pos[0], actor_pos[1], head_z)
        eye = (actor_pos[0] + fx * dist, actor_pos[1] + fy * dist, head_z + eye_dz)
        return self.add_shot(
            dur_sec, eye, look, fov=fov, fov_end=fov_end, roll=roll, roll_end=roll_end,
            dof_dist=dist, dof_fstop=dof_fstop, punch=punch, punch_at=punch_at,
            shake=shake, shake_at=shake_at, shake_dur=shake_dur, whip_deg=whip_deg, name=name,
        )

    def shot_medium(self, dur_sec, actor_pos, actor_yaw=0.0, scale=1.0,
                    dist=2.45, yaw_off=16.0, eye_z_rel=1.42, look_z_rel=1.28,
                    fov=44.0, fov_end=None, roll=0.0, roll_end=None,
                    dof_fstop=3.4, punch=0.0, punch_at=0.20,
                    shake=0.0, shake_at=0.0, shake_dur=0.22, name=None):
        """Clean Takuto/Ligabka waist-up or 3/4 medium shot on a 44-deg cinema lens."""
        cam_ang = math.radians(actor_yaw + yaw_off)
        fx, fy = math.sin(cam_ang), -math.cos(cam_ang)
        look = (actor_pos[0], actor_pos[1], actor_pos[2] + look_z_rel * scale)
        eye = (actor_pos[0] + fx * dist, actor_pos[1] + fy * dist, actor_pos[2] + eye_z_rel * scale)
        return self.add_shot(
            dur_sec, eye, look, fov=fov, fov_end=fov_end, roll=roll, roll_end=roll_end,
            dof_dist=dist, dof_fstop=dof_fstop, punch=punch, punch_at=punch_at,
            shake=shake, shake_at=shake_at, shake_dur=shake_dur, name=name,
        )

    def finalize(self):
        self.scene.frame_start = 1
        self.scene.frame_end = max(1, self.cur_frame - 1)
        return self.scene.frame_end


def anim_hide(obj, frame, visible):
    hide = not visible
    for o in [obj] + list(obj.children_recursive):
        has_fc = False
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                if fc.data_path == 'hide_render':
                    has_fc = True
                    break
        if frame > 1 and not has_fc:
            o.hide_viewport = not hide
            o.hide_render = not hide
            o.keyframe_insert('hide_render', frame=1)
            o.keyframe_insert('hide_viewport', frame=1)
        o.hide_viewport = hide
        o.hide_render = hide
        o.keyframe_insert('hide_render', frame=frame)
        o.keyframe_insert('hide_viewport', frame=frame)
        if o.animation_data and o.animation_data.action:
            for fc in o.animation_data.action.fcurves:
                if fc.data_path in ('hide_render', 'hide_viewport'):
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'CONSTANT'


def anim_pop_in(obj, f0, f_end, loc, scale=1.0, bounce=1.20, cam_eye=None, fps=FPS):
    """Snappy 60fps cartoon pop-in for ComicText3D, explosions & hearts using real BACK-Out easing!"""
    anim_hide(obj, max(1, f0 - 1), False)
    anim_hide(obj, f0, True)
    obj.location = loc
    obj.keyframe_insert('location', frame=f0)
    if cam_eye is not None:
        dx = cam_eye[0] - loc[0]
        dy = cam_eye[1] - loc[1]
        rz = math.atan2(dx, -dy)
        obj.rotation_euler = (math.pi * 0.5, 0.0, rz)
        obj.keyframe_insert('rotation_euler', frame=f0)
    f_pop = f0 + max(4, int(round(0.14 * fps)))
    obj.scale = (0.06, 0.06, 0.06)
    obj.keyframe_insert('scale', frame=f0)
    apply_key_ease(obj, f0, data_path_filter='scale', interp='BACK', easing='EASE_OUT', back=1.8)
    obj.scale = (scale, scale, scale)
    obj.keyframe_insert('scale', frame=f_pop)
    apply_key_ease(obj, f_pop, data_path_filter='scale', interp='LINEAR')
    anim_hide(obj, f_end + 1, False)
