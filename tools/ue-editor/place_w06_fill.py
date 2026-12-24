"""Apply a single verified outside-line revision with fitted earthworks in the live West world."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from finish_w06_pass import *
def stage():
    assert not editor.is_in_play_in_editor()
    before=dirty();sel=actors.get_selected_level_actors()
    old=load('west20_pass');new=load('spread')
    decks={k.replace('W06_Wide','W06_'):v for k,v in load('wide_decks').items()}
    soil={r['name']:[r['name'],r['center'],0,True]for r in load('talus')}
    key='W06_PCG_Embankment'
    needed=set(decks)|{net,hub}|set(spec['supports'])
    cur=current(needed|set(soil)|{key}|stops|set(moves))
    print('VIOLET_SPREAD_START',len(cur),len(before))
    check(cur,needed,before)
    assert [i for i in range(len(new))if not equal([old[i]],[new[i]])]==[13]
    a=cur[net];lines=list(a.get_editor_property('lines'));live=list(data(lines))
    assert equal(live,old) or equal(live,new),'Network changed after survey'
    dock=xyz(cur[hub].get_actor_transform().transform_location(u.Vector(-2000,1185,0)))
    assert distance(dock,new[14])<1 and abs(distance(dock,new[13])-3420)<1
    meshes={k:u.load_asset(dest+'/SM_'+n)for k,(n,p,y,solid)in decks.items()}
    for k,m in meshes.items():
        assert m and cur[k].actor_has_tag(tag)
        assert cur[k].static_mesh_component.static_mesh.get_name()in ['SM_'+k,m.get_name()]
    assert all(u.load_asset(dest+'/SM_'+v[0]) for v in soil.values())
    assert u.load_asset(dest+'/PCG_W06_RailTalus')
    try:
        pending=[]
        if not equal(live,new):
            a.modify();lines[13].set_editor_property('points',[u.Vector(*v)for v in new[13]['points']])
            a.set_editor_property('lines',lines)
            assert equal(list(data(a.get_editor_property('lines'))),new)
            pending.append(a)
        for k,m in meshes.items():
            n,p,y,solid=decks[k]
            obj=cur[k];c=obj.static_mesh_component
            if c.static_mesh==m:continue
            move(obj,p,y);c.modify();c.set_static_mesh(m)
            assert c.static_mesh==m
            pending.append(obj)
        for j in range(279,287):
            k='Trestle_'+str(j)
            p,y=spec['supports'][k]
            t=min(1.,math.dist(p,new[13]['points'][254])/22000)
            q=[p[0],p[1],p[2]+45*t**3*(10-15*t+6*t*t)]
            if math.dist(pos(cur[k]),q)>.08:
                move(cur[k],q,y);pending.append(cur[k])
        commit(pending,before)
        print('VIOLET_SPREAD_RAIL',len(pending),distance(dock,new[13]),distance(dock,new[14]))
        yield from apply_meshes(cur,before,soil,'talus')
        yield from banks(cur,before,key,'talusplants','PCG_W06_RailTalus',2,'talus_saved')
        (src/'verified_wide.json').write_text(json.dumps(list(data(a.get_editor_property('lines')))))
        print('VIOLET_SPREAD_SAVED',list(dirty()-before))
    finally:actors.set_selected_level_actors(sel)
    ws=u.get_editor_subsystem(u.UnrealEditorSubsystem)
    ws.set_level_viewport_camera_info(u.Vector(-521740,940370,8860),u.Rotator(pitch=-28,yaw=21))
    for _ in range(18):yield
    if not editor.is_in_play_in_editor() and not dirty():
        prior=src/'pass_audit.json'
        if prior.exists()and not (src/'audit_before_spread.json').exists():(src/'audit_before_spread.json').write_bytes(prior.read_bytes())
        u.w06_wide_test=Validate()
if __name__=='__main__':install(stage)
