import sys, os, shutil, subprocess
sys.path.insert(0, '/home/claude/work')
from base_anims import *
from rig import to_image, recolor
from PIL import Image
BATCH = sys.argv[1] if len(sys.argv) > 1 else 'batch4_base_set'
ONLY = sys.argv[2:] or ['idle', 'run', 'kick', 'slide_tackle', 'fall', 'get_up']
OUT = f'/home/claude/work/build/{BATCH}'
shutil.rmtree(OUT, ignore_errors=True)
TEAM_B = {(15, 99, 179): (189, 60, 48), (167, 54, 169): (54, 109, 0)}
GREEN = (88, 168, 64)
NAMES = {'E': 'EAST', 'SE': 'SOUTHEAST', 'S': 'SOUTH', 'SW': 'SOUTHWEST', 'W': 'WEST',
         'NW': 'NORTHWEST', 'N': 'NORTH', 'NE': 'NORTHEAST'}
report = []
for name in ONLY:
    seq, w, h = ANIMS[name]
    rows = {}
    for d in DIRS:
        fr, log = render_anim(name, d)
        bad = [k for k, (_, iss) in enumerate(log) if iss]
        report.append(f'{name} {d}: {"OK" if not bad else bad}')
        rows[d] = [to_image(l) for l, _ in fr]
    durs = [dur for _, dur in seq]
    n = len(seq)
    for team, mp in (('A', None), ('B', TEAM_B)):
        tdir = f'{OUT}/Team_{team}/{name}'
        os.makedirs(tdir, exist_ok=True)
        sheet = Image.new('RGBA', (w * n, h * 8), (0, 0, 0, 0))
        for r, d in enumerate(DIRS):
            strip = Image.new('RGBA', (w * n, h), (0, 0, 0, 0))
            for k, im in enumerate(rows[d]):
                im = recolor(im, mp) if mp else im
                strip.alpha_composite(im, (k * w, 0))
            strip.save(f'{tdir}/Team_{team}_{name}_{NAMES[d]}_strip{n}.png')
            sheet.alpha_composite(strip, (0, r * h))
        sheet.save(f'{OUT}/Team_{team}/Team_{team}_{name}_SHEET_8dir.png')
    # preview gif: all 8 directions at once (compass layout), team A
    layout = {'NW': (0, 0), 'N': (1, 0), 'NE': (2, 0), 'W': (0, 1), 'E': (2, 1), 'SW': (0, 2), 'S': (1, 2), 'SE': (2, 2)}
    pal = [GREEN] + [v for k, v in PAL.items() if k != 'k'] + [(40, 110, 40)]
    flat = [c for col in pal for c in col]; flat += [0] * (768 - len(flat))
    pimg = Image.new('P', (1, 1)); pimg.putpalette(flat)
    frames = []
    for k in range(n):
        g = Image.new('RGB', ((w + 4) * 3, (h + 4) * 3), (40, 110, 40))
        for d, (cx, cy) in layout.items():
            t = Image.new('RGBA', (w, h), GREEN + (255,)); t.alpha_composite(rows[d][k])
            g.paste(t.convert('RGB'), (cx * (w + 4) + 2, cy * (h + 4) + 2))
        sc = 6 if w == 16 else 4
        frames.append(g.resize((g.width * sc, g.height * sc), Image.NEAREST).quantize(palette=pimg, dither=Image.Dither.NONE))
    frames[0].save(f'{OUT}/{name}_preview_8dir.gif', save_all=True, append_images=frames[1:],
                   duration=durs, loop=0, disposal=1)
lines = [f'{BATCH} - 8-direction set in the ChasersGaming NES Soccer style (light skin tone), matches the reworked base set.', '',
         'Folders: Team_A (blue) / Team_B (red). Each animation has one strip per direction',
         '(<team>_<anim>_<DIRECTION>_stripN.png, frames left to right) plus an 8-direction sheet',
         '(rows top to bottom: EAST, SOUTHEAST, SOUTH, SOUTHWEST, WEST, NORTHWEST, NORTH, NORTHEAST).', '',
         'Frame sizes and timings (ms):']
for name in ONLY:
    seq, w, h = ANIMS[name]
    lines.append(f'  {name}: {len(seq)} frames, {w}x{h}, ' + ','.join(str(d) for _, d in seq))
NOTES = {'batch4_base_set': ['idle/run/kick are 16x24 on the pack ground line.',
                             'slide_tackle/fall/get_up are 32x32 because the body travels and lies down inside the frame.',
                             'fall and get_up share one frame position, so get_up can play straight after fall.'],
         }
lines += [''] + NOTES.get(BATCH, ['Frames larger than 16x24: the player moves inside the frame; the lowest point of the',
                                  'whole animation sits 2px above the frame bottom, centred horizontally.']) + [
          'Heads use the pack\'s own head pixels for each direction.', '',
          'Cleanup check (stray pixels, outline gaps, palette, clipping):'] + ['  ' + r for r in report]
open(f'{OUT}/README.txt', 'w').write('\n'.join(lines) + '\n')
z = f'/home/claude/work/dist/{BATCH}.zip'
if os.path.exists(z): os.remove(z)
subprocess.run(['zip', '-q', '-r', z, '.'], cwd=OUT)
print(os.path.getsize(z), sum(1 for r in report if not r.endswith('OK')), 'problem rows')
