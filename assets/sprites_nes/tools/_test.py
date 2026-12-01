import sys, time
import numpy as np
from PIL import Image
import nes_rig as R
import nes_anims as A

DEMO = {"outline": (20, 16, 36), "skin": (240, 176, 120), "skin_s": (196, 120, 76), "hair": (90, 56, 30), "hair_s": (52, 30, 18),
        "jersey": (40, 110, 220), "jersey_s": (26, 66, 150), "jersey2": (250, 250, 250), "jersey2_s": (180, 190, 210),
        "sleeve": (40, 110, 220), "sleeve_s": (26, 66, 150), "forearm": (240, 176, 120), "forearm_s": (196, 120, 76),
        "shorts": (250, 250, 250), "shorts_s": (180, 190, 210), "socks": (40, 110, 220), "socks_s": (26, 66, 150),
        "boots": (40, 40, 48), "boots_s": (20, 20, 28), "headband": (230, 40, 40), "headband_s": (150, 20, 30)}


def to_img(slot):
    H, W = slot.shape
    im = np.zeros((H, W, 4), np.uint8)
    for i, n in enumerate(R.SLOT_NAMES):
        im[slot == i] = DEMO[n] + (255,)
    return Image.fromarray(im)


anim = sys.argv[1] if len(sys.argv) > 1 else "idle"
frames = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else [0]
hair = sys.argv[3] if len(sys.argv) > 3 else "short"
band = len(sys.argv) > 4 and sys.argv[4] == "1"
W, H, gx, gy = 48, 52, 24, 40
poses = A.ANIMS[anim][0]()
rows = []
t = time.time()
for f in frames:
    row = Image.new("RGBA", (W * 8, H), (60, 140, 60, 255))
    for i, d in enumerate(R.DIRS):
        p = poses[f]
        parts, info = R.build(p, R.DIR_ANGLE[d], hair=hair, band=band, ghosts=p.get("_ghosts", ()))
        res = R.render(parts, info, W, H, gx, gy)
        s = R.cleanup(R.outline(res, info, gx, gy))
        im = to_img(s)
        row.alpha_composite(im, (i * W, 0))
    rows.append(row)
print("time", time.time() - t)
out = Image.new("RGBA", (W * 8, H * len(rows)))
for i, r in enumerate(rows):
    out.paste(r, (0, i * H))
out.resize((out.width * 4, out.height * 4), Image.NEAREST).save("/tmp/nes_test.png")
