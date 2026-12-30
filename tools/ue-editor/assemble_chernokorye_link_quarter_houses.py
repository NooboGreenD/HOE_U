"""Intermediate terrace coarse city shells, exact actual terrain preflight and candidate-only localized basement supports. Root owns deferred verification and save. No playable entrances/interiors certified."""
import unreal as u,json,math,os,sys,hashlib,time,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';ART=R/'tools/art/w04/house_catalog_candidate';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();P=Path(os.environ['HOE_C1_TERRACE_PLAN_PATH']);assert P.parent==D and sha(P)==os.environ['HOE_C1_TERRACE_PLAN_SHA'].upper();fit=json.load(open(P));assert fit['status']=='LINK_QUARTER_HOUSES_FRESH_ACTUAL_PREFIT_NO_PLACEMENT' and fit['whole_unit_scale'] and fit['roof_positive_overlap_count']==0 and all(sha(ART/f/'manifest.json')==v['manifest']and sha(ART/f/'UE_import_validation.json')==v['import']for f,v in fit['source_catalog_hashes'].items())
survey_path=Path(os.environ['HOE_C1_TERRACE_SURVEY_PATH']);assert survey_path.parent==D and sha(survey_path)==fit['actual_survey_sha256'];assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ['HOE_C1_TERRACE_ACTION'];assert ACTION in('preflight','assemble','readback')
BATCH=os.environ['HOE_C1_TERRACE_BATCH'];assert BATCH.isalnum()
chosen=set(os.environ['HOE_C1_TERRACE_GROUPS'].split('|'));groups=[g for g in fit['groups']if g['name']in chosen and g['lots']];assert chosen=={g['name']for g in groups} and (BATCH=='LINKQUARTERHOUSES' and chosen.issubset({'LinkQuarterWest','LinkQuarterEast'}) and sum(len(g['lots'])for g in groups)>0)
selected=[]
for g in groups:
 for q0 in g['lots']:
  q=dict(q0);q.update(xy=q['center_upper_local'],yaw_local_deg=q['yaw_upper_local_deg'],root_z=q['root_screen_z'],source_manifest_parts=q['source_parts'],slabs=[{'bounds':q['slab']['local_bounds']}]);q['wall_cells']=[{'polygon':v['local_polygon']}for v in q['wall_cells']];selected.append(q)
assert selected and len({q['id']for q in selected})==len(selected)
MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start_sha=sha(MP);basepath=Path(os.environ['HOE_C1_TERRACE_BASELINE_PATH']);assert basepath.parent==D and sha(basepath)==os.environ['HOE_C1_TERRACE_BASELINE_SHA'].upper();baseline=json.load(open(basepath));assert len(baseline)==int(os.environ['HOE_C1_TERRACE_EXPECTED_ACTORS']) and start_sha==os.environ['HOE_C1_TERRACE_EXPECTED_MAP_SHA'].upper()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()==MAP+'.Chernokorye_RebuildCandidate'and not level.is_in_play_in_editor();orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in orig};land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;created=[];V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);frame=fit['frame_cm_yaw'];assert math.dist(frame[:3],[-2314473.0435799686,-905127.9978263649,11962.567521171895])<.001 and abs(frame[3]-102.35445404052739)<1e-6;O=V(*frame[:3]);YAW=frame[3];t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
ROAD_REPORT=Path(os.environ['HOE_C1_LINK_QUARTER_HOUSE_ROAD_READBACK_PATH']);assert ROAD_REPORT.parent==D and sha(ROAD_REPORT)==fit['road_readback_sha256']==os.environ['HOE_C1_LINK_QUARTER_HOUSE_ROAD_READBACK_SHA'].upper();roadproof=json.load(open(ROAD_REPORT));assert roadproof['status']=='LINK_QUARTER_ROADS_SAVED_READBACK_PASS' and roadproof['plan_sha256']==fit['road_plan_sha256'];ROAD_LABELS=dict(LinkQuarterWestArcA='C1LinkQuarter_WestArcA',LinkQuarterWestArcB='C1LinkQuarter_WestArcB',LinkQuarterWestCourtLink='C1LinkQuarter_WestCourtLink',LinkQuarterEastRow='C1LinkQuarter_EastRow');assert set(ROAD_LABELS.values()).issubset(by) and set(ROAD_LABELS.values())==set(roadproof['new_actor_labels']);road_rows={q['name']:q for q in roadproof['routes']};assert set(road_rows)==set(ROAD_LABELS)
assert dirty()==([],[]);PREFIX='C1LinkQuarterHouse_';DEST='/Game/HOE/World/West/Chernokorye/RebuildPilot/LinkQuarterHouses';imports_by={f:json.load(open(ART/f/'UE_import_validation.json',encoding='utf-8-sig'))for f in fit['source_catalog_hashes']};assert all(z['status'].startswith('IMPORT PASS')and z['source_to_ue_axis']=={'x':1,'y':-1,'z':1,'meters_to_cm':100}for z in imports_by.values());assets={};report=dict(status='INCOMPLETE',action=ACTION,batch=BATCH,map_sha256=start_sha,baseline_sha256=sha(basepath),lot_ids=[q['id']for q in selected],actual_roots={},support_cells={},mesh_triangles={},part_proof=[],support_probe_count=0,placeholder_only=True,playable_entries_certified=False,no_auto_save=True);cache={}
def trace(x,y,ignore,high=180.,low=-180.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),xyz=local(h[5]))if h and h[9]else None
def liveground(x,y,occupied=True):
 k=(round(x,6),round(y,6));r=cache.get(k)
 if r is None:
  h=trace(x,y,[a for a in sub.get_all_level_actors()if a not in land]);assert h and h[9]in land,('actual terrain missing',x,y);z=local(h[5])[2];hc=trace(x,y,[a for a in sub.get_all_level_actors()if a not in land],complex=True);assert hc and hc[9]in land and abs(local(hc[5])[2]-z)<.035;top=trace(x,y,[])if ACTION!='readback'else None;tc=trace(x,y,[],complex=True)if ACTION!='readback'else None;r=(z,top,tc);cache[k]=r
 if occupied and ACTION!='readback':assert all(h and(h[9]in land or abs(local(h[5])[2]-r[0])<.025)for h in r[1:]),('old actor occupies actual support/roof reserve',x,y,info(r[1]))
 return r[0]
def pose(q,x,y):
 t=math.radians(q['yaw_local_deg']);c,s=math.cos(t),math.sin(t);return q['xy'][0]+x*c-y*s,q['xy'][1]+x*s+y*c

def assetpose(q,x,y):
 # FBX source +Y front became Unreal -Y. Rotate asset yaw +180 relative to planned source +Y frontage; rectangular footprint unchanged, exact part pivots preserved.
 t=math.radians(q['yaw_local_deg']+180);c,s=math.cos(t),math.sin(t);return q['xy'][0]+x*c-y*s,q['xy'][1]+x*s+y*c

def poly_area(P):return sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(P,P[1:]+P[:1]))/2

def clip(P,Q):
 Q=Q if poly_area(Q)>0 else Q[::-1];p=P[:]
 for a,b in zip(Q,Q[1:]+Q[:1]):
  if not p:return []
  out=[];cross=lambda v:(b[0]-a[0])*(v[1]-a[1])-(b[1]-a[1])*(v[0]-a[0])
  for x,y in zip(p,p[1:]+p[:1]):
   X,Y=cross(x),cross(y);ix,iy=X>=-1e-10,Y>=-1e-10
   if ix!=iy:
    t=X/(X-Y);out.append(tuple((1-t)*a+t*b for a,b in zip(x,y)))
   if iy:out.append(y)
  p=out
 return p

def rect(x,y,W,L,ang=0):t=math.radians(ang);c,s=math.cos(t),math.sin(t);return [(x+a*c-b*s,y+a*s+b*c)for a,b in((-W/2,-L/2),(W/2,-L/2),(W/2,L/2),(-W/2,L/2))]
# Entire planned road envelope incl conditional Hauliers. No shell/support intrudes, independent current rail AABB. Existing assets read only.
roadpolys=[('Protected_'+str(j),p)for j,p in enumerate(fit['protected_road_polygons'])];allroofs=[];prepared=[];report['asset_part_count']=0
for q in selected:
 id=q['id'];names_expected={PREFIX+id+'_'+v['name'].split('_')[-1]for v in q['source_manifest_parts']}|{PREFIX+id+'_Foundation'}
 if ACTION!='readback':assert not any(n in by for n in names_expected)and not u.EditorAssetLibrary.does_asset_exist(DEST+'/SM_W04_LinkQuarterHouse_'+id+'_Basement')
 cat=q['catalog'];imports=imports_by[q['import_folder']];pk=q['source_manifest_parts'][0]['name'].rsplit('_',1)[0];assert pk==q['asset_key'] and len(q['source_manifest_parts'])==7 and len(q['floor_levels_m'])>=2 and q['stairs_reserve_m'];rows=[]
 for p in q['source_manifest_parts']:
  n=p['name'];v=imports['parts'][n];assert p['record']==v;m=u.load_asset(v['asset']);assert m and m.get_num_triangles(0)==v['triangles'];bb=m.get_bounding_box();actual=[bb.min.x,bb.min.y,bb.min.z,bb.max.x,bb.max.y,bb.max.z];assert max(abs(a-b)for a,b in zip(actual,v['bounds_cm']))<.25;assert not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(m),'enabled');
  if 'collision_proxy'in v:assert G(m,'complex_collision_mesh').get_path_name()==v['collision_proxy']
  assets[n]=(m,v);rows.append(v);report['asset_part_count']+=1
 bb=[min(p['bounds_cm'][i]+p['relative_pivot_cm'][i]for p in rows)for i in(0,1)]+[max(p['bounds_cm'][i+3]+p['relative_pivot_cm'][i]for p in rows)for i in(0,1)];roof=[assetpose(q,a/100,b/100)for a,b in((bb[0],bb[1]),(bb[2],bb[1]),(bb[2],bb[3]),(bb[0],bb[3]))];assert not any(abs(poly_area(clip(roof,p)))>1e-7 for _,p in roadpolys),('whole asset roof intrudes reserved road/square',id);allroofs.append((id,roof))
 # Exact live support lattice, no interpolation trusting a frozen source at actual assembly. Compare actual ground to offline estimate only as diagnostic; all new root from actual max.
 samples=[];max_error=0.
 for a,b,z in q['actual_support_probe_points']:
  x,y=pose(q,a,b);g=liveground(x,y);samples.append(g);max_error=max(max_error,abs(g-z))
 root=max(samples)+.055;assert abs(root-q['root_z'])<=.35 and root-min(samples)<=3.0,('actual support root/relief violation',id,root,q['root_z'],root-min(samples));assert max_error<=.35,('actual survey interpolation differs',id,max_error)
 cells=[]
 for j,wall in enumerate(q['wall_cells']):
  poly=[pose(q,*p)for p in wall['polygon']];gs=[liveground(*p)for p in poly];cx=sum(p[0]for p in poly)/4;cy=sum(p[1]for p in poly)/4;gs.append(liveground(cx,cy));bottom=min(gs)-.14;top=root-.135;assert bottom<top and root-min(gs)<=3.0,('actual bearing height violation',id,j);cells.append(dict(kind='Wall',polygon=poly,bottom_z=bottom,top_z=top,ground_min=min(gs),ground_max=max(gs)))
 for slab in q['slabs']:
  x0,y0,x1,y1=slab['bounds'];poly=[pose(q,*p)for p in((x0,y0),(x1,y0),(x1,y1),(x0,y1))];cells.append(dict(kind='Slab',polygon=poly,bottom_z=root-.135,top_z=root-.015))
 # Roof corners + central high clearance latest actual top, conservative overhang through existing actors must be empty. Actual support mesh occupies house only.
 for a in roof:liveground(*a)
 # Dense 1m entire imported roof rectangle including overhang and exact front setback/side alley, not just corners.
 nu=max(1,math.ceil(math.dist(roof[0],roof[1])));nv=max(1,math.ceil(math.dist(roof[0],roof[3])))
 for iu in range(nu+1):
  for iv in range(nv+1):
   x,y=[(1-iu/nu)*((1-iv/nv)*roof[0][i]+iv/nv*roof[3][i])+iu/nu*((1-iv/nv)*roof[1][i]+iv/nv*roof[2][i])for i in(0,1)];liveground(x,y)
 W,L=q['footprint_m'];front=L/2
 for uu in (-W/2+.2,0.,W/2-.2):
  for vv in(front+.2,front+.7,front+1.2):liveground(*pose(q,uu,vv))
 # Verify the private yard reserve itself, and actual approach to existing spine (no new surface placed).
 if ACTION!='readback':
  Y=q['protected_whole_envelope'];nu=max(1,math.ceil(math.dist(Y[0],Y[1])));nv=max(1,math.ceil(math.dist(Y[0],Y[3])))
  for iu in range(nu+1):
   for iv in range(nv+1):
    x,y=[(1-iu/nu)*((1-iv/nv)*Y[0][i]+iv/nv*Y[3][i])+iu/nu*((1-iv/nv)*Y[1][i]+iv/nv*Y[2][i])for i in(0,1)];liveground(x,y)
  F=q['front_reserve']['source_door_center_approx'];E=q['front_reserve']['public_edge_approx']
  for t in(.05,.25,.5,.75,.9):
   x,y=[a+t*(b-a)for a,b in zip(F,E)];gz=liveground(x,y,False);tp,tc=cache[(round(x,6),round(y,6))][1:];assert all(h and (h[9]in land or h[9].get_actor_label()==ROAD_LABELS[q['front_reserve']['road_route_name']] or abs(local(h[5])[2]-gz)<.025)for h in(tp,tc)),('approach obstruction',id,x,y)
 # Existing independent road edge physical confirmation; repeat on saved readback, not a road/foundation edit.
 fr=q['front_reserve'];r0=road_rows[q['front_reserve']['road_route_name']]['actual_top_rows'];j,k,alpha=fr['road_row'],fr['road_side'],fr['road_alpha'];A0,B0=r0[j][k],r0[j+1][k];edge=[a+alpha*(b-a)for a,b in zip(A0,B0)];assert math.dist(edge[:2],fr['public_edge_approx'])<.05 and abs(edge[2]-fr['road_edge_datum_approx_z'])<.20,('road edge exact local mismatch',id,edge,fr)
 K=road_rows[q['front_reserve']['road_route_name']]['center_index'];Ci=r0[j][K];Cj=r0[j+1][K];mid=[a+alpha*(b-a)for a,b in zip(Ci,Cj)];dv=math.dist(mid[:2],edge[:2]);assert dv>.3;xx,yy=[edge[i]+(mid[i]-edge[i])*.24/dv for i in(0,1)];zz=edge[2]+(mid[2]-edge[2])*.24/dv;oldroad=by[ROAD_LABELS[q['front_reserve']['road_route_name']]];onlyroad=[a for a in sub.get_all_level_actors()if a!=oldroad]
 hs=trace(xx,yy,onlyroad,zz+.25,zz-.25);hc=trace(xx,yy,onlyroad,zz+.25,zz-.25,True);assert all(h and h[9]==oldroad and abs(local(h[5])[2]-zz)<.12 for h in(hs,hc)),('actual branch edge unsupported',id,edge,info(hs),info(hc))
 rise=root+.2-edge[2];run=math.dist(fr['source_door_center_approx'],edge[:2]);assert abs(rise)<=1.72 and abs(rise)/run<=.46 and run>=1.15,('actual doorway reserve cannot reach branch',id,rise,run)
 guard_hits=[]
 for guard in road_rows[q['front_reserve']['road_route_name']]['guard_intervals']:
  A0,B0=guard['A'],guard['B'];dx,dy=B0[0]-A0[0],B0[1]-A0[1];den=dx*dx+dy*dy
  if den<1e-10:continue
  uu=max(0.,min(1.,((edge[0]-A0[0])*dx+(edge[1]-A0[1])*dy)/den));gd=math.dist(edge[:2],[A0[0]+uu*dx,A0[1]+uu*dy])
  if gd<=.75:guard_hits.append(dict(edge=guard['edge'],distance_m=gd,drop=guard['drop']))
 report.setdefault('branch_edge_proof',{})[id]={'guard_at_frontage':guard_hits,'guard_remains_intact':True,'road_label':ROAD_LABELS[q['front_reserve']['road_route_name']],'actual_edge_xyz':edge,'actual_rise_m':rise,'run_m':run,'simple_support':info(hs),'complex_support':info(hc),'entry_not_built':True,'access_state':'ENGINEERED_LANDING_AND_GUARD_OPENING_REQUIRED'if guard_hits else 'OPEN_EDGE_LANDING_OR_STAIR_NOT_BUILT'}
 report['actual_roots'][id]=dict(xy=q['xy'],z=root,max_support_m=root-min(samples),max_interpolation_error_cm=max_error*100,asset_yaw_world=YAW+q['yaw_local_deg']+180,doors_closed_placeholder=True,roof_xy=roof,stairs_front_reserve=q['stairs_reserve_m']);report['support_cells'][id]=cells;prepared.append((q,root,cells,names_expected))
for i,(id,a) in enumerate(allroofs):
 for j,b in allroofs[i+1:]:assert abs(poly_area(clip(a,b)))<1e-7,('actual whole roof overlap',id,j)
railnames=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in railnames);rb={}
for n in railnames:p,e=by[n].get_actor_bounds(False);assert e.x>0 and e.y>0;rb[n]=[p.x-e.x,p.y-e.y,p.x+e.x,p.y+e.y]
def bbox(P):v=[at(x+dx,y+dy)for x,y in P for dx in(-.5,.5)for dy in(-.5,.5)];return [min(p.x for p in v),min(p.y for p in v),max(p.x for p in v),max(p.y for p in v)]
def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
paths=[]
report['terrace_path_reserves']=[];report['deferred_main_route_pads']=False
report['terrace_paths']=paths;report['no_through_route_certified']=True
margin=min((gap(bbox(p),b),id,n)for id,p in allroofs+[(q['group'],q['polygon'])for q in report['terrace_path_reserves']] for n,b in rb.items());assert margin[0]>=15.;report['actual_rail_margin_m']=margin;report['support_probe_count']=len(cache);report['new_actor_labels']=sorted(set().union(*(z[3]for z in prepared))|{PREFIX+v['group']+'_PedestrianTerrace_TEMP'for v in paths});report['new_asset_packages']=[DEST+'/SM_W04_LinkQuarterHouse_'+q['id']+'_Basement'for q,_,_,_ in prepared]+[DEST+'/SM_W04_LinkQuarterHouse_'+v['group']+'_PedestrianTerrace_TEMP'for v in paths]
if ACTION!='readback':assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
if ACTION=='preflight':
 report['status']='INTERMEDIATE_TERRACE_PREFLIGHT_PASS_NO_PLACEMENT';out=D/('intermediate_terrace_'+BATCH+'_preflight_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(prepared),report['support_probe_count'],str(out));
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_TERRACE_OWNER_APPROVED')=='1'and os.environ.get('HOE_C1_TERRACE_DEFER_VERIFY')=='1';pf=Path(os.environ['HOE_C1_TERRACE_PREFLIGHT_PATH']);assert pf.parent==D and sha(pf)==os.environ['HOE_C1_TERRACE_PREFLIGHT_SHA'].upper();pr=json.load(open(pf));assert pr['status']=='INTERMEDIATE_TERRACE_PREFLIGHT_PASS_NO_PLACEMENT' and pr['lot_ids']==report['lot_ids'] and pr['map_sha256']==start_sha and pr['baseline_sha256']==sha(basepath)and pr['actual_roots']==json.loads(json.dumps(report['actual_roots'])) and pr['support_cells']==json.loads(json.dumps(report['support_cells'])) and pr['terrace_paths']==json.loads(json.dumps(report['terrace_paths'])) and pr['terrace_path_reserves']==json.loads(json.dumps(report['terrace_path_reserves'])) and pr['branch_edge_proof']==json.loads(json.dumps(report['branch_edge_proof']));sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base;base.MESH_DIR=DEST;mat=u.load_asset('/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/M_W04_Pilot_FoundationStone');assert mat
 def spawn(label,asset,loc,yaw,rec):
  a=sub.spawn_actor_from_class(u.StaticMeshActor,loc,u.Rotator(yaw=yaw));assert a;created.append(a);a.set_actor_label(label);a.set_folder_path('C1 Rebuild/15 Link Quarter Houses');S(a,'tags',[u.Name('C1_IntermediateTerrace_Placeholder_NotPlayable')]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(asset);comp.set_mobility(u.ComponentMobility.MOVABLE if rec.get('mobility')=='MOVABLE'else u.ComponentMobility.STATIC);comp.set_collision_profile_name(rec.get('component_profile','BlockAll'));a.set_actor_scale3d(V(1,1,1));return a
 try:
  for q,root,cells,labels in prepared:
   id=q['id'];mesh=base.Mesh(29);name='SM_W04_LinkQuarterHouse_'+id+'_Basement';base.NO_NANITE=tuple(base.NO_NANITE)+(name,)
   for b in cells:
    P=b['polygon'];v=[tuple(100*k for k in(*p,z))for z in(b['top_z'],b['bottom_z'])for p in P];cen=tuple(sum(p[i]for p in v)/8 for i in(0,1,2));
    for tri in((0,1,2),(0,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):mesh.face('Stone',[v[i]for i in tri],cen)
   dyn,slots=base.to_dynamic(mesh);count=sum(len(p[3])for p in mesh.parts.values());sm=base.write_static_mesh(name,dyn,{'Stone':mat},slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);assert not G(ed.get_nanite_settings(sm),'enabled');ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);report['mesh_triangles'][id]=count;spawn(PREFIX+id+'_Foundation',sm,O,YAW,{})
   for p in q['source_manifest_parts']:
    n=p['name'];asset,rec=assets[n];px,py,pz=rec['relative_pivot_cm'];x,y=assetpose(q,px/100,py/100);spawn(PREFIX+id+'_'+n.split('_')[-1],asset,at(x,y,root+pz/100),YAW+q['yaw_local_deg']+180,rec)
  paver=u.load_asset('/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/M_W04_Pilot_SidewalkPaver');assert paver
  for path in paths:
   id=path['group']+'_PedestrianTerrace_TEMP';mesh=base.Mesh(29);name='SM_W04_LinkQuarterHouse_'+id;assert not u.EditorAssetLibrary.does_asset_exist(DEST+'/'+name);base.NO_NANITE=tuple(base.NO_NANITE)+(name,)
   for b in path['cells']:
    q=b['top'];v=[tuple(100*k for k in p)for p in q]+[tuple(100*k for k in(*p[:2],b['bottom']))for p in q];cen=tuple(sum(p[i]for p in v)/8 for i in(0,1,2))
    for tri in((0,1,2),(0,2,3)):mesh.face('Paver',[v[i]for i in tri],cen)
    for tri in((4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):mesh.face('Stone',[v[i]for i in tri],cen)
   dyn,slots=base.to_dynamic(mesh);sm=base.write_static_mesh(name,dyn,{'Stone':mat,'Paver':paver},slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);assert not G(ed.get_nanite_settings(sm),'enabled');ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);report['mesh_triangles'][id]=sm.get_num_triangles(0);spawn(PREFIX+id,sm,O,YAW,{})
  assert len(created)==len(report['new_actor_labels']);print('INTEGRATED MASS ASSEMBLED UNSAVED, AWAIT ROOT DEFERRED PHYSICAL',len(created),len(prepared))
 except Exception:
  for a in reversed(created):sub.destroy_actor(a)
  raise

def finish_physical_checks():
 try:
  allactors=list(sub.get_all_level_actors());current={a.get_actor_label():a for a in allactors};records=[];side_records=[];expected=report['mesh_triangles'] if ACTION=='assemble' else json.load(open(Path(os.environ['HOE_C1_TERRACE_ASSEMBLED_REPORT'])))['mesh_triangles']
  for q,root,cells,labels in prepared:
   id=q['id'];f=current[PREFIX+id+'_Foundation'];sm=f.get_component_by_class(u.StaticMeshComponent).static_mesh;assert sm.get_num_triangles(0)==expected[id] and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(sm),'enabled');only=[a for a in allactors if a!=f]
   # Actual slab top collision traverses a grid INSIDE the roofed footprint, actor-only (covered by source floors). Side walls are checked actual lower contact by preflight and lateral collision where exposed.
   for b in cells:
    P=b['polygon'];cx=sum(v[0]for v in P)/4;cy=sum(v[1]for v in P)/4
    if b['kind']=='Slab':
     for u0 in(.1,.3,.5,.7,.9):
      for v0 in(.1,.3,.5,.7,.9):
       x,y=[(1-u0)*((1-v0)*P[0][i]+v0*P[3][i])+u0*((1-v0)*P[1][i]+v0*P[2][i])for i in(0,1)];z=b['top_z'];hs=trace(x,y,only,z+.1,z-.1);hc=trace(x,y,only,z+.1,z-.1,True);rec=dict(id=id,xy=[x,y],z=z,simple=info(hs),complex=info(hc));records.append(rec);assert all(h and h[9]==f and abs(local(h[5])[2]-z)<.025 for h in(hs,hc)),rec
    else:
     # Exposed wall upper face, safely below slab; isolate foundation and check actual collision even on tall local masonry.
     z=b['top_z'];h=trace(cx,cy,only,z+.005,z-.12,True);rec=dict(id=id,xy=[cx,cy],z=z,hit=info(h));side_records.append(rec);assert h and h[9]==f and abs(local(h[5])[2]-z)<.025,rec
   for p in q['source_manifest_parts']:
    n=p['name'];asset,v=assets[n];a=current[PREFIX+id+'_'+n.split('_')[-1]];comp=a.get_component_by_class(u.StaticMeshComponent);px,py,pz=v['relative_pivot_cm'];x,y=assetpose(q,px/100,py/100);expected_pos=(x,y,root+pz/100);scale=a.get_actor_scale3d();assert comp.static_mesh==asset and math.dist(local(a.get_actor_location()),expected_pos)<.01 and math.dist((scale.x,scale.y,scale.z),(1,1,1))<1e-7;report['part_proof'].append(dict(label=a.get_actor_label(),asset=asset.get_path_name(),xyz=expected_pos,unit_scale=True,doors_closed_placeholder=n.endswith(('DoorFront','DoorRear'))))
  path_records=[]
  for path in paths:
   id=path['group']+'_PedestrianTerrace_TEMP';f=current[PREFIX+id];sm=f.get_component_by_class(u.StaticMeshComponent).static_mesh;assert sm.get_num_triangles(0)==expected[id];only=[a for a in allactors if a!=f]
   for b in path['cells']:
    for x,y,z in b['checks']:
     hs=trace(x,y,only,z+.12,z-.12);hc=trace(x,y,only,z+.12,z-.12,True);visible=trace(x,y,[],z+.12,z-.12)
     assert all(h and h[9]==f and abs(local(h[5])[2]-z)<.025 for h in(hs,hc,visible)),(id,x,y,z)
     path_records.append({'id':id,'xyz':[x,y,z],'simple':info(hs),'complex':info(hc),'visible':info(visible)})
  report['physical_terrace_probes']=path_records
  report.update(status='INTERMEDIATE_TERRACE_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'INTERMEDIATE_TERRACE_SAVED_READBACK_PASS',physical_slab_probes=records,physical_wall_probes=side_records,all_parts_unit_scale=True,playable_entries_certified=False);out=D/('intermediate_terrace_'+BATCH+('_assembled_unsaved.json'if ACTION=='assemble'else'_saved_readback.json'));assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(prepared),len(records),len(side_records))
 except Exception:
  (D/('intermediate_terrace_'+BATCH+'_physical_error.json')).write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8')
  if ACTION=='assemble':
   for a in reversed(created):sub.destroy_actor(a)
  raise
if ACTION=='readback':finish_physical_checks();assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names


