"""Batch 12+: the big skill expansion (shots, passes, crosses, throw-ins, crossovers,
defending, keeping). Built from small templates so there can be lots of them.

MOVES[name] = (fn, frame_w, frame_h, category)   (frame size in v1 units; export doubles)
"""
import math
from base_anims import I0, C, Up, mirror, CROUCH, ARMS_UP, READY, F as FALL_SEQ, T as SLIDE_SEQ
from turnmoves import ST, DEF, RUNC, RUNU, RUNM, LUNGE

R, MATE, KP, KPM = 'r', 'B', 'P', 'P*'
FIRE, ICE, WHITE, GOLD, VIOLET = ('Y', 'O', 'R'), ('W', 'L', 'L'), ('W', 'G'), ('W', 'Y', 'Y'), ('W', 'L', 'B')
DOWN = dict(FALL_SEQ[3][0]); DOWN.pop('dz', None)
SLIDE = dict(SLIDE_SEQ[2][0]); SLIDE.pop('dz', None)

WIND = dict(torso=6, bl=176, bk=180, fl=255, fk=262, ffoot=215, fa=65, fe=40, ba=160, be=135, aspread=42)
STRIKE = dict(torso=-14, bl=176, bk=180, fl=80, fk=65, fa=30, fe=10, ba=210, be=220, aspread=40)
FOLLOW = dict(torso=-20, bl=176, bk=180, fl=45, fk=35, fa=25, fe=5, ba=215, be=225, aspread=40)
SIDEFOOT = dict(torso=-4, bl=178, bk=180, fl=115, fk=100, ffoot=150, fa=70, fe=50, ba=200, be=210, aspread=40)
KDIVE = dict(torso=82, head=-8, fl=255, fk=262, bl=245, bk=258, fa=80, fe=70, ba=95, be=85, aspread=30, lspread=10)
JUMP = dict(torso=0, fl=175, fk=200, bl=185, bk=215, fa=20, fe=10, ba=20, be=10, aspread=30)

MOVES = {}


def reg(name, w, h, cat):
    def deco(fn):
        MOVES[name] = (fn, w, h, cat)
        return fn
    return deco


def fr(body, ball=None, fx=(), ms=100, ghost=(), pre=()):
    p = dict(body=list(body), fx=list(fx))
    if ball is not None:
        p['ball'] = ball
    if ghost:
        p['ghost'] = list(ghost)
    if pre:
        p['pre'] = list(pre)
    return (p, ms)


def flight(path, cols, width=5, spin0=0):
    """frames' ball + trail for a list of ball positions after contact"""
    out = []
    for k in range(1, len(path)):
        (x0, h0, z0), (x1, h1, z1) = path[k - 1], path[k]
        out.append(((x1, h1, z1, (spin0 + k) % 3), [('trail3', x1, h1, z1, x0, h0, z0, cols, width)]))
    return out


def keeper_at(z, pose, turn=4, x=0.0):
    return (pose, turn, x, z, KP)


# ================================================================ SHOTS
def shot(wind=WIND, strike=STRIKE, follow=FOLLOW, path=None, cols=FIRE, width=6, approach=True, keeper=True,
         dive=1, aura=None, burst=('W', 'Y'), turn=0, contact_h=0.0, extra_wind_frames=1, ring=False):
    path = path or [(0.4, contact_h, 3.2), (0.4, 2.5, 9), (0.6, 4, 15), (0.8, 5, 21), (1.0, 5.5, 26)]
    KZ = 24

    def fn(d):
        f = []
        kp = lambda pose, x=0.0: [keeper_at(KZ, pose, 4, x)] if keeper else []
        if approach:
            f.append(fr([(RUNC, turn, 0, -6)] + kp(READY), (path[0][0], 0, path[0][2], 0), ms=90))
            f.append(fr([(RUNU, turn, 0, -3.5)] + kp(READY), (path[0][0], 0, path[0][2], 0), ms=90))
        for i in range(extra_wind_frames):
            f.append(fr([(wind, turn, 0, -1.2)] + kp(dict(READY, torso=20)), (path[0][0], 0, path[0][2], 0),
                        [('aura', aura)] if aura else [], ms=150))
        cx, ch, cz = path[0]
        hit = [('burst3', cx, ch + 3, cz, 6, burst[0], burst[1])] + ([('ring', cx, cz, 5, 'W')] if ring else [])
        f.append(fr([(strike, turn, 0, -1.0)] + kp(dict(READY, torso=24)), (cx, ch, cz, 0), hit + ([('aura', aura)] if aura else []), ms=200))
        fl = flight(path, cols, width)
        for i, (ball, fx) in enumerate(fl):
            kpose = dict(KDIVE, air=2.5) if i >= 1 else dict(READY, torso=24)
            body = [(follow if i < 2 else dict(ST, torso=4), turn, 0, -1.0)] + kp(kpose, -dive * 2.5 * min(i, 2))
            if keeper and i >= 1:
                body[-1] = keeper_at(KZ, kpose, 4 + (2 if dive > 0 else 6) % 8, -dive * 2.5 * min(i, 2))
            f.append(fr(body, ball, fx, ms=70 if i < len(fl) - 1 else 260))
        return f
    return fn


reg('power_shot', 72, 120, 'shots')(shot())
reg('finesse_curl', 72, 120, 'shots')(shot(cols=ICE, width=4, path=[(0.4, 0, 3.2), (2.6, 2.5, 9), (3.8, 4, 15), (3.0, 4.6, 21), (1.0, 4.4, 26)]))
reg('chip_shot', 72, 120, 'shots')(shot(strike=dict(SIDEFOOT, fl=110, fk=80, ffoot=40, torso=-10), cols=WHITE, width=3,
                                         path=[(0.4, 0, 3.2), (0.4, 8, 10), (0.4, 13, 16), (0.4, 11, 21), (0.4, 5, 25)], dive=-1))
reg('toe_poke', 64, 110, 'shots')(shot(wind=dict(ST, torso=10, fl=200, fk=230), strike=dict(STRIKE, fl=100, fk=95, ffoot=100), cols=WHITE, width=3,
                                       path=[(0.4, 0, 2.6), (0.4, 0.8, 9), (0.4, 1.2, 16), (0.4, 1.2, 22), (0.4, 1.2, 26)], extra_wind_frames=0))
reg('trivela', 72, 120, 'shots')(shot(strike=dict(STRIKE, lspread=-18, ffoot=30), cols=VIOLET, width=5,
                                      path=[(0.4, 0, 3.2), (-2.2, 2.2, 9), (-3.2, 3.6, 15), (-2.4, 4.2, 21), (0.0, 4.2, 26)], dive=-1))
reg('rabona', 72, 120, 'shots')(shot(wind=dict(WIND, lspread=-22, torso=12), strike=dict(STRIKE, lspread=-28, bl=170, torso=-8),
                                     cols=GOLD, width=5, aura=('W',), path=[(0.4, 0, 3.0), (0.2, 2.4, 9), (0.0, 3.6, 15), (-0.2, 4.2, 21), (-0.4, 4.4, 26)]))
reg('thunder_strike', 72, 128, 'shots')(shot(aura=('Y', 'O'), cols=FIRE, width=8, ring=True, extra_wind_frames=2,
                                             path=[(0.4, 0, 3.2), (0.4, 2.0, 10), (0.4, 3.0, 17), (0.4, 3.5, 24), (0.4, 3.5, 30)]))
reg('half_volley', 72, 120, 'shots')(shot(approach=False, contact_h=1.2, cols=FIRE, width=6,
                                          path=[(0.4, 1.2, 3.2), (0.4, 3.0, 9), (0.5, 4.2, 15), (0.6, 4.8, 21), (0.7, 5.0, 26)]))
reg('panenka', 72, 120, 'shots')(shot(strike=dict(SIDEFOOT, fl=105, fk=80, ffoot=30, torso=-8), cols=WHITE, width=3, dive=1,
                                      path=[(0.4, 0, 3.2), (0.4, 5, 9), (0.4, 8, 15), (0.4, 7, 21), (0.4, 4, 26)]))
reg('scissor_volley', 72, 120, 'shots')(shot(approach=False, wind=dict(WIND, torso=-30, air=4, fa=60, ba=120), contact_h=5,
                                             strike=dict(STRIKE, torso=-40, air=5, fl=60, fk=55, bl=200, bk=230), turn=6,
                                             path=[(0.4, 5, 2.5), (0.4, 5, 9), (0.4, 4.5, 15), (0.4, 4, 21), (0.4, 3.6, 26)], cols=FIRE, aura=('Y',)))
reg('header_power', 64, 120, 'shots')(shot(approach=False, wind=dict(JUMP, torso=-15, air=3, head=-15), contact_h=10,
                                           strike=dict(JUMP, torso=24, air=4, head=20, fa=210, ba=210), follow=dict(JUMP, torso=20, air=2),
                                           path=[(0, 10, 1.6), (0, 7, 8), (0, 5, 14), (0, 3.5, 20), (0, 2.5, 25)], cols=WHITE, width=4))


@reg('scorpion_kick', 72, 112, 'shots')
def scorpion_kick(d):
    """Dives forward and flicks the ball in over his own back with the heels."""
    f = []
    f.append(fr([(RUNC, 0, 0, -5)], (0.3, 8, 6, 0), [('arc3', [(0.3, 14, 10), (0.3, 8, 6)], 'W')], 100))
    f.append(fr([(dict(KDIVE, torso=60, air=1.5), 0, 0, -1)], (0.3, 5, 3.5, 1), [], 100))
    sc = dict(torso=95, head=-25, fl=-20, fk=-50, bl=-10, bk=-40, bfoot=-120, ffoot=-120, fa=150, fe=130, ba=150, be=130, aspread=40, air=1.2)
    f.append(fr([(sc, 0, 0, 1.5)], (0.3, 6.5, 0.8, 2), [('burst3', 0.3, 9.5, 0.8, 6, 'W', 'Y'), ('aura', ('Y',))], 230))
    for i, (ball, fx) in enumerate(flight([(0.3, 6.5, 0.8), (0.3, 9, 7), (0.3, 8, 14), (0.3, 6, 21)], GOLD, 5)):
        f.append(fr([(dict(sc, air=0.6) if i == 0 else DOWN, 0, 0, 2.5)], ball, fx, 80 if i < 2 else 260))
    return f


# ================================================================ PASSES / CROSSES
def pass_move(strike=SIDEFOOT, path=None, cols=WHITE, width=3, mate_path=None, defenders=(), turn=0, wind=None, approach=False, mturn=0):
    path = path or [(0.4, 0, 3), (0.4, 0.4, 9), (0.5, 0.4, 15), (0.6, 0.2, 20)]
    mate_path = mate_path or [(2.5, 22)] * 8

    def fn(d):
        f = []
        mates = lambda i: [(RUNC if i % 2 else RUNU, mturn, mate_path[min(i, len(mate_path) - 1)][0], mate_path[min(i, len(mate_path) - 1)][1], MATE)]
        defs = [(dict(DEF), 4, x, z, R) for x, z in defenders]
        if approach:
            f.append(fr([(RUNC, turn, 0, -5)] + defs + mates(0), (path[0][0], 0, path[0][2], 0), ms=90))
        f.append(fr([(wind or dict(WIND, fl=232, fk=245), turn, 0, -1)] + defs + mates(1), (path[0][0], 0, path[0][2], 0), ms=130))
        f.append(fr([(strike, turn, 0, -0.8)] + defs + mates(2), path[0] + (0,), [('burst3', path[0][0], path[0][1] + 3, path[0][2], 4, 'W', 'L')], ms=110))
        fl = flight(path, cols, width)
        for i, (ball, fx) in enumerate(fl):
            f.append(fr([(dict(ST, torso=4), turn, 0, -0.8)] + defs + mates(3 + i), ball, fx, ms=80 if i < len(fl) - 1 else 220))
        return f
    return fn


def S2(fn, k=1.8):
    from moves11 import stretch
    return stretch(fn, k)


reg('short_pass', 72, 120, 'passes')(S2(pass_move(mate_path=[(0.5, 20)] * 8, path=[(0.4, 0, 3), (0.4, 0.2, 8), (0.4, 0.2, 13), (0.5, 0, 18.5)])))
reg('driven_pass', 72, 128, 'passes')(S2(pass_move(strike=STRIKE, cols=('W', 'L'), width=4, mate_path=[(1, 26)] * 8,
                                                   path=[(0.4, 0, 3), (0.5, 1.5, 10), (0.6, 2, 17), (0.8, 1, 24.5)])))
reg('long_ball', 80, 140, 'passes')(S2(pass_move(strike=dict(STRIKE, torso=-22), wind=WIND, cols=WHITE, width=3, mate_path=[(2, 30)] * 8,
                                                 path=[(0.4, 0, 3), (0.8, 8, 10), (1.2, 13, 17), (1.6, 12, 23), (2.0, 4, 28.5)])))
reg('whipped_cross', 96, 120, 'passes')(S2(pass_move(strike=dict(STRIKE, torso=-10, lspread=12), cols=ICE, width=4, turn=2, mturn=0,
                                                     mate_path=[(14, 10), (14, 11), (14.5, 12), (15, 12.5), (15, 13), (15, 13.5), (15, 14)],
                                                     path=[(0.4, 0, 3), (3, 4, 6), (7, 6, 9), (11, 5.5, 11.5), (14, 4, 13)], approach=True)))
reg('outside_foot_pass', 72, 120, 'passes')(S2(pass_move(strike=dict(SIDEFOOT, lspread=-20, ffoot=40), cols=VIOLET, width=3,
                                                         mate_path=[(-4, 20)] * 8, path=[(0.4, 0, 3), (-1, 0.4, 8), (-2.6, 0.4, 13), (-3.8, 0.2, 18)])))
reg('switch_of_play', 112, 120, 'passes')(S2(pass_move(strike=dict(STRIKE, torso=-18), wind=WIND, cols=WHITE, width=3, turn=6,
                                                       mate_path=[(-26, 6)] * 8, path=[(0.4, 0, 3), (-6, 8, 4), (-12, 12, 5), (-18, 10, 5.5), (-24, 3, 6)])))
reg('backheel_pass', 64, 110, 'passes')(S2(pass_move(strike=dict(ST, torso=14, bl=210, bk=300, bfoot=320, fa=200, fe=220, ba=150, be=110),
                                                     wind=dict(RUNU), cols=WHITE, width=3, mate_path=[(-1.5, -16)] * 8, mturn=4,
                                                     path=[(0.2, 0, -0.4), (0.0, 0.2, -5), (-0.6, 0.2, -10), (-1.2, 0, -14)], approach=True)))
reg('through_ball', 72, 128, 'passes')(S2(pass_move(cols=('W', 'L'), width=3, defenders=[(-3, 11), (3, 11.5)], mate_path=[(4, 14), (3.5, 16), (3, 18), (2.5, 20), (2, 22), (1.5, 24)],
                                                    path=[(0.4, 0, 3), (0.6, 0.2, 9), (0.9, 0.2, 15), (1.2, 0.1, 21), (1.5, 0, 25)])))


@reg('one_two', 96, 120, 'passes')
def one_two(d):
    """Plays it into a teammate, spins off, gets it straight back."""
    f = []
    M = lambda pose, t=6: (pose, t, 9, 9, MATE)
    df = (dict(DEF), 4, 0.5, 11, R)
    f.append(fr([(SIDEFOOT, 0, 0, 0), M(ST), df], (0.4, 0, 3, 0), [('burst3', 0.4, 3, 3, 4, 'W', 'L')], 110))
    f.append(fr([(RUNC, 0, 0.4, 2), M(ST), df], (4.6, 0, 6, 1), [('trail3', 4.6, 0, 6, 0.4, 0, 3, WHITE, 3)], 80))
    f.append(fr([(RUNU, 0, 0.8, 5), M(SIDEFOOT), (dict(DEF, torso=20), 4, 0.8, 10, R)], (8.4, 0, 8.4, 2), [('burst3', 8.4, 3, 8.4, 4, 'W', 'L')], 110))
    f.append(fr([(RUNC, 0, 1.6, 9), M(ST), (dict(DEF, torso=24), 3, 0.8, 10, R)], (5, 0, 13, 0), [('trail3', 5, 0, 13, 8.4, 0, 8.4, WHITE, 3)], 80))
    f.append(fr([(RUNU, 0, 2.6, 14), M(dict(ST, fa=20, fe=0)), (dict(I0), 2, 0.8, 10, R)], (2.8, 0, 17.4, 1), [('lines', 2.6, 14, 0, 0, 1)], 80))
    f.append(fr([(RUNC, 0, 2.8, 18.5), M(dict(ST, fa=20, fe=0)), (dict(I0), 1, 0.8, 10, R)], (2.9, 0, 22, 2), [('lines', 2.8, 18.5, 1, 0, 1)], 220))
    return f


# ================================================================ THROW-INS
THROW_HOLD = dict(I0, torso=-4, fa=-4, fe=-18, ba=-4, be=-18, aspread=12)


@reg('long_throw', 72, 128, 'set_pieces')
def long_throw(d):
    f = []
    for i, z in enumerate((-8, -5.5, -3)):
        f.append(fr([(dict(RUNC if i % 2 == 0 else RUNU, fa=-4, fe=-18, ba=-4, be=-18, aspread=12), 0, 0, z)], (0, 18.2, z - 0.4, 0), ms=90))
    f.append(fr([(dict(torso=-24, head=-10, fl=150, fk=168, bl=200, bk=196, fa=-35, fe=-80, ba=-35, be=-80, aspread=12), 0, 0, -1)], (0, 16.5, -3.4, 1), [('aura', ('W',))], 170))
    f.append(fr([(dict(torso=16, fl=155, fk=175, bl=200, bk=215, fa=70, fe=85, ba=70, be=85, aspread=14), 0, 0, -0.6)], (0, 12, 5, 2), [('burst3', 0, 15, 3, 5, 'W', 'Y')], 90))
    for i, (ball, fx) in enumerate(flight([(0, 12, 5), (0, 14, 12), (0, 13, 18), (0, 9, 24), (0, 4, 29)], WHITE, 3)):
        f.append(fr([(dict(ST, torso=10, fa=130, fe=130, ba=130, be=130), 0, 0, -0.6)], ball, fx, 80 if i < 3 else 240))
    return f


@reg('flip_throw', 72, 136, 'set_pieces')
def flip_throw(d):
    """Front-flip throw-in: plants the ball, flips over it, launches it on landing."""
    from base_anims import spin, TUCK
    f = []
    f.append(fr([(dict(RUNC, fa=100, fe=95, ba=100, be=95, aspread=14), 0, 0, -6)], (0, 8, -3.5, 0), ms=90))
    f.append(fr([(dict(CROUCH, torso=60, fa=130, fe=150, ba=130, be=150), 0, 0, -3)], (0, 2.2, -0.6, 1), [('dust', 0, -0.5)], 110))
    for k, (ang, air, z) in enumerate([(90, 6, -1.5), (180, 9, 0), (270, 7, 1.5)]):
        f.append(fr([(dict(spin(TUCK, ang), air=air), 0, 0, z)], (0, 2.2, -0.6, k % 3) if k == 0 else (0, air + 6, z + 0.5, k % 3),
                    [('smear', 0, air + 6, z, 6, k * 1.3)], 90))
    f.append(fr([(dict(torso=18, fl=150, fk=180, bl=200, bk=215, fa=70, fe=85, ba=70, be=85, aspread=14), 0, 0, 2.5)], (0, 12, 8, 0),
                [('burst3', 0, 15, 6, 6, 'W', 'Y'), ('dust', 0, 2.5)], 160))
    for i, (ball, fx) in enumerate(flight([(0, 12, 8), (0, 14, 14), (0, 12, 20), (0, 7, 26)], GOLD, 4)):
        f.append(fr([(dict(ST, torso=8, fa=130, fe=130, ba=130, be=130), 0, 0, 2.5)], ball, fx, 80 if i < 2 else 240))
    return f


# ================================================================ CROSSOVERS / DRIBBLES
def dribble_seq(steps, defender=None, frame=(72, 96)):
    """steps: list of (pose, turn, x, z, ball(x,z), fx, ms)."""
    def fn(d):
        out = []
        for i, (pose, turn, x, z, b, fx, ms) in enumerate(steps):
            body = [(pose, turn, x, z)]
            if defender:
                dp, dt, dx, dz = defender(i)
                body.append((dp, dt, dx, dz, R))
            ghost = []
            if i > 0 and any(e[0] == 'lines' for e in fx):
                p0 = steps[i - 1]
                ghost = [(p0[0], p0[1], p0[2], p0[3])]
            out.append(fr(body, (b[0], 0, b[1], i % 3) if b else None, fx, ms, ghost))
        return out
    return fn


def lungdef(seq):
    return lambda i: seq[min(i, len(seq) - 1)]


SOLE = dict(ST, torso=4, fl=128, fk=150, ffoot=95, aspread=45)
CUT = dict(LUNGE, torso=30)

reg('cruyff_turn', 72, 96, 'dribbles')(dribble_seq([
    (RUNC, 0, 0, -4, (0.4, -0.5), [], 90),
    (dict(WIND, fl=240, fk=250), 0, 0, -1.5, (0.4, 1.8), [], 140),
    (dict(SOLE, fl=160, fk=200, ffoot=200, lspread=-10, torso=16), 0, 0, -1.2, (-0.2, -1.4), [('swoosh', [(0.4, 1.8), (0.2, 0.2), (-0.2, -1.4)])], 130),
    (CUT, 4, -0.4, -1.6, (-0.4, -4.2), [('dust', -0.4, -1.6)], 120),
    (RUNC, 4, -0.4, -4.8, (-0.4, -8.6), [('lines', -0.4, -4.8, 0, 0, -1)], 80),
    (RUNU, 4, -0.4, -9.4, (-0.4, -13.2), [('lines', -0.4, -9.4, 1, 0, -1)], 220)],
    defender=lungdef([(DEF, 4, 0, 10), (dict(DEF, torso=24, fl=140, fk=130), 4, 0, 8), (dict(DEF, torso=30, fl=130, fk=120), 4, 0, 6.5),
                      (dict(DEF, torso=20), 4, 0, 6.5), (dict(I0, head=10), 4, 0, 6.5), (dict(I0), 3, 0, 6.5)])))

reg('la_croqueta', 72, 96, 'dribbles')(dribble_seq([
    (ST, 0, 0, 0, (0.8, 3.4), [], 140),
    (dict(SOLE, fl=150, fk=160, ffoot=60, lspread=24), 0, 0, 0.2, (-1.6, 3.6), [('swoosh', [(0.8, 3.4), (-1.6, 3.6)])], 80),
    (dict(ST, torso=20, aspread=55), 7, -1.8, 1.6, (-2.4, 6.4), [('swoosh', [(-1.6, 3.6), (-2.4, 6.4)])], 80),
    (RUNC, 0, -2.4, 6, (-2.4, 10.4), [('lines', -2.4, 6, 0, 0, 1)], 80),
    (RUNU, 0, -2.4, 10.6, (-2.4, 15), [('lines', -2.4, 10.6, 1, 0, 1)], 220)],
    defender=lungdef([(DEF, 4, 0.4, 11), (dict(DEF, torso=22, fl=150, fk=150, lspread=30), 4, 1.2, 10), (dict(DEF, torso=26, fl=140, fk=140, lspread=34), 4, 1.6, 10),
                      (dict(DEF, torso=14), 3, 1.6, 10), (dict(I0), 2, 1.6, 10)])))

reg('body_feint', 72, 96, 'dribbles')(dribble_seq([
    (RUNC, 0, 0, -4, (0.4, -0.4), [], 90),
    (dict(ST, torso=18, aspread=70, fa=120, fe=100), 1, 0.6, -1.2, (0.4, 2.2), [], 160),
    (dict(ST, torso=14, aspread=70, ba=120, be=100), 7, -0.2, -0.6, (0.0, 3.0), [], 110),
    (CUT, 1, 0.8, 0.6, (2.8, 5.8), [('swoosh', [(0.0, 3.0), (2.8, 5.8)]), ('dust', 0.8, 0.6)], 110),
    (RUNC, 1, 2.6, 5, (4.6, 9.6), [('lines', 2.6, 5, 0, 0.45, 0.9)], 80),
    (RUNU, 1, 4.6, 9.6, (6.4, 14.2), [('lines', 4.6, 9.6, 1, 0.45, 0.9)], 220)],
    defender=lungdef([(DEF, 4, 0, 11), (dict(DEF, torso=18, fl=150, fk=150, lspread=28), 4, 1.4, 10.5), (dict(DEF, torso=24, fl=150, fk=150, lspread=30), 4, -1.4, 10.5),
                      (dict(DEF, torso=28, fl=140, fk=140, lspread=34), 4, -1.8, 10.5), (dict(I0, head=10), 3, -1.8, 10.5), (dict(I0), 2, -1.8, 10.5)])))

reg('scissors', 72, 96, 'dribbles')(dribble_seq([
    (RUNC, 0, 0, -4, (0.4, -0.4), [], 90),
    (dict(ST, torso=-6, fl=100, fk=140, ffoot=60, lspread=-30, aspread=60), 0, 0, -1.4, (0.4, 2.4), [('arc3', [(2.4, 0.5, 2.8), (1.0, 3.0, 3.2), (-1.2, 0.5, 2.8)])], 120),
    (dict(ST, torso=-6, bl=100, bk=140, bfoot=60, lspread=-30, aspread=60), 0, 0, -1.0, (0.4, 2.6), [('arc3', [(-1.6, 0.5, 2.8), (0.0, 3.0, 3.2), (2.0, 0.5, 2.8)])], 120),
    (CUT, 7, -0.4, 0, (-2.8, 4.8), [('swoosh', [(0.4, 2.6), (-2.8, 4.8)]), ('dust', -0.4, 0)], 110),
    (RUNC, 7, -2.6, 4.2, (-4.4, 8.6), [('lines', -2.6, 4.2, 0, -0.45, 0.9)], 80),
    (RUNU, 7, -4.4, 8.6, (-6.0, 13), [('lines', -4.4, 8.6, 1, -0.45, 0.9)], 220)],
    defender=lungdef([(DEF, 4, 0, 11), (dict(DEF, torso=20, fl=150, fk=150, lspread=28), 4, -1.4, 10.5), (dict(DEF, torso=22, fl=150, fk=150, lspread=28), 4, 1.4, 10.5),
                      (dict(DEF, torso=26, fl=140, fk=140, lspread=34), 4, 1.8, 10.5), (dict(I0, head=10), 5, 1.8, 10.5), (dict(I0), 6, 1.8, 10.5)])))

reg('drag_back_turn', 72, 96, 'dribbles')(dribble_seq([
    (RUNC, 0, 0, -3, (0.4, 0.6), [], 90),
    (SOLE, 0, 0, -0.6, (0.4, 1.8), [], 120),
    (dict(SOLE, torso=-10, fl=150, fk=175, air=0.8), 0, 0, -0.6, (0.4, -1.6), [('swoosh', [(0.4, 1.8), (0.4, -1.6)])], 120),
    (dict(ST, torso=16, aspread=55), 3, -0.6, -1.2, (-1.4, -3.4), [], 110),
    (RUNC, 4, -1.4, -3.6, (-1.6, -7.6), [('lines', -1.4, -3.6, 0, 0, -1)], 80),
    (RUNU, 4, -1.6, -7.8, (-1.8, -11.8), [('lines', -1.6, -7.8, 1, 0, -1)], 220)],
    defender=lungdef([(dict(RUNC), 4, 0, 10), (dict(RUNU), 4, 0, 7.5), (dict(DEF, torso=30, fl=130, fk=115), 4, 0, 5),
                      (dict(DEF, torso=26), 4, 0, 4.5), (dict(I0, head=10), 3, 0, 4.5), (dict(I0), 3, 0, 4.5)])))

reg('heel_chop', 72, 96, 'dribbles')(dribble_seq([
    (RUNC, 0, 0, -4, (0.4, -0.4), [], 90),
    (RUNU, 0, 0, -1.6, (0.4, 1.8), [], 90),
    (dict(ST, torso=20, fl=185, fk=260, ffoot=300, lspread=-24, aspread=55), 0, 0.2, 0.6, (-1.8, 1.4), [('swoosh', [(0.4, 1.8), (-1.8, 1.4)]), ('burst3', -0.6, 3, 1.4, 3, 'W', 'L')], 130),
    (CUT, 6, -1.0, 1.0, (-4.6, 1.2), [('dust', -1.0, 1.0)], 110),
    (RUNC, 6, -5.4, 1.2, (-9.6, 1.2), [('lines', -5.4, 1.2, 0, -1, 0)], 80),
    (RUNU, 6, -10.4, 1.2, (-14.6, 1.2), [('lines', -10.4, 1.2, 1, -1, 0)], 220)],
    defender=lungdef([(dict(RUNC), 0, 3.8, -3), (dict(RUNU), 0, 3.4, -0.4), (dict(DEF, torso=26), 7, 2.6, 1.4), (dict(SLIDE), 0, 2.4, 3.2), (dict(SLIDE), 0, 2.4, 5.0), (DOWN, 0, 2.4, 5.2)])))

reg('ball_roll_sole', 72, 96, 'dribbles')(dribble_seq([
    (ST, 0, 0, 0, (0.8, 3.0), [], 120),
    (dict(SOLE, lspread=-14), 0, -0.4, 0.2, (-0.6, 3.0), [('swoosh', [(0.8, 3.0), (-0.6, 3.0)])], 90),
    (dict(SOLE, lspread=-20, torso=8), 7, -1.4, 0.4, (-2.0, 3.2), [('swoosh', [(-0.6, 3.0), (-2.0, 3.2)])], 90),
    (dict(SOLE, lspread=-24, torso=10), 6, -2.6, 0.6, (-3.4, 3.4), [('swoosh', [(-2.0, 3.2), (-3.4, 3.4)])], 90),
    (CUT, 0, -3.4, 1.6, (-3.4, 6.6), [('dust', -3.4, 1.6)], 110),
    (RUNC, 0, -3.4, 6, (-3.4, 10.4), [('lines', -3.4, 6, 0, 0, 1)], 220)],
    defender=lungdef([(DEF, 4, 0, 11), (dict(DEF), 4, -0.8, 11), (dict(DEF), 4, -1.8, 11), (dict(DEF, torso=24, fl=150, fk=150, lspread=30), 4, -2.6, 11),
                      (dict(DEF, torso=26, fl=140, fk=140), 4, -2.0, 10.6), (dict(I0), 3, -2.0, 10.6)])))

reg('sombrero_flick', 72, 112, 'dribbles')(dribble_seq([
    (ST, 0, 0, 0, (0.4, 3.0), [], 140),
    (dict(ST, torso=-4, fl=120, fk=90, ffoot=30), 0, 0, 0.2, None, [('arc3', [(0.4, 1, 3.4), (0.4, 8, 6)], 'W')], 110),
    (RUNC, 0, 1.6, 3.0, None, [('arc3', [(0.4, 1, 3.4), (0.4, 9, 6), (0.4, 12, 9)], 'W')], 100),
    (RUNU, 0, 3.4, 7.0, None, [('arc3', [(0.4, 1, 3.4), (0.4, 9, 6), (0.4, 12, 9), (0.4, 8, 12.5)], 'W')], 100),
    (RUNC, 0, 2.4, 11.2, (0.6, 14.2), [('ring', 0.6, 14.2, 2.5, 'W')], 100),
    (RUNU, 0, 1.2, 14.4, (0.8, 18), [('lines', 1.2, 14.4, 1, 0, 1)], 220)],
    defender=lungdef([(DEF, 4, 0.4, 10), (dict(DEF, torso=20), 4, 0.4, 9), (dict(DEF, head=-30, torso=0), 4, 0.4, 9), (dict(DEF, head=-30, torso=0), 4, 0.4, 9),
                      (dict(I0, head=-10), 5, 0.4, 9), (dict(I0), 6, 0.4, 9)])))


def _airball(fn, track):
    """patch the ball height for frames that carry None ball (flick moves)"""
    def inner(d):
        out = fn(d)
        res = []
        for i, (p, ms) in enumerate(out):
            if 'ball' not in p and i < len(track) and track[i]:
                p = dict(p); p['ball'] = track[i] + (i % 3,)
            res.append((p, ms))
        return res
    return inner


MOVES['sombrero_flick'] = (_airball(MOVES['sombrero_flick'][0], [None, (0.4, 8, 6), (0.4, 12, 9), (0.4, 8, 12.5)]), 72, 112, 'dribbles')

reg('around_the_world', 64, 112, 'dribbles')(lambda d: [
    fr([(dict(ST, fl=140, fk=100, ffoot=30), 0, 0, 0)], (0.6, 4, 2.6, 0), [], 120),
    fr([(dict(ST, fl=150, fk=150, ffoot=60, lspread=40, torso=-6), 0, 0, 0)], (0.6, 7, 2.6, 1), [('smear', 0.6, 4, 1.5, 3.5, 0.0)], 90),
    fr([(dict(ST, fl=120, fk=160, ffoot=60, lspread=-30, torso=-6), 0, 0, 0)], (0.6, 6, 2.6, 2), [('smear', 0.6, 4, 1.5, 3.5, 1.6)], 90),
    fr([(dict(ST, fl=130, fk=110, ffoot=40), 0, 0, 0)], (0.6, 3, 2.6, 0), [('smear', 0.6, 4, 1.5, 3.5, 3.2)], 90),
    fr([(dict(ST, fl=140, fk=100, ffoot=30), 0, 0, 0)], (0.6, 8, 2.6, 1), [('burst3', 0.6, 11, 2.6, 4, 'W', 'Y')], 120),
    fr([(dict(ST, head=-20), 0, 0, 0)], (0.6, 12, 2.4, 2), [], 160),
    fr([(dict(ST, fl=150, fk=120, ffoot=60), 0, 0, 0)], (0.6, 3, 2.6, 0), [], 260)])

# ================================================================ DEFENDING
reg('standing_tackle', 72, 96, 'defense')(lambda d: [
    fr([(DEF, 0, 0, 0), (RUNC, 4, 0, 10, R)], (0, 0, 6.6, 0), [], 90),
    fr([(dict(DEF, torso=20), 0, 0, 0.6), (RUNU, 4, 0, 7.5, R)], (0, 0, 4.6, 1), [], 90),
    fr([(dict(LUNGE, torso=26), 0, 0, 0.8), (dict(RUNC), 4, 0, 6.5, R)], (0, 0, 3.6, 2), [('burst3', 0, 3, 3.6, 5, 'W', 'Y')], 200),
    fr([(dict(ST, torso=16), 0, 0, 1), (dict(I0, head=10, fa=40, fe=20), 4, 0.6, 6.0, R)], (0, 0, 2.0, 0), [('dust', 0, 1)], 130),
    fr([(RUNC, 4, 0.2, 0.4), (dict(I0, fa=200, ba=160), 3, 0.6, 6.0, R)], (0.2, 0, -3.0, 1), [('lines', 0.2, 0.4, 0, 0, -1)], 80),
    fr([(RUNU, 4, 0.2, -4.0), (dict(I0), 4, 0.6, 6.0, R)], (0.2, 0, -7.4, 2), [('lines', 0.2, -4.0, 1, 0, -1)], 220)])

reg('jockey_backpedal', 64, 96, 'defense')(lambda d: [
    fr([(dict(DEF, torso=12, aspread=55), 0, 0, -0.6 * i), (RUNC if i % 2 else RUNU, 4, 0.4 * (-1) ** i, 9 - 1.2 * i, R)],
       (0.4 * (-1) ** i, 0, 6 - 1.2 * i, i % 3), [], 110) for i in range(6)])

reg('block_cross', 72, 112, 'defense')(lambda d: [
    fr([(DEF, 0, 0, 0), (WIND, 6, 4, 9, R)], (3.2, 0, 9, 0), [], 140),
    fr([(dict(DEF, torso=18, fl=140, fk=160, lspread=30), 7, -0.4, 1.2), (STRIKE, 6, 4, 9, R)], (1.6, 2, 7.4, 1), [('trail3', 1.6, 2, 7.4, 3.2, 0, 9, WHITE, 4)], 90),
    fr([(dict(SLIDE, torso=-30), 7, -0.8, 2.2), (STRIKE, 6, 4, 9, R)], (0.2, 1.2, 5.6, 2), [('burst3', 0.2, 4.2, 5.6, 6, 'W', 'Y'), ('ring', 0, 5.4, 4, 'W')], 220),
    fr([(dict(SLIDE, torso=-35), 7, -1.0, 2.6), (dict(ST, head=10), 6, 4, 9, R)], (1.4, 4, 10.6, 0), [('arc3', [(0.2, 1.2, 5.6), (1.0, 4, 8), (1.4, 4, 10.6)], 'W')], 120),
    fr([(DOWN, 7, -1.2, 2.8), (dict(I0, fa=-10, fe=-150, ba=-10, be=-150, aspread=40), 6, 4, 9, R)], (2.0, 1, 14, 1), [], 260)])

reg('sliding_block', 72, 104, 'defense')(lambda d: [
    fr([(RUNC, 0, 0, -6), (WIND, 4, 0, 13, R)], (0, 0, 10.4, 0), [], 90),
    fr([(dict(T_POSE := dict(SLIDE_SEQ[1][0]), torso=-12), 0, 0, -3), (STRIKE, 4, 0, 13, R)], (0, 1.2, 7, 1),
       [('trail3', 0, 1.2, 7, 0, 0.5, 10.4, FIRE, 6)], 90),
    fr([(SLIDE, 0, 0, 0.5), (FOLLOW, 4, 0, 13, R)], (0, 1.0, 4.2, 2), [('burst3', 0, 4, 4.2, 7, 'W', 'Y'), ('dust', 0, 1.2), ('ring', 0, 4, 5, 'W')], 240),
    fr([(SLIDE, 0, 0, 2.0), (dict(ST, head=10), 4, 0, 13, R)], (0.8, 6, 2.6, 0), [('arc3', [(0, 1, 4.2), (0.6, 5, 3.4), (0.8, 6, 2.6)], 'W'), ('dust', 0, 2.6)], 120),
    fr([(dict(SLIDE_SEQ[4][0]), 0, 0, 2.6), (dict(I0, fa=-10, fe=-150, ba=-10, be=-150, aspread=40), 4, 0, 13, R)], (1.4, 1, -1, 1), [], 260)])

reg('diving_header_clear', 72, 104, 'defense')(lambda d: [
    fr([(dict(ST, head=-20), 0, 0, 0)], (0, 9, 12, 0), [('arc3', [(0, 14, 18), (0, 9, 12)], 'W')], 110),
    fr([(dict(KDIVE, torso=55, air=1.5, fa=230, ba=230), 0, 0, 1.5)], (0, 6, 6.5, 1), [('arc3', [(0, 9, 12), (0, 6, 6.5)], 'W')], 90),
    fr([(dict(KDIVE, torso=86, air=3, fa=240, fe=255, ba=240, be=255), 0, 0, 3.5)], (0, 6, 7.6, 2), [('burst3', 0, 9, 7.6, 6, 'W', 'Y')], 220),
    fr([(dict(KDIVE, torso=92, air=1.5, fa=240, fe=255, ba=240, be=255), 0, 0, 5)], (3, 9, 4, 0), [('trail3', 3, 9, 4, 0, 6, 7.6, WHITE, 4)], 90),
    fr([(DOWN, 0, 0, 6.5)], (7, 11, -1, 1), [('trail3', 7, 11, -1, 3, 9, 4, WHITE, 4), ('dust', 0, 6.5)], 260)])

reg('shoulder_shield_steal', 72, 96, 'defense')(lambda d: [
    fr([(RUNC, 0, -2.2, -2), (RUNC, 0, 0.6, 0, R)], (0.8, 0, 3.6, 0), [], 90),
    fr([(RUNU, 0, -1.4, 0.4), (RUNU, 0, 0.8, 2.4, R)], (0.9, 0, 6.0, 1), [], 90),
    fr([(dict(RUNC, torso=30, fa=200, ba=110, be=80, aspread=60), 1, -0.4, 2.8), (dict(RUNC, torso=-10, head=-15), 7, 1.6, 3.8, R)], (1.0, 0, 7.4, 2), [('burst3', 0.6, 9, 3.4, 4, 'W', 'Y')], 200),
    fr([(dict(RUNU, torso=26), 0, 0.4, 5.4), (dict(SIT), 7, 2.8, 4.2, R)], (0.8, 0, 9.6, 0), [('dust', 2.8, 4.2)], 110),
    fr([(RUNC, 0, 0.6, 8.6), (dict(SIT), 7, 2.8, 4.2, R)], (0.8, 0, 12.8, 1), [('lines', 0.6, 8.6, 0, 0, 1)], 220)])

SIT = dict(FALL_SEQ[1][0]); SIT.pop('dz', None)
MOVES['shoulder_shield_steal'] = (MOVES['shoulder_shield_steal'][0], 72, 96, 'defense')

# ================================================================ GOALKEEPING
reg('keeper_high_catch', 64, 120, 'keeper')(lambda d: [
    fr([(READY, 0, 0, 0, KPM)], (0, 16, 12, 0), [('arc3', [(0, 20, 18), (0, 16, 12)], 'W')], 110),
    fr([(dict(JUMP, air=2, fa=10, fe=-10, ba=10, be=-10), 0, 0, 0.6, KPM)], (0, 15, 6, 1), [('arc3', [(0, 16, 12), (0, 15, 6)], 'W')], 90),
    fr([(dict(JUMP, air=4, fa=5, fe=0, ba=5, be=0, aspread=18), 0, 0, 1.0, KPM)], (0, 14.6, 1.8, 2), [('burst3', 0, 17.6, 1.8, 4, 'W', 'L')], 200),
    fr([(dict(JUMP, air=2.5, fa=150, fe=45, ba=150, be=45, aspread=16), 0, 0, 1.0, KPM)], (0, 10.2, 1.4, 2), [], 120),
    fr([(dict(I0, fa=150, fe=45, ba=150, be=45, aspread=16), 0, 0, 1.0, KPM)], (0, 7.6, 1.4, 2), [('dust', 0, 1.0)], 300)])

reg('keeper_low_dive', 72, 96, 'keeper')(lambda d: [
    fr([(READY, 0, 0, 0, KPM)], (-3, 0.4, 12, 0), [('trail3', -3, 0.4, 12, -2, 0.3, 18, FIRE, 5)], 100),
    fr([(dict(KDIVE, torso=70, air=1.0), 6, -1.6, 0.6, KPM)], (-4.6, 0.4, 5, 1), [('trail3', -4.6, 0.4, 5, -3, 0.4, 12, FIRE, 5)], 90),
    fr([(dict(KDIVE, torso=88, air=0.4, fa=85, fe=150, ba=95, be=160), 6, -3.2, 0.8, KPM)], (-6.0, 0.2, 1.6, 2), [('burst3', -6.0, 3.2, 1.6, 6, 'W', 'Y'), ('dust', -3.2, 0.8)], 230),
    fr([(dict(KDIVE, torso=90, ground=1.4, fa=110, fe=165, ba=120, be=170), 6, -3.6, 0.8, KPM)], (-5.6, 0, 1.4, 2), [], 300)])

reg('keeper_tip_post', 72, 120, 'keeper')(lambda d: [
    fr([(READY, 0, 0, 0, KPM)], (4, 9, 12, 0), [('trail3', 4, 9, 12, 2.5, 7, 18, FIRE, 5)], 100),
    fr([(dict(KDIVE, torso=55, air=4, fa=20, fe=0), 2, 1.8, 0.6, KPM)], (5.4, 10, 5, 1), [('trail3', 5.4, 10, 5, 4, 9, 12, FIRE, 5)], 90),
    fr([(dict(KDIVE, torso=70, air=6, fa=10, fe=-10, ba=40, be=20), 2, 3.2, 0.8, KPM)], (6.6, 11, 1.4, 2), [('burst3', 6.6, 14, 1.4, 5, 'W', 'Y')], 220),
    fr([(dict(KDIVE, torso=80, air=3), 2, 3.8, 0.8, KPM)], (9, 12, -1.5, 0), [('arc3', [(6.6, 11, 1.4), (8, 13, 0), (9, 12, -1.5)], 'W')], 110),
    fr([(DOWN, 2, 4.2, 0.8, KPM)], (11, 6, -4, 1), [('dust', 4.2, 0.8)], 300)])

reg('keeper_sweeper_clear', 72, 112, 'keeper')(lambda d: [
    fr([(READY, 0, 0, -4, KPM), (RUNC, 4, 0.6, 14, R)], (0.6, 0, 9, 0), [], 100),
    fr([(RUNC, 0, 0, -1, KPM), (RUNU, 4, 0.6, 12, R)], (0.6, 0, 6.6, 1), [('lines', 0, -1, 0, 0, 1)], 80),
    fr([(RUNU, 0, 0, 2, KPM), (RUNC, 4, 0.6, 10.5, R)], (0.6, 0, 5.2, 2), [('lines', 0, 2, 1, 0, 1)], 80),
    fr([(dict(STRIKE, torso=-20), 0, 0, 1.6, KPM), (dict(RUNU, torso=-6), 4, 0.6, 9.5, R)], (0.6, 0.6, 4.6, 0), [('burst3', 0.6, 3.6, 4.6, 7, 'W', 'Y'), ('aura', ('Y',))], 220),
    fr([(FOLLOW, 0, 0, 1.6, KPM), (dict(I0, head=-20), 4, 0.6, 9.5, R)], (2, 10, 12, 1), [('trail3', 2, 10, 12, 0.6, 0.6, 4.6, FIRE, 6)], 80),
    fr([(dict(ST), 0, 0, 1.6, KPM), (dict(I0, head=-30), 3, 0.6, 9.5, R)], (3.4, 15, 19, 2), [('trail3', 3.4, 15, 19, 2, 10, 12, ('O', 'R'), 5)], 260)])

reg('keeper_star_block', 72, 104, 'keeper')(lambda d: [
    fr([(READY, 0, 0, 0, KPM), (RUNC, 4, 0.4, 9, R)], (0.4, 0, 5.6, 0), [], 100),
    fr([(dict(READY, torso=24), 0, 0, 1, KPM), (WIND, 4, 0.4, 7.5, R)], (0.4, 0, 4.4, 1), [], 120),
    fr([(dict(torso=4, fl=150, fk=158, bl=210, bk=202, lspread=36, fa=60, fe=40, ba=60, be=40, aspread=80, air=0.8), 0, 0, 1.6, KPM), (STRIKE, 4, 0.4, 7.5, R)],
       (0.4, 3, 2.8, 2), [('burst3', 0.4, 6, 2.8, 7, 'W', 'Y'), ('aura', ('L', 'W')), ('ring', 0, 1.6, 5, 'W')], 240),
    fr([(dict(torso=4, fl=150, fk=158, bl=210, bk=202, lspread=36, fa=60, fe=40, ba=60, be=40, aspread=80), 0, 0, 1.6, KPM), (dict(ST, head=10), 4, 0.4, 7.5, R)],
       (3.4, 6, 8, 0), [('arc3', [(0.4, 3, 2.8), (2, 6, 5.5), (3.4, 6, 8)], 'W')], 120),
    fr([(dict(I0, **ARMS_UP), 0, 0, 1.6, KPM), (dict(I0, fa=-10, fe=-150, ba=-10, be=-150, aspread=40), 4, 0.4, 7.5, R)], (6, 1, 12, 1), [], 280)])

reg('keeper_penalty_save', 72, 120, 'keeper')(lambda d: [
    fr([(dict(READY, torso=6, fa=100, fe=110, ba=100, be=110, aspread=70), 0, 0, 0, KPM), (WIND, 4, 0.4, 14, R)], (0.4, 0, 11.2, 0), [], 200),
    fr([(dict(READY, torso=14), 0, 0, 0, KPM), (STRIKE, 4, 0.4, 14, R)], (2.2, 2.4, 6.6, 1), [('trail3', 2.2, 2.4, 6.6, 0.4, 0, 11.2, FIRE, 5)], 90),
    fr([(dict(KDIVE, torso=62, air=3), 2, 1.8, 0.4, KPM), (FOLLOW, 4, 0.4, 14, R)], (3.6, 4, 2.4, 2), [('trail3', 3.6, 4, 2.4, 2.2, 2.4, 6.6, FIRE, 5)], 90),
    fr([(dict(KDIVE, torso=78, air=3.5), 2, 3.0, 0.4, KPM), (FOLLOW, 4, 0.4, 14, R)], (4.6, 5, 0.8, 0), [('burst3', 4.6, 8, 0.8, 7, 'W', 'Y'), ('aura', ('W',))], 240),
    fr([(DOWN, 2, 3.8, 0.4, KPM), (dict(I0, fa=-10, fe=-150, ba=-10, be=-150, aspread=40), 4, 0.4, 14, R)], (7, 2, 4, 1),
       [('arc3', [(4.6, 5, 0.8), (6, 6, 2.5), (7, 2, 4)], 'W')], 300)])

reg('keeper_drop_kick', 64, 128, 'keeper')(lambda d: [
    fr([(dict(I0, fa=100, fe=95, ba=100, be=95, aspread=14, ball='hands'), 0, 0, -1, KPM)], None, [], 140),
    fr([(dict(torso=-4, bl=178, bk=180, fl=235, fk=285, fa=120, fe=110, ba=60, be=40, aspread=40), 0, 0, -0.6, KPM)], (0, 2, 3.4, 1), [], 110),
    fr([(dict(STRIKE, fl=100, fk=90), 0, 0, -0.4, KPM)], (0, 0.4, 3.6, 2), [('burst3', 0, 3.4, 3.6, 6, 'W', 'Y'), ('dust', 0, 3.6)], 200),
    fr([(FOLLOW, 0, 0, -0.4, KPM)], (0, 8, 9, 0), [('trail3', 0, 8, 9, 0, 0.4, 3.6, WHITE, 4)], 80),
    fr([(dict(ST), 0, 0, -0.4, KPM)], (0, 15, 15, 1), [('trail3', 0, 15, 15, 0, 8, 9, WHITE, 4)], 260)])
