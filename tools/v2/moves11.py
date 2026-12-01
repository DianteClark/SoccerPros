"""Batch 11: anime-style shots and passes."""
import math
from turnmoves import *
from base_anims import CROUCH, ARMS_UP

R = 'r'
MATE = 'B'     # teammate (explicit shirt, so not the move's main player)
FIRE = ('Y', 'O', 'R')
ICE = ('W', 'L', 'L')
WIND = dict(torso=6, bl=176, bk=180, fl=255, fk=262, ffoot=215, fa=65, fe=40, ba=160, be=135, aspread=42)
STRIKE = dict(torso=-14, bl=176, bk=180, fl=80, fk=65, fa=30, fe=10, ba=210, be=220, aspread=40)
FOLLOW = dict(torso=-20, bl=176, bk=180, fl=45, fk=35, fa=25, fe=5, ba=215, be=225, aspread=40)
SIDEFOOT = dict(torso=-4, bl=178, bk=180, fl=115, fk=100, ffoot=150, fa=70, fe=50, ba=200, be=210, aspread=40)


def meteor_volley(d):
    """Ball falls out of the sky; leaps and smashes it down-and-forward like a meteor."""
    f = []
    f.append((dict(body=[(dict(ST, head=-22), 0, 0, 0)], ball=(0.6, 30, 9, 0), fx=[('arc3', [(0.6, 38, 12), (0.6, 30, 9)], 'W')]), 140))
    f.append((dict(body=[(dict(CROUCH, head=-18), 0, 0, 0)], ball=(0.6, 22, 6.5, 1),
                    fx=[('arc3', [(0.6, 30, 9), (0.6, 22, 6.5)], 'W'), ('ring', 0, 0, 4, 'G')]), 120))
    f.append((dict(body=[(dict(WIND, torso=-10, air=6, fa=20, fe=0, ba=40, be=20, aspread=55), 0, 0, 0)], ball=(0.6, 16, 4.6, 2),
                    fx=[('aura', ('Y', 'O'))], pre=[('ring', 0, 0, 6, 'W')]), 150))
    f.append((dict(body=[(dict(STRIKE, torso=-24, air=7.5), 0, 0, 0.4)], ball=(0.6, 12, 3.6, 0),
                    fx=[('aura', ('Y',)), ('burst3', 0.6, 12 + BR, 3.6, 8, 'W', 'Y')]), 230))
    f.append((dict(body=[(dict(FOLLOW, torso=-28, air=6), 0, 0, 0.6)], ball=(0.6, 6, 11, 1),
                    fx=[('trail3', 0.6, 6, 11, 0.6, 12, 3.6, FIRE, 8)]), 70))
    f.append((dict(body=[(dict(FOLLOW, torso=-10, air=2.5), 0, 0, 0.8)], ball=(0.6, 1, 18, 2),
                    fx=[('trail3', 0.6, 1, 18, 0.6, 8, 8, FIRE, 8), ('ring', 0.6, 18, 4, 'O')]), 70))
    f.append((dict(body=[(dict(ST, torso=6), 0, 0, 1.0)], ball=(0.6, 3, 25, 0),
                    fx=[('trail3', 0.6, 3, 25, 0.6, 1, 17, ('O', 'R'), 6), ('dust', 0, 1.0)]), 260))
    return f


def curl_bullet(d):
    """Wraps the foot round it - the ball bends wide in a spiralling arc and whips back in."""
    f = []
    path = [(0.4, 1.5, 4), (3.4, 2.5, 8), (5.2, 3.2, 12), (5.0, 3.4, 16), (3.0, 3.0, 20), (0.0, 2.4, 24)]
    f.append((dict(body=[(RUNC, 0, -1.2, -6)], ball=(0.4, 0, 2.2, 0)), 90))
    f.append((dict(body=[(dict(WIND, torso=10), 1, -0.6, -1.6)], ball=(0.4, 0, 2.2, 0)), 150))
    f.append((dict(body=[(dict(STRIKE, fl=95, fk=80), 1, -0.4, -1.4)], ball=(0.4, 0, 2.6, 1),
                    fx=[('burst3', 0.4, BR, 2.6, 6, 'W', 'L')]), 180))
    for k in range(2, len(path)):
        x, h, z = path[k]
        fx = [('arc3', [(p[0], p[1], p[2]) for p in path[:k + 1]], 'L')]
        for j in range(max(1, k - 1), k + 1):
            a0, a1 = path[j - 1], path[j]
            fx.append(('trail3', a1[0], a1[1], a1[2], a0[0], a0[1], a0[2], ICE, 5))
        f.append((dict(body=[(dict(FOLLOW if k < 4 else ST), 1, -0.4, -1.2)], ball=(x, h, z, k % 3),
                        fx=fx + [('smear', x, h + BR, z, 3, k * 1.1, 'W')]), 70 if k < len(path) - 1 else 260))
    return f


def knuckle_drive(d):
    """No-spin power drive - the ball wobbles side to side in mid-flight."""
    f = []
    wob = [(0.4, 1, 3), (1.6, 3, 7), (-1.4, 4.5, 11), (1.8, 5, 15), (-1.6, 4.6, 19), (1.0, 3.6, 23)]
    f.append((dict(body=[(RUNC, 0, 0, -6)], ball=(0.4, 0, 2.2, 0)), 90))
    f.append((dict(body=[(dict(WIND, torso=14, fl=262, fk=262), 0, 0, -1.6)], ball=(0.4, 0, 2.2, 0), fx=[('aura', ('L',))]), 160))
    f.append((dict(body=[(dict(STRIKE, fl=100, fk=95, ffoot=60), 0, 0, -1.2)], ball=(0.4, 0.6, 2.8, 0),
                    fx=[('burst3', 0.4, 0.6 + BR, 2.8, 7, 'W', 'Y'), ('ring', 0.4, 2.8, 4, 'W')]), 200))
    for k in range(2, len(wob)):
        x, h, z = wob[k]
        fx = []
        for j in range(1, k + 1):
            a0, a1 = wob[j - 1], wob[j]
            fx.append(('trail3', a1[0], a1[1], a1[2], a0[0], a0[1], a0[2], ('W', 'G'), 3))
        f.append((dict(body=[(dict(STRIKE if k < 4 else ST, fl=110, fk=110), 0, 0, -1.2)], ball=(x, h, z, 0),
                        fx=fx), 70 if k < len(wob) - 1 else 260))
    return f


def laser_through_pass(d):
    """No-look pass threaded through two defenders as a beam of light, straight onto a runner."""
    f = []
    defs = [(dict(DEF), 4, -3.2, 12, R), (dict(DEF), 4, 3.2, 12.5, R)]
    mate = lambda p, z: (p, 0, 0.6, z, MATE)
    f.append((dict(body=[(dict(ST, head=0), 7, 0, 0)] + defs + [mate(RUNC, 19)], ball=(0.4, 0, 2.4, 0)), 140))
    f.append((dict(body=[(dict(WIND, torso=4, fl=235, fk=245), 7, 0, 0)] + defs + [mate(RUNU, 20.5)], ball=(0.4, 0, 2.4, 0)), 140))
    f.append((dict(body=[(SIDEFOOT, 7, 0, 0.2)] + defs + [mate(RUNC, 22)], ball=(0.4, 0.5, 6, 1),
                    fx=[('trail3', 0.4, 0.5, 6, 0.4, 0, 2.4, ICE, 3), ('burst3', 0.4, BR, 2.6, 4, 'W', 'L')]), 60))
    f.append((dict(body=[(SIDEFOOT, 7, 0, 0.2), (dict(DEF, head=12), 4, -3.2, 12, R), (dict(DEF, head=12), 4, 3.2, 12.5, R), mate(RUNU, 23.5)],
                    ball=(0.4, 0.5, 15, 2), fx=[('trail3', 0.4, 0.5, 15, 0.4, 0.5, 3, ICE, 3)]), 60))
    f.append((dict(body=[(ST, 7, 0, 0.2), (dict(I0, head=12), 5, -3.2, 12, R), (dict(I0, head=12), 3, 3.2, 12.5, R), mate(RUNC, 25)],
                    ball=(0.5, 0, 26.2, 0), fx=[('trail3', 0.5, 0.5, 26.2, 0.4, 0.5, 14, ICE, 3), ('burst3', 0.5, BR, 26.2, 4, 'W', 'L')]), 120))
    f.append((dict(body=[(ST, 7, 0, 0.2), (dict(I0), 6, -3.2, 12, R), (dict(I0), 2, 3.2, 12.5, R), mate(RUNU, 27)],
                    ball=(0.6, 0, 30.0, 1)), 260))
    return f


def no_look_heel_pass(d):
    """Running forward, flicks a back-heel pass behind him to a trailing teammate without looking."""
    f = []
    mate = lambda p, x, z: (p, 0, x, z, MATE)
    f.append((dict(body=[(RUNC, 0, 0, -2), mate(RUNU, -4.2, -12)], ball=(0.4, 0, 1.8, 0)), 90))
    f.append((dict(body=[(RUNU, 0, 0, 0.5), mate(RUNC, -4.2, -10)], ball=(0.4, 0, 3.0, 1)), 90))
    f.append((dict(body=[(dict(ST, torso=14, bl=210, bk=300, bfoot=320, fa=200, fe=220, ba=150, be=110, aspread=40), 0, 0, 2.5),
                         mate(RUNU, -4.2, -8)], ball=(0.2, 0, 2.2, 2), fx=[('burst3', 0.2, BR, 2.2, 4, 'W', 'L')]), 160))
    f.append((dict(body=[(RUNC, 0, 0, 4.5), mate(RUNC, -4.2, -6.5)], ball=(-1.4, 0.4, -1.8, 0),
                    fx=[('trail3', -1.4, 0.4, -1.8, 0.2, 0, 2.2, ('W', 'L'), 3)]), 70))
    f.append((dict(body=[(RUNU, 0, 0, 7.0), mate(RUNU, -4.2, -5.0)], ball=(-3.4, 0, -5.2, 1),
                    fx=[('trail3', -3.4, 0.4, -5.2, -1.2, 0.4, -1, ('W', 'L'), 3), ('burst3', -3.4, BR, -5.2, 4, 'W', 'L')]), 90))
    f.append((dict(body=[(RUNC, 0, 0, 9.5), mate(RUNC, -4.0, -3.2)], ball=(-3.8, 0, -0.6, 2)), 220))
    return f


def lob_through(d):
    """Chips a soft lob over the defender's head into the path of a runner."""
    f = []
    path = [(0.4, 1, 3.4), (0.6, 10, 8), (0.9, 15, 13), (1.2, 13, 18), (1.5, 5, 22.5), (1.6, 0, 24.5)]
    defn = lambda p: (p, 4, 0.2, 12, R)
    mate = lambda p, x, z: (p, 0, x, z, MATE)
    f.append((dict(body=[(ST, 0, 0, 0), defn(DEF), mate(RUNC, 5.5, 15)], ball=(0.4, 0, 2.6, 0)), 140))
    f.append((dict(body=[(dict(WIND, torso=4, fl=240, fk=250), 0, 0, 0), defn(DEF), mate(RUNU, 5.0, 17)], ball=(0.4, 0, 2.6, 0)), 120))
    f.append((dict(body=[(dict(SIDEFOOT, fl=110, fk=80, ffoot=40, torso=-10), 0, 0, 0.2), defn(DEF), mate(RUNC, 4.4, 19)],
                    ball=path[1][:3] + (1,), fx=[('arc3', path[:2], 'W')]), 100))
    for k, (px, ph, pz) in enumerate(path[2:], start=2):
        f.append((dict(body=[(ST, 0, 0, 0.2), defn(dict(DEF, head=-25 if k < 4 else 0, torso=4)),
                             mate(RUNU if k % 2 else RUNC, max(1.6, 4.4 - 0.7 * (k - 1)), 19 + 1.4 * (k - 1))],
                        ball=(px, ph, pz, k % 3), fx=[('arc3', path[:k + 1], 'W')]), 100 if k < len(path) - 1 else 260))
    return f


MOVES3.update({
    'meteor_volley': (meteor_volley, 64, 96),
    'curl_bullet': (curl_bullet, 72, 88),
    'knuckle_drive': (knuckle_drive, 64, 88),
    'laser_through_pass': (laser_through_pass, 72, 112),
    'no_look_heel_pass': (no_look_heel_pass, 64, 80),
    'lob_through': (lob_through, 72, 104),
})


def stretch(fn, k):
    """Spread a scene along the line of play (z) by factor k - for long passes."""
    ZI = {'trail3': (3, 6), 'burst3': (3,), 'ring': (2,), 'lines': (2,), 'trail': (2, 4), 'smear': (3,), 'vortex': (3,), 'dust': (2,)}

    def fx_(e):
        e = list(e)
        if e[0] in ZI:
            for i in ZI[e[0]]:
                e[i] = e[i] * k
        elif e[0] == 'arc3':
            e[1] = [(x, h, z * k) for x, h, z in e[1]]
        elif e[0] == 'swoosh':
            e[1] = [(x, z * k) for x, z in e[1]]
        return tuple(e)

    def body_(b):
        b = list(b); b[3] = b[3] * k; return tuple(b)

    def inner(d):
        out = []
        for parts, dur in fn(d):
            p = dict(parts)
            for key in ('body', 'ghost'):
                if key in p:
                    p[key] = [body_(b) for b in p[key]]
            for key in ('fx', 'pre'):
                if key in p:
                    p[key] = [fx_(e) for e in p[key]]
            if 'ball' in p:
                bx, bh, bz, sp = p['ball']; p['ball'] = (bx, bh, bz * k, sp)
            out.append((p, dur))
        return out
    return inner


MOVES3['laser_through_pass'] = (stretch(laser_through_pass, 1.8), 88, 136)
MOVES3['lob_through'] = (stretch(lob_through, 1.8), 88, 128)
