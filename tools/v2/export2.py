"""Export v2 scenes: per-actor slot sheets + UV sheets + FX sheet + atlas JSON + preview GIF.

usage: python3 export2.py <category> <move> [<move> ...]   (move names from any registry)
"""
import sys, os, json, random, math
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from v2 import SLOTS, SLOT_BASE, tone_rgb, FXPAL, DIRS, DIRNAMES, BODYCH, FILLCH, Layer, shade, SKIN_TONES, HAIR_COLOURS
import scene
from scene import render_move, CW, CH, CX, CY
import hair as HAIR

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
OUT = os.path.join(ROOT, 'assets', 'sprites')
HC = 28   # hair cell centre (cells are 56x56)


# ---------------------------------------------------------------- registry
def registry():
    import base_anims as BA
    import turnmoves, moves8, moves9, moves10, moves11
    from convert import base_scene, side_scene, SIDE_MOVES
    reg = {}
    for n in BA.ANIMS:
        reg[n] = base_scene(n)
    for n, (w, h) in SIDE_MOVES.items():
        reg[n] = ('side', w, h)
    for n, v in turnmoves.MOVES3.items():
        reg[n] = v
    import moves13, moves14, moves15
    for m in (moves13, moves14, moves15):
        for n, v in m.MOVES.items():
            reg[n] = v[:3]
    try:
        import moves12
        for n, v in moves12.MOVES.items():
            reg[n] = v[:3]
    except ModuleNotFoundError:
        pass
    for mn in V33_MODULES:          # v3.3 modules override older definitions of the same name
        m = __import__(mn)
        for n, v in m.MOVES.items():
            reg[n] = v[:3]
    return reg


V33_MODULES = ('moves16', 'moves17', 'moves18', 'moves19', 'moves20', 'moves21')


def resolve(reg, name):
    v = reg[name]
    if v[0] == 'side':
        from convert import side_scene
        return side_scene(name, v[1], v[2])
    return v


# ---------------------------------------------------------------- cleanup
def clean_actor(lay):
    c = lay.c
    for _ in range(2):
        m = c != '.'
        # stray pixels
        nb = np.zeros(c.shape, int)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dx or dy:
                    nb += np.roll(np.roll(m, dy, 0), dx, 1)
        c[m & (nb == 0)] = '.'
        # outline gaps: fill pixel touching transparency
        fill = np.isin(c, list(FILLCH))
        empty = c == '.'
        gap = np.zeros(c.shape, bool)
        gap[1:, :] |= fill[:-1, :] & empty[1:, :]
        gap[:-1, :] |= fill[1:, :] & empty[:-1, :]
        gap[:, 1:] |= fill[:, :-1] & empty[:, 1:]
        gap[:, :-1] |= fill[:, 1:] & empty[:, :-1]
        c[gap] = 'K'
    return lay


# ---------------------------------------------------------------- appearance + patterns (previews)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'patterns'))
import patterns as _PAT
PATTERNS = _PAT.PATTERNS


def pattern_is_trim(p, u, v, back=False):
    """u in 0..1 across the torso, v in 0..1 waist->collar (see assets/patterns/patterns.json)."""
    return _PAT.is_trim(p, u, v, back)


KIT_COLOURS = [(220, 30, 40), (30, 90, 200), (250, 250, 250), (20, 20, 24), (250, 200, 20), (20, 140, 60),
               (120, 30, 140), (250, 120, 20), (110, 190, 240), (130, 20, 40), (0, 80, 70), (240, 120, 170)]


def random_look(rng, team=None):
    j = team or (rng.choice(KIT_COLOURS), rng.choice(KIT_COLOURS), rng.choice(PATTERNS))
    return dict(skin=rng.choice(SKIN_TONES), hair=rng.randrange(len(HAIR.STYLES)), hair_col=rng.choice(HAIR_COLOURS),
                jersey=j[0], trim=j[1], pattern=j[2], shorts=rng.choice([j[0], j[1], (250, 250, 250), (20, 20, 24)]),
                sock=rng.choice([j[0], j[1], (250, 250, 250)]), boot=rng.choice([(20, 20, 20), (250, 250, 250), (240, 60, 40), (40, 200, 240), (250, 210, 40)]),
                long_sleeve=rng.random() < 0.3, long_sock=rng.random() < 0.75, armband=(250, 200, 20) if rng.random() < 0.12 else None,
                headband=rng.choice([(250, 250, 250), (20, 20, 20), (220, 30, 40)]) if rng.random() < 0.15 else None,
                gloves=None)


def look_palette(lk):
    """slot char -> RGB for one look (reference implementation of the recolour rules)."""
    key = id(lk)
    if key in _pal_cache and _pal_cache[key][0] is lk:
        return _pal_cache[key][1]
    s, j, t = lk['skin'], lk['jersey'], lk['trim']
    sleeve = lk.get('sleeve') or j
    base = {'skin': s, 'jersey': j, 'trim': t, 'sleeve': sleeve, 'armband': lk['armband'] or sleeve,
            'forearm': sleeve if lk['long_sleeve'] else s, 'hand': lk['gloves'] or s, 'shorts': lk['shorts'],
            'shin': lk['sock'] if lk['long_sock'] else s, 'sock': lk['sock'], 'boot': lk['boot'],
            'boot_trim': lk.get('boot_trim') or ((250, 250, 250) if sum(lk['boot']) < 300 else (30, 30, 36)),
            'hair': lk['hair_col'], 'brow': tone_rgb(lk['hair_col'], 'shade') if sum(lk['hair_col']) > 200 else lk['hair_col'],
            'headband': lk['headband'] or (250, 250, 250),
            'outline': (20, 12, 28), 'eye': (24, 16, 20), 'eye_white': (236, 236, 228)}
    pal = {}
    for ch, (nm, tone) in SLOT_BASE.items():
        pal[ch] = base[nm] if tone == 'fixed' else tone_rgb(base[nm], tone)
    _pal_cache[key] = (lk, pal)
    return pal


_pal_cache = {}
import r3 as _r3
_J2T = str.maketrans({_r3.tch('J', t): _r3.tch('T', t) for t in _r3.TONES})


def paint_actor(img_px, lay_c, uv, isuv, lk, ox, oy, W, H):
    pal = look_palette(lk)
    h, w = lay_c.shape
    ys, xs = np.nonzero(lay_c != '.')
    for y, x in zip(ys, xs):
        ch = lay_c[y, x]
        col = pal.get(ch, (255, 0, 255))
        if isuv[y, x] and SLOT_BASE.get(ch, ('',))[0] == 'jersey' and pattern_is_trim(lk['pattern'], uv[y, x, 0] / 255, uv[y, x, 1] / 255):
            col = pal[ch.translate(_J2T)]
        X, Y = x + ox, y + oy
        if 0 <= X < W and 0 <= Y < H:
            img_px[X, Y] = col + (255,)


_hair_cache = {}


def hair_sprites(style_i, d):
    key = (style_i, d)
    if key not in _hair_cache:
        fr, bk = HAIR.render_hair(HAIR.STYLES[style_i], d)
        _hair_cache[key] = (fr.c, bk.c)
    return _hair_cache[key]


_hb_cache = {}


def paint_overlay(img_px, arr, lk, ax, ay, rot, W, H):
    pal = look_palette(lk)
    a = np.rot90(arr, -rot) if rot else arr
    h, w = a.shape
    # hair sprites are 40x48 with head centre at (20,20); after rotation keep centre aligned
    cy0, cx0 = 20, 20
    if rot == 1:
        cx0, cy0 = arr.shape[0] - 1 - 20, 20
    elif rot == 2:
        cx0, cy0 = arr.shape[1] - 1 - 20, arr.shape[0] - 1 - 20
    elif rot == 3:
        cx0, cy0 = 20, arr.shape[1] - 1 - 20
    ys, xs = np.nonzero(a != '.')
    for y, x in zip(ys, xs):
        X, Y = int(round(ax - cx0 + x)), int(round(ay - cy0 + y))
        if 0 <= X < W and 0 <= Y < H:
            img_px[X, Y] = pal.get(a[y, x], (255, 0, 255)) + (255,)


# ---------------------------------------------------------------- export one move
def export_move(cat, name, fn, fw1, fh1, seed=1, extra=None):
    fw, fh = int(fw1 * 2), int(fh1 * 2)
    out_dir = os.path.join(OUT, cat, name)
    os.makedirs(out_dir, exist_ok=True)
    per_dir = {}
    actor_ids = []
    issues = []
    for d in DIRS:
        frames = render_move(fn, d)
        ub = np.zeros((CH, CW), bool)
        ua = np.zeros((CH, CW), bool)
        for fr, _ in frames:
            for a in fr.actors:
                clean_actor(a['layer'])
                ub |= a['layer'].c != '.'
                if a['id'] not in actor_ids:
                    actor_ids.append(a['id'])
            if fr.ballpos is not None:
                X, Y = fr.ballpos
                ua[max(0, int(Y) - 6):int(Y) + 7, max(0, int(X) - 6):int(X) + 7] = True
        ua |= ub
        bys, bxs = np.nonzero(ub)
        ays, axs = np.nonzero(ua)
        if len(bys) == 0:
            bys, bxs, ays, axs = np.array([CH // 2]), np.array([CW // 2]), np.array([CH // 2]), np.array([CW // 2])
        x0 = ((axs.min() + axs.max() + 1) // 2 - fw // 2) if axs.max() - axs.min() + 6 <= fw else ((bxs.min() + bxs.max() + 1) // 2 - fw // 2)
        y0 = (ays.max() + 4 - fh) if ays.max() - ays.min() + 8 <= fh else min(ays.max() + 4, max(bys.max() + 4, bys.min() - 3 + fh)) - fh
        per_dir[d] = (frames, x0, y0)
        if bys.max() - y0 >= fh - 1 or bys.min() - y0 <= 0:
            issues.append(f'{d}: player touches top/bottom')
    n = len(per_dir['E'][0])
    durs = [ms for _, ms in per_dir['E'][0]]
    sheets = {aid: Image.new('RGBA', (fw * n, fh * 8), (0, 0, 0, 0)) for aid in actor_ids}
    uvs = {aid: Image.new('RGBA', (fw * n, fh * 8), (0, 0, 0, 0)) for aid in actor_ids}
    fx = Image.new('RGBA', (fw * n, fh * 8), (0, 0, 0, 0))
    cells = {}
    for r, d in enumerate(DIRS):
        frames, x0, y0 = per_dir[d]
        cells[d] = []
        for k, (fr, _) in enumerate(frames):
            cell = []
            for order, a in enumerate(fr.actors):
                lay = a['layer']
                sp, up = sheets[a['id']].load(), uvs[a['id']].load()
                sub = lay.c[y0:y0 + fh, x0:x0 + fw]
                ys, xs = np.nonzero(sub != '.')
                for y, x in zip(ys, xs):
                    ch = sub[y, x]
                    sp[k * fw + x, r * fh + y] = SLOTS[ch][1] + (255,)
                    if lay.isuv[y0 + y, x0 + x]:
                        u, v = lay.uv[y0 + y, x0 + x]
                        up[k * fw + x, r * fh + y] = (int(u), int(v), 160 if getattr(lay, 'uvback', None) is not None and lay.uvback[y0 + y, x0 + x] else 255, 255)
                an = a['anchor']
                cell.append(dict(id=a['id'], order=order, head=dict(x=round(float(an['x']) - x0, 1), y=round(float(an['y']) - y0, 1),
                                                                     dir=an['dir'], rot=int(an['rot']))))
            cells[d].append(cell)
            fp = fx.load()
            sub = fr.fx.c[y0:y0 + fh, x0:x0 + fw]
            ys, xs = np.nonzero(sub != '.')
            for y, x in zip(ys, xs):
                ch = sub[y, x]
                col = FXPAL.get(ch, (255, 0, 255))
                fp[k * fw + x, r * fh + y] = col + ((150,) if ch == 'k' else (255,))
    for aid in actor_ids:
        sheets[aid].save(os.path.join(out_dir, f'actor_{aid}.png'))
        uvs[aid].save(os.path.join(out_dir, f'actor_{aid}_uv.png'))
    fx.save(os.path.join(out_dir, 'fx.png'))
    origin = {d: [int(CX - per_dir[d][1]), int(CY - per_dir[d][2])] for d in DIRS}   # where the move's start spot (world 0,0) sits in each frame
    atlas = dict(name=name, category=cat, frame_w=fw, frame_h=fh, frames=n, durations=durs, dirs=DIRS, origin=origin,
                 scale=2, scene_tilt=scene.SCENE_TILT,
                 actors=actor_ids, sheets={aid: f'actor_{aid}.png' for aid in actor_ids},
                 uv={aid: f'actor_{aid}_uv.png' for aid in actor_ids}, fx='fx.png', cells=cells)
    # travel: cumulative screen offset (px) of the main actor's ground point from the origin, per dir per frame
    trav = {}
    for d in DIRS:
        frames = per_dir[d][0]
        tl = []
        for fr, _ in frames:
            m = [a for a in fr.actors if a['id'] in ('main', 'main_keeper')]
            if not m:
                tl.append([0, 0]); continue
            X_, Y_, _ = scene.P(scene.cam0(d), m[0]['x'], 0, m[0]['z'])
            tl.append([int(round(X_ - CX)), int(round(Y_ - CY - 0.5))])
        trav[d] = tl
    if any(v != [0, 0] for tl in trav.values() for v in tl):
        atlas['travel'] = trav
    has_ball = any(fr.ballpos is not None for d in DIRS for fr, _ in per_dir[d][0])
    atlas['ball_in_sheet'] = bool(has_ball)
    if extra:
        ex = extra(per_dir) if callable(extra) else extra
        atlas.update(ex)
    with open(os.path.join(out_dir, 'atlas.json'), 'w') as f:
        json.dump(atlas, f, separators=(',', ':'))
    preview(out_dir, name, per_dir, actor_ids, fw, fh, n, durs, seed)
    return issues


def preview(out_dir, name, per_dir, actor_ids, fw, fh, n, durs, seed):
    rng = random.Random(hash(name) % 10000 + seed)
    teamA = (rng.choice(KIT_COLOURS), rng.choice(KIT_COLOURS), rng.choice(PATTERNS))
    teamB = (rng.choice(KIT_COLOURS), rng.choice(KIT_COLOURS), rng.choice(PATTERNS))
    looks = {}
    for aid in actor_ids:
        team = teamB if aid.startswith('opp') or aid.startswith('keeper') else teamA
        lk = random_look(rng, team)
        if 'keeper' in aid:
            lk.update(jersey=(250, 210, 30) if team is teamA else (60, 200, 90), pattern='plain', gloves=(240, 240, 240), long_sleeve=True)
        looks[aid] = lk
    layout = {'NW': (0, 0), 'N': (1, 0), 'NE': (2, 0), 'W': (0, 1), 'E': (2, 1), 'SW': (0, 2), 'S': (1, 2), 'SE': (2, 2)}
    gw, gh = (fw + 4) * 3, (fh + 4) * 3
    imgs = []
    for k in range(n):
        g = Image.new('RGBA', (gw, gh), (34, 100, 40, 255))
        for d, (cx, cy) in layout.items():
            frames, x0, y0 = per_dir[d]
            fr = frames[k][0]
            tile = Image.new('RGBA', (fw, fh), (78, 160, 60, 255))
            px = tile.load()
            for a in fr.actors:
                lk = looks[a['id']]
                an = a['anchor']
                ax, ay = an['x'] - x0, an['y'] - y0
                frn, bkn = hair_sprites(lk['hair'], an['dir'])
                paint_overlay(px, bkn, lk, ax, ay, an['rot'], fw, fh)
                lay = a['layer']
                paint_actor(px, lay.c[y0:y0 + fh, x0:x0 + fw], lay.uv[y0:y0 + fh, x0:x0 + fw], lay.isuv[y0:y0 + fh, x0:x0 + fw], lk, 0, 0, fw, fh)
                paint_overlay(px, frn, lk, ax, ay, an['rot'], fw, fh)
                if lk['headband']:
                    if an['dir'] not in _hb_cache:
                        _hb_cache[an['dir']] = HAIR.render_headband(an['dir']).c
                    paint_overlay(px, _hb_cache[an['dir']], lk, ax, ay, an['rot'], fw, fh)
            sub = fr.fx.c[y0:y0 + fh, x0:x0 + fw]
            ys, xs = np.nonzero(sub != '.')
            for y, x in zip(ys, xs):
                ch = sub[y, x]
                if ch == 'k':
                    c = px[x, y]; px[x, y] = (c[0] // 2, c[1] // 2, c[2] // 2, 255)
                else:
                    px[x, y] = FXPAL.get(ch, (255, 0, 255)) + (255,)
            g.alpha_composite(tile, (cx * (fw + 4) + 2, cy * (fh + 4) + 2))
        sc = 2
        imgs.append(g.convert('RGB').resize((gw * sc, gh * sc), Image.NEAREST))
    pal = imgs[0].quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    q = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in imgs]
    q[0].save(os.path.join(out_dir, 'preview.gif'), save_all=True, append_images=q[1:], duration=durs, loop=0, disposal=1)


def _overlay_png(lays_rows, path):
    img = Image.new('RGBA', (56 * 8, 56 * len(lays_rows)), (0, 0, 0, 0))
    px = img.load()
    for r, row in enumerate(lays_rows):
        for c, lay in enumerate(row):
            ys, xs = np.nonzero(lay.c != '.')
            for y, x in zip(ys, xs):
                px[c * 56 + x + 8, r * 56 + y + 8] = SLOTS[lay.c[y, x]][1] + (255,)
    img.save(path)


def export_hair():
    d0 = os.path.join(OUT, 'hair')
    os.makedirs(d0, exist_ok=True)
    for f in os.listdir(d0):
        if f.startswith('hair_') and f.endswith('.png'):
            os.remove(os.path.join(d0, f))
    meta = []
    for i, st in enumerate(HAIR.STYLES):
        fronts, backs = [], []
        for d in DIRS:
            fr, bk = HAIR.render_hair(st, d)
            fronts.append(fr); backs.append(bk)
        fn = f'hair_{i:02d}_{st["name"]}.png'
        _overlay_png([fronts, backs], os.path.join(d0, fn))
        meta.append(dict(id=i, name=st['name'], file=fn))
    acc = []
    for nm, f in HAIR.ACCESSORIES.items():
        fn = 'headband.png' if nm == 'headband' else f'acc_{nm}.png'
        _overlay_png([[f(d) for d in DIRS]], os.path.join(d0, fn))
        acc.append(dict(name=nm, file=fn, slot='headband (X)', layer='front (after hair)',
                        hides_hair_top=nm in ('cap', 'beanie')))
    with open(os.path.join(d0, 'hair.json'), 'w') as f:
        json.dump(dict(cell=56, head_centre=[28, 28], rows=['front', 'back'], dirs=DIRS, styles=meta,
                       headband='headband.png', accessories=acc,
                       note='front drawn after the body, back before it; rotate by head.rot*90deg clockwise about the head centre. '
                            'Colours are slot colours (slots.json): hair C in 4 tones, outline K; accessories use the headband slot X in 4 tones. '
                            'Accessory sheets have one row (8 dirs) and are drawn after the hair front layer.'), f, indent=1)


def write_slots():
    os.makedirs(OUT, exist_ok=True)
    slots = {}
    for k, v in SLOTS.items():
        base, tone = SLOT_BASE.get(k, (v[0], 'fixed'))
        e = dict(name=v[0], rgb=list(v[1]), base=base, tone=tone)
        slots[k if ord(k) < 0xE000 else 'u%04X' % ord(k)] = e
    with open(os.path.join(OUT, 'slots.json'), 'w') as f:
        json.dump(dict(version=3, slots=slots, fx={(k if ord(k) < 0xE000 else 'u%04X' % ord(k)): list(v) for k, v in FXPAL.items()},
                       tones=dict(mid='c', hi='c + (255-c)*k + (6,4,0), k=0.30 (0.22 if luma<=60)',
                                  shade='(r*0.70, g*0.70, b*0.76+14)', deep='(r*0.42+4, g*0.38+2, b*0.46+18)'),
                       bases=dict(skin='skin tone', jersey='shirt main', trim='collar / pattern 2nd colour', sleeve='sleeve colour (usually jersey)',
                                  armband='captain band; = sleeve colour when none', forearm='= sleeve (long sleeves) or skin (short)',
                                  hand='= skin, or glove colour', shorts='shorts', shin='= sock (long socks) or skin (short)', sock='socks',
                                  boot='boots', boot_trim='boot stripe/logo', hair='hair colour', brow='eyebrows (= hair, or hair shade for light hair)',
                                  headband='headband / accessory colour', outline='fixed', eye='fixed', eye_white='fixed'),
                       patterns=PATTERNS, skin_tones=SKIN_TONES, hair_colours=HAIR_COLOURS,
                       note='See assets/CONTRACT.md. Every pixel colour of actor/hair sheets is an exact slot rgb; recolour = '
                            'tone(base colour of the look). UV sheets: R=u across torso, G=v waist->collar, B=255 front of shirt, 160 back.'), f, indent=1)


if __name__ == '__main__':
    cat = sys.argv[1]
    names = sys.argv[2:]
    reg = registry()
    write_slots()
    if cat == 'moves12':
        import moves12
        todo = [(v[3], n) for n, v in moves12.MOVES.items() if not names or n in names]
        for c, nm in todo:
            fn, w, h = resolve(reg, nm)
            iss = export_move(c, nm, fn, w, h)
            print(c, nm, 'OK' if not iss else iss, flush=True)
        sys.exit()
    if cat in ('moves13', 'moves14', 'moves15') + V33_MODULES:
        mod = __import__(cat)
        newer = set()
        for mn in V33_MODULES:
            if mn != cat and (cat not in V33_MODULES or V33_MODULES.index(mn) > V33_MODULES.index(cat)):
                newer |= set(__import__(mn).MOVES)
        for nm, v in mod.MOVES.items():
            if names and nm not in names:
                continue
            if nm in newer:
                continue         # superseded by a v3.3 module
            iss = export_move(v[3], nm, v[0], v[1], v[2], extra=v[4] if len(v) > 4 else None)
            print(v[3], nm, 'OK' if not iss else iss, flush=True)
        sys.exit()
    if cat == 'hair':
        export_hair(); print('hair done'); sys.exit()
    newer = set()
    for mn in V33_MODULES:
        newer |= set(__import__(mn).MOVES)
    for nm in names:
        if nm in newer:
            print(nm, 'skipped (v3.3 module owns it)'); continue
        fn, w, h = resolve(reg, nm)
        iss = export_move(cat, nm, fn, w, h)
        print(nm, 'OK' if not iss else iss, flush=True)
