"""Original deterministic tileable look-development maps for HOE rivers; standard library only."""
import math,random,struct,zlib,pathlib
W=H=512
ROOT=pathlib.Path(__file__).resolve().parent
def smooth(t):return t*t*(3-2*t)
def clamp(t,a=0.,b=1.):return max(a,min(b,t))
def lerp(a,b,t):return a+(b-a)*t
def png(name,pixels,channels):
    assert len(pixels)==W*H*channels
    def chunk(tag,data):
        return struct.pack('>I',len(data))+tag+data+struct.pack('>I',zlib.crc32(tag+data)&0xffffffff)
    rows=b''.join(b'\x00'+bytes(pixels[i:i+W*channels]) for i in range(0,len(pixels),W*channels))
    p=ROOT/name
    p.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',W,H,8,2 if channels==3 else 0,0,0,0))+chunk(b'IDAT',zlib.compress(rows,8))+chunk(b'IEND',b''))
    print(p.name,p.stat().st_size)
def byte(x):return round(clamp(x)*255)
def field(nx,ny,seed):
    r=random.Random(seed);g=[r.random() for _ in range(nx*ny)]
    xs=[(i:=int(x*nx/W),(i+1)%nx,smooth(x*nx/W-i)) for x in range(W)]
    ys=[(i:=int(y*ny/H),(i+1)%ny,smooth(y*ny/H-i)) for y in range(H)]
    out=[]
    for y0,y1,fy in ys:
        row0=y0*nx;row1=y1*nx
        out.extend(lerp(lerp(g[row0+x0],g[row0+x1],fx),lerp(g[row1+x0],g[row1+x1],fx),fy) for x0,x1,fx in xs)
    return out
def fbm(periods,seed):
    out=[0.0]*(W*H);total=0.
    for i,(nx,ny,weight) in enumerate(periods):
        v=field(nx,ny,seed+i*7919);total+=weight
        for j,t in enumerate(v):out[j]+=weight*t
    return [t/total for t in out]
def normal_map(height,strength):
    out=bytearray()
    for y in range(H):
        ya=(y-1)%H;yb=(y+1)%H
        for x in range(W):
            xa=(x-1)%W;xb=(x+1)%W
            dx=(height[y*W+xb]-height[y*W+xa])*strength
            dy=(height[yb*W+x]-height[ya*W+x])*strength
            q=math.sqrt(dx*dx+dy*dy+1.)
            out.extend((byte(.5-.5*dx/q),byte(.5-.5*dy/q),byte(.5+.5/q)))
    return out
def fractal_noise(seed):
    return fbm(((4,4,.42),(9,7,.27),(19,23,.16),(43,38,.10),(87,91,.05)),seed)
r=fractal_noise(479)
g=fbm(((5,13,.44),(11,27,.28),(23,51,.18),(53,103,.10)),9441)
b=fbm(((7,9,.40),(17,19,.30),(35,39,.2),(75,81,.1)),2008)
noise=bytearray()
for rr,gg,bb in zip(r,g,b):
    noise.extend((byte(clamp(.5+(rr-.5)*1.6)),byte(clamp(.5+(gg-.5)*1.6)),byte(clamp(.5+(bb-.5)*1.6))))
png('T_RiverLookdev_FlowNoise.png',noise,3)
wave=fbm(((7,17,.42),(15,39,.31),(39,81,.17),(65,127,.10)),3780)
wave2=fbm(((11,7,.42),(26,16,.29),(49,31,.18),(113,61,.11)),227)
height=[.65*a+.35*b for a,b in zip(wave,wave2)]
png('T_RiverLookdev_FlowNormal.png',normal_map(height,7.0),3)

# Irregular pebble mosaic with periodic jittered Voronoi cells, varied stone colors, eroded outlines and micrograin.
N=24;prng=random.Random(47913)
cells=[(.18+.64*prng.random(),.18+.64*prng.random(),prng.random(),prng.random()) for _ in range(N*N)]
macro=fractal_noise(777);micro=fbm(((31,27,.45),(67,59,.3),(103,137,.25)),7990)
albedo=bytearray();roughness=bytearray();stone_height=[]
for iy in range(H):
    yy=iy*N/H;cy=int(yy)
    for ix in range(W):
        xx=ix*N/W;cx=int(xx);nearest=1e9;second=1e9;stone=None
        for dy in (-1,0,1):
            for dx in (-1,0,1):
                gx=cx+dx;gy=cy+dy;s=cells[(gy%N)*N+(gx%N)]
                d=(xx-(gx+s[0]))**2+(yy-(gy+s[1]))**2
                if d<nearest:second=nearest;nearest=d;stone=s
                elif d<second:second=d
        i=iy*W+ix;a=macro[i];b=micro[i]
        # Disturbed boundary rather than a repeating checker/paver. Ground gaps and stones of varied elevation.
        edge=.5*(math.sqrt(second)-math.sqrt(nearest))+.08*(b-.5)
        mask=smooth(clamp((edge-.055)/.13))
        roundness=1.-clamp(math.sqrt(nearest)/1.2)
        stone_tone=stone[2];tint=stone[3]
        soil=(.25+.13*(a-.5)+.07*(b-.5),.22+.12*(a-.5)+.08*(b-.5),.16+.1*(a-.5))
        value=.40+.18*(stone_tone-.5)+.12*(a-.5)+.10*(b-.5)+.06*roundness
        rock=(value+.035*(tint-.5),value-.012,value-.055+.055*(tint-.5))
        albedo.extend(byte(lerp(soil[j],rock[j],mask)) for j in range(3))
        roughness.append(byte(lerp(.9,.64+.15*(stone_tone-.5),mask)))
        stone_height.append(mask*(.38+.25*roundness+.12*stone_tone)+.16*a+.085*b)
png('T_RiverLookdev_Gravel_BaseColor.png',albedo,3)
png('T_RiverLookdev_Gravel_Normal.png',normal_map(stone_height,4.0),3)
png('T_RiverLookdev_Gravel_Roughness.png',roughness,1)
