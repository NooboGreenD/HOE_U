"""Fresh actual 862 branch-side house fit. Independent road profile requires exact seam/grade proof."""
import json,math,hashlib,importlib.util,bisect,collections,functools,os
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
S=D/'spine_branch_street_actual_survey.json';B=DOC/'chernokorye-spine-branch-street-recon-v1.json';F=D/'spine_infill_dense_actual_prefit.json';assert sha(S)=='D4F986B998D4EEAF928D782DB95CBC56A95D6DF522D4FEA87438E9D6C05F38D9'and sha(B)=='B89842276EBDC5860AE160FEA06817B7FC59C5C6FE6336B662522173C0ACDA0C'and sha(F)=='FAA6AD10ED81084C967CE4C2BC7728B8695D4F16AF04A79EA581CFB6F929D4AD';s,b,f=map(read,(S,B,F));assert s['actor_count']==862 and s['map_sha256']=='B17DD19E68662D57A34EA744943A162F945670023E05E0AAA87F8388AE3B8B2D'and s['rebaseline_sha256']=='9DCB89337BE5D920CC310ED5AC115E3461441AB7DCAE48BDB48C541EFCB70A62';frame=s['frame_cm_yaw'];assert frame==b['frame_cm_yaw']==f['frame_cm_yaw']
mp=DOC/'fit_chernokorye_intermediate_terrace_massing.py';assert sha(mp)=='375CE48C28D78A31457FEA6392BF20F4AEE8B2C1EE96F37971E65ACE3E6FF8AE';sp=importlib.util.spec_from_file_location('terrace',mp);M=importlib.util.module_from_spec(sp);sp.loader.exec_module(M)
RP=Path(os.environ['HOE_C1_BRANCH_ROAD_PROFILE_PATH']);assert RP.parent==DOC and RP.name.startswith('chernokorye-spine-branch-street-profiles-v');assert sha(RP)==os.environ['HOE_C1_BRANCH_ROAD_PROFILE_SHA'].upper();roadproof=read(RP);assert roadproof['actual_survey_sha256']==sha(S)and roadproof['source_map_sha256']==s['map_sha256']and roadproof['source_actor_count']==862;roadby={q['name']:q for q in roadproof['routes']};assert len(roadby)==3
protected=f['protected_road_polygons']+[z['protected_whole_envelope']for z in f['groups'][0]['lots']];protected+=[q['road_reserve_polygon']for q in b['branches']]+[p for q in roadproof['routes']if 'rows'in q for p in q['surface_polygons']]
def grid(row):
 G={(round(p['x'],6),round(p['y'],6)):p for p in row['points']};X=sorted({x for x,y in G});Y=sorted({y for x,y in G});assert len(X)*len(Y)==len(G)
 @functools.lru_cache(maxsize=60000)
 def interp(x,y,allow_spine=False):
  if x<X[0]or x>X[-1]or y<Y[0]or y>Y[-1]:return None
  j=max(0,min(len(X)-2,bisect.bisect_right(X,x)-1));k=max(0,min(len(Y)-2,bisect.bisect_right(Y,y)-1));a,b=X[j:j+2];c,d=Y[k:k+2];t=(x-a)/(b-a);u=(y-c)/(d-c);pps=[G[z]for z in((a,c),(b,c),(b,d),(a,d))];weights=((1-t)*(1-u),t*(1-u),t*u,(1-t)*u)
  for p in pps:
   g,gc=p['terrain'],p['terrain_complex'];tp,tc=p['top'],p['top_complex']
   if not all((g,gc,tp,tc))or abs(g['z']-gc['z'])>.035:return None
   for hit in(tp,tc):
    if hit['label']!=g['label']and abs(hit['z']-g['z'])>.025 and not(allow_spine and hit['label']=='C1Intermediate_PublicPedestrianSpine'):return None
  return sum(w*p['terrain']['z']for w,p in zip(weights,pps))
 return interp
codes=('E6','K11','F7','G8','H9');groups=[];alllots=[]
by={q['name']:q for q in s['rows']}
for branch in b['branches']:
 name=branch['name'];row=by[name];H=grid(row);rp=roadby[name];
 if 'rows'not in rp:groups.append({'name':name,'status':'NO_SAFE_ROAD_PROFILE','lots':[]});continue
 bounds=row['bounds'];near_protected=[p for p in protected if not (M.box(p)[2]<bounds[0]or M.box(p)[0]>bounds[1]or M.box(p)[3]<bounds[2]or M.box(p)[1]>bounds[3])];A=branch['start_xy'];B=branch['end_xy'];ang=math.degrees(math.atan2(B[1]-A[1],B[0]-A[0]));L=math.dist(A,B);W=branch['road_width_m'];road=branch['road_reserve_polygon'];reject=collections.Counter();chosen=[]
 # Exact planned road outer edge interpolation, selecting closest planned side to physical door.
 def roadedge(front):
  best=None
  for i,(r,t)in enumerate(zip(rp['rows'],rp['rows'][1:])):
   for k in (0,-1):
    A0,B0=r['row_xy'][k],t['row_xy'][k];dx,dy=B0[0]-A0[0],B0[1]-A0[1];den=dx*dx+dy*dy
    if den<1e-10:continue
    u=max(0.,min(1.,((front[0]-A0[0])*dx+(front[1]-A0[1])*dy)/den));edge=(A0[0]+u*dx,A0[1]+u*dy);ds=math.dist(front,edge);z=(1-u)*r['top_screen_z'][k]+u*t['top_screen_z'][k]
    if best is None or ds<best[0]:best=(ds,edge,z,i,k,u)
  return best
 for side in(-1,1):
  opts=[]
  for st in M.seq(8.,L-4.,.75):
   yaw=ang+(180 if side>0 else 0)
   for code in codes:
    w,l=M.catalog[code]['footprint_m'];minst,maxst=st-w/2-.45,st+w/2+.45
    if minst<6. or maxst>L-1.6:continue
    for setback in(1.7,2.2,2.8,3.5,4.2):
     x,y=M.pose(*A,ang,st,side*(W/2+setback+l/2));X,Y=M.pose(x,y,yaw,0,-1.2);yard=M.rect(X,Y,w+.8,l+2.4,yaw);bb=M.box(yard)
     if not(bounds[0]+.1<=bb[0]and bb[2]<=bounds[1]-.1 and bounds[2]+.1<=bb[1]and bb[3]<=bounds[3]-.1):reject['window']+=1;continue
     if any(M.intersects(yard,P)for P in near_protected)or any(M.intersects(yard,q['protected_whole_envelope'])for q in alllots):reject['protected']+=1;continue
     # At least every 1.5m actual-grid support in yard itself; reject roof and old occupancy not merely corner tests.
     nx=max(1,math.ceil((w+.8)/1.5));ny=max(1,math.ceil((l+2.4)/1.5));pts=[M.pose(X,Y,yaw,u,v)for u in M.seq(-(w+.8)/2,(w+.8)/2,1.5)for v in M.seq(-(l+2.4)/2,(l+2.4)/2,1.5)];g=[H(*p)for p in pts]
     if any(v is None for v in g):reject['yard_occupancy']+=1;continue
     lot=M.candidate_lot(code,x,y,yaw,H,bounds,near_protected,[],frame)
     if not lot or lot['max_local_basement_m']>2.85:reject['house_support']+=1;continue
     door=next(p for p in M.catalog[code]['window_and_door_voids']if p['kind']=='pedestrian door'and p['side']==-1);du=-(door['box'][0]+door['box'][1])/2;front=M.pose(x,y,yaw,du,l/2);edge_info=roadedge(front);run,edge,z,roadrow,roadside,roadalpha=edge_info
     if z is None or run<1.2 or run>5.:reject['road_ground']+=1;continue
     rise=lot['root_screen_z']+.2-z;approach=[H(*(front[0]+(edge[0]-front[0])*t,front[1]+(edge[1]-front[1])*t),allow_spine=True)for t in(.05,.25,.5,.75,.9)]
     if any(v is None for v in approach)or abs(rise)>1.6 or abs(rise)/run>.42 or (abs(rise)>1.1 and run<2.8):reject['frontage']+=1;continue
     lot.update(branch=name,station_m=st,side=side,interval=[minst,maxst],front_setback_m=setback,protected_whole_envelope=yard,rear_yard_polygon=yard,front_reserve={'threshold_screen_z':lot['root_screen_z']+.2,'source_door_center_approx':front,'public_edge_approx':edge,'road_edge_datum_approx_z':z,'run_m':run,'rise_m':rise,'max_grade_pct_nominal':abs(rise)/run*100,'road_row':roadrow,'road_side':roadside,'road_alpha':roadalpha,'mode':'LEVEL_OR_RAMP_RESERVE'if abs(rise)/run<=.125 else'STAIR_RESERVE_NOT_DESIGNED'},actual_dense_reprobe_required=True)
     opts.append(lot)
  # Weighted interval scheduling prioritizes whole row count, then fewer gaps, varied actual whole types and modest supports.
  opts.sort(key=lambda q:q['interval'][1]);ends=[q['interval'][1]for q in opts];dp=[((0,0.),[])]
  for j,q in enumerate(opts):
   k=bisect.bisect_right(ends,q['interval'][0],0,j);old,chain=dp[k];cost=q['max_local_basement_m']*.50+q['front_reserve']['max_grade_pct_nominal']*.012+q['front_setback_m']*.02;new=(old[0]+1,old[1]-cost+({'E6':0.,'K11':.7,'F7':1.2,'G8':1.35,'H9':1.45}[q['catalog']]));dp.append((new,chain+[q])if new>dp[-1][0]else dp[-1])
  chosen+=dp[-1][1]
  print(name,'side',side,'opts',len(opts),'selected',[(q['catalog'],round(q['station_m'],1),round(q['max_local_basement_m'],2))for q in dp[-1][1]],flush=True)
 for j,q in enumerate(sorted(chosen,key=lambda q:(q['side'],q['station_m'])),1):q['id']=name+'_'+str(j).zfill(2)+'_'+q['catalog']
 alllots+=chosen;groups.append({'name':name,'status':'ACTUAL_BRANCH_HOUSE_PREFIT','road_reserve':branch,'lots':chosen,'reject_counts':dict(reject),'road_source_pending':False,'road_profile':rp})
assert all(not M.intersects(q['protected_whole_envelope'],p['protected_whole_envelope'])for j,q in enumerate(alllots)for p in alllots[j+1:]);out=dict(status='ACTUAL_BRANCH_HOUSE_PREFIT_NO_PLACEMENT',road_profile_sha256=sha(RP),actual_survey_sha256=sha(S),actual_candidate_map_sha256=s['map_sha256'],actual_candidate_actor_count=862,frame_cm_yaw=frame,catalog_sha256=sha(M.CAT),import_manifest_sha256=sha(M.IMP),groups=groups,whole_unit_scale=True,roof_positive_overlap_count=0,protected_road_polygons=protected,catalog_counts=dict(collections.Counter(q['catalog']for q in alllots)),selected_count=len(alllots),scope='Actual fresh dense cells and localized whole house support, Exact planned branch road side edge datum, no road built or playable entry proof. Fresh road and house physical preflight mandatory.')
dest=D/'spine_branch_houses_actual_prefit_v2.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('BRANCH HOUSE PREFIT',len(alllots),out['catalog_counts'],sha(dest))
