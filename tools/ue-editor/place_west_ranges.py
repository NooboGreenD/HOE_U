"""Refresh only Western PCG sampling, after matching every ridge pivot to the live map."""
from pathlib import Path
import sys,json,importlib,traceback
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,current,dirty,actors,read,commit,out
from sculpt_w05_basin import install
from place_w05_detail import west
def check_relief():
    new=u.load_asset(out+'BM_WestRanges')
    old=u.load_asset(out+'BM_W05Summits')
    graph=u.load_asset(out+('PCG_West_Crowns' if u.EditorAssetLibrary.does_asset_exist(out+'PCG_West_Crowns') else 'PCG_West_Ranges'))
    assert new and old and graph
    nodes=graph.get_editor_property('nodes')
    assert len(nodes)==105
    layers=[n.get_settings() for n in nodes if isinstance(n.get_settings(),u.HoePlantingSettings)]
    assert len(layers)==25 and all(layer.get_editor_property('map')==new for layer in layers)

    data=read(west/'range_samples.json')
    cur=current(set(data['pivots'])|{'Nature_West'})
    report={}
    for key,points in data['samples'].items():
        actor=cur[key]
        pivot=u.Vector(*data['pivots'][key])
        assert (actor.get_actor_location()-pivot).length()<.1,key
        assert (actor.get_actor_scale3d()-u.Vector(1,1,1)).length()<.001,key
        rows=[[x,y,z,old.get_ground_z(x,y),new.get_ground_z(x,y)] for x,y,z in points]
        report[key]=rows
        changes=[a-b for x,y,z,b,a in rows]
        print('WEST_HEIGHT',key,len(rows),sum(d>1 for d in changes),max(changes),min(a-z for x,y,z,b,a in rows))
        assert min(a-z for x,y,z,b,a in rows)>-1.0 and (max(changes)>100 if key!='W05_Ridges' else max(map(abs,changes))<.5)
    (west/'heightcheck.json').write_text(json.dumps(report))
    v=cur['Nature_West']
    runtime=v.get_editor_property('pcg_component')
    if runtime.get_graph()!=graph:
        assert runtime.get_graph().get_name() in ('PCG_West_W05Summits','PCG_West_WestRanges','PCG_West_Ranges'),runtime.get_graph()
        before=dirty()
        assert v.get_package().get_path_name() not in before
        v.modify()
        runtime.modify()
        runtime.set_graph(graph)
        commit([v],before)
    assert runtime.get_graph()==graph
    print('WEST_PCG_ACTIVE',runtime.get_graph().get_name())

def survey():
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    bm=u.load_asset(out+'BM_WestRanges') or u.load_asset(out+'BM_W05Summits')
    meta={}
    for a in actors.get_all_level_actors():
        if not isinstance(a,u.HoeStationHub):continue
        tr=a.get_actor_transform()
        v=tr.translation
        xyz=[v.x,v.y,v.z]
        key=a.get_actor_label()
        rows=[]
        for x in range(-11500,11501,250):
            for y in range(-9500,2001,250):
                p=tr.transform_location(u.Vector(x,y,0))
                rows.append(round(bm.get_ground_z(p.x,p.y)-v.z,2))
        meta[key]=dict(pos=xyz,angle=a.get_actor_rotation().yaw,heights=rows)
        print('WEST_STATION',key,*xyz,a.get_actor_rotation().yaw,min(rows),max(rows))
    (west/'platform_heights.json').write_text(json.dumps(meta))
def work():
    for step in (check_relief,survey):
        try:step()
        except Exception:u.log_error(traceback.format_exc())
        for _ in range(10):yield
    import test_west_motion
    importlib.reload(test_west_motion)
    yield from test_west_motion.task()
if __name__=='__main__':install(work)
