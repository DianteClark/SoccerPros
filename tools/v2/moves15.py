"""Extra goal celebrations (one actor 'main')."""
from base_anims import I0, mirror, R1, R2, R3, R4

MOVES = {}


def one(pose, ms, fx=(), x=0.0, z=0.0, turn=0):
    return (dict(body=[(pose, turn, x, z)], fx=list(fx)), ms)


def reg(name, w=40, h=44):
    def deco(fn):
        MOVES[name] = (fn, w, h, 'celebrations')
        return fn
    return deco


STAND = dict(I0)


def jog_in(z0=-6.0):
    out = []
    for k, p in enumerate((R1, R2, R3, R4, mirror(R1), mirror(R2))):
        out.append(one(p, 70, z=z0 + k * 1.0))
    return out


@reg('point_to_sky')
def point_to_sky(d):
    up = dict(STAND, torso=-8, head=-14, fa=8, fe=0, ba=8, be=0, aspread=20)
    up2 = dict(up, fa=4, ba=170, be=160, head=-18)
    return jog_in() + [one(dict(STAND, torso=4, fa=120, fe=80, ba=120, be=80), 90, z=0), one(up, 380, z=0),
                       one(up2, 260, z=0, fx=[('burst3', 0, 22, 0, 2.5, 'W', 'Y')]), one(up, 300, z=0), one(up2, 300, z=0)]


@reg('shush')
def shush(d):
    sh = dict(STAND, torso=-2, head=-4, fa=150, fe=18, ba=186, be=196, aspread=20)
    return jog_in() + [one(dict(STAND, torso=6), 90, z=0), one(sh, 500, z=0), one(dict(sh, head=6, torso=2), 260, z=0),
                       one(dict(sh, head=-8, torso=-4), 260, z=0), one(sh, 400, z=0)]


@reg('muscle_flex')
def muscle_flex(d):
    flex = dict(STAND, torso=-4, head=-6, fa=95, fe=10, ba=95, be=10, aspread=78, lspread=14)
    flex2 = dict(flex, fe=-10, be=-10, torso=-7, head=-10)
    return jog_in() + [one(dict(STAND, torso=8, lspread=14), 90, z=0), one(flex, 260, z=0, fx=[('aura', ('Y', 'O'))]),
                       one(flex2, 160, z=0, fx=[('aura', ('Y', 'O'))]), one(flex, 200, z=0, fx=[('aura', ('Y', 'O'))]),
                       one(flex2, 160, z=0, fx=[('aura', ('Y', 'O'))]), one(flex, 300, z=0)]


@reg('knee_punch')
def knee_punch(d):
    kneel = dict(torso=10, ground=2.5, fl=110, fk=220, bl=170, bk=270, bfoot=250, fa=170, fe=150, ba=190, be=170, aspread=26)
    wind = dict(kneel, fa=60, fe=10, torso=0, head=-8)
    punch = dict(kneel, fa=170, fe=175, torso=22, head=10)
    fist = dict(kneel, fa=10, fe=-5, torso=-6, head=-18)
    return jog_in() + [one(dict(R2, torso=20), 80, z=0), one(kneel, 160, z=0, fx=[('dust', 0, 0.5)]), one(wind, 160, z=0),
                       one(punch, 90, z=0, fx=[('burst3', 2.0, 1.0, 2.0, 3.5, 'W', 'Y'), ('dust', 1, 2.5)]), one(punch, 200, z=0),
                       one(fist, 500, z=0, fx=[('burst3', 0, 17, 0.5, 2.5, 'W', 'Y')])]
