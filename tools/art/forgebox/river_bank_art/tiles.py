import numpy as np,bpy as b,json
from pathlib import Path
p=Path(__file__).parent
n=512
y,x=np.mgrid[:n,:n]/n
rng=np.random.default_rng(42)
def layer(a,c):
 v=rng.normal(size=(c,a))
 X=x*a;Y=y*c;i=X.astype(int);j=Y.astype(int);u=X-i;w=Y-j
 u=u*u*(3-2*u);w=w*w*(3-2*w)
 return (1-w)*((1-u)*v[j,i]+u*v[j,(i+1)%a])+w*((1-u)*v[(j+1)%c,i]+u*v[(j+1)%c,(i+1)%a])
for k,rgb in zip(['Slate','Silt','Granite','Drift'],[(85,84,80),(100,84,68),(119,111,98),(98,73,53)]):
 wood=k=='Drift'
 h=sum(layer(max(3,(4<<i)//(12 if wood else 1)),4<<i)*.79**i for i in range(7))
 if wood:h+=.68*np.sin(y*440+layer(5,14)*3+layer(6,39))
 h+=rng.normal(size=x.shape)*.23
 u,v=[(np.roll(h,1,i)-np.roll(h,-1,i))*.29 for i in (1,0)]
 one=np.ones_like(h)
 norm=np.stack([u,-v,one],2)
 for tag,arr in [('BaseColor',(1+h[:,:,None]*.16)*np.array(rgb)/255),('ORM',np.stack([.95+.045*h,.58+.086*h,one*0],2)),('NormalDX',.5+.5*norm/np.linalg.norm(norm,axis=2,keepdims=True))]:
  im=b.data.images.new(k+tag,n,n,alpha=False);im.colorspace_settings.name='Non-Color'
  im.pixels.foreach_set(np.dstack((arr.clip(0,1),one)).astype('f').ravel());im.filepath_raw=str(p/(k+'_'+tag+'.png'));im.file_format='PNG';im.save();b.data.images.remove(im)
m=json.loads((p/'manifest.json').read_text());m['materials']='Blender procedural preview. Separate matching periodic 512px approximations per slot for UE: {slot}_BaseColor sRGB, _ORM linear R AO G roughness B metallic, _NormalDX. UV0 1 m.'
(p/'manifest.json').write_text(json.dumps(m,indent=2))
