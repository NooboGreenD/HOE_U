"""Independent, delayed, read-only replay of saved East subset: no spawn, save, profile or asset mutation."""
import unreal as u,json,math,os,hashlib,traceback
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1' and os.environ.get('HOE_C1_NEXT_MASS_READONLY')=='1'
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
P=D/'next_east_two_fit_v3_actual_preflight.json';assert sha(P)==os.environ['HOE_C1_EAST_TWO_PREFLIGHT_SHA'].upper();pre=read(P);assert pre['status']=='READONLY_COMPLETE_NOT_PLACEMENT' and pre['no_save'] and pre['no_placement']
SAVED=Path(os.environ.get('HOE_C1_EAST_TWO_SAVED_REPORT',str(D/'next_east_two_v3_saved.json')));assert sha(SAVED)==os.environ['HOE_C1_EAST_TWO_SAVED_SHA'].upper();saved=read(SAVED)
assert saved['status']=='EAST_TWO_V3_EXPLICIT_SAVE_PASS'
proof=saved['proof'];assert proof['status']=='ACTUAL_EAST_TWO_PHYSICAL_PASS_UNSAVED' and proof['prefit_sha256']==sha(P) and proof['original_map_sha256']==pre['current_map_sha256']
mapfile=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';assert sha(mapfile)==saved['map_sha256']
ids=proof['ids'];assert ids and len(ids)==len(set(ids)) and set(ids)<=set(('NEXT_01_D5','NEXT_02_E6')) and all(pre['lots'][id]['status']=='ACTUAL_EXACT_SUPPORT_PREFLIGHT_PASS_NOT_PLACED' and not pre['lots'][id]['issues'] for id in ids)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_name()=='Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p);O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def dirty():return ([x.get_path_name()for x in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[x.get_path_name()for x in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
orig=list(sub.get_all_level_actors());orig_names={a.get_name():a.get_actor_label()for a in orig};by={a.get_actor_label():a for a in orig}
labels={n for n in by if n.startswith('C1NextEast_')};expected=set(proof['new_actor_labels']);assert labels==expected and len(orig)==pre['current_label_count']+len(expected)
out=D/'next_east_two_v3_saved_readback.json';assert not out.exists()
report={'status':'INCOMPLETE','prefit_sha256':sha(P),'saved_report_sha256':sha(SAVED),'current_map_sha256':sha(mapfile),'ids':ids,'no_save':True,'no_actor_mutation':True,'part_proof':[],'foundation_proof':[],'physical_surfaces':[],'walking_capsules':[]}
def hit(r):
 h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return {'actor':h[9].get_actor_label(),'xyz':local(h[5])}if h and h[9]else None
def trace(x,y,z,ignore,cx=False):
 return hit(u.SystemLibrary.line_trace_single(w,at(x,y,z+.2),at(x,y,z-.2),u.TraceTypeQuery.ECC_VISIBILITY,cx,ignore,u.DrawDebugTrace.NONE,True))
def capsule(A,B):
 return hit(u.SystemLibrary.capsule_trace_single(w,at(*A),at(*B),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True))
MB='/Game/HOE/World/West/Chernokorye/RebuildPilot/DenseRowKit/Materials/M_DensePilot_'
LB='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/M_W04_Pilot_'
mapping={'W04_Lime':'WarmPlaster','W04_Oak':'WeatheredOak','W04_Ashlar':'FoundationStone'}
def pkg(m):assert m;return m.get_path_name().split('.')[0]
def transform(a,xyz,yaw):
 sc=a.get_actor_scale3d();rot=a.get_actor_rotation();assert math.dist(local(a.get_actor_location()),xyz)<.01 and math.dist((sc.x,sc.y,sc.z),(1.,1.,1.))<1e-7 and abs((rot.yaw-yaw+180)%360-180)<.01 and abs(rot.pitch)<.01 and abs(rot.roll)<.01
def component(a,profile,mobility):
 co=a.get_component_by_class(u.StaticMeshComponent);assert co and co.get_collision_profile_name()==profile and G(co,'mobility')==(u.ComponentMobility.MOVABLE if mobility=='MOVABLE'else u.ComponentMobility.STATIC)
 m=G(co,'static_mesh');assert m;return co,m
def mats(co,m):
 out=[]
 for i,s in enumerate(G(m,'static_materials')):
  base=G(s,'material_interface');assigned=co.get_material(i);assert pkg(base)==pkg(assigned);out.append((str(G(s,'material_slot_name')),str(G(s,'imported_material_slot_name')),pkg(assigned)))
 return out
try:
 for id in ids:
  q=pre['lots'][id];X,Y,Z=q['root_local_xyz'];theta=math.radians(q['yaw']-YAW);cc,ss=math.cos(theta),math.sin(theta);assert q['unit_scale']==[1,1,1]
  f=by['C1NextEast_'+id+'_Foundation'];transform(f,(0.,0.,0.),YAW);co,m=component(f,'BlockAll','STATIC')
  assert pkg(m)=='/Game/HOE/World/West/Chernokorye/RebuildPilot/NextEastTwo/SM_W04_NextEast_'+id+'_Fit' and pkg(m) in proof['asset_paths']
  assert G(G(m,'body_setup'),'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE and G(m,'lod_for_collision')==0 and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(m),'enabled')
  fm=mats(co,m);assert {v[2]for v in fm}=={LB+'FoundationStone',LB+'SidewalkPaver'}
  # Foundation generated in local East frame: exact complete source bounds from frozen cell corners and bottoms.
  verts=[v for b in q['cells']for v in b['vertices_xyz']]+[[*v[:2],b['bottom_z']]for b in q['cells']for v in b['vertices_xyz']]
  want=[100*min(v[i]for v in verts)for i in range(3)]+[100*max(v[i]for v in verts)for i in range(3)]
  bb=m.get_bounding_box();got=[bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z];assert max(abs(a-b)for a,b in zip(want,got))<.25
  assert m.get_num_triangles(0)==12*len(q['cells'])
  report['foundation_proof'].append({'actor':f.get_actor_label(),'asset':pkg(m),'profile':'BlockAll','mobility':'STATIC','materials':fm,'bounds_cm':got,'triangles':m.get_num_triangles(0)})
  for n,v in q['assets'].items():
   a=by['C1NextEast_'+id+'_'+n.split('_')[-1]];co,m=component(a,v['component_profile'],v['mobility']);assert m.get_path_name()==v['asset'] and m.get_num_triangles(0)==v['triangles']
   bb=m.get_bounding_box();actual=[bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z];assert max(abs(a-b)for a,b in zip(actual,v['bounds_cm']))<.25
   if 'collision_proxy'in v:assert G(m,'complex_collision_mesh').get_path_name()==v['collision_proxy']
   px,py,pz=v['relative_pivot_cm'];xyz=(X+(px*cc-py*ss)/100,Y+(px*ss+py*cc)/100,Z+pz/100);adj=90 if n.endswith('_DoorFront')else -90 if n.endswith('_DoorRear')else 0;transform(a,xyz,q['yaw']+adj)
   am=mats(co,m);used=[]
   for slot,imp,path in am:
    k=next((x for x in(slot,imp)if x in v['material_slots']),None);assert k and path==(LB+mapping[k]if k in mapping else MB+k),(n,slot,imp,path);used.append(k)
   assert used==v['material_slots']
   report['part_proof'].append({'actor':a.get_actor_label(),'asset':m.get_path_name(),'xyz':xyz,'yaw':q['yaw']+adj,'unit_scale':True,'profile':v['component_profile'],'mobility':v['mobility'],'materials':am,'bounds_cm':actual})
  only=[a for a in orig if a!=f]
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
 assert len(report['physical_surfaces'])==len(proof['physical_surfaces']) and len(report['walking_capsules'])==len(proof['walking_capsules']) and len(report['part_proof'])==len(proof['part_proof'])
 assert dirty()==([],[]) and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==orig_names and sha(mapfile)==saved['map_sha256']
 report['status']='EAST_TWO_V3_INDEPENDENT_SAVED_READBACK_PASS';out.write_text(json.dumps(report,indent=2),encoding='utf8');u.log(report['status'])
except Exception:
 report['status']='EAST_TWO_V3_INDEPENDENT_SAVED_READBACK_FAILED';report['error']=traceback.format_exc();out.write_text(json.dumps(report,indent=2),encoding='utf8');raise