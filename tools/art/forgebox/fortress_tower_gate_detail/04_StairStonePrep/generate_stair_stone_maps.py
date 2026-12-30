"""Deterministic large-cut stair stone maps. Source only; run later on E: after editor handoff.
Requires numpy; no external assets, no temp files, no writes beyond explicit new output directory.
"""
from pathlib import Path
import struct, zlib, hashlib, json
import numpy as np
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'Maps_Candidate'
assert not OUT.exists(), 'Refuse to replace an existing map set'
OUT.mkdir()
N=2048; rng=np.random.default_rng(20261229)
y,x=np.indices((N,N),dtype='float32')/N

def noise(f):
    z=np.arange(N)*f/N;i=z.astype('int32');u=z-i;u=u*u*(3-2*u)
    a=rng.standard_normal((f,f)).astype('float32');a=a[:,i]*(1-u)+a[:,(i+1)%f]*u
    return (a[i]*(1-u[:,None])+a[(i+1)%f]*u[:,None]).astype('float32')

def png(path,a):
    def chunk(t,v):return struct.pack('>I',len(v))+t+v+struct.pack('>I',zlib.crc32(t+v))
    a=np.uint8(np.rint(np.clip(a,0,1)*255));raw=b''.join(b'\0'+row.tobytes() for row in a)
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',N,N,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw,5))+chunk(b'IEND',b''))

# Tile 6.10 x 6.48 m. Four courses, five or six staggered substantial blocks per course.
# Block sizes mean a tread reads as one/hewn slab, not many miniature bricks. Subtle worn corners.
g=noise(5);h=noise(27);a=noise(64);r=noise(134);t=noise(370)
p=rng.standard_normal(x.shape,dtype='float32');w=np.clip(.54*h+.34*a+.37*r+.38*t+.23*p-.55,0,1)
Y=(y+.0009*h+.0006*r+.0004*t+.00015*p)%1;X=x+.00065*h+.0005*r+.0003*t+.00013*p
rows=np.linspace(0,1,5);rows[1:-1]+=rng.uniform(-.013,.013,3)
seam=np.zeros_like(x);chisel=seam.copy();var=seam.copy();shade=seam.copy()
for i in range(4):
    sel=(Y>=rows[i])&(Y<rows[i+1]);count=5+(i%2)
    cuts=np.sort(((np.arange(count)+rng.uniform(-.17,.17,count)+.47*(i%2))/count)%1)
    U=X[sel]%1;j=np.searchsorted(cuts,U)
    dx=np.minimum((U-cuts[j-1])%1,(cuts[j%count]-U)%1)*6.1
    dy=np.minimum(Y[sel]-rows[i],rows[i+1]-Y[sel])*6.48
    d=np.minimum(dx,dy)-w[sel]*.009
    seam[sel]=np.clip(1-d/.012,0,1);chisel[sel]=np.clip(1-d/.041,0,1)
    var[sel]=rng.uniform(-.055,.055,count)[j-1];shade[sel]=rng.uniform(-.012,.012,count)[j-1]
pit=np.clip(.56*t+.5*p+.44*r-1.11,0,1);mica=np.clip(.6*r+.54*t+.57*p-1,0,1)
# Cooler neutral cut stone than warm brown wall ashlar, restrained so it belongs to same structure.
value=.035*g+.052*h+.042*a+.044*r+.043*t+.027*p+.14*mica-.105*pit+var-.17*seam-.10*chisel
rgb=(1+value[:,:,None])*np.array([.50,.49,.465],dtype='f');rgb[:,:,0]+=shade;rgb[:,:,2]-=shade*.43
height=.18*h+.095*a+.075*r+.047*t+.02*p-.11*pit-.48*seam-.31*chisel
# DX normal convention consistent with project weathered maps. No metal signal for masonry.
dy,dx=[np.roll(height,-1,i)-np.roll(height,1,i) for i in [0,1]]
normal=np.stack([-dx,-dy,np.ones_like(dx)],2);normal/=np.linalg.norm(normal,axis=2)[:,:,None]
rough=np.clip(.68-.045*h-.055*r+.065*seam,.40,.88)
orm=np.stack([np.clip(.975+.10*value-.23*seam-.08*chisel,.45,1),rough,0*x],2)
for name,arr in [('BaseColor',rgb),('NormalDX',normal*.5+.5),('ORM',orm)]:png(OUT/('StairStone_'+name+'.png'),arr)
report={'status':'candidate_maps_only','dimensions':[N,N],'tile_m':[6.1,6.48],'basecolor_srgb':True,'normal_dx_linear':True,'orm':'linear AO/Roughness/Metallic','metallic':0,'physical_block_rows':4,'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('*.png'))}}
(OUT/'manifest.json').write_text(json.dumps(report,indent=2));print(report)
