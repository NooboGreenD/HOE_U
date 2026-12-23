"""One surveyed four-rail route per west berth. Apply only on the matching saved network."""
import sys,json,math
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,current,read,dirty,commit,actors,tag
s=src.parent/'ET40'
art='/Game/HOE/Art/ET20/SM_ET20_'
def xyz(p):return [p.x,p.y,p.z]
def distance(p,row):
    best=1.e30
    for a,b in zip(row['points'],row['points'][1:]):
        v=[y-x for x,y in zip(a,b)]
        dot=sum((z-x)*y for z,x,y in zip(p,a,v))
        t=min(1.,max(0.,dot/max(1.,sum(x*x for x in v))))
        best=min(best,math.dist(p,[x+y*t for x,y in zip(a,v)]))
    return best
def data(lines):
    for line in lines:
        yield dict(section=line.get_editor_property('section'),next_section=line.get_editor_property('next_section'),title=line.get_editor_property('title'),points=[xyz(p) for p in line.get_editor_property('points')])
def equal(a,b):
    if len(a)!=len(b):return False
    for x,y in zip(a,b):
        if any(x[k]!=y[k] for k in ('section','next_section','title')):return False
        if len(x['points'])!=len(y['points']) or max(map(math.dist,x['points'],y['points']))>.05:return False
    return True
def run():
    before=dirty()
    raw=read(s/'west.json')['lines']
    new=read(s/'west20.json')
    mats={n:u.load_asset(art+n) for n in read(s/'et20.json')}
    assert len(mats)==26 and all(mats.values())
    cur=current({'Station_home','RailNetwork_West','W05_FootCrossing','W05_Waymarks'})
    net=cur['RailNetwork_West']
    crossing=cur['W05_FootCrossing']
    assert crossing.actor_has_tag(tag)
    lines=list(data(net.get_editor_property('lines')))
    assert equal(lines,raw) or equal(lines,new),'Route has changed since survey'
    assert all(r['section']<200 and r['next_section']<200 for r in lines)
    stations={}
    for n,a in cur.items():
        if isinstance(a,u.HoeStationHub) and n.startswith('Station_'):
            p=xyz(a.get_actor_transform().transform_location(u.Vector(-2000,1185,0)))
            d,idx=min((distance(p,l),i) for i,l in enumerate(new) if l.get('berth'))
            print('ET20_DOCK',n,idx,round(d,1))
            if d<125:stations[n]=(a,idx)
    assert 'Station_home' in stations and len(set(k for a,k in stations.values()))==11,len(stations)
    pending=[]
    assert all(a.get_package().get_path_name() not in before for a in [net,crossing]+[v[0] for v in stations.values()])
    if not equal(lines,new):
        fresh=[]
        for r in new:
            line=u.HoeRailLine()
            for k in ('section','next_section','title'):line.set_editor_property(k,r[k])
            line.set_editor_property('points',[u.Vector(*v) for v in r['points']])
            fresh.append(line)
        net.modify()
        net.set_editor_property('lines',fresh)
        assert equal(list(data(net.get_editor_property('lines'))),new)
        pending.append(net)
    for n,(a,i) in stations.items():
        if not a.actor_has_tag('ET20_Berth'):
            a.modify()
            a.set_editor_property('tags',list(a.get_editor_property('tags'))+['ET20_Berth'])
            pending.append(a)
    c=crossing.static_mesh_component
    if c.static_mesh!=mats['Crossing']:
        crossing.modify()
        c.modify()
        c.set_static_mesh(mats['Crossing'])
        pending.append(crossing)
    commit(pending,before)
    (s/'berths.json').write_text(json.dumps({n:i for n,(a,i) in stations.items()}))
    print('ET20_NETWORK',len(stations),len(new),len(pending),list(dirty()-before))
if __name__=='__main__':run()
