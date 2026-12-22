"""One local PIE journey. Preserve the active editor selection, config and player save."""
import sys,json,time,traceback,shutil
import unreal as u
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,current,read,dirty,commit,out,actors,tag
s=src.parent/'ET40'
parts=read(s/'parts.json')
ac=u.get_editor_subsystem(u.LevelEditorSubsystem)
ws=u.get_editor_subsystem(u.UnrealEditorSubsystem)
def apply():
    assert not ac.is_in_play_in_editor()
    before=dirty()
    changes={'W05_Waymarks':'Waymarks_Mast','W05_FootCrossing':'FootCrossing_Twin'}
    cur=current(set(changes))
    plan=[]
    for n,key in changes.items():
        a=cur[n]
        assert a.actor_has_tag(tag) and a.get_package().get_path_name() not in before
        c=a.static_mesh_component
        asset=u.load_asset(out+'SM_W05_'+key)
        assert asset
        if c.static_mesh==asset:continue
        assert c.static_mesh.get_name()=='SM_'+n
        plan.append((a,c,asset))
    for a,c,asset in plan:
        a.modify()
        c.modify()
        c.set_static_mesh(asset)
        assert c.static_mesh==asset
    commit([a for a,c,m in plan],before)
    print('ET40_BOARDS',len(plan),list(dirty()-before))
def part(c):
    return c.static_mesh.get_name() if c.static_mesh else ''
def vec(v):return [v.x,v.y,v.z]
class Test:
    def __init__(self):
        self.began=time.monotonic()
        self.status='start'
        self.pcgs={}
        self.frame=0
        self.wait=0
        self.config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
        self.auto=None
        self.snapshot={p:p.read_bytes() for p in (src.parent/'Persistence').rglob('*.json')}
        for p,data in self.snapshot.items():
            dest=s/'BeforePlay'/p.relative_to(src.parent/'Persistence')
            dest.parent.mkdir(exist_ok=True,parents=True)
            dest.write_bytes(data)
        self.handle=u.register_slate_post_tick_callback(self.tick)
        try:
            try:
                self.prop=u.PropertyAccessChangeNotifyMode.NEVER
                auto=self.config.get_editor_property('bEnableAutoPersistence')
                self.config.set_editor_property('bEnableAutoPersistence',False,notify_mode=self.prop)
                self.auto=auto
            except Exception:
                print('ET40_PIE_BACKUP_MODE')
            ac.editor_request_begin_play()
            print('ET40_ENTER')
        except Exception:
            self.restore()
            raise
    def restore(self):
        u.unregister_slate_post_tick_callback(self.handle)
        if self.auto is not None:self.config.set_editor_property('bEnableAutoPersistence',self.auto,notify_mode=self.prop)
        for p,data in self.snapshot.items():
            if p.read_bytes()!=data:
                assert not ac.is_in_play_in_editor()
                # Roll back only the snapshots made by this short, local test.
                p.write_bytes(data)
        print('ET40_CLEAN',self.auto,[p.name for p,b in self.snapshot.items() if p.read_bytes()!=b])
    def tick(self,dt):
        try:
            w=ws.get_game_world()
            if self.status=='exit':
                if not ac.is_in_play_in_editor():self.restore()
                return
            assert time.monotonic()-self.began<200,'PIE timeout'
            if not w:return
            self.frame+=1
            if self.frame<8:return
            allof=lambda c:u.GameplayStatics.get_all_actors_of_class(w,c)
            if self.status=='start':
                self.train=allof(u.load_class(None,'/Script/HOE.HoeTrainSegment'))[0]
                self.hero=u.GameplayStatics.get_player_pawn(w,0)
                self.lever=allof(u.load_class(None,'/Script/HOE.HoeTrainControlLever'))[0]
                self.cars=[]
                self.start=[]
                self.bogies=[]
                wheels=0
                for a in allof(u.load_class(None,'/Script/HOE.HoeTrainCar')):
                    pieces=[part(c) for c in a.get_components_by_class(u.StaticMeshComponent) if part(c).startswith('SM_ET40_') and not isinstance(c,u.InstancedStaticMeshComponent)]
                    if not pieces:continue
                    assert len(pieces)==1
                    self.cars.append(a)
                    pos=a.get_actor_location()
                    rot=a.get_actor_rotation()
                    self.start.append([pieces[0],vec(pos),[rot.pitch,rot.yaw,rot.roll]])
                    for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
                        if part(c).startswith('SM_ET40_'):
                            self.bogies.append(c)
                            wheels+=c.get_instance_count()
                rail=sum(c.get_instance_count() for a in allof(u.HoeRailNetwork) for c in a.get_components_by_class(u.InstancedStaticMeshComponent) if part(c)=='SM_ET40_Gauge')
                print('ET40_PIE_DOCK',len(self.start),wheels,rail)
                assert len(self.start)==40 and wheels==165 and rail>600
                units={row[0]:row[1] for row in self.start}
                assert abs(units['SM_ET40_Power'][1]-555+1650)<2,units['SM_ET40_Power']
                assert abs(units['SM_ET40_HL01'][1]+3735)<2
                assert len(allof(u.load_class(None,'/Script/HOE.HoeDriverSeat')))==1 and self.hero
                (s/'parked.json').write_text(json.dumps(self.start))
                self.report=dict(units=len(self.start),outer_axles=wheels,rail_segments=rail)
                self.phase=self.bogies[0].get_instance_transform(0,False).rotation
                self.lever.interact(self.hero)
                self.status='departure'
                self.wait=self.frame
            elif self.frame>=self.wait+8:
                distance=[sum((x-y)**2 for x,y in zip(vec(a.get_actor_location()),b[1]))**.5 for a,b in zip(self.cars,self.start)]
                if self.status=='departure':
                    if min(distance)<500:
                        assert self.frame<540,(min(distance),max(distance))
                        return
                    spin=self.bogies[0].get_instance_transform(0,False).rotation
                    assert abs(self.phase.y-spin.y)+abs(self.phase.w-spin.w)>1.e-5
                    self.report['move_cm']=[min(distance),max(distance)]
                    self.lever.interact(self.hero)
                    self.status='braking'
                    print('ET40_PIE_MOVING',self.report)
                elif self.status=='braking' and hasattr(self,'last') and max(abs(x-y) for x,y in zip(distance,self.last))<.01:
                    self.report['stop_cm']=[min(distance),max(distance)]
                    (s/'test.json').write_text(json.dumps(self.report,indent=2))
                    print('ET40_PASS',self.report)
                    self.status='exit'
                    ac.editor_request_end_play()
                self.last=distance
                self.wait=self.frame
        except Exception:
            print('ET40_FAIL',traceback.format_exc())
            if self.status=='exit':self.restore()
            else:
                self.status='exit'
                ac.editor_request_end_play()
if __name__=='__main__':
    apply()
    u.et40_test=Test()
