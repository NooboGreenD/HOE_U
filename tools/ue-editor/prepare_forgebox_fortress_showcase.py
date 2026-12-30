"""Independent look-development map for the verified detailed fortress generator.
Never writes the accepted maps, source BP, validated wall fixture or mesh assets."""
import unreal as u, math,re,random
BASE="/Game/HOE/Art/Infrastructure/Forgebox/FortressWall"
BP=BASE+"/BP_HOE_FortressWallSpline_Detailed"
TEST="/Game/HOE/Maps/Forgebox_FortressArtShowcase"
START="/Game/HOE/Maps/Forgebox_FortressWallDetailTest"
ASH="/Game/HOE/Art/Environment/Ashwood"
V=u.Vector;R=u.Rotator;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);eal=u.EditorAssetLibrary
w=ue.get_editor_world();assert w and not level.is_in_play_in_editor()
if eal.does_asset_exist(TEST):
    # Only an explicitly loaded, empty blank map left by failed authoring may
    # be resumed. Never overwrite an existing authored or accepted showcase.
    assert TEST in w.get_path_name() and not sub.get_all_level_actors(),"Showcase exists/nonempty: refuse overwrite. Reload/capture separately."
else:
    assert START in w.get_path_name(),"Create showcase only from isolated test level"
    assert level.new_level(TEST)
    w=ue.get_editor_world();assert w and TEST in w.get_path_name()
assert not sub.get_all_level_actors()
folder="Fortress Art Showcase"

def S(a,n,v):a.set_editor_property(n,v)
def optional(a,n,v):
    try:S(a,n,v);return True
    except Exception as e:print("HOE FORTRESS SHOWCASE OPTIONAL PROPERTY",n,str(e));return False

def spawn(cls,label,pos=V(),rot=R()):
    a=sub.spawn_actor_from_class(cls,pos,rot);assert a,label
    a.set_actor_location(pos,False,True);a.set_actor_rotation(rot,True)
    a.set_actor_label(label);a.set_folder_path(folder);return a

def mesh_actor(label,path,pos,rot=R(),scale=V(1,1,1),material=None,collision="NoCollision",ground=False):
    m=u.load_asset(path);assert isinstance(m,u.StaticMesh),(label,path)
    if ground:pos=pos+V(0,0,-m.get_bounding_box().min.z*scale.z)
    a=spawn(u.StaticMeshActor,label,pos,rot);a.set_actor_scale3d(scale)
    c=a.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(m);c.set_collision_profile_name(collision)
    if material:c.set_material(0,material)
    return a

def prop(a,n,v,notify=None):
    for key in (n,re.sub(r"(?<!^)(?=[A-Z])","_",n).lower()):
        try:
            if notify:a.set_editor_property(key,v,notify_mode=notify)
            else:S(a,key,v)
            return G(a,key)
        except Exception as e:last=e
    raise last

def spline(a):
    s=a.get_components_by_class(u.SplineComponent);assert len(s)==1;return s[0]

# One deliberate route, not a maze of test fixtures. Keep straight gate approaches
# as on the verified fixture, then one flowing bend; all dimensions actual cm.
cls=u.load_class(None,BP+".BP_HOE_FortressWallSpline_Detailed_C");assert cls
wall=spawn(cls,"Showcase_Fortress_Detailed",V(0,0,0))
assert wall.get_actor_location().length()<.02,wall.get_actor_location()
for n,v in (("WallHeightCm",2500.),("ModularTowers",True),("CurvedWallSections",True),("ClosedLoop",False),("GateEnabled",True),("GateDistanceCm",8000.),("FixedGateModule",True),("AdditionalGatePointIndices",[])):
    prop(wall,n,v)
route=(V(0,0,0),V(8000,0,0),V(16000,0,0),V(20500,1500,0))
s=spline(wall);s.set_spline_points(list(route),u.SplineCoordinateSpace.LOCAL,False)
for i in range(len(route)):s.set_spline_point_type(i,u.SplinePointType.CURVE,False)
s.update_spline();s.set_editor_property("spline_has_been_edited",True,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
# Standard property notification reruns this actor's construction script; the
# saved spline override retains edited points. No test-only native function is
# used outside its guarded fixture map.
prop(wall,"WallHeightCm",2500.,u.PropertyAccessChangeNotifyMode.ALWAYS)
s=spline(wall);assert s.get_number_of_spline_points()==len(route)
for i,p in enumerate(route):assert (s.get_location_at_spline_point(i,u.SplineCoordinateSpace.LOCAL)-p).length()<.01
roles={};gate_t=None
for c in wall.get_components_by_class(u.StaticMeshComponent):
    m=G(c,"static_mesh")
    if not m:continue
    n=m.get_name();cnt=c.get_instance_count() if isinstance(c,u.InstancedStaticMeshComponent) else 1
    if cnt<1:continue
    roles[n]=roles.get(n,0)+cnt
    if n=="SM_Fortress_GatehouseFinalLanding_Detailed_Compat":
        gate_t=(c.get_instance_transform(0,True) if isinstance(c,u.InstancedStaticMeshComponent) else c.get_world_transform())
assert gate_t is not None,roles
for n in ("SM_Fortress_Core610_Curve_Weathered","SM_Fortress_Parapet610_CurveA_Weathered_AuthoredLOD","SM_Fortress_Tower_ShellSector30_Detailed","SM_Fortress_Tower_DoorSector30_Detailed","SM_Fortress_Tower_ObservationRoof_Detailed","SM_Fortress_GatehouseFinalLanding_Detailed_Compat"):
    assert roles.get(n,0)>0,(n,roles)
assert not any(k.startswith("SM_HOE_Wall_") or k in ("SM_HOE_Tower_ShellSector30_Proto","SM_HOE_Tower_DoorSector30_Proto","SM_HOE_Tower_ObservationRoof_Proto","SM_HOE_GatehouseFinalLanding_Proto") for k in roles)
print("HOE FORTRESS SHOWCASE GENERATED",s.get_spline_length(),len(route),len(roles),roles)

# Real, ground-level reference and subdued existing project materials. Ground plane
# is intentionally flat; showcase makes no claims about production landscapes.
groundmat=u.load_asset(ASH+"/Materials/M_Ashwood_Ground");assert groundmat
mesh_actor("Showcase_Ground","/Engine/BasicShapes/Cube",V(10000,0,-50),scale=V(650,520,1),material=groundmat,collision="BlockAll")
soil=u.load_asset(ASH+"/Materials/MI_Dress_Soil")
# A small dirt approach strip on both sides, respecting the fixed gate's physical
# local axes and scale. Do not alter source gate geometry or bury its thresholds.
physical=lambda t,x,y,z:t.transform_location(V(x/3.,y/(3500/1880),z/(2500/1200)))
if soil:
    for side in (-1,1):
        at=physical(gate_t,side*4000,0,-5)
        rot=gate_t.rotation.rotator() if hasattr(gate_t.rotation,"rotator") else gate_t.rotation
        mesh_actor("Showcase_GateApproach_%s"%side,"/Engine/BasicShapes/Cube",at,rot,scale=V(50,9,.1),material=soil,collision="NoCollision")

# Sparse existing props, no external assets, no invented game content. Avoid the
# road/castle and frame the sides with trees/rocks rather than obscure the face.
random.seed(719)
for i,(x,y) in enumerate((( -3700,-6000),(-2500,6700),(1800,-5800),(3800,7600),(12500,-6200),(16700,-7300),(22200,8500),(25800,5000),(27300,-3800))):
    name=("SM_Ashwood_Larch_A","SM_Ashwood_Larch_B","SM_Ashwood_Larch_C")[i%3]
    mesh_actor("Showcase_Tree_%02d"%i,ASH+"/Meshes/"+name,V(x,y,0),R(yaw=random.uniform(-180,180)),ground=True)
for i,(x,y) in enumerate(((-1900,-4000),(1500,-4700),(6000,5500),(12600,-4400),(16800,6500),(20200,-4800),(23500,1600))):
    name=("SM_Ashwood_Rock_A","SM_Ashwood_Rock_B","SM_Ashwood_Shrub")[i%3]
    mesh_actor("Showcase_Dressing_%02d"%i,ASH+"/Meshes/"+name,V(x,y,0),R(yaw=random.uniform(-180,180)),ground=True)

# Scene-only daylight, atmospheric sky, ambient fill, sunlight shadows. No global
# project or console-setting writes. Approximate afternoon lighting, not a concept.
sun=spawn(u.DirectionalLight,"Showcase_WarmSun",V(0,0,4000),R(pitch=-33,yaw=57))
c=sun.get_components_by_class(u.DirectionalLightComponent)[0]
S(c,"intensity",4.5);optional(c,"use_temperature",True);optional(c,"temperature",5150.);optional(c,"light_source_angle",1.5)
optional(c,"atmosphere_sun_light",True);optional(c,"cast_shadows",True)
atmos=spawn(u.SkyAtmosphere,"Showcase_SkyAtmosphere")
fog=spawn(u.ExponentialHeightFog,"Showcase_AerialPerspective")
c=fog.get_components_by_class(u.ExponentialHeightFogComponent)[0]
optional(c,"fog_density",.006);optional(c,"fog_height_falloff",.35);optional(c,"start_distance",2000.)
sky=spawn(u.SkyLight,"Showcase_SkyAmbient",V(0,0,2500));c=sky.get_components_by_class(u.SkyLightComponent)[0]
optional(c,"mobility",u.ComponentMobility.MOVABLE);optional(c,"intensity",1.)
optional(c,"real_time_capture",True)
if hasattr(c,"recapture_sky"):c.recapture_sky()

# Find actual unobstructed deck reference using the generated collision, then place
# a true project mannequin (not custom scaling or capsule masquerading as human).
def line(p,q):
    ignore=[v for v in sub.get_all_level_actors() if v!=wall]
    r=u.SystemLibrary.line_trace_single(w,p,q,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h.to_tuple() if h and h.to_tuple()[0] else None

def deck(d):return s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)+V(0,0,2340)
walk=None
valid_deck=0
for d in range(1000,int(s.get_spline_length())-1000,200):
    if d+600>s.get_spline_length():continue
    p=deck(d);q=deck(d+550)
    a=line(p+V(0,0,70),p-V(0,0,100));b=line(q+V(0,0,70),q-V(0,0,100))
    if a and abs(a[5].z-p.z)<5:valid_deck+=1
    if a and b and abs(a[5].z-p.z)<5 and abs(b[5].z-q.z)<5 and not line(p+V(0,0,170),q+V(0,0,170)):
        walk=d;break
if walk is None:print("HOE FORTRESS SHOWCASE WALK DEFERRED TO SAVED MAP RELOAD",valid_deck,"immediate supported probes; physics may still register")
else:print("HOE FORTRESS SHOWCASE WALK REFERENCE",walk,deck(walk),valid_deck)
body=u.load_asset("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple");assert body
idle=u.load_asset("/Game/Characters/Mannequins/Anims/Unarmed/MM_Idle")
def human(label,pos,yaw):
    a=spawn(u.SkeletalMeshActor,label,pos,R(yaw=yaw));c=a.get_components_by_class(u.SkeletalMeshComponent)[0]
    c.set_skeletal_mesh_asset(body);c.set_collision_profile_name("NoCollision")
    if idle and hasattr(c,"set_animation_mode"):
        c.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
        if hasattr(c,"set_animation"):c.set_animation(idle)
        if hasattr(c,"set_position"):c.set_position(.5,False)
    center,extent,radius=u.SystemLibrary.get_component_bounds(c)
    height=2.*extent.z;assert 150.<height<230.,(label,height)
    print("HOE FORTRESS SHOWCASE HUMAN BOUNDS",label,"height cm",height,"bottom offset cm",center.z-extent.z-pos.z)
    return a
if walk is not None:human("Showcase_HumanScale_Deck",deck(walk+500),s.get_rotation_at_distance_along_spline(walk,u.SplineCoordinateSpace.WORLD).yaw)
p0=max((physical(gate_t,-1900,-180,0),physical(gate_t,1900,180,0)),key=lambda v:v.y)
human("Showcase_HumanScale_Gate",p0,0.)
settings=u.GameplayStatics.get_actor_of_class(w,u.WorldSettings);S(settings,"default_game_mode",u.load_class(None,"/Script/Engine.GameModeBase"))
sub.set_selected_level_actors([])
aim=V(10000,1000,1500);cam=V(10500,-10500,5000)
u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim))
assert level.save_current_level()
print("HOE FORTRESS SHOWCASE SAVED",len(sub.get_all_level_actors()),"wall route cm",s.get_spline_length(),"actual gate transform",gate_t)