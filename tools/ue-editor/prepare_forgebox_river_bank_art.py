"""Optional river-bank art dressing in a new duplicate of the verified Landscape fixture; no original map/terrain edits."""
import unreal as u,math,random,time,traceback,pathlib,hashlib,array,collections
V=u.Vector;V2=u.Vector2D;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
BASE="/Game/HOE/Art/Environment/Forgebox/RiverBankArt";SRC="/Game/HOE/Maps/Forgebox_RiverLandscapeLookdevTest";PATH="/Game/HOE/Maps/Forgebox_RiverLandscapeBankArtTest"
eal=u.EditorAssetLibrary;lib=u.HoeWorldBuilderLibrary;ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
assert not level.is_in_play_in_editor() and not eal.does_asset_exist(PATH)
keys=("Shelf","Boulder","Shard","Cobble","Shingle","Snag");paths={k:BASE+"/Meshes/SM_RiverBankArt_"+k for k in keys}
if all(eal.does_asset_exist(p) for p in paths.values()):meshes={k:u.load_asset(p) for k,p in paths.items()}
else:
    assert not any(eal.does_asset_exist(p) for p in paths.values()),"Partial import: inspect before retry"
    p=pathlib.Path(r"E:\HOE_5\HOE_U\tools\ue-editor\import_forgebox_river_bank_art.py");scope={"__name__":"__main__","__file__":str(p)};exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope);meshes=scope["meshes"]
assert all(meshes.values())
p=pathlib.Path(r"E:\HOE_5\HOE_U\tools\ue-editor\build_forgebox_river_bank_surface_materials.py");scope={"__name__":"__main__","__file__":str(p)};exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope);variants=scope["variants"]
assert level.new_level_from_template(PATH,SRC),"NewLevelFromTemplate failed"
w=ue.get_editor_world();assert w and PATH in w.get_path_name() and SRC not in w.get_path_name()
actors=sub.get_all_level_actors();land=next(a for a in actors if a.get_actor_label()=="Forgebox_Lookdev_SyntheticLandscape")
assert isinstance(land,u.LandscapeProxy)
rivers=[next(a for a in actors if a.get_actor_label()=="Forgebox_Lookdev_"+k) for k in ("Calm","Torrent")]
assert all(G(a,"last_build_valid") for a in rivers)
# Only this template copy receives new optional ground materials. Original lookdev water and terrain height are retained.
S(land,"landscape_material",variants["landscape"]);assert G(land,"landscape_material")==variants["landscape"]
for a in rivers:
    old_water=G(a,"water_material")
    for k in ("bank_material","wet_bank_material","bed_material"):S(a,k,variants[k])
    a.rebuild_river();assert G(a,"last_build_valid") and G(a,"water_material")==old_water
HEIGHT_SHA="d28551baa86ed9543665aa2819468bfc1e05267ff86b0fa622c5364799090126"
coords=[V2(-6300.+i*50.,-3150.+j*50.) for j in range(127) for i in range(253)]
def heightsha():
    z=list(lib.sample_saved_landscape(land,coords));assert len(z)==32131 and all(math.isfinite(x) for x in z)
    return hashlib.sha256(array.array("f",z).tobytes()).hexdigest()
def trace(p,a):
    ignore=[x for x in sub.get_all_level_actors() if x not in (land,a)]
    r=u.SystemLibrary.line_trace_single(w,p+V(0,0,1500),p-V(0,0,1500),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    if not h or not h.to_tuple()[0]:return None
    t=h.to_tuple();assert t[9] in (land,a),t[9];return t[5]
def survey():
    results=[]
    for a in rivers:
        q=a.survey_river_terrain(10000.);assert G(q,"valid") and G(q,"missing_samples")==0
        results.append((G(q,"landscape_hits"),G(q,"max_cut_cm"),G(q,"max_fill_cm")))
    assert [r[0] for r in results]==[471,507];return results
rng=random.Random(47913);placed=[];stats=collections.Counter();records=[]
size={k:m.get_bounding_box().max-m.get_bounding_box().min for k,m in meshes.items()}
def frame(a,d):
    s=G(a,"path_spline");p=G(a,"profile");L=s.get_spline_length();d=max(300.,min(L-300.,d))
    c=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)
    tang=s.get_direction_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD);n=math.hypot(tang.x,tang.y);assert n>1.e-5;tang=V(tang.x/n,tang.y/n,0.)
    right=V(-tang.y,tang.x,0.);sc=s.get_scale_at_distance_along_spline(d)
    return c,tang,right,.5*G(p,"water_width_cm")*sc.y,G(p,"bank_width_cm")*sc.y
scales={"Shelf":(.60,1.10),"Boulder":(.48,.95),"Shard":(.48,.96),"Cobble":(.65,1.45),"Shingle":(.78,1.28),"Snag":(.65,1.02)}
def place(a,river_idx,key,d,side,zone,serial):
    c,t,r,half,bank=frame(a,d);sc=rng.uniform(*scales[key]);rad=.5*max(size[key].x,size[key].y)*sc;h=size[key].z*sc
    # Never occupy the main current. Crest pieces may bridge the documented visual clearance gap, no actual terrain fill.
    if zone=="edge":off=half+rng.uniform(-.12,.24)*bank
    elif zone=="crest":off=half+bank+rng.uniform(-.19,.15)*bank
    else:off=half+rng.uniform(.36,1.05)*bank
    off=max(off,.76*half+rad)
    p=c+r*(off*side);support=trace(p,a)
    if support is None:return False
    if any((p.x-q.x)**2+(p.y-q.y)**2 < (.58*(rad+qr))**2 for q,qr in placed):return False
    # Embed the pivot slightly in the physical bank surface; all props are decorative/noncolliding.
    embed=max(1.,min(15.,h*rng.uniform(.12,.22)));position=V(p.x,p.y,support.z-embed)
    yaw=math.degrees(math.atan2(t.y,t.x))+rng.uniform(-35.,35.)+(rng.uniform(-100.,100.) if key in ("Shard","Cobble","Boulder") else 0.)
    actor=sub.spawn_actor_from_class(u.StaticMeshActor,position,u.Rotator(yaw=yaw));assert actor
    actor.set_actor_label("Forgebox_BankArt_%d_%s_%03d"%(river_idx,key,serial));actor.set_folder_path("Forgebox_RiverBankArt")
    comp=actor.get_component_by_class(u.StaticMeshComponent);assert comp and comp.set_static_mesh(meshes[key])
    comp.set_collision_profile_name("NoCollision");actor.set_actor_scale3d(V(sc,sc,sc));actor.set_actor_location(position,False,True)
    actual=actor.get_actor_location();assert (actual-position).length()<.1 and comp.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    assert abs(off)-rad>=.76*half-.001 and actual.z<=support.z and support.z-actual.z<=15.001
    placed.append((position,rad));stats[(river_idx,key)]+=1;records.append((river_idx,key,zone,position,embed));return True

# Existing project vegetation adds natural margin clumps; source meshes are read-only and no foliage is scattered outside this test copy.
veg={k:u.load_asset("/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_"+k) for k in ("Grass","Reeds","Shrub")};assert all(veg.values())
veg_counts=collections.Counter();veg_positions=[]
def place_veg(a,idx,key,d,side,serial):
    c,t,r,half,bank=frame(a,d);mesh=veg[key];b=mesh.get_bounding_box();sz=b.max-b.min;assert sz.z>1.
    desired=rng.uniform(35.,72.) if key!="Shrub" else rng.uniform(65.,108.)
    sc=max(.18,min(2.5,desired/sz.z));actualh=sz.z*sc
    if actualh<15. or actualh>140.:return False
    radius=max(sz.x,sz.y)*sc*.5;off=half+bank+rng.uniform(-15.,135.)+radius*.4
    p=c+r*(off*side);support=trace(p,a)
    if support is None:return False
    if any((p.x-q.x)**2+(p.y-q.y)**2 < 22.**2 for q in veg_positions):return False
    z=support.z-b.min.z*sc-2.;pos=V(p.x,p.y,z);actor=sub.spawn_actor_from_class(u.StaticMeshActor,pos,u.Rotator(yaw=rng.uniform(-180.,180.)));assert actor
    actor.set_actor_label("Forgebox_BankArt_Veg_%d_%s_%03d"%(idx,key,serial));actor.set_folder_path("Forgebox_RiverBankArt/Vegetation")
    comp=actor.get_component_by_class(u.StaticMeshComponent);assert comp and comp.set_static_mesh(mesh);comp.set_collision_profile_name("NoCollision");actor.set_actor_scale3d(V(sc,sc,sc));actor.set_actor_location(pos,False,True)
    assert (actor.get_actor_location()-pos).length()<.1 and comp.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    veg_positions.append(pos);veg_counts[(idx,key)]+=1;return True
def decorate():
    before=heightsha();assert before==HEIGHT_SHA;prior=survey();serial=0
    for idx,a in enumerate(rivers):
        s=G(a,"path_spline");s.set_draw_debug(False)
        L=s.get_spline_length()
        for side in (-1.,1.):
            d=rng.uniform(420.,700.)
            while d<L-450.:
                # Separate occasional large irregular rock outcrops; narrower torrent gets more shingle/rocks than calm.
                key=rng.choice(("Shelf","Boulder","Shard","Cobble") if idx==0 else ("Shelf","Boulder","Shard","Shelf","Shard"))
                zone=rng.choice(("edge","bank","crest"));place(a,idx,key,d,side,zone,serial);serial+=1
                for j in range(2 if idx==0 else 3):
                    small=rng.choice(("Cobble","Shingle","Shingle","Shard"))
                    place(a,idx,small,d+rng.uniform(-155.,155.),side,rng.choice(("crest","edge","bank")),serial);serial+=1
                d+=rng.uniform(570.,930.) if idx==0 else rng.uniform(390.,730.)
            # Natural driftwood on outside bank at a few varied intervals, never centered in water.
            for f in ((.17,.43,.72) if idx==0 else (.28,.76)):
                place(a,idx,"Snag",L*f+rng.uniform(-170.,170.),side,"bank",serial);serial+=1
        # Group grass/reeds along the irregular crest of the calmer river, sparer vegetation by rapids.
        for side in (-1.,1.):
            d=rng.uniform(400.,750.)
            while d<L-450.:
                for j in range(3 if idx==0 else 2):
                    key=rng.choice(("Grass","Grass","Reeds","Shrub") if idx==0 else ("Grass","Reeds","Reeds","Shrub"))
                    place_veg(a,idx,key,d+rng.uniform(-85.,85.),side,serial);serial+=1
                d+=rng.uniform(280.,530.) if idx==0 else rng.uniform(520.,900.)
    assert len(veg_positions)>50,veg_counts
    print("HOE RIVER BANK ART VEGETATION",len(veg_positions),dict(veg_counts),"existing read-only props, trace-supported, no collision")
    assert len(records)>=75 and all(any(k[1]==n for k in stats) for n in keys),stats
    assert survey()==prior and heightsha()==before==HEIGHT_SHA
    print("HOE RIVER BANK ART PLACEMENT PASS",len(records),dict(stats),"terrain SHA unchanged",before,"survey",prior,"all noncolliding, bottom supports traced, main current kept clear")
    assert level.save_current_level();print("HOE RIVER BANK ART COPY SAVED",PATH,len(sub.get_all_level_actors()))
    sub.set_selected_level_actors([])

# Three close actual views show irregular pieces at a useful scale; overview retains the context of test geometry.
def close_view(idx,frac,side,offset,height):
    a=rivers[idx];s=G(a,"path_spline");c,t,r,half,bank=frame(a,s.get_spline_length()*frac)
    aim=c+r*(side*(half+.5*bank));aim.z+=25.
    cam=aim-t*offset+r*(side*max(250.,bank+180.))+V(0,0,height)
    return aim,cam
views=[]
for label,idx,frac,side,offset,height in (("CalmBank",0,.45,-1.,650.,260.),("TorrentBank",1,.45,-1.,560.,250.),("BankDetail",0,.27,1.,280.,165.)):
    aim,cam=close_view(idx,frac,side,offset,height);views.append((label,aim,cam))
views.append(("Overview",V(0,100,260),V(-3000,3500,3100)))
u.EditorPythonScripting.set_keep_python_script_alive(True);phase=0;mark=time.monotonic();handle=None;busy=False;idx=0
def callback(dt):
    global phase,mark,handle,busy,idx
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==0 and now-mark>4.:
            decorate();phase=1;mark=now
        elif phase==1 and now-mark>12.:
            label,aim,cam=views[idx];u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));phase=2;mark=now
        elif phase==2 and now-mark>2.:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1");print("HOE RIVER BANK ART SHOT",views[idx][0]);phase=3;mark=now
        elif phase==3 and now-mark>2.:
            idx+=1
            if idx==len(views):
                print("HOE RIVER BANK ART SESSION PASS");u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=1;mark=now-12.
    except Exception as e:
        print("HOE RIVER BANK ART FAIL",e,traceback.format_exc())
        if handle is not None:u.unregister_slate_post_tick_callback(handle);handle=None
        u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)




