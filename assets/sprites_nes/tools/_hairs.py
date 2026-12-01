import sys
from PIL import Image
import subprocess
ims=[]
for h in ["short","long","afro","spiky","mohawk","bald"]:
    subprocess.run([sys.executable,"_test.py","idle","0",h,sys.argv[1] if len(sys.argv)>1 else "0"],check=True,capture_output=True)
    ims.append(Image.open("/tmp/nes_test.png").copy())
W=ims[0].width;H=ims[0].height
out=Image.new("RGBA",(W,H*6))
for i,im in enumerate(ims): out.paste(im,(0,i*H))
out=out.resize((out.width*3//4,out.height*3//4),Image.NEAREST)
out.save("/tmp/hairs.png")
