"""Native explicit 51.74m Hauliers extension + separate raised sidewalk/curb/bed and temporary barrier. No automatic save."""
import unreal as u,json,math,os,sys,hashlib,traceback
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'
ACTION=os.environ['HOE_C1_HAULIERS_NATIVE_ACTION'];assert ACTION in('assemble','readback')
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
P=R/'docs/w04/chernokorye-hauliers-explicit-rows-v5.json';assert sha(P)=='3E388F3D9EBAD7C9B8D432885007D7D735CA789489D1A7328018CAA9067F68A1';plan=read(P);rows=plan['rows']
PRE=D/'hauliers_native_v5_actual_preflight.json';assert sha(PRE)==os.environ['HOE_C1_HAULIERS_NATIVE_PREFLIGHT_SHA'].upper();pre=read(PRE);assert pre['status']=='NATIVE_HAULIERS_V5_READONLY_COMPLETE_NOT_APPROVAL' and pre['screen']=='ACTUAL_NATIVE_V5_SUPPORT_PREFLIGHT_PASS_NOT_BUILT' and not pre['issues'] and pre['source_solution_sha256']==sha(P) and pre['no_build']
mapfile=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';saved=None
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_HAULIERS_NATIVE_OWNER_APPROVED')=='1' and os.environ.get('HOE_C1_HAULIERS_NATIVE_DEFER_VERIFY')=='1' and sha(mapfile)==pre['current_umap_sha256']
else:
 sp=D/'hauliers_native_v5_saved.json';assert sha(sp)==os.environ['HOE_C1_HAULIERS_NATIVE_SAVED_SHA'].upper();saved=read(sp);assert saved['status']=='HAULIERS_NATIVE_V5_EXPLICIT_SAVE_PASS' and sha(mapfile)==saved['map_sha256'] and saved['proof']['preflight_sha256']==sha(PRE) and saved['proof']['status']=='NATIVE_HAULIERS_V5_PHYSICAL_PASS_UNSAVED'
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_name()=='Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def vec(x,y,z):return V(100*(x*c-y*s),100*(x*s+y*c),100*z)
orig=list(sub.get_all_level_actors());orig_names={a.get_name():a.get_actor_label()for a in orig};by={a.get_actor_label():a for a in orig}
labels={'C1HauliersStage1_'+n for n in ('NativeSource','RoadBed','Pavers','Curbs','TemporaryBarrier')}
if ACTION=='assemble':assert len(orig)==pre['current_actor_count'] and not labels&set(by)
else:assert len(orig)==pre['current_actor_count']+5 and set(by)&labels==labels and set(saved['new_labels'])==labels
old=by['C1WestT_HauliersStub'];oldfit=by['C1WestT_Surface'];oldcurb=by['C1WestT_Curbs']
oldprofile=G(old,'profile');oldsp=G(old,'path_spline')
FIELDS=('carriageway_width_cm','left_shoulder_cm','right_shoulder_cm','crown_crossfall_pct','shoulder_fall_pct','max_shoulder_fit_pct','sample_step_cm','uv_along_tile_cm','uv_across_tile_cm','min_bend_radius_cm','max_grade_pct','left_fence','right_fence','fence_spacing_cm','fence_outset_cm','fence_panel_native_length_cm','natural_surface','natural_clearance_cm','natural_crown_pct','natural_rut_depth_cm','natural_max_crossfall_pct','interrupted_fence_runs','fence_run_length_cm','fence_run_gap_cm','roadside_exclusions','fit_roadside_to_landscape','lamp_base_half_width_cm','road_lamps','lamp_side_mode','lamp_interval_cm','lamp_outset_cm','lamp_arm_positive_y','lamp_emitter_local_cm','lamp_lights','lamp_intensity')
def sig(p):
 return {k:(tuple((G(q,'start_cm'),G(q,'end_cm'),G(q,'side'))for q in G(p,k))if k=='roadside_exclusions'else tuple((G(p,k).x,G(p,k).y,G(p,k).z))if k=='lamp_emitter_local_cm'else G(p,k))for k in FIELDS}
def tuplev(v):return (v.x,v.y,v.z)
def old_state():
 return sig(G(old,'profile')),str(G(old,'terrain_fit')),G(old,'uv_origin_cm'),tuple((local(oldsp.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD)),tuplev(oldsp.get_arrive_tangent_at_spline_point(i,u.SplineCoordinateSpace.WORLD)),tuplev(oldsp.get_leave_tangent_at_spline_point(i,u.SplineCoordinateSpace.WORLD)))for i in range(oldsp.get_number_of_spline_points()))
old_before=old_state();assert old_before[0]['natural_surface'] and old_before[0]['carriageway_width_cm']==480.
def detached():
 q=u.HOERoadProfile()
 for k in FIELDS:
  value=G(oldprofile,k)
  if k=='roadside_exclusions':
   copy=[]
   for item in value:
    entry=u.HOERoadsideExclusion()
    for key in ('start_cm','end_cm','side'):S(entry,key,G(item,key))
    copy.append(entry)
   value=copy
  elif k=='lamp_emitter_local_cm':value=V(value.x,value.y,value.z)
  S(q,k,value)
 assert sig(q)==old_before[0] and old_state()==old_before
 for k,v in [('max_grade_pct',12.),('min_bend_radius_cm',1400.),('sample_step_cm',100.),('left_fence',False),('right_fence',False),('road_lamps',False),('fit_roadside_to_landscape',False)]:S(q,k,v)
 assert old_state()==old_before;return q
def dirty():return ([x.get_path_name()for x in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[x.get_path_name()for x in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[])
report={'status':'INCOMPLETE','action':ACTION,'preflight_sha256':sha(PRE),'source_sha256':sha(P),'original_map_sha256':sha(mapfile),'new_labels':sorted(labels),'asset_paths':[],'no_auto_save':True,'native_geometry':{},'physical_surfaces':[],'terminal_seams':[],'walking_capsules':[]}
created=[];new={}
MB='/Game/HOE/World/West/Chernokorye/RebuildPilot/'
mats={k:u.load_asset(MB+'StreetLookdev/Materials/M_W04_Pilot_'+v)for k,v in [('Road','RoadCobble'),('Paver','SidewalkPaver'),('Stone','FoundationStone')]}
mats['Curb']=u.load_asset(MB+'StreetLookdevCurb/Materials/M_W04_Pilot_CurbStone');mats['Wood']=u.load_asset(MB+'DenseRowKit/Materials/M_DensePilot_W04_OakDark');assert all(mats.values())
def mark(a,key):
 assert a;created.append(a);a.set_actor_label('C1HauliersStage1_'+key);a.set_folder_path('C1 Rebuild/06 Hauliers Stage1');S(a,'tags',[u.Name('C1_HauliersStage1_NativeV5_20261230')]);a.set_actor_scale3d(V(1,1,1));new[key]=a;return a
def make_native():
 a=mark(sub.spawn_actor_from_class(u.HOERoadProfileActor,O,u.Rotator(yaw=YAW)),'NativeSource');S(a,'rebuild_on_construction',False);S(a,'profile',detached());S(a,'uv_origin_cm',G(old,'uv_origin_cm')+oldsp.get_spline_length());sp=G(a,'path_spline');sp.clear_spline_points(False)
 dat=[]
 for i,q in enumerate(rows):
  x,y=q['xy'];tx,ty=q['t'];z=q['native_center_z']
  arr=max(.01,q['s']-rows[i-1]['s'])if i else rows[1]['s']-q['s'];dep=max(.01,rows[i+1]['s']-q['s'])if i+1<len(rows)else arr
  if i==0:grade=plan['incoming_measured_grade_pct']/100.
  else:grade=(rows[min(i+1,len(rows)-1)]['native_center_z']-rows[i-1]['native_center_z'])/(rows[min(i+1,len(rows)-1)]['s']-rows[i-1]['s'])
  assert abs(grade)<=.120001;sp.add_spline_point(at(x,y,z),u.SplineCoordinateSpace.WORLD,False);sp.set_spline_point_type(i,u.SplinePointType.CURVE_CUSTOM_TANGENT,False)
  sp.set_tangents_at_spline_point(i,vec(tx*arr,ty*arr,grade*arr),vec(tx*dep,ty*dep,grade*dep),u.SplineCoordinateSpace.WORLD,False)
  row=u.HOERoadAuthoredCrossSection();S(row,'top_z_cm',[100*h for h in q['native_top_z_m']]);dat.append(row)
 sp.update_spline();S(a,'authored_cross_sections',dat);S(a,'terrain_fit',u.HOERoadTerrainFit.EXPLICIT_AUTHORED_CROSS_SECTIONS);S(a,'carriageway_material',mats['Road']);S(a,'left_shoulder_material',mats['Road']);S(a,'right_shoulder_material',mats['Road'])
 a.rebuild_road();assert G(a,'last_build_valid'),G(a,'generation_status');assert old_state()==old_before
 return a
def interp(o,zs):
 off=plan['native_offsets_m']
 for j,(a,b)in enumerate(zip(off,off[1:])):
  if a-1e-8<=o<=b+1e-8:return zs[j]+(zs[j+1]-zs[j])*(o-a)/(b-a)
 raise ValueError(o)
# Independent visual structural bed under real native collision; exposed edges and bottoms closed, no duplicates at internal seams.
def grid(mesh,top,bottom,kind,side):
 N,M=len(top),len(top[0]);v=lambda p:tuple(100*x for x in p)
 for i in range(N-1):
  for j in range(M-1):
   A,B=top[i][j:j+2];D,E=top[i+1][j:j+2];aa,bb=bottom[i][j:j+2];dd,ee=bottom[i+1][j:j+2]
   mid=tuple(sum(p[k]for p in(A,B,D,E,aa,bb,dd,ee))/8*100 for k in range(3))
   for tri in((A,B,D),(D,B,E)):mesh.face(kind,[v(p)for p in tri],mid)
   for tri in((aa,dd,bb),(dd,ee,bb)):mesh.face(side,[v(p)for p in tri],mid)
   if j==0:mesh.face(side,[v(p)for p in(A,D,dd,aa)],mid)
   if j==M-2:mesh.face(side,[v(p)for p in(B,bb,ee,E)],mid)
   if i==0:mesh.face(side,[v(p)for p in(A,aa,bb,B)],mid)
   if i==N-2:mesh.face(side,[v(p)for p in(D,E,ee,dd)],mid)
def mesh_asset(key,mesh):
 name='SM_W04_HauliersStage1_'+key;folder=MB+'HauliersStage1'
 assert not u.EditorAssetLibrary.does_asset_exist(folder+'/'+name)
 assert u.EditorAssetLibrary.make_directory(folder)or u.EditorAssetLibrary.does_directory_exist(folder)
 base.MESH_DIR=folder;base.NO_NANITE=tuple(base.NO_NANITE)+(name,);dyn,slots=base.to_dynamic(mesh);sm=base.write_static_mesh(name,dyn,mats,slots,'complex');assert sm
 ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);n=ed.get_nanite_settings(sm);S(n,'enabled',False);ed.set_nanite_settings(sm,n,True);ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
 a=mark(sub.spawn_actor_from_class(u.StaticMeshActor,O,u.Rotator(yaw=YAW)),key);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(sm);comp.set_collision_profile_name('BlockAll');report['asset_paths'].append(sm.get_path_name().split('.')[0]);return a
if ACTION=='assemble':
 sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base
 try:
  road=make_native();mesh=base.Mesh(31)
  top=[[[x,y,z-.005]for x,y,z in q['native_vertices_xyz']]for q in rows];bottom=[[[p[0],p[1],min(q['ground_z'][j]-.10,p[2]-.08)]for j,p in enumerate(top[i])]for i,q in enumerate(rows)]
  grid(mesh,top,bottom,'Stone','Stone');mesh_asset('RoadBed',mesh)
  for key,coords,bands,offsets,topmat in [('Pavers','paver_vertices_xyz',[(0,4),(4,8)],plan['paver_offsets_m'],'Paver'),('Curbs','curb_vertices_xyz',[(0,2),(2,4)],plan['curb_offsets_m'],'Curb')]:
   mm=base.Mesh(32);alltop=[q[coords]for q in rows]
   for L,H in bands:
    tt=[v[L:H]for v in alltop]
    bb=[[[p[0],p[1],min(p[2]-.08,interp(offsets[L+j],rows[i]['native_top_z_m'])-.015)if key=='Pavers'else p[2]-.14]for j,p in enumerate(tt[i])]for i in range(len(rows))]
    grid(mm,tt,bb,topmat,'Stone'if key=='Pavers'else'Curb')
   mesh_asset(key,mm)
  # Visible temporary timber barrier on row -3, across the full width; separate, reversible asset, no permanent turning claim.
  e=pre['temporary_endpoint'];q=rows[e['barrier_row']];x,y=e['center_xy'];nx,ny=e['cross_axis'];yaw=math.degrees(math.atan2(ny,nx));bar=base.Mesh(35);z=e['crossbar_center_z']
  bar.box('Wood',(100*x,100*y,100*z),(756.,12.,16.),yaw)
  for o in(-3.45,0.,3.45):
   ground=interp(o,q['native_top_z_m'])+(.1125 if abs(o)>2.4 else 0.);height=z+.12-ground
   bar.box('Wood',(100*(x+nx*o),100*(y+ny*o),100*(ground+height/2)),(16.,18.,100*height),yaw)
  mesh_asset('TemporaryBarrier',bar)
 except Exception:
  for a in reversed(created):sub.destroy_actor(a)
  raise
else:
 new={key:by['C1HauliersStage1_'+key]for key in('NativeSource','RoadBed','Pavers','Curbs','TemporaryBarrier')};road=new['NativeSource'];report['asset_paths']=saved['proof']['asset_paths']
def hit(rr):
 h=rr[1]if isinstance(rr,tuple)else rr;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return {'actor':h[9].get_actor_label(),'xyz':local(h[5])}if h and h[9]else None
def trace(x,y,z,ignore,cx=False):
 return hit(u.SystemLibrary.line_trace_single(w,at(x,y,z+.25),at(x,y,z-.25),u.TraceTypeQuery.ECC_VISIBILITY,cx,ignore,u.DrawDebugTrace.NONE,True))
def cap(A,B):
 return hit(u.SystemLibrary.capsule_trace_single(w,at(*A),at(*B),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True))
def verify_native():
 a=new['NativeSource'];p=G(a,'profile');sp=G(a,'path_spline');assert G(a,'last_build_valid') and G(a,'terrain_fit')==u.HOERoadTerrainFit.EXPLICIT_AUTHORED_CROSS_SECTIONS and G(a,'last_valid_sample_count')==len(rows) and G(a,'last_valid_max_grade_pct')<=12.0001
 assert G(p,'carriageway_width_cm')==480 and G(p,'left_shoulder_cm')==G(p,'right_shoulder_cm')==138 and G(p,'min_bend_radius_cm')==1400 and G(p,'max_grade_pct')==12 and G(p,'sample_step_cm')==100
 assert abs(G(a,'uv_origin_cm')-(G(old,'uv_origin_cm')+oldsp.get_spline_length()))<.001
 assert sp.get_number_of_spline_points()==len(rows);rr=G(a,'authored_cross_sections');assert len(rr)==len(rows)
 for i,q in enumerate(rows):
  x,y=q['xy'];z=q['native_center_z'];assert math.dist(local(sp.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD)),(x,y,z))<.001
  assert max(abs(v-100*h)for v,h in zip(G(rr[i],'top_z_cm'),q['native_top_z_m']))<.002
 for authored in(True,False):
  s=a.survey_road(authored);assert G(s,'valid'),G(s,'status');st=G(s,'stations');assert len(st)==len(rows) and G(s,'missing_samples')==0 and G(s,'max_cut_cm')<.5 and G(s,'max_fill_cm')<=85.01
  for i,q in enumerate(rows):
   for name,j in(('crown_position',5),('left_outer_position',0),('right_outer_position',10)):
    assert math.dist(local(G(st[i],name)),q['native_vertices_xyz'][j])<.025,(authored,i,name)
  report['native_geometry'][str(authored)]={'stations':len(st),'max_cut_cm':G(s,'max_cut_cm'),'max_fill_cm':G(s,'max_fill_cm'),'landscape_hits':G(s,'landscape_hits')}
 report['native_geometry']['worst_grade_pct']=G(a,'last_valid_max_grade_pct');report['native_geometry']['generation_status']=G(a,'generation_status')
def finish_physical_checks():
 try:
  now=list(sub.get_all_level_actors());assert old_state()==old_before
  if ACTION=='assemble':assert {a.get_name():a.get_actor_label()for a in now if a not in created}==orig_names
  else:assert {a.get_name():a.get_actor_label()for a in now}==orig_names
  verify_native()
  for k,a in new.items():
   sc=a.get_actor_scale3d();assert math.dist(local(a.get_actor_location()),(0.,0.,0.))<.01 and math.dist((sc.x,sc.y,sc.z),(1.,1.,1.))<1e-7
   if k!='NativeSource':
    co=a.get_component_by_class(u.StaticMeshComponent);m=G(co,'static_mesh');assert co.get_collision_profile_name()=='BlockAll' and m.get_path_name().split('.')[0]in report['asset_paths'] and G(G(m,'body_setup'),'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(m),'enabled')
  # Each exact native triangle centroid and overlay centroid independently hit own actor; visible carriage and paver/curb checks.
  for i,v in enumerate(pre['cells']):
   kind=v['kind'];x,y,z=v['xyz'];a=new[{'Native':'NativeSource','Paver':'Pavers','Curb':'Curbs'}[kind]]
   only=[q for q in now if q!=a];hs=trace(x,y,z,only);hc=trace(x,y,z,only,True);assert all(h and h[9]==a and abs(local(h[5])[2]-z)<.035 for h in(hs,hc)),(i,kind,info(hs),info(hc))
   report['physical_surfaces'].append({'cell':i,'kind':kind,'simple':info(hs),'complex':info(hc),'expected_xyz':[x,y,z]})
   if v['row']<len(rows)-5 and (kind=='Curb' or kind=='Native' and 2<=v['column']<8 or kind=='Paver' and v['column']not in(2,4)):
    h=trace(x,y,z,[]);assert h and h[9]==a and abs(local(h[5])[2]-z)<.035,(i,kind,info(h))
  # Exact current stub seam: near inside/outside terminal, no old source double hit into extension.
  for olda,key,offsets in ((old,'NativeSource',(-2.2,-1.2,0.,1.2,2.2)),(oldfit,'Pavers',(-3.5,-2.8,2.8,3.5)),(oldcurb,'Curbs',(-2.49,2.49))):
   a=new[key]
   for o in offsets:
    x=-43+o;z=interp(o,rows[0]['native_top_z_m'])+(.1125 if key=='Pavers'else .1475 if key=='Curbs'else 0.)
    A=[q for q in now if q!=olda];B=[q for q in now if q!=a]
    h0=trace(x,-7.575,z,A,True);h1=trace(x,-7.625,z,B,True);assert h0 and h1 and h0[9]==olda and h1[9]==a and abs(local(h0[5])[2]-local(h1[5])[2])<.035,(key,o,info(h0),info(h1))
    assert not trace(x,-7.625,z,A,True) and not trace(x,-7.575,z,B,True),(key,o,'overlap across terminal plane')
    report['terminal_seams'].append({'key':key,'offset':o,'old':info(h0),'new':info(h1)})
  # Positive walking through carriage center until temporary barrier; intentional negative crossing.
  end=pre['temporary_endpoint']['barrier_row']
  for i in range(0,end-1):
   a,b=rows[i:i+2];A=(*a['xy'],a['native_center_z']+1.12);B=(*b['xy'],b['native_center_z']+1.12);h=cap(A,B);assert not h,(i,info(h));report['walking_capsules'].append({'segment':i,'clear':True})
  a,b=rows[end-1],rows[end+1];h=cap((*a['xy'],a['native_center_z']+1.12),(*b['xy'],b['native_center_z']+1.12));assert h and h[9]==new['TemporaryBarrier'],info(h);report['temporary_barrier_blocks']=True
  assert old_state()==old_before
  report['status']='NATIVE_HAULIERS_V5_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'NATIVE_HAULIERS_V5_SAVED_READBACK_PASS';out=D/('hauliers_native_v5_assembled_unsaved.json'if ACTION=='assemble'else'hauliers_native_v5_saved_readback.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf-8');u.log(report['status'])
 except Exception:
  report['status']='PHYSICAL_FAILED_NO_SAVE';report['error']=traceback.format_exc();(D/('hauliers_native_v5_'+ACTION+'_error.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
  if ACTION=='assemble':
   for a in reversed(created):sub.destroy_actor(a)
  raise
u.log('HAULIERS NATIVE V5 '+ACTION+' AWAIT DELAYED PHYSICAL CHECK; NO SAVE')