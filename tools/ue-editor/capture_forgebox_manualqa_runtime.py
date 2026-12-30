'''Runtime SIE visual evidence of verified rail art, no level save; profile guarded.'''
import unreal as u,time,hashlib,traceback,shutil,os
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
map_names=['Forgebox_StandardSteamPlayTest','Forgebox_StandardTurnoutPlayTest','Forgebox_NarrowRailPlayTest','Forgebox_NarrowMultiCollisionTest']
signals_only=os.environ.get('HOE_VISUAL_SIGNALS_ONLY')=='1';signal_label=os.environ.get('HOE_SIGNAL_CAPTURE_LABEL','After');assert signal_label in ('Before','After')
assert map_names[0] in ue.get_editor_world().get_path_name() and not level.is_in_play_in_editor()
if signals_only:map_names=['Forgebox_StandardTurnoutPlayTest','Forgebox_NarrowRailPlayTest']
root=Path(r'E:\HOE_5\HOE_U\HOE');maps=[root/'Content'/'HOE'/'Maps'/(x+'.umap') for x in map_names]
profile=root/'Saved'/'Persistence'
def dig(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def profile_hash():return {str(p.relative_to(profile)):dig(p) for p in profile.rglob('*.json')}
protected={str(p):dig(p) for p in maps};p_before=profile_hash()
config=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'));old={k:G(config,k) for k in ('bEnableAutoPersistence','bStoryForNewcomers','PersistenceServerUrl')}
for k,x in zip(old,(False,False,'')):config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
shots=root/'Saved'/'Screenshots'/'WindowsEditor'
def names():return {x.name for x in shots.glob('HighresScreenshot*.png')}|{x.name for x in shots.glob('HighResScreenshot*.png')}
before=names(); cl=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
phase=0;map_i=0;view_i=0;views=[];mark=time.monotonic();start=mark;handle=None;result='FAIL'
if signals_only:assert level.load_level('/Game/HOE/Maps/'+map_names[0])
elif os.environ.get('HOE_VISUAL_REMAINING')=='1':
    map_i=1;assert level.load_level('/Game/HOE/Maps/'+map_names[map_i])
def actors(w,n):return u.GameplayStatics.get_all_actors_of_class(w,cl(n))
def components(a,needle):return [c for c in a.get_components_by_class(u.StaticMeshComponent) if G(c,'static_mesh') and needle in G(c,'static_mesh').get_name() and c.is_visible()]
def pt(a,x,y,z):return u.MathLibrary.transform_location(a.get_actor_transform(),V(x,y,z))
def make_views(w):
    if signals_only:
        a=actors(w,'HOEStandardRailTurnout' if map_i==0 else 'HOERailTurnoutVisual')[0];out=[]
        parts=[x for x in a.get_components_by_class(u.TextRenderComponent) if x.get_name().startswith('ProtectionSign') and x.is_visible()]
        for state in ('GO','STOP'):
            sign=next(x for x in parts if state in str(G(x,'text')));p=sign.get_world_location();f=sign.get_forward_vector();label=('Standard35m' if map_i==0 else 'Narrow22m')+'_'+state+'_'+signal_label
            print('HOE RAIL RUNTIME SIGNAL SHOT',label,str(G(sign,'text')));out.append((label,p+f*330+V(0,0,60),p))
        return out
    if map_i==0:
        lead=actors(w,'HOEStandardRailVehicle')[0];s=components(lead,'BoilerSaddleStructure');links=components(lead,'Coupling_LinkStem');assert len(s)==1 and len(links)==7
        q=min((c.get_world_location() for c in links),key=lambda p:u.MathLibrary.vector_distance(p,lead.get_actor_location()))
        print('HOE RAIL RUNTIME SADDLE/LINK ART',len(s),len(links))
        return [('Standard_Saddle',pt(lead,420,-420,165),pt(lead,330,0,180)),('Standard_LinkBuffers',q+V(0,-320,145),q+V(0,0,12))]
    if map_i==1:
        a=actors(w,'HOEStandardRailTurnout')[0];hut=components(a,'KeeperHut_Body');assert len(hut)==1
        q=hut[0].get_world_location();sign=next(x for x in a.get_components_by_class(u.TextRenderComponent) if x.get_name()=='ProtectionSign0');p=sign.get_world_location();f=sign.get_forward_vector()
        print('HOE RAIL RUNTIME HUT/SIGNAL ART',q,str(G(sign,'text')))
        return [('Standard_KeeperHut',q+V(450,-450,270),q+V(0,0,120)),('Standard_Signal35m',p+f*330+V(0,0,60),p)]
    if map_i==2:
        a=actors(w,'HOERailTurntablePrototype')[0];wings=components(a,'CircularWings');assert len(wings)==1
        q=a.get_actor_location();sw=actors(w,'HOERailTurnoutVisual')[0];frog=G(sw,'classic_frog');assert frog.is_visible()
        p=pt(sw,1030,-42,15);print('HOE RAIL RUNTIME DISK/FROG ART',q,p)
        return [('Narrow_WalkableDisk',q+V(560,-650,540),q+V(0,0,35)),('Narrow_FixedFrog',p+V(140,-220,190),p)]
    lead=actors(w,'HOERailVehiclePrototype')[0];links=components(lead,'R479_CouplingLink');assert len(links)==3
    q=min((c.get_world_location() for c in links),key=lambda p:u.MathLibrary.vector_distance(p,lead.get_actor_location()));print('HOE RAIL RUNTIME NARROW LINK ART',len(links),q)
    return [('Narrow_Link',q+V(-65,-195,95),q+V(0,0,-12))]
def finish(ok):
    global phase,result
    phase=99;result='PASS' if ok else 'FAIL'
    if level.is_in_play_in_editor():level.editor_request_end_play()
def tick(dt):
    global phase,map_i,view_i,views,mark,before,handle
    try:
        now=time.monotonic()
        if phase==99:
            if level.is_in_play_in_editor():return
            for k,x in old.items():config.set_editor_property(k,x,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
            assert profile_hash()==p_before and protected=={str(p):dig(p) for p in maps};print('HOE RAIL RUNTIME CAPTURE',result,'protected maps/profile',len(protected),len(p_before));u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False);phase=100;return
        if now-start>210:raise RuntimeError('capture timeout '+str((map_i,view_i,phase)))
        if phase==0:
            sub.set_selected_level_actors([]);level.editor_play_simulate();mark=now;phase=1
        elif phase==1:
            w=ue.get_game_world()
            if not w or now-mark<5:return
            views=make_views(w);view_i=0;phase=2
        elif phase==2:
            label,cam,aim=views[view_i];u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));mark=now;phase=3
        elif phase==3 and now-mark>4.:
            u.SystemLibrary.execute_console_command(ue.get_editor_world(),'HighResShot 1');mark=now;phase=4
        elif phase==4:
            fresh=names()-before
            if len(fresh)==1 and now-mark>1.5:
                n=next(iter(fresh));src=shots/n;dest=shots/('Forgebox_ManualQA_'+views[view_i][0]+'_20261229.png');assert src.stat().st_size>10000;shutil.copy2(src,dest);before.add(n);print('HOE RAIL RUNTIME SCREENSHOT',dest,dest.stat().st_size);view_i+=1
                if view_i<len(views):phase=2
                else:level.editor_request_end_play();phase=5;mark=now
            elif now-mark>20:raise RuntimeError(('screenshot timeout',fresh))
        elif phase==5:
            if level.is_in_play_in_editor():return
            map_i+=1
            if map_i==len(map_names):finish(True);return
            phase=6 # level load pumps Slate callbacks; prevent reentrant map advancement
            assert level.load_level('/Game/HOE/Maps/'+map_names[map_i]);phase=0
    except Exception as e:print('HOE RAIL RUNTIME CAPTURE FAIL',repr(e),traceback.format_exc());finish(False)
u.EditorPythonScripting.set_keep_python_script_alive(True);handle=u.register_slate_post_tick_callback(tick);print('HOE RAIL RUNTIME CAPTURE START')