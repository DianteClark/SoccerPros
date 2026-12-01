import sys, os, shutil, subprocess
sys.path.insert(0, '/home/claude/work')
import numpy as np
from allmoves import build, MOVES3
from rig3d import DIRS
from rig import to_image, recolor, PAL
from clean import lint_frame
from PIL import Image
BATCH = sys.argv[1]; MOVES_ = sys.argv[2:]
FW, FH = 64, 56
OUT = f'/home/claude/work/build/{BATCH}'
shutil.rmtree(OUT, ignore_errors=True)
TEAM_B = {(15, 99, 179): (189, 60, 48), (189, 60, 48): (15, 99, 179), (167, 54, 169): (54, 109, 0)}
GREEN = (88, 168, 64)
NAMES = {'E': 'EAST', 'SE': 'SOUTHEAST', 'S': 'SOUTH', 'SW': 'SOUTHWEST', 'W': 'WEST',
         'NW': 'NORTHWEST', 'N': 'NORTH', 'NE': 'NORTHEAST'}
report = []
sizes = {}
pal = [GREEN] + [v for k, v in PAL.items() if k != 'k'] + [(40, 110, 40), (54, 109, 0)]
flat = [c for col in pal for c in col]; flat += [0] * (768 - len(flat))
pimg = Image.new('P', (1, 1)); pimg.putpalette(flat)
for name in MOVES_:
    res = build(name)
    rows = {}
    for d in DIRS:
        issues = []
        for k, (l, _) in enumerate(res[d]):
            iss = lint_frame(l, PAL.keys())
            body = np.isin(l.c, list('KBSrP'))
            # players may run out of frame at the end of a move; flag only clipped heads/feet mid-move
            if body[0, :].any() or body[-1, :].any():
                iss.append('clipped top/bottom')
            if iss: issues.append((k, iss))
        report.append(f'{name} {d}: {"OK" if not issues else issues}')
        rows[d] = [to_image(l) for l, _ in res[d]]
    FW, FH = rows['E'][0].size
    sizes[name] = (FW, FH)
    durs = [dur for _, dur in res['E']]
    n = len(durs)
    for team, mp in (('A', None), ('B', TEAM_B)):
        tdir = f'{OUT}/Team_{team}/{name}'
        os.makedirs(tdir, exist_ok=True)
        sheet = Image.new('RGBA', (FW * n, FH * 8), (0, 0, 0, 0))
        for r, d in enumerate(DIRS):
            strip = Image.new('RGBA', (FW * n, FH), (0, 0, 0, 0))
            for k, im in enumerate(rows[d]):
                strip.alpha_composite(recolor(im, mp) if mp else im, (k * FW, 0))
            strip.save(f'{tdir}/Team_{team}_{name}_{NAMES[d]}_strip{n}.png')
            sheet.alpha_composite(strip, (0, r * FH))
        sheet.save(f'{OUT}/Team_{team}/Team_{team}_{name}_SHEET_8dir.png')
    layout = {'NW': (0, 0), 'N': (1, 0), 'NE': (2, 0), 'W': (0, 1), 'E': (2, 1), 'SW': (0, 2), 'S': (1, 2), 'SE': (2, 2)}
    frames = []
    for k in range(n):
        g = Image.new('RGB', ((FW + 4) * 3, (FH + 4) * 3), (40, 110, 40))
        for d, (cx, cy) in layout.items():
            t = Image.new('RGBA', (FW, FH), GREEN + (255,)); t.alpha_composite(rows[d][k])
            g.paste(t.convert('RGB'), (cx * (FW + 4) + 2, cy * (FH + 4) + 2))
        frames.append(g.resize((g.width * 3, g.height * 3), Image.NEAREST).quantize(palette=pimg, dither=Image.Dither.NONE))
    frames[0].save(f'{OUT}/{name}_preview_8dir.gif', save_all=True, append_images=frames[1:], duration=durs, loop=0, disposal=1)
    print(name, 'done', sum(1 for r in report if r.startswith(name + ' ') and not r.endswith('OK')), 'dirs with notes')
lines = [f'{BATCH} - 8-direction moves, matching the reworked base set.', '',
         'Folders: Team_A (blue; keeper purple) / Team_B (red; keeper green). Opponents swap colours too.',
         'Per move: one strip per direction (<team>_<move>_<DIRECTION>_stripN.png) and an 8-direction sheet',
         '(rows: EAST, SOUTHEAST, SOUTH, SOUTHWEST, WEST, NORTHWEST, NORTH, NORTHEAST).',
         'Frame sizes: ' + ', '.join(f'{n} {w}x{h}' for n, (w, h) in sizes.items()) + '.',
         'The crop is fixed per direction, so movement inside the move is preserved;',
         'the ball and effects are baked in and may leave the frame at the end of a shot.',
         'Uses the pack\'s 8x8 ball.', '', 'Frame timings (ms):']
for name in MOVES_:
    res = build(name)
    lines.append(f'  {name}: ' + ','.join(str(d) for _, d in res['E']))
lines += ['', 'Cleanup check per direction:'] + ['  ' + r for r in report]
open(f'{OUT}/README.txt', 'w').write('\n'.join(lines) + '\n')
z = f'/home/claude/work/dist/{BATCH}.zip'
if os.path.exists(z): os.remove(z)
subprocess.run(['zip', '-q', '-r', z, '.'], cwd=OUT)
print('zip', os.path.getsize(z))
print('\n'.join(r for r in report if not r.endswith('OK')))
