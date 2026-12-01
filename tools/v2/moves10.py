"""Batch 10: anime-style defending and goalkeeping."""
from turnmoves import *
from base_anims import F as FALL_SEQ, READY, CROUCH

DOWN = dict(FALL_SEQ[3][0]); DOWN.pop('dz', None)
SIT = dict(FALL_SEQ[1][0]); SIT.pop('dz', None)
R = 'r'
K = 'P*'
FIRE = ('Y', 'O', 'R')
WIND = dict(torso=6, bl=176, bk=180, fl=255, fk=262, ffoot=215, fa=65, fe=40, ba=160, be=135, aspread=42)
STRIKE = dict(torso=-14, bl=176, bk=180, fl=80, fk=65, fa=30, fe=10, ba=210, be=220, aspread=40)
BRACE = dict(ST, torso=8, fl=160, fk=200, bl=200, bk=205, fa=215, fe=250, ba=215, be=250, aspread=30, lspread=20)
STAR = dict(torso=0, fl=165, fk=172, bl=195, bk=188, lspread=30, fa=30, fe=15, ba=30, be=15, aspread=72)


def shadow_intercept(d):
    """Reads the pass before it's played, then vanishes into an afterimage dash and steals it."""
    f = []
    passer = lambda p: (p, 6, 15, 11, R)
    PASS = dict(torso=-6, bl=178, bk=180, fl=120, fk=110, ffoot=150, fa=60, fe=40, ba=200, be=210, aspread=40)
    f.append((dict(body=[(ST, 0, 0, 0), passer(PASS)], ball=(11, 0, 10, 0), fx=[('trail', 11, 10, 14, 10.6)]), 110))
    # the read: eyes flash
    f.append((dict(body=[(dict(CROUCH, torso=24), 0, 0, 0), passer(dict(I0))], ball=(6, 0, 9.6, 1),
                    fx=[('trail', 6, 9.6, 11, 10), ('burst3', 0.6, 15.5, 0.6, 3, 'W', 'L')]), 150))
    # gone - afterimages
    f.append((dict(ghost=[(dict(CROUCH, torso=24), 0, 0, 0)], body=[(dict(RUNC, torso=34), 7, -0.4, 4.6), passer(dict(I0))],
                    ball=(1.6, 0, 9.3, 2), fx=[('trail', 1.6, 9.3, 6, 9.6), ('lines', -0.4, 4.6, 0, -0.1, 1)]), 60))
    # stolen
    f.append((dict(ghost=[(dict(RUNC, torso=34), 7, -0.4, 4.6)], body=[(dict(LUNGE, torso=30), 7, -0.8, 6.8), passer(dict(I0, head=10))],
                    ball=(-1.2, 0, 9.0, 0), fx=[('burst3', -1.2, BR, 9.0, 6, 'W', 'L'), ('ring', -1.2, 9.0, 4.5, 'L')]), 230))
    f.append((dict(body=[(dict(ST, torso=10), 0, -1.0, 7.2), passer(dict(I0, fa=200, ba=160))], ball=(-1.0, 0, 9.8, 1)), 140))
    f.append((dict(body=[(RUNC, 0, -1.0, 9.6), passer(dict(I0))], ball=(-1.0, 0, 13.4, 2), fx=[('lines', -1.0, 9.6, 0, 0, 1)]), 80))
    f.append((dict(body=[(RUNU, 0, -1.0, 13.0), passer(dict(I0))], ball=(-1.0, 0, 16.8, 0), fx=[('lines', -1.0, 13.0, 1, 0, 1)]), 200))
    return f


def shockwave_block(d):
    """Takes a fireball shot full in the chest without moving - the ground ripples."""
    f = []
    sh = lambda p: (p, 4, 0, 15, R)
    f.append((dict(body=[(ST, 0, 0, 0), sh(WIND)], ball=(0, 0, 12, 0)), 160))
    f.append((dict(body=[(BRACE, 0, 0, 0), sh(STRIKE)], ball=(0, 2, 7.5, 1),
                    fx=[('trail3', 0, 2, 7.5, 0, 1, 12, FIRE, 7), ('aura', ('L',))]), 80))
    f.append((dict(body=[(dict(BRACE, torso=-4, head=-6), 0, 0, -0.3), sh(STRIKE)], ball=(0, 6, 2.0, 2),
                    pre=[('ring', 0, 0, 5, 'W'), ('ring', 0, 0, 8, 'L')],
                    fx=[('aura', ('Y', 'O')), ('burst3', 0, 6 + BR, 2.0, 8, 'W', 'Y')]), 240))
    f.append((dict(body=[(dict(BRACE, torso=2), 0, 0, -0.3), sh(dict(I0, head=10))], ball=(0, 8, 7.5, 0),
                    pre=[('ring', 0, 0, 11, 'G')], fx=[('trail3', 0, 8, 7.5, 0, 6, 2.5, ('W', 'G'), 5)]), 110))
    f.append((dict(body=[(dict(ST, torso=6), 0, 0, -0.3), sh(dict(I0))], ball=(0, 4, 12, 1), fx=[('dust', 0, -0.3)]), 300))
    return f


def spin_steal(d):
    """Lets the dribbler come, pirouettes round him and hooks the ball away with the heel."""
    f = []
    red = lambda p, *a: (p, 4, a[0], a[1], R) if len(a) == 2 else (p, a[0], a[1], a[2], R)
    f.append((dict(body=[(ST, 0, 0, 0), red(RUNC, -1.2, 13)], ball=(-1.0, 0, 9.4, 0)), 90))
    f.append((dict(body=[(dict(ST, torso=16), 0, 0.2, 0.6), red(RUNU, -1.2, 10)], ball=(-0.6, 0, 6.4, 1)), 90))
    f.append((dict(body=[(dict(ST, torso=10, aspread=60), 2, 2.6, 3.0), red(RUNC, -1.2, 8.0)], ball=(0.2, 0, 4.6, 2),
                    fx=[('smear', 2.6, 7, 3.0, 5, 0.0)]), 80))
    f.append((dict(body=[(dict(ST, torso=20, bl=215, bk=300, bfoot=330, aspread=60), 4, 3.2, 4.4), red(dict(ST, torso=8), -1.2, 7.4)],
                    ball=(2.6, 0, 3.0, 0), fx=[('smear', 3.2, 7, 4.4, 5, 1.5), ('swoosh', [(0.2, 4.6), (1.4, 3.6), (2.6, 3.0)])]), 100))
    f.append((dict(body=[(dict(ST, torso=14, aspread=60), 5, 3.2, 4.0), red(dict(I0, head=12), -1.2, 7.2)], ball=(3.2, 0, 0.8, 1),
                    fx=[('smear', 3.2, 7, 4.0, 5, 3.0)]), 90))
    f.append((dict(ghost=[(dict(ST, torso=14), 5, 3.2, 4.0)], body=[(RUNC, 4, 3.0, 1.6), red(dict(I0, fa=200, ba=160), 1, -1.2, 7.2)],
                    ball=(3.2, 0, -2.4, 2), fx=[('lines', 3.0, 1.6, 0, 0, -1)]), 80))
    f.append((dict(body=[(RUNU, 4, 3.0, -3.0), red(dict(I0), 2, -1.2, 7.2)], ball=(3.2, 0, -7.0, 0), fx=[('lines', 3.0, -3.0, 1, 0, -1)]), 200))
    return f


def keeper_aura_wall(d):
    """Star-jump keeper becomes a wall; a power shot smashes into his chest and dies."""
    f = []
    st = lambda p: (p, 4, 0, 16, R)
    f.append((dict(body=[(READY, 0, 0, 0, K), st(WIND)], ball=(0, 0, 13, 0)), 160))
    f.append((dict(body=[(dict(STAR, air=1.5), 0, 0, 0, K), st(STRIKE)], ball=(0, 3, 8.5, 1),
                    fx=[('trail3', 0, 3, 8.5, 0, 1, 13, FIRE, 7), ('aura', ('L', 'W'))]), 90))
    f.append((dict(body=[(dict(STAR, air=1.5, torso=-6), 0, 0, -0.2, K), st(STRIKE)], ball=(0, 7.5, 1.8, 2),
                    pre=[('ring', 0, 0, 6, 'W'), ('ring', 0, 0, 9, 'L')],
                    fx=[('aura', ('W', 'L')), ('burst3', 0, 7.5 + BR, 1.8, 8, 'W', 'Y')]), 240))
    f.append((dict(body=[(dict(READY, torso=10, fa=150, fe=45, ba=150, be=45), 0, 0, -0.2, K), st(dict(I0, head=10))],
                    ball=(0, 6.0, 1.8, 2), pre=[('ring', 0, 0, 12, 'G')]), 160))
    f.append((dict(body=[(dict(I0, fa=150, fe=45, ba=150, be=45, aspread=16), 0, 0, -0.2, K), st(dict(I0))],
                    ball=(0, 6.6, 1.5, 2)), 320))
    return f


def keeper_double_save(d):
    """Dives to parry, the rebound is hammered back - scrambles up and smothers the second one."""
    f = []
    a2 = lambda p: (p, 4, -7.5, 17, R)
    DIVE = dict(torso=82, head=-8, fl=255, fk=262, bl=245, bk=258, fa=80, fe=70, ba=95, be=85, aspread=30, lspread=10)
    f.append((dict(body=[(READY, 0, 0, 0, K), a2(ST)], ball=(-3, 2.5, 11, 0), fx=[('trail3', -3, 2.5, 11, -1, 1.5, 16, FIRE, 6)]), 110))
    f.append((dict(body=[(dict(DIVE, air=3.5), 6, -2.6, 0.6, K), a2(ST)], ball=(-5.2, 4.5, 3.6, 1),
                    fx=[('trail3', -5.2, 4.5, 3.6, -3, 2.5, 11, FIRE, 6)]), 90))
    # parry out
    f.append((dict(body=[(dict(DIVE, air=3.0), 6, -3.6, 0.8, K), a2(ST)], ball=(-6.8, 5.0, 2.4, 2),
                    fx=[('burst3', -6.8, 5.0 + BR, 2.4, 6, 'W', 'Y')]), 200))
    f.append((dict(body=[(dict(DOWN), 6, -4.4, 0.8, K), a2(RUNC)], ball=(-7.2, 2, 12.0, 0),
                    fx=[('arc3', [(-6.8, 5, 2.4), (-7.0, 7, 7.5), (-7.2, 2, 12.0)], 'W'), ('dust', -4.4, 0.8)]), 110))
    # rebound hammered back as he scrambles up
    f.append((dict(body=[(dict(CROUCH, torso=30), 1, -3.4, 1.0, K), a2(STRIKE)], ball=(-5.2, 1.0, 6.0, 1),
                    fx=[('trail3', -5.2, 1.0, 6.0, -7.0, 0.5, 13.5, FIRE, 6)]), 80))
    f.append((dict(body=[(dict(torso=86, head=-6, fl=258, fk=265, bl=250, bk=262, fa=100, fe=150, ba=110, be=160, aspread=25,
                               ground=1.5), 0, -4.2, 1.4, K), a2(dict(I0))], ball=(-4.6, 0.4, 3.6, 2),
                    fx=[('burst3', -4.6, 0.4 + BR, 3.6, 6, 'W', 'Y'), ('ring', -4.6, 3.6, 4.5, 'W')]), 240))
    f.append((dict(body=[(dict(torso=88, head=-4, fl=260, fk=268, bl=252, bk=264, fa=115, fe=165, ba=125, be=170, aspread=20,
                               ground=1.4), 0, -4.2, 1.4, K), a2(dict(I0, fa=-10, fe=-150, ba=-10, be=-150, aspread=40))],
                    ball=(-4.6, 0, 3.4, 2)), 320))
    return f


MOVES3.update({
    'shadow_intercept': (shadow_intercept, 72, 72),
    'shockwave_block': (shockwave_block, 64, 80),
    'spin_steal': (spin_steal, 64, 72),
    'keeper_aura_wall': (keeper_aura_wall, 64, 80),
    'keeper_double_save': (keeper_double_save, 72, 80),
})
