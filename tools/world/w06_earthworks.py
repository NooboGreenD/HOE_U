"""Fitted terrain for the Port branch. Continuous slopes shared by the two tracks.
Leave the whole floodplain clear, blend the depot and approach road into the saddle."""
from w06_spread import *
from west_watershed import Surface,rows,rivers
from scipy.ndimage import gaussian_filter
from collections import defaultdict
a,line=track()
p=dense(line,30)
tracktree=cKDTree(p[:,:2])
river=cKDTree(np.concatenate([dense(local(r),18)[:,:2]for r in rivers if len(r)>1]))
road=dense(local(read('approach.json')['road']),5)
rtree=cKDTree(road[:,:2])
rng=np.random.default_rng(116)
plants=defaultdict(list)
def tile(ix,iy):
    # Shared 2 m grid, including a 12 m halo. Adjacent patches evaluate the same functions.
    x,y=np.meshgrid(np.arange(-12,333,2)+ix,np.arange(-12,333,2)+iy)
    xy=np.stack([x,y],-1)
    if tracktree.query([ix+160,iy+160])[0]>393:return
    g=ground(xy)
    d,j=tracktree.query(xy);water=river.query(xy)[0]
    q,f=rtree.query(xy)
    r=xy-station[:2];u=r@h;w=r@v
    # Toe broadens near the passenger platform. No abrupt crest in the median.
    def fall(d,drop,ratio):
        t=np.clip(d/(ratio*np.maximum(drop,2)),0,1)
        return drop*(1-ease(t))-2*ease((t-.75)*4)
    variation=np.sin(x/17+y/23)*.082+np.sin(y/38-x/56)*.15
    wide=np.exp(-((u-30)/123)**2-((w+24)/113)**2)
    height=p[j,2]-.93
    fill=fall(np.maximum(d-10,0),height-g,2.38+variation+wide*.83)
    # Station terrace signed distance, softened outside the retaining walls.
    court=np.hypot(np.maximum(abs(u-33)-65,0),np.maximum(abs(w+33)-33,0))
    yard=fall(court,-13.02-g,3.54+variation)
    ramp=fall(np.maximum(q-3.5,0),road[f,2]-.57-g,3.61+variation)
    embank=np.maximum.reduce([fill,yard,ramp])
    # Round off the shared toe and the changing crown at the horseshoe.
    z=gaussian_filter(g+embank,1.58,truncate=3)-g
    z=z*(1-ease((12-d)/3))+fill*ease((12-d)/3)
    z=np.minimum(z,height-g-.09+np.maximum(0,d-13)*.32)
    z=np.minimum(z,road[f,2]-g-.27+np.maximum(q-4,0)*.33)
    z=np.minimum(z,-12.62-g+court*.41)
    z=np.minimum(z,np.maximum(-2,water-49)*.31)
    z=np.minimum(z,np.maximum(-2,(np.hypot(x,y)-409)*.28))
    # The -39 m meadow is dry land. Limit the fill by distance to actual water.
    # Smooth fading, with the entire skirt buried at the floodplain boundary.
    z=gaussian_filter(z,.93,truncate=3)
    z=np.where(water<48,-2,z)
    z=np.maximum(-2,z)
    top=g+z
    slope=np.hypot(*np.gradient(top))/2
    weed=ease((d-12)/9)*ease((.8-slope)/.53)
    stain=np.sin(x*.087+y*.061)+.5*np.sin(y*.19+x*.27)+.2*np.sin(x*.57-y*.82)
    color=np.array([112,98,80])+weed[...,None]*[-38,-23,-30]+stain[...,None]*[8,8,6]
    color+=(1-ease((d-10)/4))[...,None]*[-31,-21,-8]
    sl=np.s_[6:-6,6:-6]
    valid=z[sl]>-1.6
    use=(valid[1:,1:]|valid[:-1,1:]|valid[1:,:-1]|valid[:-1,:-1])
    if not use.any():return
    m=Surface();pts=xyz(np.dstack((xy,top)))[sl]
    m.add(pts,color[sl],uv=xy[sl]/4.5)
    tri=m.tri[0][use.ravel().repeat(2)]
    ids,remap=np.unique(tri.ravel(),return_inverse=True)
    m.tri=[remap.reshape(-1,3)];m.buffers=[m.buffers[0][ids]];m.n=len(ids)
    m.write('W06_Talus_%d_%d'%(ix+1920,iy),'Silt')
    assert water[sl].ravel()[ids].min()>43
    # Keep vegetation off both loading gauges, the gate, pavement and steep rock.
    free=(z>.45)&(d>15.8)&(court>6)&(q>7)&(water>54)&(slope<.62)&(np.hypot(x,y)>443)
    free&=(x>=ix)&(x<ix+320)&(y>=iy)&(y<iy+320)
    free&=~((np.hypot(x,y)<568)&((x>38)|(x< -155)))
    for k,prob in [('Thorn',.17),('Scree',.092),('Conifers',.018)]:
        take=free&(rng.random(d.shape)<prob*np.clip(.7+stain,0,1.45))
        if k=='Conifers':take&=(d>24)&(q>14)&(court>12)
        for i,j in zip(*np.where(take)):
            plants[k].append([*xyz([x[i,j],y[i,j],top[i,j]-(.23 if k=='Conifers'else .09)]),rng.uniform(0,360)])
if __name__=='__main__':
    for x in range(-1920,1280,320):
        for y in range(0,2240,320):tile(x,y)
    print('earthworks',len(rows),sum(r['triangles']for r in rows))
    (D/'talus.json').write_text(json.dumps(rows))
    spec={}
    for k,data in plants.items():
        a=np.array(data);a.astype('<f4').tofile(D/(k+'.talus'))
        spec[k]=dict(count=len(a),lo=a[:,:3].min(0).tolist(),hi=a[:,:3].max(0).tolist())
    print([(k,v['count'])for k,v in spec.items()])
    (D/'talusplants.json').write_text(json.dumps(spec))
