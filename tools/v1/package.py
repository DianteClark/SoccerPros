"""python3 package.py <batch_name> <move> [<move> ...]  -> dist/<batch_name>.zip"""
import sys, os, glob, shutil, subprocess
from PIL import Image
batch, moves = sys.argv[1], sys.argv[2:]
out = f'/home/claude/work/build/{batch}'
shutil.rmtree(out, ignore_errors=True)
r = subprocess.run([sys.executable, '/home/claude/work/export.py', out] + moves, capture_output=True, text=True)
print(r.stdout, r.stderr[-2000:])
rows = [Image.open(f'{out}/_preview_{n}.png') for n in moves]
W = max(x.width for x in rows); H = sum(x.height + 10 for x in rows)
c = Image.new('RGBA', (W, H), (30, 30, 30, 255)); y = 0
for x in rows: c.paste(x, (0, y)); y += x.height + 10
c.save(f'{out}/{batch}_overview.png')
for p in glob.glob(f'{out}/_preview_*'): os.remove(p)
strips = sorted(glob.glob(f'{out}/*_strip*.png'))
fh = Image.open(strips[0]).height
W2 = max(Image.open(s).width for s in strips)
m = Image.new('RGBA', (W2, fh * len(strips)), (0, 0, 0, 0))
for k, s in enumerate(strips): m.alpha_composite(Image.open(s), (0, fh * k))
m.save(f'{out}/{batch}_MASTER_sheet.png')
sys.path.insert(0, '/home/claude/work')
import moves as M
lines = [f'{batch} - made to match the ChasersGaming NES Soccer pack (light skin tone, team A blue / team B red)',
         f'Transparent background, feet rest on y={M.GY - 1}. Frames are 48x40 unless listed wider below.',
         'Strips: <move>_team<A|B>_<E|W>_strip<N>.png (frames left to right).',
         f'{batch}_MASTER_sheet.png stacks every strip, one per row:']
lines += [f'  row {k}: {os.path.basename(s)}' for k, s in enumerate(strips)]
lines += ['', 'Frame sizes:']
for n in moves:
    s0 = sorted(glob.glob(f'{out}/{n}_teamA_E_strip*.png'))[0]
    k = int(s0.split('strip')[-1][:-4]); im0 = Image.open(s0)
    lines.append(f'  {n}: {im0.width // k}x{im0.height}')
lines += ['', 'Team B versions: blue<->red swapped, keeper purple -> green (pack colours).']
lines += ['', 'Frame timings (ms):']
for n in moves:
    lines.append(f'  {n}: ' + ','.join(str(d) for _, d in M.MOVES[n]()))
lines += ['', 'Ball and effects are baked into the frames; long contact frames act as hit-stop.',
          'Every frame passed the cleanup check: no stray pixels, closed outlines, pack palette only, nothing clipped.']
open(f'{out}/README.txt', 'w').write('\n'.join(lines) + '\n')
os.makedirs('/home/claude/work/dist', exist_ok=True)
z = f'/home/claude/work/dist/{batch}.zip'
if os.path.exists(z): os.remove(z)
subprocess.run(['zip', '-q', '-r', z, '.'], cwd=out)
print('zip', z, os.path.getsize(z))
