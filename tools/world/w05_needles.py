"""Original procedural alpha mask for a single larch bough. Red is albedo, green is coverage."""
import math,random,struct
from PIL import Image,ImageDraw
from pathlib import Path
src=Path(__file__).resolve().parents[2]/'HOE/Saved/W05Detail'
src.mkdir(exist_ok=True,parents=True)
rng=random.Random(82213)
im=Image.new('RGB',(2048,1024),(189,0,0))
draw=ImageDraw.Draw(im)
def stroke(a,b,width,tone):
    draw.line([a,b],(tone,255,0),width)
def branch(x,y,th,length,w):
    return x+math.cos(th)*length,y+math.sin(th)*length+w
for i in range(99):
    x=20+i*20
    y=510+19*math.sin(5.2*x/2000)
    stroke((x-20,y),(x+31,y),max(6,29-i//4),119)
    for sign in (-1,1):
        a=sign*rng.uniform(.64,1.35)
        r=(41+405*math.sin(math.pi*(.21+.786*i/99))**.81)*rng.uniform(.61,1.03)
        ex,ey=branch(x,y,a,r,0)
        stroke((x,y),(ex,ey),int(5+r/48),rng.randrange(130,192))
        for j in range(22):
            p=r*(j+1)/22
            sx,sy=branch(x,y,a,p,0)
            for s in (-1,1):
                b=a+s*rng.uniform(.41,1.05)
                size=rng.uniform(24,93)*(1-j/37)
                end=branch(sx,sy,b,size,0)
                color=rng.randrange(150,255)
                stroke((sx,sy),end,rng.randint(4,10),color)
                for k in range(4):
                    seed=branch(sx,sy,b,size*k/4,0)
                    stroke(seed,branch(*seed,b+rng.uniform(-1,1),rng.uniform(12,46),0),3,color)
im.resize((1024,512),Image.Resampling.LANCZOS).save(src/'T_W05_Bough.tga')
print('W05_NEEDLES')
