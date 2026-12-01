"""Turn older move formats into v2 scene frames.

* base animations (base_anims.ANIMS): single actor, poses with dz / held ball
* side-view moves (moves_side_v1.MOVES): recorded once, re-expressed in world units
"""
import numpy as np
import base_anims as BA

# ---------------------------------------------------------------- base animations
def base_scene(name):
    seq, w, h = BA.ANIMS[name]
    if (w, h) == (16, 24):
        w, h = 20, 30          # v2 heads + hair need more headroom
    else:
        w, h = w + 4, h + 12

    def fn(d):
        out = []
        for pose, ms in seq:
            p = dict(pose)
            dz = p.pop('dz', 0.0)
            parts = {'body': [(p, 0, 0, dz, 'P*' if name.startswith('keeper') else None)]}
            b = p.get('ball')
            if isinstance(b, tuple):
                p.pop('ball')
                parts['ball'] = (b[0], max(0.0, b[1] - 2.0), b[2], 0)
            out.append((parts, ms))
        return out
    return fn, w, h


# ---------------------------------------------------------------- side-view moves (batches 1-3)
class _Rec:
    def __init__(self):
        self.ops = []

    def put(self, x, y, ch):
        self.ops.append(('put', x, y, ch))


def record_side(name):
    import moves_side_v1 as M
    import rig
    from clean import clean_player

    def side_clearance(pose, shirt):
        lay, info = rig.render_player(pose, 96, 64, shirt=shirt)
        clean_player(lay)
        ys = np.nonzero(np.isin(lay.c, list('KBSrP')).any(axis=1))[0]
        return (max(0.0, 36 - ys.max()) if len(ys) else 0.0), info

    frames = []

    def rec_scene(items, fx=None, pre=None):
        fr = dict(players=[], pre=[], post=[])
        if pre:
            d = _Rec(); pre(d); fr['pre'] = d.ops
        info = {}
        for it in items:
            kind, pose = it[0], it[1]
            extra = it[2] if len(it) > 2 else ('B' if kind == 'p' else 'L')
            clr, inf = side_clearance(pose, extra if kind == 'p' else 'B')
            fr['players'].append((kind, pose, extra, clr))
            if kind == 'p' and extra in ('B', 'P'):
                info = inf
        if fx:
            d = _Rec(); fx(d, info); fr['post'] = d.ops
        return fr

    def rec_frame(pose=None, fx=None, pre=None):
        return rec_scene([('p', pose)] if pose else [], fx, pre)

    def mk(nm):
        def f(d, *a, **k):
            d.ops.append((nm, a, k))
        return f
    names = ['ball', 'shadow', 'burst', 'trail', 'speed_lines', 'aura', 'dust', 'spiral', 'swoosh', 'rainbow_arc']
    saved = {n: getattr(M, n) for n in names + ['frame', 'scene']}
    for n in names:
        setattr(M, n, mk(n))
    M.frame, M.scene = rec_frame, rec_scene
    try:
        out = M.MOVES[name]()
    finally:
        for n, v in saved.items():
            setattr(M, n, v)
    return out


def side_scene(name, fw, fh):
    rec = record_side(name)
    first = rec[0][0]
    mains = [p for p in first['players'] if p[0] == 'p' and p[2] in ('B', 'P')]
    x0 = (mains[0] if mains else first['players'][0])[1]['hip'][0]

    def Z(x):
        return x - x0

    def H(y):              # side screen y of a ball centre -> v2 ball height (ball rests at 0)
        return max(0.0, 33 - y)

    def conv_ops(ops, main_z):
        res = []
        for op in ops:
            if op[0] == 'put':
                continue
            nm, a, k = op
            if nm == 'ball':
                continue
            if nm == 'burst':
                res.append(('burst3', 0, 36 - a[1], Z(a[0]), a[2] if len(a) > 2 else k.get('r', 5),
                            a[3] if len(a) > 3 else 'W', a[4] if len(a) > 4 else 'Y'))
            elif nm == 'trail':
                res.append(('trail3', 0, H(a[1]), Z(a[0]), 0, H(a[3]), Z(a[2]),
                            k.get('cols', a[4] if len(a) > 4 else ('Y', 'O', 'R')), k.get('width', a[5] if len(a) > 5 else 5)))
            elif nm == 'speed_lines':
                res.append(('lines', 0, main_z, a[4] if len(a) > 4 else k.get('phase', 0), 0, 1))
            elif nm == 'aura':
                res.append(('aura', a[0] if a else ('Y', 'O')))
            elif nm == 'dust':
                res.append(('dust', 0, Z(a[0])))
            elif nm == 'spiral':
                res.append(('smear', 0, max(1.0, 36 - a[1]), Z(a[0]), a[2] * 0.6, a[4] if len(a) > 4 else 0))
            elif nm == 'swoosh':
                res.append(('arc3', [(0, max(0.0, 33 - y), Z(x)) for x, y in a[0]], a[1] if len(a) > 1 else 'W'))
            elif nm == 'rainbow_arc':
                pts = a[0]
                for o, col in ((1.2, 'R'), (0.4, 'Y'), (-0.4, 'L')):
                    res.append(('arc3', [(0, max(0.0, 33 - y) + o, Z(x)) for x, y in pts], col))
        return res

    def ball_of(ops):
        for op in ops:
            if op[0] == 'ball':
                nm, a, k = op
                return (0, H(a[1]), Z(a[0]), a[2] if len(a) > 2 else k.get('spin', 0))
        return None

    def fn(d):
        out = []
        for fr, ms in rec:
            body, ghosts = [], []
            main_z = 0
            for kind, pose, extra, clr in fr['players']:
                p = {k: v for k, v in pose.items() if k not in ('hip', 'facing')}
                if clr > 0.6:
                    p['air'] = clr
                turn = 0 if pose.get('facing', 1) == 1 else 4
                z = Z(pose['hip'][0])
                if kind == 'p':
                    role = {'B': None, 'r': 'r', 'P': 'P*'}.get(extra)
                    body.append((p, turn, 0, z, role))
                    if role in (None, 'P*'):
                        main_z = z
                else:
                    ghosts.append((p, turn, 0, z))
            parts = dict(body=body, ghost=ghosts, pre=conv_ops(fr['pre'], main_z), fx=conv_ops(fr['post'], main_z))
            b = ball_of(fr['post']) or ball_of(fr['pre'])
            if b:
                parts['ball'] = b
            out.append((parts, ms))
        return out
    return fn, fw, fh


SIDE_MOVES = {   # name: (frame w, frame h) in v1 units (doubled at export)
    'drive_shot': (64, 72), 'bicycle_kick': (64, 72), 'diving_header': (64, 72), 'corkscrew_volley': (64, 72),
    'step_over': (64, 72), 'elastico': (64, 72), 'roulette': (64, 72), 'rainbow_flick': (64, 72), 'nutmeg': (72, 80),
    'burst_cut': (64, 72), 'shoulder_charge': (72, 72), 'flying_block': (72, 72), 'interception': (64, 72),
    'clearing_header': (64, 80), 'keeper_fingertip': (64, 80), 'keeper_punch': (64, 72), 'keeper_smother': (72, 72),
}
