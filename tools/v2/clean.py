"""Cleanup pass for player layers + lint report for whole frames."""
import numpy as np

BODY = set('KBSrP')
FILL = set('BSrP')


def neigh8(c, y, x):
    h, w = c.shape
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                yy, xx = y + dy, x + dx
                if 0 <= yy < h and 0 <= xx < w:
                    yield c[yy, xx]


def neigh4(c, y, x):
    h, w = c.shape
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        yy, xx = y + dy, x + dx
        if 0 <= yy < h and 0 <= xx < w:
            yield yy, xx, c[yy, xx]
        else:
            yield yy, xx, None


def clean_player(layer):
    """Fix the usual rig artefacts in place. Returns dict of fix counts."""
    c = layer.c
    h, w = c.shape
    fixes = dict(strays=0, gaps=0, specks=0, spurs=0)
    for _ in range(2):
        # 1) stray pixels: body pixel with no 8-neighbour
        for y in range(h):
            for x in range(w):
                if c[y, x] != '.' and all(n == '.' for n in neigh8(c, y, x)):
                    c[y, x] = '.'; fixes['strays'] += 1
        # 2) outline gaps: fill colour touching transparency
        for y in range(h):
            for x in range(w):
                if c[y, x] in FILL:
                    for yy, xx, n in neigh4(c, y, x):
                        if n == '.':
                            c[yy, xx] = 'K'; fixes['gaps'] += 1
        # 3) 1-px fill specks fully boxed in by black (outline crumbs)
        for y in range(h):
            for x in range(w):
                if c[y, x] in FILL:
                    if all(n == 'K' for _, _, n in neigh4(c, y, x)):
                        c[y, x] = 'K'; fixes['specks'] += 1
        # 4) outline spurs: black pixel touching only one other pixel (4-conn)
        #    and with no fill neighbour -> a dangling nub
        for y in range(h):
            for x in range(w):
                if c[y, x] == 'K':
                    ns = [n for _, _, n in neigh4(c, y, x)]
                    solid = [n for n in ns if n not in ('.', None)]
                    if len(solid) == 1 and solid[0] == 'K' and \
                            sum(1 for n in neigh8(c, y, x) if n != '.') <= 1:
                        c[y, x] = '.'; fixes['spurs'] += 1
    return fixes


def lint_frame(layer, pal_keys):
    """Report problems that remain in a finished frame."""
    c = layer.c
    h, w = c.shape
    issues = []
    off = {ch for ch in np.unique(c) if ch != '.' and ch not in pal_keys}
    if off:
        issues.append(f'off-palette {off}')
    gaps = 0
    for y in range(h):
        for x in range(w):
            if c[y, x] in FILL:
                for _, _, n in neigh4(c, y, x):
                    if n == '.':
                        gaps += 1
    if gaps:
        issues.append(f'{gaps} outline gaps')
    strays = 0
    for y in range(h):
        for x in range(w):
            if c[y, x] in BODY and all(n == '.' for n in neigh8(c, y, x)):
                strays += 1
    if strays:
        issues.append(f'{strays} stray pixels')
    return issues


def lint_player_edges(layer):
    c = layer.c
    body = np.isin(c, list(BODY))
    if body[0, :].any() or body[-1, :].any() or body[:, 0].any() or body[:, -1].any():
        return ['player touches frame edge']
    return []
