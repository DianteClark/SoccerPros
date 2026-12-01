"""v3.3 locomotion transitions (one actor 'main', no ball): run_start / run_stop (+ keeper versions).
Feet are planted (kp.py) so starting and stopping never glide; both carry `travel`."""
from kp import K, move
from moves17 import STAND

MOVES = {}
A0 = dict(fa=176, fe=166, ba=184, be=194, asp=14)


def reg(name, keys, role=None, note=''):
    MOVES[name] = (move(keys, role=role), 40, 40, 'base', dict(live=True, actor='main_keeper' if role else 'main', note=note))


START = [
    K(70, **dict(STAND, t=10, hip=4.8, R=(0.9, 0, 0.2), L=(-0.9, 0, -0.2), fa=170, fe=150, ba=190, be=170)),
    K(70, t=22, h=-10, hip=4.4, R=(0.9, 0, 0.2), L=(-0.9, 0, -0.8), lp=30, fa=205, fe=130, ba=150, be=70, asp=16),
    K(60, t=26, h=-10, hip=4.6, R=(0.9, 0, 0.2), rp=40, L=(-0.8, 1.6, 1.0), lp=50, fa=150, fe=60, ba=214, be=130, bz=0.8, asp=14),
    K(60, t=22, h=-8, hip=4.8, R=(0.8, 1.4, 0.0), rp=55, L=(-0.8, 0, 2.6), lp=0, fa=146, fe=62, ba=214, be=128, bz=1.9),
    K(60, t=18, h=-6, hip=4.9, R=(0.7, 2.0, 3.2), rp=30, L=(-0.8, 0, 2.6), lp=35, fa=214, fe=128, ba=146, be=62, bz=3.2),
    K(60, t=14, h=-5, hip=5.0, air=0.3, R=(0.6, 0.6, 5.6), rp=-4, L=(-0.7, 2.2, 3.4), lp=55, fa=200, fe=118, ba=160, be=72, bz=4.6)]
reg('run_start', START, note='standing start into a sprint (2 driving steps, forward travel ~0.6 m). The last frame matches '
                            'base/run frame 0 (right foot about to land) - continue with run from frame 0.')

STOP = [
    K(60, **dict(STAND, t=12, h=-4, hip=4.9, R=(0.6, 0, 1.8), rp=-6, L=(-0.7, 1.8, -1.6), lp=50, fa=214, fe=128, ba=146, be=62)),
    K(70, t=4, h=-2, hip=4.5, R=(0.6, 0, 1.8), L=(-0.9, 0.8, 1.6), lp=20, fa=190, fe=150, ba=160, be=110, asp=20, bz=0.8),
    K(70, t=-4, h=0, hip=4.4, R=(0.6, 0, 1.8), rp=20, L=(-1.0, 0, 3.6), lp=-12, fa=160, fe=120, ba=200, be=170, asp=26, bz=1.8),
    K(90, t=2, h=2, hip=4.6, R=(0.9, 0.6, 3.0), rp=0, L=(-1.0, 0, 3.6), lp=0, fa=170, fe=150, ba=190, be=170, asp=20, bz=2.6, n=1),
    K(140, **dict(STAND, R=(0.9, 0, 3.2), L=(-1.0, 0, 3.6), t=6, bz=3.0))]
reg('run_stop', STOP, note='sprint to a stop with two braking steps (forward travel ~0.4 m); ends in the idle stance.')

READY = dict(STAND, t=16, h=-8, hip=4.5, R=(1.5, 0, 0.2), L=(-1.5, 0, 0.2), fa=120, fe=95, ba=120, be=95, asp=34)
reg('keeper_set', [K(80, **dict(STAND, t=6)), K(70, **dict(READY, hip=4.3, t=20), n=1), K(90, **dict(READY, air=0.5, hip=4.6)),
                   K(120, **READY)], role='P*', note='keeper settles into the set position with a small hop (split step) - '
                                                     'play before keeper_ready / set_shuffle when a shot is coming.')
