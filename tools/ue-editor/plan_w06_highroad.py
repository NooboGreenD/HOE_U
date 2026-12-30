"""Cross-country rights of way, on the western W06 land surface."""
from plan_w06_network import *
d=read('way_beds')
def front():
    roads0={}
    for i,ln in roads.items():
        if i==34:continue
        n=ceil(ln.length/280)
        p=np.array(g.get_coordinates(g.line_interpolate_point(ln,np.linspace(0,1,n+1),normalized=True)))
        w={25:3.76,26:2.16,27:3.11,28:2.18,29:2.64,30:3.61,31:2.06,32:1.75,33:2.24}[i]
        reserved=np.zeros(n+1,dtype=bool)
        for k,r in d.items():
            if k.startswith('Cross'+str(i)+'_')or k=='Slip'and i==30:
                lo,hi=sorted([ln.project(g.Point(v[:2]))for v in [r['path'][0],r['path'][-1]]])
                reserved|=(np.arange(n+1)*ln.length/n>lo+122)&(np.arange(n+1)*ln.length/n<hi-122)
        for k,rad in [('weigh',6800),('ford',18600)]:
            reserved|=np.linalg.norm(p-np.array(sites[k][:2]),axis=1)<rad
        if i==29:reserved|=np.arange(n+1)*ln.length/n<7980
        # The terrain survey ignores areas already occupied by bridges.
        roads0[str(i)]=dict(xy=p.round(2).tolist(),width=w,skip=np.flatnonzero(reserved).tolist())
    write('way_primary',roads0)
def plant():
    rng=np.random.default_rng(128592)
    seeds=defaultdict(list)
    # Heath grows in sheltered hummocks broken up by patches of loose shale.
    ok=G.ridge&G.safe&~G.works&~G.road&~G.river&(grad<.39)&(z>h0+195)
    j,i=np.nonzero(ok)
    cells=rng.choice(len(i),min(len(i),2120),replace=False)
    for k in cells:
        x=X[j[k],i[k]];y=Y[j[k],i[k]]
        if sin(x/9833+y/6571)+sin(y/4391-x/7811)<-.56:continue
        ph=rng.random()*pi;size=rng.uniform(.65,1.37)
        for n in range(rng.integers(6,19)):
            a=rng.normal()*1654*size;b=rng.normal()*654*size
            kind=rng.choice(['Heather','Pine','Thorn','Shale','Ling'],p=[.32,.058,.15,.13,.342])
            scale=rng.uniform(.52,1.03)*size
            seeds[kind].append([round(x+cos(ph)*a-sin(ph)*b,2),round(y+sin(ph)*a+cos(ph)*b,2),round(rng.random()*360,2),round(scale,3),1])
    # Woods stay back at the crossings, but wet rushes, broken rock and thorns
    # follow the edge of water and patches of grit beside the way.
    for k,r in d.items():
        if k.startswith('Link')or k in ['Ford','Slip','Bluff']:continue
        path=np.array(r['path'])
        for j in range(1,len(path)-1):
            if rng.random()>.175:continue
            if 'span'in r and r['span'][0]+3<j<r['span'][1]-3:continue
            side=rng.choice([-1,1]);a,b=path[j+1,:2]-path[j-1,:2]
            ph=atan2(b,a)
            offset=rng.uniform(200,1580)+r['width']*100
            for n in range(rng.integers(3,14)):
                u=rng.normal()*485;v=side*offset+rng.normal()*156
                x,y=path[j,:2]+[cos(ph)*u-sin(ph)*v,sin(ph)*u+cos(ph)*v]
                i0,j0=index(x,y)
                if G.rail[j0,i0] or not on[j0,i0]or G.road[j0,i0] and g.Point(x,y).distance(g.MultiLineString(list(roads.values())))<700:continue
                kind=rng.choice(['Heather','Thorn','Shale','Ling','Rush'],p=[.13,.14,.24,.14,.35] if G.river[j0,i0]else [.21,.15,.17,.47,0])
                seeds[kind].append([round(x,2),round(y,2),round(rng.random()*360,2),round(rng.uniform(.48,1.02),3),0])
    write('way_native',seeds);print({k:len(v)for k,v in seeds.items()})
if __name__=='__main__':front();plant()

