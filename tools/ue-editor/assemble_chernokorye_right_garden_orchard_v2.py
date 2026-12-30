"""Three tiny right garden pockets with actual support, 12 contour soil beds and 12 reused hazel coppice shrubs. Exact current candidate transaction, no auto save."""
import unreal as u,json,math,os,sys,hashlib,time,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();P=DOC/'chernokorye-right-garden-orchard-cells-v1.json';P0=DOC/'chernokorye-right-garden-primary-contour-v1.json';RR=D/'right_garden_contour_v1_saved_readback.json';VR=D/'right_garden_contour_v1_verified_reload.json';assert sha(P)=='8520CD2A4E5752CB581A0D87B090F8829665F49EECA7FD051FA2AC3E5EE44C95'and sha(P0)=='2C25307E01F0D6397B6C13B837ED968791F3ADA1107DBB434DA55DB7E105B9B8';plan=json.load(open(P));primary=json.load(open(P0));rr=json.load(open(RR));vr=json.load(open(VR));assert rr['status']=='RIGHT_GARDEN_CONTOUR_SAVED_READBACK_PASS'and vr['status']=='RIGHT_GARDEN_CONTOUR_INDEPENDENT_RELOAD_PASS'and vr['source_readback_sha256']==sha(RR)and len(rr['physical_dual_seam_probes'])==20 and all(q['clear']for q in rr['walking_capsules']);assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ['HOE_C1_ORCHARD_ACTION'];assert ACTION in ('preflight','assemble','readback');MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start_sha=sha(MP);assert start_sha==os.environ['HOE_C1_ORCHARD_BASELINE_MAP_SHA256'].upper();basepath=Path(os.environ['HOE_C1_ORCHARD_BASELINE_PATH']);assert basepath.parent==D and sha(basepath)==os.environ['HOE_C1_ORCHARD_BASELINE_SHA256'].upper();baseline=json.load(open(basepath));before315=json.load(open(D/'next_east_two_v3_saved_snapshot.json'));assert sha(D/'next_east_two_v3_saved_snapshot.json')=='870B4E058C6502387433CF2F3422333BF6B9425A2F2389A17953D80723CA9515'and all(baseline.get(k)==v for k,v in before315.items());assert {v[0]for k,v in baseline.items()if k not in before315}==set(filter(None,os.environ.get('HOE_C1_ORCHARD_BASELINE_EXTRA_LABELS','').split('|')))
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()==MAP+'.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor();orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in orig};land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;created=[];V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);x0,y0,z0,YAW=primary['frame_cm_yaw'];O=V(x0,y0,z0);t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
F=by['C1RightGarden_ConnectedPedestrianContour'];assert F.get_component_by_class(u.StaticMeshComponent).static_mesh.get_name()=='SM_W04_RightGardenContourV1_GreyStone';DEST='/Game/HOE/World/West/Chernokorye/RebuildPilot/RightGardenOrchards';PREFIX='C1RightGarden_';labels=[];packages=[]
for q in plan['plots']:
 labels+=[PREFIX+q['name']+'_PathsBeds']+[PREFIX+q['name']+'_'+v['id'] for v in q['trees']];packages.append(DEST+'/SM_W04_RightGarden_'+q['name']+'_PathsBeds')
assert len(labels)==15 and len(packages)==3 and all((n in by)==(ACTION=='readback')for n in labels)and all(u.EditorAssetLibrary.does_asset_exist(p)==(ACTION=='readback')for p in packages)
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[]);report=dict(status='INCOMPLETE',action=ACTION,map_sha256=start_sha,baseline_sha256=sha(basepath),plan_sha256=sha(P),right_route_readback_sha256=sha(RR),new_actor_labels=labels,new_asset_packages=packages,plots=[],no_auto_save=True,no_flattening=True,traffic_ready=False,mesh_triangles={});cache={};ignore_land=[a for a in orig if a not in land];onlyF=[a for a in orig if a!=F]
def trace(x,y,ignore,high=200.,low=-200.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;return h.to_tuple()if h and h.to_tuple()[0]else None
def info(h):return dict(actor=h[9].get_actor_label(),xyz=local(h[5]))if h and h[9]else None
def ground(x,y,occupied=True):
 k=(round(x,6),round(y,6));r=cache.get(k)
 if r is None:
  h=trace(x,y,ignore_land);assert h and h[9]in land,('Landscape missing',x,y);z=local(h[5])[2];top=trace(x,y,[])if ACTION!='readback'else None;r=(z,top);cache[k]=r
 if occupied and ACTION!='readback':assert r[1]and(r[1][9]in land or abs(local(r[1][5])[2]-r[0])<.025),('old actor occupies orchard',x,y,info(r[1]))
 return r[0]
def xyz(P,u,v):
 a,b,c,d=P;weights=(1-u,u-v,v,0)if u>=v else(1-v,0,u,v-u);return tuple(sum(w*p[k]for w,p in zip(weights,P))for k in range(len(P[0])))
UV=((0,0),(1,0),(1,1),(0,1),(.2,.2),(.8,.2),(.5,.5),(.2,.8),(.8,.8))
def source_seam(q):
 xy=q['source_seam_xy'];dx,dy=q['source_toward_garden'];ux,uy=(xy[2][0]-xy[0][0])/1.4,(xy[2][1]-xy[0][1])/1.4;center=xy[1];rec=[]
 for off in(-.70,-.35,0.,.35,.70):
  x,y=center[0]+off*ux,center[1]+off*uy;hh=[]
  for ds in(-.20,-.025,.025):
   X,Y=x+dx*ds,y+dy*ds;h=trace(X,Y,onlyF);hc=trace(X,Y,onlyF,complex=True);hh.append(dict(ds=ds,simple=info(h),complex=info(hc)))
  assert all(v['simple']and v['complex']and v['simple']['actor']==F.get_actor_label()and v['complex']['actor']==F.get_actor_label()and abs(v['simple']['xyz'][2]-v['complex']['xyz'][2])<.02 for v in hh[:2]) and hh[-1]['simple']is None and hh[-1]['complex']is None,('right path side seam obstructed/guarded',q['name'],off,hh)
  zA,zB=hh[0]['complex']['xyz'][2],hh[1]['complex']['xyz'][2];z=zB+(zB-zA)*.025/.175;rec.append(dict(off=off,z=z,hits=hh))
 zs=[rec[k]['z']for k in(0,2,4)];assert abs(rec[1]['z']-(zs[0]+zs[1])/2)<.01 and abs(rec[3]['z']-(zs[1]+zs[2])/2)<.01;idx=next(i for i,v in enumerate(primary['rows'])if abs(v['station_m']-q['source_right_path_station_m'])<1e-8);edge=-1 if q['plot']['side']>0 else 0;rt=rr['actual_top_rows'];s0=primary['rows'][idx]['station_m'];z0=rt[idx][edge][2];expected=[z0+(rt[idx-1][edge][2]-z0)*.7/(s0-primary['rows'][idx-1]['station_m']),z0,z0+(rt[idx+1][edge][2]-z0)*.7/(primary['rows'][idx+1]['station_m']-s0)];assert max(abs(a-b)for a,b in zip(zs,expected))<.025,('actual source side guard or altered surface',q['name'],zs,expected);return dict(actual_z=zs,expected_source_z=expected,records=rec)
def build_access(q,seam):
 rows=q['access_rows'];ss=[v['v']-rows[0]['v']for v in rows];xy=[v['row_xy']for v in rows];zs=seam['actual_z'];cross=[[(z-zs[1])*max(0,1-s/4.)for z in zs]for s in ss];base=[max(ground(*v,occupied=(i!=0))-cross[i][k]for k,v in enumerate(row))+.025 for i,row in enumerate(xy)];base[0]=zs[1];samples=[]
 for i in range(len(rows)-1):
  for k in(0,1):
   poly=[xy[i][k],xy[i+1][k],xy[i+1][k+1],xy[i][k+1]];samples.append((i,k,[(U,VV,xyz(poly,U,VV),ground(*xyz(poly,U,VV),occupied=not(i==0 and U==0)))for U,VV in UV]))
 for iteration in range(10):
  center=[max(z-.18*abs(v-t)for z,t in zip(base,ss))for v in ss];assert center[0]<=zs[1]+.00001,('actual garden access needs stairs; no cut',q['name'],center[0],zs[1]);center[0]=zs[1];tops=[[[x,y,z+cross[i][k]]for k,(x,y)in enumerate(v)]for i,(v,z)in enumerate(zip(xy,center))];cells=[];bad=[];fill=[]
  for i,k,recs in samples:
   poly=[tops[i][k],tops[i+1][k],tops[i+1][k+1],tops[i][k+1]];cells.append(dict(kind='path',vertices=poly,bottom=min([r[3]for r in recs]+[v[2]for v in poly])-.10))
   for U,VV,(x,y),g in recs:
    z=xyz(poly,U,VV)[2];d=z-g;fill.append(dict(xy=[x,y],z=z,ground=g,fill=d))
    if d<-.012:
     if i==0:assert U>1e-6;bad.append((1,(-d+.018)/U))
     else:bad.extend((j,-d+.018)for j in(i,i+1))
  if not bad:break
  for i,d in bad:base[i]=max(base[i],center[i]+d)
 else:raise AssertionError(('actual garden support did not converge',q['name']))
 grade=max(abs(center[i+1]-center[i])/(ss[i+1]-ss[i])*100 for i in range(len(ss)-1));assert grade<=18.0001 and max(v['fill']for v in fill)<=.70;drops=[]
 for row in tops:
  for k in(0,2):
   p=row[k];mid=row[1];nx,ny=(p[0]-mid[0])/.7,(p[1]-mid[1])/.7;drop=p[2]-ground(p[0]+.08*nx,p[1]+.08*ny,False);drops.append(drop);assert drop<=.45,('garden side needs guard, defer pocket',q['name'],p,drop)
 dx,dy=q['source_toward_garden'];p=tops[-1][1];drop=p[2]-ground(p[0]+dx*.08,p[1]+dy*.08,False);assert drop<=.45;drops.append(drop);return dict(tops=tops,cells=cells,grade_pct=grade,max_fill_m=max(v['fill']for v in fill),max_exposed_drop_m=max(drops),fill=fill)
def build_soil(q):
 cells=[]
 for b in q['beds']:
  rows=b['rows'];xyz0=[[[x,y,ground(x,y)+.06]for x,y in a['xy']]for a in rows];polys=[];g=[]
  for a,c0 in zip(xyz0,xyz0[1:]):
   poly=[a[0],c0[0],c0[1],a[1]];rec=[]
   for U,VV in UV:
    x,y,z=xyz(poly,U,VV);rec.append((x,y,z,ground(x,y)))
   polys.append(poly);g.append(rec)
  # Whole tiny bed row raises uniformly enough to keep all measured interiors above native terrain, never a flattened terrace. Max localized soil top 18cm.
  raise_by=max(0.,max(v[3]-v[2]+.025 for rec in g for v in rec));assert raise_by<=.08,('garden bed terrain too irregular',q['name'],b['id'],raise_by)
  for poly,rec in zip(polys,g):
   top=[[x,y,z+raise_by]for x,y,z in poly];fills=[v[2]+raise_by-v[3]for v in rec];assert min(fills)>=.024999 and max(fills)<=.18;cells.append(dict(kind='soil',bed=b['id'],vertices=top,bottom=min(v[3]for v in rec)-.05,max_fill_m=max(fills)))
 return cells

# Existing deterministic W06 Hazel/Coppice meshes' exact original model vertex bounds/radius reconstructed read-only from pure build_w05_forest.py Model and w06_thicket.py coppice. Do not treat AABB corners as actual geometry. Actual live render vertices must agree with the source model, keep unchanged visual scale/height/radius gates.
SPEC={0:dict(h=253,bounds=[[-251.6304283,-247.7886225,-27.7000624],[233.4263863,221.8488243,262.6695891]],radius_cm=276.31606951,sha='E99AEE728591A176C8C42CE2C245A37DC6A89707F8E55A2069AFD463E000A5AD'),1:dict(h=179,bounds=[[-196.4280139,-197.5055298,-26.7999411],[182.8402296,174.1753935,176.9075598]],radius_cm=202.71147081,sha='F327ED7D968ED114B718AB0F562641712547FBFB585D0FECA520EB7EB9FAC2CF'),2:dict(h=311,bounds=[[-313.7941742,-302.7763960,-27.8301322],[304.1256245,252.1017953,353.4113592]],radius_cm=346.36831335,sha='8B621AC0FE9D7AFAAF9F0AE95C98D53254B8AA4AF69C0C714B4F8B20BBB6A025')};CAT={};diag=[]
def catalogue():
 for i,d0 in SPEC.items():
  path='/Game/HOE/World/West/Violet/SM_W06_Coppice'+str(i);file=R/'HOE/Content'/(path.removeprefix('/Game/')+'.uasset');asset=u.load_asset(path);assert asset;bb=asset.get_bounding_box();bounds=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];rec=dict(asset=path,bounds_cm=bounds,expected_source_bounds_cm=d0['bounds'],asset_sha256=sha(file),expected_asset_sha256=d0['sha'],aabb_corner_radius_m=max(math.hypot(x,y)for x in(bb.min.x,bb.max.x)for y in(bb.min.y,bb.max.y))/100,static_render_triangles=asset.get_num_triangles(0))
  diag.append(rec);assert rec['asset_sha256']==d0['sha'],rec
  dm=u.DynamicMesh();opts=u.GeometryScriptCopyMeshFromAssetOptions();S(opts,'request_tangents',False);req=u.GeometryScriptMeshReadLOD();S(req,'lod_type',u.GeometryScriptLODType.RENDER_DATA);S(req,'lod_index',0);u.GeometryScript_AssetUtils.copy_mesh_from_static_mesh_v2(asset,dm,opts,req,False);N=dm.get_triangle_count();rec['actual_render_triangles']=N;assert N==asset.get_num_triangles(0)==240,rec;verts=set()
  for tid in range(N):
   ok,A,B,C=dm.get_triangle_positions(tid);assert ok,(path,tid);verts.update(tuple(round(z,5)for z in(v.x,v.y,v.z))for v in(A,B,C))
  del dm;vv=sorted(verts);actualbounds=[[min(v[k]for v in vv)for k in range(3)],[max(v[k]for v in vv)for k in range(3)]];rad=max(math.hypot(v[0],v[1])for v in vv);height=actualbounds[1][2]/100;scale=min(1.,.90/(rad/100),3.2/height);rec.update(render_bounds_cm=actualbounds,source_bounds_max_error_cm=max(abs(a-b)for v,q in zip(actualbounds,d0['bounds'])for a,b in zip(v,q)),actual_vertex_radius_m=rad/100,source_radius_error_cm=abs(rad-d0['radius_cm']),suggested_scale=scale,scaled_height_m=height*scale,scaled_true_radius_m=rad*scale/100)
  assert rec['source_bounds_max_error_cm']<.05 and rec['source_radius_error_cm']<.05 and max(abs(a-b)for v,q in zip(bounds,actualbounds)for a,b in zip(v,q))<.10,rec;assert .25<=scale<=1. and .65<=height*scale<=3.2 and rad*scale/100<=.90+.000001,rec
  roots=[];hsource=d0['h']
  for j in range(5):
   x=hsource*.11*math.cos(j*2.4);y=hsource*.11*math.sin(j*2.4);group=[v for v in vv if v[2]<-15. and math.hypot(v[0]-x,v[1]-y)<=hsource*.026+2.];assert len(group)==4,('actual root bottom cluster',path,j,group);roots.append([list(v)for v in group])
  rec['actual_root_clusters_local_cm']=roots;rec['root_cluster_count']=len(roots);CAT[path]=rec
try:catalogue()
except Exception:
 out=D/('right_garden_orchard_v2_assetdiag_failed_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(dict(status='ORCHARD_LIVE_ASSET_CATALOG_FAILED_NO_PLACEMENT',assets=diag,error=traceback.format_exc()),indent=2),encoding='utf8');raise
assert len(CAT)==3 and dirty()==([],[]);report['asset_catalog']=diag

def plant(q,p):
 rec=CAT[p['existing_asset']];scale=rec['suggested_scale'];radius=rec['actual_vertex_radius_m'];height=rec['render_bounds_cm'][1][2]/100;assert .25<=scale<=1. and .65<=height*scale<=3.2 and radius*scale<=p['maximum_crown_radius_m'],(q['name'],p['id'],rec);x,y=p['xy'];yaw=YAW+p['yaw_deg'];theta=math.radians(p['yaw_deg']);ca,sa=math.cos(theta),math.sin(theta);roots=[];bottomxyz=[]
 # Ground each actual render bottom vertex from the five independently matched stems. Actual surface local Z taken into account for each root, not guessed uniform z or center-only contact.
 for cluster in rec['actual_root_clusters_local_cm']:
  for a,b,c0 in cluster:
   X=x+(a*ca-b*sa)*scale/100;Y=y+(a*sa+b*ca)*scale/100;Z=c0*scale/100;g=ground(X,Y);roots.append([X,Y,g]);bottomxyz.append([X,Y,Z,g])
 z=min(g-Z for X,Y,Z,g in bottomxyz)-.035;burial=[g-(z+Z)for X,Y,Z,g in bottomxyz];assert min(burial)>=.034999 and max(burial)<=.30,('actual five hazel stems support',q['name'],p['id'],burial)
 for rad in(0.,.50,p['maximum_crown_radius_m']):
  for j in range(1 if rad==0 else 16):ang=j*math.tau/16;ground(x+rad*math.cos(ang),y+rad*math.sin(ang))
 return dict(id=p['id'],label=PREFIX+q['name']+'_'+p['id'],xy=[x,y],asset=p['existing_asset'],bounds_cm=rec['bounds_cm'],scale=scale,yaw=yaw,z=z,actual_crown_radius_m=radius*scale,actual_height_m=height*scale,root_support=roots,actual_root_stem_count=5,actual_root_vertex_count=20,actual_root_bottom_vertices=bottomxyz,root_burial_range_m=[min(burial),max(burial)])
if ACTION=='readback':
 saved=json.load(open(Path(os.environ['HOE_C1_ORCHARD_ASSEMBLED_REPORT'])));assert saved['status']=='RIGHT_GARDEN_ORCHARD_PHYSICAL_PASS_UNSAVED'and saved['plan_sha256']==sha(P) and saved['asset_catalog']==json.loads(json.dumps(report['asset_catalog']));report['plots']=saved['plots'];report['physical_cells']=saved['physical_cells'];report['mesh_triangles']=saved['mesh_triangles'];report['actual_rail_margin_m']=saved['actual_rail_margin_m'];
 for q,pr in zip(plan['plots'],report['plots']):assert json.dumps(source_seam(q),sort_keys=True)==json.dumps(pr['seam'],sort_keys=True)
else:
 allcells=[]
 for q in plan['plots']:
  # exact fresh dense soil/top/crown, no old actor overlap except declared shared source edge. Access edge covered by independently isolated source seam.
  for x,y in q['survey_probe_points']:ground(x,y,False)
  seam=source_seam(q);access=build_access(q,seam);soil=build_soil(q);plants=[plant(q,p)for p in q['trees']];cells=access['cells']+soil;report['plots'].append(dict(name=q['name'],seam=seam,access=access,soil_cells=soil,plants=plants,cells=cells));allcells.extend(cells)
 report['actual_unique_ground_probes']=len(cache);report['physical_cells']=sum(len(p['cells'])for p in report['plots']);railnames=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in railnames);rb={}
 for n in railnames:p0,e=by[n].get_actor_bounds(False);assert e.x>0 and e.y>0;rb[n]=[p0.x-e.x,p0.y-e.y,p0.x+e.x,p0.y+e.y]
 def bbox(P):v=[at(x+dx,y+dy)for x,y,z in P for dx in(-.5,.5)for dy in(-.5,.5)];return [min(p.x for p in v),min(p.y for p in v),max(p.x for p in v),max(p.y for p in v)]
 def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
 margin=min((gap(bbox(p['vertices']),b),i,n)for i,p in enumerate(allcells)for n,b in rb.items());assert margin[0]>=15.;report['actual_rail_margin_m']=margin;assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
if ACTION=='preflight':
 report['status']='RIGHT_GARDEN_ORCHARD_PREFLIGHT_PASS_NO_PLACEMENT';out=D/('right_garden_orchard_v2_actual_preflight_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],report['actual_unique_ground_probes'],report['physical_cells'],str(out))
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_ORCHARD_OWNER_APPROVED')=='1'and os.environ.get('HOE_C1_ORCHARD_DEFER_VERIFY')=='1';pf=Path(os.environ['HOE_C1_ORCHARD_PREFLIGHT_PATH']);assert pf.parent==D and sha(pf)==os.environ['HOE_C1_ORCHARD_PREFLIGHT_SHA256'].upper();pr=json.load(open(pf));assert pr['status']=='RIGHT_GARDEN_ORCHARD_PREFLIGHT_PASS_NO_PLACEMENT'and pr['map_sha256']==start_sha and pr['baseline_sha256']==sha(basepath)and pr['plots']==json.loads(json.dumps(report['plots']))and pr['physical_cells']==report['physical_cells'] and pr['asset_catalog']==json.loads(json.dumps(report['asset_catalog']));sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base;base.MESH_DIR=DEST;M='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/';mats={'Paver':u.load_asset(M+'M_W04_Pilot_SidewalkPaver'),'Stone':u.load_asset(M+'M_W04_Pilot_FoundationStone'),'Soil':u.load_asset('/Game/HOE/Art/Environment/Ashwood/Materials/MI_Dress_Soil')};assert all(mats.values())
 try:
  for q in report['plots']:
   name='SM_W04_RightGarden_'+q['name']+'_PathsBeds';base.NO_NANITE=tuple(base.NO_NANITE)+(name,);mesh=base.Mesh(29)
   for cell in q['cells']:
    P=cell['vertices'];bottom=cell['bottom'];v=[tuple(100*q for q in p)for p in P]+[tuple(100*q for q in (p[0],p[1],bottom))for p in P];cen=tuple(sum(p[i]for p in v)/8 for i in range(3));assert min(p[2]for p in P)>bottom;mat='Soil'if cell['kind']=='soil'else'Paver'
    for tri in((0,1,2),(0,2,3)):mesh.face(mat,[v[i]for i in tri],cen)
    for ids in ((4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):mesh.face('Soil'if mat=='Soil'else'Stone',[v[i]for i in ids],cen)
   dyn,slots=base.to_dynamic(mesh);count=sum(len(p[3])for p in mesh.parts.values());sm=base.write_static_mesh(name,dyn,mats,slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);assert not G(ed.get_nanite_settings(sm),'enabled');ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);a=sub.spawn_actor_from_class(u.StaticMeshActor,O,u.Rotator(yaw=YAW));created.append(a);a.set_actor_label(PREFIX+q['name']+'_PathsBeds');a.set_folder_path('C1 Rebuild/11 Right Garden Orchards');S(a,'tags',[u.Name('C1_RightGarden_NaturalSoil_NoFlatten')]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(sm);comp.set_collision_profile_name('BlockAll');a.set_actor_scale3d(V(1,1,1));report['mesh_triangles'][q['name']]=count
   for p in q['plants']:
    a=sub.spawn_actor_from_class(u.StaticMeshActor,at(*p['xy'],p['z']),u.Rotator(yaw=p['yaw']));created.append(a);a.set_actor_label(p['label']);a.set_folder_path('C1 Rebuild/11 Right Garden Orchards');S(a,'tags',[u.Name('C1_RightGarden_ExistingHazel_NonBlocking')]);comp=a.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(u.load_asset(p['asset']));comp.set_collision_profile_name('NoCollision');v=p['scale'];a.set_actor_scale3d(V(v,v,v))
  print('RIGHT GARDEN ORCHARD CREATED UNSAVED AWAIT ROOT DEFERRED PHYSICAL',len(created),report['physical_cells'])
 except Exception:
  for a in reversed(created):sub.destroy_actor(a)
  raise

def finish_physical_checks():
 try:
  current={a.get_actor_label():a for a in sub.get_all_level_actors()};records=[];caps=[];plants=[];seamproof=[]
  def capsule(P,Q,label):
   r=u.SystemLibrary.capsule_trace_single(w,at(P[0],P[1],P[2]+1.12),at(Q[0],Q[1],Q[2]+1.12),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;caps.append(dict(label=label,clear=not bool(raw),hit=info(raw)))
  for q,p0 in zip(report['plots'],plan['plots']):
   actor=current[PREFIX+q['name']+'_PathsBeds'];sm=actor.get_component_by_class(u.StaticMeshComponent).static_mesh;assert sm.get_num_triangles(0)==report['mesh_triangles'][q['name']] and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(sm),'enabled');only=[v for v in current.values()if v!=actor]
   for i,cell in enumerate(q['cells']):
    P=cell['vertices']
    for U,VV in((.25,.25),(.5,.5),(.75,.75)):
     x,y,z=xyz(P,U,VV);h=trace(x,y,only,z+.12,z-.12);hc=trace(x,y,only,z+.12,z-.12,True);world=trace(x,y,[],z+.12,z-.12);rec=dict(plot=q['name'],cell=i,xyz=[x,y,z],simple=info(h),complex=info(hc),world=info(world));records.append(rec);assert all(v and v[9]==actor and abs(local(v[5])[2]-z)<.025 for v in(h,hc,world)),rec
   tops=q['access']['tops'];dx,dy=p0['source_toward_garden'];x,y,z=tops[0][1];capsule((x-.5*dx,y-.5*dy,z),tops[1][1],q['name']+'_actual_main_path_entry')
   for i,(p,v)in enumerate(zip(tops,tops[1:])):capsule(p[1],v[1],(q['name'],i))
   for p in tops[0]:
    x,y,z=p
    # 2-3cm inward lateral edge inset for exact physical source/new mesh probes (source center + two quarter points independently proven in preflight).
    x=(x+tops[0][1][0])*.5;y=(y+tops[0][1][1])*.5;z=(z+tops[0][1][2])*.5
    for ds in(-.025,.025):
     h=trace(x+ds*dx,y+ds*dy,[],z+.15,z-.15);hc=trace(x+ds*dx,y+ds*dy,[],z+.15,z-.15,True);target=F if ds<0 else actor;item=dict(plot=q['name'],ds=ds,expected=target.get_actor_label(),simple=info(h),complex=info(hc));seamproof.append(item);assert h and hc and h[9]==hc[9]==target and max(abs(local(h[5])[2]-z),abs(local(hc[5])[2]-z))<.035,item
   for p in q['plants']:
    a=current[p['label']];comp=a.get_component_by_class(u.StaticMeshComponent);assert comp.static_mesh.get_path_name().split('.')[0]==p['asset']and comp.get_collision_profile_name()=='NoCollision'and math.dist(local(a.get_actor_location()),(*p['xy'],p['z']))<.005 and abs((a.get_actor_rotation().yaw-p['yaw']+180)%360-180)<.01 and max(abs(v-p['scale'])for v in(a.get_actor_scale3d().x,a.get_actor_scale3d().y,a.get_actor_scale3d().z))<1e-6;assert all(abs(ground(x,y,False)-z)<.005 for x,y,z in p['root_support']);plants.append(dict(label=p['label'],actual_transform_exact=True,actual_collision_disabled=True,actual_root_support_unchanged=True))
  assert all(q['clear']for q in caps);report.update(physical_surface_probes=records,walking_capsules=caps,physical_seam_probes=seamproof,actual_plant_proof=plants,status='RIGHT_GARDEN_ORCHARD_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'RIGHT_GARDEN_ORCHARD_SAVED_READBACK_PASS');out=D/('right_garden_orchard_v2_assembled_unsaved.json'if ACTION=='assemble'else'right_garden_orchard_v2_saved_readback.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],len(records),len(caps),len(plants))
 except Exception:
  (D/('right_garden_orchard_v2_physical_error_'+time.strftime('%Y%m%d_%H%M%S')+'.json')).write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8')
  if ACTION=='assemble':
   for a in reversed(created):sub.destroy_actor(a)
  raise
if ACTION=='readback':finish_physical_checks();assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
