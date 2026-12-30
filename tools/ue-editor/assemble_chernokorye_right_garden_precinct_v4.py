"""Large coherent garden precinct. Exact current candidate only. FULL=4 panels with loop; CORE=2 panels with smaller loop; CORE_SPURS=2 panels, three connected main-path spurs without outer trail. No auto save, no terrain edit."""
import unreal as u,json,math,os,sys,hashlib,time,traceback,bisect
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();PLAN=R/'docs/w04/chernokorye-right-garden-precinct-v2.json';assert sha(PLAN)=='59A13F236EDA6BB2A876F494E565C651C0939A8F18A448E9A473786599008BC7';plan=json.load(open(PLAN));RR=D/'right_garden_contour_v1_saved_readback.json';assert sha(RR)==plan['sources'][RR.name];rr=json.load(open(RR));assert rr['status']=='RIGHT_GARDEN_CONTOUR_SAVED_READBACK_PASS';OS=D/'right_garden_orchard_v2_saved_readback.json';assert sha(OS)==plan['sources'][OS.name];old=json.load(open(OS));assert old['status']=='RIGHT_GARDEN_ORCHARD_SAVED_READBACK_PASS';assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';ACTION=os.environ['HOE_C1_GARDENPRECINCT_ACTION'];MODE=os.environ['HOE_C1_GARDENPRECINCT_MODE'];assert ACTION in('preflight','assemble','readback')and MODE in('FULL','CORE','CORE_SPURS');PLOTS=plan['plots'] if MODE=='FULL'else plan['plots'][:2];RUNGS=plan['rungs'] if MODE=='FULL'else plan['rungs'][:3];OUTER=MODE!='CORE_SPURS';PREFIX='C1RightGardenPrecinct_';DEST='/Game/HOE/World/West/Chernokorye/RebuildPilot/GardenPrecinct';labels=[PREFIX+'ConnectedPaths']+[PREFIX+p['name']+'_TerracedRows'for p in PLOTS];namesmesh=['SM_W04_RightGardenPrecinct_ConnectedPaths']+['SM_W04_RightGardenPrecinct_'+p['name']+'_TerracedRows'for p in PLOTS];packages=[DEST+'/'+n for n in namesmesh];plantlabels={l for p in PLOTS for row in p['rows']for l in row['local_plant_reserve']};plants=[p for p in plan['plant_reserves']if p['label']in plantlabels];assert len(plants)==len(plantlabels);labels+=sorted(plantlabels);MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start=sha(MP);assert start==os.environ['HOE_C1_GARDENPRECINCT_BASELINE_MAP_SHA256'].upper();basepath=Path(os.environ['HOE_C1_GARDENPRECINCT_BASELINE_PATH']);assert basepath.parent==D and sha(basepath)==os.environ['HOE_C1_GARDENPRECINCT_BASELINE_SHA256'].upper();baseline=json.load(open(basepath));before315=json.load(open(D/'next_east_two_v3_saved_snapshot.json'));assert sha(D/'next_east_two_v3_saved_snapshot.json')=='870B4E058C6502387433CF2F3422333BF6B9425A2F2389A17953D80723CA9515'and all(baseline.get(k)==v for k,v in before315.items());extra_labels={v[0]for k,v in baseline.items()if k not in before315};assert len(extra_labels)==int(os.environ['HOE_C1_GARDENPRECINCT_BASELINE_EXTRA_COUNT'])and hashlib.sha256('|'.join(sorted(extra_labels)).encode('utf-8')).hexdigest().upper()==os.environ['HOE_C1_GARDENPRECINCT_BASELINE_EXTRA_SHA256'].upper()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);world=ue.get_editor_world();assert world.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor();orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert names=={k:v[0]for k,v in baseline.items()};by={a.get_actor_label():a for a in orig};land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;F=by[plan['main_route_label']];assert all(n in by for n in plan['old_orchard_immutable_labels']);assert all((n in by)==(ACTION=='readback')for n in labels)and all(u.EditorAssetLibrary.does_asset_exist(p)==(ACTION=='readback')for p in packages);V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v);x0,y0,z0,YAW=plan['frame_cm_yaw'];O=V(x0,y0,z0);created=[]
def frame(o,yaw):
 c,s=math.cos(math.radians(yaw)),math.sin(math.radians(yaw));ox,oy,oz=o
 def at(x,y,z=0):return V(ox+100*(x*c-y*s),oy+100*(x*s+y*c),oz+100*z)
 def local(v):X,Y=(v.x-ox)/100,(v.y-oy)/100;return [X*c+Y*s,Y*c-X*s,(v.z-oz)/100]
 return at,local
at,local=frame((x0,y0,z0),YAW);assert math.dist(local(at(2.1,-3.4,5.6)),[2.1,-3.4,5.6])<1e-8

def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
assert dirty()==([],[]);report=dict(status='INCOMPLETE',action=ACTION,mode=MODE,map_sha256=start,baseline_sha256=sha(basepath),plan_sha256=sha(PLAN),new_actor_labels=labels,new_asset_packages=packages,old_orchard_labels_unchanged=plan['old_orchard_immutable_labels'],no_auto_save=True,no_terrain_mutation=True,traffic_ready=False,outer_trail_built=OUTER,path_cells=[],panel_cells={},plants=[],seams=[],path_routes=[],mesh_triangles={});ignore_land=[a for a in orig if a not in land];onlyF=[a for a in orig if a!=F];cache={};landname={a.get_actor_label()for a in land}
def trace(x,y,ignore,high=200.,low=-200.,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(world,p+V(0,0,high*100),p+V(0,0,low*100),u.TraceTypeQuery.ECC_VISIBILITY,complex,ignore,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;return dict(actor=raw[9].get_actor_label(),xyz=local(raw[5]))if raw and raw[9]else None

def ground(x,y,occupied=True):
 key=(round(x,6),round(y,6));r=cache.get(key)
 if r is None:
  a=trace(x,y,ignore_land);b=trace(x,y,ignore_land,complex=True);assert a and b and a['actor']in landname and b['actor']in landname and abs(a['xyz'][2]-b['xyz'][2])<.01,('actual Landscape missing/mismatch',x,y,a,b);r=(b['xyz'][2],trace(x,y,[])if ACTION!='readback'else None);cache[key]=r
 if occupied and ACTION!='readback':assert r[1] and r[1]['actor']in landname,('old actor occupies reserved new garden footprint',x,y,r[1]);
 return r[0]

C=[v[1]for v in rr['actual_top_rows']];SS=[0.]
for a,b in zip(C,C[1:]):SS.append(SS[-1]+math.dist(a[:2],b[:2]));
def q(s,w):
 i=bisect.bisect_right(SS,s)-1;a,b=C[i:i+2];L=SS[i+1]-SS[i];t=(s-SS[i])/L;x,y=[(1-t)*a[k]+t*b[k]for k in(0,1)];return [x-(b[1]-a[1])/L*w,y+(b[0]-a[0])/L*w]
def seq(a,b,pitch):
 n=max(1,math.ceil((b-a)/pitch));return [a+(b-a)*i/n for i in range(n+1)]
def xyz(P,U,W):
 a,b,c,d=P;weights=(1-U,U-W,W,0)if U>=W else(1-W,0,U,W-U);return [sum(w*p[k]for w,p in zip(weights,P))for k in range(len(P[0]))]
UV=((0,0),(1,0),(1,1),(0,1),(.2,.2),(.8,.2),(.5,.5),(.2,.8),(.8,.8))
def grade(st,Z):return max(abs(a-b)/(v-u)*100 for a,b,u,v in zip(Z,Z[1:],st,st[1:]))
def cellpack(P,kind,occupied=True):
 rec=[]
 for U,W in UV:
  x,y,z=xyz(P,U,W);g=ground(x,y,occupied);rec.append([x,y,z,g])
 f=[z-g for x,y,z,g in rec];assert min(f)>=-.012 and max(f)<=.65,('localized support/cut failure',kind,P,min(f),max(f));return dict(kind=kind,vertices=P,bottom=min(v[3]for v in rec)-.10,fill_minmax_m=[min(f),max(f)],retaining_required=max(f)>.25)
def fit_path(name,stations,XY,cross,fixed,source_first=False):
 # Geometry is real continuous ruled cells with actual sampled terrain. For fixed source seam, old path may occupy exact first row only; its orthogonal ray proof stays mandatory.
 req=[max(ground(*v,occupied=not(source_first and i==0))-cross[i][k]for k,v in enumerate(row))+.025 for i,row in enumerate(XY)];
 for i,z in fixed.items():req[i]=z
 samples=[]
 for i in range(len(XY)-1):
  for k in range(len(XY[i])-1):
   poly=[XY[i][k],XY[i+1][k],XY[i+1][k+1],XY[i][k+1]];rec=[]
   for U,W in UV:
    x,y=xyz(poly,U,W);g=ground(x,y,occupied=not(source_first and i==0 and U==0.));rec.append((U,W,x,y,g))
   samples.append((i,k,rec))
 for iteration in range(10):
  core=[max(z-.1795*abs(v-t)for z,t in zip(req,stations))for v in stations];
  for i,z in fixed.items():assert core[i]<=z+1e-5,('fixed edge cannot support 18pct slope, defer scope',name,i,core[i],z);core[i]=z
  tops=[[[x,y,z+cross[i][k]]for k,(x,y)in enumerate(v)]for i,(v,z)in enumerate(zip(XY,core))];cells=[];bad=[];fills=[]
  for i,k,recs in samples:
   P=[tops[i][k],tops[i+1][k],tops[i+1][k+1],tops[i][k+1]];cells.append(dict(kind='path',route=name,vertices=P,bottom=min(q[4]for q in recs)-.10));
   for U,W,x,y,g in recs:
    z=xyz(P,U,W)[2];d=z-g;fills.append(d)
    if d<-.012:
     for ix,weight in((i,1-U),(i+1,U)):
      if ix not in fixed and weight>1e-6:bad.append((ix,(-d+.018)/weight))
     assert any(ix not in fixed and wt>1e-6 for ix,wt in((i,1-U),(i+1,U))),('fixed seam buried',name,i,k,x,y,d)
  if not bad:break
  for i,d in bad:req[i]=max(req[i],core[i]+d)
 else:raise AssertionError(('garden path terrain fit did not converge',name))
 assert grade(stations,core)<=18.0001 and max(fills)<=.65 and min(fills)>=-.012;return dict(name=name,stations=stations,tops=tops,center_index=len(XY[0])//2,cells=cells,max_grade_pct=grade(stations,core),fill_minmax_m=[min(fills),max(fills)])

def check_source(r):
 E=r['existing_source_edge_xyz'];center=E[1];p=r['centerline_xy'][-1];L=math.dist(center[:2],p);n=[(b-a)/L for a,b in zip(center,p)];pts=E+[[.5*(a[k]+b[k])for k in range(3)]for a,b in zip(E,E[1:])];proof=[]
 for x,y,z in pts:
  for ds in(-.20,-.025,.025):
   X,Y=x+n[0]*ds,y+n[1]*ds;h=trace(X,Y,onlyF);hc=trace(X,Y,onlyF,complex=True);good=bool(h and hc and h['actor']==hc['actor']==F.get_actor_label()and abs(h['xyz'][2]-hc['xyz'][2])<.025 and abs(hc['xyz'][2]-z)<.035)if ds<0 else h is None and hc is None;assert good,('source path edge altered/occupied',r['name'],ds,h,hc);proof.append(dict(source_xyz=[x,y,z],ds=ds,actual_simple=h,actual_complex=hc))
 return dict(name=r['name'],toward_new=n,records=proof)

# Live immutable plant catalogue. Reuse 3 source-verified Coppice meshes with exact stem roots; Sapling verified actual bounds, real render bottom and center/pad root support.
CAT={};asset_meta={v['asset']:v for v in old['asset_catalog']};
def catalog():
 for name,path in plan['plant_assets'].items():
  asset=u.load_asset(path);assert asset;file=R/'HOE/Content'/((path.removeprefix('/Game/'))+'.uasset');bb=asset.get_bounding_box();bounds=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];rec=dict(name=name,path=path,sha256=sha(file),bounds_cm=bounds,triangles=asset.get_num_triangles(0));
  if name.startswith('Coppice'):
   src=asset_meta[path];assert rec['sha256']==src['asset_sha256'] and rec['triangles']==240 and max(abs(a-b)for v,q0 in zip(bounds,src['bounds_cm'])for a,b in zip(v,q0))<.10;rec.update(radius_m=src['actual_vertex_radius_m'],root_vertices=[v for stem in src['actual_root_clusters_local_cm']for v in stem],root_cluster_count=5)
  else:
   assert max(abs(a-b)for v,q0 in zip(bounds,[[-82.19742584,-75.50316620,-23.46305084],[84.78746033,71.98068237,527.00732422]])for a,b in zip(v,q0))<.10;rec.update(radius_m=max(math.hypot(x,y)for x in(bb.min.x,bb.max.x)for y in(bb.min.y,bb.max.y))/100,root_vertices=[[0,0,bb.min.z]],root_cluster_count=1)
  CAT[name]=rec
catalog();report['asset_catalog']=CAT

def plant(p):
 rec=CAT[p['species']];scale=p['uniform_scale'];x,y=p['xy'];radius=rec['radius_m']*scale;assert .5<=scale<=.85;theta=math.radians((sum(ord(c)for c in p['label'])*37)%360);ca,sa=math.cos(theta),math.sin(theta);yaw=YAW+math.degrees(theta);root=[]
 for a,b,c0 in rec['root_vertices']:
  X=x+(a*ca-b*sa)*scale/100;Y=y+(a*sa+b*ca)*scale/100;Z=c0*scale/100;root.append([X,Y,Z,ground(X,Y)])
 if p['species']=='Sapling':
  for k in range(16):A=k*math.tau/16;X=x+.35*math.cos(A);Y=y+.35*math.sin(A);root.append([X,Y,rec['bounds_cm'][0][2]*scale/100,ground(X,Y)])
 z=min(v[3]-v[2]for v in root)-.035;burial=[v[3]-v[2]-z for v in root];assert min(burial)>=.034999 and max(burial)<=.30,('actual root support too uneven',p['label'],burial);
 for r in(0.,radius):
  for k in range(1 if r==0 else 16):A=k*math.tau/16;ground(x+r*math.cos(A),y+r*math.sin(A))
 return dict(label=p['label'],asset=rec['path'],asset_sha256=rec['sha256'],xy=[x,y],z=z,scale=scale,yaw=yaw,radius_m=radius,root_vertices=root,root_burial_range_m=[min(burial),max(burial)],species=p['species'])

if ACTION=='readback':
 saved=json.load(open(Path(os.environ['HOE_C1_GARDENPRECINCT_ASSEMBLED_REPORT'])));assert saved['status']=='GARDEN_PRECINCT_PHYSICAL_PASS_UNSAVED'and saved['plan_sha256']==sha(PLAN)and saved['mode']==MODE and saved['asset_catalog']==json.loads(json.dumps(CAT));report.update({k:saved[k]for k in('path_cells','panel_cells','plants','seams','path_routes','mesh_triangles','actual_rail_margin_m')});assert all(check_source(r)==v for r,v in zip(RUNGS,report['seams']))
else:
 survey=Path(os.environ['HOE_C1_GARDENPRECINCT_SURVEY_PATH']);assert survey.parent==D and sha(survey)==os.environ['HOE_C1_GARDENPRECINCT_SURVEY_SHA256'].upper();sv=json.load(open(survey));assert sv['status']=='RIGHT_GARDEN_PRECINCT_ACTUAL_SURVEY_COMPLETE_NO_PLACEMENT'and sv['map_sha256']==start and sv['baseline_sha256']==sha(basepath)and sv['plan_sha256']==sha(PLAN);assert {v['species']:v['sha256']for v in sv['asset_catalog']}=={k:v['sha256']for k,v in CAT.items()},'plant asset changed since actual survey';report['survey_sha256']=sha(survey);report['seams']=[check_source(r)for r in RUNGS];outer=None;outerw=36.2;half=1.1
 if OUTER:
  a=RUNGS[0]['station_m']-half;b=RUNGS[-1]['station_m']+half;st=sorted(set(seq(a,b,1.0)+[r['station_m']+d for r in RUNGS for d in(-half,0,half)]));st=[v for i,v in enumerate(st)if i==0 or v-st[i-1]>1e-6];XY=[[q(v,w)for w in(outerw-half,outerw,outerw+half)]for v in st];outer=fit_path('OuterTrail',st,XY,[[0.,0.,0.]for v in st],{});report['path_routes'].append(outer);report['path_cells']+=outer['cells']
 def edge_z(s,idx):
  i=bisect.bisect_right(SS,s)-1;f=(s-SS[i])/(SS[i+1]-SS[i]);return [(1-f)*a+f*b for a,b in zip(rr['actual_top_rows'][i][idx],rr['actual_top_rows'][i+1][idx])]
 for r in RUNGS:
  s=r['station_m'];ws=seq(r['inner_edge_w'],r['outer_join_w'],.75);cols=sorted(set([s-half,s,s+half]+([x for x in outer['stations']if s-half<x<s+half]if outer else [])));cols=[v for i,v in enumerate(cols)if i==0 or v-cols[i-1]>1e-6];K=min(range(len(cols)),key=lambda i:abs(cols[i]-s));assert abs(cols[K]-s)<1e-7;oldedge=[edge_z(v,r['side_edge_index'])for v in cols];first=oldedge[K][2];last=None;endz=None
  if outer:
   endz=[outer['tops'][min(range(len(outer['stations'])),key=lambda i:abs(outer['stations'][i]-v))][0][2]for v in cols];assert all(min(abs(a-v)for a in outer['stations'])<1e-6 for v in cols);last=endz[K]
  XY=[[q(v,w)for v in cols]for w in ws];XY[0]=[v[:2]for v in oldedge];cross=[]
  for w in ws:
   f=(w-ws[0])/(ws[-1]-ws[0]);cross.append([(1-f)*(v[2]-first)+f*(endz[k]-last if endz else 0.)for k,v in enumerate(oldedge)])
  fxd={0:first};
  if outer:fxd[len(ws)-1]=last
  path=fit_path(r['name'],ws,XY,cross,fxd,True);path['center_index']=K;report['path_routes'].append(path);report['path_cells']+=path['cells']
 # Reject hazardous exposed sides rather than fabricate an unguarded path. Current planned path screen max .213m fill. Verify actual all outer/rung margins including end caps, excluding only explicitly shared seams and exact old side.
 for path in report['path_routes']:
  tops=path['tops'];K=path['center_index'];out=[]
  for row in tops:
   for k in(0,len(row)-1):
    p=row[k];mid=row[K];L=math.dist(p[:2],mid[:2]);assert L>.9;dx,dy=(p[0]-mid[0])/L,(p[1]-mid[1])/L;out.append(p[2]-ground(p[0]+.08*dx,p[1]+.08*dy,False))
  # True terminal edges, not shared T joints. Guard threshold unchanged.
  ends=(0,-1)if path['name']=='OuterTrail'else (()if OUTER else(-1,))
  for end in ends:
   row=tops[end];inside=tops[1 if end==0 else -2][K];mid=row[K];L=math.dist(mid[:2],inside[:2]);assert L>.10;dx,dy=(mid[0]-inside[0])/L,(mid[1]-inside[1])/L
   for p in row:out.append(p[2]-ground(p[0]+.08*dx,p[1]+.08*dy,False))
  assert max(out)<=.45,('garden path requires side/terminal guards; reject this scope',path['name'],max(out));path['max_exposed_drop_m']=max(out)
 for panel in PLOTS:
  cells=[]
  for row in panel['rows']:
   if row['kind']!='soil':continue
   s=row['station_m'];W=row['width_m'];a,b=row['offset_range_m'];ws=seq(a,b,1.5);XY=[[q(s+d,w)for d in(-W/2,0.,W/2)]for w in ws];tops=[]
   for col in XY:
    gz=[ground(*v)for v in col];top=max(gz)+.05;tops.append([v+[top]for v in col])
   # Local soil bench follows real cross-contour slope; retain only where lower side exposed, never flatten whole landscape. Raise each row by exact maximum interior correction to avoid cutting.
   polys=[[A[k],B[k],B[k+1],A[k+1]]for A,B in zip(tops,tops[1:])for k in(0,1)];extra=max(0.,max(ground(*xyz(P,U,W)[:2])-xyz(P,U,W)[2]+.025 for P in polys for U,W in UV));assert extra<=.15,('soil row screen irregular, defer',row['id'],extra)
   for P in polys:
    cell=cellpack([[x,y,z+extra]for x,y,z in P],'soil');cell['row']=row['id'];cells.append(cell)
  assert cells;report['panel_cells'][panel['name']]=cells
 report['plants']=[plant(p)for p in plants];assert all(math.dist(a['xy'],b['xy'])>=a['radius_m']+b['radius_m']+.20 for i,a in enumerate(report['plants'])for b in report['plants'][i+1:]),'actual tree crowns overlap';
 # Actual current rail/depot exclusion and old noncolliding tree/prop/building envelope. Source main and known surface mesh broad boxes excluded from plant AABB only; actual ground/occupancy already strict.
 rail=[v for v in sv['actor_bounds']if v['rail_related'] and any(k in v['label'].lower()for k in('track','rail','ballast','r479','train'))];assert rail
 def gap(P,b):return math.hypot(max(min(p[0]for p in P)-b[3],b[0]-max(p[0]for p in P),0),max(min(p[1]for p in P)-b[4],b[1]-max(p[1]for p in P),0))
 allcells=report['path_cells']+[v for cs in report['panel_cells'].values()for v in cs];report['actual_rail_margin_m']=min(gap(v['vertices'],b['bounds_upper_local_m'])for v in allcells for b in rail);assert report['actual_rail_margin_m']>=15.;
 for t in report['plants']:
  x,y=t['xy'];r=t['radius_m'];P=[[x-r,y-r],[x+r,y+r]];assert min(gap(P,b['bounds_upper_local_m'])for b in rail)>=15.;forbidden=[b['label']for b in sv['actor_bounds']if b['label']!=F.get_actor_label()and any(k in b['label']for k in('_Shell','_Trim','_Foundation','_Roof','_Hazel','_Sapling','_Tree','_Bench')) and gap(P,b['bounds_upper_local_m'])<=0.];assert not forbidden,('plant crown old actor envelope',t['label'],forbidden)
 report['actual_unique_ground_probes']=len(cache);assert dirty()==([],[])and sha(MP)==start and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names

STEM='right_garden_precinct_v4_'+MODE.lower()
if ACTION=='preflight':
 report['status']='GARDEN_PRECINCT_PREFLIGHT_PASS_NO_PLACEMENT';out=D/(STEM+'_actual_preflight_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],MODE,len(labels),len(report['path_cells']),sum(len(v)for v in report['panel_cells'].values()),out)
if ACTION=='assemble':
 assert os.environ.get('HOE_C1_GARDENPRECINCT_OWNER_APPROVED')=='1'and os.environ.get('HOE_C1_GARDENPRECINCT_DEFER_VERIFY')=='1';pf=Path(os.environ['HOE_C1_GARDENPRECINCT_PREFLIGHT_PATH']);assert pf.parent==D and sha(pf)==os.environ['HOE_C1_GARDENPRECINCT_PREFLIGHT_SHA256'].upper();pr=json.load(open(pf));assert pr['status']=='GARDEN_PRECINCT_PREFLIGHT_PASS_NO_PLACEMENT' and pr['map_sha256']==start and pr['mode']==MODE and pr['baseline_sha256']==sha(basepath);assert all(pr[k]==json.loads(json.dumps(report[k]))for k in('path_cells','panel_cells','plants','seams','path_routes','survey_sha256','asset_catalog'));sys.path.insert(0,str(R/'tools/ue-editor'));import dress_borpassazh_level as base;base.MESH_DIR=DEST;M='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdev/Materials/';mats={'Paver':u.load_asset(M+'M_W04_Pilot_SidewalkPaver'),'Stone':u.load_asset(M+'M_W04_Pilot_FoundationStone'),'Soil':u.load_asset('/Game/HOE/Art/Environment/Ashwood/Materials/MI_Dress_Soil')};assert all(mats.values())
 try:
  for name,label,cells in zip(namesmesh,labels,[report['path_cells']]+[report['panel_cells'][p['name']]for p in PLOTS]):
   base.NO_NANITE=tuple(base.NO_NANITE)+(name,);builder=base.Mesh(29)
   for cell in cells:
    P=cell['vertices'];bottom=cell['bottom'];v=[tuple(100*q for q in p)for p in P]+[tuple(100*q for q in (p[0],p[1],bottom))for p in P];cen=tuple(sum(p[i]for p in v)/8 for i in range(3));assert min(p[2]for p in P)>bottom;mat='Soil'if cell['kind']=='soil'else'Paver'
    for tri in((0,1,2),(0,2,3)):builder.face(mat,[v[i]for i in tri],cen)
    for ids in ((4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)):builder.face('Stone'if mat=='Paver'or cell.get('retaining_required')else'Soil',[v[i]for i in ids],cen)
   dyn,slots=base.to_dynamic(builder);count=sum(len(p[3])for p in builder.parts.values());sm=base.write_static_mesh(name,dyn,mats,slots,'complex');assert sm;ed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem);assert not G(ed.get_nanite_settings(sm),'enabled');ed.remove_collisions(sm);S(sm,'lod_for_collision',0);S(G(sm,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE);actor=sub.spawn_actor_from_class(u.StaticMeshActor,O,u.Rotator(yaw=YAW));created.append(actor);actor.set_actor_label(label);actor.set_folder_path('C1 Rebuild/14 Garden Precinct');comp=actor.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(sm);comp.set_collision_profile_name('BlockAll');actor.set_actor_scale3d(V(1,1,1));report['mesh_triangles'][label]=count
  for t in report['plants']:
   actor=sub.spawn_actor_from_class(u.StaticMeshActor,at(*t['xy'],t['z']),u.Rotator(yaw=t['yaw']));created.append(actor);actor.set_actor_label(t['label']);actor.set_folder_path('C1 Rebuild/14 Garden Precinct');comp=actor.get_component_by_class(u.StaticMeshComponent);comp.set_static_mesh(u.load_asset(t['asset']));comp.set_collision_profile_name('NoCollision');actor.set_actor_scale3d(V(t['scale'],t['scale'],t['scale']))
  assert len(created)==len(labels);print('GARDEN PRECINCT CREATED UNSAVED AWAIT ROOT DEFERRED PHYSICAL',MODE,len(created))
 except Exception:
  for a in reversed(created):sub.destroy_actor(a)
  raise

def finish_physical_checks():
 try:
  current={a.get_actor_label():a for a in sub.get_all_level_actors()};rec=[];caps=[];seamchecks=[];outerchecks=[];plantproof=[]
  for label,cells in zip(labels,[report['path_cells']]+[report['panel_cells'][p['name']]for p in PLOTS]):
   actor=current[label];sm=actor.get_component_by_class(u.StaticMeshComponent).static_mesh;assert sm.get_num_triangles(0)==report['mesh_triangles'][label]and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(sm),'enabled');only=[a for a in current.values()if a!=actor]
   for i,cell in enumerate(cells):
    for U,W in((.25,.25),(.5,.5),(.75,.75)):
     x,y,z=xyz(cell['vertices'],U,W);h=trace(x,y,only,z+.12,z-.12);hc=trace(x,y,only,z+.12,z-.12,True);top=trace(x,y,[],z+.12,z-.12);item=dict(label=label,cell=i,xyz=[x,y,z],simple=h,complex=hc,world=top);rec.append(item);assert all(v and v['actor']==label and abs(v['xyz'][2]-z)<.025 for v in(h,hc,top)),item
  def capsule(P,Q,label):
   r=u.SystemLibrary.capsule_trace_single(world,at(P[0],P[1],P[2]+1.12),at(Q[0],Q[1],Q[2]+1.12),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;caps.append(dict(label=label,clear=not bool(raw),hit=raw[9].get_actor_label()if raw and raw[9]else None))
  for route in report['path_routes']:
   K=route['center_index'];tops=route['tops'];
   for i,(a,b)in enumerate(zip(tops,tops[1:])):capsule(a[K],b[K],(route['name'],i))
  paths=labels[0];actor=current[paths];
  for r,seam in zip(RUNGS,report['seams']):
   route=next(v for v in report['path_routes']if v['name']==r['name']);K=route['center_index'];P=route['tops'][0][K];n=seam['toward_new'];oldP=[P[0]-.6*n[0],P[1]-.6*n[1],P[2]];capsule(oldP,P,(r['name'],'actual_primary_to_new'));pts=r['existing_source_edge_xyz'];pts=pts+[[.5*(a[k]+b[k])for k in range(3)]for a,b in zip(pts,pts[1:])]
   first=route['tops'][0];assert math.dist(first[0],r['existing_source_edge_xyz'][0])<1e-6 and math.dist(first[-1],r['existing_source_edge_xyz'][-1])<1e-6 and math.dist(first[K],r['existing_source_edge_xyz'][1])<1e-6;A,B=first[0],first[-1];L=math.dist(A[:2],B[:2]);assert abs(L-r['width_m'])<1e-6;trans=[(B[k]-A[k])/L for k in(0,1)];assert abs(sum(a*b for a,b in zip(trans,n)))<1e-7;triangles=[[cell['vertices'][v]for v in ids]for cell in route['cells'][:len(first)-1]for ids in((0,1,2),(0,2,3))]
   def bary(T,x,y):
    a,b,c=T;ux,uy=b[0]-a[0],b[1]-a[1];vx,vy=c[0]-a[0],c[1]-a[1];wx,wy=x-a[0],y-a[1];den=ux*vy-uy*vx;assert abs(den)>1e-10;f=(wx*vy-wy*vx)/den;g=(ux*wy-uy*wx)/den;return [1-f-g,f,g]
   for x,y,z in pts:
    for ds in(-.025,.025):
     X,Y=x+ds*n[0],y+ds*n[1];Z=z;shift=0.;weights=None;ti=None
     if ds>0:
      # Old exact endpoint and midpoint tie proved above. A normal ray on a sidewall or internal triangle edge is undefined at finite precision; choose the smallest exact transverse inset (0 or 2cm), preserving 2.5cm normal distance and strict triangle interior. No seam geometry changed.
      for offset in(0.,.02,-.02):
       X,Y=x+ds*n[0]+offset*trans[0],y+ds*n[1]+offset*trans[1];opts=[(min(w),i,w)for i,T in enumerate(triangles)for w in[bary(T,X,Y)]];margin,ti,weights=max(opts)
       if margin>1e-6:shift=offset;break
      else:raise AssertionError(('new positive seam sample outside authored cell',r['name'],x,y,z,opts))
      assert abs((X-x)*n[0]+(Y-y)*n[1]-ds)<1e-8;Z=sum(w*p[2]for w,p in zip(weights,triangles[ti]));assert abs(Z-z)<.015,('seam local datum mismatch',r['name'],Z,z)
     h=trace(X,Y,[],Z+.12,Z-.12);hc=trace(X,Y,[],Z+.12,Z-.12,True);target=F.get_actor_label()if ds<0 else paths;item=dict(name=r['name'],source_xyz=[x,y,z],probe_xyz=[X,Y,Z],ds=ds,transverse_inset_m=shift,exact_full_width_tie_m=L,first_triangle_index=ti,first_triangle_barycentric=weights,simple=h,complex=hc);assert h and hc and h['actor']==hc['actor']==target and max(abs(h['xyz'][2]-Z),abs(hc['xyz'][2]-Z))<.035,('actual garden precinct side seam',item);seamchecks.append(item)
   if OUTER:
    outer=next(v for v in report['path_routes']if v['name']=='OuterTrail');Q=route['tops'][-1][K];st=outer['stations'];i=min(range(len(st)),key=lambda i:abs(st[i]-r['station_m']));Z=outer['tops'][i][1];capsule(Q,Z,(r['name'],'actual_outer_trail_join'));assert math.dist(Q,outer['tops'][i][0])<1e-6
    edge=route['tops'][-1];assert len(edge)>=3
    for a0,b0 in zip(edge,edge[1:]):
     x,y,z=[.5*(a+b)for a,b in zip(a0,b0)]
     for ds in(-.025,.025):
      X,Y=x+ds*n[0],y+ds*n[1];h=trace(X,Y,[],z+.12,z-.12);hc=trace(X,Y,[],z+.12,z-.12,True);assert h and hc and h['actor']==hc['actor']==paths and max(abs(h['xyz'][2]-z),abs(hc['xyz'][2]-z))<.035,('actual bounded outer trail shared edge',r['name'],ds,h,hc);outerchecks.append(dict(name=r['name'],ds=ds,source_xyz=[x,y,z],simple=h,complex=hc))
  for t in report['plants']:
   a=current[t['label']];comp=a.get_component_by_class(u.StaticMeshComponent);s=a.get_actor_scale3d();assert comp.static_mesh.get_path_name().split('.')[0]==t['asset']and comp.get_collision_profile_name()=='NoCollision'and math.dist(local(a.get_actor_location()),t['xy']+[t['z']])<.005 and max(abs(v-t['scale'])for v in(s.x,s.y,s.z))<1e-6;assert sha(R/'HOE/Content'/(t['asset'].removeprefix('/Game/')+'.uasset'))==t['asset_sha256'];ig=[a for a in current.values()if a not in land];bur=[]
   for x,y,z,g in t['root_vertices']:
    h=trace(x,y,ig);hc=trace(x,y,ig,complex=True);assert h and hc and h['actor']in landname and hc['actor']in landname and max(abs(v['xyz'][2]-g)for v in(h,hc))<.005;bur.append(g-z-t['z'])
   assert min(bur)>=.034999 and max(bur)<=.30;plantproof.append(dict(label=t['label'],actual_transform_exact=True,actual_collision_disabled=True,actual_root_support_unchanged=True,burial_range_m=[min(bur),max(bur)]))
  report.update(physical_surface_probes=rec,walking_capsules=caps,physical_source_seams=seamchecks,physical_outer_seams=outerchecks,actual_plant_proof=plantproof);assert all(v['clear']for v in caps),('actual garden precinct walking blocked',[v for v in caps if not v['clear']]);assert len(plantproof)==len(plants);report['status']='GARDEN_PRECINCT_PHYSICAL_PASS_UNSAVED'if ACTION=='assemble'else'GARDEN_PRECINCT_SAVED_READBACK_PASS';out=D/(STEM+('_assembled_unsaved.json'if ACTION=='assemble'else'_saved_readback.json'));assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print(report['status'],MODE,len(rec),len(caps),len(plantproof))
 except Exception:
  (D/(STEM+'_physical_error_'+time.strftime('%Y%m%d_%H%M%S')+'.json')).write_text(json.dumps(dict(report=report,error=traceback.format_exc()),indent=2),encoding='utf8')
  if ACTION=='assemble':
   for a in reversed(created):sub.destroy_actor(a)
  raise
if ACTION=='readback':finish_physical_checks();assert dirty()==([],[])and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names
