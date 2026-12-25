"""Polukruzhye right-of-way audit and local placement updates."""
from w06_salt import *

def overview(suffix):
    ws=test_et20.ws
    cam=ws.get_level_viewport_camera_info()
    editor.editor_set_game_view(True)
    u.SystemLibrary.execute_console_command(world,'viewmode lit')
    try:
        yield from shots([('Gate'+suffix,[-496858,954225,-2740],[-13,90]),
                          ('Square'+suffix,[-496899,960430,-3700],[-2,90]),
                          ('Axis'+suffix,[-496872,951860,7550],[-53,90])])
    finally:ws.set_level_viewport_camera_info(*cam)

def survey():
    cur=current(set(load('town_all')))
    scan={}
    for k,a in cur.items():
        p=pos(a)
        if abs(p[0]+496877)>52000 or p[1]<934000 or p[1]>1007000:continue
        if not isinstance(a,u.StaticMeshActor):continue
        c=a.static_mesh_component
        if not c.static_mesh or a.is_hidden_ed():continue
        b=c.static_mesh.get_bounding_box()
        scan[k]=[p,a.get_actor_rotation().yaw,xyz(b.min),xyz(b.max),c.static_mesh.get_name(),xyz(a.get_actor_scale3d()),str(c.get_collision_profile_name())]
    (src/'road_live.json').write_text(json.dumps(scan))
    print('ROAD_SURVEY',len(scan),dirty())

def waterfront(w,name):
    results={}
    for a in u.GameplayStatics.get_all_actors_of_class(w,u.Actor):
        x,y,z=pos(a)
        if abs(x+496877)>29200 or not 972000<y<1007800:continue
        if not isinstance(a,u.StaticMeshActor) or any(t in a.get_actor_label() for t in ('Pier','Mole','Quay','Landing','Ferry')):
            for c in a.get_components_by_class(u.StaticMeshComponent):
                if not c.static_mesh:continue
                p=xyz(c.get_world_location())
                if p[2]>-2200:continue
                k=a.get_actor_label()+'__'+c.get_name()
                b=c.static_mesh.get_bounding_box()
                results[k]=[p,c.get_world_rotation().yaw,xyz(b.min),xyz(b.max),c.static_mesh.get_name(),xyz(c.get_world_scale()),str(c.get_collision_profile_name()),a.get_class().get_name()]
    (src/(name+'.json')).write_text(json.dumps(results))
    print('ROAD_DOCK',name,len(results))
class Docks(Trial):
    def tick(self,dt):
        if self.status=='exit':return super().tick(dt)
        try:
            w=test_et20.ws.get_game_world()
            if not w:return
            self.frame+=1
            if self.frame<32:return
            waterfront(w,'road_pie')
        except Exception:u.log_error(traceback.format_exc())
        self.status='exit';editor.editor_request_end_play()
def swap(a,model,pending):
    sm=u.load_asset(dest+'/SM_W06_'+model)
    assert sm,model
    c=a.static_mesh_component
    if c.static_mesh!=sm:
        a.modify();c.modify()
        c.set_static_mesh(sm);c.set_editor_property('override_materials',[])
        pending.append(a)

def shift():
    before=dirty();delta=load('road_moves');surveyed=load('road_live')
    names=set(delta)|{'W06_Cornices2_0'}
    cur=current(names)
    check(cur,names,before)
    palette();palette2()
    # One batched mesh contains the attached details for this city block.
    block='W06_Cornices2_0'
    origin=pos(cur[block])
    m=Mesh(224)
    for k,row in sorted(load('town_all').items()):
        p,t,lo,hi,n=row
        if 'Rookery' not in n:continue
        if [int((p[j]-[-542000,948000][j])//18000) for j in [0,1]]!=[2,0]:continue
        P,T=delta.get(k,row)[:2]
        i=int(n.split('Rookery')[-1].replace('Fit','').split('_')[-1])
        lift={'L1_Cabin_30':153,'L1_Cabin_14':170,'L1_Cabin_12':126}.get(k,0)
        merge(m,detail(i,Random(k+'-docks')),(P[0]-origin[0],P[1]-origin[1],P[2]-origin[2]+lift),T)
    publish('GateCornices',m)
    yield
    pending=[]
    for k,v in delta.items():
        p,t=v[:2]
        a=cur[k]
        assert a.actor_has_tag(tag) and a.static_mesh_component.static_mesh.get_name()==v[4],k
        if math.dist(pos(a),p)<.1:continue
        assert math.dist(pos(a),surveyed[k][0])<.2,k
        wick=cur.get('W06_Wick_'+k)
        if wick:
            check(cur,{'W06_Wick_'+k},before)
            rel=a.get_actor_transform().inverse_transform_location(wick.get_actor_location())
        move(a,p,t)
        pending.append(a)
        if wick:
            move(wick,xyz(a.get_actor_transform().transform_location(rel)),None)
            pending.append(wick)
    swap(cur[block],'GateCornices',pending)
    commit(pending,before)
    report=load('town_all')
    for k,v in delta.items():
        if k in report:report[k]=v[:5]
    (src/'road_town.json').write_text(json.dumps(report))
    print('ROAD_SHIFT',len(delta),len(pending),dirty()-before)
    yield

def run(mode):
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    sel=actors.get_selected_level_actors()
    try:
        if mode.startswith('roadfen'):
            import w06_fen
            yield from importlib.reload(w06_fen).run(mode[7:])
        if mode.startswith('roadwatch'):
            import w06_watch
            yield from importlib.reload(w06_watch).work(mode[9:])
        if mode in ('roadpave','roadbeds','roadpics','roadgame','roadwings','roadinfo','roadmask','roadfinal','roadfix','roadlocal','roadkerb','roadgreen','roaddetail'):
            import w06_flags
            yield from importlib.reload(w06_flags).run(mode)
        if mode=='roadstone':
            import w06_stonework
            yield from importlib.reload(w06_stonework).install_blocks()
        if mode=='roadshift':yield from shift()
        if mode=='roaddock':
            waterfront(world,'road_edit')
            trial=Docks()
            while not trial.done:yield
        if mode=='roadscan':
            survey()
            yield from overview('Before')
        if mode=='roadview':yield from overview('After')
    finally:actors.set_selected_level_actors(sel)
