'''Real possessed pawn detach, drive away, reverse to exact shunt gap, exterior E reattach; no teleport.''' 
import unreal as u,time,hashlib,traceback,math,os
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
w=ue.get_editor_world();std='Forgebox_StandardSteamPlayTest' in w.get_path_name() or 'Forgebox_StandardCollisionSweepTest' in w.get_path_name()
assert std or 'Forgebox_NarrowRailCouplingTest' in w.get_path_name() or 'Forgebox_NarrowCollisionSweepTest' in w.get_path_name() or 'Forgebox_NarrowMultiCollisionTest' in w.get_path_name()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'))
old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
root=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Persistence')
def hashes():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=hashes();u.EditorPythonScripting.set_keep_python_script_alive(True)
phase=-1;mark=0.;start=time.monotonic();handle=None;result='FAIL';lead=hero=pc=tail=None;cars=[];walk=[];wheel=[];blocker=None
cl=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
def m():return G(lead,'motion')
def speed():return G(m(),'speed_cm_s')
def travel():return G(m(),'signed_travel_cm')
def action(a,value=1.):assert u.HOEForgeboxRailAuthoring.test_inject_rail_action(pc,a,value),a
def go(i,now):
    global phase,mark
    phase=i;mark=now;print('HOE SHUNT PHASE',phase,travel() if lead else None,speed() if lead else None)
def move(t):
    a=hero.get_actor_location();d=V(t.x-a.x,t.y-a.y,0);dist=math.hypot(d.x,d.y)
    if dist<12:return True
    hero.add_movement_input(d/dist,min(1.,dist/45.),True);return False
def follow():
    if walk and move(walk[0]):walk.pop(0)
    return not walk
def pin(w,which):return u.MathLibrary.transform_location(G(w,'visual').get_world_transform(),G(w,which))
def joint():
    cs=list(G(lead,'consist_wagons'))
    if tail in cs:cs=cs[:cs.index(tail)]
    if cs:a=pin(cs[-1],'rear_link_pivot')
    elif std:a=u.MathLibrary.transform_location(lead.get_actor_transform(),V(-G(lead,'rear_coupler_offset_cm'),0,100))
    else:a=u.MathLibrary.transform_location(G(lead,'visual').get_world_transform(),V(G(lead,'rear_coupler_offset_cm'),0,84.5))
    return a,pin(tail,'front_link_pivot')
def sidejoint():
    a,b=joint();return V((a.x+b.x)*.5,baseline+side*clear,0)
def walkto(t):
    global walk
    q=hero.get_actor_location();walk=[V(q.x,baseline+side*clear,0),V(t.x,baseline+side*clear,0),t]
def snapshot_wheels():
    global wheel
    wheel=[]
    if not std:return
    for a in [lead]+list(G(lead,'consist_wagons')):
        for p,c in zip(G(a,'standard_parts'),G(a,'standard_components')):
            if G(p,'role')!=u.HOEStandardRailRenderRole.WHEELSET:continue
            tf=c.get_world_transform();r=G(p,'wheel_radius_cm');center=c.get_world_location()
            markers=[u.MathLibrary.inverse_transform_location(tf,center+V(0,sign*75.25,-r)) for sign in (-1,1)]
            wheel.append((a,c,r,center,markers))
def signed_wheels(direction):
    if not std:return
    for a,c,r,before,markers in wheel:
        center=c.get_world_location();delta=center-before
        assert delta.x*direction>0.5,(a.get_name(),delta)
        for v in markers:
            q=u.MathLibrary.transform_location(c.get_world_transform(),v)-center
            assert q.x*direction<-.1,(a.get_name(),c.get_name(),direction,q,delta)
    print('HOE SHUNT WHEEL SIGN PASS',direction,len(wheel)*2,'tread markers')
    ps=list(zip(G(lead,'standard_parts'),G(lead,'standard_components')))
    drivers=sorted([(p,c) for p,c in ps if '_Driver_' in G(p,'mesh').get_name()],key=lambda x:G(x[0],'pivot').x)
    assert len(drivers)==3
    rods=0
    for p,c in ps:
        role=G(p,'role')
        if role not in (u.HOEStandardRailRenderRole.SIDE_ROD,u.HOEStandardRailRenderRole.CONNECTING_ROD):continue
        dp,dc=drivers[-1 if role==u.HOEStandardRailRenderRole.CONNECTING_ROD else 0];base=G(p,'crank_base')+V(0,G(p,'pivot').y-G(dp,'pivot').y,0)
        pin=u.MathLibrary.transform_location(dc.get_world_transform(),base)
        assert u.MathLibrary.vector_distance(pin,c.get_world_location())<1.0,('rod pin phase',G(p,'mesh').get_name(),pin,c.get_world_location())
        if role==u.HOEStandardRailRenderRole.CONNECTING_ROD:
            end=u.MathLibrary.transform_location(c.get_world_transform(),G(p,'crosshead')-G(p,'pivot'));local=u.MathLibrary.inverse_transform_location(lead.get_actor_transform(),end)
            assert abs(local.z-G(p,'crosshead').z)<1. and abs(local.y-G(p,'crosshead').y)<1.,('rod slider',local,G(p,'crosshead'))
        rods+=1
    assert rods==4
    print('HOE SHUNT ACTUAL ROD PHASE PASS',direction,rods)
def probe_links(expected):
    linked=[]
    for c in lead.get_components_by_class(u.StaticMeshComponent):
        mesh=c.get_editor_property('static_mesh');name=mesh.get_name() if mesh else ''
        if 'Coupling_LinkEye' in name or 'Coupling_LinkStem' in name or 'R479_CouplingLink' in name:
            if c.is_visible():linked.append(c)
    assert len(linked)==expected*(3 if std else 1),(len(linked),expected)
    if expected and tail in list(G(lead,'consist_wagons')):
        a,b=joint();mid=(a+b)*.5
        assert min(u.MathLibrary.vector_distance(x.get_world_location(),mid) for x in linked)<35.,(a,b,[(x.get_name(),x.get_world_location()) for x in linked])
    print('HOE SHUNT ACTUAL CONNECTOR VISIBILITY PASS',expected,len(linked))
def probe_buffers(travel_cm):
    if not std:return
    heads=[x for x in tail.get_components_by_class(u.StaticMeshComponent) if x.get_editor_property('static_mesh') and 'BufferHead_Front' in x.get_editor_property('static_mesh').get_name()]
    assert len(heads)==2,(tail.get_name(),len(heads));family=next(k for k in ('Tender','DayCoach','CompartmentCoach','MailCoach','Boxcar','Flatcar','Gondola') if k in heads[0].get_editor_property('static_mesh').get_name())
    pivot={'Tender':383.,'DayCoach':1036.,'CompartmentCoach':1036.,'MailCoach':886.,'Boxcar':736.,'Flatcar':786.,'Gondola':636.}[family]
    assert all(abs(G(c,'relative_location').x-pivot-travel_cm)<.4 for c in heads),[(c.get_name(),G(c,'relative_location')) for c in heads]
    print('HOE SHUNT ACTUAL BUFFER HEAD PASS',family,travel_cm)
def probe_shell(a):
    world=ue.get_game_world();ignored=[x for x in u.GameplayStatics.get_all_actors_of_class(world,u.Actor) if x!=a]
    tf=a.get_actor_transform();x=0 if std else 55;z=155 if std else 125
    def trace(A,B):
        data=u.SystemLibrary.line_trace_single(world,u.MathLibrary.transform_location(tf,A),u.MathLibrary.transform_location(tf,B),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignored,u.DrawDebugTrace.NONE,True)
        if isinstance(data,tuple):data=data[1]
        return data.to_tuple() if data else None
    q=trace(V(x,300,z),V(x,0,z));assert q and q[0],('missing physical shell',a.get_name(),q)
    if std and any(G(p,'mesh').get_name().endswith('_Roof') for p in G(a,'standard_parts')):
        q=trace(V(0,0,550),V(0,0,250));assert q and q[0] and q[5].z>a.get_actor_location().z+330.,('missing roof',a.get_name(),q)
    print('HOE SHUNT ACTUAL SHELL PASS',a.get_name(),G(a,'parked'))
def create_blocker(world):
    A=pin(tail,'rear_link_pivot');out=-tail.get_actor_forward_vector();loc=A+out*(230. if std else 170.);loc.z=tail.get_actor_location().z+135.
    obj=next(a for a in u.GameplayStatics.get_all_actors_of_class(world,u.StaticMeshActor) if a.get_actor_label()=='Forgebox_ConsistSweepBlocker')
    assert obj.set_actor_location(loc,False,True);assert u.MathLibrary.vector_distance(obj.get_actor_location(),loc)<.1
    print('HOE SHUNT EXTERNAL BLOCKER',obj.get_actor_location(),A);return obj
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL';level.editor_request_end_play()
def tick(dt):
    global phase,mark,lead,hero,pc,tail,cars,baseline,clear,side,parked,initial,away,initial_count,wheel_start,blocker,block_start,block_tail,block_loc,midcar,midstart
    try:
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert hashes()==before
            print('HOE SHUNT LIVE',result,'profile hashes unchanged',len(before));u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if time.monotonic()-start>180:raise RuntimeError('timeout phase '+str(phase))
        world=ue.get_game_world()
        if not world:return
        now=u.GameplayStatics.get_time_seconds(world)
        if phase==-1:
            if now<3:return
            hero=u.GameplayStatics.get_player_pawn(world,0);pc=u.GameplayStatics.get_player_controller(world,0)
            ls=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailVehiclePrototype'))
            lead=next((x for x in ls if G(x,'standard_gauge_vehicle')==std),None)
            if not hero or not lead or not G(m(),'ready'):return
            baseline=lead.get_actor_location().y;clear=220. if std else 160.;side=1. if hero.get_actor_location().y>baseline else -1.
            cs=list(G(lead,'consist_wagons'));allcars=u.GameplayStatics.get_all_actors_of_class(world,cl('HOERailWagonPrototype'))
            if std:tail=cs[-1];walkto(sidejoint());go(1,now)
            else:
                tail=min((x for x in allcars if G(x,'parked')),key=lambda x:abs(x.get_actor_location().x-lead.get_actor_location().x));walkto(sidejoint());go(0,now)
        elif phase==0:
            if follow():
                assert lead.can_player_couple(hero,tail),(hero.get_actor_location(),joint());action('IA_Interact');go(1,now)
        elif phase==1:
            assert G(lead,'driver')!=hero,'E incorrectly boarded instead of coupling'
            if tail in list(G(lead,'consist_wagons')) and follow() and now-mark>.8:
                initial_count=len(G(lead,'consist_wagons'));assert os.environ.get('HOE_SWEEP_TEST')!='1' or initial_count>=3,initial_count;probe_shell(tail);probe_links(initial_count);assert lead.can_player_uncouple(hero,tail),(hero.get_actor_location(),joint());action('IA_Interact');go(2,now)
        elif phase==2:
            if now-mark>4 and not G(tail,'parked'):raise AssertionError('E did not detach after cooldown')
            if G(tail,'parked'):
                assert len(G(lead,'consist_wagons'))==initial_count-1;probe_shell(tail);parked=tail.get_actor_transform();initial=travel();walkto(lead.get_driver_entry_world());go(3,now)
        elif phase==3:
            if follow():
                assert lead.can_board_driver(hero),(hero.get_actor_location(),lead.get_driver_entry_world());action('IA_Interact');go(4,now)
        elif phase==4:
            if G(lead,'driver')==hero:
                snapshot_wheels();wheel_start=travel();action('IA_MoveForward');go(5,now)
        elif phase==5:
            if travel()-wheel_start>12:
                signed_wheels(1);go(6,now)
        elif phase==6:
            if travel()-initial>650:action('IA_DebugSpawnBotSwarm');go(7,now)
        elif phase==7:
            if speed()<.01:
                away=travel();assert away-initial>500;assert u.MathLibrary.vector_distance(tail.get_actor_location(),parked.translation)<.05
                snapshot_wheels();wheel_start=travel();action('IA_MoveForward',-1.);go(8,now)
        elif phase==8:
            if wheel_start-travel()>12:signed_wheels(-1);go(9,now)
        elif phase==9:
            if speed()<.01 and G(lead,'driver_notch')==0:
                assert abs(travel()-initial)<1.5,(travel(),initial);assert G(lead,'shunt_ready_wagon')==tail,(G(lead,'shunt_ready_wagon'),tail)
                a,b=joint();gap=u.MathLibrary.vector_distance(a,b);assert abs(gap-G(lead,'coupler_pin_gap_cm'))<2.,gap
                assert u.MathLibrary.vector_distance(tail.get_actor_location(),parked.translation)<.05
                print('HOE SHUNT EXACT GAP PASS',gap,'departure cm',away-initial);go(90,now)
        elif phase==90:
            if now-mark>.4:probe_links(initial_count-1);probe_buffers(8.);action('IA_Interact');go(10,now)
        elif phase==10:
            if G(lead,'driver') is None:walkto(sidejoint());go(11,now)
        elif phase==11:
            if follow():
                assert lead.can_player_couple(hero,tail),(hero.get_actor_location(),joint());action('IA_Interact');go(12,now)
        elif phase==12:
            if not G(tail,'parked') and len(G(lead,'consist_wagons'))==initial_count and now-mark>.4:
                assert abs(tail.get_actor_location().x-parked.translation.x)<2;probe_shell(tail);probe_links(initial_count);probe_buffers(2.);print('HOE SHUNT REAL E REATTACH PASS',hero.get_actor_location())
                if os.environ.get('HOE_SWEEP_TEST')=='1':walkto(lead.get_driver_entry_world());go(13,now)
                else:finish(True)
        elif phase==13:
            if follow():assert lead.can_board_driver(hero);action('IA_Interact');go(14,now)
        elif phase==14:
            if G(lead,'driver')==hero:initial=travel();wheel_start=travel();snapshot_wheels();action('IA_MoveForward');go(15,now)
        elif phase==15:
            if wheel and travel()-wheel_start>12:signed_wheels(1);wheel.clear()
            if travel()-initial>900:action('IA_DebugSpawnBotSwarm');go(16,now)
        elif phase==16:
            if speed()<.01:
                blocker=create_blocker(world);block_loc=blocker.get_actor_location();block_start=travel();block_tail=tail.get_actor_location();wheel_start=travel();snapshot_wheels();action('IA_MoveForward',-1.);go(17,now)
        elif phase==17:
            if wheel and wheel_start-travel()>12:signed_wheels(-1);wheel.clear()
            if now-mark>1 and speed()<.01 and G(lead,'driver_notch')==0:
                d=block_start-travel();assert 5<d<400,(d,block_start,travel());assert u.MathLibrary.vector_distance(blocker.get_actor_location(),block_loc)<.01
                assert u.MathLibrary.vector_distance(block_tail,tail.get_actor_location())>5
                print('HOE SHUNT FULL CONSIST TAIL OBSTACLE STOP PASS',d,block_loc,tail.get_actor_location())
                cs=list(G(lead,'consist_wagons'));i=len(cs)//2;midcar=cs[i];a=pin(midcar,'front_link_pivot')
                if i:b=pin(cs[i-1],'rear_link_pivot')
                elif std:b=u.MathLibrary.transform_location(lead.get_actor_transform(),V(-G(lead,'rear_coupler_offset_cm'),0,100))
                else:b=u.MathLibrary.transform_location(G(lead,'visual').get_world_transform(),V(G(lead,'rear_coupler_offset_cm'),0,84.5))
                q=(a+b)*.5;block_loc=V(q.x,q.y+(90. if std else 70.),midcar.get_actor_location().z+135.)
                blocker.set_actor_scale3d(V(.06,.6,1.) if std else V(.03,.4,.7));assert blocker.set_actor_location(block_loc,False,True)
                midstart=midcar.get_actor_location();block_start=travel();go(18,now)
        elif phase==18:
            if now-mark>.8:action('IA_MoveForward');go(19,now)
        elif phase==19:
            if now-mark>1. and speed()<.01 and G(lead,'driver_notch')==0:
                d=travel()-block_start;assert 1<d<100,(d,block_start,travel());assert u.MathLibrary.vector_distance(blocker.get_actor_location(),block_loc)<.01
                assert u.MathLibrary.vector_distance(midstart,midcar.get_actor_location())>1
                print('HOE SHUNT FULL CONSIST MIDDLE FORWARD OBSTACLE STOP PASS',d,midcar.get_actor_name_or_label() if hasattr(midcar,'get_actor_name_or_label') else midcar.get_name());finish(True)
    except Exception as e:print('HOE SHUNT LIVE FAIL',repr(e),traceback.format_exc());finish(False)
handle=u.register_slate_post_tick_callback(tick);level.editor_request_begin_play();print('HOE SHUNT REAL PLAY START',std)