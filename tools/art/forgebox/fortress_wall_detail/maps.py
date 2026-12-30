# Periodic mineral textures, computed in linear space using Blender's numpy.
from pathlib import Path
import numpy as np, struct,zlib
path=Path(__file__).parent/'02_Detail'/'Maps'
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
rg=np.random.default_rng(610)
for key in ['Ashlar','Paving','Dress','Foot','Crown','Metal']:
 n=2048 if key in ['Ashlar','Paving'] else 1024
 y,x=np.indices((n,n),dtype='float32')/n
 g=noise(5);h=noise(22);r=noise(106);t=noise(407);p=rg.standard_normal(x.shape,dtype='float32')
 chip=np.clip((t+.6*r+.45*p-1.6)*.8,0,1)
 val=.043*g+.068*h+.065*r+.074*t+.042*p-.123*chip
 seam=x*0;char=x*0
 if key in ['Ashlar','Paving','Foot']:
  rows=12 if key=='Paving' else 8 if key=='Foot' else 10
  Y=y*rows+.012*r+.007*t+.006*p+.009*h
  X=x+.00083*r+.0004*t+.00032*p+.0005*h
  for i in range(rows):
   count=rg.integers(8,12) if key!='Paving' else 10
   marks=np.arange(count,dtype='float32')/count+rg.uniform(-.015,.015,count)+.05*(i%2)
   sel=(np.floor(Y)%rows==i)
   a=X[sel]%1
   m=np.sort(marks%1);j=np.searchsorted(m,a)
   sep=np.minimum((a-m[j-1])%1,(m[j%count]-a)%1)*6.1
   dist=np.minimum(sep,np.abs(((Y[sel]+.5)%1)-.5)*(.54 if key=='Paving' else .4))
   seam[sel]=np.clip(1-dist/.022,0,1)
   val[sel]+=rg.normal(0,.059,count).astype('f')[j-1]
   char[sel]=rg.normal(0,.009,count).astype('f')[j-1]
  val-=.47*seam
 base={'Ashlar':[.491,.454,.404],'Paving':[.498,.454,.395],'Foot':[.351,.337,.301],'Dress':[.526,.483,.425],'Metal':[.222,.205,.182],'Crown':[.588,.542,.464]}[key]
 rgb=(1+val[:,:,None])*np.array(base,dtype='f')
 rgb[:,:,0]+=char;rgb[:,:,2]-=char*.55
 if key!='Metal':
  lich=np.clip((g*.54+h*.65+r*.67+t*.38+p*.17-1.51)*1.48,0,1)
  rgb+=lich[:,:,None]*([.078,.053,-.046] if key!='Foot' else [-.108,-.07,-.139])
  rgb+=np.clip(t+.46*p+.43*r-1.75,0,.8)[:,:,None]*.17
 metal=key=='Metal'
 height=val*(.097 if metal else .442)-seam*.85
 dy,dx=[np.roll(height,-1,i)-np.roll(height,1,i) for i in [0,1]]
 normal=np.stack([-dx,-dy,np.ones_like(dx)],2);normal/=np.linalg.norm(normal,axis=2)[:,:,None]
 png(key+'_BaseColor',rgb);png(key+'_NormalDX',normal*.5+.5)
 png(key+'_ORM',np.stack([np.clip(.967+.11*val-.37*seam,.5,1),(.48 if metal else .74)-.06*h-.046*r+.051*seam,.8+x*0 if metal else x*0],2))

