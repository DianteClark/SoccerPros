"""v3.3 locomotion: IK-planted gait cycles (run / jog / walk / backpedal / jockey / sprint_turn).

Feet are solved with two-bone IK (body3.ik_leg). A planted foot moves backwards *on screen*
at exactly the speed the game moves the sprite (stride_m per cycle, 16 px/m across and
12 px/m down, frames advanced by distance), so it stays fixed on the grass: no foot sliding.

Per direction we solve the body-local ground vector g_d whose screen projection points along
the game's screen direction for that sprite row (E = +x, S = +y, SE = 45 deg ...), so the
planted foot slides exactly opposite to the on-screen travel (no vertical drift in side views).

MOVES[name] = (fn, frame_w, frame_h, category, extra_atlas_fields)
"""
import math
import numpy as np
from v2 import Cam, DIRS, S as PXU, TILT

MOVES = {}
PXM = (16.0, 12.0)            # game px per metre (x across, y down)
ANK = 0.72                    # ankle height when the boot sole is flat on the grass
BALL = 1.45                   # ankle -> ball of the foot


def screen_dir(d, sign=1.0):
    a = math.radians(DIRS.index(d) * 45)
    return np.array([math.cos(a), math.sin(a)]) * sign


def px_per_m(d):
    c, s = screen_dir(d)
    return 1.0 / math.hypot(c / PXM[0], s / PXM[1])


def ground_vec(d, screen):
    """body-local (x, z) vector whose screen projection is `screen` (px)."""
    cam = Cam(d)
    f0, f1 = cam.f
    r0, r1 = cam.r
    A = np.array([[PXU * r0, PXU * f0], [PXU * TILT * r1, PXU * TILT * f1]])
    x, z = np.linalg.solve(A, np.asarray(screen, float))
    return np.array([x, 0.0, z])


def local_dir(d, ang_deg):
    """body-local unit-ish vector for a screen-relative heading: 0 = the sprite's facing,
    90 = facing-right-hand side ... measured in body-local degrees (z forward, x lateral)."""
    a = math.radians(ang_deg)
    return np.array([math.sin(a), 0.0, math.cos(a)])


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def bez(p0, p1, p2, p3, t):
    u = 1 - t
    return u ** 3 * p0 + 3 * u * u * t * p1 + 3 * u * t * t * p2 + t ** 3 * p3


# ---------------------------------------------------------------- generic gait
class Gait:
    """Parameters of one cyclic gait. Distances in px along the screen travel direction."""
    def __init__(self, **k):
        self.N = 12             # frames per cycle (2 steps)
        self.stride_m = 2.0     # metres travelled per cycle
        self.beta = 0.3         # stance fraction per foot
        self.ahead = 0.55       # share of the stance spent in front of the hip
        self.hip = 4.9          # nominal hip height
        self.dip = 0.4          # hip drop at mid-stance (negative = rise, walking)
        self.lift = 0.5         # extra hip lift at mid-flight
        self.swing_h = 2.0      # swing foot height
        self.heel_kick = 1.0    # how far the foot trails back/up early in the swing (px-ish)
        self.knee_drive = 1.0   # forward overshoot late in the swing
        self.track = 0.8        # lateral foot track (units from the centre line)
        self.torso = 10.0
        self.torso_osc = 2.0
        self.head = -4.0
        self.arm_amp = 34.0
        self.arm_bias = 0.0
        self.elbow = 85.0
        self.elbow_osc = 10.0
        self.aspread = 14.0
        self.toe_off = 38.0     # heel lift at toe-off (deg)
        self.land_pitch = -6.0  # toe up at landing (deg)
        self.swing_pitch = 40.0 # toe pointing down early in the swing
        self.sway = 0.0         # pelvis lateral sway over the stance foot
        self.backward = False   # moving backwards (backpedal)
        self.heading = 0.0      # travel heading relative to facing (deg, body-local): 90 = to the right
        self.ms = 60
        self.pose_extra = {}
        self.__dict__.update(k)


def gait_frames(G, d, phase0=0.0):
    """-> list of (pose, ms) for direction d."""
    out = []
    # on-screen travel direction of the sprite row d (facing); backpedal travels opposite
    trav_sign = -1.0 if G.backward else 1.0
    stride_px = G.stride_m * px_per_m(d)
    step_px = stride_px / G.N
    if G.heading:
        # sideways shuffle: the travel direction in screen space is the projection of the heading
        hv = local_dir(d, G.heading)
        cam = Cam(d)
        sx = PXU * (hv[2] * cam.f[0] + hv[0] * cam.r[0])
        sy = PXU * TILT * (hv[2] * cam.f[1] + hv[0] * cam.r[1])
        L = math.hypot(sx, sy) or 1.0
        sdir = np.array([sx / L, sy / L])
        # the game picks the facing row from the ball, not from the travel: use the px/m of the
        # actual travel direction
        stride_px = G.stride_m / math.hypot(sdir[0] / PXM[0], sdir[1] / PXM[1])
        step_px = stride_px / G.N
        g = ground_vec(d, sdir)
    else:
        g = ground_vec(d, screen_dir(d, trav_sign))
    lat = np.array([1.0, 0, 0])
    for k in range(G.N):
        ph = (k / G.N + phase0) % 1.0
        feet = {}
        pitch = {}
        stance = {}
        for side, off in ((1, 0.0), (-1, 0.5)):
            psi = (ph - off) % 1.0
            land_s = G.ahead * G.beta * stride_px
            off_s = land_s - G.beta * stride_px
            # keep the two foot tracks apart even when the ground vector has a lateral part
            base = lat * side * (G.track + (0.0 if G.heading else 0.6 * abs(g[0]) * G.beta * stride_px * 0.5))
            if psi < G.beta:
                t = psi / G.beta
                s = land_s - psi * stride_px
                y = ANK
                pt = G.land_pitch * (1 - smooth(t / 0.35)) if t < 0.35 else G.toe_off * smooth((t - 0.55) / 0.45)
                stance[side] = True
            else:
                u = (psi - G.beta) / (1 - G.beta)
                P0 = np.array([off_s, ANK + BALL * math.sin(math.radians(G.toe_off))])
                P3 = np.array([land_s, ANK])
                P1 = np.array([off_s - G.heel_kick * step_px, ANK + G.swing_h * 1.15])
                P2 = np.array([land_s + G.knee_drive * step_px, ANK + G.swing_h * 0.55])
                s, y = bez(P0, P1, P2, P3, u)
                pt = G.toe_off + (G.swing_pitch - G.toe_off) * smooth(u / 0.3) if u < 0.3 else \
                    G.swing_pitch + (G.land_pitch - G.swing_pitch) * smooth((u - 0.3) / 0.6)
                stance[side] = False
            a = math.radians(max(0.0, pt))
            pos = base + g * s + np.array([0.0, y - ANK, 0.0])
            if pt > 0:      # heel up: pivot on the ball of the foot
                pos = pos + np.array([0.0, BALL * math.sin(a), -BALL * (1 - math.cos(a))])
            pos[1] += ANK
            feet[side] = pos
            pitch[side] = 90.0 + pt
        # hip height: stance dip / flight lift
        ns = sum(stance.values())
        h = G.hip
        for side, off in ((1, 0.0), (-1, 0.5)):
            psi = (ph - off) % 1.0
            if psi < G.beta:
                h -= G.dip * math.sin(math.pi * psi / G.beta)
        if ns == 0:
            # mid-flight: find how far into the flight we are
            fl = 0.5 - G.beta
            pf = min(((ph - G.beta) % 0.5) / max(fl, 1e-3), 1.0)
            h += G.lift * math.sin(math.pi * pf)
        # keep every stance foot within reach
        hipx = G.sway * math.sin(2 * math.pi * ph) * 1.0
        for side in (1, -1):
            if stance[side]:
                hp = np.array([hipx + 1.5 * side, 0, 0])
                dx, dz = feet[side][0] - hp[0], feet[side][2]
                reach = 5.62
                hmax = feet[side][1] + math.sqrt(max(0.1, reach ** 2 - dx * dx - dz * dz))
                h = min(h, hmax)
        # arms (opposite to legs)
        c = math.cos(2 * math.pi * (ph - 0.04))
        sg = -1.0 if G.backward else 1.0
        fa = 180 + G.arm_bias + G.arm_amp * c * sg
        ba = 180 + G.arm_bias - G.arm_amp * c * sg
        fe = fa - G.elbow - G.elbow_osc * max(0.0, -c * sg)
        be = ba - G.elbow - G.elbow_osc * max(0.0, c * sg)
        tor = G.torso + G.torso_osc * math.cos(4 * math.pi * ph)
        pose = dict(torso=tor, head=G.head, fa=fa, fe=fe, ba=ba, be=be, aspread=G.aspread,
                    fl=180, fk=180, bl=180, bk=180, lspread=4, hip=h, px=hipx,
                    ik={1: feet[1], -1: feet[-1]}, ffoot=pitch[1], bfoot=pitch[-1],
                    pole={1: (0.3, 0.0, 1.0), -1: (-0.3, 0.0, 1.0)})
        pose.update(G.pose_extra)
        out.append((pose, G.ms))
    return out


def gait_move(G, frame=(22, 32)):
    def fn(d):
        return [(dict(body=[(p, 0, 0.0, 0.0) + ((G.role,) if getattr(G, 'role', None) else ())], nosmear=True), ms)
                for p, ms in gait_frames(G, d)]
    extra = dict(stride_m=G.stride_m, cycle='distance',
                 stride_note='advance one full cycle (all frames) per stride_m metres travelled; '
                             'frame = floor(dist / stride_m * frames) % frames')
    return fn, frame[0], frame[1], 'base', extra


RUN = Gait(N=12, stride_m=2.6, beta=0.27, ahead=0.5, hip=5.08, dip=0.4, lift=0.7, swing_h=3.5, heel_kick=1.2,
           knee_drive=1.4, track=0.55, torso=10, torso_osc=2, head=-4, arm_amp=40, arm_bias=-2, elbow=88, elbow_osc=10,
           aspread=12, toe_off=40, land_pitch=-4, swing_pitch=55, ms=40)
JOG = Gait(N=12, stride_m=1.9, beta=0.36, ahead=0.5, hip=5.15, dip=0.32, lift=0.3, swing_h=1.7, heel_kick=1.1,
           knee_drive=0.9, track=0.65, torso=7, torso_osc=1.5, head=-3, arm_amp=27, arm_bias=0, elbow=80, elbow_osc=8,
           aspread=12, toe_off=30, land_pitch=-8, swing_pitch=38, ms=50)
WALK = Gait(N=12, stride_m=1.2, beta=0.6, ahead=0.48, hip=5.2, dip=-0.18, lift=0.0, swing_h=0.75, heel_kick=0.2,
            knee_drive=0.2, track=0.75, torso=3, torso_osc=0.6, head=0, arm_amp=22, arm_bias=1, elbow=20, elbow_osc=10,
            aspread=9, toe_off=24, land_pitch=-16, swing_pitch=18, sway=0.18, ms=75)
BACKPEDAL = Gait(N=10, stride_m=1.1, beta=0.42, ahead=0.5, hip=4.75, dip=0.25, lift=0.15, swing_h=1.0, heel_kick=0.5,
                 knee_drive=0.3, track=0.95, torso=14, torso_osc=1, head=-10, arm_amp=16, arm_bias=-6, elbow=60, elbow_osc=6,
                 aspread=24, toe_off=22, land_pitch=10, swing_pitch=20, backward=True, ms=60)
for _n, _g in (('run', RUN), ('jog', JOG), ('walk', WALK), ('backpedal', BACKPEDAL)):
    MOVES[_n] = gait_move(_g)


# ---------------------------------------------------------------- jockey: side-on shuffle facing the ball
JOCKEY = Gait(N=10, stride_m=0.9, beta=0.55, ahead=0.5, hip=4.35, dip=0.15, lift=0.0, swing_h=0.55, heel_kick=0.1,
              knee_drive=0.1, track=1.9, torso=20, torso_osc=0.8, head=-14, arm_amp=6, arm_bias=-12, elbow=40, elbow_osc=4,
              aspread=42, toe_off=14, land_pitch=0, swing_pitch=10, heading=90.0, ms=70)
MOVES['jockey'] = gait_move(JOCKEY)
MOVES['jockey'][4].update(heading_deg=90, note='side-on shuffle toward the facing\'s right-hand side (screen-clockwise); '
                          'play the frames in reverse order to shuffle to the left. Face the ball (row = direction to the ball).')
MOVES['backpedal'][4].update(note='travels backwards (opposite the facing row); drive frames by distance as for run. '
                             'Reverse order = slow forward creep.')


# ---------------------------------------------------------------- sprint turn: plant + cut 90 degrees
def plant_local(d, turn, body_xz, foot_screen):
    """body-local ankle (x, ANK, z) whose screen position equals foot_screen (px, relative to the world origin)."""
    from scene import cam0, P
    dd = DIRS[(DIRS.index(d) + turn) % 8]
    X, Y, _ = P(cam0(d), body_xz[0], 0, body_xz[1])
    from scene import CX, CY
    rel = np.array([foot_screen[0] - (X - CX), foot_screen[1] - (Y - CY - 0.5)])
    v = ground_vec(dd, rel)
    return np.array([v[0], ANK, v[2]])


def foot_screen_of(d, turn, body_xz, local):
    from scene import cam0, P, CX, CY
    dd = DIRS[(DIRS.index(d) + turn) % 8]
    cam = Cam(dd)
    X, Y, _ = P(cam0(d), body_xz[0], 0, body_xz[1])
    x, _, z = local
    return np.array([X - CX + PXU * (z * cam.f[0] + x * cam.r[0]), Y - CY - 0.5 + PXU * TILT * (z * cam.f[1] + x * cam.r[1])])


def _turn_seq(side):
    """side = -1: cut to the left (plant right foot), +1: cut to the right (plant left foot)."""
    s = side
    pf = -s          # planted foot side (outside foot)
    of = s

    def fn(d):
        out = []
        # world body positions (x right of the start facing, z forward) and turns (45 deg steps)
        # path in metres: along the start facing (a) then along the new facing (b), in game screen space
        dn = DIRS[(DIRS.index(d) + 2 * s) % 8]
        path = [(0.0, 0.0), (0.32, 0.0), (0.46, 0.14), (0.5, 0.42), (0.5, 0.9)]
        keys = []
        for (ma, mb), tr in zip(path, (0, 0, s, 2 * s, 2 * s)):
            scr = screen_dir(d) * ma * px_per_m(d) + screen_dir(dn) * mb * px_per_m(dn)
            g = ground_vec(d, scr)
            keys.append(((g[0], g[2]), tr))
        plant_w = None
        for k, ((bx, bz), tr) in enumerate(keys):
            pose = dict(torso=4, head=-4, fl=180, fk=180, bl=180, bk=180, lspread=4, aspread=26)
            if k == 0:
                # braking: upright, plant foot reaching ahead and out
                loc_p = np.array([pf * 1.9, ANK, 3.0])
                loc_o = np.array([of * 1.0, ANK + 1.6, -1.8])
                pose.update(torso=-2, head=-2, hip=4.75, fa=150 if pf > 0 else 205, ba=205 if pf > 0 else 150, fe=90, be=110,
                            ik={pf: loc_p, of: loc_o}, **{('ffoot' if pf > 0 else 'bfoot'): 78, ('bfoot' if pf > 0 else 'ffoot'): 140})
                plant_w = foot_screen_of(d, tr, (bx, bz), loc_p)
                ms = 70
            else:
                loc_p = plant_local(d, tr, (bx, bz), plant_w) if k < 4 else None
                if k == 1:    # load: sink low over the planted foot, outside arm swings across
                    loc_o = np.array([of * 1.4, ANK + 1.2, 0.6])
                    pose.update(torso=14, head=-8, hip=4.1, aspread=40, fa=120, fe=60, ba=220, be=170, ik={pf: loc_p, of: loc_o},
                                **{('ffoot' if pf > 0 else 'bfoot'): 90, ('bfoot' if pf > 0 else 'ffoot'): 110})
                    ms = 80
                elif k == 2:  # pivot: hips turned 45, free leg crosses into the new line
                    loc_o = np.array([of * 0.8, ANK + 1.0, 2.2])
                    pose.update(torso=18, head=-8, hip=4.25, aspread=34, fa=140, fe=70, ba=210, be=140, ik={pf: loc_p, of: loc_o},
                                **{('ffoot' if pf > 0 else 'bfoot'): 100, ('bfoot' if pf > 0 else 'ffoot'): 80})
                    ms = 70
                elif k == 3:  # push off: planted foot on its toes behind, new lead foot lands
                    loc_o = np.array([of * 0.6, ANK, 2.6])
                    pose.update(torso=20, head=-6, hip=4.5, fa=215, fe=130, ba=140, be=60, aspread=16, ik={pf: loc_p, of: loc_o},
                                **{('ffoot' if pf > 0 else 'bfoot'): 135, ('bfoot' if pf > 0 else 'ffoot'): 86})
                    ms = 70
                else:         # drive away (sprint flight)
                    pose.update(torso=14, head=-4, hip=5.0, air=0.4, fa=150, fe=70, ba=215, be=130, aspread=14,
                                ik={pf: np.array([pf * 0.6, ANK + 3.0, 1.2]), of: np.array([of * 0.6, ANK + 1.6, -2.2])},
                                **{('ffoot' if pf > 0 else 'bfoot'): 70, ('bfoot' if pf > 0 else 'ffoot'): 150})
                    ms = 80
            pose['pole'] = {1: (0.3, 0, 1), -1: (-0.3, 0, 1)}
            out.append((dict(body=[(pose, tr, bx, bz)], nosmear=True), ms))
        return out
    return fn


MOVES['sprint_turn'] = (_turn_seq(-1), 40, 36, 'base', dict(
    end_turn=-2, note='sharp 90-degree cut to the LEFT of the start facing (plant on the right foot). '
                      'Ends facing dirs[(i - 2) % 8]. Uses travel (px per frame, cumulative from origin).'))
MOVES['sprint_turn_right'] = (_turn_seq(1), 40, 36, 'base', dict(
    end_turn=2, note='mirror of sprint_turn: cut to the RIGHT, ends facing dirs[(i + 2) % 8].'))
