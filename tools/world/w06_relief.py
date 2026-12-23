from w06_pass import *
from w06_margins import Surface,rows,region,deck,floor,rivers,rail,road
from scipy.ndimage import gaussian_filter,gaussian_filter1d
rng=np.random.default_rng(7633)
plants={'Tussock':[],'Gravel':[],'Blackthorn':[]}
def bends(i):
    path=np.array(rivers[i]);s=lengths(path);t=np.arange(0,s[-1],156.)
    p=np.column_stack([np.interp(t,s,v) for v in path.T])
    n=left(unit(gaussian_filter1d(np.gradient(p[:,:2],axis=0),3,axis=0)))
    phi=np.cumsum(.045+.027*np.sin(t/11270)+.007*np.cos(t/5322))
    osc=np.sin(phi)+.23*np.sin(2.6*phi)+.11*np.sin(t/900)
    beds=[Surface(),Surface()]
    for side in (-1,1):
        v=n*side
        dz=floor(p[:,None,:2]+v[:,None,:]*np.arange(0,2551,50)[None,:,None])-p[:,None,2]
        edge=gaussian_filter1d(np.argmax(dz>0,axis=1)*50.,2)
        reach=np.minimum(edge*.87,1110)*np.clip(.26+.78*side*osc,0,1)
        ok=(edge>780)&(edge<2220)&(reach>160)&(p[:,2]>-4470)&(t>3000)&(t<s[-1]-3400)
        for d in (0,1500):
            q=p[:,:2]+v*d
            ok&=(region(q)==6)&~deck(q,i)&(rail.query(q)[0]>5900)&(road.query(q)[0]>2100)
        j=np.flatnonzero(ok)
        print('BENDS',i,side,len(j))
        for a in np.split(j,np.where(np.diff(j)>1)[0]+1):
            if len(a)<12:continue
            f=ease(np.minimum(np.arange(len(a)),np.arange(len(a))[::-1])/6)
            w=reach[a]*f
            dist=edge[a,None]-w[:,None]*[1.08,1,.91,.72,.48,.21,0,0]+[-84,0,29,46,74,97,145,478]
            xy=p[a,None,:2]+v[a,None,:]*dist[...,None]
            h=floor(xy);z=p[a,None,2]+[-102,-6,9,24,44,61,72,48]+rng.normal(0,4,h.shape)
            z+=w[:,None]*[0,0,0,.013,.025,.038,.053,0]
            z[:,-1]=h[:,-1]-74;z[[0,-1]]=np.minimum(z[[0,-1]],h[[0,-1]])-65
            col=np.array([[45,43,42],[54,48,42],[89,76,62],[116,100,81],[121,106,82],[93,85,57],[76,77,49],[76,65,56]])*rng.uniform(.77,1.18,(*h.shape,1))
            beds[int(a[0]>=len(t)/2)].add(np.dstack((xy,z)),col,uv=(xy-xy[0,0])/320)
            for k,lo,hi,prob in [('Tussock',2,5,.79),('Gravel',1,4,.76),('Blackthorn',4,6,.22)]:
                for r in np.flatnonzero((w>480)&(rng.random(len(a))<prob)):
                    j=rng.integers(lo,hi);b=rng.random()
                    pos=(1-b)*xy[r,j]+b*xy[r,j+1]
                    plants[k].append([*pos,z[r,j]*(1-b)+z[r,j+1]*b-6,rng.uniform(0,360)])
    for j,m in enumerate(beds):
        if m.n:m.write('W06_Scroll%d_%d'%(i,j),'Silt')
def massif():
    # Irregular ridges broken at the high road. Hold the railway and sea lanes clear.
    a,r=np.meshgrid(np.linspace(-9,181,701),np.linspace(0,1,69),indexing='ij')
    def detail(u,v):
        b=gaussian_filter(rng.normal(size=r.shape),(u,v));return b/b.std()
    d=np.radians(a)
    inner=433+7*np.sin(d*7)+4*np.sin(d*11+.34)
    rad=inner+(558+10*np.sin(6*d)-inner)*r
    xy=np.stack([rad*np.cos(d),rad*np.sin(d)],-1)
    bot=ground(xy)
    slope=np.maximum(0,1-abs(2*r-1+.20*np.sin(d*19)+.085*detail(6,7)))
    block=70+27*detail(21,19)+17*detail(7,14)+9*detail(2,7)
    relief=gaussian_filter(np.maximum(17,block)*slope**.74,(5.4,4.7))*.68+detail(2,4)*2+detail(.6,1)*.84
    fade=ease(np.minimum(r,1-r)*9)*ease(np.minimum(a+9,181-a)/9)*ease(np.maximum(87-a,a-106)/8)
    z=bot+fade*(np.maximum(0,relief)+3)-2.5
    grade=np.hypot(*np.gradient(z))/2
    moss=np.clip((1-grade)*.85+.22*detail(4,4)-relief/100,0,1)
    col=np.array([103,98,94])+moss[...,None]*[-38,-26,-46]
    col*=np.clip(.98+.14*detail(2,3)+.09*np.sin(z*1.25+xy[...,0]*.15)+.09*detail(.6,.7),.57,1.34)[...,None]
    mesh=Surface();mesh.add(xyz(np.dstack((xy,z))),col,uv=np.stack([a*8,r*153+z*.48],-1)/5)
    mesh.write('W06_HarbourSpurs','Silt')
    # Place PCG on the upper surface, including the shoulders behind the wall.
    approach=read('approach.json')
    from scipy.spatial import cKDTree
    clear=cKDTree(local(approach['road'])[:,:2])
    depot=local(approach['station'])[:2]
    lush=detail(11,7)
    for k,take,sink in [('Conifers',.084,.52),('Thorn',.147,.18),('Scree',.115,.32)]:
        pick=(grade<(.8 if k!='Scree' else 1.65))&(z>-44)&(fade>.01)&(rng.random(r.shape)<take*np.clip(1+lush,0,2))
        for i,j in zip(*np.where(pick)):
            if clear.query(xy[i,j])[0]<14 or np.linalg.norm(xy[i,j]-depot)<107:continue
            plants[k].append([*xyz([*xy[i,j],z[i,j]-sink]),rng.random()*360])
    for cx,cy in [(-167,479),(-87,521),(-36,515),(21,471),(40,528),(-67,445),(-117,451),(-150,538),(-38,390),(61,383),(-187,349),(206,329),(310,240),(-373,100)]:
        for i in range(110):
            pt=rng.normal([cx,cy],[14,11])
            r0=np.linalg.norm(pt)
            if clear.query(pt)[0]<12 or np.linalg.norm(pt-depot)<98:continue
            if r0<379 or 398<r0<431 or r0>552:continue
            if r0>=431 and not (88<np.degrees(np.arctan2(pt[1],pt[0]))<105.8):continue
            k='Conifers' if i<18 else 'Thorn'
            plants[k].append([*xyz([*pt,ground(pt[None,:])[0]-(.31 if i<18 else .08)]),rng.random()*360])
    print('PEAK',z.max())
if __name__=='__main__':
    bends(37);bends(38)
    spec={}
    for k,data in plants.items():
        a=np.array(data);a.astype('<f4').tofile(D/(k+'.scroll'))
        spec[k]=dict(count=len(a),lo=a[:,:3].min(0).tolist(),hi=a[:,:3].max(0).tolist())
    print([(k,v['count'])for k,v in spec.items()])
    (D/'meanderplants.json').write_text(json.dumps(spec))
    (D/'relief.json').write_text(json.dumps(rows))
    rows.clear()
    plants={'Conifers':[],'Thorn':[],'Scree':[]}
    massif()
    spec={}
    for k,data in plants.items():
        a=np.array(data);a.astype('<f4').tofile(D/(k+'.scroll'))
        spec[k]=dict(count=len(a),lo=a[:,:3].min(0).tolist(),hi=a[:,:3].max(0).tolist())
    print([(k,v['count'])for k,v in spec.items()])
    (D/'spurs.json').write_text(json.dumps(rows))
    (D/'foothill.json').write_text(json.dumps(spec))
