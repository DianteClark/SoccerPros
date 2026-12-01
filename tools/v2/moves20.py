"""v3.3 flashy multi-actor cut-in moves for A / S tier abilities (original, generic anime-football style).
Full-screen cut-ins: they include the ball, opponents, team-mates and big FX.
MOVES[name] = (fn, w, h, category, extra) - extra carries tier + suggested ability type.
"""
from base_anims import I0, ARMS_UP, READY
from turnmoves import ST, DEF, RUNC, RUNU, LUNGE
from moves12 import (fr, flight, keeper_at, WIND, STRIKE, FOLLOW, SIDEFOOT, KDIVE, JUMP, DOWN, SLIDE, R, MATE, KPM,
                     FIRE, ICE, WHITE, GOLD, VIOLET)

MOVES = {}
EMERALD = ('W', 'G', 'G')
LIGHTNING = ('W', 'L', 'B')
MAGENTA = ('W', 'K', 'K')


def reg(name, w, h, cat, tier, kind, note):
    def deco(fn):
        MOVES[name] = (fn, w, h, cat, dict(cutin=True, tier=tier, ability_type=kind, note=note))
        return fn
    return deco


KZ = 24


def _kp(pose, x=0.0, turn=4):
    return keeper_at(KZ, pose, turn, x)


# ================================================================ SHOTS
@reg('phoenix_drive', 72, 128, 'shots', 'S', 'power', 'S-tier power shot: flame aura charge, ground ring, blazing comet that bends the keeper\'s gloves.')
def phoenix_drive(d):
    f = []
    f.append(fr([(RUNC, 0, 0, -6), _kp(READY)], (0.4, 0, 3.2, 0), [], 90))
    f.append(fr([(RUNU, 0, 0, -3.5), _kp(READY)], (0.4, 0, 3.2, 0), [('aura', ('Y', 'O'))], 90))
    f.append(fr([(WIND, 0, 0, -1.2), _kp(dict(READY, torso=20))], (0.4, 0, 3.2, 0), [('aura', ('Y', 'O')), ('ring', 0, -1.2, 6, 'O')], 160))
    f.append(fr([(WIND, 0, 0, -1.2), _kp(dict(READY, torso=22))], (0.4, 0, 3.2, 0), [('aura', ('O', 'R')), ('ring', 0, -1.2, 8, 'Y'),
                                                                                    ('burst3', 0.4, 6, 3.2, 3, 'W', 'O')], 120))
    f.append(fr([(STRIKE, 0, 0, -1.0), _kp(dict(READY, torso=24))], (0.4, 0, 3.2, 0),
                [('burst3', 0.4, 3, 3.2, 8, 'W', 'O'), ('ring', 0.4, 3.2, 7, 'Y'), ('aura', ('Y', 'O'))], 220))
    path = [(0.4, 0, 3.2), (0.4, 2.5, 9), (0.4, 3.6, 15), (0.4, 4.2, 21), (0.4, 4.4, 26)]
    for i, (ball, fx) in enumerate(flight(path, FIRE, 9)):
        kp = _kp(dict(KDIVE, air=2.5), -2.5 * min(i, 2), 6) if i >= 1 else _kp(dict(READY, torso=24))
        if i == 3:
            fx = fx + [('burst3', 0.4, 7.4, 24, 7, 'W', 'Y')]
        f.append(fr([(FOLLOW if i < 2 else dict(ST, torso=4), 0, 0, -1.0), kp], ball, fx, 70 if i < 3 else 280))
    return f


@reg('twin_comet', 72, 128, 'shots', 'A', 'technique', 'A-tier: the strike splits into two glowing comets (ice + violet) that rejoin at the goal.')
def twin_comet(d):
    f = []
    f.append(fr([(RUNC, 0, 0, -5), _kp(READY)], (0.4, 0, 3.2, 0), [], 90))
    f.append(fr([(WIND, 0, 0, -1.2), _kp(dict(READY, torso=20))], (0.4, 0, 3.2, 0), [('aura', ('L', 'K'))], 150))
    f.append(fr([(STRIKE, 0, 0, -1.0), _kp(dict(READY, torso=24))], (0.4, 0, 3.2, 0), [('burst3', 0.4, 3, 3.2, 6, 'W', 'K')], 200))
    A = [(0.4, 0, 3.2), (-2.6, 2.4, 9), (-3.4, 3.6, 15), (-2.0, 4.2, 21), (0.2, 4.4, 26)]
    B = [(0.4, 0, 3.2), (3.4, 2.4, 9), (4.2, 3.6, 15), (2.6, 4.2, 21), (0.6, 4.4, 26)]
    for i in range(1, len(A)):
        fx = [('trail3', A[i][0], A[i][1], A[i][2], A[i - 1][0], A[i - 1][1], A[i - 1][2], ICE, 5),
              ('trail3', B[i][0], B[i][1], B[i][2], B[i - 1][0], B[i - 1][1], B[i - 1][2], VIOLET, 5)]
        kp = _kp(dict(KDIVE, air=2.5), 2.5 if i % 2 else -2.5, 2 if i % 2 else 6) if i >= 2 else _kp(dict(READY, torso=26))
        ball = (A[i][0], A[i][1], A[i][2], i % 3) if i < len(A) - 1 else (0.4, 4.4, 26, 0)
        if i == len(A) - 1:
            fx.append(('burst3', 0.4, 7.4, 26, 6, 'W', 'K'))
        f.append(fr([(FOLLOW if i < 2 else dict(ST, torso=4), 0, 0, -1.0), kp], ball, fx, 80 if i < len(A) - 1 else 280))
    return f


@reg('cyclone_rise', 72, 136, 'shots', 'S', 'speed', 'S-tier: a spinning upward strike wrapped in a vortex that dips viciously under the bar.')
def cyclone_rise(d):
    f = []
    f.append(fr([(RUNC, 0, 0, -5), _kp(READY)], (0.4, 0, 3.0, 0), [('lines', 0, -5, 0, 0, 1)], 80))
    f.append(fr([(dict(WIND, torso=-6), 1, 0, -1.4), _kp(dict(READY, torso=20))], (0.4, 0, 3.0, 0), [('ring', 0, -1.4, 6, 'L'), ('aura', ('L', 'W'))], 140))
    f.append(fr([(dict(STRIKE, torso=-24, air=1.0), 7, 0, -1.0), _kp(dict(READY, torso=24))], (0.4, 0.5, 3.0, 0),
                [('burst3', 0.4, 3.5, 3.0, 7, 'W', 'L'), ('vortex', 0.4, 1, 3.0, 4, 0.0, 'L')], 200))
    path = [(0.4, 0.5, 3.0), (0.4, 7, 8), (0.4, 12, 13), (0.4, 13, 18), (0.4, 8, 23), (0.4, 5.6, 26)]
    for i, (ball, fx) in enumerate(flight(path, LIGHTNING, 6)):
        fx = fx + [('vortex', ball[0], ball[1], ball[2], 4, i * 1.3, 'L')]
        kp = _kp(dict(JUMP, air=3, fa=10, fe=0, ba=10, be=0), 0) if i >= 2 else _kp(dict(READY, torso=24))
        if i == len(path) - 2:
            kp = _kp(dict(DOWN), 0.6)
            fx.append(('burst3', 0.4, 8.6, 26, 6, 'W', 'L'))
        f.append(fr([(dict(ST, torso=-4) if i else FOLLOW, 0, 0, -1.0), kp], ball, fx, 80 if i < len(path) - 2 else 280))
    return f


# ================================================================ PASSES
@reg('starlight_through', 72, 120, 'passes', 'A', 'read', 'A-tier: a gold-sparkle through ball that threads two defenders to a sprinting team-mate.')
def starlight_through(d):
    f = []
    defs = lambda i: [(dict(DEF, torso=14 + 4 * min(i, 3)), 4, -2.6, 11, R), (dict(DEF, torso=14 + 4 * min(i, 3)), 4, 2.6, 11.5, R)]
    mate = lambda i: [(RUNC if i % 2 else RUNU, 0, 4.0 - 0.6 * i, 14 + 1.6 * i, MATE)]
    f.append(fr([(ST, 0, 0, 0)] + defs(0) + mate(0), (0.4, 0, 3, 0), [('aura', ('W', 'Y'))], 140))
    f.append(fr([(dict(WIND, fl=232, fk=245), 0, 0, -0.4)] + defs(1) + mate(1), (0.4, 0, 3, 0), [('aura', ('W', 'Y'))], 120))
    f.append(fr([(SIDEFOOT, 0, 0, -0.2)] + defs(2) + mate(2), (0.4, 0, 3, 0), [('burst3', 0.4, 3, 3, 4, 'W', 'Y')], 140))
    path = [(0.4, 0, 3), (0.2, 0.3, 8), (0.0, 0.3, 12), (0.6, 0.3, 16), (1.4, 0.2, 20)]
    for i, (ball, fx) in enumerate(flight(path, GOLD, 4)):
        fx = fx + [('burst3', ball[0] + 1.5, ball[1] + 4, ball[2] - 1.5, 1.2, 'W', 'Y')]
        f.append(fr([(dict(ST, torso=4), 0, 0, -0.2)] + [(dict(DEF, torso=24, head=12), 4 + (1 if j else 7), x, z, R) for j, (x, z) in enumerate(((-2.6, 11), (2.6, 11.5)))]
                    + mate(3 + i), ball, fx, 80 if i < 3 else 260))
    return f


@reg('skyline_switch', 72, 136, 'passes', 'S', 'power', 'S-tier: a towering cross-field switch with a dotted sky arc and a booming launch ring.')
def skyline_switch(d):
    f = []
    mate = lambda i: [(dict(ST, head=-20) if i > 4 else (RUNC if i % 2 else RUNU), 6, -14 + 0.8 * i, 16, MATE)]
    f.append(fr([(RUNC, 0, 0, -5)] + mate(0), (0.4, 0, 3.2, 0), [], 90))
    f.append(fr([(WIND, 0, 0, -1.2)] + mate(1), (0.4, 0, 3.2, 0), [('aura', ('Y', 'O')), ('ring', 0, -1.2, 6, 'Y')], 150))
    f.append(fr([(dict(STRIKE, torso=-24), 0, 0, -1.0)] + mate(2), (0.4, 0, 3.2, 0), [('burst3', 0.4, 3, 3.2, 7, 'W', 'O'), ('ring', 0.4, 3.2, 8, 'W')], 200))
    arc = [(0.4, 0, 3.2), (-2, 10, 7), (-5, 17, 10), (-8, 19, 13), (-11, 14, 15), (-13, 6, 16)]
    for i in range(1, len(arc)):
        fx = [('arc3', arc[:i + 1], 'Y'), ('trail3', arc[i][0], arc[i][1], arc[i][2], arc[i - 1][0], arc[i - 1][1], arc[i - 1][2], FIRE, 5)]
        f.append(fr([(FOLLOW if i < 2 else dict(ST, torso=-6, head=-14), 0, 0, -1.0)] + mate(2 + i), arc[i] + (i % 3,), fx, 90 if i < len(arc) - 1 else 260))
    return f


# ================================================================ DRIBBLES
@reg('mirage_step', 72, 104, 'dribbles', 'A', 'technique', 'A-tier: the dribbler leaves violet afterimages; the defender lunges at a mirage.')
def mirage_step(d):
    f = []
    f.append(fr([(RUNC, 0, 0, -4), (DEF, 4, 0, 9, R)], (0.4, 0, -0.4, 0), [], 90))
    f.append(fr([(dict(ST, torso=16, aspread=60), 1, 0.6, -1.0), (dict(DEF, torso=20), 4, 0, 8.4, R)], (0.6, 0, 2.0, 1), [('aura', ('K', 'W'))], 140))
    f.append(dict(body=[(dict(ST, torso=16, aspread=60), 7, -2.2, 0.6), (dict(LUNGE, torso=34), 4, 1.2, 7.8, R)],
                  ghost=[(dict(ST, torso=16, aspread=60), 1, 1.6, 0.0), (dict(ST, torso=16, aspread=60), 1, 0.6, -1.0)],
                  ball=(-2.0, 0, 3.4, 2), fx=[('swoosh', [(0.6, 2.0), (-2.0, 3.4)]), ('burst3', 1.6, 6, 1.0, 3, 'W', 'K')]), )
    f[-1] = (f[-1], 140)
    f.append(fr([(RUNC, 0, -2.6, 4.0), (dict(LUNGE, torso=40), 4, 1.4, 7.6, R)], (-2.6, 0, 7.6, 0), [('lines', -2.6, 4.0, 0, 0, 1)],
                ms=90, ghost=[(dict(ST, torso=16, aspread=60), 7, -2.2, 0.6)]))
    f.append(fr([(RUNU, 0, -2.6, 8.6), (dict(I0, head=10), 3, 1.4, 7.6, R)], (-2.6, 0, 12.2, 1), [('lines', -2.6, 8.6, 1, 0, 1)], 240))
    return f


@reg('lightning_zigzag', 72, 120, 'dribbles', 'S', 'speed', 'S-tier: a crackling zig-zag dash through two defenders, leaving lightning and afterimages.')
def lightning_zigzag(d):
    f = []
    d1, d2 = (0.0, 7.0), (0.4, 14.0)
    defs = lambda a, b: [(a, 4, d1[0], d1[1], R), (b, 4, d2[0], d2[1], R)]
    f.append(fr([(RUNC, 0, 0, -4)] + defs(DEF, DEF), (0.4, 0, -0.4, 0), [('aura', ('L', 'W'))], 90))
    f.append(fr([(dict(LUNGE, torso=30), 7, 0, -0.6)] + defs(DEF, DEF), (0.2, 0, 2.2, 1), [('aura', ('L', 'W')), ('ring', 0, -0.6, 5, 'L')], 120))
    f.append(fr([(RUNC, 7, -3.0, 3.6)] + defs(dict(LUNGE, torso=34), DEF), (-3.4, 0, 6.0, 2), [('lines', -3.0, 3.6, 0, -0.6, 0.8), ('burst3', -1.4, 5, 2.0, 3, 'W', 'L')],
                ms=80, ghost=[(dict(LUNGE, torso=30), 7, 0, -0.6)]))
    f.append(fr([(RUNU, 1, 0.4, 9.6)] + defs(dict(I0, head=10), dict(DEF, torso=20)), (1.6, 0, 11.6, 0), [('lines', 0.4, 9.6, 1, 0.6, 0.8), ('burst3', -1.2, 5, 7.6, 3, 'W', 'L')],
                ms=80, ghost=[(RUNC, 7, -3.0, 3.6)]))
    f.append(fr([(RUNC, 7, -2.6, 16.6)] + defs(dict(I0, head=10), dict(LUNGE, torso=36)), (-2.8, 0, 19.6, 1), [('lines', -2.6, 16.6, 0, -0.6, 0.8), ('burst3', -0.8, 5, 13.6, 4, 'W', 'L')],
                ms=80, ghost=[(RUNU, 1, 0.4, 9.6)]))
    f.append(fr([(RUNU, 0, -2.6, 21.0)] + defs(dict(I0), dict(DOWN)), (-2.6, 0, 24.6, 2), [('lines', -2.6, 21.0, 1, 0, 1), ('ring', -2.6, 21.0, 4, 'W')], 260))
    return f


# ================================================================ DEFENSE
@reg('iron_wall_block', 72, 112, 'defense', 'S', 'power', 'S-tier: the defender plants like a wall; a shockwave ring and steel aura stop a full-power shot dead.')
def iron_wall_block(d):
    f = []
    f.append(fr([(DEF, 0, 0, 0), (WIND, 4, 0.4, 11, R)], (0.4, 0, 8.6, 0), [], 140))
    f.append(fr([(dict(DEF, torso=6, aspread=70, fa=110, ba=110), 0, 0, 0.4), (STRIKE, 4, 0.4, 11, R)], (0.4, 1.4, 5.0, 1),
                [('trail3', 0.4, 1.4, 5.0, 0.4, 0, 8.6, FIRE, 7), ('aura', ('G', 'W'))], 90))
    f.append(fr([(dict(DEF, torso=-2, aspread=78, fa=95, fe=80, ba=95, be=80, lspread=24), 0, 0, 0.4), (FOLLOW, 4, 0.4, 11, R)], (0.4, 3, 2.6, 2),
                [('burst3', 0.4, 6, 2.6, 9, 'W', 'G'), ('ring', 0, 0.4, 7, 'W'), ('ring', 0, 0.4, 10, 'G'), ('aura', ('G', 'W'))], 260))
    f.append(fr([(dict(DEF, torso=4, aspread=60), 0, 0, 0.4), (dict(I0, head=10), 4, 0.4, 11, R)], (0.6, 4, 5.4, 0),
                [('arc3', [(0.4, 3, 2.6), (0.5, 5, 4), (0.6, 4, 5.4)], 'W'), ('ring', 0, 0.4, 12, 'G')], 120))
    f.append(fr([(dict(I0, **ARMS_UP), 0, 0, 0.4), (dict(I0, fa=-10, fe=-150, ba=-10, be=-150, aspread=40), 4, 0.4, 11, R)], (0.8, 0, 7.2, 1), [], 280))
    return f


@reg('shadow_snatch', 72, 104, 'defense', 'A', 'read', 'A-tier: reads the dribble and darts in from the blind side with an emerald after-trail to snatch the ball.')
def shadow_snatch(d):
    f = []
    f.append(fr([(RUNC, 0, -4, -4), (RUNC, 0, 0.6, 0, R)], (0.8, 0, 3.4, 0), [('aura', ('G', 'W'))], 90))
    f.append(fr([(RUNU, 1, -2.4, -0.6), (RUNU, 0, 0.6, 2.2, R)], (0.8, 0, 5.6, 1), [('lines', -2.4, -0.6, 0, 0.6, 0.8)], 80,
                ghost=[(RUNC, 0, -4, -4)]))
    f.append(fr([(dict(LUNGE, torso=36), 1, -0.6, 3.2), (dict(RUNC, torso=-8, head=-12), 0, 0.8, 4.2, R)], (0.4, 0, 6.6, 2),
                [('burst3', 0.2, 3, 6.6, 6, 'W', 'G'), ('lines', -0.6, 3.2, 1, 0.6, 0.8)], 220, ghost=[(RUNU, 1, -2.4, -0.6)]))
    f.append(fr([(dict(ST, torso=16), 7, -0.6, 3.6), (dict(DOWN), 0, 1.2, 5.6, R)], (-2.4, 0, 5.4, 0), [('swoosh', [(0.4, 6.6), (-2.4, 5.4)]), ('dust', 1.2, 5.6)], 120))
    f.append(fr([(RUNC, 6, -3.6, 4.2), (dict(DOWN), 0, 1.2, 5.6, R)], (-6.8, 0, 4.4, 1), [('lines', -3.6, 4.2, 0, -1, 0)], 240))
    return f


# ================================================================ KEEPER
@reg('titan_palm', 72, 120, 'keeper', 'S', 'power', 'S-tier: a giant leap with a blazing aura; one palm sends a thunderbolt shot over the bar.')
def titan_palm(d):
    f = []
    f.append(fr([(READY, 0, 0, 0, KPM), (WIND, 4, 0.4, 14, R)], (0.4, 0, 11.2, 0), [('aura', ('Y', 'O'))], 160))
    f.append(fr([(dict(READY, torso=24), 0, 0, 0, KPM), (STRIKE, 4, 0.4, 14, R)], (2.0, 5, 6.6, 1), [('trail3', 2.0, 5, 6.6, 0.4, 0, 11.2, FIRE, 7), ('ring', 0, 0, 7, 'O')], 90))
    f.append(fr([(dict(KDIVE, torso=50, air=5, fa=20, fe=0), 2, 1.6, 0.6, KPM), (FOLLOW, 4, 0.4, 14, R)], (3.2, 9, 3.0, 2),
                [('trail3', 3.2, 9, 3.0, 2.0, 5, 6.6, FIRE, 7), ('aura', ('Y', 'O'))], 90))
    f.append(fr([(dict(KDIVE, torso=64, air=7, fa=10, fe=-10, ba=40, be=20), 2, 2.8, 0.8, KPM), (FOLLOW, 4, 0.4, 14, R)], (4.0, 13, 1.2, 0),
                [('burst3', 4.0, 16, 1.2, 9, 'W', 'Y'), ('ring', 2.8, 0.8, 9, 'Y'), ('aura', ('Y', 'O'))], 260))
    f.append(fr([(dict(KDIVE, torso=80, air=4), 2, 3.4, 0.8, KPM), (dict(I0, head=-10), 4, 0.4, 14, R)], (5.0, 19, -2.0, 1),
                [('arc3', [(4.0, 13, 1.2), (4.6, 17, -0.6), (5.0, 19, -2.0)], 'Y')], 110))
    f.append(fr([(DOWN, 2, 4.0, 0.8, KPM), (dict(I0, fa=-10, fe=-150, ba=-10, be=-150, aspread=40), 4, 0.4, 14, R)], (5.6, 14, -6, 2), [('dust', 4.0, 0.8)], 300))
    return f


@reg('guardian_catch', 64, 120, 'keeper', 'A', 'read', 'A-tier: a calm, perfectly read catch - an emerald ring locks the ball dead in the gloves.')
def guardian_catch(d):
    f = []
    f.append(fr([(READY, 0, 0, 0, KPM), (WIND, 4, -0.4, 14, R)], (-0.4, 0, 11.2, 0), [], 150))
    f.append(fr([(dict(READY, torso=14), 0, 0, 0, KPM), (STRIKE, 4, -0.4, 14, R)], (0.0, 5, 7.0, 1), [('trail3', 0.0, 5, 7.0, -0.4, 0, 11.2, WHITE, 5), ('aura', ('G', 'W'))], 90))
    f.append(fr([(dict(I0, torso=-4, fa=80, fe=72, ba=80, be=72, aspread=14, ball='hands'), 0, 0, 0.4, KPM), (FOLLOW, 4, -0.4, 14, R)], None,
                [('burst3', 0, 9, 2.8, 5, 'W', 'G'), ('ring', 0, 0.4, 6, 'G'), ('aura', ('G', 'W'))], 240))
    f.append(fr([(dict(I0, fa=150, fe=45, ba=150, be=45, aspread=16, ball='chest'), 0, 0, 0.4, KPM), (dict(I0, head=10), 4, -0.4, 14, R)], None,
                [('ring', 0, 0.4, 8, 'W')], 160))
    f.append(fr([(dict(I0, fa=150, fe=45, ba=150, be=45, aspread=16, ball='chest'), 0, 0, 0.4, KPM), (dict(I0), 4, -0.4, 14, R)], None, [], 300))
    return f
