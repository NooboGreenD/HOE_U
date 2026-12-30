"""Read-only actual 215m right-garden contour path and optional upper stepped reconnaissance. No map changes/Play/save."""
import os,math,json,hashlib,time
from pathlib import Path
import unreal as u
assert os.environ['HOE_C1_RIGHT_GARDEN_SURVEY']=='1';MODE=os.environ.get('HOE_C1_RIGHT_GARDEN_SURVEY_MODE','PRIMARY');assert MODE in ('PRIMARY','ALL');R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';FILE=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';P=R/'docs/w04/chernokorye-right-garden-primary-contour-v1.json';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();assert sha(P)=='2C25307E01F0D6397B6C13B837ED968791F3ADA1107DBB434DA55DB7E105B9B8';plan=json.load(open(P));assert len(plan['rows'])==89 and plan['cells_count']==176 and len(plan['primary_dense_probe_points'])==3533 and len(plan['stepped_alternate_survey_points'])==1183;oldsha=sha(FILE);assert oldsha==os.environ['HOE_C1_RIGHT_GARDEN_EXPECTED_SHA256'].upper();OUT=Path(os.environ['HOE_C1_RIGHT_GARDEN_REPORT']);assert OUT.is_absolute()and OUT.parent==D and not OUT.exists();ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()==MAP+'.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor();actors=sub.get_all_level_actors();n=len(actors);assert n==int(os.environ['HOE_C1_RIGHT_GARDEN_EXPECTED_ACTORS']);labels={a.get_name():a.get_actor_label()for a in actors};by={a.get_actor_label():a for a in actors};land=[a for a in actors if isinstance(a,u.LandscapeProxy)];assert land;ignore=[a for a in actors if a not in land];src='C1LowerGardenArrival_Terraces';dst='C1IntermediateTerrace_MiddleRightGarden_Terrace_PedestrianTerrace_TEMP';C=plan['frame_cm_yaw'];co,si=math.cos(math.radians(C[3])),math.sin(math.radians(C[3]));V=u.Vector

def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def ray(x,y,ig,complex=False):
 p=world(x,y);q=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,50000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,complex,ig,u.DrawDebugTrace.NONE,True);h=q[1] if isinstance(q,tuple)else q;t=h.to_tuple()if h else None
 if not t or not t[0]:return None
 a=t[9];c=t[10];return dict(z=(t[5].z-C[2])/100,label=a.get_actor_label()if a else None,component=c.get_name()if c else None)
def points(values):
 out=[]
 for x,y in values:
  g=ray(x,y,ignore);top=ray(x,y,[]);out.append(dict(xy=[x,y],terrain=g,top=top,occupied=bool(top and g and top['label']!=g['label'] and abs(top['z']-g['z'])>.025)))
 return out
primary=points(plan['primary_dense_probe_points']);alt=points(plan['stepped_alternate_survey_points']) if MODE=='ALL'else[];seams=[]
# Actual source is before route, actual detached pad is after route; isolated rays outside exact terminal should be absent, inward must hit exact source. No assumption absent stages are saved.
for row,name,inside,expected in[(plan['rows'][0],src,-1,plan['source_seam_screen_xyz']),(plan['rows'][-1],dst,1,plan['destination_seam_screen_xyz'])]:
 normal=row['normal'];t=(normal[1],-normal[0]);a=by.get(name);only=[q for q in actors if q!=a];entries=[]
 for off in (-.9,-.45,0.,.45,.9) if name==src else(-1.6,-.8,0.,.8,1.6):
  x,y=row['center_xy'][0]+normal[0]*off,row['center_xy'][1]+normal[1]*off;rr=[]
  for ds in (-.20,-.025,.025,.20):
   X,Y=x+t[0]*ds,y+t[1]*ds;rr.append(dict(ds=ds,inside=ds*inside>0,actor_simple=ray(X,Y,only)if a else None,actor_complex=ray(X,Y,only,True)if a else None,world=ray(X,Y,[]),terrain=ray(X,Y,ignore)))
  entries.append(dict(offset_m=off,xy=[x,y],records=rr))
 seams.append(dict(label=name,present=bool(a),expected_screen_xyz=expected,tangent=t,records=entries))
# World AABBs actual rail/depot-related actors, report exact minimum distance rather than silently authoring around a reservation. Unrelated rail references remain visible for root review.
rail=[]
for a in actors:
 name=a.get_actor_label();q=name.lower()
 if a in land or not any(v in q for v in ('rail','track','ballast','train','r479','depot','haul','turnout','turntable','bridge')):continue
 p,e=a.get_actor_bounds(False);rail.append(dict(label=name,center_world_cm=[p.x,p.y,p.z],extent_cm=[e.x,e.y,e.z]))
def bbox(P):v=[world(*q)for q in P];return min(p.x for p in v),min(p.y for p in v),max(p.x for p in v),max(p.y for p in v)
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
margin=[]
for r in rail:
 x,y,z=r['center_world_cm'];X,Y,Z=r['extent_cm'];b=[x-X,y-Y,x+X,y+Y];g0=min((gap(bbox([a['row_xy'][0],a['row_xy'][-1],b0['row_xy'][0],b0['row_xy'][-1]]),b),i)for i,(a,b0)in enumerate(zip(plan['rows'],plan['rows'][1:])));margin.append(dict(label=r['label'],min_AABB_gap_m=g0[0],route_cell=g0[1]))
assert dirty()==([],[])and sha(FILE)==oldsha and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==labels
out=dict(status='RIGHT_GARDEN_CURRENT_READONLY_COMPLETE',map=MAP,map_sha256=oldsha,actor_count=n,mode=MODE,plan_sha256=sha(P),primary_points=primary,optional_upper_points=alt,primary_missing=sum(not q['terrain']for q in primary),primary_occupied=sum(q['occupied']for q in primary),optional_missing=sum(not q['terrain']for q in alt),optional_occupied=sum(q['occupied']for q in alt),seams=seams,rail_and_depot_bounds=rail,rail_AABB_gaps=sorted(margin,key=lambda q:q['min_AABB_gap_m']),not_build_approval=True);OUT.write_text(json.dumps(out,indent=2),encoding='utf8');print('RIGHT GARDEN CURRENT READONLY COMPLETE',n,len(primary),out['primary_missing'],out['primary_occupied'],len(alt),out['optional_missing'],[q['present']for q in seams],str(OUT))
