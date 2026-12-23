"""Integration test in a throwaway local PIE world with profile snapshots preserved."""
import sys,json,time,traceback
import unreal as u
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from place_et20 import run,s,src
from check_et20 import parts as roster,checks
ac=u.get_editor_subsystem(u.LevelEditorSubsystem)
ws=u.get_editor_subsystem(u.UnrealEditorSubsystem)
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
                print('ET20_PIE_BACKUP_MODE')
            ac.editor_request_begin_play()
            print('ET20_ENTER')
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
        print('ET20_CLEAN',self.auto,[p.name for p,b in self.snapshot.items() if p.read_bytes()!=b])
    def audit(self,world,allof):return None
    def tick(self,dt):
        try:
            w=ws.get_game_world()
            if self.status=='exit':
                if not ac.is_in_play_in_editor():self.restore()
                return
            assert time.monotonic()-self.began<470,'PIE timeout'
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
                self.shutters=[]
                self.bridges=[]
                self.cranks=[]
                wheels=0
                for a in allof(u.load_class(None,'/Script/HOE.HoeTrainCar')):
                    parts=a.get_components_by_class(u.StaticMeshComponent)
                    pieces=[part(c) for c in parts if part(c) in roster]
                    self.shutters.extend(c for c in parts if part(c)=='SM_ET20_Shutter')
                    self.bridges.extend(c for c in parts if part(c)=='SM_ET20_Vestibule')
                    self.cranks.extend(c for c in parts if part(c)=='SM_ET20_Fly')
                    if not pieces:continue
                    assert len(pieces)==1
                    self.cars.append(a)
                    pos=a.get_actor_location()
                    rot=a.get_actor_rotation()
                    self.start.append([pieces[0],vec(pos),[rot.pitch,rot.yaw,rot.roll]])
                    for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
                        if part(c).startswith('SM_ET20_'):
                            self.bogies.append(c)
                            wheels+=c.get_instance_count()
                rail=sum(c.get_instance_count() for a in allof(u.HoeRailNetwork) for c in a.get_components_by_class(u.InstancedStaticMeshComponent) if part(c)=='SM_ET20_Embankment')
                print('ET20_PIE_DOCK',len(self.start),wheels,rail)
                assert len(self.start)==20 and wheels==81 and rail>600
                print('ET20_DOORS',len(self.shutters),len(self.bridges),len(self.cranks))
                assert len(self.shutters)==2 and len(self.bridges)==152 and len(self.cranks)==2
                assert all(not c.is_visible() and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION for c in self.shutters)
                self.fly=self.cranks[0].get_world_rotation().pitch
                units={row[0]:row[1] for row in self.start}
                print('ET20_POS',units['SM_ET20_Arc_Tender_Hull'],units['SM_ET20_Arc_HL01_Hull'])
                assert abs(units['SM_ET20_Arc_Tender_Hull'][1]+1980+1650)<2 and abs(units['SM_ET20_Arc_Tender_Hull'][0]-1985)<2
                assert abs(units['SM_ET20_Arc_HL01_Hull'][1]+8910)<2
                assert len(allof(u.load_class(None,'/Script/HOE.HoeDriverSeat')))==1 and self.hero
                (s/'parked20.json').write_text(json.dumps(self.start))
                self.report=dict(units=len(self.start),outer_axles=wheels,rail_segments=rail)
                self.report.update(checks(w,self.cars,self.hero,allof))
                self.rods=[c for c in self.cars[-1].get_components_by_class(u.StaticMeshComponent) if part(c).startswith('SM_ET20_Beam') or part(c)=='SM_ET20_Crosshead']
                assert len(self.rods)==18,len(self.rods)
                counts={name:sum(part(c)=='SM_ET20_'+name for a in actors for c in a.get_components_by_class(u.StaticMeshComponent)) for name,actors in [('Flex',self.cars),('Gantry',allof(u.HoeRailNetwork)),('SwitchCabin',allof(u.HoeRailNetwork)),('Worksite',allof(u.HoeRailNetwork))]}
                counts['chimneys']=len(self.cars[-1].get_components_by_class(u.load_class(None,'/Script/HOE.HoeSmokeTrailComponent')))
                counts['observation_points']=sum(a.actor_has_tag('ET20Bow') or a.actor_has_tag('ET20Stern') for a in allof(u.load_class(None,'/Script/HOE.HoeBench')))
                assert counts['observation_points']==4
                print('ET20_EQUIPMENT',counts)
                assert counts['Flex']==152 and counts['chimneys']==2 and counts['Gantry']>0
                self.report.update(counts)
                self.rest=[vec(c.get_editor_property('relative_location')) for c in self.rods]
                self.phase=self.bogies[0].get_instance_transform(0,False).rotation
                wall=allof(u.load_class(None,'/Script/HOE.HoeTrainMap'))[0]
                print('ET20_MAP',wall.get_actor_location(),wall.get_attach_parent_actor())
                assert abs(wall.get_actor_location().z-882)<2
                self.route_iter=self.audit(w,allof)
                if self.route_iter is not None:
                    self.status='audit'
                    return
            if self.status=='audit':
                if u.GameplayStatics.get_time_seconds(w)<.10:return
                if next(self.route_iter,False):return
            if self.status in ('start','audit'):
                self.lever.interact(self.hero)
                self.status='departure'
                self.depart=time.monotonic()
                if u.GameplayStatics.is_game_paused(w):u.GameplayStatics.set_game_paused(w,False)
                self.wait=self.frame
            elif self.frame>=self.wait+8:
                distance=[sum((x-y)**2 for x,y in zip(vec(a.get_actor_location()),b[1]))**.5 for a,b in zip(self.cars,self.start)]
                if self.status=='departure':
                    if min(distance)<500:
                        if not self.frame%180:print('ET20_TIME',self.frame,u.GameplayStatics.get_time_seconds(w),u.GameplayStatics.is_game_paused(w),max(distance))
                        assert time.monotonic()-self.depart<145,(min(distance),max(distance))
                        return
                    spin=self.bogies[0].get_instance_transform(0,False).rotation
                    assert abs(self.phase.y-spin.y)+abs(self.phase.w-spin.w)>1.e-5
                    assert all(c.is_visible() and c.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION for c in self.shutters)
                    assert abs(self.cranks[0].get_world_rotation().pitch-self.fly)>.01
                    assert all(sum(abs(x-y) for x,y in zip(vec(c.get_editor_property('relative_location')),p))>1 for c,p in zip(self.rods,self.rest))
                    self.report['moving_rods']=len(self.rods)
                    self.report.update(gangways=len(self.bridges)//8,shutters=len(self.shutters),map=True,flywheels=len(self.cranks))
                    self.report['move_cm']=[min(distance),max(distance)]
                    self.lever.interact(self.hero)
                    self.status='braking'
                    self.braked=u.GameplayStatics.get_time_seconds(w)
                    print('ET20_PIE_MOVING',self.report)
                elif self.status=='braking' and u.GameplayStatics.get_time_seconds(w)>self.braked+.5 and hasattr(self,'last') and max(abs(x-y) for x,y in zip(distance,self.last))<.01:
                    assert all(c.is_visible() for c in self.shutters)
                    self.report['stop_cm']=[min(distance),max(distance)]
                    (s/'test20.json').write_text(json.dumps(self.report,indent=2))
                    print('ET20_PASS' if not self.report['collisions'] else 'ET20_OBSTRUCTIONS',self.report)
                    self.status='exit'
                    ac.editor_request_end_play()
                self.last=distance
                self.wait=self.frame
        except Exception:
            print('ET20_FAIL',traceback.format_exc())
            if self.status=='exit':self.restore()
            else:
                self.status='exit'
                ac.editor_request_end_play()
if __name__=='__main__':
    run()
    u.et20_test=Test()
