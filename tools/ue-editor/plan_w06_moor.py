"""Plan outdoor routes and plant clearances at actual model scale. W06 west only."""
from plan_w06_fen import *
from shapely.affinity import translate,scale,rotate
def read(k):return json.loads((src/(k+'.json')).read_text())
def store(k,data):(src/(k+'.json')).write_text(json.dumps(data,separators=(',',':')))
def rounded(P):
    line=[P[0]]
    for a,b,c in zip(P,P[1:],P[2:]):
        for t in (0,.25,.5,.75,1):
            line.append(tuple(y+.32*((x-y)*(1-t)**2+(z-y)*t*t) for x,y,z in zip(a,b,c)))
    return g.LineString(line+[P[-1]])
def sample(line,length=.66):
    n=ceil(line.length/length)
    return [line.interpolate(i/n,normalized=True).coords[0]for i in range(n+1)]
def side(pts,i):
    a=pts[max(0,i-1)];b=pts[min(len(pts)-1,i+1)]
    t=atan2(b[1]-a[1],b[0]-a[0])
    return -sin(t),cos(t)
def land(k,x,y):
    if k=='synod':return (ground(*xy(k,x,y))-height(k,0,0))*.01
    return (height(k,x,y)-height(k,0,0))*.01
def road(k,pts,w,grade,sink=.113):
    beds=[]
    for i,(x,y)in enumerate(pts):
        u,v=side(pts,i)
        beds.append(max(land(k,x+s*w*u,y+s*w*v) for s in [-1,0,1])+sink)
    along=np.r_[0,np.cumsum([dist(a,b) for a,b in zip(pts,pts[1:])])]
    bed=np.max(np.array(beds)[:,None]-grade*abs(along[:,None]-along[None,:]),axis=0)
    bed=np.convolve(np.pad(bed,3,'edge'),np.ones(7)/7,'valid')+.031
    print(k,'len,fill',round(along[-1],1),round(max(bed-beds),2))
    shape=[];path=[]
    for i,(x,y)in enumerate(pts):
        u,v=side(pts,i);row=[];z=bed[i]
        path.append([x,y,z])
        for r in [-1.46,-1.,-.66,-.32,.32,.66,1.,1.46]:
            a=x+r*w*u*(1+.04*sin(.14*i));b=y+r*w*v*(1+.04*sin(.14*i))
            t=z-.028*abs(r)-(.019 if abs(r)==.66 else 0)
            if abs(r)>1.12:t=min(z-.11,land(k,a,b)-.15)
            row.append([a,b,t])
        shape.append(row)
    return {'path':path,'mesh':shape}
town=(-513.25,-108.16)
# Use the actual terminus of the cart track rather than a marker.
A,B=sites['synod'][:2]
roads=[g.LineString([((i-A)/100,(j-B)/100) for i,j,*_ in p])for p in routes['roads']if len(p)>1]
p=min(roads,key=lambda r:r.distance(g.Point(0,0)))
town=p.interpolate(p.project(g.Point(0,0))).coords[0]
entry=sample(rounded([town,(-494,-101),(-473,-92),(-450,-76),(-418,-66),(-390,-61),(-354,-48),(-318,-41),(-298,-31),(-258,-26),(-230,-17),(-207,-6),(-179,-2),(-149,-4),(-123,4),(-107,18),(-77,24),(-58,27),(-33,38),(-13,40),(-5,37),(-1,32),(0,26),(0,15),(0,11.55)]))
pilgrim=road('synod',entry,1.34,.154,.084)
aisle=sample(rounded([(0,11.56),(3.8,11.07),(7.7,8.73),(10.05,5.63),(10.55,2.4),(9.46,.01),(8.03,-2.36)]),.37)
approach=road('synod',aisle,1.19,.166,.089)
# Entry from the drying shed through the existing gap in the dry wall and out to the fold.
croft=sample(rounded([(-11.13,-4.05),(-10.83,-2.46),(-8.47,-1.34),(-4.42,1.59),(-3.17,5.42),(-1.61,8.73),(2.14,10.01),(7.6,10.46),(11.74,13.43),(16.53,15.77),(20.13,18.43),(21.64,23.14)]),.45)
wax=road('heath',croft,.961,.192)
bees=sample(rounded([(-6.34,.19),(-3.67,-2.37),(-2.87,-6.42),(-.56,-9.6),(5,-9.56),(11.35,-9.33),(14.79,-9.12)]),.415)
bee=road('heath',bees,.863,.185)
# Join the hive spur to the sloping crown of the main path. Its crossfall
# at the turnout is greater than the grade along the outgoing spur.
def fit_turnout(x,y,z):
    a,b=croft[12],croft[23]
    d=dist(a,b)
    tx,ty=(b[0]-a[0])/d,(b[1]-a[1])/d
    along=(x-bees[0][0])*tx+(y-bees[0][1])*ty
    away=(x-bees[0][0])*ty-(y-bees[0][1])*tx
    ramp=max(0,min(1,(away-.93)/2.54))
    ramp=ramp*ramp*(3-2*ramp)
    z0=wax['path'][min(range(len(croft)),key=lambda i:dist(croft[i],bees[0]))][2]
    target=z0-.149*along-.018-.022*min(1,abs(away))
    return target+(z-target)*ramp
for p,row in zip(bee['path'][:11],bee['mesh'][:11]):
    p[2]=fit_turnout(*p)
    for j,v in enumerate(row):
        z=fit_turnout(*v)
        if j in (0,7):z=min(z,v[2])
        v[2]=z
wall=[]
for j in range(91):
    x=(j-45)*1.12;y=5*sin(j*.1)+10
    wall.append([x,y,land('heath',x,y)])
store('moor_paths',dict(pilgrim=pilgrim,aisle=approach,croft=wax,bees=bee,wall=wall))
def pathbuf(p,w):return g.LineString([a[:2]for a in p]).buffer(w)
def oval(x,y,r):return g.Point(x,y).buffer(r)
def ob(x,y,w,d,t):return rotate(g.box(x-w/2,y-d/2,x+w/2,y+d/2),t,origin=(x,y))
masks={}
masks['synod']=g.union_all([pathbuf(entry,2.05),pathbuf(aisle,1.8),oval(0,0,8.19),oval(0,0,22.07).difference(oval(0,0,15.36)),oval(11.94,-8.41,5.37),ob(8.42,-3.56,5.8,3.8,36)])
masks['heath']=g.union_all([pathbuf(croft,1.52),pathbuf(bees,1.38),ob(-11.8,-9.33,10.5,9.3,-6),ob(-11.44,-4.73,3.5,2.92,-6),g.box(-22,-9,-18,-.44),g.box(-26,-22,19,-16.31),pathbuf(wall[:40],.75),pathbuf(wall[45:],.79),oval(22,25,5.32)]+[oval(2.34+i*1.9,-6.36+sin(i*.79)*.71,1.08) for i in range(6)]+[oval(.92+i*2.07,-13.01+cos(i*.9)*.78,1.12) for i in range(6)])
cape=read('bends_walk');fold=read('bends_site')
masks['cape']=g.union_all([pathbuf(cape['trail'],1.96),pathbuf(cape['foot'],1.29),pathbuf(cape['bridge'],2.79),pathbuf(read('cape_stair'),1.66),g.box(-22.8,-29,7.61,5.53),g.box(6.81,-29,27,-7),pathbuf([(26,-10),(37,-23)],2.14),oval(37,-23,4.76),ob(22,2,9.21,7.77,28),ob(19.37,7.06,2.91,4.6,28),g.box(28,1.2,31,6.1),oval(-43,-52,5.37)]+[pathbuf(p,.58)for p in fold['fence']]+[oval(x,y,.76)for x,y,*_ in fold['sheep']])
masks['weigh']=g.union_all([ob(3,-3,17.1,17.1,-53),ob(20,0,6.85,18.02,51),pathbuf([(-16,-44),(12,-9),(44,30)],6)])
def toll_works():
    local=g.union_all([g.box(-55,-2.16,49,2.16),g.box(8.7,-8.2,21.2,8.2),
        g.box(10.47,-13.7,18.88,11.21),g.box(-25.5,16.5,-19.8,22.58),
        g.box(-55.2,14.4,-46.8,23.24),g.box(7.05,14.4,15.46,23.24),
        pathbuf([(-53.82,3.54),(-51,16.08)],2.31),pathbuf([(14.07,3.54),(11.25,16.08)],2.31)])
    return translate(rotate(local,52,origin=(0,0)),19.7,.4)
masks['weigh']=g.union_all([masks['weigh'],toll_works()])
origin={k:sites[k][:2]for k in ['synod','heath','weigh']}
origin['cape']=(-1356000,617600)
sizes=read('moor_sizes')
radii={k:hypot(*[max(abs(x),abs(y))for x,y in zip(lo[:2],hi[:2])])/100 for k,(lo,hi) in sizes.items()}
radius=dict(Heather=3.58,Shingle=2.27,Blackthorn=3.11,Blossom=1.53,Oaks=13.54,Firs=4.64,Lichen=2.27,Nectar=1.53,Thorn=3.11,Tufts=1.53,Sward=2.27,Windbreak=13.54)
def blocked(k,x,y,r):
    a,b,c,d=masks[k].bounds
    if not(a-r-.16<x<c+r+.16 and b-r-.16<y<d+r+.16):return False
    return masks[k].distance(g.Point(x,y))<r+.14
def replant():
    for srcname in ['wild_hills','wild_honey','bends_seeds']:
        out={};removed={}
        for kind,values in read(srcname).items():
            out[kind]=[]
            for idx,(X,Y,Z,t,s) in enumerate(values):
                for k,(A,B) in origin.items():
                    if blocked(k,(X-A)/100,(Y-B)/100,radius[kind]*s):
                        removed[k]=removed.get(k,0)+1;break
                else:out[kind].append([X,Y,Z,t,s,idx])
        store('weeded_'+srcname,out)
        print(srcname,removed)
def trunk_clearance(k,model,x,y):
    # A distant oak patch contains sixteen trees. Distinguish the canopy
    # extending over a road from stems penetrating the ground surface.
    if k!='weigh' or model!='SM_West_OakMid_A' or not (src/'moor_oakmid.json').exists():return None
    patch=read('moor_oakmid')
    if 'pivot' not in patch or dist(patch['pivot'],[x,y])>.01:return None
    hull=g.MultiPoint([p[:2]for p in patch['OakBark']]).convex_hull
    return masks[k].distance(hull)
def test():
    for k in masks:
        hits=[]
        for key,rows in read('moor_flora_'+k).items():
            label,model=key.split('__',1)
            if model not in radii:continue
            for x,y,z,s,t,f in rows:
                if blocked(k,x,y,radii[model]*max(s,t)):
                    gap=trunk_clearance(k,model,x,y)
                    if gap is not None and gap>.14:
                        print('Oak trunk clearance',round(gap,2))
                        continue
                    hits.append((label,model,x,y))
        print(k,'intersections',len(hits),hits[:1])
        store('moor_hits_'+k,hits)
if __name__=='__main__':replant();test()

