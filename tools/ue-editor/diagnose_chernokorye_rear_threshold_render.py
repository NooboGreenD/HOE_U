"""Read-only actual render triangle contour, separate from preserved ray diagnostic."""
import unreal as u,json,math,os,hashlib,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';P=R/'docs/w04/chernokorye-rear-court-infill-v2.json';assert hashlib.sha256(P.read_bytes()).hexdigest().upper()=='97D3EE939D6383EF30C69B6117744959D9DFBAA3B1EB63F1FBE474E6DA8E25A0';plan=json.load(open(P));V=u.Vector;G=lambda a,p:a.get_editor_property(p)
w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not u.get_editor_subsystem(u.LevelEditorSubsystem).is_in_play_in_editor();sub=u.get_editor_subsystem(u.EditorActorSubsystem);orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};F=next(a for a in orig if a.get_actor_label()=='C1Pilot_Foundations');comp=F.get_component_by_class(u.StaticMeshComponent);sm=comp.static_mesh;assert sm.get_name()=='SM_W04_ManualPilot_StreetscapeV2';O=V(-2337128.629,-856211.793,3671.268);t=math.radians(74.61460876464841);c,s=math.cos(t),math.sin(t)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[]);report={'status':'DIAGNOSTIC_INCOMPLETE','mesh':sm.get_path_name(),'lod0':sm.get_num_triangles(0),'thresholds':{},'errors':[]};dm=u.DynamicMesh();opts=u.GeometryScriptCopyMeshFromAssetOptions();opts.set_editor_property('request_tangents',False);req=u.GeometryScriptMeshReadLOD();req.set_editor_property('lod_type',u.GeometryScriptLODType.RENDER_DATA);req.set_editor_property('lod_index',0)
try:
 fn=getattr(u.GeometryScript_AssetUtils,'copy_mesh_from_static_mesh_v2',None);assert fn;r=fn(sm,dm,opts,req,False);report['copy_result']=str(r);report['render_triangles_read']=dm.get_triangle_count();assert dm.get_triangle_count()==sm.get_num_triangles(0);T=comp.get_world_transform();tri=[]
 for i in range(dm.get_triangle_count()):
  p=dm.get_triangle_positions(i);assert len(p)==4 and p[0];v=[local(u.MathLibrary.transform_location(T,q))for q in p[1:]];tri.append((i,v,[min(q[0]for q in v),min(q[1]for q in v),max(q[0]for q in v),max(q[1]for q in v)]))
 for id,q in plan['thresholds'].items():
  x=q['door_center_x'];edge=q['outer_y'];z=q['nominal_top'];near=[(i,v,b)for i,v,b in tri if b[0]<=x+1 and b[2]>=x-1 and b[1]<=edge+1 and b[3]>=edge-1 and min(p[2]for p in v)<=z+1 and max(p[2]for p in v)>=z-1];report['thresholds'][id]=[{'id':i,'vertices':v}for i,v,b in near]
 report['status']='RENDER_DATA_DIAGNOSTIC_COMPLETE'
except Exception:report['errors'].append(traceback.format_exc())
assert dirty()==([],[]) and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names;report['no_save']=True;out=D/'rear_court_infill_threshold_render_diagnostic.json';assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print('REAR INFILL RENDER DIAGNOSTIC',report['status'],report.get('render_triangles_read'),len(report['errors']))
