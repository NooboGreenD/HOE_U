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
n=1024
y,x=np.indices((n,n),dtype='float32')/n
rg=np.random.default_rng(815)
g=noise(5);h=noise(22);r=noise(100);t=noise(425);p=rg.standard_normal(x.shape)
for key,base,metal,gloss in [('Steel',[.296,.277,.261],.82,.496),('Stone',[.592,.539,.478],0,.787),('Wall',[.511,.472,.413],0,.846),('Wet',[.415,.397,.328],0,.61),('Moss',[.388,.372,.321],0,.654)]:
 val=.074*g+.091*h+.102*r+.096*t+.058*p
 seam=x*0
 if key in ['Wall','Wet']:
  Y=(y+.0018*r+.001*t)*4
  X=(x+.002*r+.001*t)*2+.5*(Y//1%2)
  cell=rg.normal(0,.117,(4,2))[(Y//1).astype(int)%4,(X//1).astype(int)%2]
  seam=np.clip(1-np.minimum(abs((X+.5)%1-.5)/2,abs((Y+.5)%1-.5)/4)/.014,0,1)
  val+=cell-.52*seam
 rgb=(1+val[:,:,None])*base
 if key in ['Wet','Moss']:rgb+=np.clip(.24+.44*h+.37*r+.18*t,0,1)[:,:,None]*[-.108,-.056,-.154]
 height=val*(.095 if metal else .64)-seam*.97
 rough=gloss-.047*h-.057*r
 dy,dx=[np.roll(height,-1,i)-np.roll(height,1,i) for i in [0,1]]
 normal=np.stack([-dx,-dy,np.ones_like(dx)],2);normal/=np.linalg.norm(normal,axis=2)[:,:,None]
 png(key+'_BaseColor',rgb);png(key+'_NormalDX',normal*.5+.5)
 png(key+'_ORM',np.stack([np.clip(.975+.12*val-.37*seam,.5,1),rough,metal+x*0],2))

