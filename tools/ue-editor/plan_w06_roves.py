"""Biotope and succession masks in W06. Uses saved post-sculpt heights."""
from plan_w06_network import *
def lanes():
    d=read('way_courses');q=read('way_beds')
    del d['26_0'],q['Cross26_39_0']
    d.update(q);d['SaltReturn']=read('rove_return')
    return d
def planning():
    rng=np.random.default_rng(9006017)
    d=lanes()
    geo=[g.LineString([p[:2]for p in v['path']]).buffer(v['width']*100+220)for v in d.values()]
    geo+=[g.LineString([xy(k,*p[:2])for p in read('moor_paths')[tag]['path']]).buffer(630)for k,tag in [('heath','croft'),('synod','pilgrim')]]
    geo+=[g.LineString([(-1356000+100*x,617600+100*y)for x,y,*_ in read('bends_walk')['trail']]).buffer(660)]
    for k,(x,y,*_) in read('way_posts').items():geo.append(g.Point(x,y).buffer(310))
    for k,r in read('way_places').items():
        if k.startswith(('Q1','Z09','Z12','Z11')):geo.append(g.Point(*r[1:3]).buffer(835))
    for rows in read('downs_bands').values():
        for x,y,*_ in rows:geo.append(g.Point(x,y).buffer(1270))
    obstacles=g.union_all(geo);g.prepare(obstacles)
    border=g.contains_xy(obstacles,X,Y)
    field=G.safe&~G.works&~G.rail&~border&(z>-4180)&(grad<.395)
    field&=~(G.road&~G.ridge&~G.river&(Y<508000))
    # Keep resource and settlement access clear, including the original site approaches.
    for k,r in [('harbour',136000),('marsh',14000),('eastbank',13100),('ford',26500),('weigh',12500),('synod',8300),('heath',9100),('cove',13600)]:
        field&=~stamp(*sites[k][:2],r)
    place=distance_field(~field,6)
    river=distance_field(G.river,32)
    old=np.zeros_like(field)
    for k,rows in read('downs_safe_Canopy').items():
        p=np.array(rows)
        i,j=index(*p[:,:2].T);old[j,i]=True
    for k,rows in read('downs_pcgs').items():
        p=np.array(rows);p=p[p[:,3]>535]
        i,j=index(*p[:,:2].T);old[j,i]=True
    # The long axes run into the lee and fork around the spurs. A second,
    # smaller scale erodes the perimeter into bays, glades and scrub islands.
    x=(X-A)/100.;y=(Y-B)/100.
    slopeY,slopeX=np.gradient(z,800)
    shelter=ss((.14+slopeY-.81*slopeX)/.33)
    wet=ss((-z+2300)/5800)*np.maximum(.32,1-ss(river/27))
    tall=ss((z+1200)/6810)
    wind=noise(x,y,292,907,154)
    wx=x+.48*y+83*wind;wy=y-.46*x+67*noise(x,y,163,908)
    broad=noise(wx,wy,471,463,251)
    band=noise(wx,wy,167,395,76)
    edge=noise(x,y,49,396)
    gully=noise(wx,wy,37,188,23)
    micro=noise(x,y,18,645)
    w=.392*broad+.262*band+.194*edge+.092*gully+.055*micro+.25*shelter+.134*wet-.157*tall-.344*grad
    thicket=ss((w+.046)/.457)
    gaps=(.44*noise(wx,wy,117,43,59)+.38*noise(x,y,64,701)+.179*gully)
    clearing=ss((gaps-.193)/.321)
    # A glade is a group of small overlapping ellipses, never a regular square.
    keep=field&(place>=3)&(clearing>.728)&(thicket>.211)&~G.river
    centres=[]
    for j,i in zip(*np.where(keep&(rng.random(field.shape)<.031))):
        if any((i-x0)**2+(j-y0)**2<43 for x0,y0,*_ in centres):continue
        centres.append([int(i),int(j),round(rng.uniform(1510,3450)),round(rng.uniform(883,1799)),round(rng.uniform(-69,26))])
    holes=[]
    glade=np.zeros_like(w)
    for i,j,r,t,deg in centres:
        sl=np.s_[max(j-10,0):j+11,max(i-10,0):i+11]
        c=cos(radians(deg));s=sin(radians(deg))
        x0=X[j,i];y0=Y[j,i]
        for u,v,scale in [(0,0,1),(-.49,.46,.74),(.69,-.36,.63)]:
            a=x0+u*r*c-v*t*s;b=y0+u*r*s+v*t*c
            dx=X[sl]-a;dy=Y[sl]-b
            v=ss((1.36-np.maximum(abs(c*dx+s*dy)/(r*scale),abs(c*dy-s*dx)/(t*scale)))/.61)
            glade[sl]=np.maximum(glade[sl],v)
            holes.append([round(a),round(b),int(r*scale),int(t*scale),deg])
    write('rove_glades',holes)
    wood=thicket*(1-glade)*(.95-.23*clearing)
    outer=np.clip(4*wood*(1-wood),0,1)
    resident=distance_field(old,5);near=ss((4-resident)/3)
    occupied=old.copy()
    # Multiple ages grow in a single stand, with pockets of carr along rivers.
    out={}
    def emit(k,density,limits,clear,slope=.31,stems=False,lean=False,margin=.0):
        valid=field&(grad<=slope)&(place>=clear)&(rng.random(X.shape)<density)
        if stems:valid&=~occupied
        j,i=np.nonzero(valid)
        if stems:occupied[j,i]=True
        n=len(i)
        px=X[j,i]+rng.uniform(-392,392,n);py=Y[j,i]+rng.uniform(-392,392,n)
        yaw=rng.normal(-24,29,n) if lean else rng.uniform(-180,180,n)
        size=rng.uniform(*limits,n)
        o=np.column_stack([px.round(1),py.round(1),yaw.round(1),size.round(3)])
        out[k]=o.tolist()
    pine=ss((tall+.33*shelter-.32*wet-.22+wind*.44)/.86)
    leaf=ss((.6+noise(x,y,221,981)+band*.17)/1.07)
    crowd=wood**1.83*(1-.76*near)
    emit('Oak',.177*crowd*(1-.72*pine)*(1-.84*wet),(.706,1.21),2.3,.292,True,True)
    emit('Scot',.147*crowd*(.118+.94*pine)*(1-wet),(.68,1.19),2,.35,True,True)
    emit('Alder',.188*crowd*(.16+.86*wet)+.034*outer*wet,(.59,1.24),1.9,.277,True)
    emit('Nursery',.072*outer*(.42+.63*leaf)*(.56+.42*wood),(.34,.689),1.57,.34,True)
    emit('Fungi',.036*wet*wood*ss((band+.55)/.96),(.34,.91),2.3,.24,True)
    emit('Rot',.009*(wood+.7*near)*(.45+.42*wet),(.575,1.24),1.5,.148,True)
    emit('Brush',(.071*outer+.027*near+.018*wood)*(.79+.65*edge),(.568,1.21),1.29,.34)
    emit('Heather',.104*(1-wood)*(.12+ss((band+gully+.44)/.84))*ss((.9-leaf+micro*.41)/.91),(.61,1.245),1.1,.37)
    emit('Ferns',(.062*wood+.046*outer+.035*near)*(.59+.54*wet)*(.3+leaf),(.685,1.318),1.1,.31)
    emit('Grass',.154*(1-.59*wood)*(.29+leaf)*ss((gully+edge+.51)/.93),(.576,1.32),1,.312)
    emit('Bog',.175*wet*(.21+outer)*(.56+.53*gully),(.57,1.185),1.24,.269)
    # Dense little rafts of stems at the roots and in broken patches. No grid
    # of identical clumps, even on the relatively level coastal shelf.
    for k,f in [('Grass',.85),('Ferns',.65),('Bog',.93),('Heather',.37),('Brush',.29)]:
        more=[]
        for a,b,t,u in out[k]:
            if rng.random()>f:continue
            for _ in range(rng.integers(1,4)):
                more.append([round(a+rng.normal()*168,1),round(b+rng.normal()*141,1),round(t+rng.uniform(-125,154),1),round(u*rng.uniform(.59,1.09),3)])
        out[k].extend(more)
    write('rove_seed',out)
    print('trees/understory',len(centres),{k:len(v)for k,v in out.items()},sum(map(len,out.values())))
    vis=np.where(on[:,:,None],np.array([93.,85.,54.]),np.array([20.,41.,51.]))
    vis[field]=vis[field]*(1-wood[field,None])+np.array([13,49,25])*wood[field,None]
    vis[G.road]=[173,145,86];vis[G.river]=[34,113,134];vis[glade>.61]=[124,125,55]
    png('downs_woods',vis)
if __name__=='__main__':planning()

