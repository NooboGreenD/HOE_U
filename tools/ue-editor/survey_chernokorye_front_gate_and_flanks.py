"""Read-only current protected road cross-sections, potential gate fit and two front flank reserves.
No spawn, no save, no Play. This does not certify fixed gate or close a perimeter.
"""
import unreal as u,os,json,math,hashlib
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');ROOT=Path(r'E:/HOE_5/HOE_U');FILE=ROOT/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
assert os.environ.get('HOE_C1_FRONT_GATE_SURVEY')=='1'and os.environ['HOE_C1_FRONT_GATE_MAP']==MAP
OUT=Path(os.environ['HOE_C1_FRONT_GATE_REPORT']);assert OUT.parent==D and not OUT.exists()
old=H(FILE);assert old==os.environ['HOE_C1_FRONT_GATE_EXPECTED_SHA256'].upper()
S=D/'FreshCliffEstate-20261230_051755.json';A=D/'Upper-survey-20261230_034003.json';B=D/'EstateActual-SAVE-20261230_051941.json'
assert H(S)=='AEB1C42A5BA218992CED7858BA7D096DDB567DEC7CDEBDF9B879068E7928238C'and H(A)=='450F62502ED53387C56CE579A3AE486A6FC5191D7EBE3C37A8B61A835E6EE5ED'and H(B)=='FA093030776B1470DDFDAED08665D3BFA5D643D158DE66B1E9BE520C315437DF'
C=json.loads(S.read_text())['frame_cm_yaw'];co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();labels=sorted(a.get_actor_label()for a in actors);assert len(actors)==int(os.environ['HOE_C1_FRONT_GATE_EXPECTED_ACTORS'])
for n in ('StreetSpline_Test2','C1_Rebuild_WallSegment_01_18m','C1_Rebuild_WallSegment_02_BackWest_18m','C1_Rebuild_WallSegment_03_Northwest_18m','C1_EstatePrecinct_TEMP_Guardhouse','C1_EstatePrecinct_TEMP_Forecourt','C1_LeftCliff_TEMP_CrestSpur'):assert labels.count(n)==1
road=next(a for a in actors if a.get_actor_label()=='StreetSpline_Test2');assert road.get_name()=='BP_HOE_StreetSpline_C_1'and road.get_class().get_path_name()=='/Game/HOE/Editor/Tools/BP_HOE_StreetSpline.BP_HOE_StreetSpline_C'
ss=road.get_components_by_class(u.SplineComponent);assert len(ss)==1;s=ss[0];land=[a for a in actors if 'Landscape'in a.get_class().get_name()];assert land;ig=[a for a in actors if a not in land]
def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(v):
 x=(v.x-C[0])/100;y=(v.y-C[1])/100;return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
def hit(x,y,ignore,complex=False):
 p=world(x,y);q=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,complex,ignore,u.DrawDebugTrace.NONE,True)
 h=q[1]if isinstance(q,tuple)else q;t=h.to_tuple()if h else None
 if not t or not t[0]:return None
 c=t[10];a=c.get_owner()if c else None;m=G(c,'static_mesh')if isinstance(c,u.StaticMeshComponent)else None
 return {'z':(t[5].z-C[2])/100,'label':a.get_actor_label()if a else None,'component':c.get_name()if c else None,'mesh':m.get_path_name()if m else None}
def pt(x,y):return {'x':x,'y':y,'terrain':hit(x,y,ig),'top':hit(x,y,[])}
def steps(a,b,pitch):
 n=max(1,math.ceil((b-a)/pitch));return [a+(b-a)*i/n for i in range(n+1)]
def frame(distance):
 p=s.get_location_at_distance_along_spline(distance*100,u.SplineCoordinateSpace.WORLD);t=s.get_tangent_at_distance_along_spline(distance*100,u.SplineCoordinateSpace.WORLD);q=local(p);dx=t.x*co+t.y*si;dy=-t.x*si+t.y*co;L=math.hypot(dx,dy);assert L>1e-4;return q,(dx/L,dy/L)
def roadkind(h):
 if not h or h['label']!='StreetSpline_Test2':return None
 n=(h['mesh']or '').lower()
 if 'curb'in n:return 'curb'
 if 'sidewalk'in n or 'walk'in n:return 'walk'
 if 'roadsurface'in n:return 'surface'
 return 'other'
# Actual perpendicular road widths by 0.25m transverse samples, along first 65m where gate might fit.
cross=[]
for d in steps(0,65,1.):
 p,t=frame(d);r=[]
 for o in steps(-13,13,.25):
  x=p[0]-t[1]*o;y=p[1]+t[0]*o;h=hit(x,y,[]);r.append({'offset_m':o,'top':h,'kind':roadkind(h)})
 oldhits=[q for q in r if q['kind']]
 bykind={}
 for q in oldhits:bykind.setdefault(q['kind'],[]).append(q['offset_m'])
 cross.append({'station_m':d,'center_c1':p,'unit_tangent':t,'samples':r,'full_road_offsets_m':[min(q['offset_m']for q in oldhits),max(q['offset_m']for q in oldhits)]if oldhits else None,'per_kind_offset_range':{k:[min(v),max(v)]for k,v in bykind.items()}})
# Candidate gate center station 17..47m; actual current tangent is intended
# crossing normal, lateral across portal. Existing fixed art physical 26.6m
# through depth, clear 12m portal, span37.49m along wall. Verify actual all
# road and each semantic component, including curbs; do NOT assume center works.
gates=[]
for d in (17.,21.,25.,29.,33.,37.,41.,45.,47.):
 p,t=frame(d);rows=[]
 for f in steps(-13.35,13.35,1.):
  r=[]
  for o in steps(-13.,13.,.5):
   x=p[0]+t[0]*f-t[1]*o;y=p[1]+t[1]*f+t[0]*o;h=hit(x,y,[]);z=hit(x,y,ig);r.append({'longitudinal_m':f,'lateral_m':o,'top':h,'terrain':z,'kind':roadkind(h)})
  rows.append(r)
 roadpts=[q for r in rows for q in r if q['kind']];outside=[q for q in roadpts if abs(q['lateral_m'])>5.95];surfaceoutside=[q for q in outside if q['kind']=='surface']
 hs=[q['top']['z']for q in roadpts]
 # Gate envelope broad physical footprint, includes side wings; down-rays
 # do not prove passage or obstacles without actual temporary 18m fixture.
 structure=[]
 for f in steps(-13.35,13.35,2.):
  for o in steps(-18.75,18.75,2.):
   x=p[0]+t[0]*f-t[1]*o;y=p[1]+t[1]*f+t[0]*o;q=pt(x,y);q.update({'longitudinal_m':f,'lateral_m':o});structure.append(q)
 gates.append({'station_m':d,'center_c1':p,'normal_unit':t,'wall_axis_unit':[-t[1],t[0]],'nominal_12m_portal_radius':6.,'road_samples':roadpts,'road_samples_outside_portal':len(outside),'surface_samples_outside_portal':len(surfaceoutside),'road_lateral_range':[min(q['lateral_m']for q in roadpts),max(q['lateral_m']for q in roadpts)]if roadpts else None,'road_surface_z_range':[min(hs),max(hs)]if hs else None,'structure_terrain_top':structure,'scope':'unverified fixed gate fit, no collision traversal claim'})
# Two independent real front flank proposals leave honest open road/gate gap,
# and preserve future upper lift access north of y55. Start tower only per
# current proven no-gate configuration; no old tower or segment regeneration.
PLAN=[
 {'id':'FrontNorth','a':[30.,12.],'b':[30.,52.],'root_tower_reserve_radius':12.,'kind':'independent north-front flank; no gate; future civic X42.85+ remains clear; north arrival y55+ reserved'},
 {'id':'FrontSouthReturnCollinear','a':[12.,-89.42857142857143],'b':[-36.,-78.],'root_tower_reserve_radius':12.,'kind':'preferred exact collinear continuation of old01, opposite direction, avoids 5-degree wedge/coplanar deck overlap; true seam fixture required'},
 {'id':'FrontSouthReturnAngled_RECON','a':[12.,-85.],'b':[-36.,-78.],'root_tower_reserve_radius':12.,'kind':'alternate angled only, 5-degree joint could create coplanar wedge, not placement approval'},
]
flanks=[]
for q in PLAN:
 A,B=q['a'],q['b'];L=math.dist(A,B);dx=(B[0]-A[0])/L;dy=(B[1]-A[1])/L;rows=[]
 for d in steps(0,L,1.):
  for o in (-5.,-3.84,-2.,0.,2.,3.84,5.):
   X=A[0]+dx*d-dy*o;Y=A[1]+dy*d+dx*o;r=pt(X,Y);r.update({'station_m':d,'offset_m':o});rows.append(r)
 rad=q['root_tower_reserve_radius'];tower=[pt(x,y)for x in steps(A[0]-rad,A[0]+rad,1.)for y in steps(A[1]-rad,A[1]+rad,1.)if math.dist((x,y),A)<=rad+.001]
 counts={}
 for r in rows+tower:
  k=r['top']['label']if r['top']else 'NO_HIT';counts[k]=counts.get(k,0)+1
 flanks.append(dict(q,length_m=L,body=rows,tower=tower,top_counts=counts,terrain_range=[min(r['terrain']['z']for r in rows+tower if r['terrain']),max(r['terrain']['z']for r in rows+tower if r['terrain'])]))
# Actual visual-only estate bounds cannot be seen in collision rays; record exact
# asset local AABB mapped through C1 actor transforms, for candidate flank/gate fit.
visual=[]
for a in actors:
 n=a.get_actor_label()
 if not n.startswith(('C1_EstatePrecinct_TEMP_','C1_TemporaryManorBlockout_','C1_LeftCliff_TEMP_')):continue
 c=a.get_component_by_class(u.StaticMeshComponent)
 if not c:continue
 m=G(c,'static_mesh');bb=m.get_bounding_box();t=c.get_world_transform()
 P=[local(t.transform_location(V(x,y,z)))for x in(bb.min.x,bb.max.x)for y in(bb.min.y,bb.max.y)for z in(bb.min.z,bb.max.z)]
 visual.append({'label':n,'asset':m.get_path_name(),'bounds_c1_m':[[min(p[k]for p in P)for k in range(3)],[max(p[k]for p in P)for k in range(3)]],'collision':str(c.get_collision_enabled())})
# Old road exact controls/mesh semantics for subsequent gate fixture.
ctrl=[{'station_m':s.get_distance_along_spline_at_spline_point(i)/100,'c1':local(s.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD))}for i in range(s.get_number_of_spline_points())]
meshes={}
for c in road.get_components_by_class(u.SplineMeshComponent):
 m=G(c,'static_mesh');p=m.get_path_name()if m else None;meshes[p]=meshes.get(p,0)+1
assert H(FILE)==old and sorted(a.get_actor_label()for a in sub.get_all_level_actors())==labels
OUT.write_text(json.dumps({'scope':'READONLY_CURRENT front road/gate and flank feasibility; no gate/collision certification, no map edits','map':MAP,'map_sha256':old,'actor_count':len(actors),'frame_cm_yaw':C,'old_road_controls':ctrl,'old_road_generated_meshes':meshes,'road_cross_sections':cross,'gate_candidate_sections':gates,'front_flank_reserves':flanks,'existing_visual_bounds':visual,'fixed_gate_reference_m':{'portal_width':12.,'depth':26.625,'along_wall_span':37.49},'future_reserves':{'upper_lift_access_y_min':55.,'civic_x_min':42.85,'service_north_y_max':48.}},indent=2),encoding='utf8')
print('HOE FRONT GATE FLANKS READONLY COMPLETE',len(cross),len(gates),len(flanks),len(visual),str(OUT))

