"""One focused visual correction: replace only the 45 glaring orange Shrub placeholders on the already separate art copy."""
import unreal as u,math,random,time,traceback,hashlib,array,collections
PATH="/Game/HOE/Maps/Forgebox_RiverLandscapeBankArtTest";V=u.Vector;V2=u.Vector2D;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world()
assert w and PATH in w.get_path_name() and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();land=next(a for a in actors if a.get_actor_label()=="Forgebox_Lookdev_SyntheticLandscape")
rivers=[next(a for a in actors if a.get_actor_label()=="Forgebox_Lookdev_"+k) for k in ("Calm","Torrent")]
HEIGHT_SHA="d28551baa86ed9543665aa2819468bfc1e05267ff86b0fa622c5364799090126"
coords=[V2(-6300.+i*50.,-3150.+j*50.) for j in range(127) for i in range(253)]
def sha():
    z=list(u.HoeWorldBuilderLibrary.sample_saved_landscape(land,coords));assert len(z)==32131 and all(math.isfinite(x) for x in z)
    return hashlib.sha256(array.array("f",z).tobytes()).hexdigest()
def survey():
    out=[]
    for a in rivers:
        q=a.survey_river_terrain(10000.);assert G(q,"valid") and G(q,"missing_samples")==0
        out.append((G(q,"landscape_hits"),G(q,"max_cut_cm"),G(q,"max_fill_cm")))
    assert [x[0] for x in out]==[471,507];return out

def trace(p,a):
    ignore=[x for x in actors if x not in (land,a)]
    r=u.SystemLibrary.line_trace_single(w,p+V(0,0,1500),p-V(0,0,1500),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r;assert h and h.to_tuple()[0] and h.to_tuple()[9] in (land,a),p
    return h.to_tuple()[5]
mesh={}
for key in ("Grass","Reeds"):mesh[key]=u.load_asset("/Game/HOE/Art/Environment/Ashwood/Meshes/SM_Ashwood_"+key)
for key in ("Boulder","Cobble","Shard","Shelf","Shingle"):mesh[key]=u.load_asset("/Game/HOE/Art/Environment/Forgebox/RiverBankArt/Meshes/SM_RiverBankArt_"+key)
assert all(mesh.values());rng=random.Random(47913)
shrubs=[]
for a in actors:
    if not a.get_actor_label().startswith("Forgebox_BankArt_Veg_"):continue
    c=a.get_component_by_class(u.StaticMeshComponent);m=G(c,"static_mesh")
    if m.get_name()=="SM_Ashwood_Shrub":shrubs.append(a)
assert len(shrubs)==45,len(shrubs)
prior=survey();assert sha()==HEIGHT_SHA
stats=collections.Counter();oldposes=[]
with u.ScopedEditorTransaction("Replace orange placeholder vegetation on river art test copy only"):
    for i,a in enumerate(sorted(shrubs,key=lambda a:a.get_actor_label())):
        label=a.get_actor_label();idx=int(label.split("_")[3]);assert idx in (0,1),label
        c=a.get_component_by_class(u.StaticMeshComponent);oldmesh=G(c,"static_mesh");ob=oldmesh.get_bounding_box();osz=ob.max-ob.min;oldscale=a.get_actor_scale3d();p=a.get_actor_location();ground=trace(p,rivers[idx])
        # Preserve XY, vary neutral rock/grass shape, cap footprint at the old placeholder's footprint.
        key=rng.choice(("Grass","Grass","Reeds","Shingle","Cobble","Shard") if idx==0 else ("Boulder","Shard","Shelf","Cobble","Shingle","Reeds"))
        m=mesh[key];b=m.get_bounding_box();sz=b.max-b.min;assert sz.z>1.
        desired=rng.uniform(38.,65.) if key in ("Grass","Reeds") else rng.uniform(27.,57.)
        scale=min(desired/sz.z,.98*max(osz.x*oldscale.x,osz.y*oldscale.y)/max(sz.x,sz.y),1.7)
        assert scale>0.02 and math.isfinite(scale)
        embed=min(8.,max(1.,.12*sz.z*scale));pos=V(p.x,p.y,ground.z-b.min.z*scale-embed)
        a.modify();c.modify();assert c.set_static_mesh(m);c.set_collision_profile_name("NoCollision");a.set_actor_scale3d(V(scale,scale,scale));a.set_actor_location(pos,False,True)
        assert (a.get_actor_location()-pos).length()<.1 and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        if key in ("Grass","Reeds"):a.set_actor_label("Forgebox_BankArt_Veg_Refined_%s_%03d"%(key,i))
        else:a.set_actor_label("Forgebox_BankArt_Refined_%s_%03d"%(key,i))
        stats[key]+=1;oldposes.append((p.x,p.y));assert abs(a.get_actor_location().x-p.x)<.001 and abs(a.get_actor_location().y-p.y)<.001
assert sha()==HEIGHT_SHA and survey()==prior
counts=collections.Counter();vegetation=0
for a in sub.get_all_level_actors():
    if not a.get_actor_label().startswith("Forgebox_BankArt_"):continue
    c=a.get_component_by_class(u.StaticMeshComponent);assert c and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
    m=G(c,"static_mesh");assert m.get_name()!="SM_Ashwood_Shrub","Orange placeholder retained"
    if a.get_actor_label().startswith("Forgebox_BankArt_Veg_"):vegetation+=1
    else:counts[m.get_name()]+=1
assert sum(counts.values())+vegetation==387
assert len(oldposes)==45 and level.save_current_level()
print("HOE RIVER BANK ART REFINEMENT PASS",dict(stats),"artist",sum(counts.values()),"veg",vegetation,"same 387 actors, zero Shrub, XY preserved, no collision, same height SHA/survey",HEIGHT_SHA,prior)
sub.set_selected_level_actors([])
def frame(idx,f,side):
    a=rivers[idx];s=G(a,"path_spline");p=G(a,"profile");d=s.get_spline_length()*f;c=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD);t=s.get_direction_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD);n=math.hypot(t.x,t.y);t=V(t.x/n,t.y/n,0.);r=V(-t.y,t.x,0.);sc=s.get_scale_at_distance_along_spline(d);off=.5*G(p,"water_width_cm")*sc.y+.35*G(p,"bank_width_cm")*sc.y;return c+r*(off*side),t,r
views=[]
for label,idx,f,side,along,cross,high in (("CalmBank",0,.42,-1.,400.,400.,710.),("TorrentBank",1,.43,-1.,330.,260.,600.)):
    aim,t,r=frame(idx,f,side);cam=aim-t*along+r*(side*cross)+V(0,0,high);views.append((label,aim,cam))
# Actual driftwood/rock cluster detail from the near bank, camera above the slope rather than a horizon-heavy view.
possible=[a for a in sub.get_all_level_actors() if a.get_actor_label().startswith("Forgebox_BankArt_0_Snag_")]
assert possible
wood=min(possible,key=lambda a:abs(a.get_actor_location().x+1800.));aim=wood.get_actor_location()+V(0,0,15.);cam=aim+V(-180.,-140.,260.);views.append(("BankDetail",aim,cam))
views.append(("Overview",V(0,100,230),V(-2600,3400,6300)))
u.EditorPythonScripting.set_keep_python_script_alive(True);phase=0;mark=time.monotonic();handle=None;busy=False;idx=0
def callback(dt):
    global phase,mark,handle,busy,idx
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==0 and now-mark>7.:
            label,aim,cam=views[idx];u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));phase=1;mark=now
        elif phase==1 and now-mark>2.:
            u.SystemLibrary.execute_console_command(w,"HighResShot 1");print("HOE RIVER BANK ART FINAL SHOT",views[idx][0]);phase=2;mark=now
        elif phase==2 and now-mark>2.:
            idx+=1
            if idx==len(views):
                print("HOE RIVER BANK ART FINAL SESSION PASS");u.unregister_slate_post_tick_callback(handle);handle=None;u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0;mark=now-7.
    except Exception as e:
        print("HOE RIVER BANK ART FINAL FAIL",e,traceback.format_exc())
        if handle is not None:u.unregister_slate_post_tick_callback(handle);handle=None
        u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(callback)
