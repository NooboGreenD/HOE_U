'''Possessed standalone PIE: approach actual couplers, attach mixed independent cars, drive, detach and reattach.'''
import unreal as u,time,traceback,hashlib,math
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert 'Forgebox_NarrowRailCouplingTest' in ue.get_editor_world().get_path_name()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True)
start=time.monotonic();phase=-1;mark=0;handle=None;result='FAIL';lead=hero=None;cars=[];index=0
lc=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype');wc=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOERailWagonPrototype')
def count():return len(G(lead,'consist_wagons'))
def speed():return G(G(lead,'motion'),'speed_cm_s')
def point(actor,pivot):return u.MathLibrary.transform_location(G(actor,'visual').get_world_transform(),pivot)
def point_for(i):return point(cars[i],G(cars[i],'front_link_pivot'))
def move(target):
    p=hero.get_actor_location();d=V(target.x-p.x,target.y-p.y,0);dist=math.hypot(d.x,d.y)
    if dist<12:return True
    hero.add_movement_input(d/dist,min(1.,dist/45.),True);return False

def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE COUPLE PHASE',phase,now,count() if lead else -1)
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def tick(dt):
    global phase,mark,lead,hero,cars,index,handle,starttravel
    try:
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert hashes()==before
            print('HOE COUPLING SESSION',result,'persistence unchanged',len(before));u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-start>190:raise RuntimeError('timeout '+str(phase))
        world=ue.get_game_world()
        if not world or 'Forgebox_NarrowRailCouplingTest' not in world.get_path_name():return
        now=u.GameplayStatics.get_time_seconds(world)
        if phase==-1:
            if now<2:return
            hero=u.GameplayStatics.get_player_pawn(world,0);ls=u.GameplayStatics.get_all_actors_of_class(world,lc);cars=sorted(u.GameplayStatics.get_all_actors_of_class(world,wc),key=lambda x:x.get_actor_label())
            if not hero or len(ls)!=1:return
            lead=ls[0];assert hero.get_class().get_name()=='HoeCharacter' and len(cars)==6 and count()==0
            assert all(G(c,'parked') and G(G(c,'state'),'ready') for c in cars)
            assert not lead.request_player_couple(None,cars[0]);assert not lead.can_player_couple(hero,cars[5]);go(0,now)
        elif phase==0:
            p=point_for(index);target=V(p.x-15,p.y-140,0)
            if move(target):
                assert lead.can_player_couple(hero,cars[index]),(hero.get_actor_location(),p,index)
                hero.narrow_rail_couple(lead,cars[index],False);assert count()==index+1 and not G(cars[index],'parked')
                print('HOE COUPLED',index,cars[index].get_actor_label(),hero.get_actor_location());index+=1
                if index==6:go(1,now)
        elif phase==1:
            # Approach the cab without intersecting the locomotive body; first come abreast at safe lateral offset.
            pt=lead.get_driver_entry_world()
            if move(V(pt.x,pt.y+(-135 if pt.y<lead.get_actor_location().y else 135),0)):go(2,now)
        elif phase==2:
            pt=lead.get_driver_entry_world()
            if move(pt) or lead.can_board_driver(hero):
                assert lead.can_board_driver(hero);hero.narrow_rail_interact(lead);assert G(lead,'driver')==hero
                starttravel=G(G(lead,'motion'),'signed_travel_cm');hero.narrow_rail_notch(1);go(3,now)
        elif phase==3:
            assert count()==6
            if G(G(lead,'motion'),'signed_travel_cm')-starttravel>350:
                hero.narrow_rail_aux(0);go(4,now)
        elif phase==4:
            if speed()<.01:
                hero.narrow_rail_interact(lead);assert G(lead,'driver') is None
                print('HOE SIX-CAR DRIVE PASS',G(G(lead,'motion'),'signed_travel_cm')-starttravel);go(5,now)
        elif phase==5:
            p=point_for(5)
            if move(V(p.x-15,p.y-140,0)):
                assert lead.can_player_uncouple(hero,cars[5]);hero.narrow_rail_couple(lead,cars[5],True)
                assert count()==5 and G(cars[5],'parked');print('HOE DETACH PASS',cars[5].get_actor_location());go(6,now)
        elif phase==6:
            if now-mark>.5:
                assert lead.can_player_couple(hero,cars[5]);hero.narrow_rail_couple(lead,cars[5],False);assert count()==6
                print('HOE REATTACH PASS');finish(True)
    except Exception as e:print('HOE COUPLING FAIL',repr(e),traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play();print('HOE COUPLING PLAY START')
