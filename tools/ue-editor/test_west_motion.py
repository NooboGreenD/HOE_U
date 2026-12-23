"""Launch from Unreal in Province_West. Only the tagged preview packages are updated.
The route and interaction tests run in an isolated standalone PIE session.
"""
from pathlib import Path
import sys,json,time,traceback,importlib,math
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import read,actors,dirty,commit
from sculpt_w05_basin import install
from place_et20 import s
import check_et20,test_et20,fit_et20
for module in (check_et20,test_et20,fit_et20):importlib.reload(module)
from test_et20 import part
def fit():
    assert len(read(s/'arc.json'))==20
    assert len(read(s/'movement.json'))>=12
    fit_et20.run(True)
    rows=read(s/'preview.json')
    before=dirty()
    selected=actors.get_selected_level_actors()
    by_index={int(a.get_actor_label().split('_')[2]):a for a in actors.get_all_level_actors() if a.actor_has_tag('ET20_Preview')}
    pending=[]
    try:
        for i,k,source in [(148,'LibraryDisplay',44),(149,'HandDisplay',0)]:
            if i in by_index:
                assert by_index[i].static_mesh_component.static_mesh.get_name()=='SM_ET20_'+k
                continue
            assert len(rows)==i
            src=by_index[source]
            assert ('Library' if i==148 else 'HL01') in src.get_actor_label()
            mesh=u.load_asset(fit_et20.path+k)
            assert mesh
            a=actors.spawn_actor_from_class(u.StaticMeshActor,src.get_actor_location(),src.get_actor_rotation())
            a.set_actor_label('ET20_Preview_%03d_%s'%(i,k))
            a.set_editor_property('tags',['ET20_Preview'])
            a.set_editor_property('is_editor_only_actor',True)
            a.set_actor_hidden_in_game(True)
            a.set_editor_property('is_spatially_loaded',False)
            a.set_folder_path('West/EternalTrain/Preview')
            a.static_mesh_component.set_static_mesh(mesh)
            a.static_mesh_component.set_collision_profile_name('NoCollision')
            pending.append(a)
            rows.append(['SM_ET20_'+k,rows[source][1],rows[source][2],1.])
        commit(pending,before)
        (s/'preview.json').write_text(json.dumps(rows))
    finally:actors.set_selected_level_actors(selected)
    print('WEST_SKINS',len(rows),len(pending),list(dirty())[:9])

def loops(lines,path=(),section=0,seen=()):
    for i,r in enumerate(lines):
        if r['section']!=section:continue
        n=r['next_section']
        if n==0:yield list(path+(i,))
        elif n not in seen:yield from loops(lines,path+(i,),n,seen+(section,))

fields='length_cm samples max_turn engine_turn max_pitch min_clearance_cm min_span_cm max_span_cm max_fold_angle min_lap_cm worst_bend_cm worst_engine_cm suspect_frames poses component_failures deck_misalignment_cm rod_error_cm'.split()

class West(test_et20.Test):
    def audit(self,world,allof):
        def now():return u.GameplayStatics.get_time_seconds(world)
        def wait(sec):
            start=now()
            while now()<start+sec:yield True
        lines=read(s/'west20.json')
        result=[]
        for path in loops(lines):
            if hasattr(self.train,'audit_western_loop'):
                record=list(self.train.audit_western_loop(path))
            else:
                record=list(self.train.call_method('AuditWesternLoop',(path,)))
            assert len(record)==len(fields),record
            summary=dict(zip(fields,record),lines=path)
            result.append(summary)
            (s/'west_loops.json').write_text(json.dumps(result,indent=2))
            print('WEST_LOOP',len(result),*[round(v,5) for v in record])
            yield True
        assert set(i for row in result for i in row['lines'])==set(range(len(lines)))
        self.report['loops']=len(result)
        self.report['loop_samples']=int(sum(a['samples'] for a in result))
        self.report['issues']=int(sum(a['suspect_frames']+a['component_failures'] for a in result))
        self.report['poses']=int(sum(a['poses'] for a in result))
        self.report['deck_delta_cm']=max(a['deck_misalignment_cm'] for a in result)
        self.report['rod_delta_cm']=max(a['rod_error_cm'] for a in result)
        self.report['min_lap_cm']=min(a['min_lap_cm'] for a in result)
        self.report['min_clearance_cm']=min(a['min_clearance_cm'] for a in result)
        print('WEST_COVERAGE',len(result),len(lines),self.report['loop_samples'],self.report['issues'])
        ladders=allof(u.load_class(None,'/Script/HOE.HoeLibraryLadder'))
        valve=allof(u.load_class(None,'/Script/HOE.HoeBlowdownValve'))[0]
        assert len(ladders)==4 and all(a.get_attach_parent_actor()==self.cars[13] for a in ladders)
        assert valve.get_attach_parent_actor()==self.cars[-1]
        hero=self.hero
        # A returning character can wake up in the infirmary several frames after PIE starts.
        def stand_up():
            parent=hero.get_attach_parent_actor()
            if parent and parent.get_name().startswith('HoeSickbed_') and parent.can_interact(hero):
                parent.interact(hero)
                print('WEST_WAKE',hero.get_attach_parent_actor())
        yield from wait(1.)
        stand_up()
        old=hero.get_actor_transform()
        def approach(target,x,y,z=4):
            stand_up()
            for d in (0,-28,28):
                p=target.get_actor_transform().transform_location(u.Vector(x,y+d,z))
                hero.set_actor_location(p,False,True)
                if target.can_interact(hero):return
                print('WEST_APPROACH',target.get_name(),target.get_actor_location(),target.get_actor_rotation(),
                      hero.get_attach_parent_actor(),hero.get_actor_location(),target.get_attach_parent_actor(),target.get_editor_property('bActive'))
            raise AssertionError((target.get_name(),p,hero.get_actor_location()))
        def local(a):
            p=a.get_editor_property('root_component').get_editor_property('relative_location')
            return p.x,p.y,p.z
        def pieces(a,name):
            return [c for c in a.get_components_by_class(u.StaticMeshComponent) if part(c)=='SM_ET20_'+name]
        try:
            wheel=pieces(valve,'SteamHand')[0]
            before=wheel.get_world_rotation().roll
            approach(valve,0,180,-62)
            valve.interact(hero)
            yield from wait(.76)
            self.report['hand_turn']=round(abs(wheel.get_world_rotation().roll-before),2)
            print('WEST_BLOWDOWN',self.report['hand_turn'])
            yield from wait(3.9)
            self.report['hand_closed']=abs(wheel.get_world_rotation().roll-before)<.5
            moved=[]
            for a in ladders:
                start=local(a)
                w=pieces(a,'Roller')
                assert len(w)==4
                angle=w[0].get_world_rotation().pitch
                side=-102 if start[1]>0 else 102
                approach(a,side,-94)
                a.interact(hero)
                yield from wait(2.6)
                end=local(a)
                moved.append([round(end[0]-start[0],2),round(abs(w[0].get_world_rotation().pitch-angle),3)])
                print('WEST_ROLL',start,end,moved[-1])
            self.report['ladders']=moved
            chosen=next(a for a in ladders if local(a)[0]>0 and local(a)[1]>0)
            approach(chosen,0,-94)
            start=local(chosen)
            chosen.interact(hero)
            yield from wait(4.8)
            reached=local(chosen)[2]-start[2]
            print('WEST_CLIMB',reached,hero.get_attach_parent_actor()==chosen)
            if hero.get_attach_parent_actor()==chosen:chosen.interact(hero)
            yield from wait(4.9)
            self.report['climb_cm']=round(reached,2)
            self.report['dismounted']=not hero.get_attach_parent_actor() and abs(local(chosen)[2]-start[2])<.5
            print('WEST_DESCENT',self.report['dismounted'])
            assert all(abs(d)>100 and turn>1 for d,turn in moved),moved
            assert reached>619 and self.report['dismounted'] and self.report['hand_closed']
            assert not self.report['issues'] and self.report['deck_delta_cm']<.1 and self.report['rod_delta_cm']<.1
        finally:
            if not hero.get_attach_parent_actor():hero.set_actor_transform(old,False,True)
        (s/'west_motion.json').write_text(json.dumps(self.report,indent=2))
        yield True

def task():
    fit()
    for _ in range(24):yield
    test_et20.run()
    u.west_test=West()
if __name__=='__main__':install(task)
