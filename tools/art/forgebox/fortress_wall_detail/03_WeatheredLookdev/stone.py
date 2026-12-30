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
import shutil
rg=np.random.default_rng(349)
for k in ['Ashlar','Dress','Crown','Paving','Foot']:
 n=2048 if k in ['Ashlar','Foot','Paving'] else 1024
 y,x=np.indices((n,n),dtype='float32')/n;g=noise(5);h=noise(27);a=noise(64);r=noise(134);t=noise(370);p=rg.standard_normal(x.shape,dtype='float32')
 worn=np.clip(.54*h+.34*a+.37*r+.38*t+.23*p-.55,0,1)
 crack=np.clip(1-abs(r+.29*t+.14*p)*3,0,1)*np.clip(h-.47,0,1)
 seam=chisel=var=shade=0*x
 if k in ('Foot','Paving','Ashlar'):
  N={'Foot':8,'Paving':12,'Ashlar':10}[k]
  marks=np.linspace(0,1,N+1);marks[1:-1]+=rg.uniform(-.016,.016,N-1)
  Y=(y+.0014*h+.0011*r+.00085*t+.00044*p)%1
  X=x+.00083*h+.00085*r+.00051*t+.00026*p
  seam=np.zeros_like(x);var=seam.copy();shade=seam.copy();chisel=seam.copy()
  for i in range(N):
   sel=(Y>=marks[i])&(Y<marks[i+1])
   count=rg.integers(7,12)
   cuts=np.sort(((np.arange(count)+rg.uniform(-.23,.23,count)+.42*(i%2))/count)%1)
   U=X[sel]%1;j=np.searchsorted(cuts,U)
   dx=np.minimum((U-cuts[j-1])%1,(cuts[j%count]-U)%1)*6.1
   dy=np.minimum(Y[sel]-marks[i],marks[i+1]-Y[sel])*(6.48 if k=='Paving' else 4)
   d=np.minimum(dx,dy)-worn[sel]*.012
   seam[sel]=np.clip(1-d/.022,0,1)
   chisel[sel]=np.clip(1-d/.054,0,1)
   var[sel]=rg.uniform(-.082,.082,count)[j-1]
   shade[sel]=rg.uniform(-.014,.014,count)[j-1]
 pit=np.clip(.56*t+.5*p+.44*r-1.11,0,1)
 lich=np.clip((.76*a+.56*h+.53*t+.35*p+.45*g-1.4)*1.57,0,1)
 if k=='Foot':lich=np.clip(lich*1.14+.26*g+.18,0,1)
 mica=np.clip(.6*r+.54*t+.57*p-1,0,1)
 value=.042*g+.066*h+.043*a+.051*r+.065*t+.05*p+.24*mica-.14*pit-.17*crack+var-.22*seam-.18*chisel
 base=dict(Ashlar=[.482,.451,.411],Foot=[.349,.334,.306],Dress=[.494,.462,.421],Crown=[.534,.493,.449],Paving=[.447,.421,.38])[k]
 rgb=(1+value[:,:,None])*np.array(base,dtype='f')
 rgb[:,:,0]+=shade;rgb[:,:,2]-=shade*.48
 rgb+=lich[:,:,None]*([-.108,-.056,-.151] if k=='Foot' else [.097,.048,-.092])
 height=.25*h+.12*a+.108*r+.075*t+.032*p-.16*pit-.158*crack-.57*seam-.66*chisel+.079*lich
 dy,dx=[np.roll(height,-1,i)-np.roll(height,1,i) for i in [0,1]]
 normal=np.stack([-dx,-dy,np.ones_like(dx)],2);normal/=np.linalg.norm(normal,axis=2)[:,:,None]
 png(k+'_BaseColor',rgb);png(k+'_NormalDX',normal*.5+.5)
 png(k+'_ORM',np.stack([np.clip(.967+.14*value-.36*seam-.1*chisel,.35,1),(.72 if k!='Foot' else .583)-.069*h-.073*r+.089*lich+.066*seam,.0+x*0],2))
 print(k,flush=True)
for f in (path.parent.parent/'02_Detail/Maps').glob('*.png'):
 if f.name.startswith(('Metal','Runoff')):shutil.copyfile(f,path/f.name)
