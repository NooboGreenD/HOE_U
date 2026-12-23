"""Re-fit passenger landings, the market and library finish in the active Western map."""
from pathlib import Path
import sys,importlib,shutil,json
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,actors,read,dirty,out
from sculpt_w05_basin import install
from build_et20_districts import materials
from build_et20 import art,dest,s,eal
import et20_rooms,et_city
import check_et20,test_et20
def verify_slope():
    # Compare actual loaded PCG instance origins to the ridge surface, not canopy bounds.
    old=u.load_asset(out+'BM_W05Drainage')
    new=u.load_asset(out+'BM_W05Summits')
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
                if abs(p.x+714024)>45000 or abs(p.y-1835)>45000:continue
                h=new.get_ground_z(p.x,p.y)
                if h-old.get_ground_z(p.x,p.y)<150:continue
                result.setdefault(mesh.get_name(),[]).append(round(p.z-h,2))
    stats={k:(len(v),min(v),max(v)) for k,v in result.items()}
    if result:(src/'ridge_instances.json').write_text(json.dumps(stats,indent=2))
    print('W05_INSTANCES',sum(len(v) for v in result.values()),list(stats.items())[:14])
def revise(what,m,collision):
    key=dest+'/SM_ET20_City_'+what
    assert key not in dirty(),key
    asset=u.load_asset(key)
    assert asset
    path=src.parents[1]/'Content'/(key[6:]+'.uasset')
    backup=s/'BeforeLandings'/path.name
    backup.parent.mkdir(exist_ok=True)
    if not backup.exists():shutil.copy2(path,backup)
    dyn,slots=art.base.to_dynamic(m)
    opt=u.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials=True
    opt.new_materials=[art.pal[k] for k in slots]
    opt.new_material_slot_names=slots
    opt.enable_recompute_normals=False
    opt.emit_transaction=False
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,asset,opt,u.GeometryScriptMeshWriteLOD())
    if collision:asset.get_editor_property('body_setup').set_editor_property('collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert eal.save_loaded_asset(asset,False)
    print('ET20_REVISED',what)
def work():
    for m in (et20_rooms,check_et20,test_et20):importlib.reload(m)
    try:verify_slope()
    except Exception as e:print('W05_INSTANCE_PROBE',repr(e))
    yield
    materials()
    for r in ('Sleeper','Habitat','Library','Market','Rows'):
        m,c=et_city.city(r)
        if r in ('Sleeper','Habitat'):revise(r+'_Walk',c,True)
        revise(r+'_Hull',m,False)
        yield
    for _ in range(25):yield
    test_et20.run()
    u.et20_test=test_et20.Test()
if __name__=='__main__':install(work)
