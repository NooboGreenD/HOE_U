"""Read the actual Western PCG ground under the W06 construction sites."""
from pathlib import Path
import sys,json,array,time
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_detail import read,world,west,actors,out,dirty
from place_w05_travel import current
from sculpt_w05_basin import install
src=west.parent/'Violet'
src.mkdir(exist_ok=True)
def vec(p):return [p.x,p.y,p.z]
def run():
    bm=u.load_asset(out+'BM_WestRanges')
    assert bm and world.get_name()=='Province_West'
    labels={a[0] for a in read(west/'bounds.json') if a[0].startswith(('L1_','Y1_','Ferry_Stop_0','Ferry_Ship_0','Ferry_Map_0','Place_Smuggler','Place_BorderToll','Place_Headland'))}
    cur=current(labels|{'Nature_West','W06_PCG_Riverbanks'})
    metadata={}
    for n,a in cur.items():
        if n not in labels and not n.startswith('W06_'):continue
        row=dict(pos=vec(a.get_actor_location()),yaw=a.get_actor_rotation().yaw)
        if isinstance(a,u.StaticMeshActor):
            c=a.static_mesh_component
            if c.static_mesh:
                row['mesh']=c.static_mesh.get_path_name()
                row['mat']=[m.get_name() if m else '' for m in c.get_materials()]
        if n in ('L1_Quay','L1_Mole','Y1_Fence','L1_NetRack','Y1_Brazier'):
            row['instances']=[vec(c.get_instance_transform(i,True).translation) for c in a.get_components_by_class(u.InstancedStaticMeshComponent) for i in range(c.get_instance_count())]
        metadata[n]=row
    print('VIOLET_SURVEY',len(metadata),[n for n in metadata if n.startswith('W06_')],len(labels-set(cur)))
    (src/'actors.json').write_text(json.dumps(metadata))
    yield
    # centre coordinates in cm, pitch, cells each side
    sites={'harbour':(-496877,995104,400,123),'marsh':(-846750,878140,300,88),
            'eastbank':(-614257,964310,300,69),'ruins':(-1320504,618395,300,76),
            'cove':(-964049,923543,350,112),'weigh':(-1028859,529282,375,65),
            'synod':(-677805,658902,250,42),'ford':(-782618,809079,250,53),
            'heath':(-1043962,581657,400,83),'bluff':(-389147,881686,400,95)}
    for k,(x,y,pitch,n) in sites.items():
        rows=array.array('f')
        for j in range(-n,n+1):
            rows.extend(bm.get_ground_z(x+i*pitch,y+j*pitch) for i in range(-n,n+1))
            if j%26==0:yield
        (src/(k+'.f32')).write_bytes(rows.tobytes())
        print('VIOLET_HEIGHTS',k,min(rows),max(rows),bm.get_ground_z(x,y))
    (src/'sites.json').write_text(json.dumps(sites))
    print('VIOLET_READY',list(dirty())[:4])
if __name__=='__main__':install(run)
