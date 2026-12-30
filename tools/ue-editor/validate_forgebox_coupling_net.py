'''Dedicated local PIE + one owned client: physically approach six arbitrary cars, attach, drive, dismount, detach and reattach with replicated states.'''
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
start=time.monotonic();phase=-1;mark=0;handle=None;result='FAIL';index=0
lc=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOERailVehiclePrototype');wc=u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOERailWagonPrototype')
def fixture(w):
    vs=u.GameplayStatics.get_all_actors_of_class(w,lc);h=u.GameplayStatics.get_player_pawn(w,0);ws=sorted(u.GameplayStatics.get_all_actors_of_class(w,wc),key=lambda x:x.get_actor_label());return (vs[0],h,ws) if len(vs)==1 and h and len(ws)==6 else (None,None,[])
def count(v):return len(G(v,'consist_wagons'))
def speed(v):return G(G(v,'motion'),'speed_cm_s')
def d(v):return G(G(v,'motion'),'signed_travel_cm')
def point(car):return u.MathLibrary.transform_location(G(car,'visual').get_world_transform(),G(car,'front_link_pivot'))
def move(h,target):
    p=h.get_actor_location();v=V(target.x-p.x,target.y-p.y,0);dist=math.hypot(v.x,v.y)
    if dist<12:return True
    h.add_movement_input(v/dist,min(1.,dist/45.),True);return False

def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE COUPLE NET PHASE',phase,now,index)
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def same(v,c):return u.MathLibrary.vector_distance(v.get_actor_location(),c.get_actor_location())<1.
def tick(dt):
    global phase,mark,index,handle,starttravel
    try:
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert hashes()==before;print('HOE COUPLING NET SESSION',result,'persistence unchanged',len(before));u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-start>210:raise RuntimeError('timeout '+str(phase))
        worlds=u.EditorLevelLibrary.get_pie_worlds(True)
        if len(worlds)!=2:return
        s=next((x for x in worlds if u.GameplayStatics.get_game_mode(x)),None)
        if not s:return
        c=next(x for x in worlds if x!=s)
        sv,sh,sw=fixture(s);cv,ch,cw=fixture(c)
        if None in (sv,sh,cv,ch) or not G(G(sv,'motion'),'ready') or not G(G(cv,'motion'),'ready'):return
        now=u.GameplayStatics.get_time_seconds(s)
        if phase==-1:
            if now<5 or not ch.is_locally_controlled():return
            assert sv.has_authority() and sh.has_authority() and not cv.has_authority() and not ch.has_authority()
            assert count(sv)==count(cv)==0 and all(G(a,'parked') for a in sw+cw);assert not cv.request_player_couple(ch,cw[0]);go(0,now)
        elif phase==0:
            p=point(cw[index]);t=V(p.x-15,p.y-140,0)
            if move(ch,t) and sv.can_player_couple(sh,sw[index]) and cv.can_player_couple(ch,cw[index]):
                ch.narrow_rail_couple(cv,cw[index],False);go(1,now)
        elif phase==1:
            if count(sv)==count(cv)==index+1 and not G(sw[index],'parked') and not G(cw[index],'parked') and same(sw[index],cw[index]):
                print('HOE COUPLE NET ATTACH REPLICATED',index,sw[index].get_actor_label());index+=1;go(2 if index==6 else 0,now)
            elif now-mark>5:raise AssertionError(('coupling replication',count(sv),count(cv),index))
        elif phase==2:
            pt=cv.get_driver_entry_world()
            if move(ch,V(pt.x,pt.y-135,0)):go(3,now)
        elif phase==3:
            pt=cv.get_driver_entry_world()
            if (move(ch,pt) or cv.can_board_driver(ch)) and sv.can_board_driver(sh) and cv.can_board_driver(ch):
                ch.narrow_rail_interact(cv);go(4,now)
        elif phase==4:
            if G(sv,'driver')==sh and G(cv,'driver')==ch:
                starttravel=d(sv);ch.narrow_rail_notch(1);go(5,now)
            elif now-mark>5:raise AssertionError('board replication')
        elif phase==5:
            assert count(sv)==count(cv)==6
            if d(sv)-starttravel>350 and speed(cv)>10:ch.narrow_rail_aux(0);go(6,now)
        elif phase==6:
            if speed(sv)<.01 and speed(cv)<.01 and abs(d(sv)-d(cv))<.25 and all(same(a,b) for a,b in zip(sw,cw)):
                print('HOE COUPLE NET SIX-CAR DRIVE REPLICATED',d(sv)-starttravel);ch.narrow_rail_interact(cv);go(7,now)
        elif phase==7:
            if G(sv,'driver') is None and G(cv,'driver') is None and same(sh,ch) and now-mark>.5:go(8,now)
            elif now-mark>1.5:raise AssertionError(('exit convergence exceeded 1.5s',sh.get_actor_location(),ch.get_actor_location()))
        elif phase==8:
            p=point(cw[5]);t=V(p.x-15,p.y-140,0)
            if move(ch,t) and sv.can_player_uncouple(sh,sw[5]) and cv.can_player_uncouple(ch,cw[5]):
                ch.narrow_rail_couple(cv,cw[5],True);go(9,now)
        elif phase==9:
            if count(sv)==count(cv)==5 and G(sw[5],'parked') and G(cw[5],'parked') and same(sw[5],cw[5]):
                print('HOE COUPLE NET DETACH REPLICATED');go(10,now)
            elif now-mark>5:raise AssertionError('detach replication')
        elif phase==10:
            if now-mark>.7 and sv.can_player_couple(sh,sw[5]) and cv.can_player_couple(ch,cw[5]):
                ch.narrow_rail_couple(cv,cw[5],False);go(11,now)
        elif phase==11:
            if count(sv)==count(cv)==6 and not G(sw[5],'parked') and not G(cw[5],'parked') and same(sw[5],cw[5]):
                print('HOE COUPLE NET REATTACH REPLICATED');finish(True)
            elif now-mark>5:raise AssertionError('reattach replication')
    except Exception as e:print('HOE COUPLE NET FAIL',repr(e),traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play();print('HOE COUPLE NET START')
