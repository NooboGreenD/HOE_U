"""Foliage cluster meshes for the PCG canopy spawners. No placement outside PCG."""
import math,sys
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_east_landmarks import publish,base,mats
for key,name in [('needles','West/Materials/MI_West_Spruce'),('oak','West/Materials/MI_West_OakLeaf'),
                 ('bark','West/Materials/MI_West_OakBark'),('pine','Ashwood/Materials/MI_Dress_Bark'),
                 ('meadow','West/Materials/MI_West_MeadowGrass')]:
    mats[key]=u.load_asset('/Game/HOE/Art/Environment/'+name)
assert all(mats.values())


def cluster(seed,evergreen,wide):
    m=base.Mesh(seed)
    ran=m.rng
    used=[]
    # Unequal lobes, a clearing in the middle and a few scattered edge trees.
    lobes=[(-1340,130,1090),(322,697,968),(1540,-345,911),(-188,-801,820)]
    if wide:lobes=[(-1710,-173,1090),(-386,753,805),(753,1128,990),(1850,231,917)]
    for _ in range(1600):
        u0,v0,r=ran.choice(lobes)
        x,y=ran.gauss(u0,r),ran.gauss(v0,r*.91)
        if (x/3540)**2+(y/2700)**2>1 or math.hypot(x-500,y+137)<487:continue
        if any((x-i)**2+(y-j)**2<632**2 for i,j in used):continue
        used.append((x,y))
        if len(used)==(35 if wide else 39):break
    for x,y in used:
        fir=evergreen if ran.random()<.92 else not evergreen
        factor=min(1.,1.4-.67*math.hypot(x/3540,y/2700))
        h=ran.uniform(1490,3490)*factor
        a=ran.uniform(0,math.tau)
        dx,dy=ran.uniform(-82,82),ran.uniform(-82,82)
        m.tube('pine' if fir else 'bark',(x,y,-825),(x+dx,y+dy,h*.7),44,17,4)
        if fir:
            for j in range(3):
                q=(.18+.188*j)*h
                top=(x+dx,y+dy,h*(.615+.193*j))
                radius=min(553,h*.19)*(1-.19*j)
                n=6
                ring=[]
                for k in range(n):
                    t=a+j*.4+math.tau*k/n
                    rr=radius*ran.uniform(.8,1.15)
                    ring.append((x+rr*math.cos(t),y+rr*math.sin(t),q-ran.uniform(0,72)))
                for k in range(n):
                    m.face('needles',[ring[k-1],ring[k],top],(x,y,q+88))
                    if j==0:m.face('needles',[ring[k],ring[k-1],(x,y,q-83)],(x,y,q+74))
        else:
            for j in range(2):
                t=a+j*math.pi
                x0,y0=x+math.cos(t)*207,y+math.sin(t)*207
                z0=h*(.68-.154*j)
                radius=min(616,h*(.245-.034*j))
                n=6
                eq=[]
                for k in range(n):
                    b=t+math.tau*k/n
                    r=radius*ran.uniform(.72,1.2)
                    eq.append((x0+math.cos(b)*r,y0+math.sin(b)*r,z0+ran.uniform(-92,92)))
                inside=(x0,y0,z0)
                for k in range(n):
                    m.face('oak',[eq[k],eq[k-1],(x0+41,y0+26,z0+radius*1.23)],inside)
                    m.face('oak',[eq[k-1],eq[k],(x0-23,y0+9,z0-radius*.85)],inside)
    return m


if __name__=='__main__':
    for i,name in enumerate(['PineRidge','PineGlade','OakRidge','OakGlade']):
        publish('SM_East_'+name,cluster(5007+i,i<2,i%2))
    print('CANOPY_ASSETS_BUILT')
