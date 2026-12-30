# Periodic mineral textures, computed in linear space using Blender's numpy.
from pathlib import Path
import numpy as np, struct,zlib
path=Path(__file__).parent/'Maps'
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
n=1024
y,x=np.indices((n,n),dtype='float32')/n
rg=np.random.default_rng(907)
g=noise(5);h=noise(19);r=noise(96);t=noise(436);p=rg.standard_normal(x.shape)
scratch=np.zeros_like(x)
for i in range(260):
 a=rg.uniform(-np.pi,np.pi);u,v=rg.uniform(0,1,2);l=rg.uniform(.003,.051)
 ix=np.arange(-56,57);U,V=np.meshgrid(ix/n,ix/n)
 field=np.clip(1-((U*np.cos(a)+V*np.sin(a))/l)**2-((V*np.cos(a)-U*np.sin(a))/.0012)**2,0,1)
 scratch[np.ix_((int(v*n)+ix)%n,(int(u*n)+ix)%n)]+=field
for key,base,metal,rough in [('Forge',[.366,.353,.34],.9,.465),('Burnish',[.712,.7,.675],.96,.237),('Brass',[.65,.516,.337],.91,.402),('Copper',[.755,.485,.36],.9,.385),('Oak',[.386,.221,.116],0,.662),('Hide',[.236,.134,.089],0,.506)]:
 spots=np.zeros_like(x)
 val=.063*g+.086*h+.083*r+.081*t+.047*p+.24*scratch
 height=.105*val-.122*scratch
 R=rough-.05*h-.045*r-.027*p-.17*scratch
 if key=='Burnish':
  lines=rg.normal(0,.022,(n,1))
  val=val*.216+lines;R=rough+.034*h+.022*r+lines; height=.052*val-.014*scratch
 elif metal:
  spots=np.clip((.47*g+.54*h+.38*r+.27*t-1.11)*1.24,0,.92)
  R+=.207*spots;height+=.055*spots
 elif key=='Oak':
  phase=y+.012*g+.0017*h+.00038*r
  val+=.11*np.sin(2*np.pi*phase*80)+.092*rg.normal(size=n)[(phase*n).astype(int)%n]
  height=.2*val
 else:
  val+=.117*t; height=.35*val
 rgb=(1+val[:,:,None])*base
 if key in ['Brass','Copper','Forge']:
  patina=[.304,.206,.139] if key=='Forge' else [.216,.284,.221]
  rgb=rgb*(1-spots[:,:,None]*.71)+spots[:,:,None]*np.array(patina)*.71
 dy,dx=[np.roll(height,-1,i)-np.roll(height,1,i) for i in [0,1]]
 normal=np.stack([-dx,-dy,np.ones_like(dx)],2);normal/=np.linalg.norm(normal,axis=2)[:,:,None]
 png(key+'_BaseColor',rgb);png(key+'_NormalDX',normal*.5+.5)
 png(key+'_ORM',np.stack([np.clip(.983+.096*val-.065*spots,.5,1),R,metal*(1-.83*spots)],2))
