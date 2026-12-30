'''Separate standard turnout fixture from the proven 0.27 play map; do not save or alter original.'''
import unreal as u,math,hashlib
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);eal=u.EditorAssetLibrary
source='/Game/HOE/Maps/Forgebox_StandardSteamPlayTest';dest='/Game/HOE/Maps/Forgebox_StandardTurnoutPlayTest'
assert source in ue.get_editor_world().get_path_name() and not level.is_in_play_in_editor()
root=Path(r'E:\HOE_5\HOE_U\HOE');protected=[root/'Content/HOE/Maps/Forgebox_StandardSteamPlayTest.umap',root/'Content/HOE/Maps/Forgebox_NarrowRailPlayTest.umap',root/'Content/HOE/Maps/Forgebox_StandardRailTest.umap',root/'Content/HOE/Art/Kit/Meshes/SM_Kit_Locomotive.uasset',root/'Config/DefaultEngine.ini',root/'Config/DefaultGame.ini']
before={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
if eal.does_asset_exist(dest):assert level.load_level(dest)
else:assert level.new_level_from_template(dest,source)
w=ue.get_editor_world();assert dest in w.get_path_name()
assert not any(a.get_actor_label().startswith(('StdTurnout_','TurnoutFixture_')) for a in sub.get_all_level_actors()),'Refuse overwrite existing changed turnout fixture'
cls=lambda n:u.load_class(None,'/Script/HOEWorldBuilderRuntime.'+n)
value=lambda r:r[0] if isinstance(r,tuple) else r
def ok(r):return value(r) in (True,'')
def spawn(c,label,p,rot=u.Rotator()):
 a=sub.spawn_actor_from_class(c,p,rot);assert a;a.set_actor_label(label);a.set_folder_path('Forgebox_StandardTurnout');return a
def find(label):return next(a for a in sub.get_all_level_actors() if a.get_actor_label()==label)
def turns():return [a for a in sub.get_all_level_actors() if a.get_class()==cls('HOEStandardRailTurnout')]
# Remove only the copied standard staging actors from this new independent map. The original source is protected by SHA.
with u.ScopedEditorTransaction('Standard turnout sandbox ground and approach'):
 for a in list(sub.get_all_level_actors()):
  if a.get_actor_label().startswith('Standard_'):assert sub.destroy_actor(a)
 assert not turns()
 ground=spawn(u.StaticMeshActor,'TurnoutFixture_Ground',V(1500,10500,-55));ground.set_actor_scale3d(V(490,40,1));c=ground.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(u.load_asset('/Engine/BasicShapes/Cube'));c.set_collision_profile_name('BlockAll')
 tr=spawn(cls('HOEWorldSplineActor'),'TurnoutFixture_Approach',V(-22000,11000,0));S(tr,'route_id','TurnoutFixture_Approach');tr.configure_standard_rail_preset();path=G(tr,'path_spline');path.clear_spline_points(False)
 for i,p in enumerate((V(-22000,11000,0),V(5000,11000,0))):path.add_spline_point(p,u.SplineCoordinateSpace.WORLD,False);path.set_spline_point_type(i,u.SplinePointType.LINEAR,False)
 path.update_spline();tr.rebuild_spline();assert ok(tr.validate_rail_geometry()) and G(tr,'generated_pieces')>0
 net=spawn(cls('HOERailRouteNetwork'),'TurnoutFixture_Network',V(-22000,11000,0));assert ok(net.bake_selected_splines([tr],100.)) and ok(net.validate_graph())
api=u.HOEForgeboxStandardTurnoutAuthoring
r=api.append_right_turnout(net,0,True,12000.);turn=value(r);assert turn,r
assert turn.is_measured_kit_aligned() and ok(net.validate_graph()) and len(turns())==1
ids={a.get_actor_label() for a in sub.get_all_level_actors() if a.get_actor_label().startswith('StdTurnout_')};assert len(ids)==4,ids
# Exercise the exact native editor transaction, not just Python property changes.
u.SystemLibrary.execute_console_command(w,'TRANSACTION UNDO');net=find('TurnoutFixture_Network');assert len(G(G(net,'graph'),'segments'))==1 and not turns(),('undo',len(turns()))
u.SystemLibrary.execute_console_command(w,'TRANSACTION REDO');net=find('TurnoutFixture_Network');assert len(turns())==1 and len(G(G(net,'graph'),'segments'))==3 and ok(net.validate_graph())
turn=turns()[0];assert turn.is_measured_kit_aligned() and {a.get_actor_label() for a in sub.get_all_level_actors() if a.get_actor_label().startswith('StdTurnout_')}==ids
print('HOE STANDARD TURNOUT UNDO REDO PASS',ids)
count=len(sub.get_all_level_actors());assert not value(api.append_right_turnout(net,0,True,12000.));assert not value(api.append_right_turnout(net,0,False,5900.));assert len(sub.get_all_level_actors())==count
print('HOE STANDARD TURNOUT REJECT OCCUPIED TERMINAL AND SHORT EXTENSION, graph retained')
g=G(net,'graph');j=G(g,'junctions')[0];assert G(j,'standard_measured_turnout') and G(j,'requires_actuator') and G(j,'protection_distance_cm')==3500 and len(G(g,'segments'))==3
# Actual triangle collision, selected railhead traces inside the kit and across exits/continuation seams.
ignore=[a for a in sub.get_all_level_actors() if a!=turn and a!=tr and a.get_actor_label() not in ids]
R=15000.;A=math.radians(10);L=R*math.sin(A)
origin=turn.get_actor_location();assert u.MathLibrary.vector_distance(origin,V(5000,11000,0))<.3

def hit(x,y):
 h=u.SystemLibrary.line_trace_single(w,V(origin.x+x,origin.y+y,100),V(origin.x+x,origin.y+y,-5),u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,ignore,u.DrawDebugTrace.NONE,True)
 if isinstance(h,tuple):h=h[1]
 t=h.to_tuple() if h else None
 return t[5].z if t and t[0] else -999.

def support(x,y):
 return any(abs(hit(x,y+q)-28.)<.35 for q in (0,-1,1,-2,2,-3,3,-4,4,-5,5,-6,6))
for branch in (False,True):
 S(turn,'preview_alpha',1. if branch else 0.);turn.refresh_preview();n=0;miss=[]
 for side in (-1,1):
  xend=(R-side*75.25)*math.sin(A) if branch else L
  # 10cm coverage all the way, and denser 2cm sampling at toe/frog.
  xs=set([.1,xend-1.5]+[xend*i/math.ceil(xend/10.) for i in range(1,math.ceil(xend/10.))]);xs.update(x for x in range(300,370,2));xs.update(x for x in range(1980,2220,2))
  for x in sorted(xs):
   y=R-math.sqrt((R-side*75.25)**2-x*x) if branch else side*75.25
   n+=1
   if not support(x,y):miss.append((side,x,y))
  # Running head on each side of the measured kit to spline boundary.
  for a in (-5.,-1.,1.,5.,15.):
   if branch:
    x=(R-side*75.25)*math.sin(A)+a*math.cos(A);y=R-(R-side*75.25)*math.cos(A)+a*math.sin(A)
   else:x=L+a;y=side*75.25
   assert support(x,y),(branch,side,'seam',a,x,y)
 assert not miss,(branch,len(miss),miss[:8])
 print('HOE STANDARD TURNOUT ACTUAL SELECTED TREAD SUPPORT PASS',branch,n,'and both measured exit seams')
S(turn,'preview_alpha',0.);turn.refresh_preview()
# Initial train is far enough from switch to permit interaction; seven-car source is retained separately.
cur=u.HOERailCursor();S(cur,'segment_id','TurnoutFixture_Approach');S(cur,'distance_cm',21000.);S(cur,'forward',True)
lead=value(u.HOEForgeboxStandardRailAuthoring.create_locomotive(net,cur));assert lead and lead.validate_standard_rig();lead.set_actor_label('Standard_Steam_232')
for k in ('Tender','DayCoach','MailCoach'):
 car=value(u.HOEForgeboxStandardRailAuthoring.append_wagon(lead,k));assert car and car.validate_standard_rig();car.set_actor_label('Standard_Car_'+k)
assert len(G(lead,'consist_wagons'))==3
entry=lead.get_driver_entry_world();start=find('Forgebox_Play_Start');start.set_actor_location(V(entry.x,entry.y+55,180.),False,True);start.set_actor_rotation(u.Rotator(yaw=-90.),False)
cam=V(6500,8500,2200);aim=V(6250,11200,0);u.EditorLevelLibrary.set_level_viewport_camera_info(cam,u.MathLibrary.find_look_at_rotation(cam,aim));sub.set_selected_level_actors([turn]);assert level.save_current_level()
assert all(hashlib.sha256(Path(p).read_bytes()).hexdigest()==v for p,v in before.items())
print('HOE STANDARD TURNOUT FIXTURE PASS',w.get_path_name(),'segments',len(G(G(net,'graph'),'segments')),'3 actual cars; 6 protected hashes unchanged')