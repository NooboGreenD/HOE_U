"""Height-aware PCG inclusion and succession masks, on the W06 side only."""
from plan_w06_roves import *
def plan():
    areas=zone[ry[:,None],rx[None,:]]
    rng=np.random.default_rng(216041)
    x=(X-A)/100.;y=(Y-B)/100.
    # Drape fine grasses only on land. No urban or track cells may enter the candidate grid.
    forbidden=~G.safe|G.rail|(areas!=2)|(z< -4220)|(grad>.46)
    waterlines=g.union_all([v.buffer(1960)for v in water.values()]+[g.LineString([p[:2]for p in read('wild_delta')[k]]).buffer(2830) for k in ('fork','sea')])
    obstacles=[g.LineString([p[:2]for p in v['path']]).buffer(v['width']*100+215)for v in lanes().values()]
    obstacles+=[g.LineString([xy(k,*p[:2])for p in read('moor_paths')[tag]['path']]).buffer(707)for k,tag in [('heath','croft'),('synod','pilgrim')]]
    obstacles.append(g.LineString([(-1356000+100*u,617600+100*v)for u,v,*_ in read('bends_walk')['trail']]).buffer(751))
    for k,(a,b,*_) in read('way_posts').items():obstacles.append(g.Point(a,b).buffer(425))
    for k,v in read('way_places').items():
        if k.startswith(('Q1','Z09','Z12','Z11')):obstacles.append(g.Point(*v[1:3]).buffer(710))
    for v in read('downs_bands').values():
        for a,b,*_ in v:obstacles.append(g.Point(a,b).buffer(1875))
    for k,r in [('harbour',138000),('marsh',16000),('eastbank',16200),('weigh',13700),('ford',29100),('heath',10100),('synod',10500),('bluff',13500),('cove',27600),('ruins',8400)]:
        obstacles.append(g.Point(*sites[k][:2]).buffer(r))
    obstacles.append(g.Point(-1356000,617600).buffer(15620))
    hazards=g.union_all(obstacles+[waterlines]);g.prepare(hazards)
    blocked=g.contains_xy(hazards,X,Y)
    forbidden|=blocked|(G.works & ~((X<-1290000)&(Y>602000)&(Y<647000)))|(G.road&(Y<508000))
    # Coarse mask cells cover 24 m. Allow a full diagonal plus a safety margin
    # to account for the discrete biome lookup and offset of a plant's blades.
    away=distance_field(forbidden,5)
    valid=(away>3.32)&~forbidden
    bound5=distance_field(areas==1,55)*8
    bound4=distance_field(areas==3,55)*8
    wet=ss((117-distance_field(G.river,15)*8)/131)
    sy,sx=np.gradient(z,800)
    n1=noise(.821*x+.568*y,-.568*x+.821*y,113,313,45)
    n2=noise(x,y,59,140)
    n3=noise(x,y,19,709)
    rough=noise(x,y,384,701,216)
    t5=ss((391+rough*79+n2*66+n1*59-bound5)/348)
    t4=ss((389+n1*84+n2*79-bound4)/351)
    wind=ss((.17+sx*.7-sy*.89+.093*rough)/.35)
    roots=np.zeros_like(z)
    for layer in ('rove_valid_Bower','downs_safe_Canopy'):
        for rows in read(layer).values():
            pts=np.asarray(rows)
            i,j=index(*pts[:,:2].T);np.add.at(roots,(j,i),1.)
    shade=np.clip(average(roots,5)*4.5,0,1)
    density=ss(.44+.268*n1+.254*n2+.153*n3+.175*(1-wind)+.081*rough-.58*grad)
    seam=(t5>.11)&(t5+.41*n3+.24*n1>.27)
    meadow=(t4>.08)&(t4+.35*n3>.24)
    brook=(wet>.1)&(wet+.24*n3+.13*n2>.43)
    wood=shade+.099*n3+.104*n1>.21
    tor=(((grad>.125)|(z>1180))&(wind+n2*.32>.21))|((n1+n3*.34)>.48)
    mix=np.where(wood,2,np.where(tor,3,1))
    mix[brook]=6;mix[seam]=4;mix[meadow]=5
    mix[~valid]=0
    # A second static layer runs out past the camera-dependent grass. Place
    # compact, irregular islands instead of painting a continuous fringe.
    shade5=(.55+.45*n1)*t5
    h=ss((n1*.54+n2*.36+.19*n3+.1)/.67)
    edgechance=.29*t5+.086*t4
    sheltered=1-.71*wind
    flora={}
    occupied=roots>0
    def emit(k,f,scale,tree=False):
        ok=(away>=2.33)&~forbidden&(rng.random(z.shape)<f)
        if tree:ok&=~occupied&(grad<.298);occupied[ok]=True
        j,i=np.nonzero(ok)
        n=len(i)
        data=np.column_stack([X[j,i]+rng.uniform(-354,354,n),Y[j,i]+rng.uniform(-354,354,n),rng.uniform(-175,175,n),rng.uniform(*scale,n)])
        flora[k]=data.round(3).tolist()
    emit('Larch',t5**1.4*(.075+.437*h)*(.36+.77*sheltered)*(1-.79*shade),(.54,1.08),True)
    emit('Skirt',t5*.151*(.310+.72*density)+t4*.123*h+.017*h*tor,(.35,.86),True)
    emit('Pasture',t4*.239*h*(1-.82*shade),(.54,1.04),True)
    emit('Crofters',.127*h*sheltered*tor+.041*tor*density+.088*t5*h+.18*t4*h,(.63,1.35))
    emit('Bank',.238*density*tor+.174*h*seam+.098*h*meadow+.045*shade,(.67,1.23))
    emit('Stone',ss((grad-.112)/.239)*(.014+.075*h)*wind,(.43,1.37))
    write('edge_stands',flora)
    # Provide a local runtime biome map via the project's Landscape grid.
    # Unused padding up to the world origin is empty and compresses away.
    ox=int((A-x0)/800);oy=int((B-y0)/800);up=3
    a,b=(-ox)%up,(-oy)%up
    u0=(ox+a)//up;v0=(oy+b)//up
    types=mix[b::up,a::up].astype('u1')
    forest=(np.clip(.173+.31*density+.066*n3+.1*shade,.054,.73)*255).astype('u1')[b::up,a::up]
    forest[types==0]=0
    w=u0+types.shape[1]+1;h0=v0+types.shape[0]+1
    write('edge_grid',dict(ox=x0,oy=y0,cx=w,cy=h0,i=u0,j=v0,w=types.shape[1],h=types.shape[0],step=step,upsample=up))
    types.tofile(src/'edge_grid.bin');forest.tofile(src/'edge_moisture.bin')
    print('cells',np.bincount(types.ravel()),'km2',np.count_nonzero(types)*.000576,'surface',w,h0)
    print('stands',{k:len(v)for k,v in flora.items()})
    for x1,y1 in [(-699250,728250),(-983250,698250),(-749000,553000),(-735000,564000),(-669750,745750)]:
        t=cell([x1,y1]);print(x1,y1,'clear',round(away[t],1),'class',mix[t])
    print('rail guard',int((G.rail & (X>-990000) & (X<-523000)&(Y>=490000)&(Y<650000)).sum()))
    assert not np.any((mix>0)&(~G.safe|G.rail))
    pic=np.array([[45,48,38],[181,137,86],[78,101,48],[169,101,119],[164,84,38],[163,183,91],[59,116,109]])[mix]
    pic[~on]=[14,31,37];pic[G.rail&on]=[55,55,53];pic[G.river&~on]=[21,55,75]
    png('downs_edgeMask',pic[40::2,::2])
if __name__=='__main__':plan()
