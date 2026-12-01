"""v3.3 live one-actor OFFENSE moves (actor 'main', no ball drawn; the engine draws the real ball).

Feet are IK-planted (kp.py), so planted feet never slide. Ball contact spot for kicks: about 2.4 units
(~0.3 m) in front of the standing foot.  MOVES[name] = (fn, w, h, category, extra)
"""
from kp import K, move, mirror_keys

MOVES = {}
A0 = dict(fa=176, fe=166, ba=184, be=194, asp=14)
STAND = dict(t=4, h=0, hip=5.1, R=(0.9, 0, 0.2), L=(-0.9, 0, -0.2), rp=0, lp=0, **A0)


def reg(name, keys, w=40, h=40, cat='live', mirror=False, **extra):
    MOVES[name] = (move(keys), w, h, cat, dict(live=True, actor='main', **extra))
    if mirror:
        ex = dict(extra)
        if 'end_turn' in ex:
            ex['end_turn'] = -ex['end_turn']
        ex['note'] = 'mirror of ' + name + ' (left/right swapped). ' + ex.get('note', '')
        MOVES[name + '_left'] = (move(mirror_keys(keys)), w, h, cat, dict(live=True, actor='main', **ex))


# ---------------------------------------------------------------- shield (loop)
SH = dict(t=14, h=-6, hip=4.5, R=(1.9, 0, 0.6), L=(-1.9, 0, -0.4), px=-0.3, rp=0, lp=0,
          fa=150, fe=120, ba=230, be=230, asp=55, hL=(-4.2, 4.6, -1.6))
reg('shield', mirror=True, keys=[K(110, **SH, n=1), K(110, **dict(SH, px=-0.55, t=16, hip=4.4, hL=(-4.4, 4.4, -1.9), fa=160)), K(110, **dict(SH, px=-0.6, t=15, hip=4.45, R=(1.9, 0.5, 0.8), fa=150), n=1),
               K(110, **dict(SH, px=-0.35, t=13, hip=4.5, hL=(-4.1, 4.7, -1.5)))],
    note='loop; side-on hold-up play, the left arm (screen: away from the facing) holds the opponent off. Ball near the right foot.')

# ---------------------------------------------------------------- drag back (sole roll, hop back)
reg('drag_back', [
    K(80, **dict(STAND, t=8, R=(0.4, 0.9, 2.3), rp=-25, L=(-1.0, 0, 0.0), fa=160, ba=200, n=1)),
    K(80, R=(0.4, 0.55, 2.4), rp=-30, t=6, hip=4.9),
    K(90, R=(0.3, 0.7, 0.2), rp=-20, t=-4, h=-2, fa=200, fe=180, ba=150, be=130, asp=26, n=1),
    K(90, R=(0.5, 0, -1.2), rp=10, L=(-1.0, 0.8, -0.4), t=-2, bz=-0.8, hip=4.8),
    K(100, R=(0.5, 0, -1.2), L=(-1.0, 0, -1.6), rp=0, lp=0, t=6, bz=-1.2, **A0, hip=4.9),
    K(120, **dict(STAND, bz=-1.2, R=(0.9, 0, -1.0), L=(-0.9, 0, -1.4), t=8))],
    note='sole on the ball, roll it back, hop back. Small travel backwards (see travel).')

# ---------------------------------------------------------------- Cruyff turn (fake kick, inside-foot drag behind, 180)
reg('cruyff_turn', [
    K(90, **dict(STAND, t=6, L=(-1.4, 0, 1.0), R=(0.7, 1.6, -1.8), rp=40, fa=150, ba=215, asp=30, n=1)),
    K(90, R=(0.0, 0.9, 1.6), rp=10, ry=-70, t=-2, fa=165, ba=200, hip=4.7),
    K(90, R=(-1.4, 0.5, -0.2), ry=-90, t=10, h=-12, tr=1, hip=4.6, asp=40, fa=200, ba=150, n=1),
    K(90, R=(-1.2, 0, -1.2), ry=0, rp=0, L=(-1.4, 0.8, 0.6), tr=2, t=12, hip=4.7),
    K(90, R=(-1.2, 0, -1.2), L=(-2.6, 0, -0.6), lp=0, tr=3, t=14, bx=-0.6, bz=-0.6, fa=150, ba=210, n=1),
    K(100, L=(-2.6, 0, -0.6), R=(-2.0, 0, -2.6), tr=4, t=10, bx=-1.4, bz=-1.2, fa=200, fe=150, ba=160, be=130, asp=18),
    K(120, **dict(STAND, R=(-2.0, 0, -2.6), L=(-0.5, 0, -2.4), tr=4, bx=-1.3, bz=-1.8, t=10))],
    end_turn=4, note='fake shot, drag the ball behind the standing leg with the inside of the right foot, spin 180. '
                     'Ends facing the opposite row (end_turn 4).')

# ---------------------------------------------------------------- body feint (drop the shoulder left, go right)
reg('body_feint', mirror=True, keys=[
    K(80, **dict(STAND, t=8, n=1)),
    K(90, L=(-2.4, 0, 0.8), px=-0.9, t=12, h=-4, hip=4.6, fa=150, fe=100, ba=220, be=210, asp=40),
    K(70, L=(-2.4, 0, 0.8), R=(0.9, 0.6, 0.0), px=-1.1, t=14, hip=4.5, n=1),
    K(80, L=(-2.4, 0, 0.8), R=(2.2, 0, 1.2), px=0.6, t=16, hip=4.6, fa=215, fe=200, ba=150, be=100, lp=30),
    K(100, L=(-0.2, 0.9, 1.0), R=(2.2, 0, 1.2), px=1.0, t=14, hip=4.9, lp=40, n=1),
    K(120, **dict(STAND, R=(2.2, 0, 1.2), L=(0.4, 0, 0.6), px=1.0, t=8))],
    note='shoulder-drop to the facing\'s left, then push off to the right. Feet stay within a step of the origin.')

# ---------------------------------------------------------------- first touch turn (open body, turn 90 right)
reg('first_touch_turn', mirror=True, keys=[
    K(90, **dict(STAND, t=6, R=(0.8, 0.5, 1.6), ry=50, rp=-10, fa=150, ba=200, asp=26, n=1)),
    K(90, R=(1.4, 0.4, 0.8), ry=70, t=4, hip=4.8, tr=1),
    K(90, R=(1.8, 0, 0.2), ry=0, rp=0, L=(-0.6, 0.7, 0.2), tr=2, t=10, hip=4.8, fa=200, ba=150, asp=20, n=1),
    K(90, L=(0.4, 0, 1.6), tr=2, t=12, bx=0.8, bz=0.4, fa=150, fe=80, ba=215, be=140),
    K(120, **dict(STAND, R=(1.8, 0, 0.2), L=(0.4, 0, 1.6), tr=2, bx=0.9, bz=0.5, t=8))],
    end_turn=2, note='cushions with the inside of the right foot and opens up, ending 90 deg to the right (end_turn 2).')

# ---------------------------------------------------------------- chest control
reg('chest_control', [
    K(90, **dict(STAND, t=0, h=-14, hip=4.9, fa=140, fe=110, ba=140, be=110, asp=40, n=1)),
    K(110, t=-20, h=-10, hip=4.7, R=(1.0, 0, 0.6), L=(-1.0, 0, -0.6), fa=120, fe=80, ba=120, be=80, asp=62),
    K(80, t=-16, h=8, hip=4.6, n=1),
    K(100, t=-4, h=14, hip=4.8, fa=165, fe=140, ba=165, be=140, asp=30),
    K(120, **dict(STAND, t=8, h=6))],
    note='chest out, arms wide, cushions the ball down. Ball not drawn (engine: ball drops to the feet ~frame 4).')


# ---------------------------------------------------------------- kicks
def kick(back, hit, follow, plant=(-1.5, 0, 1.4), lean=(4, -4, -10), arms=None, ms=(100, 80, 60, 110, 130), yaw=0, hop=0.0,
         approach=True, end=None, fx_hit=()):
    back = (back[0], back[1] * 1.25, back[2] * 1.1, back[3]); follow = (follow[0], follow[1] * 1.3, follow[2], follow[3])
    ar = arms or [dict(fa=150, fe=120, ba=215, be=200, asp=36), dict(fa=210, fe=190, ba=120, be=80, asp=48),
                  dict(fa=225, fe=210, ba=105, be=70, asp=55), dict(fa=200, fe=180, ba=140, be=110, asp=40)]
    keys = []
    if approach:
        keys.append(K(ms[0], **dict(STAND, t=lean[0] + 6, R=(0.8, 0, -0.8), L=(plant[0] * 0.6, 1.0, 0.4), lp=20, rp=30, hip=4.9, **{k: v for k, v in ar[0].items()}), n=1))
    keys += [
        K(ms[1], L=plant, lp=0, R=back[:3], rp=back[3], t=lean[0], h=-8, hip=4.7, ry=yaw * 0.4, **ar[0], n=1),
        K(ms[2], L=plant, R=hit[:3], rp=hit[3], ry=yaw, t=lean[1], h=-12, hip=4.6, fx=fx_hit, **ar[1]),
        K(ms[3], L=plant, R=follow[:3], rp=follow[3], ry=yaw * 0.6, t=lean[2], h=-6, hip=4.7, lp=10, bz=hop * 0.5, **ar[2], n=1),
        K(ms[4], **(end or dict(STAND, R=(0.6, 0, plant[2] + 0.8), L=plant, t=6, bz=hop)))]
    return keys


reg('lofted_pass', kick(back=(0.6, 2.8, -2.2, 60), hit=(-0.3, 0.3, 2.2, 20), follow=(-0.2, 4.0, 3.0, 20), lean=(0, -12, -18)),
    note='long lofted ball: leans back, gets under it, high follow-through. Contact frame = the 3rd key (see durations).')
reg('driven_pass', kick(back=(0.5, 2.4, -1.8, 80), hit=(-0.1, 0.6, 2.2, 55), follow=(0.0, 1.9, 3.4, 50), lean=(12, 10, 6)),
    note='low driven pass: over the ball, punchy follow-through.')
reg('through_pass', kick(back=(0.9, 0.9, -0.6, 10), hit=(-0.3, 0.5, 2.0, 0), follow=(-0.6, 1.0, 3.0, 0), yaw=-75, lean=(8, 6, 4),
                         arms=[dict(fa=176, fe=150, ba=190, be=180, asp=24)] * 4, ms=(90, 70, 50, 90, 120)),
    note='disguised side-foot: tiny backswing, open hip (inside of the foot), arms quiet.')
reg('cross', mirror=True, keys=kick(back=(1.4, 2.8, -1.6, 65), hit=(0.2, 0.5, 2.2, 40), follow=(-1.9, 2.8, 2.2, 35), plant=(-1.8, 0, 1.0), lean=(2, -8, -6),
                  arms=[dict(fa=140, fe=110, ba=215, be=200, asp=50), dict(fa=210, fe=190, ba=110, be=70, asp=70),
                        dict(fa=230, fe=210, ba=100, be=60, asp=70), dict(fa=200, fe=180, ba=140, be=110, asp=40)]),
    note='wide whipped cross: wraps the foot around the ball, follow-through crosses the body.')
reg('shot_placed', mirror=True, keys=kick(back=(0.9, 1.4, -1.2, 20), hit=(-0.2, 0.5, 2.1, 0), follow=(-0.5, 1.6, 3.2, 0), yaw=-70, lean=(10, 8, 4)),
    note='side-foot finish (placement).')
reg('shot_power', mirror=True, keys=kick(back=(0.5, 3.6, -2.6, 85), hit=(-0.1, 0.6, 2.3, 60), follow=(0.1, 4.2, 3.4, 45), lean=(10, 6, -6), hop=1.6,
                       ms=(100, 90, 50, 110, 150), fx_hit=(('burst3', -0.1, 1.0, 3.6, 1.6, 'W', 'Y'),)),
    note='laces strike: big backswing, lands on the striking foot (small forward travel). A small white impact spark '
         'at the contact frame is in fx.png (no ball).')

# ---------------------------------------------------------------- volley
reg('volley_strike', mirror=True, keys=[
    K(90, **dict(STAND, t=4, h=-10, fa=150, ba=200, asp=40, n=1)),
    K(90, L=(-1.2, 0, 0.0), R=(1.8, 2.2, -1.6), rp=40, t=-6, h=-10, hip=4.8, fa=110, fe=80, ba=220, be=200, asp=70),
    K(70, R=(0.4, 3.0, 2.6), rp=50, ry=-20, t=-14, h=-8, hip=4.9, fa=210, fe=190, ba=100, be=60, asp=80),
    K(90, R=(-1.6, 2.6, 2.2), rp=40, t=-10, hip=4.9, fa=225, fe=210, ba=120, be=90, asp=70, n=1),
    K(130, **dict(STAND, R=(0.4, 0, 1.2), t=8))],
    note='side volley: leans away, leg swings through at hip height. Contact = 3rd key.')

# ---------------------------------------------------------------- header attack (jump forward)
reg('header_attack', [
    K(90, **dict(STAND, t=20, h=-6, hip=4.3, R=(0.9, 0, 0.6), L=(-0.9, 0, -0.4), fa=210, fe=230, ba=210, be=230, asp=24, n=1)),
    K(90, t=-14, h=-18, hip=5.0, air=1.6, R=(0.9, 1.2, 0.2), L=(-0.9, 0.6, -0.8), rp=40, lp=40, fa=120, fe=90, ba=120, be=90, asp=40, bz=0.4),
    K(70, t=-20, h=-16, air=2.6, R=(0.9, 2.4, -1.4), L=(-0.9, 1.6, -1.2), fa=140, fe=110, ba=140, be=110, asp=50, bz=0.9),
    K(80, t=24, h=22, air=2.3, R=(0.9, 1.0, 0.6), L=(-0.9, 1.4, -0.6), fa=210, fe=220, ba=210, be=220, asp=46, bz=1.3,
      fx=(('burst3', 0, 14.5, 4.0, 1.4, 'W', 'Y'),), n=1),
    K(90, t=14, h=4, air=0.6, R=(0.9, 0.4, 1.6), L=(-0.9, 0.6, 0.8), fa=170, fe=150, ba=170, be=150, asp=30, bz=1.6),
    K(110, **dict(STAND, t=16, hip=4.5, R=(0.9, 0, 2.0), L=(-0.9, 0, 1.2), bz=1.7, fa=190, fe=200, ba=190, be=200)),
    K(110, **dict(STAND, R=(0.9, 0, 2.0), L=(-0.9, 0, 1.2), bz=1.7))],
    note='jumping header forward: arch back, snap the forehead through (impact spark at ~frame 5 above the head), small forward travel.')

# ---------------------------------------------------------------- stepover (in place, loopable)
SO = dict(STAND, t=10, h=-6, hip=4.7, R=(1.0, 0, 0.2), L=(-1.0, 0, 0.2), fa=176, fe=150, ba=184, be=210, asp=30)
reg('stepover_live', [
    K(70, **SO),
    K(70, R=(-0.6, 1.2, 2.0), rp=-10, px=-0.4, t=12, fa=200, fe=180, ba=150, be=120, asp=40),
    K(70, R=(-1.0, 1.0, 1.6), px=-0.6),
    K(80, R=(1.6, 0, 0.8), rp=0, px=0.6, t=12, fa=160, ba=200),
    K(70, **SO),
    K(70, L=(0.6, 1.2, 2.0), lp=-10, px=0.4, t=12, fa=150, fe=120, ba=200, be=180, asp=40),
    K(70, L=(1.0, 1.0, 1.6), px=0.6),
    K(80, L=(-1.6, 0, 0.8), lp=0, px=-0.6, t=12, fa=200, ba=160)],
    note='in-place double stepover (right then left), loopable. Ball sits ~2.4 units in front of the feet.')

# ---------------------------------------------------------------- skill burst (explosive first step)
reg('skill_burst', [
    K(80, **dict(STAND, t=26, h=-14, hip=4.2, R=(1.0, 0, 0.0), L=(-1.0, 0, -0.8), lp=20, fa=210, fe=150, ba=150, be=70, asp=18,
                fx=(('dust', 0, -0.5),))),
    K(70, t=34, h=-18, hip=4.4, R=(1.0, 2.0, 1.6), rp=50, L=(-1.0, 0, -0.8), lp=45, fa=150, fe=60, ba=220, be=140, bz=0.6,
      fx=(('dust', -1.0, -1.0),)),
    K(70, t=30, h=-14, hip=4.7, air=0.4, R=(1.0, 0.6, 3.0), rp=10, L=(-1.0, 1.4, -0.6), lp=60, fa=150, fe=60, ba=220, be=140, bz=1.6,
      fx=(('lines', 0.0, 1.0, 0, 0, 1),)),
    K(70, t=26, h=-12, hip=4.8, R=(1.0, 0, 3.0), rp=0, L=(-1.0, 2.0, 2.2), lp=50, fa=215, fe=130, ba=146, be=62, bz=2.6,
      fx=(('lines', 0.0, 2.0, 1, 0, 1),)),
    K(70, t=22, h=-8, hip=4.9, air=0.4, R=(1.0, 1.4, 3.4), rp=55, L=(-1.0, 0.8, 5.0), lp=0, fa=146, fe=62, ba=214, be=128, bz=3.8)],
    note='explosive first step out of a crouch with speed lines; travels forward ~0.45 m (see travel). Chain into run.')
