from pathlib import Path
import sys,math,time,importlib
sys.path.insert(0,str(Path(__file__).parent))
from finish_w06_pass import *
def inspect():
    cur=current({'L1_Quay','L1_Mole','Ferry_Stop_0','Ferry_Map_0','Ferry_Ship_00'})
    tr=cur['Ferry_Ship_00'].get_actor_transform()
    results={}
    for k,b in cur.items():
        if not (k.startswith('L1_') or k.startswith('Y1_')):continue
        for c in b.get_components_by_class(u.InstancedStaticMeshComponent):
            for j in range(c.get_instance_count()):
                t=c.get_instance_transform(j,True)
                v=xyz(tr.inverse_transform_location(t.translation))
                if math.hypot(*v[:2])>9200:continue
                results.setdefault(k,[]).append([j,v,t.rotation.rotator().yaw,xyz(t.scale3d)])
    (src/'wharf_parts.json').write_text(json.dumps(results))
    print('MOLE_PARTS',list(results))
def work(cmd):
    if cmd=='check':inspect()
    else:
        import build_mole
        yield from importlib.reload(build_mole).stage(cmd)
    yield
