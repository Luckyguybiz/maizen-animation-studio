"""One light for the films of the studio engine (JJ and Mikey): by day, in the evening, at night, in rooms and caves.

Numbers and rules only (numpy, no Blender): blender-engine/sancho_light.py puts them on the video card's picture and
scripts/cloud_render/cpu_sancho.py on the processor's. The two copies of this file are the same, byte by byte.

What was missing before it: the only lights were the sun (or the moon) and one flat sky colour, the same in the open, under a
roof and in a cave. A lantern shone by itself and lit nothing, a room had no direction of light, a face was as bright as the wall
behind it and at night a blue wash lay over the skin. The library already holds what is needed: the mesh of a place carries at
every corner the level of the sky's light and of the lamps' light (0 to 15, the game's own flood fill), and zones/ID.light.json
the same levels for the air. Nobody read them.

What it does:
  sky    the light of the open sky reaches a place by its sky level: full outside, falling off behind a door or a window
  room   where the sky does not reach, a soft neutral light of the room takes its place, so a night and a cave stay readable
  lamps  lanterns, torches, glowstone give warm light round themselves by the lamp level
  faces  of blocks and of heroes differ by the way they look (top, side, below): volume without a cost
  key    a light for the shot from the camera's side, a little above and aside: it opens the faces; its place is taken once a
         shot, so nothing swims while the camera moves. Under a roof it lights the walls too and heroes throw soft shadows there
  rim    a light from behind the heroes: an edge that parts them from what is behind
  contact  soft darkness under the feet of heroes, on the wall beside them, under a chin: they stand on the ground, not over it
  dark   the deep shadows are lifted less, so a picture has a real dark again

Switch: every film has it but the ones named in OLD, which were drawn before it and keep their picture. A new film needs nothing.
SANCHO_LIGHT=1 turns it on for any film, SANCHO_LIGHT=0 turns it off.

Colours of light are in units of the screen: 1 is the light under which white paper is just white. Changing a number: change it
here, copy the file to the other place, look at one still of every kind (day, evening, night, room, cave).
"""
import base64
import json
import math
import os

import numpy as np

OLD = {'episode1', 'ep2-beach', 'ep3-wolves', 'ep5-golem', 'ep6-prison', 'ep7-giant-obby', 'ep8-vampire', 'ep11-pov-isekai', 'ep12-skyblock-pov',
       'series', 'scenes', 'tests', 'town'}                      # films drawn before 24 Dec 2026 and the libraries of the old tests
VERSION = 2                                                    # 2: skin keeps its colour in a strong light, small and live things are lit by their real size

lin = lambda c: (np.asarray(c, float) / 255) ** 2.2
SW = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)      # engine (x, y up, z) -> Blender (x, -z, y)

COMMON = dict(
    lift=.012,                 # the darkest place of the picture (0.03 and 0.04 before)
    gamma=.94,                 # the middle of the picture opened (a power of the linear light)
    knee=.72,                  # from this brightness (of the screen, linear) up the light is bent softly: a white bed under a lamp keeps its folds
    pale=(.42, .55), pale_out=(.42, .55),  # sand, quartz, white concrete take less light than their colour says, or their picture drowns in white: from
                               # which brightness (linear, of the block's picture) and how strongly; pale_out: under the open sky (by night more, or a beach stays a day)
    hue=.6,                    # how much of its colour what is brighter than the knee keeps (0: skin in the sun goes yellow and white, 1: a white shirt too stays tinted)
    open_pow=2.2,              # how fast the sky's light falls with its level
    lamp_pow=1.6,              # the game's curve of a lamp's level, steeper: a pool of light round a lantern, not a lit town
    ao_all=.45, ao_soft=1.0,   # corner darkness: for every light, and on top of it for the soft ones
    faces=(1.0, .86, .74, .50),  # soft light on a block: top, north and south, east and west, below
    cast=(1.0, .80, .72),      # soft light on a hero or a thing: top, side, below (.52 under a chin looked like a beard)
    key_side=27.0, key_up=36.0,  # degrees of the key from the line hero to camera
    key_size=.09,              # softness of its shadow (tangent of half its angle)
    contact=(.90, .45, .45),   # right beside a hero: what the soft light loses, what the sun, the key and the lamps with shadows lose; the share of it
                               # on heroes and things themselves (whole it made a beard of the shadow under a chin)
    glow=4.2,                  # what shines by itself: lanterns, glowstone
    room_from=.32,             # share of roof over the heroes from which a shot counts as a room
    room_near=.20,             # from this share it is a room if the shot beside it is one (a hero by a window or in a doorway)
)
KINDS = {
    'day': dict(
        exposure=-.5, sat=1.16, haze=.45, haze_rgb=(168, 204, 246), hor=(140, 192, 250), zen=(70, 136, 236),
        sun=(2.24, 2.08, 1.83), sky=(.70, .80, 1.02), room=(.56, .54, .56), lamp=(1.89, 1.18, .55),
        key=(1.15, 1.10, 1.02), key_room=(1.30, 1.24, 1.17), key_in=(.089, .084, .078), rim=(.47, .49, .54), cloud=(1.26, 1.28, 1.32), fx=(.85, .85, .85)),
    'evening': dict(
        exposure=-.5, sat=1.16, haze=.5, haze_rgb=(244, 190, 156), hor=None, zen=(92, 138, 222),
        sun=3.40, sky=(1.22, 1.07, 1.05), room=(.51, .49, .50), lamp=(2.10, 1.28, .58),
        key=(1.33, 1.17, 1.01), key_room=(1.26, 1.16, 1.04), key_in=(.095, .083, .071), rim=(1.07, .69, .38), cloud=(1.30, .95, .84), fx=(.85, .82, .80)),
    'night': dict(
        exposure=0.0, sat=1.18, haze=.45, haze_rgb=(20, 28, 58), hor=(30, 46, 104), zen=(8, 12, 36),
        sun=(.95, 1.06, 1.31), sky=(.50, .60, .80), room=(.47, .46, .49), lamp=(2.75, 1.70, .81),
        key=(1.11, 1.09, 1.08), key_room=(1.21, 1.17, 1.11), key_in=(.088, .085, .081), rim=(.46, .58, .90), cloud=(.07, .085, .14), fx=(.85, .85, .87), pale_out=(.30, .75)),
}
EVENING_HORIZON = {'golden': (250, 208, 156), 'sunset': (252, 176, 134), 'pink': (250, 180, 198), 'late': (214, 220, 240)}


HEROES = 4                                                     # heroes of a shot that darken what is beside them: the nearest to the camera
BALLS = ((('Left Leg', -.45), .80), (('Right Leg', -.45), .80), (('Torso', 0.0), 1.0), (('Head', 0.0), .75))   # a body as balls: the part, the height on it, the radius (studs)
REACH = 5.0                                                    # radii at which a ball no longer darkens


def shoulder(v, knee):
    """The last step of a picture: linear brightness of the screen, 1 is white, bent over the knee so that it comes to white softly."""
    v = np.asarray(v, float)
    return np.where(v < knee, v, knee + (1 - knee) * np.tanh((v - knee) / (1 - knee)))


def tone(c, knee, hue):
    """The last step of a picture, colours (..., 3): shoulder for every channel alone turns bright skin yellow and then white, because red and
    green reach the top and blue still grows; so most of the bend is taken by the brightest of the three and the colour stays."""
    c = np.asarray(c, float)
    m = np.maximum(c.max(-1, keepdims=True), 1e-9)
    p = shoulder(c, knee)
    return np.where(m > knee, p + (c * (shoulder(m, knee) / m) - p) * hue, c)


SHINES = ('glow', 'red_eyes')                                  # things that shine by themselves whatever the light


def small(name, size):
    """A thing that is a part of the action (a potion, a chest, a panda) is lit as a hero; a door or a set of furniture as the walls.
    size: its greatest side in studs as it stands in the scene (the mesh times its scale; the greatest scale the thing ever has there, so that its
    light does not switch). 7: over every pose of a grown panda (5.6 to 6.5), under a whole block (7.5)."""
    return size <= 7.0 and 'door' not in name


def sizes(S):
    """The greatest scale of every thing of the scene."""
    out = {}
    for s in S:
        for p in s.get('props', []):
            out[p['id']] = max(out.get(p['id'], 0.0), float(p.get('scale') or 1.0))
    return out


def on(film):
    e = os.environ.get('SANCHO_LIGHT', '')
    return e == '1' if e in ('0', '1') else film not in OLD


def kind_of(light):
    p, t = str(light.get('preset', '')), float(light.get('clockTime', 14))
    if t < 6 or t >= 19 or 'moon' in p or 'night' in p:
        return 'night'
    return 'evening' if any(k in p for k in EVENING_HORIZON) else 'day'


def table(light):
    """The numbers of a scene by its light: colours of light divided by the exposure, colours of the sky linear."""
    k = kind_of(light)
    t = {**COMMON, **KINDS[k], 'kind': k}
    for n in list(t):                                         # LS_KEY_ROOM=.8,.8,.8 tries a number without touching the file
        e = os.environ.get('LS_' + n.upper())
        if e:
            v = [float(x) for x in e.split(',')]
            t[n] = v if len(v) > 1 else v[0]
    if k == 'evening':
        p = str(light.get('preset', ''))
        t['hor'] = t['hor'] or next(v for w, v in EVENING_HORIZON.items() if w in p)
        c = (light.get('colorCorrection') or [{}])[0].get('tint') or [255, 214, 170]
        c = np.minimum(np.array(c, float) / max(c), (1, .80, .60))      # an evening sun is orange whatever the preset's tint
        t['sun'] = c * t['sun']
    g = 2.0 ** t['exposure']
    for n in ('sun', 'sky', 'room', 'lamp', 'key', 'key_room', 'key_in', 'rim', 'cloud', 'fx'):
        t[n] = np.array(t[n], float) / g
    for n in ('hor', 'zen', 'haze_rgb'):
        t[n] = lin(t[n])
    return t


class Levels:
    """The levels of light in the air of a place (zones/ID.light.json)."""

    def __init__(self, lib, zone):
        f = os.path.join(lib, 'zones', f'{zone}.light.json')
        self.v = None
        if os.path.exists(f):
            v = self.v = json.load(open(f, encoding='utf-8'))
            nx, ny, nz = v['size']
            b = np.frombuffer(base64.b64decode(v['levels']), np.uint8).reshape(ny, nz, nx)
            self.sky, self.lamp = (b >> 4).astype(np.float32), (b & 15).astype(np.float32)

    def at(self, p):
        """(sky, lamp) 0 to 15 at a place in studs, smooth between the middles of the blocks. A block that no light enters does not
        count: beside a wall a hero is lit by the air round him, not by the inside of the wall."""
        if self.v is None:
            return 15.0, 0.0
        v = self.v
        c = (np.asarray(p, float) - v['origin']) / v['block'] - .5
        i = np.floor(c).astype(int)
        t = c - i
        s = l = w = 0.0
        nx, ny, nz = v['size']
        for d in range(8):
            o = np.array([d & 1, d >> 1 & 1, d >> 2 & 1])
            k = float(np.prod(np.where(o, t, 1 - t)))
            x, y, z = i + o
            if 0 <= x < nx and 0 <= y < ny and 0 <= z < nz:
                a, b = float(self.sky[y, z, x]), float(self.lamp[y, z, x])
                if a == 0 and b == 0:
                    k *= .02
            else:
                a, b = 15.0, 0.0
            s, l, w = s + k * a, l + k * b, w + k
        return s / w, l / w


class Standard:
    def __init__(self, S, cuts, lib, zone, light, sun=None):
        """sun: where the sun or the moon stands in the picture (toward it, Blender's axes)."""
        self.t = table(light)
        self.sun = np.array([.35, .5, .79]) if sun is None else np.asarray(sun, float)
        self.levels = Levels(lib, zone)
        self.S, self.cuts = S, list(cuts)
        ab = list(zip(self.cuts, self.cuts[1:] + [len(S)]))
        roof = [self.roof(a, b) for a, b in ab]
        room = [r >= self.t['room_from'] for r in roof]
        near = [r >= self.t['room_near'] for r in roof]
        for i in [*range(1, len(ab)), *range(len(ab) - 1, 0, -1)]:                  # forward: from the shot before; back: from the shot after
            room[i] |= near[i] and room[i - 1]
            room[i - 1] |= near[i - 1] and room[i]
        self.shots = [self.shot(a, b, r, m) for (a, b), r, m in zip(ab, roof, room)]

    # ---- what a level is worth
    def open(self, sky):
        return np.clip(np.asarray(sky, float) / 15, 0, 1) ** self.t['open_pow']

    def lamp(self, level):
        f = np.clip(np.asarray(level, float) / 15, 0, 1)
        return (f / (4 - 3 * f)) ** self.t['lamp_pow']

    # ---- the still world
    def world(self, N, sky, lamp):
        """Soft light at the corners of the place's mesh. N: engine normals (n, 3), sky and lamp: levels (n,). Returns (n, 3)."""
        t = self.t
        up, ns, ew, dn = t['faces']
        N = np.asarray(N)
        face = np.where(N[:, 1] > .5, up, np.where(N[:, 1] < -.5, dn, np.where(np.abs(N[:, 0]) > .5, ew, ns)))
        a = self.open(sky)[:, None]
        soft = (t['sky'] * a + t['room'] * (1 - a)) * face[:, None]
        # (a lamp's light comes from its own side, which the level does not tell: the face counts by half)
        return soft + t['lamp'] * (self.lamp(lamp) * (.5 + .5 * face))[:, None]

    def pale(self, bright, sky):
        """The share of light that a block of the place takes. bright: the mean of its picture (linear, 0 to 1), sky: levels."""
        a, b = np.maximum(np.asarray(bright, float), 1e-3), self.open(sky)
        k = lambda p: np.minimum(1.0, (p[0] / a) ** p[1])
        return k(self.t['pale']) * (1 - b) + k(self.t['pale_out']) * b

    def far(self, Nz):
        """Soft light on the far hills by the height of the normal (Blender z)."""
        up, ns, ew, dn = self.t['faces']
        return self.t['sky'] * np.where(Nz > .5, up, (ns + ew) / 2)[:, None]

    # ---- heroes and things
    def soft(self, p):
        """Soft light at a place of the air, for a face that looks up."""
        s, l = self.levels.at(p)
        a, t = float(self.open(s)), self.t
        return t['sky'] * a + t['room'] * (1 - a) + t['lamp'] * float(self.lamp(l)) * .8

    def turn(self, nz):
        """What a face of a hero gets of the soft light by the height of its normal (1 up, -1 down)."""
        up, side, dn = self.t['cast']
        nz = np.asarray(nz)
        return np.where(nz > 0, side + (up - side) * nz, side + (dn - side) * -nz)

    # ---- the light of a shot
    def there(self, h):
        """A hero that can be seen: some films keep a helper body (CAM) buried deep under the place."""
        return bool(h.get('visible') and h.get('parts') and h['parts'].get('Torso') and h['id'] != 'CAM'
                    and (self.levels.v is None or h['parts']['Torso'][1] > self.levels.v['origin'][1]))

    def roof(self, a, b):
        """Share of roof over the heroes that the shot shows: 0 in the open, 1 deep in a house or a cave."""
        roof = []
        for s in self.S[a:b:max(1, (b - a) // 24)]:
            ahead = -np.array(s['camera']['cf'][3:12], float).reshape(3, 3)[:, 2]
            for h in s['actors']:
                if self.there(h):
                    p = np.array(h['parts']['Torso'][:3], float)
                    if (p - np.array(s['camera']['cf'][:3], float)) @ ahead > 0:
                        roof.append(1 - float(self.open(self.levels.at(p)[0])))
            if not s['actors']:
                roof.append(1 - float(self.open(self.levels.at(s['camera']['cf'][:3])[0])))
        return float(np.mean(roof)) if roof else 0.0

    def shot(self, a, b, roof, room):
        t = self.t
        look = np.zeros(3)
        for s in self.S[a:b:max(1, (b - a) // 24)]:
            look += -np.array(s['camera']['cf'][3:12], float).reshape(3, 3)[:, 2]
        back = -(SW @ look)
        back[2] = 0
        back = np.array([0, -1.0, 0]) if np.linalg.norm(back) < 1e-6 else back / np.linalg.norm(back)
        right = np.array([-back[1], back[0], 0])              # the camera's right hand when back points at the camera
        sun = self.sun / np.linalg.norm(self.sun)
        sg = 1.0 if sun @ right >= 0 else -1.0                # the key comes from the side of the sun or of the moon
        e, u = math.radians(t['key_side']), math.radians(t['key_up'])
        K = np.array([0, 0, math.sin(u)]) + math.cos(u) * (math.cos(e) * back + sg * math.sin(e) * right)
        R = np.array([0, 0, .55]) - .70 * back - sg * .45 * right
        R /= np.linalg.norm(R)
        front = 0.0 if room else max(0.0, float(sun @ back))  # the sun already lights the faces: less key
        # key: the lamp with shadows on everything under a roof; own: the part that only heroes and small things get, without shadows
        own = t['key_in'] if room else t['key'] * (1 - .65 * front) * (1 - roof) + t['key_room'] * roof
        far = {}
        for s in self.S[a:b:max(1, (b - a) // 24)]:
            for h in s['actors']:
                if self.there(h):
                    d = float(np.linalg.norm(np.array(h['parts']['Torso'][:3], float) - np.array(s['camera']['cf'][:3], float)))
                    far[h['id']] = min(d, far.get(h['id'], 1e9))
        return dict(near=sorted(far, key=far.get)[:HEROES], room=room, roof=roof, K=K, R=R, key=t['key_room'] if room else 0 * t['key'], own=own, rim=t['rim'] * (.7 if room else 1.0), first=a, last=b)

    def contact(self, s, shot):
        """The balls that darken what is beside them, (HEROES * 4, 4): place (Blender's axes and size) and radius, 0 where there is none."""
        out = np.zeros((HEROES * len(BALLS), 4))
        by = {h['id']: h for h in s['actors']}
        for i, name in enumerate(shot['near']):
            h = by.get(name)
            if not (h and h.get('visible') and h.get('parts')):
                continue
            k = float(h.get('scale', 1.0))
            for j, ((part, y), r) in enumerate(BALLS):
                cf = h['parts'].get(part)
                if cf:
                    p = np.array(cf[:3], float) + np.array(cf[3:12], float).reshape(3, 3)[:, 1] * y * k
                    out[i * len(BALLS) + j] = (*(SW @ p / 2.5), r * k / 2.5)
        return out

    def of(self, i):
        """The shot that the frame i (from 0) belongs to."""
        return self.shots[int(np.searchsorted(self.cuts, i, side='right')) - 1]
