"""Read-only broad left cliff surface V2 survey, after visual rejection of pins.
Exact current candidate only; six old temporary rock actors are recorded, not changed.
No spawn, no save, no Play. Dense actual terrain and protected/no-collision reservations.
"""
import unreal as u,os,json,math,hashlib
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');ROOT=Path(r'E:/HOE_5/HOE_U');FILE=ROOT/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
assert os.environ.get('HOE_C1_CLIFF_SURFACE_V2')=='1'and os.environ['HOE_C1_CLIFF_SURFACE_V2_MAP']==MAP
OUT=Path(os.environ['HOE_C1_CLIFF_SURFACE_V2_REPORT']);assert OUT.parent==D and not OUT.exists()
old=H(FILE);assert old==os.environ['HOE_C1_CLIFF_SURFACE_V2_EXPECTED_SHA256'].upper()
S=D/'ActualCliffEstate-20261230_050958.json';R=D/'LeftCliffActual-SAVE-20261230_052606.json';assert H(S)=='E894541E1AD68A9364DD8AA343B92B30EDAACFD0E61EF5D5CCC0AD1F70DFBEBD'and H(R)=='0002C0E75A6B57EB32C518EBA8DB1F22ABEE1306F9D5CAC75F571D5D2E90912D'
C=json.loads(S.read_text())['frame_cm_yaw'];expected=json.loads(R.read_text());co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();labels=sorted(a.get_actor_label()for a in actors);assert len(actors)==int(os.environ['HOE_C1_CLIFF_SURFACE_V2_EXPECTED_ACTORS'])
names=set(expected['actor_labels']);assert len(names)==6 and names.issubset(set(labels))
land=[a for a in actors if 'Landscape'in a.get_class().get_name()];assert land;ig=[a for a in actors if a not in land];oldvisual=[a for a in actors if a.get_actor_label()in names]
def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(v):
 x=(v.x-C[0])/100;y=(v.y-C[1])/100;return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
def hit(x,y,ignore):
 p=world(x,y);q=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
 h=q[1]if isinstance(q,tuple)else q;t=h.to_tuple()if h else None
 if not t or not t[0]:return None
 c=t[10];a=c.get_owner()if c else None
 return {'z':(t[5].z-C[2])/100,'label':a.get_actor_label()if a else None,'component':c.get_name()if c else None}
# Broad face survey extends beyond original pin reserve; no automatic use.
# Actual steep threshold identifies a continuous surface patch, not flat lower fields.
X0,X1,Y0,Y1=30,85,72,110
grid={}
for x in range(X0-1,X1+2):
 for y in range(Y0-1,Y1+2):
  grid[(x,y)]={'x':x,'y':y,'terrain':hit(x,y,ig),'top':hit(x,y,oldvisual)}
points=[];eligible=set()
for x in range(X0,X1+1):
 for y in range(Y0,Y1+1):
  p=dict(grid[(x,y)]);a=grid[(x-1,y)]['terrain'];b=grid[(x+1,y)]['terrain'];c=grid[(x,y-1)]['terrain'];d=grid[(x,y+1)]['terrain']
  if a and b and c and d and p['terrain']:
   gx=(b['z']-a['z'])/2;gy=(d['z']-c['z'])/2;grade=math.hypot(gx,gy);p.update({'gradient':[gx,gy],'grade':grade})
   # Conservative y≥73 leave lift route/arrival Y55..70, X≥34 preserve
   # future northern wall/crest margin. Actual protected top still required.
   if x>=34 and y>=73 and grade>=.55 and p['top']and p['top']['label']=='Landscape':eligible.add((x,y))
  points.append(p)
# Identify connected steep cells; do not generate or assume all areas usable.
components=[];remain=set(eligible)
while remain:
 k=remain.pop();todo=[k];c=[k]
 while todo:
  x,y=todo.pop()
  for q in((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
   if q in remain:remain.remove(q);todo.append(q);c.append(q)
 components.append({'count':len(c),'bbox':[min(x for x,y in c),max(x for x,y in c),min(y for x,y in c),max(y for x,y in c)],'cells':sorted(c)})
components.sort(key=lambda q:q['count'],reverse=True)
# Exact actor and transformed mesh bounds, including NoCollision prior visuals.
visual=[];oldparts=[]
for a in actors:
 n=a.get_actor_label();cs=a.get_components_by_class(u.StaticMeshComponent)
 for c in cs:
  m=G(c,'static_mesh')
  if not m or '/Engine/EngineSky/'in m.get_path_name():continue
  if n in names:
   oldparts.append({'label':n,'actor_name':a.get_name(),'asset':m.get_path_name(),'center_c1':local(a.get_actor_location()),'yaw':a.get_actor_rotation().yaw,'scale':[a.get_actor_scale3d().x,a.get_actor_scale3d().y,a.get_actor_scale3d().z],'collision':str(c.get_collision_enabled())})
  # Conservative actual component bounds to identify any protected visual/collision volumes near intended surface.
  o,e,_=u.SystemLibrary.get_component_bounds(c);q=local(o);r=math.hypot(e.x,e.y)/100
  if q[0]+r<X0-5 or q[0]-r>X1+5 or q[1]+r<Y0-5 or q[1]-r>Y1+5:continue
  visual.append({'label':n,'component':c.get_name(),'asset':m.get_path_name(),'center_c1':q,'world_aabb_extent_cm':[e.x,e.y,e.z],'conservative_xy_radius_m':r,'collision':str(c.get_collision_enabled()),'old_temp_replaceable_only_after_approval':n in names})
assert len(oldparts)==6 and {q['label']for q in oldparts}==names
assert H(FILE)==old and sorted(a.get_actor_label()for a in sub.get_all_level_actors())==labels
OUT.write_text(json.dumps({'scope':'READONLY_CURRENT broad cliff V2; old six temporary rocks remain; no terrain/map edit, no placement','map':MAP,'map_sha256':old,'actor_count':len(actors),'frame_cm_yaw':C,'grid_bounds':[X0,X1,Y0,Y1],'pitch_m':1.,'points':points,'steep_grade_threshold':.55,'connected_steep_components':components,'old_v1_exact_actors':oldparts,'near_protected_components':visual,'future_reserved_limits':{'min_y':73,'min_x':34,'lift_y_max':70,'no_lower_flat_pin_scatter':True}},indent=2),encoding='utf8')
print('HOE LEFT CLIFF SURFACE V2 READONLY COMPLETE',len(points),len(eligible),[q['count']for q in components[:5]],str(OUT))
