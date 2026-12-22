"""Port surface, common fields and triangle sampling for eastern PCG inputs. cm."""
import json,zlib
from pathlib import Path
import numpy as np
from scipy import ndimage as nd

base=Path(__file__).resolve().parents[2]
src=base/'HOE/Saved/EastSurface'
rows=json.loads((src/'surface.json').read_text())
step=2.5924/4*100000/24*2
xy0=np.array([4200000,-1604000])
data=np.zeros((1326,1201,7),'f')
data[:,:,0]=-8200
owner=np.zeros((1326,1201),'u1')
for k,row in enumerate(rows,1):
    f=src/(row['code']+'.bin')
    v=np.fromfile(f,'<f4',row['vertices']*9).reshape(-1,9)
    i,j=np.rint((v[:,:2]+[row['x'],row['y']])/step+[-729.5,879]).astype(int).T
    data[j,i]=v[:,2:]
    idx=np.fromfile(f,'<i4',offset=row['vertices']*36)[::6]
    owner[j[idx],i[idx]]=k


def interp(d,x,y):
    i,j=np.floor(x).astype(int),np.floor(y).astype(int)
    a,b=(x-i)[...,None],(y-j)[...,None]
    return ((1-np.maximum(a,b))*d[j,i]+np.minimum(a,b)*d[j+1,i+1]
            +np.maximum(0,a-b)*d[j,i+1]+np.maximum(0,b-a)*d[j+1,i])


def world(x,y):
    return interp(data,x/step-729.5,y/step+879)


def smooth(v):
    u=np.clip(v,0,1)
    return u*u*(3-2*u)


def harbour():
    # Keep the working quay, floodgates and two ferry tracks at their original elevations.
    # Join to the actual triangulated E09, including its material and normals.
    h=np.frombuffer(zlib.decompress((base/'tools/world/e09_port_heights.f32.zlib').read_bytes()),'<f4').reshape(321,321).astype(float)+4500
    j,i=np.indices(h.shape)
    x,y=i*400-60000,j*400-66000
    east=world(x+xy0[0],y+xy0[1])
    coarse=east[:,:,0]+4500
    r=np.hypot(x/38700,y/48200)+.018*np.sin(y/1700)+.022*np.cos(x/2900)
    # Port and city form two arcs centred slightly west of the mapped port origin.
    d=np.hypot(x+6050,y+48)
    edging=smooth((r-.895)/.355)
    z=(1-edging)*h+edging*coarse
    z-=smooth((r-1.177)/.117)*510
    z=np.where((x<-20000)&(abs(y)<10500),np.minimum(z,-365),z)
    z=np.where((x<-29500)&(abs(y)<16900),np.minimum(z,coarse),z)
    rng=np.random.default_rng(907)
    def noise(s):
        return nd.map_coordinates(rng.normal(size=(330//s+6,330//s+6)),[j/s+2,i/s+2],order=3)
    broad,medium,fine=noise(19),noise(7),noise(2)
    color=np.zeros((*h.shape,3))+[83,119,99]
    def blend(rgb,w):
        t=np.clip(w,0,1)[:,:,None]
        color[:]=color*(1-t)+np.array(rgb)*t
    blend([73,105,82],.54+.4*medium+.28*fine)
    blend([131,138,91],.22+.33*broad-.17*fine)
    blend([54,85,69],.36*medium+.29*fine)
    blend([194,174,128],smooth((258-z)/267)*.89)
    # Subdued slate by warehouses, weathered cobbles and sandy paths inside the walls.
    city=smooth((x+7450+950*medium)/4150)*smooth((35900+fine*490-d)/4190)
    blend([112,113,102],city*.88)
    blend([93,94,88],city*smooth((24500-d)/2300))
    blend([144,133,109],city*np.maximum.reduce([np.exp(-((d-q)/w)**2) for q,w in
                                             [(18650,760),(21750,490),(25400,670),(30800,685)]]))
    blend([84,90,85],(1-smooth(abs(z-45)/164))*city)
    # Outlying paths to the beacon and star fort. Fade them in the marsh.
    path=np.minimum(abs(y+26000-.16*x-910*np.sin(x/4490)),abs(y-24200+.12*x+890*np.cos(x/3850)))
    blend([155,143,109],np.exp(-(path/547)**2)*smooth((-x-2040)/3900)*smooth((x+28000)/6300)*smooth(z/135)*.86)
    dy,dx=np.gradient(z,400)
    color*=np.clip(.975+.063*broad+.046*medium+.048*fine-.18*dx-.22*dy,.69,1.22)[:,:,None]
    color=(np.clip(color/255,0,1)**2.2)
    fade=smooth((r-.775)/.36)[:,:,None]
    color=color*(1-fade)+east[:,:,4:]*fade
    norm=np.stack([-dx,-dy,np.ones_like(h)],-1)
    norm=norm*(1-fade)+east[:,:,1:4]*fade
    norm/=np.maximum(np.linalg.norm(norm,axis=-1,keepdims=True),.00001)
    active=(r<1.285)&(z>-800)
    mask=active[:-1,:-1]|active[1:,:-1]|active[1:,1:]|active[:-1,1:]
    jj,ii=np.where(mask)
    a=jj*321+ii
    vi,idx=np.unique(np.stack([a,a+321,a+322,a+1],axis=1),return_inverse=True)
    loc=idx.reshape(-1,4)[:,[0,1,2,2,3,0]].astype('<i4')
    buf=np.dstack((x,y,z,norm,color))[np.unravel_index(vi,z.shape)].astype('<f4')
    assert np.isfinite(buf).all()
    (src/'harbour.bin').write_bytes(buf.tobytes()+loc.tobytes())
    (src/'harbour.json').write_text(json.dumps(dict(vertices=len(vi),triangles=len(loc)*2)))
    np.save(src/'quay.npy',np.dstack((z,dy,dx)))
    print('HARBOUR',len(vi),len(loc)*2,'old city max change cm',abs(z-h)[(d<32900)&(x>-6300)].max())
    for direction,pts in json.loads((src/'ferry.json').read_text()).items():
        q=np.array([[p['x']-xy0[0],p['y']-xy0[1]] for p in pts if p['x']>=4141000])
        seabed=interp(z[:,:,None],(q[:,0]+60000)/400,(q[:,1]+66000)/400)[:,0]
        print(direction,len(q),float(seabed.max()))


if __name__=='__main__':
    harbour()
