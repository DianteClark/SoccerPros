import sys
from PIL import Image
# args: cols(dir indices) nframes scale
im=Image.open('/tmp/nes_test.png'); W=im.width//8; nf=int(sys.argv[2]); H=im.height//nf
cols=[int(c) for c in sys.argv[1].split(",")]
out=Image.new('RGBA',(W*nf*3//4,H*len(cols)),(255,255,255,255))
for r,c in enumerate(cols):
  for f in range(nf):
    out.paste(im.crop((c*W+W//8,f*H,(c+1)*W-W//8,(f+1)*H)), (f*W*3//4,r*H))
s=float(sys.argv[3]) if len(sys.argv)>3 else 1
out.resize((int(out.width*s),int(out.height*s)),Image.NEAREST).save('/tmp/crop.png'); print(out.size)
