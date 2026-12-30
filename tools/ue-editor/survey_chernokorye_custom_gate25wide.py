"""Read-only current short custom gate at old-road station25m.
Preserve full existing paved width, 18m actual structural clear span with visible
central12m arch above, independent pedestrian side passages OUTSIDE old paver.
No spawn, no map save, no Play. All supports/paths are candidates only.
"""
import unreal as u,os,json,math,hashlib
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');ROOT=Path(r'E:/HOE_5/HOE_U');FILE=ROOT/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
assert os.environ.get('HOE_C1_GATE_WIDE_SURVEY')=='1'and os.environ['HOE_C1_GATE_WIDE_MAP']==MAP
OUT=Path(os.environ['HOE_C1_GATE_WIDE_REPORT']);assert OUT.parent==D and not OUT.exists()
old=H(FILE);assert old==os.environ['HOE_C1_GATE_WIDE_EXPECTED_SHA256'].upper()
S=D/'FrontGateFlankSurvey-20261230_054916.json';assert H(S)=='686FD01F05E3C381D9C9B48F51F9E1FF2D3C17EDD35E0F1F65C3C9F2BA91F02E'
J=json.loads(S.read_text());C=J['frame_cm_yaw'];ref=next(q for q in J['gate_candidate_sections']if q['station_m']==25.);co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();labels=sorted(a.get_actor_label()for a in actors);assert len(actors)==int(os.environ['HOE_C1_GATE_WIDE_EXPECTED_ACTORS'])
for n in ('StreetSpline_Test2','C1_Rebuild_WallSegment_04_FrontNorth_18m','C1_Rebuild_WallSegment_01_18m','C1_EstatePrecinct_TEMP_TrainingCourt'):assert labels.count(n)==1
road=next(a for a in actors if a.get_actor_label()=='StreetSpline_Test2');assert road.get_name()=='BP_HOE_StreetSpline_C_1';s,=road.get_components_by_class(u.SplineComponent)
land=[a for a in actors if 'Landscape'in a.get_class().get_name()];assert land;ig=[a for a in actors if a not in land]
def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(v):
 x=(v.x-C[0])/100;y=(v.y-C[1])/100;return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
p=local(s.get_location_at_distance_along_spline(2500.,u.SplineCoordinateSpace.WORLD));T=s.get_tangent_at_distance_along_spline(2500.,u.SplineCoordinateSpace.WORLD);dx=T.x*co+T.y*si;dy=-T.x*si+T.y*co;L=math.hypot(dx,dy);n=(dx/L,dy/L);a=(-n[1],n[0])
assert math.dist(p,ref['center_c1'])<.001 and math.dist(n,ref['normal_unit'])<1e-6
def xy(f,o):return p[0]+n[0]*f+a[0]*o,p[1]+n[1]*f+a[1]*o
def hit(x,y,ignore):
 v=world(x,y);q=u.SystemLibrary.line_trace_single(w,v+V(0,0,35000),v-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
 h=q[1]if isinstance(q,tuple)else q;t=h.to_tuple()if h else None
 if not t or not t[0]:return None
 c=t[10];owner=c.get_owner()if c else None;m=G(c,'static_mesh')if isinstance(c,u.StaticMeshComponent)else None
 return {'z':(t[5].z-C[2])/100,'label':owner.get_actor_label()if owner else None,'component':c.get_name()if c else None,'mesh':m.get_path_name()if m else None}
def pt(f,o):
 x,y=xy(f,o);return {'f':f,'o':o,'xy_c1':[x,y],'terrain':hit(x,y,ig),'top':hit(x,y,[])}
def steps(x,X,s):
 N=max(1,math.ceil((X-x)/s));return [x+(X-x)*i/N for i in range(N+1)]
def grid(name,f0,f1,o0,o1,pitch):
 rows=[pt(f,o)for f in steps(f0,f1,pitch)for o in steps(o0,o1,pitch)]
 tags={}
 for r in rows:
  k=r['top']['label']if r['top']else 'NO_HIT';tags[k]=tags.get(k,0)+1
 z=[q['terrain']['z']for q in rows if q['terrain']]
 return {'name':name,'bounds_gate_local':[f0,f1,o0,o1],'points':rows,'count':len(rows),'missing_terrain':len(rows)-len(z),'terrain_range':[min(z),max(z)]if z else None,'top_counts':tags}
# Actual old width16m preserved with 18m structural clear span (-9,+9).
# Main floor not filled/replaced. Ornament indicates 12m (±6) ONLY above 5m.
rows=[grid('MainRoadClearFullWidth',-4.,4.,-9.,9.,.25),grid('OuterStructureAndNearApproach',-8.,8.,-24.,24.,.75)]
for sign in(-1,1):
 def interval(x,X):return sorted((sign*x,sign*X))
 for name,f0,f1,o0,o1,ds in [('MainArchPier',-3.,3.,9.,10.5,.25),('SideArchPassage',-3.,3.,10.5,13.3,.25),('OuterSidePier',-3.,3.,13.3,14.6,.25),('SideApronArrival',-6.,-3.,7.3,13.3,.5),('SideApronDeparture',3.,6.,7.3,13.3,.5)]:
  l,r=interval(o0,o1);rows.append(grid(name+'_'+str(sign),f0,f1,l,r,ds))
 # Tower center±18.5, radius4.0, all true support outside current paver.
 tower=[pt(f,o)for f in steps(-4.,4.,.5)for o in steps(sign*18.5-4.,sign*18.5+4.,.5)if math.hypot(f,o-sign*18.5)<=4.001]
 rows.append({'name':'GuardTowerSupport_'+str(sign),'points':tower,'count':len(tower),'terrain_range':[min(q['terrain']['z']for q in tower if q['terrain']),max(q['terrain']['z']for q in tower if q['terrain'])]})
# Existing actual road traversal samples before placement: preserve baseline,
# no added blockers on full existing pavement. Existing side passage approach
# uses independent future apron only where actual supports permit.
def capsule(p,q):
 r=u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;t=h.to_tuple()if h else None
 return {'clear':not bool(t and t[0]),'blocker':t[10].get_owner().get_actor_label()if t and t[0]else None}
walk=[]
for off in(-7.3,-5.3,-2.,0.,2.,5.3,7.3):
 seq=[]
 for f in steps(-4.,4.,.5):
  x,y=xy(f,off);q=hit(x,y,[]);seq.append(world(x,y,q['z']+1.)if q and q['label']=='StreetSpline_Test2'else None)
 for i,(A,B)in enumerate(zip(seq,seq[1:])):
  if A is not None and B is not None:walk.append({'offset_m':off,'interval_i':i,'forward':capsule(A,B),'reverse':capsule(B,A)})
# Future wall connection reserves from lateral tower centres to existing/future
# flanks; no new wall here. Actual center and ±4m envelope.
paths=[('NorthTowerToExistingRoot',[[*xy(0,18.5)],[44.,-13.],[44.,0.],[38.,5.],[30.,12.]]),('SouthTowerToFutureReturn',[[*xy(0,-18.5)],[15.,-55.],[14.,-70.],[12.,-89.42857142857143]])]
connect=[]
for name,control in paths:
 out=[];dist=0.
 for A,B in zip(control,control[1:]):
  l=math.dist(A,B);dx=(B[0]-A[0])/l;dy=(B[1]-A[1])/l
  for f in steps(0,l,1.):
   for o in(-4.,-2.,0.,2.,4.):
    x=A[0]+dx*f-dy*o;y=A[1]+dy*f+dx*o;out.append({'station_m':dist+f,'offset_m':o,'xy_c1':[x,y],'terrain':hit(x,y,ig),'top':hit(x,y,[])})
  dist+=l
 connect.append({'name':name,'controls':control,'length_m':dist,'samples':out})
visual=[]
for actor in actors:
 n0=actor.get_actor_label()
 if not n0.startswith(('C1_EstatePrecinct_TEMP_','C1_TemporaryManorBlockout_','C1_LeftCliff_TEMP_','C1_Rebuild_WallSegment_')):continue
 for comp in actor.get_components_by_class(u.StaticMeshComponent):
  m=G(comp,'static_mesh')
  if not m:continue
  o,e,_=u.SystemLibrary.get_component_bounds(comp);q=local(o)
  visual.append({'label':n0,'component':comp.get_name(),'asset':m.get_path_name(),'center_c1':q,'world_aabb_extent_cm':[e.x,e.y,e.z]})
assert H(FILE)==old and sorted(a.get_actor_label()for a in sub.get_all_level_actors())==labels
OUT.write_text(json.dumps({'scope':'READONLY wide custom gate; no placement, no road mutation or post-gate certification','map':MAP,'map_sha256':old,'actor_count':len(actors),'frame_cm_yaw':C,'gate_center':p,'normal_unit':n,'wall_axis_unit':a,'nominal_structural_clear_width_m':18.,'visual_ornamental_center_width_m':12.,'side_arch_clear_width_m':2.8,'main_barrel_depth_m':6.,'rows':rows,'actual_pre_gate_walk':walk,'future_flank_connection_reserves':connect,'prior_visual_and_wall_component_bounds':visual},indent=2),encoding='utf8')
print('HOE CUSTOM WIDE GATE READONLY COMPLETE',len(rows),sum(q['count']for q in rows),len(walk),str(OUT))
