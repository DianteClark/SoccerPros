"""Tiny 1x pixel-art toolkit for the v1 UI (aliased shapes + closed 1 px outline), palette from assets/ui."""
import math
import numpy as np
from PIL import Image, ImageDraw

def C(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)

# palette (sampled from assets/ui icons, cards, logo)
OUT = C("100c18")
INK2 = C("2a2438")
DGREY = C("464254")
GREY = C("aaa49c")
LGREY = C("d4d0c6")
CREAM = C("f0ecde")
WHITE = C("ffffff")
GREEN, GREEN_D, GREEN_L, GREEN_DD = C("54c86e"), C("3c904f"), C("a0e0af"), C("1e6a36")
RED, RED_D, RED_L, RED_DD = C("e84038"), C("a8241e"), C("ff8a80"), C("6e1414")
YEL, YEL_D, YEL_L = C("fccc3c"), C("d6821a"), C("fff6b4")
ORANGE, ORANGE_D, ORANGE_L = C("f08a24"), C("a8501a"), C("ffc078")
BROWN = C("824012")
BLUE, BLUE_D, BLUE_L, BLUE_DD = C("5aaafa"), C("2c64c0"), C("b4dcff"), C("1c3a78")
CYAN, CYAN_D, CYAN_L = C("78dcff"), C("2a8ab8"), C("d4f6ff")
PURPLE, PURPLE_D, PURPLE_L, PURPLE_DD = C("ba46e6"), C("7a24a8"), C("e6a8ff"), C("4a1470")
PINK, PINK_L, PINK_D = C("e62882"), C("ff50a0"), C("be1464")
BRONZE, BRONZE_D, BRONZE_L, BRONZE_DD = C("ce841a"), C("8a4a14"), C("f2b86a"), C("5a2c0c")
SILVER, SILVER_D, SILVER_L, SILVER_DD = C("aaa49c"), C("6a6676"), C("f6f4ec"), C("3a3646")
GOLD, GOLD_D, GOLD_L, GOLD_DD = C("fccc3c"), C("d6821a"), C("fff6b4"), C("824012")
CLEAR = (0, 0, 0, 0)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new("RGBA", (w, h), CLEAR)

    def layer(self):
        return Layer(self.w, self.h)

    def paste(self, lay, outline=OUT, outline8=False):
        im = lay.im
        if outline is not None:
            im = add_outline(im, outline, outline8)
        self.im.alpha_composite(im)
        return self

    def save(self, path, scale=1):
        im = self.im
        if scale != 1:
            im = im.resize((self.w * scale, self.h * scale), Image.NEAREST)
        im.save(path)
        return im


class Layer:
    def __init__(self, w, h):
        self.im = Image.new("RGBA", (w, h), CLEAR)
        self.d = ImageDraw.Draw(self.im)

    # ---- primitives (no antialiasing)
    def px(self, x, y, c):
        if 0 <= x < self.im.width and 0 <= y < self.im.height:
            self.im.putpixel((int(x), int(y)), c)

    def disc(self, cx, cy, r, c):
        """filled disc, centre may be on a half pixel (cx=11.5 -> even width)"""
        for y in range(self.im.height):
            for x in range(self.im.width):
                if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                    self.im.putpixel((x, y), c)

    def ring(self, cx, cy, r0, r1, c, mask=None):
        for y in range(self.im.height):
            for x in range(self.im.width):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                if r0 <= d <= r1 and (mask is None or mask(x + 0.5 - cx, y + 0.5 - cy)):
                    self.im.putpixel((x, y), c)

    def rect(self, x0, y0, x1, y1, c):
        self.d.rectangle((x0, y0, x1, y1), fill=c)

    def poly(self, pts, c):
        self.d.polygon([tuple(p) for p in pts], fill=c)

    def line(self, pts, c, w=1):
        if w == 1:
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                for x, y in bres(x0, y0, x1, y1):
                    self.px(x, y, c)
        else:  # square brush
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                for x, y in bres(x0, y0, x1, y1):
                    self.rect(x - (w - 1) // 2, y - (w - 1) // 2, x + w // 2, y + w // 2, c)

    def arc(self, cx, cy, r, a0, a1, c, w=2, steps=200):
        pts = []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            pts.append((round(cx + r * math.cos(a) - 0.5), round(cy + r * math.sin(a) - 0.5)))
        self.line(pts, c, w)

    def recolor_where(self, pred, c):
        a = np.array(self.im)
        H, W = a.shape[:2]
        for y in range(H):
            for x in range(W):
                if a[y, x, 3] and pred(x, y):
                    a[y, x] = c
        self.im = Image.fromarray(a)
        self.d = ImageDraw.Draw(self.im)

    def shade(self, light, dark, lx=-1, ly=-1):
        """2-tone bevel: pixels whose up-left neighbour is empty get `light`, down-right get `dark`."""
        a = np.array(self.im)
        op = a[:, :, 3] > 0
        H, W = op.shape
        out = a.copy()
        for y in range(H):
            for x in range(W):
                if not op[y, x]:
                    continue
                def e(xx, yy):
                    return not (0 <= xx < W and 0 <= yy < H and op[yy, xx])
                if dark is not None and (e(x - lx, y) or e(x, y - ly)):
                    out[y, x] = dark
                if light is not None and (e(x + lx, y) or e(x, y + ly)):
                    out[y, x] = light
        self.im = Image.fromarray(out)
        self.d = ImageDraw.Draw(self.im)


def bres(x0, y0, x1, y1):
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        yield x0, y0
        if x0 == x1 and y0 == y1:
            return
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def add_outline(im, col=OUT, eight=False):
    a = np.array(im)
    op = a[:, :, 3] > 0
    p = np.pad(op, 1)
    nb = p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    if eight:
        nb |= p[:-2, :-2] | p[:-2, 2:] | p[2:, :-2] | p[2:, 2:]
    ring = nb & ~op
    a[ring] = col
    return Image.fromarray(a)


def drop_shadow(im, col=OUT, dx=0, dy=1):
    """hard 1 px drop shadow under a sprite (only where empty)"""
    a = np.array(im)
    op = a[:, :, 3] > 0
    sh = np.zeros_like(op)
    H, W = op.shape
    sh[max(0, dy):H, max(0, dx):W] = op[:H - max(0, dy), :W - max(0, dx)]
    m = sh & ~op
    a[m] = col
    return Image.fromarray(a)
