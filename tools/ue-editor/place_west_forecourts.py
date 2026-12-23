"""Only create new external actors for the five surveyed Western platforms."""
from pathlib import Path
import math,sys,importlib,json,traceback
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,current,commit,read,dirty,actors,out
from place_w05_detail import world,west
from sculpt_w05_basin import install
from place_west_ranges import check_relief
def verify_slope():
    # Compare actual loaded PCG instance origins to the ridge surface, not canopy bounds.
    old=u.load_asset(out+'BM_W05Summits')
    new=u.load_asset(out+'BM_WestRanges')
    result={}
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    for a in u.GameplayStatics.get_all_actors_of_class(world,u.Actor):
        pcg='PCG' in a.get_class().get_name() or a.get_actor_label().startswith('PCG')
        for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
            mesh=c.static_mesh
            n=c.get_instance_count()
            if not mesh or not n or not (pcg or 'PCG' in c.get_name()):continue
            for i in range(0,n,max(1,n//40)):
                p=c.get_instance_transform(i,True).translation
                if p.x>-500000 and p.y>-430000:continue
                h=new.get_ground_z(p.x,p.y)
                if h-old.get_ground_z(p.x,p.y)<150:continue
                result.setdefault(mesh.get_name(),[]).append(round(p.z-h,2))
    stats={k:(len(v),min(v),max(v)) for k,v in result.items()}
    if result:(west/'range_instances.json').write_text(json.dumps(stats,indent=2))
    print('WEST_INSTANCES',sum(len(v) for v in result.values()),list(stats.items())[:14])

def make():
    data=read(west/'courts.json')
    names={n for r in data.values() for n in r['assets']}
    assert len(names)==10
    labels={r[0] for r in read(west/'bounds.json') if r[0].startswith(('L2_','H3_','H4_','H5_','E1_'))}
    before=dirty()
    selection=actors.get_selected_level_actors()
    cur=current(names|labels|{'Station_'+key for key in data})
    print('WEST_LOCAL_BUILDINGS',len(labels),len(labels.intersection(cur)))
    assets={n:u.load_asset(p) for r in data.values() for n,p in r['assets'].items()}
    assert all(assets.values())
    tag='HOE_BranchApproach'
    for k,r in data.items():
        a=cur['Station_'+k]
        assert a.actor_has_tag('ET20_Berth') and (a.get_actor_location()-u.Vector(*r['pos'])).length()<1
        for n in r['assets']:
            if n in cur:assert cur[n].actor_has_tag(tag)
    created=[]
    try:
        for k,r in data.items():
            for n in r['assets']:
                if n in cur:
                    assert cur[n].static_mesh_component.static_mesh==assets[n]
                    continue
                a=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*r['pos']),u.Rotator(yaw=r['angle']))
                created.append(a)
                a.set_actor_label(n)
                a.set_editor_property('tags',[tag,n[:3]])
                a.set_editor_property('is_spatially_loaded',True)
                a.set_folder_path('West/Watershed/'+n[:3])
                c=a.static_mesh_component
                c.set_static_mesh(assets[n])
                c.set_collision_profile_name('BlockAll')
                if n.endswith('_Lanes'):c.set_cast_shadow(False)
                cur[n]=a
        commit(created,before)
    finally:
        actors.set_selected_level_actors(selection)
    print('WEST_APPLIED',len(created),len(names),'dirty',list(dirty()-before)[:9])
    (west/'court_actors.json').write_text(json.dumps({n:cur[n].get_package().get_path_name() for n in names}))
    for _ in range(20):yield
    blocked={}
    for k,r in data.items():
        tr=cur['Station_'+k].get_actor_transform()
        rows=[]
        total=0
        for ix,route in enumerate(r['routes']):
            for i,(p,q) in enumerate(zip(route,route[1:])):
                a,b=[tr.transform_location(u.Vector(x,y,z+122)) for x,y,z in (p,q)]
                hit=u.SystemLibrary.capsule_trace_single(world,a,b,35,90,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,False)
                total+=1
                if isinstance(hit,tuple):hit=hit[1]
                if not hit:continue
                obj=next((x for x in hit.to_tuple() if isinstance(x,u.PrimitiveComponent)),None)
                if obj:rows.append([ix,i,p,obj.get_owner().get_actor_label()])
        print('WEST_LANES',k,total,len(rows),rows[:2])
        blocked[k]=dict(tests=total,blocked=rows)
    (west/'lanecheck.json').write_text(json.dumps(blocked))
def work():
    try:verify_slope()
    except Exception:u.log_error(traceback.format_exc())
    try:yield from make()
    except Exception:u.log_error(traceback.format_exc())
    import test_west_motion
    importlib.reload(test_west_motion)
    yield from test_west_motion.task()
if __name__=='__main__':install(work)
