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
rg=np.random.default_rng(108)
g=noise(6);h=noise(23);r=noise(96);t=noise(380);p=rg.standard_normal(x.shape)
for key,base,metal,gloss in [('Steel',[.338,.325,.322],.8,.51),('Iron',[.412,.396,.367],.87,.42),('Oxide',[.365,.197,.106],.18,.79),('Copper',[.73,.408,.268],.84,.362),('Brass',[.686,.535,.329],.79,.415),('Tread',[.406,.394,.387],.72,.54),('Stone',[.475,.45,.405],0,.843)]:
 val=.075*g+.089*h+.091*r+.075*t+.049*p
 rust=np.clip((g*.54+h*.41+r*.3+t*.19-1.11)*2,0,1) if key in ['Steel','Tread'] else 0*x
 rgb=(1+val[:,:,None])*base
 rgb=rgb*(1-rust[:,:,None]*.78)+rust[:,:,None]*[.246,.129,.072]
 height=val*(.43 if key=='Stone' else .088)+rust*.088
 if key=='Tread':
  X=x*16;Y=y*16
  u=X%1-.5;v=Y%1-.5;sign=1-2*((X//1+Y//1)%2)
  rib=np.clip((1-((u+sign*v)/.564)**2-((u-sign*v)/.118)**2)*1.58,0,1)
  height+=rib*.745;rgb+=rib[:,:,None]*.099
 rough=gloss-.07*h-.046*r+.21*rust
 dy,dx=[np.roll(height,-1,i)-np.roll(height,1,i) for i in [0,1]]
 normal=np.stack([-dx,-dy,np.ones_like(dx)],2);normal/=np.linalg.norm(normal,axis=2)[:,:,None]
 png(key+'_BaseColor',rgb);png(key+'_NormalDX',normal*.5+.5)
 png(key+'_ORM',np.stack([np.clip(.975+.12*val,.5,1),rough,metal*(1-rust)],2))
