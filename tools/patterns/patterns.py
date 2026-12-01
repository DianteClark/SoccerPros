"""Jersey pattern library. Each pattern is a boolean function of the jersey UV
(u across torso 0..1, viewer-left -> right; v waist -> collar 0..1; back = whether the pixel is on the
back of the shirt, from UV B == 160). True = paint the pixel with the TRIM colour (same tone).
Writes assets/patterns/patterns.json (JS expressions) + preview.png. The Python versions are used by the
sprite previews (tools/v2/export2.py imports this module).
"""
import os, json, math

# name: (js expression, python lambda, description)
P = {}


def pat(name, js, fn, desc):
    P[name] = (js, fn, desc)


pat('plain', 'false', lambda u, v, b: False, 'single colour')
pat('stripes', 'Math.floor(u*6)%2===1', lambda u, v, b: int(u * 6) % 2 == 1, '3 vertical trim stripes')
pat('hoops', 'Math.floor(v*5)%2===1', lambda u, v, b: int(v * 5) % 2 == 1, 'horizontal hoops')
pat('halves', 'u>0.5', lambda u, v, b: u > 0.5, 'left/right halves')
pat('sash', 'Math.abs(u-v)<0.17', lambda u, v, b: abs(u - v) < 0.17, 'diagonal sash')
pat('pinstripes', 'Math.floor(u*10)%3===0', lambda u, v, b: int(u * 10) % 3 == 0, 'thin vertical pinstripes')
pat('center_stripe', 'Math.abs(u-0.5)<0.12', lambda u, v, b: abs(u - 0.5) < 0.12, 'one central vertical stripe')
pat('chevron', 'Math.abs(v-0.62+Math.abs(u-0.5)*0.6)<0.09', lambda u, v, b: abs(v - 0.62 + abs(u - 0.5) * 0.6) < 0.09, 'V chevron across the chest')
pat('quarters', '(u>0.5)!==(v>0.5)', lambda u, v, b: (u > 0.5) != (v > 0.5), 'quartered')
pat('shoulders', 'v>0.78', lambda u, v, b: v > 0.78, 'contrast shoulders/yoke')
# ---- v3 additions
pat('wide_stripes', 'Math.floor(u*4)%2===1', lambda u, v, b: int(u * 4) % 2 == 1, '2 broad vertical stripes')
pat('thin_hoops', 'Math.floor(v*9)%2===1', lambda u, v, b: int(v * 9) % 2 == 1, 'many thin hoops')
pat('chest_band', 'v>0.5&&v<0.68', lambda u, v, b: 0.5 < v < 0.68, 'single horizontal band across the chest')
pat('tri_band', 'v>0.36&&v<0.64', lambda u, v, b: 0.36 < v < 0.64, 'wide middle band (tricolour)')
pat('twin_stripes', 'Math.abs(u-0.38)<0.06||Math.abs(u-0.62)<0.06', lambda u, v, b: abs(u - 0.38) < 0.06 or abs(u - 0.62) < 0.06, 'two thin central stripes')
pat('side_panels', 'u<0.18||u>0.82', lambda u, v, b: u < 0.18 or u > 0.82, 'contrast side panels')
pat('yoke_v', 'v>0.86-Math.abs(u-0.5)*0.7', lambda u, v, b: v > 0.86 - abs(u - 0.5) * 0.7, 'V-shaped yoke')
pat('arrow', 'Math.abs(v-0.38-Math.abs(u-0.5)*0.6)<0.09', lambda u, v, b: abs(v - 0.38 - abs(u - 0.5) * 0.6) < 0.09, 'inverted chevron (arrow up)')
pat('diagonal_stripes', 'Math.floor((u+v)*5)%2===1', lambda u, v, b: int((u + v) * 5) % 2 == 1, 'diagonal stripes')
pat('checkers', '(Math.floor(u*4)+Math.floor(v*5))%2===1', lambda u, v, b: (int(u * 4) + int(v * 5)) % 2 == 1, 'checkerboard')
pat('harlequin', '(Math.floor((u+v)*3)+Math.floor((u-v+1)*3))%2===1', lambda u, v, b: (int((u + v) * 3) + int((u - v + 1) * 3)) % 2 == 1, 'harlequin diamonds')
pat('cross', 'Math.abs(u-0.42)<0.09||Math.abs(v-0.6)<0.08', lambda u, v, b: abs(u - 0.42) < 0.09 or abs(v - 0.6) < 0.08, 'Nordic cross')
pat('sash_reverse', 'Math.abs(u-(1-v))<0.17', lambda u, v, b: abs(u - (1 - v)) < 0.17, 'diagonal sash, other way')
pat('fade', '((Math.floor(u*40)+Math.floor(v*40))%2===0&&v<0.42)||v<0.24', lambda u, v, b: (v < 0.24) or (v < 0.42 and (int(u * 40) + int(v * 40)) % 2 == 0), 'trim fades up from the waist (dithered)')
pat('pinstripe_hoops', 'Math.floor(v*14)%3===0', lambda u, v, b: int(v * 14) % 3 == 0, 'thin pin hoops')
pat('half_hoops', 'v<0.5&&Math.floor(v*8)%2===1', lambda u, v, b: v < 0.5 and int(v * 8) % 2 == 1, 'hoops on the lower half only')
pat('left_stripe', 'Math.abs(u-0.3)<0.08', lambda u, v, b: abs(u - 0.3) < 0.08, 'one off-centre stripe')
pat('collar_band', 'v>0.9', lambda u, v, b: v > 0.9, 'thick collar band')
pat('waist_band', 'v<0.14', lambda u, v, b: v < 0.14, 'contrast waist')
pat('diamond', 'Math.abs(u-0.5)*1.2+Math.abs(v-0.55)<0.3', lambda u, v, b: abs(u - 0.5) * 1.2 + abs(v - 0.55) < 0.3, 'one big chest diamond')
pat('back_panel', 'back&&Math.abs(u-0.5)<0.3&&v>0.3', lambda u, v, b: b and abs(u - 0.5) < 0.3 and v > 0.3, 'contrast number panel on the back')

PATTERNS = list(P)


def is_trim(name, u, v, back=False):
    return P.get(name, P['plain'])[1](u, v, back)


def main():
    from PIL import Image
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
    out = os.path.join(root, 'assets', 'patterns')
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, 'patterns.json'), 'w') as f:
        json.dump(dict(note='u across torso 0..1 (viewer-left->right), v waist->collar 0..1, back = UV B==160. '
                            'expr true -> paint with the trim colour in the same tone (hi/mid/shade/deep). '
                            'JS: new Function("u","v","back","return "+expr)',
                       patterns=[dict(name=k, expr=v[0], desc=v[2]) for k, v in P.items()]), f, indent=1)
    # preview swatches 24x30 each
    J, T = (200, 30, 40), (250, 250, 250)
    cols = 8
    rows = (len(P) + cols - 1) // cols
    img = Image.new('RGB', (cols * 28, rows * 34), (40, 44, 56))
    px = img.load()
    for i, (k, (js, fn, d)) in enumerate(P.items()):
        ox, oy = (i % cols) * 28 + 2, (i // cols) * 34 + 2
        for y in range(30):
            for x in range(24):
                u, v = (x + 0.5) / 24, 1 - (y + 0.5) / 30
                px[ox + x, oy + y] = T if fn(u, v, False) else J
    img.resize((img.width * 3, img.height * 3), Image.NEAREST).save(os.path.join(out, 'preview.png'))
    print(len(P), 'patterns')


if __name__ == '__main__':
    main()
