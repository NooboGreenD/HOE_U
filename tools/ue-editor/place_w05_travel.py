"""Apply access lane and building surface changes only to the surveyed W05 houses."""
import unreal as u
import json,sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_detail import read,src,actors,commit,out,dirty,world
towns=read(src/'towns.json')
centers=read(src/'centers.json')
tag='HOE_W05_LivedIn'
keeper=[9780,-2410,106]
def spawn(cls,label,loc,yaw=0,spatial=True,extra=()):
    a=actors.spawn_actor_from_class(cls,u.Vector(*loc),u.Rotator(yaw=yaw))
    assert a
    a.set_actor_label(label)
    a.set_editor_property('tags',[tag,'W05',*extra])
    a.set_editor_property('is_spatially_loaded',spatial)
    a.set_folder_path('West/Watershed/W05')
    return a
def current(want):
    raw=u.WorldPartitionBlueprintLibrary.get_actor_descs()
    ds=raw[1] if isinstance(raw,tuple) else raw
    ds=[d for d in ds if str(d.get_editor_property('label')) in want]
    u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property('guid') for d in ds])
    return {a.get_actor_label():a for a in actors.get_all_level_actors()}
def main():
    before=dirty()
    sel=actors.get_selected_level_actors()
    rows={}
    for code in read(src/'travel.json')['routes']:
        rows[code+'_Footways']=(centers[code]+[0],0,False)
    rows.update(FootCrossing=([0,-1650,0],0,False),Waymarks=([0,0,0],0,False),
                KeeperTrim=(keeper,-90,False),Keeper=(keeper,-90,True),Keeper_In=(keeper,-90,True))
    meshes={}
    for n in rows:
        path=towns['BP_Izba_01'+n[6:]]['mesh'] if n in ('Keeper','Keeper_In') else out+'SM_W05_'+n
        m=u.load_asset(path)
        assert m,n
        meshes[n]=m
    old=read(src/'yard_result.json')
    cur=current(set(towns)|set(old)|{'W05_'+n for n in rows})
    nature=cur['Nature_West']
    comp=nature.get_editor_property('pcg_component')
    graph=comp.get_graph() if comp.get_graph().get_name() in ('PCG_West_W05Drainage','PCG_West_W05Summits','PCG_West_Crowns','PCG_West_Ranges','PCG_West_WestRanges') else u.load_asset(out+'PCG_West_W05Walk')
    assert graph and len(graph.get_editor_property('nodes'))==105
    assert comp.get_graph().get_name() in ('PCG_West_W05Canopy','PCG_West_W05Walk','PCG_West_W05Drainage','PCG_West_W05Summits','PCG_West_Crowns','PCG_West_Ranges','PCG_West_WestRanges')
    assert nature.get_package().get_path_name() not in before
    for n in rows:
        if 'W05_'+n in cur:assert cur['W05_'+n].actor_has_tag(tag)
    matnames={'MI_Dress_TarredTimber':'Tar','MI_Dress_FreshWood':'Fir','MI_Dress_Fieldstone':'Granite',
              'MI_Dress_Bark':'Bark','MI_West_GreyWood':'Silverwood','MI_West_Lime':'Lime',
              'MI_Kit_WaxedCanvas':'Oak','MI_Dress_Wattle':'Oak'}
    mats={n:u.load_asset(out+'M_W05_'+n) for n in set(matnames.values())}
    assert all(mats.values())
    assets={}
    created=[]
    for n,(pos,yaw,solid) in rows.items():
        name='W05_'+n
        a=cur.get(name)
        if not a:
            a=spawn(u.StaticMeshActor,name,pos,yaw,n.startswith('Keeper'))
            c=a.static_mesh_component
            c.set_static_mesh(meshes[n])
            c.set_collision_profile_name('BlockAll' if solid else 'NoCollision')
            if n.endswith('Footways'):c.set_cast_shadow(False)
            if n=='Keeper_In':c.set_editor_property('ld_max_draw_distance',7100)
            created.append(a)
            cur[name]=a
        assert a.static_mesh_component.static_mesh==meshes[n]
        assets[name]=a.get_package().get_path_name()
    commit(created,before)
    print('W05_TRAVEL_SAVED',len(created))
    changed={}
    overrides=0
    for n in sorted(set(old)|set(towns)|{'W05_Keeper','W05_Keeper_In'}):
        if n in towns and n.split('_')[1] not in ('Cabin','House','Tavern','Warehouse','Store','Chapel','Izba','IzbaShut','Barn','Forge','RaftOffice','Infirmary','TarHouse'):continue
        if n in old and not n.endswith('_Yards'):continue
        a=cur.get(n)
        if not a:continue
        pkg=a.get_package().get_path_name()
        if n in towns:assert pkg==towns[n]['package']
        if n in old:assert pkg==old[n]
        if pkg in before:continue
        c=a.static_mesh_component
        for i in range(c.get_num_materials()):
            m=c.get_material(i)
            if not m or m.get_name() not in matnames:continue
            if n not in changed:
                a.modify()
                c.modify()
                changed[n]=a
            k=matnames[m.get_name()]
            if k=='Tar' and sum(map(ord,n))%3==1:k='Oak'
            c.set_material(i,mats[k])
            overrides+=1
    commit(list(changed.values()),before)
    print('W05_MATERIALS_SAVED',len(changed),overrides)
    if graph!=comp.get_graph():
        nature.modify()
        comp.modify()
        comp.set_graph(graph)
        assert comp.get_graph()==graph
        commit([nature],before)
    actors.set_selected_level_actors(sel)
    (src/'travel_applied.json').write_text(json.dumps(dict(assets=assets,changed=list(changed),materials=overrides),indent=2))
    print('W05_TRAVEL_READY',len(assets),graph.get_name(),'UNSAVED',list(dirty()-before))
if __name__=='__main__':main()
