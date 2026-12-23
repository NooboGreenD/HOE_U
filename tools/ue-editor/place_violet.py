"""Apply W06 batches in the live West world. Save only reviewed external actors."""
import sys,json,time,math,traceback
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from violet_sites import *
from place_w05_detail import read,actors,commit,out,dirty,world,groups
from place_w05_travel import current
from sculpt_w05_basin import install
tag='HOE_W06_Violet'
def spawn(cls,label,pos,yaw=0):
    a=actors.spawn_actor_from_class(cls,u.Vector(*pos),u.Rotator(yaw=yaw))
    assert a
    a.set_actor_label(label);a.set_editor_property('tags',[tag,'W06'])
    a.set_editor_property('is_spatially_loaded',False)
    a.set_folder_path('West/Watershed/W06')
    return a
def planting(cur,before):
    graph=u.load_asset(dest+'/PCG_West_Violet')
    g=u.load_asset(dest+'/PCG_W06_Matriarchs')
    bm=u.load_asset(dest+'/BM_WestRanges')
    assert graph and g and bm and len(graph.get_editor_property('nodes'))==105
    for k in sites:
        assert abs(bm.get_ground_z(*xy(k,0,0))-height(k,0,0))<1,k
    v=cur['Nature_West'];r=v.get_editor_property('pcg_component')
    if r.get_graph()!=graph:
        print('VIOLET_PRIOR',r.get_graph().get_name())
        assert r.get_graph().get_name()=='PCG_West_Crowns'
        assert v.get_package().get_path_name() not in before
        v.modify();r.modify();r.set_graph(graph)
        commit([v],before)
    print('VIOLET_ACTIVE',r.get_graph().get_path_name())
    yield
    key='W06_PCG_Matriarchs'
    v=cur.get(key)
    if not v:
        v=spawn(u.PCGVolume,key,(-730500,921000,-2300))
        v.set_actor_scale3d(u.Vector(1,1,1))
        _,e=v.get_actor_bounds(False)
        v.set_actor_scale3d(u.Vector(140000/e.x,71000/e.y,6400/e.z))
        c=v.get_editor_property('pcg_component')
        c.set_editor_property('generation_trigger',u.PCGComponentGenerationTrigger.GENERATE_ON_DEMAND)
        c.set_editor_property('is_component_partitioned',False)
        v.get_component_by_class(u.BrushComponent).set_visibility(False,False)
    assert v.actor_has_tag(tag)
    c=v.get_editor_property('pcg_component')
    want=sum(map(len,groves.values()))
    if c.get_graph()!=g or not c.get_editor_property('generated'):
        assert v.get_package().get_path_name() not in before
        v.modify();c.modify();c.set_graph(g);c.generate(True)
        end=time.monotonic()+70
        while not c.get_editor_property('generated') or sum(groups(v).values())!=want:
            assert time.monotonic()<end,groups(v)
            yield
        for _ in range(3):yield
        commit([v],before)
    assert groups(v)=={'SM_W06_Sovereign':want},groups(v)
    print('VIOLET_PCG_PLACED',groups(v))
def mist(cur,before):
    added=[]
    for site,points in [('marsh',[(0,-96,19),(10,22,14),(0,128,16)]),('eastbank',[(28,-91,17),(-22,12,16),(-41,129,20)])]:
        for i,(x,y,scale) in enumerate(points):
            key='W06_FenMist_'+site+str(i)
            v=cur.get(key)
            if v and v.actor_has_tag('MistLow'):continue
            if not v:v=spawn(u.LocalFogVolume,key,(*xy(site,x,y),height(site,x,y)+500))
            assert v.actor_has_tag(tag) and v.get_package().get_path_name() not in before
            v.modify()
            v.set_editor_property('tags',[tag,'W06','MistLow'])
            v.set_actor_scale3d(u.Vector(scale,scale,scale))
            c=v.get_component_by_class(u.LocalFogVolumeComponent)
            c.modify()
            for prop,val in dict(radial_fog_extinction=.028,height_fog_extinction=.047,height_fog_falloff=1650.,height_fog_offset=-.023,fog_albedo=u.LinearColor(.32,.39,.42,1)).items():c.set_editor_property(prop,val)
            added.append(v)
    commit(added,before)
    print('VIOLET_MIST_SAVED',len(added))
def stage(cur,before,batch,rows):
    meshes={name:u.load_asset(dest+'/SM_W06_'+name) for name in set(row[0] for row in rows.values())}
    assert all(meshes.values()),[n for n,m in meshes.items()if not m]
    created=[];packages={}
    for key,(n,p,y,solid) in rows.items():
        a=cur.get(key)
        if not a:
            a=spawn(u.StaticMeshActor,key,p,y);c=a.static_mesh_component
            c.set_static_mesh(meshes[n]);c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
            created.append(a)
        assert a.actor_has_tag(tag) and a.static_mesh_component.static_mesh==meshes[n],key
        assert (a.get_actor_location()-u.Vector(*p)).length()<1,key
        packages[key]=a.get_package().get_path_name()
        if len(created)==12:
            commit(created,before);created=[];yield
    commit(created,before)
    (src/(batch+'_saved.json')).write_text(json.dumps(packages,indent=1))
    print('VIOLET_SAVED',batch,len(packages))
def work():
    before=dirty();sel=actors.get_selected_level_actors()
    manifests={k:read(src/(k+'.json'))for k in ['fen','quays','wards','trail'] if (src/(k+'.json')).exists()}
    cur=current({'Nature_West','W06_PCG_Matriarchs'}|set().union(*manifests.values()))
    try:
        for step in (lambda:planting(cur,before),lambda:mist(cur,before)):
            try:
                it=step()
                if it is not None:yield from it
            except Exception:u.log_error(traceback.format_exc())
            yield
        for k,r in manifests.items():
            try:yield from stage(cur,before,k,r)
            except Exception:u.log_error(traceback.format_exc())
            yield
    finally:
        actors.set_selected_level_actors(sel)
    print('VIOLET_COMPLETE',list(manifests),'UNSAVED',list(dirty()-before)[:10])
if __name__=='__main__':install(work)
