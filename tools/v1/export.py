import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from moves import *
from PIL import Image

GREEN = (88, 168, 64, 255)
OUT = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/work/out'
only = sys.argv[2:] if len(sys.argv) > 2 else None
os.makedirs(OUT, exist_ok=True)

# team B colours sampled from the pack's red team sheet
TEAM_B = {(15, 99, 179): (189, 60, 48), (189, 60, 48): (15, 99, 179), (167, 54, 169): (54, 109, 0)}  # swap, so opponents flip too

for name, fn in MOVES.items():
    if only and name not in only:
        continue
    LOG.clear()
    frames = fn()
    fx = [l for l in LOG if l[0] == 'fix']
    tot = {}
    for _, f, edge in fx:
        for k, v in f.items(): tot[k] = tot.get(k, 0) + v
    edges = sum(1 for _, _, e in fx if e)
    lint = [l[1] for l in LOG if l[0] == 'lint' and l[1]]
    print(f'  [{name}] auto-fixed {tot}; edge-clipped frames: {edges}; remaining issues: {lint or "none"}')
    imgs = [to_image(l) for l, _ in frames]
    W, H = imgs[0].size
    durs = [d for _, d in frames]
    for team, mp in (('A', None), ('B', TEAM_B)):
        tim = [recolor(i, mp) if mp else i for i in imgs]
        for facing in ('E', 'W'):
            fim = tim if facing == 'E' else [i.transpose(Image.FLIP_LEFT_RIGHT) for i in tim]
            strip = Image.new('RGBA', (W * len(fim), H), (0, 0, 0, 0))
            for k, im in enumerate(fim):
                strip.alpha_composite(im, (k * W, 0))
            strip.save(f'{OUT}/{name}_team{team}_{facing}_strip{len(fim)}.png')
    # preview contact sheet (team A, east) at 6x with frame numbers spacing
    sheet = Image.new('RGBA', ((W + 2) * len(imgs), H), (40, 110, 40, 255))
    for k, im in enumerate(imgs):
        bg = Image.new('RGBA', (W, H), GREEN)
        bg.alpha_composite(im)
        sheet.alpha_composite(bg, (k * (W + 2), 0))
    sheet.resize((sheet.width * 5, sheet.height * 5), Image.NEAREST).save(f'{OUT}/_preview_{name}.png')
    # gif preview
    g = []
    for im in imgs:
        bg = Image.new('RGBA', (W, H), GREEN)
        bg.alpha_composite(im)
        g.append(bg.resize((W * 6, H * 6), Image.NEAREST).convert('RGB'))
    # one fixed global palette for every frame (per-frame palettes break some viewers)
    cols = [GREEN[:3]] + [v for k, v in PAL.items() if k != 'k'] + [(54, 109, 0)]
    flat = [c for col in cols for c in col]
    flat += [0] * (768 - len(flat))
    pimg = Image.new('P', (1, 1)); pimg.putpalette(flat)
    g = [im.quantize(palette=pimg, dither=Image.Dither.NONE) for im in g]
    g[0].save(f'{OUT}/{name}_preview.gif', save_all=True, append_images=g[1:], duration=durs,
              loop=0, disposal=1, optimize=False)
    print(name, len(imgs), 'frames')
