"""v3.3 live one-actor GOALKEEPER moves (actor 'main_keeper'). No ball unless noted (catch_high)."""
from kp import K, move, mirror_keys
from moves16 import Gait, gait_move
from moves17 import STAND, kick

MOVES = {}


def reg(name, keys, w=44, h=44, cat='live', mirror=False, **extra):
    MOVES[name] = (move(keys, role='P*'), w, h, cat, dict(live=True, actor='main_keeper', **extra))
    if mirror:
        ex = dict(extra)
        ex['note'] = 'mirror of ' + name + ' (left/right swapped). ' + ex.get('note', '')
        MOVES[name + '_left'] = (move(mirror_keys(keys), role='P*'), w, h, cat, dict(live=True, actor='main_keeper', **ex))


KR = dict(STAND, t=16, h=-8, hip=4.5, R=(1.5, 0, 0.2), L=(-1.5, 0, 0.2), fa=120, fe=95, ba=120, be=95, asp=34)
CHEST_H = dict(hR=(0.7, 6.6, 2.2), hL=(-0.7, 6.6, 2.2))

reg('catch_low', [
    K(80, **dict(KR, n=1)),
    K(90, t=40, h=-14, hip=3.6, R=(1.4, 0, 0.6), L=(-1.4, 0, -0.2), hR=(0.6, 2.4, 3.0), hL=(-0.6, 2.4, 3.0)),
    K(90, t=44, h=-12, hip=3.4, hR=(0.6, 2.4, 2.4), hL=(-0.6, 2.4, 2.4), n=1),
    K(110, t=20, h=-4, hip=4.2, hR=(0.6, 5.6, 2.2), hL=(-0.6, 5.6, 2.2)),
    K(160, **dict(STAND, t=6, **CHEST_H))],
    note='scoops a ground ball into the chest (ball not drawn: hands meet ~0.35 m in front of the feet, frames 2-3).')

reg('catch_chest', [
    K(80, **dict(KR, n=1)),
    K(90, t=6, h=-8, hip=4.7, hR=(0.9, 7.0, 3.4), hL=(-0.9, 7.0, 3.4)),
    K(100, t=-8, h=-4, hip=4.6, R=(1.5, 0, 0.0), L=(-1.5, 0, -0.4), hR=(0.7, 6.4, 1.8), hL=(-0.7, 6.4, 1.8), n=1),
    K(160, **dict(STAND, t=8, h=4, **CHEST_H))],
    note='takes the ball into the chest, arms wrap; ball not drawn (hands frame 2-3 ~0.4 m in front of the chest).')

reg('catch_high', [
    K(80, **dict(KR, t=22, hip=4.2, fa=210, fe=230, ba=210, be=230, n=1)),
    K(80, t=-2, h=-20, air=2.4, R=(1.5, 1.0, 0.0), L=(-1.2, 1.8, -0.6), rp=40, lp=40, hR=(0.6, 13.0, 1.2), hL=(-0.6, 13.0, 1.2)),
    K(100, t=-4, h=-18, air=3.4, R=(1.5, 1.6, -0.4), L=(-1.2, 2.6, 0.2), held='hands', hR=(0.7, 13.6, 1.4), hL=(-0.7, 13.6, 1.4)),
    K(90, t=6, h=-6, air=1.6, held='chest', **CHEST_H, n=1),
    K(110, **dict(KR, t=18, hip=4.4, held='chest', **CHEST_H)),
    K(160, **dict(STAND, t=6, held='chest', **CHEST_H))],
    ball_note='BALL IS DRAWN in fx.png from frame 3 (held overhead, then at the chest).',
    note='jumping two-hand catch above the head, brings it down to the chest.')

reg('punch_clear', [
    K(80, **dict(KR, t=22, hip=4.2, fa=210, fe=230, ba=210, be=230, n=1)),
    K(80, t=4, h=-18, air=2.4, R=(1.5, 1.0, 0.0), L=(-1.2, 2.2, -0.8), rp=40, lp=40, hR=(0.5, 8.6, 1.4), hL=(-0.5, 8.6, 1.4)),
    K(70, t=-6, h=-20, air=3.2, hR=(0.4, 13.0, 3.6), hL=(-0.4, 13.0, 3.6),
      fx=(('burst3', 0, 14.5, 5.0, 1.8, 'W', 'Y'),)),
    K(100, t=0, h=-10, air=2.0, hR=(0.6, 12.0, 3.0), hL=(-0.6, 12.0, 3.0), n=1),
    K(130, **dict(KR, t=16, hip=4.4)),
    K(120, **dict(STAND, t=6, fa=150, fe=120, ba=150, be=120))],
    note='two-fisted punch up and out at the top of a jump (impact burst at frame 4).')

reg('parry_side', mirror=True, keys=[
    K(80, **dict(KR, n=1)),
    K(80, R=(2.8, 0, 0.4), px=1.0, t=10, hip=4.0, hR=(4.2, 6.0, 1.6), fa=120, ba=160),
    K(80, R=(3.4, 0.6, 0.6), L=(-1.0, 0, 0.2), lp=30, px=2.0, t=8, hip=3.8, hR=(6.4, 4.0, 2.2), hL=(1.6, 6.0, 2.0),
      fx=(('burst3', 6.4, 4.4, 3.2, 1.4, 'W', 'Y'),)),
    K(110, R=(3.4, 0, 0.6), lp=0, px=1.6, hip=3.9, hR=(6.0, 5.0, 1.0), n=1),
    K(140, **dict(KR, R=(3.2, 0, 0.4), L=(0.4, 0, 0.0), px=1.4))],
    note='side-step and strong-hand parry to the facing\'s right (burst at the palm, frame 3).')

PRONE = dict(t=84, h=-12, hip=2.0, R=(0.9, 0.3, -5.2), L=(-0.9, 0.5, -4.8), rp=0, lp=0, hR=(0.8, 4.4, 4.0), hL=(-0.8, 4.4, 4.0))
reg('smother', [
    K(80, **dict(KR, t=26, hip=4.0, n=1)),
    K(80, t=54, h=-14, hip=3.0, air=0.6, R=(1.3, 0.8, -2.0), L=(-1.3, 0, -0.6), hR=(0.8, 3.6, 4.4), hL=(-0.8, 3.6, 4.4), bz=0.8),
    K(110, **dict(PRONE, bz=2.4)),
    K(220, **dict(PRONE, bz=2.6, hR=(0.6, 4.7, 2.6), hL=(-0.6, 4.7, 2.6), t=80)),
    K(140, **dict(KR, t=30, hip=3.6, R=(1.3, 0, 2.8), L=(-1.3, 0, 2.0), bz=2.6, **CHEST_H)),
    K(140, **dict(STAND, R=(1.0, 0, 2.8), L=(-1.0, 0, 2.6), bz=2.6, t=6, **CHEST_H))],
    note='dives forward onto the ball at an attacker\'s feet (travel ~0.3 m forward), smothers it into the chest.')

SET = Gait(N=8, stride_m=0.8, beta=0.6, ahead=0.5, hip=4.4, dip=0.12, lift=0.0, swing_h=0.5, heel_kick=0.1,
           knee_drive=0.1, track=1.7, torso=18, torso_osc=0.5, head=-10, arm_amp=4, arm_bias=-65, elbow=25, elbow_osc=2,
           aspread=34, toe_off=12, land_pitch=0, swing_pitch=8, heading=90.0, ms=80)
SET.role = 'P*'
fn, w, h, cat, ex = gait_move(SET)
ex.update(live=True, actor='main_keeper', heading_deg=90,
          note='keeper set position: side-step shuffle along the line toward the facing\'s right; reverse frame order for left.')
MOVES['set_shuffle'] = (fn, w, h, 'live', ex)

gk = kick(back=(0.6, 3.4, -2.4, 65), hit=(-0.2, 0.4, 2.3, 30), follow=(-0.3, 4.6, 3.0, 25), plant=(-1.6, 0, 1.4), lean=(2, -12, -18),
          ms=(110, 100, 60, 120, 160))
reg('goal_kick', gk, note='keeper goal kick (dead ball, long). Contact = 3rd key.')

reg('roll_out', [
    K(120, **dict(STAND, t=6, **CHEST_H)),
    K(110, t=20, h=-8, hip=4.4, L=(-1.0, 0, 1.6), hR=(1.8, 3.2, -2.6), hL=(-1.2, 5.0, 2.4), n=1),
    K(90, t=42, h=-10, hip=3.0, L=(-1.0, 0, 2.6), R=(1.0, 0.0, -1.6), rp=50, hR=(0.8, 2.9, 4.2), hL=(-2.2, 5.6, 1.0)),
    K(120, t=36, hip=3.2, hR=(0.8, 3.6, 5.0), n=1),
    K(140, **dict(STAND, L=(-1.0, 0, 2.6), R=(1.0, 0, 0.6), t=8))],
    note='bowls the ball out underarm along the ground; release at frame 4 (right hand ~0.5 m in front of the left foot).')

reg('throw_overarm', [
    K(120, **dict(STAND, t=6, **CHEST_H)),
    K(110, t=-10, h=-6, hip=4.8, L=(-1.0, 0, 1.4), lp=-10, R=(1.2, 0, -1.2), hR=(2.8, 8.8, -3.2), hL=(-1.6, 9.0, 3.2), n=1),
    K(70, t=8, h=-10, hip=4.7, hR=(1.4, 12.6, 1.2), hL=(-2.0, 6.0, 0.6), rp=40),
    K(80, t=22, h=-6, hip=4.6, R=(1.2, 0.8, -1.4), hR=(-0.6, 5.0, 4.4), hL=(-2.4, 4.4, -1.4), n=1),
    K(140, **dict(STAND, L=(-1.0, 0, 1.4), R=(1.0, 0, 0.6), t=8))],
    note='overarm javelin throw; release at frame 4 (hand high above the head).')
