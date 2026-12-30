"""Read-only current cliff incline-lift/terrace stair and upper estate reserve survey.
No spawn, no save, no Play. Existing old road, generated fortress and temporary manor remain unchanged.
All design levels are unapproved screening datums; actual collision/support and route ties still require verification.
"""
import unreal as u,os,json,math,hashlib
from pathlib import Path
assert os.environ.get('HOE_C1_CLIFF_SURVEY')=='1'
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');ROOT=Path(r'E:/HOE_5/HOE_U');FILE=ROOT/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
OUT=Path(os.environ['HOE_C1_CLIFF_REPORT']);assert OUT.parent==D and not OUT.exists()
old=H(FILE);assert old==os.environ['HOE_C1_CLIFF_EXPECTED_SHA256'].upper()
assert os.environ['HOE_C1_CLIFF_MAP']==MAP
S=D/'ActualCorridor-20261230_042927.json';A=D/'Upper-survey-20261230_034003.json';B=D/'ManorActual-SAVE-20261230_043138.json'
assert H(S)=='0DAD392A706B19381E87DA596C97E645B5D9BA5867C932CDD4CB104283D8B3FC' and H(A)=='450F62502ED53387C56CE579A3AE486A6FC5191D7EBE3C37A8B61A835E6EE5ED' and H(B)=='5622D6AC3B238ADFAA89A4CBC429A2FA2F730DC6A0B8A0F76BED7D579CE667AC'
source=json.loads(S.read_text());manor=json.loads(B.read_text());C=source['frame_cm_yaw'];co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));V=u.Vector
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();labels=sorted(a.get_actor_label() for a in actors);assert len(actors)==int(os.environ['HOE_C1_CLIFF_EXPECTED_ACTORS'])
assert labels.count('StreetSpline_Test2')==1 and labels.count('C1_Rebuild_WallSegment_01_18m')==1 and labels.count('C1_Rebuild_WallSegment_02_BackWest_18m')==1 and labels.count('C1_Rebuild_WallSegment_03_Northwest_18m')==1
manor_names={'C1_TemporaryManorBlockout_'+q['id'] for q in manor['plan']};assert manor_names.issubset(set(labels))
land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land;ignore=[a for a in actors if a not in land]
def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(v):
 x=(v.x-C[0])/100;y=(v.y-C[1])/100;return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
def hit(x,y,ig):
 p=world(x,y);q=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ig,u.DrawDebugTrace.NONE,True)
 h=q[1] if isinstance(q,tuple) else q;t=h.to_tuple() if h else None
 if not t or not t[0]:return None
 c=t[10];a=c.get_owner() if c and hasattr(c,'get_owner') else None
 return {'z':(t[5].z-C[2])/100,'label':a.get_actor_label() if a and hasattr(a,'get_actor_label') else None,'component':c.get_name() if c else None}
def pt(x,y):return {'x':x,'y':y,'terrain':hit(x,y,ignore),'top':hit(x,y,[])}
def steps(a,b,s):
 n=max(1,math.ceil((b-a)/s));return [a+(b-a)*i/n for i in range(n+1)]
def summary(points):
 z=[q['terrain']['z'] for q in points if q['terrain']];top={}
 for q in points:
  l=q['top']['label'] if q['top'] else 'NO_HIT';top[l]=top.get(l,0)+1
 return {'count':len(points),'missing_terrain':len(points)-len(z),'terrain_range':[min(z),max(z)] if z else None,'top_counts':top}
def box(name,b,s):
 p=[pt(x,y) for x in steps(b[0],b[1],s) for y in steps(b[2],b[3],s)];return dict(name=name,bounds=b,pitch_m=s,points=p,**summary(p))
# Raw candidate footprints are based on coarse actual terrain and prior manor envelope.
# Station pads intentionally lie outside reserved civic structure/bridge, but future tower/door tie unknown.
ROWS=[]
for n,b,s in [
 ('LiftLowerStationPad',[100,110,70,80],.5),('LiftUpperStationPad',[46,54,51,59],.5),
 ('LiftLowerArrivalToe',[104,115,74,87],.75),('LiftUpperLandingEnvelope',[39,56,48,64],.5),
 ('UpperStationToCrestReserve',[35,55,48,70],1.),('NorthFutureGateTowerAndPassage',[24,46,43,66],.75),
 ('UpperOldRoadAndCivicConflict',[35,75,-8,50],1.),('AlternateStairUpperLanding',[48,63,-32,-18],.75),
 ('EstateForecourt',[ -52.,14.,-12.,12.],1.),('EstateManorDoorTie',[-55,-47,-4,4],.5),
 ('EstateServiceYard',[-42,10,25,56],1.5),('EstateLeftWingToServiceTie',[-48,-42,25,49],.75),
 ('EstateGuardhouse',[8,25,22,35],.75),('EstateExerciseCourt',[-8,14,-31,-15],1.),
 ('EstatePrivateGarden',[-42,-18,-61,-34],1.),('EstateRightWingToGardenTie',[-51,-42,-42,-30],.75),
 ('EstateProtectedRoadEastEdge',[14,26,-32,15],.5),('EstatePublicCivicSpine',[36,60,-5,17],.75),
 ('EstateFutureGateAndAccessReserve',[24,42,-55,55],1.)]:ROWS.append(box(n,b,s))
# Accurate profiles across the short incline, actual grade/rock/support comparison.
P0=(105.,75.);P1=(50.,55.);L=math.dist(P0,P1);dx=(P1[0]-P0[0])/L;dy=(P1[1]-P0[1])/L;z0=hit(*P0,ignore);z1=hit(*P1,ignore);assert z0 and z1
lift=[]
for s in steps(0,L,.50):
 x=P0[0]+dx*s;y=P0[1]+dy*s;deck=z0['z']+1.+(z1['z']-z0['z'])*s/L;cross=[]
 for q in (-3.,-2.,-1.,0.,1.,2.,3.):
  r=pt(x-dy*q,y+dx*q);r['offset_m']=q;r['hypothetical_deck_z']=deck;r['deck_minus_terrain_m']=deck-r['terrain']['z'] if r['terrain'] else None;cross.append(r)
 lift.append({'station_m':s,'center':[x,y],'deck_z_m':deck,'cross':cross})
# Six representative pier foundation rectangles: 2.8m transverse x 2.4m longitudinal.
feet=[]
for s in (8,16,24,32,40,48):
 if s>=L:continue
 for j in (-1.2,0.,1.2):
  for o in (-1.4,0.,1.4):
   x=P0[0]+dx*(s+j)-dy*o;y=P0[1]+dy*(s+j)+dx*o;r=pt(x,y);r.update({'pier_station_m':s,'long_offset_m':j,'cross_offset_m':o});feet.append(r)
# Regular path samples preserve actual lower approach and alternate pedestrian
# stair reserve. No numerical grade from interpolated data is called usable.
approach=[[140,90],[140,85],[140,80],[140,75],[140,70],[135,70],[130,70],[125,70],[120,65],[120,60],[115,65],[110,70],[105,75]]
alternate=[[140,90],[135,90],[130,85],[125,80],[120,75],[115,70],[110,65],[110,20],[105,15],[100,10],[95,5],[90,0],[85,-5],[85,-50],[80,-55],[75,-60],[70,-65],[70,-60],[65,-65],[65,-55],[60,-60],[60,-30],[55,-25]]
upper_ties=[[[50,55],[46,55],[43,55],[41,56],[39,60],[35,64],[30,65]],[[50,55],[48,50],[46,48],[44,46],[42,44],[40,42],[40,37]],[[50,55],[53,50],[57,46],[60,43]]]
def route(name,path,pitch):
 rows=[];dist=0.
 for i,(a,b) in enumerate(zip(path,path[1:])):
  L2=math.dist(a,b);xx=(b[0]-a[0])/L2;yy=(b[1]-a[1])/L2
  for s in steps(0,L2,pitch):
   if i and s==0:continue
   x=a[0]+xx*s;y=a[1]+yy*s;p=[pt(x-yy*o,y+xx*o) for o in (-2.,-1.,0.,1.,2.)];rows.append({'station_m':dist+s,'center':[x,y],'cross':p})
  dist+=L2
 grade=[]
 for a,b in zip(rows,rows[1:]):
  p=a['cross'][2];q=b['cross'][2]
  if p['terrain'] and q['terrain']:grade.append(abs(q['terrain']['z']-p['terrain']['z'])/(b['station_m']-a['station_m']))
 return {'name':name,'length_m':dist,'raw_center_max_grade_pct':max(grade)*100 if grade else None,'points':rows,'summary':summary([q for r in rows for q in r['cross']])}
routes=[route('LowerWalkToInclineStation',approach,.75),route('SteppedRightContourAlternative_RECON',alternate,1.5)]+[route('UpperArrivalTieOption_'+str(i+1),q,.5) for i,q in enumerate(upper_ties)]
# NoCollision manor masks do not appear in downward rays. Record actual asset/transform and source envelopes independently.
M=[]
for a in actors:
 if a.get_actor_label() not in manor_names:continue
 c=a.get_component_by_class(u.StaticMeshComponent);m=c.get_editor_property('static_mesh');t=a.get_actor_transform();origin,extent=a.get_actor_bounds(False)
 M.append({'label':a.get_actor_label(),'center_c1':local(a.get_actor_location()),'yaw':a.get_actor_rotation().yaw,'asset':m.get_path_name(),'world_aabb_origin_cm':[origin.x,origin.y,origin.z],'world_aabb_extent_cm':[extent.x,extent.y,extent.z],'collision':str(c.get_collision_enabled()),'source_envelope':next(q['envelope'] for q in manor['plan'] if a.get_actor_label().endswith(q['id']))})
# Existing actual road classification and exact generated spline control points.
road=next(a for a in actors if a.get_actor_label()=='StreetSpline_Test2');road_splines=[]
for c in road.get_components_by_class(u.SplineComponent):
 n=c.get_number_of_spline_points();road_splines.append({'name':c.get_name(),'length_m':c.get_spline_length()/100,'controls_c1_m':[local(c.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD)) for i in range(n)]})
assert H(FILE)==old and sorted(a.get_actor_label() for a in sub.get_all_level_actors())==labels
OUT.write_text(json.dumps({'scope':'READONLY_CURRENT; terrain/old road/manor proof, no placement or route certification; future gate and connections unresolved','map':MAP,'map_sha256':old,'actor_count':len(actors),'frame_cm_yaw':C,'boxes':ROWS,'lift':{'lower':P0,'upper':P1,'plan_length_m':L,'rise_m':z1['z']-z0['z'],'nominal_endpoint_raise_m':1.,'stations':lift,'pier_foot_probes':feet},'routes':routes,'manor_actor_reservations':M,'old_road_class':road.get_class().get_path_name(),'old_road_spline_controls':road_splines},indent=2),encoding='utf8')
print('HOE CLIFF TRANSFER ESTATE READONLY COMPLETE',len(ROWS),len(lift),len(feet),len(routes),str(OUT))
