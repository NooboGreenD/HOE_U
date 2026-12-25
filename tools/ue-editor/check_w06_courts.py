"""Audit Polukruzhye paving and replay the recorded PIE collision checks, in site metres."""
import numpy as np
import shapely as g
from plan_w06_clear import *

def audit():
    live.update(read('road_moves'))
    raw=np.vstack([np.fromfile(src/(n+'.tri'),dtype='<f4').reshape(-1,3,3) for n in read('clear_paving')])
    shapes=g.polygons(raw[:,:,:2].astype(float)/100)
    tree=STRtree(shapes)
    def missing(shape):
        return shape.difference(g.union_all(shapes[tree.query(shape)])).area
    props=read('clear_props')
    absent={k:round(missing(footprint(live[k]).buffer(-.18)),3)for k in props}
    assert max(absent.values())<.05,sorted(absent.items(),key=lambda kv:-kv[1])[:8]
    gate=missing(box(-4.04,-289.54,4.04,-286.7))
    guild=missing(LineString(read('clear_entry')['guild']).buffer(3.43,cap_style='flat'))
    assert gate<.001 and guild<.001
    tests=read('road_hits')
    assert not tests['hits'] and all(tests['counts'].get(k) for k in ('church','pier','house','wing','guild','axis','road0'))
    depth=read('road_isthmus')
    assert len(depth)==12 and all(z is not None for strip in depth.values() for z,n in strip)
    info=dict(area_m2=round(g.area(shapes).sum(),2),flat_props=len(props),kerbs=len(read('clear_kerbs')),
              missing_gate_m2=gate,missing_guild_m2=guild,houses=Counter(item[0]for item in read('clear_wings').values()),
              tracings=sum(tests['counts'].values()),obstructions=len(tests['hits']),pier_samples=sum(map(len,depth.values())))
    (src/'civic_check.json').write_text(json.dumps(info,indent=2))
    print(info)

if __name__=='__main__':audit()
