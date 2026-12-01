"""Key poses for the NES-remaster style test (body-local units = px; x fwd, y right, z up).

pose = {pelvis:(x,y,z), lean, twist, roll, hip_yaw, head_pitch, head_yaw,
        R/L: {foot:(x,y,z ankle), foot_pitch, foot_yaw, knee:(pole)},
        armR/armL: (swing_fwd_deg, abduct_deg, elbow_deg)}
"""
import math
from nes_rig import ANKLE_Z

PEL_Z = 9.9


def P(**k):
    base = dict(pelvis=(0, 0, PEL_Z), lean=0, twist=0, roll=0, hip_yaw=0, head_pitch=0,
                R=dict(foot=(0.3, 2.4, ANKLE_Z)), L=dict(foot=(0.3, -2.4, ANKLE_Z)),
                armR=(0, 10, 20), armL=(0, 10, 20))
    base.update(k)
    return base


# ------------------------------------------------------------------ idle (4 frames)
def idle():
    out = []
    bob = [0.0, -0.45, -0.9, -0.45]
    for i in range(4):
        b = bob[i]
        out.append(P(pelvis=(0, 0, PEL_Z - 0.35 + b), lean=4,
                     R=dict(foot=(0.6, 2.7, ANKLE_Z), foot_yaw=12), L=dict(foot=(0.0, -2.7, ANKLE_Z), foot_yaw=-12),
                     armR=(4 + b * 2, 12 - b * 2, 25 - b * 6), armL=(-2 - b * 2, 12 - b * 2, 25 - b * 6),
                     head_pitch=-b * 2))
    return out


IDLE_MS = [260, 200, 260, 200]

# ------------------------------------------------------------------ run (8 frames)
RUN_D = 4.6  # px of body travel per frame -> stride = 8*D px per cycle (E/W at 16 px/m)


def run():
    d = RUN_D
    # right-foot track over the cycle (x rel. pelvis, z ankle), frames 0..7
    # 0 contact (front), 1 mid stance, 2 push off, 3 flight (toe off), 4 heel kick, 5 knee drive,
    # 6 reach, 7 extend (flight)
    track = [(d, 0.0, 6), (0.0, 0.0, 0), (-d, 0.0, -18), (-d * 1.5, 2.0, -40), (-d * 1.05, 5.4, -25),
             (0.6, 5.2, 10), (d * 1.35, 3.4, 5), (d * 1.55, 1.6, -4)]
    pel_z = [-0.6, -1.0, -0.5, 0.3, -0.6, -1.0, -0.5, 0.3]
    arm = [-1, -0.45, 0.45, 1, 1, 0.45, -0.45, -1]  # right arm forward amount (opposite to right leg)
    arm = [-math.cos(2 * math.pi * (i / 8)) for i in range(8)]
    out = []
    for i in range(8):
        r = track[i]
        l = track[(i + 4) % 8]
        a = arm[i]
        out.append(P(pelvis=(0, 0, PEL_Z + 0.7 + pel_z[i]), lean=12, twist=-8 * a,
                     R=dict(foot=(r[0], 2.1, ANKLE_Z + r[1]), foot_pitch=r[2]),
                     L=dict(foot=(l[0], -2.1, ANKLE_Z + l[1]), foot_pitch=l[2]),
                     armR=(-48 * a - 4, 14, 95 + 10 * a), armL=(48 * a - 4, 14, 95 - 10 * a)))
    return out


RUN_MS = [70] * 8

# ------------------------------------------------------------------ kick (7 frames), right foot
def kick():
    return [
        # 0 approach: last stride, plant foot reaching forward
        P(pelvis=(-0.5, 0, PEL_Z - 0.2), lean=14, twist=6,
          L=dict(foot=(2.6, -2.6, ANKLE_Z + 1.2), foot_pitch=-5), R=dict(foot=(-4.5, 2.2, ANKLE_Z + 1.2), foot_pitch=-30),
          armR=(-35, 25, 70), armL=(40, 25, 70)),
        # 1 plant + wind-up
        P(pelvis=(0, 0, PEL_Z - 0.8), lean=2, twist=-14,
          L=dict(foot=(2.0, -2.8, ANKLE_Z)), R=dict(foot=(-6.2, 2.0, ANKLE_Z + 4.8), foot_pitch=-50),
          armR=(-50, 35, 40), armL=(55, 45, 50)),
        # 2 full back-lift (anticipation): heel up behind, body leaning back
        P(pelvis=(-0.3, 0, PEL_Z - 1.0), lean=-6, twist=-20,
          L=dict(foot=(2.0, -2.8, ANKLE_Z)), R=dict(foot=(-5.4, 2.0, ANKLE_Z + 7.8), foot_pitch=-70, knee=(1, 0, -0.2)),
          armR=(-65, 40, 30), armL=(70, 50, 40)),
        # 3 contact: leg whips through, foot well ahead
        P(pelvis=(0.4, 0, PEL_Z - 0.6), lean=4, twist=14,
          L=dict(foot=(2.0, -2.8, ANKLE_Z)), R=dict(foot=(8.0, 1.4, ANKLE_Z + 1.0), foot_pitch=40),
          armR=(40, 40, 40), armL=(-45, 50, 30)),
        # 4 follow-through (high)
        P(pelvis=(0.8, 0, PEL_Z + 0.2), lean=-12, twist=18,
          L=dict(foot=(2.0, -2.8, ANKLE_Z + 0.5), foot_pitch=25), R=dict(foot=(7.0, 1.0, ANKLE_Z + 9.0), foot_pitch=10),
          armR=(55, 45, 30), armL=(-55, 55, 25)),
        # 5 recover: leg coming down
        P(pelvis=(0.8, 0, PEL_Z - 0.4), lean=2, twist=8,
          L=dict(foot=(2.0, -2.8, ANKLE_Z)), R=dict(foot=(5.6, 1.8, ANKLE_Z + 3.0), foot_pitch=5),
          armR=(20, 30, 45), armL=(-20, 35, 40)),
        # 6 settle (land forward)
        P(pelvis=(1.6, 0, PEL_Z - 0.4), lean=8, twist=2,
          L=dict(foot=(1.8, -2.7, ANKLE_Z)), R=dict(foot=(4.4, 2.4, ANKLE_Z)),
          armR=(8, 18, 30), armL=(-8, 18, 30)),
    ]


KICK_MS = [90, 90, 110, 60, 100, 100, 130]
KICK_CONTACT = 3

# ------------------------------------------------------------------ slide tackle (6 frames)
def _slide_full(var=0.0):
    return P(pelvis=(1.5 + var, 0, 3.0), lean=-58 - 4 * var, twist=-6,
             R=dict(foot=(11.5 + var, 1.6, ANKLE_Z - 0.1), foot_pitch=-12, knee=(0, 0.3, 1)),
             L=dict(foot=(3.6, -2.8, ANKLE_Z - 0.2), foot_pitch=-10, knee=(0.4, -0.2, 1)),
             armL=(-55, 45, 15), armR=(30 + 10 * var, 50, 50), head_pitch=40)


def slide():
    lunge = P(pelvis=(0.5, 0, PEL_Z - 2.4), lean=26, twist=4,
              L=dict(foot=(2.2, -2.6, ANKLE_Z)), R=dict(foot=(-4.5, 2.3, ANKLE_Z + 1.2), foot_pitch=-30),
              armR=(-40, 30, 60), armL=(40, 30, 60))
    drop = P(pelvis=(1.0, 0, 6.0), lean=-22, twist=-4,
             R=dict(foot=(8.6, 1.8, ANKLE_Z + 0.6), foot_pitch=-10, knee=(0.2, 0.3, 1)),
             L=dict(foot=(1.6, -2.6, ANKLE_Z), knee=(1, -0.2, 0.6)),
             armL=(-40, 40, 30), armR=(40, 45, 50), head_pitch=12)
    full = _slide_full(0)
    # smear: stretched pose between drop and full with ghost legs
    smear = P(pelvis=(1.4, 0, 4.2), lean=-42, twist=-5,
              R=dict(foot=(12.8, 1.7, ANKLE_Z), foot_pitch=-12, knee=(0, 0.3, 1)),
              L=dict(foot=(2.6, -2.7, ANKLE_Z), foot_pitch=-10, knee=(0.6, -0.2, 1)),
              armL=(-50, 45, 20), armR=(45, 50, 40), head_pitch=25)
    smear["_ghosts"] = [dict(R=dict(foot=(9.0, 1.8, ANKLE_Z + 0.5), foot_pitch=-10, knee=(0, 0.3, 1))),
                        dict(R=dict(foot=(6.0, 1.9, ANKLE_Z + 1.0), foot_pitch=-10, knee=(0, 0.3, 1)))]
    full2 = _slide_full(0.6)
    getup = P(pelvis=(1.2, 0, 6.2), lean=-6, twist=-2,
              R=dict(foot=(7.6, 1.8, ANKLE_Z), foot_pitch=-5, knee=(0.4, 0.3, 1)),
              L=dict(foot=(2.0, -2.7, ANKLE_Z), knee=(1, -0.2, 0.4)),
              armL=(-30, 35, 30), armR=(20, 35, 40), head_pitch=0)
    return [lunge, drop, smear, full, full2, getup]


SLIDE_MS = [90, 60, 50, 140, 140, 160]
# suggested engine displacement (m) per frame while the slide plays (sum ~ 2.4 m)
SLIDE_MOVE_M = [0.25, 0.45, 0.6, 0.55, 0.4, 0.15]

ANIMS = {
    "idle": (idle, IDLE_MS),
    "run": (run, RUN_MS),
    "kick": (kick, KICK_MS),
    "slide_tackle": (slide, SLIDE_MS),
}
