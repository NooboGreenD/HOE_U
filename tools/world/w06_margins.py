"""W06 low-water shelves and planting beds. Use the actual Landscape triangle diagonal.
Run after west_survey, west_watershed and survey_violet. All dimensions in cm.
"""
from west_watershed import (np,root,grid,region,o,rivers,rail,road,Surface,rows,field,unit,
                            gaussian_filter1d,cKDTree,json,defaultdict,smooth)
folder=root.parent/'Violet'
rng=np.random.default_rng(81462)
pts=defaultdict(list)
def floor(p):
    u=(p-o)/800
    x,y=np.floor(u).astype(int).reshape(-1,2).T
    a,b=(u-np.floor(u)).reshape(-1,2).T
    return ((1-np.maximum(a,b))*grid[y,x]+np.minimum(a,b)*grid[y+1,x+1]
          +np.maximum(0,a-b)*grid[y,x+1]+np.maximum(0,b-a)*grid[y+1,x]).reshape(p.shape[:-1])
sites=json.loads((folder/'sites.json').read_text())
def deck(p,i):
    x,y=((p-np.array(sites['marsh' if i==37 else 'eastbank'][:2]))/100).T
    if i==37:
        lane=np.abs(x+20.8-y*.068)<3.2
        keep=(x<-21)&(x>-81)&(abs(y)<45)
        keep|=(abs(x+18)<4)&(abs(y-46)<9)
    else:
        lane=np.abs(x+30.8+y*.328)<3.2
        keep=(x<-30-y*.328)&(x>-110)&(abs(y)<41)
    jetty=(np.min(abs(y[:,None]-[-19.5,11.3,28.4]),axis=1)<4.8)&(x<0)
    return keep|jetty|(lane&(abs(y)<42))
def river(i):
    path=np.array(rivers[i])
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path[:,:2],axis=0),axis=1))]
    a=np.linspace(0,s[-1],1+int(s[-1]/175))
    p=np.column_stack([np.interp(a,s,v)for v in path.T])
    d=unit(gaussian_filter1d(np.gradient(p[:,:2],axis=0),3,axis=0))
    n=np.c_[-d[:,1],d[:,0]]
    beds=[Surface() for _ in range(3)]
    for hand in [-1,1]:
        v=n*hand
        samples=np.arange(0,3501,50)
        dz=floor(p[:,None,:2]+v[:,None,:]*samples[None,:,None])-p[:,None,2]
        ix=np.argmax(dz>1,axis=1);j=np.arange(len(p))
        edge=50*(ix-1+np.clip((1-dz[j,ix-1])/np.maximum(1,dz[j,ix]-dz[j,ix-1]),0,1))
        outer=p[:,:2]+v*edge[:,None]
        ok=(edge>630)&(edge<2360)&(region(outer)==6)&(p[:,2]>-4475)&(a>2300)&(a<s[-1]-2300)
        for offset in (-700,450,1250):
            ok&=region(outer+offset*v)==6
        ok&=(rail.query(outer)[0]>6800)&(road.query(outer)[0]>2800)
        ok&=np.abs(np.gradient(edge))<111
        # Independent erosion on opposite banks, interrupted by bare gravel and landing places.
        exposure=field(len(a),16)+field(len(a),3)*.52
        bog=np.clip(.54+.56*field(len(a),12)+field(len(a),2)*.27,0,1)
        bend=np.clip(.59+exposure*.38+field(len(a),1.2)*.16,.11,1.2)
        depth=np.minimum(edge*.37,420*bend)
        foot=deck(outer,i)
        ok&=(exposure>-.98)
        usable=np.flatnonzero(ok)
        print('W06_SHORE',i,hand,len(usable),len(a))
        for u in np.split(usable,np.where(np.diff(usable)>1)[0]+1):
            if len(u)<8:continue
            bank=beds[min(2,int(3*u[len(u)//2]/len(p)))]
            fade=np.minimum(1,np.minimum(np.arange(len(u)),np.arange(len(u))[::-1])/3)
            reach=depth[u]*fade*np.where(foot[u],.58,1)
            dist=edge[u,None]-reach[:,None]*[1.16,1,.75,.49,.28,.12,.02,0,0]
            dist+=np.array([-143,-36,37,116,237,366,525,743,995])
            dist[:,4:]+=field(len(u),3)[:,None]*[18,38,81,123,164]
            xy=p[u,None,:2]+v[u,None,:]*dist[...,None]
            h=floor(xy);level=p[u,None,2]
            assert np.isfinite(h).all()
            z=level+[-125,-11,11,30,58,87,117,131,112]
            z+=rng.normal(0,[5,5,4,8,11,12,17,11,6],h.shape)
            z+=bend[u,None]*[0,0,4,14,24,46,51,17,0]
            z=np.maximum(z,h+[0,0,9,16,19,23,20,12,-133])
            z[:,0]=np.minimum(level[:,0]-98,h[:,0]-46)
            z[:,-1]=h[:,-1]-90
            z[foot[u]]=np.minimum(z[foot[u]],h[foot[u]]+14)
            z[[0,-1]]=np.minimum(z[[0,-1]],h[[0,-1]])-65
            # Dark peat, oxidised sediment, washed granite, olive moss.
            dry=np.array([[48,45,43],[57,54,49],[78,70,62],[109,96,79],[124,105,87],[112,99,81],[103,91,67],[104,96,69],[91,82,57]])
            wet=np.array([[38,43,43],[50,47,45],[57,50,42],[70,62,54],[76,68,54],[72,70,48],[77,78,50],[88,84,55],[94,86,57]])
            col=dry+(wet-dry)*bog[u,None,None]
            col*=np.clip(rng.normal(1,.119,z.shape),.72,1.32)[...,None]
            bank.add(np.dstack((xy,z)),col,uv=(xy-xy[0:1,0:1])/356)
            # Sample barycentrically on our new top layer. Suppress reed beds below the approaches.
            for k,low,hi,rate,sink in [('Cobble',1.25,4.7,.74,10),('Shale',1.7,6.6,.28,25),
                  ('Sedge',3.4,7.3,.96,7),('Reed',.94,2.1,.94,10),('Ling',5.2,7.1,.43,11),
                  ('Snag',4.6,6.4,.067,21),('Fruiting',4.1,7.2,.23,7)]:
                prob=rate*(.22+1.19*(bog[u] if k in ('Sedge','Reed','Fruiting','Snag') else 1-bog[u]))
                if k=='Shale':prob*=.42+1.42*bend[u]
                ix=np.flatnonzero((rng.random(len(u))<prob)&(fade==1))
                if not len(ix):continue
                q=rng.uniform(low,hi,len(ix));r=q.astype(int);t=q-r
                b=xy[ix,r]*(1-t[:,None])+xy[ix,r+1]*t[:,None]
                top=z[ix,r]*(1-t)+z[ix,r+1]*t
                sel=~deck(b,i)&(top>=level[ix,0]-(32 if k in ('Reed','Cobble') else 7))
                b=b[sel];ix=ix[sel]
                if not len(b):continue
                angle=np.degrees(np.arctan2(d[u[ix],1],d[u[ix],0]))
                pts[k].append(np.c_[b,np.maximum(top[sel],floor(b))-sink,angle])
    for j,m in enumerate(beds):m.write('W06_Peat_%d_%d'%(i,j),'Peat')
if __name__=='__main__':
    for i in [37,38]:river(i)
    spec={}
    for k,data in pts.items():
        a=np.vstack(data)
        assert np.isfinite(a).all()
        a=a[region(a[:,:2])==6]
        assert min(rail.query(a[:,:2])[0])>5000
        assert min(road.query(a[:,:2])[0])>1500
        a.astype('<f4').tofile(folder/(k+'.fen'))
        spec[k]=dict(count=len(a),lo=a[:,:3].min(0).tolist(),hi=a[:,:3].max(0).tolist())
    print('W06_PCG',[(k,v['count'])for k,v in spec.items()])
    print('W06_BANKS',[(r['name'],r['triangles'])for r in rows])
    (folder/'riparian.json').write_text(json.dumps(spec))
    (folder/'banks.json').write_text(json.dumps(rows))
