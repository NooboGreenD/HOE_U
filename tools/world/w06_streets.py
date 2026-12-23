from w06_pass import *
import sys
sys.path.insert(0,str(D.parents[2]/'tools/ue-editor'))
from violet_sites import height
rng=np.random.default_rng(8561)
actors=read('actors.json');guild=read('guild.json')['records'];arms=read('finish.json');wards=read('wards.json')
moves={}
def together(names,old,new,delta):
    t=np.radians(delta);rot=np.array([[np.cos(t),-np.sin(t),0],[np.sin(t),np.cos(t),0],[0,0,1]])
    for k in names:
        if k in actors:p,y=actors[k]['pos'],actors[k]['yaw']
        else:_,p,y,_=(guild|arms|wards)[k]
        moves[k]=[p,(rot@(np.array(p)-old)+new).tolist(),y+delta]
def rad(k):
    return 5.1 if 'Cabin' in k else 6.6 if 'House' in k else 9.6 if 'Izba'in k else 12
occupied={k:local(v['pos'])[:2]for k,v in actors.items()if k.startswith('L1_')and 'pos'in v and 'Room'not in k}
streets=[]
def polar(r,a):return np.array([math.cos(math.radians(a)),math.sin(math.radians(a))])*r
targets=[]
for a in [56,161]:
    lane=[polar(r,a+b)for r,b in [(287,0),(305,.6),(323,-.3),(348,.7),(368,0)]]
    streets.append((np.array(lane)*[1,-1]).tolist())
    for r,side,b in [(305,-1,.6),(313,1,.2),(328,-1,-.2),(339,1,.5),(354,-1,.4),(362,1,.2)]:
        q=polar(r,a+b);p=q+polar(rng.uniform(9.4,12.1),a+side*90)
        targets.append((p,-math.degrees(math.atan2(*(q-p)[::-1]))+rng.uniform(-13,13)))
streets.append([list(polar(287,a)*[1,-1])for a in range(47,58,2)])
streets.append([list(polar(287,a)*[1,-1])for a in range(145,162,2)])
keys=sorted(k for k in occupied if k.startswith(('L1_Cabin_','L1_House_','L1_IzbaShut_')) and 'W06_OldRoof_'+k[3:]in guild)
rng.shuffle(keys)
for k in keys:
    pos=actors[k]['pos'];x,y,h=local(pos);r=math.hypot(x,y);t=math.degrees(math.atan2(y,x))
    if targets and 'Cabin'in k:
        v,yaw=targets.pop()
        h=height('harbour',v[0],-v[1])/100
        delta=yaw-actors[k]['yaw']
    else:
        def score(v):return min(np.linalg.norm(v-p)-rad(k)-rad(j) for j,p in occupied.items()if j!=k)
        limit=min(-.7,score(occupied[k])+.36)
        for _ in range(40):
            v=polar(r+rng.uniform(-2.2,5.3),t+rng.uniform(-1.38,1.38))
            if min(abs(v@polar(1,w+90))for w in (45,90,135))<rad(k)+2.4:continue
            if score(v)>limit:break
        else:continue
        delta=rng.choice([-1,1])*rng.uniform(6,27 if rad(k)<8 else 14)
    occupied[k]=v
    together([k,'W06_OldRoof_'+k[3:]],pos,xyz([*v,h]),delta)
for k,(n,p,y,solid)in wards.items():
    if 'Merchant' not in k:continue
    index=k[-3:];u=int(index[-1]);j=int(index[0])
    angle=wards['W06_UpperStreet'+str(j)][2]
    off=rng.uniform(-371,315)if u>=4 else rng.uniform(-132,271)
    new=np.array(p)+np.r_[polar(off,angle+90),0]
    group=[k,'W06_Trade_'+index]
    if 'W06_Arms_'+index in arms:group+=['W06_Arms_'+index]
    together(group,p,new,rng.uniform(-9,9))
print('HOMES',len(keys),len(moves),len(targets))
(D/'streets.json').write_text(json.dumps(dict(moves=moves,streets=streets)))
