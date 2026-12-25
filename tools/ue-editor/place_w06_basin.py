"""One local harbour controller. Preserve the ferry, main shipping channel and other maps."""
from pathlib import Path
import sys,importlib
sys.path.insert(0,str(Path(__file__).parent))
from finish_w06_pass import *
class Trial(test_et20.Test):
    done=False
    def tick(self,dt):
        if self.status=='exit':
            if not editor.is_in_play_in_editor():
                self.restore();self.done=True
            return
        try:
            assert time.monotonic()-self.began<200
            w=test_et20.ws.get_game_world()
            if not w:return
            self.frame+=1
            if self.frame<18:return
            a,=u.GameplayStatics.get_all_actors_of_class(w,u.HoeHarbour)
            result=a.call_method('TestHarbour')
            print('BASIN_TRIAL',result)
            assert result==8
        except Exception:u.log_error(traceback.format_exc())
        self.status='exit';editor.editor_request_end_play()

def run():
    assert not editor.is_in_play_in_editor() and world.get_name()=='Province_West'
    if 'W06_SteamLanding' in current({'W06_SteamLanding'}):
        print('BASIN_KEEP_FERRY_CLEARANCE')
        return
    import build_w06_basin as kit
    import build_w06_harbour as port
    importlib.reload(kit);kit.records.clear()
    kit.build()
    for j in range(3):kit.publish('Roadstead%d'%j,port.coaster(j,False))
    yield
    records=load('basin')
    mole=kit.promenade()
    key='W06_BasinMaster'
    small=['L1_Boat_%02d'%(i+1) for i in range(8)]
    large=['W06_Coaster%d'%i for i in range(3)]+['W06_Tug_%d'%i for i in (1,4,6)]
    obstacles=large+['L1_Ship_%02d'%i for i in range(1,4)]+['L1_Pier_%02d'%i for i in range(1,5)]
    names=set(small+obstacles)|{net}|{'W06_Quay_%d'%i for i in range(8)}
    before=dirty();sel=actors.get_selected_level_actors()
    cur=current(names|set(records)|set(mole)|{key})
    check(cur,names,before)
    assert equal(list(data(cur[net].get_editor_property('lines'))),load('spread'))
    assert all(cur[k].static_mesh_component.static_mesh.get_name().startswith(('SM_West_Boat','SM_W06_SteamSkiff')) for k in small)
    try:
        yield from apply_meshes(cur,before,records,'basin')
        yield from apply_meshes(cur,before,mole,'saltmole')
        pending=[];land=[]
        for j,k in enumerate(small):
            quay=cur['W06_Quay_%d'%j];tr=quay.get_actor_transform()
            loc=lambda x,y,z:tr.transform_location(u.Vector(x,y,z))
            land.append(loc(0,604,92))
            a=cur[k];c=a.static_mesh_component
            a.modify();c.modify();c.set_mobility(u.ComponentMobility.MOVABLE)
            c.set_collision_profile_name('BlockAllDynamic')
            c.set_static_mesh(u.load_asset(dest+'/SM_W06_SteamSkiff%d'%(j%4)))
            a.set_editor_property('is_spatially_loaded',False)
            a.set_actor_scale3d(u.Vector(1.25,1.25,1.25))
            move(a,xyz(loc(0,1490,-338)),quay.get_actor_rotation().yaw+90)
            pending.append(a)
        for j,k in enumerate(obstacles):
            a=cur[k]
            if j<len(large):
                quay=cur['W06_Quay_%d'%[0,3,5,1,4,6][j]]
                p=quay.get_actor_transform().transform_location(u.Vector(0,3570,-338))
                move(a,xyz(p),None)
                if j<3:
                    c=a.static_mesh_component;c.modify()
                    c.set_static_mesh(u.load_asset(dest+'/SM_W06_Roadstead%d'%j))
            if a.get_editor_property('is_spatially_loaded'):
                a.modify();a.set_editor_property('is_spatially_loaded',False)
            if j<len(large) or a.get_package().get_path_name() in dirty():pending.append(a)
        a=cur.get(key) or spawn(u.HoeHarbour,key,[-496877,995104,-4500])
        a.modify()
        for prop,v in [('skiffs',[cur[k]for k in small]),('landings',land),('ships',[cur[k]for k in obstacles]),('freight_kg',[0,95,160,95]*2)]:
            a.set_editor_property(prop,v)
        pending.append(a)
        commit(pending,before)
        print('BASIN_SAVED',len(records),len(small),dirty()-before)
    finally:actors.set_selected_level_actors(sel)
    for _ in range(15):yield
    if not dirty():
        trial=Trial()
        while not trial.done:yield
    ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
    for name,p,r in [('basin_station',[-521740,940370,8860],[-28,21]),('basin_works',[-494800,974600,-3260],[-19,-68]),('basin_mole',[-497000,981150,-2550],[-18,-132]),('basin_boat',[-498750,980880,-3620],[-24,-148])]:
        ed.set_level_viewport_camera_info(u.Vector(*p),u.Rotator(pitch=r[0],yaw=r[1]))
        start=time.monotonic()
        while time.monotonic()-start<4:yield
        u.SystemLibrary.execute_console_command(world,'HighResShot 1 filename='+str(src/(name+'.png')).replace(chr(92),'/'))
        start=time.monotonic()
        while time.monotonic()-start<3:yield
    print('BASIN_VIEWS_DONE')

if __name__=='__main__':install(run)


