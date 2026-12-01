"""Key poses for the NES2 set (body-local world units; x fwd, y right, z up; 1 unit = rig2.SCALE px).

Extra pose keys used here:
  squash   : 0.1 = upper body 10% shorter / 7% wider (landing, plant)
  _ghosts  : smear limbs (list of {"R": leg})
  _ball    : (x, y, z) ball centre in body-local units, or None
  _dust    : list of (x, y, r_px, life) dust puffs in body-local ground coords
"""
import math
ANKLE_Z = 1.1

PEL_Z = 8.5
A = ANKLE_Z
BALL_R = 1.9  # world units (about 2.8 px)


def P(**k):
    base = dict(pelvis=(0, 0, PEL_Z), lean=0, twist=0, roll=0, hip_yaw=0, head_pitch=0, squash=0.0,
                R=dict(foot=(0.3, 2.2, A)), L=dict(foot=(0.3, -2.2, A)),
                armR=(0, 14, 20), armL=(0, 14, 20))
    base.update(k)
    return base


# ------------------------------------------------------------------ run (8)
RUN_D = 7.0  # body travel per frame (world) -> cycle = 8 * RUN_D * SCALE px


def run():
    d = RUN_D
    # right foot: 0 contact, 1 push-off (both planted frames), 2 toe-off, 3 heel kick,
    # 4 knee drive (left contact), 5 swing, 6 reach, 7 extend
    track = [(d / 2, 0.0, -10), (-d / 2, 0.0, 25), (-d * 0.95, 2.6, 55), (-d * 0.65, 5.6, 45),
             (-0.6, 6.2, 10), (d * 0.45, 5.4, -5), (d * 0.75, 3.6, -10), (d * 0.7, 1.6, -5)]
    pel = [-1.1, -0.2, 0.9, 0.7, -1.1, -0.2, 0.9, 0.7]
    sq = [0.12, 0.0, -0.05, 0.0, 0.12, 0.0, -0.05, 0.0]
    out = []
    for i in range(8):
        r = track[i]
        l = track[(i + 4) % 8]
        a = -math.cos(2 * math.pi * (i + 0.5) / 8)  # right arm forward amount
        out.append(P(pelvis=(0, 0, PEL_Z + 0.4 + pel[i]), lean=16, twist=-10 * a, squash=sq[i],
                     R=dict(foot=(r[0], 2.0, A + r[1]), foot_pitch=r[2]),
                     L=dict(foot=(l[0], -2.0, A + l[1]), foot_pitch=l[2]),
                     armR=(-60 * a - 5, 18, 95 + 15 * a), armL=(60 * a - 5, 18, 95 - 15 * a)))
    return out


RUN_MS = [65] * 8

# ------------------------------------------------------------------ slide tackle (7)
def tackle():
    approach = P(pelvis=(0, 0, PEL_Z + 0.5), lean=18, twist=6,
                 R=dict(foot=(-3.5, 2.0, A + 2.4), foot_pitch=40), L=dict(foot=(3.0, -2.0, A + 0.6)),
                 armR=(-40, 20, 90), armL=(45, 20, 90))
    crouch = P(pelvis=(0.5, 0, PEL_Z - 2.4), lean=30, twist=4, squash=0.14,
               L=dict(foot=(2.0, -2.4, A)), R=dict(foot=(-4.5, 2.2, A + 1.0), foot_pitch=30),
               armR=(-55, 30, 60), armL=(50, 30, 60))
    launch = P(pelvis=(1.5, 0, 5.2), lean=-18, twist=-4, roll=-12,
               R=dict(foot=(8.0, 1.8, A + 1.2), foot_pitch=-10, knee=(0.2, 0.3, 1)),
               L=dict(foot=(1.0, -2.4, A + 0.4), knee=(1, -0.2, 0.6)),
               armL=(-45, 45, 30), armR=(50, 50, 50), head_pitch=10)
    smear = P(pelvis=(2.0, 0, 3.6), lean=-38, twist=-8, roll=-24,
              R=dict(foot=(11.0, 1.7, A), foot_pitch=-12, knee=(0, 0.3, 1)),
              L=dict(foot=(2.6, -2.6, A), foot_pitch=-10, knee=(0.6, -0.2, 1)),
              armL=(-55, 45, 20), armR=(55, 50, 40), head_pitch=25)
    smear["_ghosts"] = [dict(R=dict(foot=(7.0, 1.8, A + 0.8), foot_pitch=-10, knee=(0, 0.3, 1))),
                        dict(R=dict(foot=(4.0, 1.9, A + 1.4), foot_pitch=-10, knee=(0, 0.3, 1)))]

    def full(v):
        return P(pelvis=(2.0 + v, 0, 2.7), lean=-55 - 3 * v, twist=-10, roll=-32,
                 R=dict(foot=(11.0 + v, 1.6, A - 0.1), foot_pitch=-12, knee=(0, 0.3, 1)),
                 L=dict(foot=(4.0, -2.6, A - 0.2), foot_pitch=-10, knee=(0.4, -0.2, 1)),
                 armL=(-60, 45, 15), armR=(35 + 10 * v, 55, 50), head_pitch=40)
    slide1, slide2 = full(0), full(0.6)
    getup = P(pelvis=(1.6, 0, 6.6), lean=4, twist=-2, squash=0.08,
              R=dict(foot=(6.0, 1.8, A), foot_pitch=-5, knee=(0.4, 0.3, 1)),
              L=dict(foot=(1.6, -2.5, A), knee=(1, -0.2, 0.4)),
              armL=(-30, 35, 40), armR=(25, 35, 40))
    # dust puffs (x, y, radius px, shade) behind the hip / along the sliding leg
    smear["_dust"] = [(6.0, 4.6, 1.8), (2.0, 4.8, 1.5)]
    slide1["_dust"] = [(2.0, 5.2, 2.6), (-2.5, 5.0, 2.0), (13.5, 2.0, 1.6), (0.0, -5.6, 1.6)]
    slide2["_dust"] = [(1.0, 5.4, 3.0), (-4.0, 5.4, 2.6), (-8.0, 4.8, 1.8), (14.2, 2.4, 2.0), (-1.0, -6.0, 2.0)]
    getup["_dust"] = [(-4.0, 5.2, 2.6), (-8.5, 4.6, 2.0), (-12.0, 3.8, 1.4), (-3.0, -5.4, 1.6), (9.5, 2.0, 1.4)]
    return [approach, crouch, launch, smear, slide1, slide2, getup]


TACKLE_MS = [70, 110, 60, 45, 120, 120, 170]
TACKLE_MOVE_M = [0.35, 0.15, 0.5, 0.65, 0.55, 0.4, 0.1]

# ------------------------------------------------------------------ crossover dribble (8)
XO_D = 2.6  # body travel per frame (world)


def crossover():
    d = XO_D
    # ball (local x, y) per frame: R pushes it left (f0), crosses (f1-2), L receives (f3) and
    # pushes back (f4), crosses (f5-6), R receives (f7)
    ball = [(6.2, 3.6), (6.8, 1.0), (6.8, -1.8), (6.2, -4.0), (6.2, -3.6), (6.8, -1.0), (6.8, 1.8), (6.2, 4.0)]
    out = []
    for i in range(8):
        bx, by = ball[i]
        # right foot: touch at f7/f0, planted f1..f4, recovering f5/f6
        if i in (7, 0):
            R = dict(foot=(bx - 2.0, by + BALL_R + 0.6, A + 0.8), foot_pitch=-5, foot_yaw=-40)
        elif 1 <= i <= 4:
            R = dict(foot=(3.6 - (i - 1) * d, 2.4, A))
        else:
            R = dict(foot=((-4.2, 0.0)[i - 5], 2.2, A + (2.8, 2.4)[i - 5]), foot_pitch=25)
        if i in (3, 4):
            L = dict(foot=(bx - 2.0, by - BALL_R - 0.6, A + 0.8), foot_pitch=-5, foot_yaw=40)
        elif i >= 5 or i == 0:
            j = (i - 5) % 8
            L = dict(foot=(3.6 - j * d, -2.4, A))
        else:
            L = dict(foot=((-4.2, 0.0)[i - 1], -2.2, A + (2.8, 2.4)[i - 1]), foot_pitch=25)
        side = 1 if 1 <= i <= 4 else -1  # weight over the planted foot
        swing = [0.2, 0.9, 1.0, 0.6, -0.2, -0.9, -1.0, -0.6][i]  # ball heading (+ = going right)
        p = P(pelvis=(0.3, 0.6 * side, PEL_Z - 0.7 + (0.0 if i in (2, 6) else -0.35)), lean=12, roll=11 * side,
              twist=-14 * swing, squash=0.07 if i in (1, 5) else 0.0,
              R=R, L=L, armR=(-15 + 25 * swing, 45 + 25 * max(0, -swing), 55),
              armL=(-15 - 25 * swing, 45 + 25 * max(0, swing), 55))
        p["_ball"] = (bx, by, BALL_R)
        out.append(p)
    return out


XO_MS = [90, 80, 80, 100, 90, 80, 80, 100]

# ------------------------------------------------------------------ power shot (8)
SHOT_BALL = (7.6, 1.3)


def power_shot():
    bx, by = SHOT_BALL
    plant = (2.2, -2.6)
    f = [
        # 0 approach: last long stride, plant foot reaching
        P(pelvis=(-1.0, 0, PEL_Z + 0.5), lean=16, twist=8,
          L=dict(foot=(2.0, -2.4, A + 1.6), foot_pitch=-5), R=dict(foot=(-5.0, 2.1, A + 2.0), foot_pitch=45),
          armR=(-45, 25, 80), armL=(50, 25, 80)),
        # 1 plant: squash, kicking leg trailing
        P(pelvis=(-0.3, 0, PEL_Z - 1.4), lean=8, twist=-10, squash=0.14,
          L=dict(foot=(plant[0], plant[1], A)), R=dict(foot=(-5.4, 2.0, A + 3.4), foot_pitch=50),
          armR=(-55, 40, 50), armL=(60, 50, 60)),
        # 2 big wind-up: heel high behind, chest open, lean back
        P(pelvis=(-0.4, 0, PEL_Z - 0.8), lean=-8, twist=-26, roll=-6,
          L=dict(foot=(plant[0], plant[1], A)), R=dict(foot=(-6.4, 2.0, A + 6.2), foot_pitch=70, knee=(0.3, 0, -1)),
          armR=(-80, 45, 30), armL=(100, 40, 40)),
        # 3 hold (max coil)
        P(pelvis=(-0.5, 0, PEL_Z - 0.9), lean=-12, twist=-32, roll=-8,
          L=dict(foot=(plant[0], plant[1], A)), R=dict(foot=(-6.6, 2.0, A + 9.6), foot_pitch=85, knee=(0.2, 0, -1)),
          armR=(-95, 50, 25), armL=(115, 40, 40)),
        # 4 strike smear: leg whipping through
        P(pelvis=(0.2, 0, PEL_Z - 0.9), lean=4, twist=0,
          L=dict(foot=(plant[0], plant[1], A)), R=dict(foot=(1.0, 1.8, A + 2.2), foot_pitch=10),
          armR=(-20, 55, 35), armL=(20, 60, 35)),
        # 5 contact
        P(pelvis=(0.6, 0, PEL_Z - 0.7), lean=8, twist=16,
          L=dict(foot=(plant[0], plant[1], A)), R=dict(foot=(bx - 3.0, by, A + 0.9), foot_pitch=40),
          armR=(45, 50, 35), armL=(-50, 60, 30)),
        # 6 follow-through: leg high, hop off the plant foot
        P(pelvis=(1.4, 0, PEL_Z + 0.8), lean=-14, twist=22,
          L=dict(foot=(plant[0] + 0.6, plant[1], A + 1.4), foot_pitch=30), R=dict(foot=(6.4, 1.0, A + 8.4), foot_pitch=10),
          armR=(60, 50, 25), armL=(-60, 60, 25)),
        # 7 land: squash on the kicking foot
        P(pelvis=(3.4, 0, PEL_Z - 1.6), lean=12, twist=6, squash=0.14,
          L=dict(foot=(1.0, -2.4, A + 1.0), foot_pitch=20), R=dict(foot=(5.2, 2.0, A)),
          armR=(15, 35, 50), armL=(-15, 40, 50)),
    ]
    f[4]["_ghosts"] = [dict(R=dict(foot=(-4.5, 2.0, A + 4.2), foot_pitch=40, knee=(1, 0, -0.4))),
                       dict(R=dict(foot=(4.0, 1.6, A + 1.2), foot_pitch=25))]
    # ball: rests until contact (f5), then leaves fast and rises
    for i in range(8):
        f[i]["_ball"] = (bx, by, BALL_R)
    f[5]["_ball"] = (bx + 3.0, by, BALL_R + 0.5)
    f[6]["_ball"] = (bx + 22.0, by - 0.5, BALL_R + 4.0)
    f[7]["_ball"] = (bx + 46.0, by - 1.0, BALL_R + 7.5)
    f[5]["_streak"] = 6
    f[6]["_streak"] = 14
    f[7]["_streak"] = 18
    return f


SHOT_MS = [80, 100, 120, 150, 40, 70, 130, 160]
SHOT_CONTACT = 5

ANIMS = {
    "run": (run, RUN_MS),
    "tackle": (tackle, TACKLE_MS),
    "crossover": (crossover, XO_MS),
    "powershot": (power_shot, SHOT_MS),
}
