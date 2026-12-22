"""Additional walkable relief at the mapped ridges, coastal cliffs and the W03 reliquary."""
from west_watershed import (west,world,region,water,ground,coarse,root,w,o,rail,road,places,
    np,rows,mix,smooth,Surface,cKDTree,json,habitat)
from scipy.ndimage import gaussian_filter,maximum_filter
from collections import Counter
import math

rng=np.random.default_rng(38510)
landforms=[]
# Fixed world-space pivots of the existing external actors (cm).
pivots={
 "W01_Ridges": [
  -2048900.0,
  -3079200.0,
  0
 ],
 "W02_Ridges": [
  -73000.0,
  -2046300.0,
  0
 ],
 "W03_Ridges": [
  -1598500.0,
  -1234900.0,
  0
 ],
 "W04_Ridges": [
  -2139300.0,
  -533600.0,
  0
 ],
 "W05_Ridges": [
  -418300.0,
  101200.0,
  0
 ],
 "W06_Ridges": [
  -916800.0,
  733500.0,
  0
 ],
 "W01_Capes": [
  -2051400.0,
  -3399000.0,
  0
 ],
 "W02_Capes": [
  1043500.0,
  -2436000.0,
  0
 ],
 "W04_Capes": [
  -2985500.0,
  -657000.0,
  0
 ],
 "W05_Capes": [
  762300.0,
  -125200.0,
  0
 ],
 "W06_Capes": [
  -886200.0,
  918100.0,
  0
 ],
 "W03_ReliquaryRocks": [
  -1033400.0,
  -1375600.0,
  0
 ]
}
def noise(n,f):
    a=gaussian_filter(rng.normal(size=(n,n)),f)
    return np.clip(a/max(a.std(),.01),-2.2,2.2)/2.2

def formation(mesh,k,p,z,rx,ry,h,theta,style,n=19):
    # A broken spine, exposed bedding and a skirt extending underneath the real ground.
    v,u=np.mgrid[-1:1:complex(n),-1:1:complex(n)]
    a,b,c=noise(n,n*.098),noise(n,n*.042),noise(n,.44)
    st,ct=math.sin(theta),math.cos(theta)
    if style=='crest':
        rx*=3.1 if k<3 else 2.45
        ry=max(rx*.46,ry*3.0)
    y=v+.21*a+.12*np.sin(5*u+.5)
    r=np.sqrt(u*u+y*y)*(.99+.12*b)
    if style=='crest':
        y=v+.124*a+.083*np.sin(7*u+theta)
        d=np.sqrt((.79*u)**2+(.96*y)**2)*(.98+.14*b)
        flank=np.maximum(0,1-1.11*d)
        ribs=(1-np.abs(np.sin(21*u+7*y+3*a)))*(.4+.6*np.abs(y))
        f=flank**1.65*(.84+.28*a+.13*b+.101*c+.34*ribs)
    else:
        f=(1-smooth(.39,.98,r))*(.84+.24*a+.085*b+.045*c)
        f+=.048*np.sin(4*f+.6*b)
    skirt=smooth(.68,1,np.maximum(np.abs(u),np.abs(v)))
    x=p[0]+ct*rx*u-st*ry*v
    y=p[1]+st*rx*u+ct*ry*v
    xy=np.stack([x,y],axis=-1)
    g=ground(xy,False)
    base=z+.38*np.clip(g-z,-h*.5,h*.5)
    zz=base+h*(f-.13-skirt*.68)
    zz=np.minimum(zz,(1-skirt)*zz+skirt*np.minimum(g-2800,z-h-3900))
    if style=='crest':
        # Feather into real valleys along cuts for rivers, tracks and inhabited places.
        pitch=2*max(rx,ry)/(n-1)
        free=np.minimum.reduce([rail.query(xy)[0]-7200,places.query(xy)[0]-9200,
                                road.query(xy)[0]-3300,water.query(xy)[0]-5100])-pitch*1.1
        dz=np.minimum(h*f,np.maximum(0,free)*.56)
        dz*=smooth(w.SEA+420,w.SEA+2400,g)*(1-skirt)
        zz=g+dz-148-700*skirt-340*smooth(0,-pitch,free)
    gy,gx=np.gradient(zz,2*ry/(n-1),2*rx/(n-1))
    slope=np.hypot(gx,gy)
    # West-facing faces are lighter at sunset. Each province has a different rock stratum.
    col=mix([64,63,64],habitat[k],.49+.32*a+.28*b)
    col=mix(col,[128,122,107],smooth(.1,.77,f)*(1-smooth(.0,.71,slope))*.77)
    if k==1 or (k==2 and style=='crest'):
        snow=smooth(22600 if k==1 else 27400,31400 if k==1 else 37300,zz+3200*b-7300*slope)
        col=mix(col,[217,225,230],snow)
    if style=='crest':
        basal=[[0,0,0],[69,78,59],[82,86,53],[97,93,60],[111,112,65],[99,79,53],[115,83,70]][k]
        col=mix(basal,col,smooth(0,.27,f)*.75+.25*smooth(.12,.5,slope))
    if k==3 and style=='isle':col=mix(col,[55,49,49],.53)
    if k==6:col=mix(col,[128,97,82],smooth(.17,.56,slope)*.67)
    if style!='crest':
        col=mix(col,[89,89,60],(1-smooth(.08,.38,slope))*.42)
    light=np.clip(1+.25*b+.13*c-.21*(gx*ct-gy*st)-.15*(gy*ct+gx*st)+.07*np.sin(zz/241+b*.8),.54,1.48)
    vertices=np.dstack((x,y,zz))
    colors=col*light[...,None]
    if style=='crest' and k in (1,2):
        # Retain sharp summit detail and decimate only the outer foothill bands.
        keep=[i for i in range(n) if i not in (2,6,n-7,n-3)]
        vertices=vertices[keep][:,keep]
        colors=colors[keep][:,keep]
    mesh.add(vertices,colors)
    landforms.append(dict(province=k,kind=style,x=float(p[0]),y=float(p[1]),peak=float(zz.max()),radius=float(max(rx,ry))))

def geology():
    gy,gx=np.gradient(coarse,4800.)
    v,u=np.where((coarse==maximum_filter(coarse,size=11))&(coarse>w.SEA+1200))
    pts=o+np.stack([u,v],-1)*4800
    code=region(pts)
    # Marked relief on the province maps has priority over local summits.
    mountains=np.array([world(*h[:2]) for h in west.HILLS])
    near=cKDTree(mountains).query(pts)[0]
    z=coarse[v,u]
    free=np.minimum.reduce([rail.query(pts)[0]-8900,road.query(pts)[0]-5000,
                            water.query(pts)[0]-6300,places.query(pts)[0]-10100])
    for k,target in enumerate([0,72,76,37,42,64,11]):
        if not k:continue
        mesh=Surface()
        group=[]
        for i in np.argsort(-(z+9700*np.exp(-near/100000)+rng.uniform(0,3800,len(z)))):
            if code[i]!=k or free[i]<8700 or z[i]<-1500:continue
            if any(math.dist(q,pts[i])<58000 for q in group):continue
            rx=min(free[i]*.72,[0,63000,54200,32500,33800,28200,21500][k]*rng.uniform(.63,1.1))
            if rx<7400:continue
            ry=rx*rng.uniform(.36,.78)
            h=rx*[0,.72,.66,.35,.3,.28,.37][k]*rng.uniform(.68,1.22)
            theta=rng.uniform(-.72,.72)+[0,1.15,.42,.71,2.65,2.27,.55][k]
            formation(mesh,k,pts[i],z[i],rx,ry,h,theta,'crest',39 if k<3 else 25)
            group.append(pts[i])
            if len(group)>=target:break
        mesh.write('W%02d_Ridges'%k,'Ridges',pivots['W%02d_Ridges'%k])
        print('WEST_RIDGES',k,len(group))
    # Banks of the coast are traced from measured height contours, not the paper outline.
    b=(coarse>w.SEA+224)&(coarse<w.SEA+1160)&(np.hypot(gx,gy)>.061)
    v,u=np.where(b)
    pts=o+np.stack([u,v],-1)*4800
    code=region(pts)
    free=np.minimum.reduce([rail.query(pts)[0]-9500,road.query(pts)[0]-5400,
                            water.query(pts)[0]-6600,places.query(pts)[0]-12000])
    for k in [1,2,4,5,6]:
        mesh=Surface()
        seen=[]
        for i in rng.permutation(np.where((code==k)&(free>8100))[0]):
            if any(math.dist(pts[i],q)<39000 for q in seen):continue
            theta=math.atan2(gy[v[i],u[i]],gx[v[i],u[i]])+math.pi/2
            # Keep only sea or fjord shores, avoiding inland basins.
            along=np.array([math.cos(theta),math.sin(theta)])
            out=np.array([-along[1],along[0]])
            if ground((pts[i]+out*15000)[None,:],False)[0]>w.SEA-110: continue
            r=min(free[i]*.39,rng.uniform(4900,13800))
            for j in range(-2,3):
                rx=r*rng.uniform(.36,.86)
                q=pts[i]+along*(j*.62*r)+out*r*rng.uniform(.12,.77)
                formation(mesh,k,q,w.SEA,rx,rx*rng.uniform(.35,.73),rx*rng.uniform(.24,.79),theta+rng.uniform(-.35,.35),'bluff',15)
            seen.append(pts[i])
            if len(seen)>=[0,32,25,0,25,51,17][k]:break
        mesh.write('W%02d_Capes'%k,'Capes',pivots['W%02d_Capes'%k])
        print('WEST_CAPES',k,len(seen))
    # Preserve the built causeway and its continuation up to the reliquary.
    mesh=Surface()
    center=world(*west.ISLES[0][:2])
    n=121
    dy,dx=np.mgrid[-31200:31200:complex(n),-31200:31200:complex(n)]
    r=np.hypot(dx,dy)
    a=np.arctan2(dy,dx)
    offset=np.abs(np.arctan2(np.sin(a+2.113),np.cos(a+2.113)))
    gate=smooth(920,3180,offset*r)*smooth(2720,5110,r)
    rough,grain=noise(n,4.7),noise(n,1.05)
    ribs=np.abs(np.sin(7*a+.5*np.cos(3*a)+rough*1.34+.85*r/24000))
    toe=23900+2300*np.sin(5*a)+1870*np.sin(9*a)+2400*rough
    d=np.clip((toe-r)/(toe-2740),0,1)
    h=(8800*d**1.09+3300*ribs*d**.42+1510*rough+750*grain)
    h=h*smooth(-.04,.24,(toe-r)/18500)*gate
    zz=w.LAKE-490+h
    col=mix([54,57,60],[125,103,84],np.clip(.24+rough*.25+grain*.19+d*.23+.21*ribs,0,1))
    col*=np.clip(.94+grain*.17+.1*np.sin(zz/104),.59,1.31)[...,None]
    mesh.add(np.stack((center[0]+dx,center[1]+dy,zz),axis=-1),col)
    landforms.append(dict(province=3,kind='isle',x=center[0],y=center[1],peak=float(zz.max()),radius=31200))
    mesh.write('W03_ReliquaryRocks','Isle',pivots['W03_ReliquaryRocks'])

if __name__=='__main__':
    geology()
    (root/'relief.json').write_text(json.dumps(rows,indent=2))
    (root/'landforms.json').write_text(json.dumps(landforms,indent=2))
    print(Counter(r['kind'] for r in landforms),sum(r['triangles'] for r in rows))
