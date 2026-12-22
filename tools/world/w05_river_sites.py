"""W05 landmarks on the saved Landscape. Local axes follow the S4 timber bridge and Shard_00."""
import math
from west_watershed import np,ground,west,world,root,json,cKDTree,rivers
from scipy.interpolate import interp1d
p=np.array([550905.,-356441.])
theta=math.radians(18)
ax=np.array([[math.cos(theta),math.sin(theta)],[-math.sin(theta),math.cos(theta)]])
shard=world(*west.SHARDS[0])
rng=np.random.default_rng(88225)
def land(q,offset=0):
    return float(ground((shard+q)[None,:])[0]-offset)
def xy(a,r):return r*np.array([math.cos(a),math.sin(a)])
def veins():
    flows=[]
    for i in range(13):
        a=(i+.13)*math.tau/13
        length=rng.uniform(2850,7130)
        if i in (0,1,12):length=2490
        start=rng.uniform(134,240)
        branch=[]
        for j in range(19):
            u=j/18
            q=xy(a+.098*math.sin(9*u+i)+.22*u*u,300+length*u)
            thick=start*(1-u)**1.39+7
            branch.append([*q,land(q)+thick*.19-12,thick])
        flows.append(branch)
        for j in [5,10]:
            tendril=[branch[j][:3]+[branch[j][3]*.54]]
            for l in range(1,9):
                q=np.array(tendril[-1][:2])+xy(a+(1 if j==5 else -1)*(.35+.47*math.sin(.6*l)),180)
                thick=tendril[0][-1]*(1-l/9)
                tendril.append([*q,land(q)+thick*.39-9,thick])
            flows.append(tendril)
    return flows
river=(np.array(rivers[16])[:,:2]-p)@ax.T
near=np.abs(river[:,0])<30000
line=interp1d(river[near,0],np.array(rivers[16])[near,2])
q=np.arange(-12300,10501,500)
waterline=np.column_stack([q,line(q)+740]).tolist()
trace=veins()
data=dict(shard=shard.tolist(),s4=p.tolist(),veins=trace,water=waterline,ring=[])
for i in range(21):
    if i in [0,1,20]:continue
    pt=xy(math.tau*i/21,2520)
    data['ring'].append([*pt,land(pt),i])
data['shrine_z']=max(land([x,y]) for x in [3090,3860] for y in [-412,412])+36
(root/'w05.json').write_text(json.dumps(data))
print('W05_SHRINE',data['shrine_z'],len(trace),waterline[20])
# New PCG growth on the unoccupied bank and along the verge of the shard clearing.
tree=cKDTree([b[:2] for a in trace for b in a])
layers=[]
for l,count in [('Grove',175),('Reeds',510),('Rushes',1310),('Shrubs',505)]:
    pts=[]
    for i in range(count):
        if i%2 and l!='Reeds':
            angle=rng.uniform(.39,math.tau-.39)
            q=xy(angle,rng.uniform(3190,5700))
            if tree.query(q)[0]<(348 if l=='Grove' else 93):continue
            pp=shard+q
        else:
            x=rng.uniform(-16300,11800)
            y=rng.uniform(1160,2550) if l=='Reeds' else rng.uniform(2110,4020)
            if abs(x)<890 or (y>3380 and -3800<x<820):continue
            pp=p+np.array([x,y])@ax
            h=float(ground(pp[None,:])[0])
            z=float(line(x))
            if not np.isfinite(h):continue
            if l=='Reeds':
                if not -46<h-z<42:continue
            elif h-z<113:continue
        if not any(np.linalg.norm(pp-other[:2])<dict(Grove=521,Reeds=91,Rushes=74,Shrubs=173)[l] for other in pts[-90:]):
            pts.append(np.r_[pp,float(ground(pp[None,:])[0])])
    g=np.array(pts)
    sel=[]
    for i,neighbors in enumerate(cKDTree(g[:,:2]).query_ball_tree(cKDTree(g[:,:2]),dict(Grove=521,Reeds=83,Rushes=79,Shrubs=177)[l])):
        if min(neighbors)==i:sel.append(i)
    g=g[sel]
    assert np.isfinite(g).all() and len(g)>0
    g.astype('<f4').tofile(root/('W05_Sites_'+l+'.pcg'))
    layers.append(dict(layer=l,n=len(g),lo=g.min(0).tolist(),hi=g.max(0).tolist()))
print([l['n'] for l in layers])
(root/'w05_plants.json').write_text(json.dumps(layers,indent=2))
