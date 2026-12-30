"""Read-only saved natural road reload + actual SIE. No map save or profile mutation."""
import unreal as u, math, hashlib,array,pathlib,time,traceback
V=u.Vector;V2=u.Vector2D;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);w=ue.get_editor_world()
assert w and "Forgebox_RoadNaturalQATest" in w.get_path_name() and not level.is_in_play_in_editor()
source=u.load_class(None,"/Script/HOEWorldBuilderRuntime.HOERoadProfileActor")
land=next(a for a in u.GameplayStatics.get_all_actors_of_class(w,u.Landscape) if a.get_actor_label()=="Forgebox_RoadNatural_SyntheticLandscape")
coords=[V2(-6300.+i*50.,-6300.+j*50.) for j in range(253) for i in range(253)]
def terrain_hash():
    heights=list(u.HoeWorldBuilderLibrary.sample_saved_landscape(land,coords));assert len(heights)==64009 and all(math.isfinite(z) for z in heights)
    return hashlib.sha256(array.array("f",heights).tobytes()).hexdigest()
sha=terrain_hash();print("HOE ROAD NATURAL RELOAD HEIGHT SHA",sha)
def trace(world,p,ignore):
    r=u.SystemLibrary.line_trace_single(world,p+V(0,0,300),p-V(0,0,300),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h.to_tuple() if h and h.to_tuple()[0] else None
def check(world,label):
    actors=u.GameplayStatics.get_all_actors_of_class(world,u.Actor);roads=u.GameplayStatics.get_all_actors_of_class(world,source);assert len(roads)==4
    for a in roads:
        assert G(a,"last_build_valid");p=G(a,"profile");assert G(p,"natural_surface")
        mesh=G(a,"road_mesh");assert mesh.get_num_sections()==3 and mesh.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
        key=a.get_actor_label().removeprefix("Forgebox_RoadNatural_");assert mesh.get_material(0).get_name() in ("M_RoadProfile_"+key,"M_RoadNatural_"+key)
        if mesh.get_material(0).get_name().startswith("M_RoadNatural_"):assert all(mesh.get_material(i)==mesh.get_material(0) for i in range(3))
        q=a.survey_road(False);assert G(q,"valid") and G(q,"missing_samples")==0,G(q,"status")
        s=G(a,"path_spline");half=G(p,"carriageway_width_cm")*.5;lw=G(p,"left_shoulder_cm");rw=G(p,"right_shoulder_cm")
        cols=[-half-lw,-half-lw*.5]+[half*i/3. for i in range(-3,4)]+[half+rw*.5,half+rw]
        n=0;worst=0.;toeworst=0.
        for r in list(G(q,"stations"))[1:-1:4]:
            assert abs(G(r,"left_clearance_cm")-.75)<.02 and abs(G(r,"right_clearance_cm")-.75)<.02
            d=G(r,"distance_cm");c=G(r,"crown_position");t=s.get_direction_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD);length=math.hypot(t.x,t.y);right=V(-t.y/length,t.x/length,0.)
            for i,x in enumerate(cols):
                # Exact outer edge is zero-area ray ambiguity; survey exact toe, probe 0.25cm inside physical strip.
                if i==0:x+=.25
                elif i==len(cols)-1:x-=.25
                pos=c+right*x
                lh=trace(world,pos,[obj for obj in actors if not isinstance(obj,u.LandscapeProxy)])
                rh=trace(world,pos,[obj for obj in actors if obj!=a])
                assert lh and rh and rh[9]==a,(key,i,pos,"land hit",lh,"road hit",rh)
                clearance=rh[5].z-lh[5].z
                crown=half*G(p,"natural_crown_pct")*.01*max(0.,1.-(abs(x)/half)**2)
                rut=max(0.,1.-abs(abs(x)/half-2./3.)*5.);expected=.75+max(0.,crown-G(p,"natural_rut_depth_cm")*rut*rut)
                worst=max(worst,abs(clearance-expected))
                if i in (0,len(cols)-1):toeworst=max(toeworst,abs(clearance-.75))
                n+=1
        # Actual finite-width toe coverage at the interpolation of adjacent authored rows.
        rows=list(G(q,"stations"));edge_err=0.;edge_checks=0
        for j in range(1,len(rows)-2,8):
            A,B=rows[j],rows[j+1]
            cm=(G(A,"crown_position")+G(B,"crown_position"))*.5
            for key in ("left_outer_position","right_outer_position"):
                outer=(G(A,key)+G(B,key))*.5
                d=cm-outer;d.z=0.;length=math.hypot(d.x,d.y);assert length>1.
                inward=V(d.x/length,d.y/length,0.)
                # Exact theoretical toe is surveyed above. Physically bracket boundary by interior and exterior rays.
                hit=trace(world,outer+inward*.5,[obj for obj in actors if obj!=a])
                outside=trace(world,outer-inward*1.5,[obj for obj in actors if obj!=a])
                assert hit and hit[9]==a and not outside,(a.get_actor_label(),key,j,hit,outside)
                edge_err=max(edge_err,abs(hit[5].z-outer.z));edge_checks+=1
        assert edge_err<.5,(a.get_actor_label(),edge_err)
        print("HOE ROAD NATURAL FINITE TOE PASS",a.get_actor_label(),edge_checks,"max cm",edge_err)
        assert worst<.25 and toeworst<.25,(key,worst,toeworst)
        print("HOE ROAD NATURAL "+label+" PASS",key,n,"max cm",worst,"toe cm",toeworst,mesh.get_material(0).get_name())
check(w,"RELOAD")
root=pathlib.Path(r"E:\HOE_5\HOE_U\HOE\Saved\Persistence")
def profiles():return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*.json')}
before=profiles();cfg=u.get_default_object(u.load_class(None,'/Script/HOE.HoeCombatSettings'));props={'bEnableAutoPersistence':False,'bStoryForNewcomers':False,'PersistenceServerUrl':''};old={k:cfg.get_editor_property(k) for k in props}
for k,v in props.items():cfg.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
def restore():
    for k,v in old.items():cfg.set_editor_property(k,v,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    return profiles()==before and terrain_hash()==sha
u.EditorPythonScripting.set_keep_python_script_alive(True);phase=0;mark=time.monotonic();ready=None;handle=None;success=False;busy=False
def callback(dt):
    global phase,mark,ready,handle,success,busy
    if busy:return
    busy=True
    try:
        if phase==0:level.editor_play_simulate();phase=1;mark=time.monotonic()
        elif phase==1:
            gw=ue.get_game_world()
            if gw and "Forgebox_RoadNaturalQATest" in gw.get_path_name():
                if ready is None:ready=time.monotonic()
                elif time.monotonic()-ready>2.:
                    check(gw,"SIE");success=True;phase=2;level.editor_request_end_play()
            elif time.monotonic()-mark>90.:raise RuntimeError("No isolated SIE world")
        elif phase==2 and not level.is_in_play_in_editor():
            print("HOE ROAD NATURAL RELOAD SIE SESSION","PASS" if restore() and success else "FAIL");u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception as e:
        print("HOE ROAD NATURAL RELOAD SIE FAIL",e,traceback.format_exc());success=False
        if level.is_in_play_in_editor():phase=2;level.editor_request_end_play()
        else:restore();u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)
