"""Strict actual-prefit East houses, no automatic save. Owner-approved only; delayed proof required."""
import unreal as u,json,math,os,sys,hashlib,traceback
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1' and os.environ.get('HOE_C1_EAST_TWO_OWNER_APPROVED')=='1' and os.environ.get('HOE_C1_EAST_TWO_DEFER_VERIFY')=='1'
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
P=D/'next_east_two_fit_v3_actual_preflight.json';assert sha(P)==os.environ['HOE_C1_EAST_TWO_PREFLIGHT_SHA'].upper();pre=read(P);assert pre['status']=='READONLY_COMPLETE_NOT_PLACEMENT' and pre['no_save'] and pre['no_placement']
mapfile=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';assert sha(mapfile)==pre['current_map_sha256']
ids=os.environ['HOE_C1_EAST_TWO_LOTS'].split(',');assert ids and len(ids)==len(set(ids)) and set(ids)<=set(('NEXT_01_D5','NEXT_02_E6')) and all(pre['lots'][id]['status']=='ACTUAL_EXACT_SUPPORT_PREFLIGHT_PASS_NOT_PLACED' and not pre['lots'][id]['issues'] for id in ids)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_name()=='Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
orig=list(sub.get_all_level_actors());orig_names={a.get_name():a.get_actor_label()for a in orig};assert len(orig)==pre['current_label_count'] and not any(v.startswith('C1NextEast_')for v in orig_names.values())
def dirty():return ([x.get_path_name()for x in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[x.get_path_name()for x in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base
base.MESH_DIR='/Game/HOE/World/West/Chernokorye/RebuildPilot/NextEastTwo'
mat=u.load_asset('/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/M_W04_Pilot_FoundationStone');paver=u.load_asset('/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/M_W04_Pilot_SidewalkPaver');assert mat and paver
for id in ids:assert not u.EditorAssetLibrary.does_asset_exist(base.MESH_DIR+'/SM_W04_NextEast_'+id+'_Fit')
out=D/'next_east_two_v3_assembled_unsaved.json';assert not out.exists()
created=[];report={'status':'INCOMPLETE','prefit_sha256':sha(P),'original_map_sha256':sha(mapfile),'ids':ids,'no_auto_save':True,'new_actor_labels':[],'asset_paths':[],'physical_surfaces':[],'walking_capsules':[],'part_proof':[]};parts={};foundations={}
def spawn(label,asset,loc,yaw,profile,mobility):
 a=sub.spawn_actor_from_class(u.StaticMeshActor,loc,u.Rotator(yaw=yaw));assert a;created.append(a);a.set_actor_label('C1NextEast_'+label);a.set_folder_path('C1 Rebuild/05 East Massing');S(a,'tags',[u.Name('C1_Rebuild_NextEastTwo_20261230')]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(asset);comp.set_mobility(u.ComponentMobility.MOVABLE if mobility=='MOVABLE'else u.ComponentMobility.STATIC);comp.set_collision_profile_name(profile);a.set_actor_scale3d(V(1,1,1));report['new_actor_labels'].append(a.get_actor_label());return a
def make_support(id,q):
 mesh=base.Mesh(29);name='SM_W04_NextEast_'+id+'_Fit'
 for b in q['cells']:
  assert all(p['pass']for p in b['ground_checks']);xy=b['vertices_xyz'];z=b['bottom_z'];v=[tuple(100*k for k in p)for p in xy]+[tuple(100*k for k in(*p[:2],z))for p in xy];cen=tuple(sum(p[i]for p in v)/8 for i in range(3));kind='Stone'if b['kind']=='Bearing' else'Paver'
  for tri in((0,1,2),(0,2,3)):mesh.face(kind,[v[i]for i in tri],cen)
  for tri in((4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):mesh.face('Stone',[v[i]for i in tri],cen)
 assert u.EditorAssetLibrary.make_directory(base.MESH_DIR)or u.EditorAssetLibrary.does_directory_exist(base.MESH_DIR)
 base.NO_NANITE=tuple(base.NO_NANITE)+(name,);dyn,slots=base.to_dynamic(mesh);sm=base.write_static_mesh(name,dyn,{'Stone':mat,'Paver':paver},slots,'complex');assert sm
 ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);n=ed.get_nanite_settings(sm);S(n,'enabled',False);ed.set_nanite_settings(sm,n,True);ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 report['asset_paths'].append(sm.get_path_name().split('.')[0]);return spawn(id+'_Foundation',sm,O,YAW,'BlockAll','STATIC')
try:
 for id in ids:
  q=pre['lots'][id];X,Y,Z=q['root_local_xyz'];theta=math.radians(q['yaw']-YAW);cc,ss=math.cos(theta),math.sin(theta);assert q['unit_scale']==[1,1,1];foundations[id]=make_support(id,q)
  for n,v in q['assets'].items():
   m=u.load_asset(v['asset']);assert m and m.get_num_triangles(0)==v['triangles'];bb=m.get_bounding_box();actual=[bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z];assert max(abs(a-b)for a,b in zip(actual,v['bounds_cm']))<.25
   px,py,pz=v['relative_pivot_cm'];xyz=(X+(px*cc-py*ss)/100,Y+(px*ss+py*cc)/100,Z+pz/100);adj=90 if n.endswith('_DoorFront')else -90 if n.endswith('_DoorRear')else 0
   a=spawn(id+'_'+n.split('_')[-1],m,at(*xyz),q['yaw']+adj,v['component_profile'],v['mobility']);parts[a.get_name()]=(a,m,xyz,q['yaw']+adj)
except Exception:
 for a in reversed(created):sub.destroy_actor(a)
 raise
def hit(r):
 h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return {'actor':h[9].get_actor_label(),'xyz':local(h[5])}if h and h[9]else None
def trace(x,y,z,ignore,cx=False):
 return hit(u.SystemLibrary.line_trace_single(w,at(x,y,z+.2),at(x,y,z-.2),u.TraceTypeQuery.ECC_VISIBILITY,cx,ignore,u.DrawDebugTrace.NONE,True))
def capsule(A,B):
 return hit(u.SystemLibrary.capsule_trace_single(w,at(*A),at(*B),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True))
def finish_physical_checks():
 try:
  now=list(sub.get_all_level_actors());assert {a.get_name():a.get_actor_label()for a in now if a not in created}==orig_names
  for a,m,xyz,yaw in parts.values():
   co=a.get_component_by_class(u.StaticMeshComponent);sc=a.get_actor_scale3d();assert co.static_mesh==m and math.dist(local(a.get_actor_location()),xyz)<.01 and math.dist((sc.x,sc.y,sc.z),(1.,1.,1.))<1e-7 and abs((a.get_actor_rotation().yaw-yaw+180)%360-180)<.01
   report['part_proof'].append({'actor':a.get_actor_label(),'asset':m.get_path_name(),'xyz':xyz,'yaw':yaw,'unit_scale':True})
  for id in ids:
   q=pre['lots'][id];f=foundations[id];only=[a for a in now if a!=f]
   for i,b in enumerate(q['cells']):
    for p in b['ground_checks']:
     x,y,z=p['xyz'];hs=trace(x,y,z,only);hc=trace(x,y,z,only,True);assert all(h and h[9]==f and abs(local(h[5])[2]-z)<.035 for h in(hs,hc)),(id,i,info(hs),info(hc));rec={'id':id,'cell':i,'kind':b['kind'],'xyz':[x,y,z],'simple':info(hs),'complex':info(hc)}
     if b['kind']!='Bearing':
      vis=trace(x,y,z,[]);assert vis and vis[9]==f and abs(local(vis[5])[2]-z)<.035,(id,i,info(vis));rec['visible']=info(vis)
     report['physical_surfaces'].append(rec)
   for app in q['approaches']:
    ee=app['edges'];q0=ee[len(ee)//2];a,b=q0['threshold'],q0['edge'];direction=((b[0]-a[0])/q0['run'],(b[1]-a[1])/q0['run'])
    A=(a[0]-.65*direction[0],a[1]-.65*direction[1],a[2]+1.12);B=(a[0]+.5*direction[0],a[1]+.5*direction[1],a[2]+(b[2]-a[2])*.5/q0['run']+1.12);C=(b[0],b[1],b[2]+1.12)
    for start,end in((A,B),(B,C)):
     h=capsule(start,end);report['walking_capsules'].append({'id':id,'kind':app['kind'],'clear':not bool(h),'hit':info(h)});assert not h,(id,app['kind'],info(h))
  assert sha(mapfile)==pre['current_map_sha256'];report['status']='ACTUAL_EAST_TWO_PHYSICAL_PASS_UNSAVED';out.write_text(json.dumps(report,indent=2),encoding='utf-8');u.log(report['status'])
 except Exception:
  report['status']='PHYSICAL_FAILED_NO_SAVE';report['error']=traceback.format_exc();out.write_text(json.dumps(report,indent=2),encoding='utf-8')
  for a in reversed(created):sub.destroy_actor(a)
  raise
u.log('EAST TWO ASSEMBLED AWAIT DELAYED PHYSICAL CHECK; NO SAVE')