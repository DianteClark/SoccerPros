"""Match officials (one actor 'main'): referee + linesman gestures with hand props.
Recolour with a referee look (e.g. black/yellow kit). Category 'officials'.
"""
from base_anims import I0, C, Dn, Ps, Up, mirror, RUN

MOVES = {}


def reg(name, w=40, h=40):
    def deco(fn):
        MOVES[name] = (fn, w, h, 'officials')
        return fn
    return deco


def one(pose, ms, fx=()):
    return (dict(body=[(pose, 0, 0, 0)], fx=list(fx)), ms)


STAND = dict(I0)


@reg('ref_whistle')
def ref_whistle(d):
    up = dict(STAND, fa=150, fe=20, aspread=22, prop='whistle')
    blow = dict(up, torso=-4, head=-6)
    return [one(STAND, 160), one(dict(STAND, fa=165, fe=90, aspread=22), 80), one(up, 90),
            one(blow, 120, [('burst3', 0.0, 16.5, 2.2, 2.2, 'W', 'W')]), one(up, 90, [('burst3', 0.0, 16.5, 2.2, 3.0, 'W', 'G')]),
            one(blow, 120, [('burst3', 0.0, 16.5, 2.2, 2.2, 'W', 'W')]), one(dict(STAND, fa=165, fe=90, aspread=22), 90), one(STAND, 200)]


def _card(kind):
    def fn(d):
        reach = dict(STAND, torso=6, fa=200, fe=175, aspread=26)
        mid = dict(STAND, fa=95, fe=45, aspread=18, prop=kind)
        top = dict(STAND, torso=-6, head=-8, fa=4, fe=-4, aspread=12, prop=kind)
        hold = dict(top, torso=-4, head=-6)
        return [one(STAND, 140), one(reach, 120), one(mid, 80), one(top, 120, [('burst3', 0, 22, 0.6, 3.2, 'W', 'Y' if kind == 'card_y' else 'R')]),
                one(hold, 300), one(top, 300), one(mid, 100), one(STAND, 200)]
    return fn


MOVES['ref_card_yellow'] = (_card('card_y'), 40, 44, 'officials')
MOVES['ref_card_red'] = (_card('card_r'), 40, 44, 'officials')


@reg('ref_point')
def ref_point(d):
    point = dict(STAND, torso=4, fa=88, fe=86, aspread=8, ba=190, be=200)
    return [one(STAND, 140), one(dict(STAND, fa=130, fe=110, aspread=14), 80), one(point, 120), one(dict(point, torso=6), 400), one(STAND, 200)]


@reg('ref_advantage')
def ref_advantage(d):
    both = dict(STAND, fa=100, fe=80, ba=100, be=80, aspread=40)
    return [one(STAND, 120), one(dict(both, fa=130, ba=130, fe=120, be=120), 80), one(both, 300), one(dict(both, torso=8), 300), one(STAND, 200)]


@reg('linesman_flag_up')
def linesman_flag_up(d):
    f0 = dict(STAND, fa=4, fe=0, aspread=10, prop='flag')
    f1 = dict(f0, fa=10, fe=12)
    f2 = dict(f0, fa=-2, fe=-10)
    return [one(dict(STAND, fa=170, fe=150, prop='flag'), 120), one(dict(STAND, fa=90, fe=60, prop='flag'), 80),
            one(f0, 120), one(f1, 120), one(f2, 120), one(f1, 120), one(f0, 200)]


@reg('linesman_run')
def linesman_run(d):
    out = []
    for pose, ms in RUN:
        p = dict(pose, prop='flag', fa=pose.get('fa', 180) * 0.3 + 140, fe=pose.get('fe', 180) * 0.3 + 140)
        out.append(one(p, ms))
    return out


@reg('linesman_sidestep')
def linesman_sidestep(d):
    a = dict(STAND, torso=6, fl=170, fk=190, bl=190, bk=200, lspread=16, prop='flag', fa=175, fe=160)
    b = dict(STAND, torso=6, fl=180, fk=185, bl=180, bk=185, lspread=4, prop='flag', fa=172, fe=155, air=0.6)
    return [(dict(body=[(a, 0, 0, 0)]), 110), (dict(body=[(b, 0, 1.2, 0)]), 90), (dict(body=[(a, 0, 2.4, 0)]), 110), (dict(body=[(b, 0, 3.6, 0)]), 90)]
