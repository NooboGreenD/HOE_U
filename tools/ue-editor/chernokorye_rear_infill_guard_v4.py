"""Exact main-only V4 guard revision helpers. Never sets the component or saves; caller owns a single tested courtyard transaction."""
import unreal as u,math,json,hashlib,sys
from pathlib import Path
from collections import Counter
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');PLAN=R/'docs/w04/chernokorye-rear-court-plan-v4.json';assert hashlib.sha256(PLAN.read_bytes()).hexdigest().upper()=='4C632DB013667A99CA1CAA136D7EAF299B847639767AA7B93D728BFE8B3AC1AE'
OLD='/Game/HOE/World/West/Chernokorye/RebuildPilot/RearCourt/SM_W04_ManualRearCourtV4_MainOnly';NEW=OLD+'_InfillGuard18';G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base
# Reconstruct precisely the three original Oak prisms for main ordinal18 k=0. No box-based deletion.
def expected_geometry():
 q=json.load(open(PLAN))['segments'][18];A,B=q['A'],q['B'];Z0,Z1=q['z0'][0],q['z1'][0];assert q['kind']=='landing' and A==[[17.2,33.2],[17.2,36.8]]and B==[[18.4,33.2],[18.4,36.8]] and q['max_plinth']<.45 and Z0==Z1
 mesh=base.Mesh(29)
 def prism(A,B,z0,z1,bottom):
  xy=[A[0],B[0],B[1],A[1]];zs=[z0[0],z1[0],z1[1],z0[1]];v=[tuple(100*q for q in (*p,z))for p,z in zip(xy,zs)]+[tuple(100*q for q in (*p,bottom))for p in xy];cen=tuple(sum(p[i]for p in v)/8 for i in range(3))
  for ids in ((0,1,2),(0,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):mesh.face('Oak',[v[i]for i in ids],cen)
 def outer(row,amount):p=row[0];other=row[1];dx,dy=p[0]-other[0],p[1]-other[1];L=math.hypot(dx,dy);return [p[0]+dx/L*amount,p[1]+dy/L*amount]
 A1,A2=outer(A,.02),outer(A,.12);B1,B2=outer(B,.02),outer(B,.12)
 for offset,h in ((.42,.09),(.93,.09)):prism([A1,A2],[B1,B2],[Z0+offset+h]*2,[Z1+offset+h]*2,min(Z0,Z1)+offset)
 p=A1;v=A2;dx,dy=B1[0]-A1[0],B1[1]-A1[1];L=math.hypot(dx,dy);r=[p[0]+dx/L*.10,p[1]+dy/L*.10];s=[v[0]+dx/L*.10,v[1]+dy/L*.10];prism([p,v],[r,s],[Z0+1.02]*2,[Z0+1.02]*2,Z0)
 pos,_,_,tris=mesh.parts['Oak'];out=Counter(tuple(sorted(tuple(round(a,3)for a in pos[i])for i in t))for t in tris);assert sum(out.values())==36 and len(out)==36;return out

def copy_mesh(sm):
 dm=u.DynamicMesh();opts=u.GeometryScriptCopyMeshFromAssetOptions();S(opts,'request_tangents',True);req=u.GeometryScriptMeshReadLOD();S(req,'lod_type',u.GeometryScriptLODType.RENDER_DATA);S(req,'lod_index',0);u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh_v2(sm,dm,opts,req,False);assert dm.get_triangle_count()==sm.get_num_triangles(0);return dm

def tri_record(dm,i):
 p=dm.get_triangle_positions(i);assert len(p)==4 and p[0];pos=[tuple(round(getattr(v,k),3)for k in ('x','y','z'))for v in p[1:]];m=dm.get_triangle_material_id(i);assert len(m)==2 and m[1]
 def triples(method,keys,*args):
  out=getattr(dm,method)(*args,i);values=[x for x in out if all(hasattr(x,k)for k in keys)];valid=[x for x in out if isinstance(x,bool)];assert len(values)==3 and valid==[True],(method,i,out);return [tuple(round(float(getattr(v,k)),6)for k in keys)for v in values]
 n=triples('get_triangle_normals',('x','y','z'));color=triples('get_triangle_vertex_colors',('r','g','b','a'));uv=[triples('get_triangle_u_vs',('x','y'),k)for k in range(dm.get_num_uv_sets())];assert uv
 corners=[(pos[k],n[k],color[k],tuple(v[k]for v in uv))for k in range(3)];rot=[tuple(corners[k:]+corners[:k])for k in range(3)];return tuple(sorted(pos)),(int(m[0]),min(rot))

def material_slots(sm):return [(str(G(x,'material_slot_name')),G(x,'material_interface').get_path_name())for x in G(sm,'static_materials')]

def proof(old):
 assert old.get_path_name().split('.')[0]==OLD and old.get_num_triangles(0)==4056;dm=copy_mesh(old);slots=material_slots(old);oak=[i for i,(name,_)in enumerate(slots)if name=='Oak'];assert len(oak)==1,slots
 exp=expected_geometry();found=Counter();keep=Counter();allrows=Counter();remove=[]
 for i in range(dm.get_triangle_count()):
  geo,record=tri_record(dm,i);allrows[record]+=1
  if geo in exp and record[0]==oak[0]:found[geo]+=1;remove.append(i)
  else:keep[record]+=1
 assert found==exp and len(remove)==36 and sum(keep.values())==4020,('guard support exact source triangle mismatch',found,exp,len(remove));return dm,remove,keep,allrows,slots

def verify_revision(old,new):
 _,_,keep,original,slots=proof(old);assert new.get_num_triangles(0)==4020 and material_slots(new)==slots;assert not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(new),'enabled')and G(G(new,'body_setup'),'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE;dm=copy_mesh(new);actual=Counter(tri_record(dm,i)[1]for i in range(4020))
 if actual!=keep:
  # Pair identical material+position triangles and classify exact per-corner attribute differences, including channel index.
  missing=list((keep-actual).elements());added=list((actual-keep).elements());used=set();detail=[]
  for a in missing:
   idx=next((i for i,b in enumerate(added)if i not in used and a[0]==b[0] and sorted(v[0]for v in a[1])==sorted(v[0]for v in b[1])),None);rec={'old':a,'new':None,'fields':[]}
   if idx is not None:
    used.add(idx);b=added[idx];rec['new']=b
    for p0,n0,c0,uv0 in a[1]:
     match=next((v for v in b[1]if v[0]==p0),None)
     if match is None:rec['fields'].append({'position':p0,'kind':'position_missing'});continue
     _,n1,c1,uv1=match;fields={}
     if n0!=n1:fields['normal']=[n0,n1]
     if c0!=c1:fields['color']=[c0,c1]
     if uv0!=uv1:fields['uv']=[{'channel':j,'before':x,'after':y}for j,(x,y)in enumerate(zip(uv0,uv1))if x!=y];fields['uv_counts']=[len(uv0),len(uv1)]
     if fields:rec['fields'].append({'position':p0,**fields})
    if not rec['fields']:rec['fields'].append({'kind':'winding_or_corner_order'})
   else:rec['fields'].append({'kind':'material_or_position_changed'})
   detail.append(rec)
  report={'status':'GUARD_COPY_ATTRIBUTE_MISMATCH_NO_SWAP_NO_SAVE','old_count':sum(keep.values()),'actual_count':sum(actual.values()),'missing':len(missing),'added':len(added),'matched_pairs':len(used),'differences':detail,'unpaired_new':[v for i,v in enumerate(added)if i not in used]};out=D/'rear_infill_guard_v4d_attribute_diff.json';assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');raise AssertionError(('non-guard geometry/UV/normal/color mismatch',len(added),len(missing),str(out)))
 return dict(old_triangles=4056,removed_exact_guard_triangles=36,remaining_exact_triangles=4020,position_precision_cm=.001,attribute_precision=1e-6,materials_exact=True,all_uv_channels_exact=True,normals_colors_exact=True,old_geometry_untouched=True)

# Deterministic inverse quantization ONLY for six exact original triangle records from preserved V4c diff.
# UE 5.8 MeshNormalsFunctions.cpp: SetMeshTriangleNormals appends three NEW overlay elements and sets only the selected triangle;
# no existing overlay shared elements are modified. Retest entire transient mesh before copying to any candidate asset.
def correct_six_quantization(dm,allrows,remove):
 diag=D/'rear_infill_guard_v4c_attribute_diff.json';assert hashlib.sha256(diag.read_bytes()).hexdigest().upper()=='7D9E1C70A3449803ED40CE5E88E0966B89C618DCB59BE15705B6A1218C031494';d=json.load(open(diag));assert d['status']=='GUARD_COPY_ATTRIBUTE_MISMATCH_NO_SWAP_NO_SAVE' and d['missing']==d['added']==d['matched_pairs']==6 and len(d['differences'])==6
 def tup(x):return tuple(tup(v)for v in x)if isinstance(x,list)else x
 wanted={tup(q['old']):q for q in d['differences']};assert len(wanted)==6
 for oldrec,q in wanted.items():
  assert oldrec[0]==2 and all(set(f)=={'position','normal'} for f in q['fields']) and len(q['fields'])==3
  for f in q['fields']:
   a,b=f['normal'];assert abs(a[0])==.086614 and abs(a[1])==.992126 and a[2]==0 and b==[a[0],math.copysign(1.,a[1]),0.] and a[0]*a[1]>0
 ids=[];expected=allrows.copy();amp=.09;mag=math.sqrt(1-amp*amp);assert round(amp*127)==11 and round(mag*127)==126
 for i in range(4056):
  _,record=tri_record(dm,i)
  if record not in wanted:continue
  assert i not in remove and record[0]==2;norm=dm.get_triangle_normals(i);values=[x for x in norm if all(hasattr(x,k)for k in('x','y','z'))];assert len(values)==3;tri=u.GeometryScriptTriangle();new=[]
  for j,v in enumerate(values):
   assert abs(round(v.x,6))==.086614 and abs(round(v.y,6))==.992126 and round(v.z,6)==0;sign=math.copysign(1.,v.x);a=u.Vector(sign*amp,sign*mag,0);new.append((round(a.x,6),round(a.y,6),0.));name=next((n for n in dir(tri)if n.replace('_','').lower()=='vector'+str(j)),None);assert name,dir(tri);S(tri,name,a)
  result=dm.set_mesh_triangle_normals(i,tri);assert True in (result if isinstance(result,tuple)else (result,)),(i,result);_,after=tri_record(dm,i);assert record[0]==after[0] and all(a[0]==b[0] and a[2:]==b[2:]for a,b in zip(record[1],after[1])) and all(abs(v[1][0])==round(amp,6)and abs(v[1][1])==round(mag,6)for v in after[1]);expected[record]-=1;expected[after]+=1;ids.append(i)
 assert len(ids)==len(set(ids))==6;expected=+expected;actual=Counter(tri_record(dm,i)[1]for i in range(4056));assert actual==expected,('transient correction unexpectedly touched other triangle attributes',len(actual-expected),len(expected-actual));return dict(triangle_ids=ids,exact_original_diff_sha256=hashlib.sha256(diag.read_bytes()).hexdigest().upper(),input_unit_normal_xy=[amp,mag],target_packed_xy=[11,126],all_other_transient_records_exact=True)

def create_revision(old):
 dm,remove,keep,allrows,slots=proof(old);assert not u.EditorAssetLibrary.does_asset_exist(NEW);correction=correct_six_quantization(dm,allrows,remove)
 for i in remove:
  result=dm.delete_triangle_from_mesh(i);assert True in (result if isinstance(result,tuple)else (result,)),(i,result)
 assert dm.get_triangle_count()==4020
 new=u.EditorAssetLibrary.duplicate_asset(OLD,NEW);assert new;opts=u.GeometryScriptCopyMeshToAssetOptions();S(opts,'enable_recompute_normals',False);S(opts,'enable_recompute_tangents',False);S(opts,'emit_transaction',False);S(opts,'replace_materials',False)
 # The old render-data UV channels are already authored; prevent rebuilding lightmap UVs ONLY on new duplicate.
 enum=u.GeometryScriptGenerateLightmapUVOptions;ename=next((n for n in dir(enum)if n.replace('_','').lower()=='donotgeneratelightmapuvs'),None);assert ename,dir(enum);value=getattr(enum,ename);prop=next((n for n in dir(opts)if n.replace('_','').lower()=='generatelightmapuvs'),None);assert prop,dir(opts);S(opts,prop,value);assert G(opts,prop)==value
 u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dm,new,opts,u.GeometryScriptMeshWriteLOD());ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);ed.remove_collisions(new);S(new,'lod_for_collision',0);S(G(new,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 result=verify_revision(old,new);oldcopy=copy_mesh(old);assert Counter(tri_record(oldcopy,i)[1]for i in range(4056))==allrows;result["inverse_quantization"]=correction;return new,result





