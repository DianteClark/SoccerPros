"""v3.3 live one-actor DEFENSE moves (actor 'main', no ball drawn)."""
from kp import K, move, mirror_keys
from moves17 import STAND, A0, kick

MOVES = {}


def reg(name, keys, w=44, h=40, cat='live', mirror=False, **extra):
    MOVES[name] = (move(keys), w, h, cat, dict(live=True, actor='main', **extra))
    if mirror:
        ex = dict(extra)
        ex['note'] = 'mirror of ' + name + ' (left/right swapped). ' + ex.get('note', '')
        MOVES[name + '_left'] = (move(mirror_keys(keys)), w, h, cat, dict(live=True, actor='main', **ex))


READY = dict(STAND, t=16, h=-10, hip=4.5, R=(1.3, 0, 0.4), L=(-1.3, 0, -0.4), fa=165, fe=140, ba=195, be=170, asp=34)

reg('poke_tackle', mirror=True, keys=[
    K(90, **dict(READY, n=1)),
    K(80, L=(-1.0, 0, 1.4), t=22, hip=4.3, fa=150, fe=110, ba=215, be=190, asp=46, bz=0.6),
    K(70, R=(0.2, 0.25, 4.4), rp=20, t=30, h=-16, hip=3.9, fa=120, fe=90, ba=230, be=220, asp=60, bz=0.9,
      fx=(('burst3', 0.2, 0.6, 6.2, 1.0, 'W', 'G'),)),
    K(110, R=(0.2, 0.2, 4.2), t=28, n=1),
    K(120, **dict(READY, L=(-1.0, 0, 1.4), R=(1.2, 0, 1.8), bz=0.9))],
    note='lunging toe-poke ~0.5 m ahead; contact = 3rd key (small spark).')

reg('standing_block', [
    K(80, **dict(READY, n=1)),
    K(80, R=(1.8, 0, 0.6), L=(-1.6, 0, -0.6), hip=4.4, t=12, fa=200, fe=200, ba=200, be=200, asp=20),
    K(80, R=(0.4, 0.5, 2.6), ry=-80, rp=0, t=8, h=-14, hip=4.3, fa=215, fe=220, ba=215, be=220, asp=16),
    K(160, R=(0.4, 0.1, 2.6), t=10, h=-12, n=1),
    K(120, **READY)],
    note='braces and puts the inside of the right foot in the ball\'s path, arms tucked behind.')

SL = dict(t=-38, h=-6, hip=1.7, R=(0.5, 0.25, 4.8), L=(-0.5, 0.15, 1.2), rp=-10, lp=40, fa=60, fe=30, ba=225, be=200, asp=36)
reg('slide_block', [
    K(70, **dict(STAND, t=18, h=-8, hip=4.6, R=(1.0, 0, 0.8), L=(-1.0, 1.0, -1.0), lp=40, fa=210, fe=150, ba=150, be=70, asp=20)),
    K(70, t=-6, hip=3.4, R=(0.8, 0.8, 3.2), L=(-1.0, 0, 0.6), lp=0, fa=80, fe=40, ba=220, be=230, asp=30, bz=1.4),
    K(90, **dict(SL, bz=2.8, fx=(('dust', 0, 1.5),))),
    K(90, **dict(SL, bz=4.6, R=(0.5, 0.25, 6.6), L=(-0.5, 0.15, 3.0), fx=(('dust', 0, 3.4),))),
    K(110, **dict(SL, bz=5.6, R=(0.5, 0.25, 7.6), L=(-0.5, 0.15, 4.0), t=-28, hip=1.8, fx=(('dust', 0, 4.6),)), n=1),
    K(140, **dict(STAND, t=20, hip=4.2, R=(0.8, 0, 7.4), L=(-1.0, 0, 5.4), bz=6.0, fa=170, fe=150, ba=190, be=170)),
    K(130, **dict(STAND, R=(0.8, 0, 7.4), L=(-0.9, 0, 6.0), bz=6.6))],
    note='slides on the hip with the leading leg extended to block; travels ~0.75 m forward (see travel).')

reg('clearance_kick', kick(back=(0.8, 3.6, -2.4, 70), hit=(0.0, 0.8, 2.2, 45), follow=(-1.4, 4.6, 2.4, 20), plant=(-1.7, 0, 1.2),
                           lean=(6, -10, -22), ms=(90, 90, 50, 120, 140),
                           fx_hit=(('burst3', 0.0, 1.2, 3.6, 1.5, 'W', 'O'),)),
    note='hoofed clearance, follow-through high across the body; contact spark.')

reg('header_defend', [
    K(90, **dict(STAND, t=22, h=-6, hip=4.2, fa=215, fe=235, ba=215, be=235, asp=24, n=1)),
    K(80, t=-6, h=-24, air=2.2, R=(0.9, 1.0, 0.0), L=(-0.9, 1.4, -0.4), rp=50, lp=50, fa=110, fe=80, ba=110, be=80, asp=50),
    K(70, t=-14, h=-22, air=3.2, R=(0.9, 1.8, -0.8), L=(-0.9, 2.2, -1.0), fa=130, fe=100, ba=130, be=100, asp=60),
    K(80, t=6, h=-6, air=3.0, fa=180, fe=200, ba=180, be=200, asp=50, fx=(('burst3', 0, 17.5, 2.0, 1.4, 'W', 'Y'),), n=1),
    K(90, t=8, h=0, air=0.6, R=(0.9, 0.3, 0.2), L=(-0.9, 0.3, -0.2), fa=170, fe=160, ba=170, be=160, asp=34),
    K(120, **dict(STAND, t=18, hip=4.4)),
    K(110, **STAND)],
    note='straight-up jumping header facing forward (clears up and away); spark above the head at ~frame 5.')

reg('intercept_stretch', mirror=True, keys=[
    K(80, **dict(READY, n=1)),
    K(80, L=(-0.8, 0, 0.0), hip=4.3, t=14, px=-0.4, fa=140, fe=100, ba=210, be=190, asp=50),
    K(80, R=(3.4, 0.3, 1.8), ry=60, rp=-10, L=(-0.8, 0, 0.0), hip=3.6, t=18, h=-10, px=0.6, fa=140, fe=120, ba=230, be=210, asp=75, n=1),
    K(140, R=(3.8, 0.1, 2.0), hip=3.4, t=20, px=0.8),
    K(130, **dict(READY, R=(2.0, 0, 1.2), L=(-0.8, 0, 0.0), px=0.4))],
    note='long stretch of the right leg to the facing\'s right-front to cut out a pass.')

reg('shoulder_charge_live', mirror=True, keys=[
    K(80, **dict(READY, t=12, n=1)),
    K(80, R=(1.8, 0, 0.6), t=10, px=0.4, hip=4.5, fa=200, fe=230, ba=170, be=150, asp=10),
    K(80, L=(0.2, 0, 0.2), R=(2.6, 0, 0.8), px=1.4, bx=0.6, t=8, h=-6, hip=4.4, fa=195, fe=240, ba=165, be=120, asp=8,
      fx=(('burst3', 3.6, 9.0, 0.6, 1.2, 'W', 'O'),)),
    K(120, R=(2.6, 0, 0.8), L=(0.6, 0, 0.0), px=1.2, bx=0.8, t=10, n=1),
    K(120, **dict(READY, R=(2.6, 0, 0.8), L=(0.4, 0, -0.2), bx=0.9))],
    note='leans the right shoulder into the opponent on the facing\'s right (contact spark), small travel right.')

MOVES['jockey_defend'] = None    # placeholder removed below (jockey lives in base/)
del MOVES['jockey_defend']
