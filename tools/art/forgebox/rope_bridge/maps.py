# Periodic mineral textures, computed in linear space using Blender's numpy.
from pathlib import Path
import numpy as np, struct,zlib
path=Path(__file__).parent/'02_Final'/'Maps'
path.mkdir(parents=True,exist_ok=True)
def png(name,img):
 def chunk(tag,buf):
  return struct.pack('>I',len(buf))+tag+buf+struct.pack('>I',zlib.crc32(tag+buf))
 data=np.uint8(np.rint(np.clip(img,0,1)*255))
 scan=b''.join(b'\0'+row.tobytes() for row in data)
 (path/(name+'.png')).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',n,n,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(scan,5))+chunk(b'IEND',b''))
def noise(f):
 x=np.arange(n)*f/n;i=x.astype('int32');u=x-i;u=u*u*(3-2*u)
 g=rg.standard_normal((f,f)).astype('float32')
 a=(g[:,i]*(1-u)+g[:,(i+1)%f]*u)
 return (a[i]*(1-u[:,None])+a[(i+1)%f]*u[:,None]).astype('float32')
n=768
y,x=np.indices((n,n),dtype='float32')/n
rg=np.random.default_rng(42)
g=noise(4);h=noise(17);r=noise(110);t=noise(420);p=rg.standard_normal(x.shape)
for key,base in [('Wood',[.578,.476,.365]),('Oak',[.455,.361,.271]),('End',[.493,.395,.298]),('Stone',[.44,.425,.384]),('Hemp',[.56,.438,.28]),('Iron',[.265,.221,.19])]:
 if key in ['Wood','Oak','End']:
  v=y+.006*g+.0017*h+.00048*r
  if key=='End':v=np.sqrt((.5+.49*np.cos(6.283*x))**2+(.53+.45*np.sin(6.283*y))**2)
  else:
   for u,w in [(.29,.44),(.76,.71)]:
    d=((x-u)*1.9)**2+(y-w)**2
    v+=.48*(y-w)*np.exp(-d*170)
  a=np.sin(6.28318*v*104)
  lines=rg.normal(size=n)[(v*n).astype(int)%n]
  val=.07*g+.08*h+.075*t+.046*p+.095*lines+.057*a-.32*(a>.89)*(h>-.2)
  height=.28*val+.045*r
 else:
  val=.095*g+.113*h+.094*r+.09*t+.041*p
  height=val*(.15 if key=='Iron' else .68)
 if key=='Hemp':
  phase=6.283185*(3*x+12*y+.013*r+.003*p)
  strand=np.maximum(.001,.5+.5*np.cos(phase))**.35
  thread=np.sin(6.283185*(36*x+107*y+.13*np.sin(phase)+.055*t))
  val+=.62*(strand-.68)+.098*thread
  height=.82*strand+.098*thread+.08*val
 rgb=(1+val[:,:,None])*base
 if key=='Moss':rgb+=np.clip(.46+.32*h+.3*r+.16*t,0,1)[:,:,None]*[-.124,-.054,-.168]
 rough=.78-.16*val if key!='Iron' else .513+.082*h+.043*r
 dy,dx=[np.roll(height,-1,i)-np.roll(height,1,i) for i in [0,1]]
 normal=np.stack([-dx,-dy,np.ones_like(dx)],2);normal/=np.linalg.norm(normal,axis=2)[:,:,None]
 png(key+'_BaseColor',rgb);png(key+'_NormalDX',normal*.5+.5)
 png(key+'_ORM',np.stack([np.clip(.97+.17*val,.5,1),rough,np.clip(.73-.12*h,0,1) if key=='Iron' else x*0],2))


