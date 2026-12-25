"""Local water, boarding and estate pass for Polukruzhye."""
from pathlib import Path
import sys,time,importlib,traceback
sys.path.insert(0,str(Path(__file__).parent))
from place_w06_basin import *
def basin():
    key='W06_TidalWater'
    before=dirty();cur=current({key,'W06_BasinMaster'})
    a=cur['W06_BasinMaster']
    assert not before and len(a.get_editor_property('skiffs'))==8
    if 'Sea_Physics' in cur:
        assert cur['Sea_Physics'].contains_water(u.Vector(-496877,995104,-4510))
        return
    v=cur.get(key) or spawn(u.PhysicsVolume,key,[-496877,995104,-5050])
    v.modify()
    v.set_actor_scale3d(u.Vector(1,1,1))
    o,e=v.get_actor_bounds(False)
    print('TIDE_BOUNDS',o,e)
    assert min(e.x,e.y,e.z)>0
    v.set_actor_scale3d(u.Vector(17500/e.x,17500/e.y,550/e.z))
    v.set_editor_property('water_volume',True)
    v.set_editor_property('fluid_friction',1.8)
    v.set_editor_property('priority',45)
    v.set_editor_property('tags',[tag,'W06',key])
    v.get_component_by_class(u.BrushComponent).set_visibility(False,False)
    o,e=v.get_actor_bounds(False)
    assert abs(o.z+e.z+4500)<1
    pending=[v]
    for b in a.get_editor_property('skiffs'):
        c=b.static_mesh_component
        assert c.static_mesh.get_name().startswith('SM_W06_SteamSkiff')
        b.modify();c.modify();c.set_collision_profile_name('BlockAllDynamic')
        b.set_actor_enable_collision(True)
        pending.append(b)
    commit(pending,before)
    print('TIDE_SAVED',o,e,len(pending),dirty())
class Passage(Trial):
    def tick(self,dt):
        if self.status=='exit':return super().tick(dt)
        try:
            assert time.monotonic()-self.began<270
            w=test_et20.ws.get_game_world()
            if not w:return
            self.frame+=1
            if self.frame<24:return
            if self.frame==24:self.seq=self.probe(w)
            next(self.seq)
            return
        except StopIteration:pass
        except Exception:u.log_error(traceback.format_exc())
        self.status='exit';editor.editor_request_end_play()
    def probe(self,w):
        a,=u.GameplayStatics.get_all_actors_of_class(w,u.HoeHarbour)
        p=u.GameplayStatics.get_player_character(w,0)
        m=p.character_movement
        p.detach_from_actor(u.DetachmentRule.KEEP_WORLD,u.DetachmentRule.KEEP_WORLD,u.DetachmentRule.KEEP_WORLD)
        def put(q):
            m.stop_movement_immediately()
            p.set_actor_location(q,False,True)
            m.set_movement_mode(u.MovementMode.MOVE_FALLING)
        if getattr(self,'deck',False):
            yield from self.deck_test(p,a,m,put)
            return
        put(u.Vector(-496877,995104,-4250))
        for _ in range(26):yield
        print('TIDE_SWIM',pos(p),m.get_editor_property('movement_mode'),m.is_swimming())
        boats=a.get_editor_property('skiffs')
        land=a.get_editor_property('landings')
        def key():
            a.call_method('TestHelmKey',(True,));yield
            a.call_method('TestHelmKey',(False,));yield
            yield
        passed=0
        for i,b in enumerate(boats):
            a.call_method('TestPier',(i,))
            for _ in range(6):yield
            start=pos(p)
            yield from key()
            idx=a.call_method('HelmIndex')
            print('TIDE_BOARD',i,start,idx,p.get_attach_parent_actor()==b,b.static_mesh_component.get_collision_profile_name())
            if idx<0:continue
            yield from key()
            if a.call_method('HelmIndex')<0 and (p.get_actor_location()-land[i]).length()<20:passed+=1
        print('TIDE_KEYS',passed)
        print('TIDE_MOTION',a.call_method('TestHarbour'))
    def deck_test(self,p,a,m,put):
        first=a.get_editor_property('skiffs')[0]
        put(first.get_actor_transform().transform_location(u.Vector(0,0,208)))
        for _ in range(24):yield
        print('TIDE_DECK',pos(p),m.get_editor_property('movement_mode'),m.is_moving_on_ground(),p.get_movement_base_actor(p)==first if hasattr(p,'get_movement_base_actor') else p.get_actor_location().z-first.get_actor_location().z)

def work(what):
    before=dirty()
    sel=actors.get_selected_level_actors()
    try:
        if what=='water':basin()
        if what in ('water','test','deck'):
            for _ in range(6):yield
            assert not dirty()
            t=Passage();t.deck=what=='deck'
            while not t.done:yield
        if what=='views':
            yield from views()
        if what=='streets':
            import build_tide
            yield from importlib.reload(build_tide).streets()
        if what=='town':
            import build_tide
            yield from importlib.reload(build_tide).place()
    finally:actors.set_selected_level_actors(sel)
    print('TIDE_END',what,dirty()-before)




def views():
    ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
    d=load('courtyards')
    shots=[]
    for i in [3,11,21]:
        n='W06_Yard_L1_House_%02d'%i
        _,p,y,_=d[n];t=math.radians(y+19)
        shots.append(('tide_yard%d'%i,[p[0]+1220*math.cos(t),p[1]+1220*math.sin(t),p[2]+510],[-19,y+201]))
    shots.extend([('tide_lanes',[-495600,973600,-2380],[-24,-132]),('tide_water',[-498750,980880,-3620],[-24,-148])])
    for name,p,r in shots:
        ed.set_level_viewport_camera_info(u.Vector(*p),u.Rotator(pitch=r[0],yaw=r[1]))
        start=time.monotonic()
        while time.monotonic()-start<3:yield
        u.SystemLibrary.execute_console_command(world,'HighResShot 1 filename='+str(src/(name+'.png')).replace(chr(92),'/'))
        start=time.monotonic()
        while time.monotonic()-start<2:yield


