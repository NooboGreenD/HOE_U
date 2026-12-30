"""Prepare only a new fortress variation QA map after explicit exclusive editor handoff.
Not executed by source staging. No changes to accepted maps, BPs, meshes, project/profile preferences.
Requires HOE_FORTRESS_VARIATION_QA_AUTHORIZED=1 in process-local environment.
Only creates its own map if the candidate class is known and loaded.
"""
import unreal as u, os, re, json, time, traceback
from pathlib import Path
BASE='/Game/HOE/Art/Infrastructure/Forgebox/FortressWall'
SOURCE=BASE+'/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate'
START='/Game/HOE/Maps/Forgebox_FortressVariationQA'
TEST='/Game/HOE/Maps/Forgebox_FortressVariationSeamQA'
REPORT=Path(r'D:\HOEForgeboxBuilds\Forgebox_FortressShowcase_20261229\VariationSeamQA_Geometry.json')
V=u.Vector;R=u.Rotator;G=lambda a,p:a.get_editor_property(p)
assert os.environ.get('HOE_FORTRESS_VARIATION_QA_AUTHORIZED')=='1','Exclusive handoff required'
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
sub=u.get_editor_subsystem(u.EditorActorSubsystem);eal=u.EditorAssetLibrary
w=ue.get_editor_world();assert w and not level.is_in_play_in_editor()
assert START in w.get_path_name(),'Only run from existing isolated fixture, never owner scene'
assert not eal.does_asset_exist(TEST),'Refuse to replace an existing variation QA map'
assert not REPORT.exists(),'Refuse overwrite of prior geometry audit'
cls=u.load_class(None,SOURCE+'.'+SOURCE.rsplit('/',1)[1]+'_C');assert cls,'StairStone candidate BP not independently verified/created'
role_names=('SM_Fortress_Tower_CurvedTread4deg_StairStoneCandidate','SM_Fortress_Tower_StraightTread_StairStoneCandidate','SM_Fortress_Tower_RadialLanding_StairStoneCandidate','SM_Fortress_Tower_MiddlePlatform_StairStoneCandidate','SM_Fortress_GatehouseFinalLanding_StairStoneSeamCandidate')
variant=u.load_asset(SOURCE);new=[u.load_asset(BASE+'/StairStoneCandidate/Meshes/'+n) for n in role_names[:-1]]+[u.load_asset(BASE+'/StairStoneSeamCandidate/Meshes/'+role_names[-1])];assert variant and all(new)
check=u.HOEForgeboxFortressGateSeamAuthoring.inspect_gate_seam_variant(variant,new[-1],True)
assert isinstance(check,str) or check is True or (isinstance(check,tuple) and check[0] is True),check
print('HOE STAIRSTONE SAVED BP READBACK',check)
assert level.new_level(TEST);w=ue.get_editor_world();assert w and TEST in w.get_path_name()
assert not sub.get_all_level_actors()
folder='Fortress Variation QA'

def spawn(cls,label,pos=V(),rot=R()):
    a=sub.spawn_actor_from_class(cls,pos,rot);assert a,label
    a.set_actor_location(pos,False,True);a.set_actor_rotation(rot,True);a.set_actor_label(label);a.set_folder_path(folder)
    return a

def prop(a,n,v=None,notify=None):
    for key in (n,re.sub(r'(?<!^)(?=[A-Z])','_',n).lower()):
        try:
            if v is not None:
                if notify is not None:a.set_editor_property(key,v,notify_mode=notify)
                else:a.set_editor_property(key,v)
            return G(a,key)
        except Exception as e:last=e
    raise last

def optional(a,n,v):
    try:a.set_editor_property(n,v)
    except Exception as e:print('Optional property unavailable',n,str(e))

def spline(a):
    ss=a.get_components_by_class(u.SplineComponent);assert len(ss)==1;return ss[0]

wall=spawn(cls,'VariationQA_DetailedWall',V())
for n,v in [('WallHeightCm',2500.),('ModularTowers',True),('CurvedWallSections',True),('ClosedLoop',False),('GateEnabled',True),('GateDistanceCm',8000.),('FixedGateModule',True),('AdditionalGatePointIndices',[]),('TowerSpacingCm',9000.)]:
    got=prop(wall,n,v);assert got==v or (isinstance(v,list) and list(got)==v),(n,got,v)
route=[V(*p) for p in ((0,0,0),(8000,0,0),(16000,600,200),(23000,2200,800),(30000,-1200,300),(37000,-2800,-200),(45500,-1000,900),(52000,1400,400))]
s=spline(wall);s.set_spline_points(route,u.SplineCoordinateSpace.LOCAL,False)
for i in range(len(route)):s.set_spline_point_type(i,u.SplinePointType.CURVE,False)
s.update_spline();s.set_editor_property('spline_has_been_edited',True,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
assert prop(wall,'WallHeightCm',2500.,u.PropertyAccessChangeNotifyMode.ALWAYS)==2500.
s=spline(wall);assert s.get_number_of_spline_points()==len(route)
assert all((s.get_location_at_spline_point(i,u.SplineCoordinateSpace.LOCAL)-p).length()<.02 for i,p in enumerate(route))

def ground():
    a=spawn(u.StaticMeshActor,'VariationQA_StagingGround',V(26000,0,-50));a.set_actor_scale3d(V(800,300,1))
    c=a.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'));c.set_collision_profile_name('BlockAll')
    mat=u.load_asset('/Game/HOE/Art/Environment/Ashwood/Materials/M_Ashwood_Ground')
    if mat:c.set_material(0,mat)
    return a
floor=ground()
sun=spawn(u.DirectionalLight,'VariationQA_TechnicalSun',V(0,0,4000),R(pitch=-42,yaw=57));c=sun.get_components_by_class(u.DirectionalLightComponent)[0]
for n,v in [('intensity',4.),('use_temperature',True),('temperature',5600.),('atmosphere_sun_light',True),('cast_shadows',True)]:optional(c,n,v)
spawn(u.SkyAtmosphere,'VariationQA_Sky')
sky=spawn(u.SkyLight,'VariationQA_Ambient',V(0,0,2500));c=sky.get_components_by_class(u.SkyLightComponent)[0]
for n,v in [('mobility',u.ComponentMobility.MOVABLE),('intensity',1.55),('real_time_capture',True)]:optional(c,n,v)
if hasattr(c,'recapture_sky'):c.recapture_sky()
settings=u.GameplayStatics.get_actor_of_class(w,u.WorldSettings);settings.set_editor_property('default_game_mode',u.load_class(None,'/Script/Engine.GameModeBase'))
# Root's safe manual launcher can select a playable mode later; do not touch profile/PIE here.

def vec(v):return [float(v.x),float(v.y),float(v.z)] if hasattr(v,'z') else [float(v.x),float(v.y)]
def xform(t):return {'translation':vec(t.translation),'rotation_xyzw':[float(getattr(t.rotation,k)) for k in ('x','y','z','w')],'scale':vec(t.scale3d)}
def role(c):
    m=G(c,'static_mesh')
    if not m:return None
    n=m.get_name();bb=m.get_bounding_box()
    r={'component':c.get_name(),'mesh':m.get_path_name(),'local_bounds':[vec(bb.min),vec(bb.max)],'materials':[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(len(G(m,'static_materials')))],'collision_profile':str(c.get_collision_profile_name()),'collision_enabled':str(c.get_collision_enabled()),'transform':xform(c.get_world_transform())}
    if isinstance(c,u.InstancedStaticMeshComponent):r['instances']=[xform(c.get_instance_transform(i,True)) for i in range(c.get_instance_count())]
    if isinstance(c,u.SplineMeshComponent):
        r['spline']={'start':vec(c.get_start_position()),'end':vec(c.get_end_position()),'start_tangent':vec(c.get_start_tangent()),'end_tangent':vec(c.get_end_tangent()),'start_scale':vec(c.get_start_scale()),'end_scale':vec(c.get_end_scale()),'start_roll':float(c.get_start_roll()),'end_roll':float(c.get_end_roll()),'start_offset':vec(c.get_start_offset()),'end_offset':vec(c.get_end_offset()),'up_direction':vec(c.get_spline_up_dir()),'boundary_min':float(c.get_boundary_min()),'boundary_max':float(c.get_boundary_max()),'forward_axis':str(c.get_forward_axis())}
    return r

def line(p,q,only_wall=False):
    ignore=[v for v in sub.get_all_level_actors() if v!=wall] if only_wall else []
    r=u.SystemLibrary.line_trace_single(w,p,q,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    return h.to_tuple() if h and h.to_tuple()[0] else None

def gates():
    out=[]
    for c in wall.get_components_by_class(u.StaticMeshComponent):
        m=G(c,'static_mesh')
        if m and 'GatehouseFinalLanding' in m.get_name():
            if isinstance(c,u.InstancedStaticMeshComponent):out.extend(c.get_instance_transform(i,True) for i in range(c.get_instance_count()))
            else:out.append(c.get_world_transform())
    return out

def finish():
    # Delayed scene registration: first prove physical known ground hit, then actual wall hits.
    ctl=line(V(26000,-12000,500),V(26000,-12000,-100));assert ctl and abs(ctl[5].z)<2.,'Invalid authoring physics control; no map content save'
    gs=gates();assert len(gs)==1,gs;gate=gs[0]
    physical=lambda t,x,y,z:t.transform_location(V(x/3.,y/(3500/1880),z/(2500/1200)))
    # Both portal lanes and actor-relative ground escape. Do not select a blocked spawn.
    p0=physical(gate,-2400,0,110);p1=physical(gate,2400,0,110)
    assert line(p0,p1,True) is None,'Portal obstructed; refuse save'
    start=spawn(u.PlayerStart,'VariationQA_GroundStart',p0,R(yaw=u.MathLibrary.find_look_at_rotation(p0,p1).yaw))
    floor_samples=[];usable=[]
    for d in range(1000,int(s.get_spline_length())-1000,200):
        base=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD)
        guess=base+V(0,0,2340)
        h=line(guess+V(0,0,350),guess-V(0,0,350),True)
        if h and abs(h[5].z-guess.z)<300:
            q=h[5];floor_samples.append({'station_cm':d,'position':vec(q),'guess_delta_cm':float(q.z-guess.z)})
            if len(usable)<3 and (not usable or d-usable[-1][0]>10000):
                # Grounded target markers for explicit safe manual teleport/start later, not random PlayerStarts.
                if line(q+V(0,0,95),q+V(0,0,240),True) is None:usable.append((d,q))
    assert len(floor_samples)>=50,('insufficient usable wall-support samples',len(floor_samples))
    assert usable,'no deck target'
    for i,(d,q) in enumerate(usable):spawn(u.TargetPoint,'VariationQA_DeckTarget_%d'%i,q+V(0,0,95),s.get_rotation_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD))
    data={'map':TEST,'blueprint':wall.get_class().get_path_name(),'route_local_cm':[vec(p) for p in route],'actual_spline_length_cm':float(s.get_spline_length()),'tower_stations_cm':list(prop(wall,'ResolvedTowerStationsCm')),'gate_module_offset_cm':float(prop(wall,'GateModuleTowerOffsetCm')),'gate_approach_cm':float(prop(wall,'GateApproachStraightCm')),'gate_transform':xform(gate),'ground_control_cm':vec(ctl[5]),'floor_samples':floor_samples,'components':[r for c in wall.get_components_by_class(u.StaticMeshComponent) if (r:=role(c)) is not None]}
    actual={r['mesh'].rsplit('.',1)[-1]:sum(len(x.get('instances',[0])) for x in data['components'] if x['mesh']==r['mesh']) for r in data['components']}
    assert all(actual.get(n,0)>0 for n in role_names),(role_names,actual,'candidate roles not actually generated; cannot save')
    print('HOE STAIRSTONE SAVED GENERATED ROLES',{n:actual[n] for n in role_names})
    assert not REPORT.exists();REPORT.write_text(json.dumps(data,indent=2),encoding='utf-8')
    sub.set_selected_level_actors([])
    pos=V(26000,-10500,5500);aim=V(26000,0,1600);ue.set_level_viewport_camera_info(pos,u.MathLibrary.find_look_at_rotation(pos,aim)) if hasattr(ue,'set_level_viewport_camera_info') else u.EditorLevelLibrary.set_level_viewport_camera_info(pos,u.MathLibrary.find_look_at_rotation(pos,aim))
    assert level.save_current_level()
    print('HOE FORTRESS VARIATION QA SAVED',len(route),data['actual_spline_length_cm'],len(floor_samples),data['tower_stations_cm'],len(data['components']),str(REPORT))

u.EditorPythonScripting.set_keep_python_script_alive(True)
start_time=time.monotonic();handle=None

def tick(dt):
    global handle
    if time.monotonic()-start_time<3.:return
    if handle is None:return
    h=handle;handle=None;u.unregister_slate_post_tick_callback(h)
    try:finish()
    except Exception:print('HOE FORTRESS VARIATION QA FAIL',traceback.format_exc())
    finally:u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(tick)


