# Periodic mineral textures, computed in linear space using Blender's numpy.
from pathlib import Path
import numpy as np, struct,zlib
path=Path(__file__).parent/'03_Final'/'Maps'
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
for m,seed in [('Masonry',48),('Road',63)]:
 rg=np.random.default_rng(seed)
 broad=noise(4)*.69+noise(10)*.38+noise(21)*.22
 spot=noise(57)*.57+noise(126)*.36
 grit=noise(218)*.46+noise(467)*.31+noise(912)*.2
 pits=np.clip((-spot-.6)*2,0,1)**2
 tint=noise(6)*.026
 h=(.00174*broad+.00059*spot+.00025*grit-.00074*pits)*(.84 if m=='Road' else 1)
 dx,dy=[(np.roll(h,1,k)-np.roll(h,-1,k))*n/2 for k in (1,0)]
 normals=np.stack((dx,dy,np.ones_like(h)),axis=-1)
 normals/=np.sqrt((normals**2).sum(axis=-1,keepdims=True))
 png(m+'_NormalDX',normals*.5+.5)
 rock=.57+broad*.083+spot*.058+grit*.092-pits*.13
 albedo=np.stack((rock+tint,rock,rock-tint),axis=-1)
 png(m+'_BaseColor',np.clip(albedo,0,1)**(1/2.2))
 png(m+'_ORM',np.stack((.978-pits*.27,.787+broad*.042+grit*.078+pits*.08-(.095 if m=='Road' else 0),np.zeros_like(h)),axis=-1))

