"""Read-only F4/F5 whole width foundation collision + actual render triangle audit; no save."""
import unreal as u,json,math,os,hashlib,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';P=R/'docs/w04/chernokorye-rear-court-infill-v2.json';assert hashlib.sha256(P.read_bytes()).hexdigest().upper()=='97D3EE939D6383EF30C69B6117744959D9DFBAA3B1EB63F1FBE474E6DA8E25A0';plan=json.load(open(P));V=u.Vector;G=lambda a,p:a.get_editor_property(p)
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor();sub=u.get_editor_subsystem(u.EditorActorSubsystem);orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};F=next(a for a in orig if a.get_actor_label()=='C1Pilot_Foundations');comp=F.get_component_by_class(u.StaticMeshComponent);sm=comp.static_mesh;assert sm.get_name()=='SM_W04_ManualPilot_StreetscapeV2';land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;O=V(-2337128.629,-856211.793,3671.268);t=math.radians(74.61460876464841);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
def trace(x,y,z,ignore,complex):
 r=u.SystemLibrary.line_trace_single(w,at(x,y,z+1),at(x,y,z-1),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;return dict(actor=raw[9].get_actor_label(),xyz=local(raw[5]),normal=str(raw[6]))if raw and raw[9]else None
assert dirty()==([],[]);report={'status':'DIAGNOSTIC_INCOMPLETE','mesh':sm.get_path_name(),'lod0':sm.get_num_triangles(0),'thresholds':{},'errors':[]};only=[a for a in orig if a!=F];onlyland=[a for a in orig if a not in land]
try:
 dm=u.DynamicMesh();u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh(sm,dm,u.GeometryScriptCopyMeshFromAssetOptions(),u.GeometryScriptMeshReadLOD());T=comp.get_world_transform();tri=[];assert dm.get_triangle_count()==sm.get_num_triangles(0)
 for i in range(dm.get_triangle_count()):
  p=dm.get_triangle_positions(i);assert len(p)==4 and p[0];v=[local(u.MathLibrary.transform_location(T,q))for q in p[1:]];tri.append((i,v,[min(q[0]for q in v),min(q[1]for q in v),max(q[0]for q in v),max(q[1]for q in v)]))
 report['render_triangles_read']=len(tri)
except Exception:report['errors'].append(traceback.format_exc());tri=[]
def z_at(v,x,y):
 A,B,C=v;den=(B[1]-C[1])*(A[0]-C[0])+(C[0]-B[0])*(A[1]-C[1]);
 if abs(den)<1e-12:return None
 a=((B[1]-C[1])*(x-C[0])+(C[0]-B[0])*(y-C[1]))/den;b=((C[1]-A[1])*(x-C[0])+(A[0]-C[0])*(y-C[1]))/den;c=1-a-b
 return a*A[2]+b*B[2]+c*C[2] if min(a,b,c)>=-1e-7 else None
for id,q in plan['thresholds'].items():
 x=q['door_center_x'];edge=q['outer_y'];z=q['nominal_top'];near=[(i,v,b)for i,v,b in tri if b[0]<=x+.8 and b[2]>=x-.8 and b[1]<=edge+1 and b[3]>=edge-.8];rec={'nominal':q,'render_local_triangles':[{'id':i,'vertices':v}for i,v,b in near],'lanes':[]};report['thresholds'][id]=rec
 for off in(-.70,-.60,-.54,-.36,-.18,0,.18,.36,.54,.60,.70):
  rows=[];xx=x+off
  for j in range(81):
   yy=edge-.60+j*.02;ts=[]
   for i,v,b in near:
    if b[0]-1e-7<=xx<=b[2]+1e-7 and b[1]-1e-7<=yy<=b[3]+1e-7:
     h=z_at(v,xx,yy)
     if h is not None:ts.append((i,h))
   rows.append(dict(x=xx,y=yy,foundation_simple=trace(xx,yy,z,only,False),foundation_complex=trace(xx,yy,z,only,True),world_simple=trace(xx,yy,z,[],False),world_complex=trace(xx,yy,z,[],True),render_heights=sorted(ts,key=lambda p:-p[1])))
  rec['lanes'].append(dict(offset=off,rows=rows))
assert dirty()==([],[]) and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names;report['status']='DIAGNOSTIC_COMPLETE_NO_SAVE';out=D/'rear_court_infill_threshold_diagnostic.json';assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print('REAR INFILL THRESHOLD DIAGNOSTIC COMPLETE',len(report['thresholds']),len(tri),len(report['errors']))
