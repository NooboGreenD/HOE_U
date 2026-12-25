"""Only W06 in the live West world. Preflight previously surveyed transforms before moving."""
import sys,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from place_violet_detail import *
from place_et20 import data,equal,xyz,distance
def load(k):return read(src/(k+'.json'))
plan=load('alignment');spec=load('approach');moves=load('streets')['moves']
hub='Station_harbour';net='RailNetwork_West'
stops={r[0]for r in load('../WestSurface/bounds')if r[0].startswith('H3_')}|{hub,'RentYard_harbour','W06_Harbour_Lanes','W06_Harbour_Parcels'}
extras={'W06_AdventurersContracts':(u.HoeContractBoard,[-499977,959933,-3684])}
for i,(x,y,z)in enumerate([(0,110,701),(0,-740,423),(-425,1820,338),(425,1820,338)]):
    extras['W06_SeekersLight%d'%i]=(u.PointLight,[-499977+x,961104+y,-3830+z])
def pos(a):return xyz(a.get_actor_location())
def check(cur,names,before):
    assert not names-cur.keys(),sorted(names-cur.keys())
    assert not [k for k in names if cur[k].get_package().get_path_name() in before],[k for k in names if cur[k].get_package().get_path_name() in before]
def move(a,p,y):
    a.modify()
    rot=a.get_actor_rotation()
    if y is not None:rot.yaw=y
    a.set_actor_location_and_rotation(u.Vector(*p),rot,False,True)
    assert math.dist(pos(a),p)<.5,(a.get_actor_label(),pos(a),p)
def railway(cur,before):
    names=stops|{net}|set(spec['supports'])
    check(cur,names,before)
    a=cur[net];lines=list(a.get_editor_property('lines'));old=list(data(lines))
    if (src/'spread.json').is_file() and equal(old,load('spread')):
        print('VIOLET_KEEP_3420')
        return
    new=load('../ET40/west20')
    original=equal(old,new)
    for k,path in plan['lines'].items():new[int(k)]['points']=path
    assert original or equal(old,new),'Unexpected network'
    delta=u.Vector(*plan['station'])-u.Vector(*plan['old'])
    initial=src/'rail_before_pass.json'
    if not initial.exists():
        assert original and math.dist(pos(cur[hub]),plan['old'])<1
        initial.write_text(json.dumps({k:[pos(cur[k]),cur[k].get_actor_rotation().yaw]for k in names}))
    state=read(initial)
    todo=dict(spec['supports'])
    for k in stops:todo[k]=[xyz(u.Vector(*state[k][0])+delta),None]
    for k,(p,y)in todo.items():
        assert min(math.dist(pos(cur[k]),v)for v in [p,state[k][0]])<1,(k,pos(cur[k]),p,state[k])
    pending=[]
    for k,(p,y)in todo.items():
        if math.dist(pos(cur[k]),p)>.5:
            move(cur[k],p,y);pending.append(cur[k])
    if original:
        a.modify()
        for k,path in plan['lines'].items():
            lines[int(k)].set_editor_property('points',[u.Vector(*v)for v in path])
        a.set_editor_property('lines',lines)
        pending.append(a)
    after=list(data(a.get_editor_property('lines')))
    assert equal(after,new)
    dock=cur[hub].get_actor_transform().transform_location(u.Vector(-2000,1185,0))
    gap=distance(xyz(dock),after[14]);assert gap<1,gap
    commit(pending,before)
    (src/'west20_pass.json').write_text(json.dumps(after))
    print('VIOLET_DOCKED',gap,len(pending),len(stops),[i for i in range(len(old))if not equal([old[i]],[after[i]])])
    yield
def city(cur,before):
    check(cur,set(moves),before)
    for k,(p,q,y)in moves.items():
        assert min(math.dist(pos(cur[k]),v)for v in (p,q))<1,(k,pos(cur[k]),p,q)
    pending=[]
    for k,(p,q,y)in moves.items():
        if math.dist(pos(cur[k]),q)>.1:
            move(cur[k],q,y);pending.append(cur[k])
        if len(pending)>=30:commit(pending,before);pending=[];yield
    commit(pending,before)
    print('VIOLET_COURTS',len(moves))
def furniture(cur,before):
    pending=[]
    for k,(cls,p)in extras.items():
        if k in cur:continue
        a=spawn(cls,k,p);cur[k]=a;pending.append(a)
        if cls==u.PointLight:
            c=a.get_component_by_class(u.PointLightComponent)
            c.set_mobility(u.ComponentMobility.MOVABLE)
            c.set_intensity(12500.);c.set_light_color(u.LinearColor(1.,.61,.3,1.))
            c.set_cast_shadows(False)
            c.set_editor_property('attenuation_radius',1290.)
        else:
            c=a.get_component_by_class(u.StaticMeshComponent)
            c.set_material(0,u.load_asset(dest+'/M_W06_Ochre'))
    commit(pending,before)
    print('VIOLET_HALL',len(pending))
    yield
def nature(cur,before):
    a=cur['Nature_West'];c=a.get_editor_property('pcg_component')
    g=u.load_asset(dest+'/Pass/PCG_West_Pass')
    assert g and c.get_graph().get_name()in ['PCG_West_Violet','PCG_West_Pass']
    if c.get_graph()!=g:
        check(cur,{'Nature_West'},before)
        a.modify();c.modify();c.set_graph(g);commit([a],before)
    print('VIOLET_PASS_MASK',c.get_graph().get_name())
    yield from banks(cur,before,'W06_PCG_Bends','meanderplants','PCG_W06_Bends',2,'meander_saved')
def preview(cur,before,records):
    pending=[]
    for k,(n,p,y,solid)in records.items():
        if k in cur:continue
        a=spawn(u.StaticMeshActor,k,p);cur[k]=a
        a.set_editor_property('is_editor_only_actor',True)
        a.set_actor_hidden_in_game(True)
        c=a.static_mesh_component;c.set_static_mesh(u.load_asset(dest+'/SM_'+n))
        c.set_collision_profile_name('NoCollision')
        assert c.static_mesh
        pending.append(a)
    commit(pending,before)
    print('VIOLET_PREVIEW',len(pending))
    yield
def work():
    before=dirty();sel=actors.get_selected_level_actors()
    meshes=load('fort')|load('seekers')|load('lanes')
    for r in load('relief'):meshes[r['name']]=[r['name'],r['center'],0,True]
    study={k:meshes.pop(k)for k in list(meshes)if 'TrackStudy'in k}
    cur=current({net,'Nature_West','W06_PCG_Bends'}|stops|set(moves)|set(meshes)|set(study)|set(extras)|set(spec['supports']))
    print('VIOLET_PASS_START',len(cur),len(meshes),len(before))
    if (src/'spread.json').is_file() and equal(list(data(cur[net].get_editor_property('lines'))),load('spread')):
        # A legacy preview or deck must not overwrite the widened railway.
        print('VIOLET_KEEP_3420')
        return
    try:
        for step in (lambda:apply_meshes(cur,before,meshes,'pass'),lambda:railway(cur,before),lambda:preview(cur,before,study),lambda:city(cur,before),lambda:furniture(cur,before),lambda:nature(cur,before)):
            try:yield from step()
            except Exception:u.log_error(traceback.format_exc())
            yield
    finally:actors.set_selected_level_actors(sel)
    print('VIOLET_PASS_DONE',list(dirty()-before)[:12])
if __name__=='__main__':install(work)
