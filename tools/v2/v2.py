"""SoccerPros v2 sprite core.

* 32x48-class players (2x the v1 rig), two-tone shading, 1px outlines per body part.
* Bodies are drawn in SLOT colours (see SLOTS) so the game can recolour any kit,
  skin tone, sleeve length, sock length, boots, gloves and armband at runtime.
* Jersey pixels also get a UV value (torso-local across/along) so the game can
  paint any jersey pattern (stripes, hoops, sash...) at runtime.
* Heads are drawn bald; hairstyles and headbands are separate overlays positioned
  with per-frame head anchors (x, y, facing direction, 90-degree rotation).
* Every move is a SCENE: several actors (own player, opponents, teammates, keeper)
  plus one FX layer (ball, trails, bursts...). Each actor is exported separately so
  the game can dress every actor as a real player.

Coordinates: world units (x = actor's right, h = height, z = forward); 1 unit = S px.
Angles in poses: 0 up, 90 forward, 180 down, 270 back (sagittal plane).
"""
import math
import numpy as np

S = 2.0                     # pixels per world unit (v1 was 1)
TILT = 0.38                 # body depth foreshortening
SCENE_TILT = 1.3            # spacing between things along the depth axis
DIRS = ['E', 'SE', 'S', 'SW', 'W', 'NW', 'N', 'NE']
DIRNAMES = dict(E='EAST', SE='SOUTHEAST', S='SOUTH', SW='SOUTHWEST', W='WEST', NW='NORTHWEST', N='NORTH', NE='NORTHEAST')

L_TORSO, L_NECK = 5.6, 3.1
L_UARM, L_FARM = 2.6, 2.5
L_THIGH, L_SHIN, L_FOOT = 2.9, 2.8, 2.2
SHOULDER_W, HIP_W = 3.4, 1.5
HEAD_RX, HEAD_RY = 4.3, 5.0   # px (head is a 9x11-ish ellipse)
LIMB_W, ARM_W = 3.8, 3.4      # px
BALL_R = 3.0                  # world units (ball radius ~ 6px; sprite 13px)

# ---------------------------------------------------------------- slot palette
# char -> (slot name, export colour). Lower-case = shade of the upper-case slot.
SLOTS = {
    'K': ('outline', (20, 12, 28)),
    'S': ('skin', (255, 0, 0)), 's': ('skin_shade', (160, 0, 0)),
    'J': ('jersey', (0, 255, 0)), 'j': ('jersey_shade', (0, 160, 0)),
    'T': ('trim', (0, 0, 255)), 't': ('trim_shade', (0, 0, 160)),
    'U': ('sleeve', (255, 255, 0)), 'u': ('sleeve_shade', (160, 160, 0)),
    'A': ('armband', (255, 128, 0)), 'a': ('armband_shade', (160, 80, 0)),
    'L': ('forearm', (255, 0, 255)), 'l': ('forearm_shade', (160, 0, 160)),
    'N': ('hand', (0, 255, 255)), 'n': ('hand_shade', (0, 160, 160)),
    'H': ('shorts', (128, 0, 255)), 'h': ('shorts_shade', (80, 0, 160)),
    'Q': ('shin', (255, 0, 128)), 'q': ('shin_shade', (160, 0, 80)),
    'O': ('sock', (0, 128, 255)), 'o': ('sock_shade', (0, 80, 160)),
    'F': ('boot', (128, 255, 0)), 'f': ('boot_shade', (80, 160, 0)),
    'E': ('eye', (64, 64, 64)),
    # hair / headband overlays
    'C': ('hair', (255, 192, 128)), 'c': ('hair_shade', (192, 128, 64)),
    'X': ('headband', (128, 255, 255)), 'x': ('headband_shade', (80, 160, 160)),
}
# fixed effect colours (not recoloured)
FXPAL = {'1': (252, 252, 252), '2': (248, 184, 0), '3': (228, 92, 16), '4': (168, 16, 0), '5': (60, 188, 252),
         '6': (188, 188, 188), '7': (88, 24, 136), '8': (32, 56, 236), 'K': (0, 0, 0), 'k': (0, 0, 0)}
SHADE = {c: c.lower() for c in 'SJTUALNHQOFCX'}
BODYCH = set('KSsJjTtUuAaLlNnHhQqOoFfE')
FILLCH = BODYCH - {'K', 'E'}
# v1 effect letters -> v2 effect digits
FXMAP = {'W': '1', 'Y': '2', 'O': '3', 'R': '4', 'L': '5', 'G': '6', 'B': '8', 'K': '7', 'k': 'k'}

# preview palettes (the game has its own; these are for GIF previews)
SKIN_TONES = [(255, 214, 170), (241, 194, 150), (224, 172, 128), (198, 140, 96), (171, 112, 72),
              (141, 85, 50), (112, 64, 38), (86, 48, 28)]
HAIR_COLOURS = [(20, 16, 18), (58, 36, 22), (96, 60, 34), (140, 96, 56), (214, 176, 98), (240, 226, 170),
                (176, 64, 26), (122, 40, 30), (200, 200, 200), (60, 90, 200), (220, 80, 160), (40, 160, 90)]


def shade(rgb, k=0.68):
    return tuple(int(c * k) for c in rgb)


class Layer:
    def __init__(self, w, h):
        self.c = np.full((h, w), '.', dtype='<U1')
        self.uv = np.zeros((h, w, 2), dtype=np.uint8)   # jersey u,v (0-255)
        self.isuv = np.zeros((h, w), dtype=bool)

    def put(self, x, y, ch):
        h, w = self.c.shape
        if 0 <= x < w and 0 <= y < h:
            self.c[y, x] = ch

    def ok(self, x, y):
        h, w = self.c.shape
        return 0 <= x < w and 0 <= y < h


LIGHT = np.array([-0.55, -0.83])   # light from the upper left (screen coords)


def seg(layer, p0, p1, width, ch, shade_ch=None, uv=False, overwrite=True):
    """Thick segment; pixels on the side away from the light get shade_ch."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L = math.hypot(dx, dy) or 1e-6
    ux, uy = dx / L, dy / L
    nx, ny = -uy, ux
    nl = nx * LIGHT[0] + ny * LIGHT[1]
    r = width / 2
    h, w = layer.c.shape
    for y in range(int(min(y0, y1) - r - 1), int(max(y0, y1) + r + 2)):
        for x in range(int(min(x0, x1) - r - 1), int(max(x0, x1) + r + 2)):
            if not (0 <= x < w and 0 <= y < h):
                continue
            px, py = x + 0.5 - x0, y + 0.5 - y0
            along = px * ux + py * uy
            across = px * nx + py * ny
            if -0.4 <= along <= L + 0.4 and abs(across) < r:
                if not overwrite and layer.c[y, x] != '.':
                    continue
                c = ch
                if shade_ch and across * nl < -0.18 * r:
                    c = shade_ch
                layer.c[y, x] = c
                if uv:
                    layer.uv[y, x] = (int(np.clip((across / r + 1) * 127.5, 0, 255)),
                                      int(np.clip(along / L * 255, 0, 255)))
                    layer.isuv[y, x] = True


def outline(layer):
    m = layer.c != '.'
    o = np.zeros_like(m)
    o[1:, :] |= m[:-1, :]; o[:-1, :] |= m[1:, :]; o[:, 1:] |= m[:, :-1]; o[:, :-1] |= m[:, 1:]
    o &= ~m
    layer.c[o] = 'K'
    return layer


def _sag(a, spread=0.0, side=1):
    r, s = math.radians(a), math.radians(spread)
    c = math.cos(s)
    return np.array([side * math.sin(s), math.cos(r) * c, math.sin(r) * c])


class Cam:
    def __init__(self, d, tilt=TILT):
        a = DIRS.index(d) * 45
        a = a + 22 * math.cos(math.radians(a))      # side views turn a little toward the camera
        phi = math.radians(a)
        self.f = np.array([math.cos(phi), math.sin(phi)])
        self.r = np.array([math.cos(phi + math.pi / 2), math.sin(phi + math.pi / 2)])
        self.d = d
        self.tilt = tilt

    def proj(self, p, ox, oy, scale=S):
        x, y, z = p
        X = z * self.f[0] + x * self.r[0]
        D = z * self.f[1] + x * self.r[1]
        return (ox + X * scale, oy - y * scale + D * self.tilt * scale), D


# ---------------------------------------------------------------- head
def head_dirs(d, rot_world):
    return d


def draw_head(layer, cx, cy, cam, rot=0):
    """Bald head (skin, shading, eyes, ears) centred at (cx, cy); rot in 90-degree steps."""
    tmp = Layer(40, 40)
    hx, hy = 20, 20
    f3 = np.array([cam.f[0], 0.0, cam.f[1]])     # face direction in (right, up, toward camera)
    r3 = np.array([cam.r[0], 0.0, cam.r[1]])
    for y in range(40):
        for x in range(40):
            dx, dy = (x + 0.5 - hx) / HEAD_RX, (y + 0.5 - hy) / HEAD_RY
            q = dx * dx + dy * dy
            if q >= 1.0:
                continue
            n = np.array([dx, -dy, math.sqrt(max(0.0, 1 - q))])
            a, b, c = n @ f3, n @ r3, n[1]
            ch = 'S'
            if n[0] * -LIGHT[0] + n[1] * LIGHT[1] < -0.25:
                ch = 's'
            # eyes
            if a > 0.5 and n[2] > 0.15:
                for side in (-1, 1):
                    if abs(b - side * 0.34) < 0.13 and abs(c - 0.02) < 0.12:
                        ch = 'E'
            # ears
            if abs(a) < 0.28 and abs(b) > 0.86 and abs(c + 0.05) < 0.28 and n[2] > 0.1:
                ch = 's'
            tmp.c[y, x] = ch
    outline(tmp)
    stamp = np.rot90(tmp.c, -rot) if rot else tmp.c
    ys, xs = np.nonzero(stamp != '.')
    for y, x in zip(ys, xs):
        layer.put(int(round(cx - 20 + x)), int(round(cy - 20 + y)), stamp[y, x])


# ---------------------------------------------------------------- body
def render_actor(pose, d, W, H, ox, oy, turn=0):
    """Render one actor. Returns (layer, anchor, held_ball_world_or_None, depth_info).
    (ox, oy) = screen position of the actor's ground origin."""
    P = dict(torso=0, head=0, fa=175, fe=170, ba=185, be=190, fl=178, fk=182, bl=182, bk=178,
             aspread=14, lspread=4, lift=0.0)
    P.update(pose)
    dd = DIRS[(DIRS.index(d) + turn) % 8]
    cam = Cam(dd)
    if 'ground' in P:
        cam.tilt = TILT + 0.12 * abs(math.sin(math.radians(P['torso'])))

    def ank_y(a1, a2):
        return _sag(a1, P['lspread'])[1] * L_THIGH + _sag(a2, P['lspread'] * 0.5)[1] * L_SHIN

    def hand_y(a1, a2):
        return (_sag(P['torso'])[1] * (L_TORSO - 1.5) + _sag(a1, P['aspread'])[1] * L_UARM
                + _sag(a2, P['aspread'] * 0.5)[1] * L_FARM)
    head_low = _sag(P['torso'])[1] * L_TORSO + _sag(P['torso'] + P['head'])[1] * L_NECK - 3.0
    low = min(ank_y(P['fl'], P['fk']), ank_y(P['bl'], P['bk']), hand_y(P['fa'], P['fe']) + 0.2,
              hand_y(P['ba'], P['be']) + 0.2, head_low, -1.0)
    hip_h = P['ground'] if 'ground' in P else -low + 0.8
    pelvis = np.array([0.0, hip_h + P.get('air', 0.0) + P['lift'], P.get('dz', 0.0)])
    tv = _sag(P['torso'])
    neck = pelvis + tv * L_TORSO
    shoulder_c = pelvis + tv * (L_TORSO - 1.4)
    head_c = neck + _sag(P['torso'] + P['head']) * L_NECK
    lat = np.array([1.0, 0, 0])

    def P2(p):
        return cam.proj(p, ox, oy)

    parts = []

    def limb(base, a1, a2, l1, l2, side, spread, is_arm, foot=None):
        lay = Layer(W, H)
        v1 = _sag(a1, spread, side)
        k = base + v1 * l1
        v2 = _sag(a2, spread * 0.5, side)
        e = k + v2 * l2
        (b2, db), (k2, dk), (e2, de) = P2(base), P2(k), P2(e)
        if is_arm:
            seg(lay, b2, k2, ARM_W, 'L', 'l')
            seg(lay, k2, e2, ARM_W, 'L', 'l')
            hs, _ = P2(k + v2 * (l2 - 0.9))
            seg(lay, hs, e2, ARM_W + 0.6, 'N', 'n')
            a0, _ = P2(base + v1 * 0.95); a1_, _ = P2(base + v1 * 1.35)
            s1, _ = P2(base + v1 * 1.0)
            seg(lay, b2, s1, ARM_W + 1.4, 'U', 'u')
            seg(lay, a0, a1_, ARM_W + 1.0, 'A', 'a')
        else:
            if foot is not None:
                fv = _sag(foot)
                t2, _ = P2(e + fv * L_FOOT)
                h2, _ = P2(e - fv * 0.6)
                seg(lay, h2, t2, 4.4, 'F', 'f')
            seg(lay, b2, k2, LIMB_W, 'S', 's')
            mid, _ = P2(k + v2 * (l2 * 0.45))
            seg(lay, k2, mid, LIMB_W, 'Q', 'q')
            seg(lay, mid, e2, LIMB_W, 'O', 'o')
            sh, _ = P2(base + v1 * 1.8)
            seg(lay, b2, sh, LIMB_W + 1.8, 'H', 'h')
            if foot is not None:   # sole row so the boot always shows under the shin
                sole = (e2[0], e2[1] + 1.6)
                seg(lay, (sole[0] - 1.8, sole[1]), (sole[0] + 1.8, sole[1]), 2.0, 'F', 'f')
        outline(lay)
        return (db + dk + de) / 3, lay, e

    hands = {}
    for side, (a, ee) in ((1, ('fa', 'fe')), (-1, ('ba', 'be'))):
        base = shoulder_c + lat * SHOULDER_W * side
        dep, lay, e = limb(base, P[a], P[ee], L_UARM, L_FARM, side, P['aspread'], True)
        parts.append((dep, lay)); hands[side] = e
    for side, (a, k, ft) in ((1, ('fl', 'fk', 'ffoot')), (-1, ('bl', 'bk', 'bfoot'))):
        base = pelvis + lat * HIP_W * side
        foot = P.get(ft, P[k] - 90)
        dep, lay, _ = limb(base, P[a], P[k], L_THIGH, L_SHIN, side, P['lspread'], False, foot)
        parts.append((dep, lay))

    tor = Layer(W, H)
    tw = (12 * cam.r[0] ** 2 + 10 * cam.f[0] ** 2)
    (p0, dp), (n2, dn) = P2(pelvis + tv * 0.5), P2(neck)
    seg(tor, p0, n2, tw, 'J', 'j', uv=True)
    c0, _ = P2(neck - tv * 0.45)
    seg(tor, c0, n2, tw - 2, 'T', 't')                      # collar
    ba_, _ = P2(pelvis - tv * 1.5)
    seg(tor, ba_, p0, tw, 'H', 'h')                          # shorts
    nk0, _ = P2(neck); nk1, _ = P2(neck + _sag(P['torso'] + P['head']) * 1.0)
    seg(tor, nk0, nk1, 4.0, 'S', 's')                        # neck
    outline(tor)
    parts.append(((dp + dn) / 2, tor))

    # head (rotated by 90s when lying / upside down)
    ang = (P['torso'] + P['head']) % 360
    rot = 0
    if 45 < ang < 135:
        rot = 1 if cam.f[0] >= 0 else 3
    elif 135 <= ang <= 225:
        rot = 2
    elif 225 < ang < 315:
        rot = 3 if cam.f[0] >= 0 else 1
    hd_dir = dd
    if P['torso'] <= -60 and 'N' in dd:
        hd_dir, rot = 'S', 2            # flat on the back, head toward camera: face shows upside down
    elif P['torso'] <= -60 and dd == 'S':
        hd_dir, rot = 'S', 0
    hd = Layer(W, H)
    (hx, hy), dh = P2(head_c)
    draw_head(hd, hx, hy, Cam(hd_dir), rot)
    parts.append(((dp + dn) / 2 + 0.05, hd))

    parts.sort(key=lambda t: t[0])
    out = Layer(W, H)
    for _, lay in parts:
        m = lay.c != '.'
        out.c[m] = lay.c[m]
        out.isuv[m] = lay.isuv[m]
        out.uv[m] = lay.uv[m]
    anchor = dict(x=round(hx, 1), y=round(hy, 1), dir=hd_dir, rot=rot)

    held = None
    b = P.get('ball')
    if b == 'hands':
        held = (hands[1] + hands[-1]) / 2
    elif b == 'fhand':
        held = hands[1]
    elif b == 'chest':
        held = shoulder_c - tv * 1.5 + _sag(P['torso'] + 90) * 2.4
    return out, anchor, held, cam


# ---------------------------------------------------------------- ball (13px)
def make_ball():
    """13px ball: white with a central black patch and partial patches round the rim."""
    n = 13
    L = Layer(n, n)
    c = 6.0
    spots = [(0.0, 0.0, 1.9)] + [(5.6 * math.cos(math.radians(90 + 72 * k)), -5.6 * math.sin(math.radians(90 + 72 * k)), 1.5)
                                 for k in range(5)]
    for y in range(n):
        for x in range(n):
            dx, dy = x - c, y - c
            if dx * dx + dy * dy <= 29:
                ch = '1'
                for px, py, pr in spots:
                    if (dx - px) ** 2 + (dy - py) ** 2 <= pr * pr:
                        ch = 'K'
                if ch == '1' and dx + dy > 4.0:
                    ch = '6'
                L.c[y, x] = ch
    outline(L)
    return [L.c.copy(), np.rot90(L.c, 1).copy(), np.rot90(L.c, 2).copy()]


BALL = make_ball()
