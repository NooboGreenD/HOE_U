"""Bounded actual-data trading court reserve at branch streets, no placement."""
import json,math,hashlib,collections,importlib.util,os
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
# Actual branch-grid screen and exact existing/reserved geometry definitions from frozen v2 house solver; no writes.
P=DOC/'fit_chernokorye_spine_branch_houses_actual_v2.py';assert sha(P)=='A247708D1718D1E3E3E0BCBAAAB6395A686E4014BD97B4064476C7782AA08C76';RP=DOC/'chernokorye-spine-branch-street-profiles-v3.json';assert sha(RP)=='6F5BC84644ED2752075EAE758635D4E5517A3508C0B89651307D4A8C4D6B3EBA';os.environ['HOE_C1_BRANCH_ROAD_PROFILE_PATH']=str(RP);os.environ['HOE_C1_BRANCH_ROAD_PROFILE_SHA']=sha(RP);ns={};exec(P.read_text(encoding='utf-8-sig').split('codes=(\'E6\'')[0],ns);s=ns['s'];M=ns['M'];grid=ns['grid'];b=ns['b'];frame=ns['frame'];roadby=ns['roadby'];P0=D/'spine_branch_houses_actual_prefit_v2.json';assert sha(P0)=='540E71ED9A739AD46F6A8D20A97BD7C18DFCF973EF53EE51E0FE80516CD95DB1';f=read(P0);protected=f['protected_road_polygons']+[z['protected_whole_envelope']for g in f['groups']for z in g['lots']]
opts=[];fails=collections.Counter();by={q['name']:q for q in s['rows']}
for branch in b['branches']:
 name=branch['name'];row=by[name];H=grid(row);bounds=row['bounds'];near=[p for p in protected if not(M.box(p)[2]<bounds[0]or M.box(p)[0]>bounds[1]or M.box(p)[3]<bounds[2]or M.box(p)[1]>bounds[3])];rp=roadby[name];rows=rp['rows'];K=rp['center_index'];
 for j,(A,B)in enumerate(zip(rows,rows[1:])):
  if A['station_m']<9:continue
  C,E=A['row_xy'][K],B['row_xy'][K];dx,dy=E[0]-C[0],E[1]-C[1];L0=math.hypot(dx,dy)
  if L0<.1:continue
  ang=math.degrees(math.atan2(dy,dx));c=[(x+y)/2 for x,y in zip(C,E)]
  for side,k in((-1,0),(1,-1)):
   edge=[(x+y)/2 for x,y in zip(A['row_xy'][k],B['row_xy'][k])];z=(A['top_screen_z'][k]+B['top_screen_z'][k])/2;nx,ny=edge[0]-c[0],edge[1]-c[1];d=math.hypot(nx,ny);nx/=d;ny/=d
   for W,L in((16.,12.),(14.,12.),(12.,10.),(12.,9.)):
    for gap in(1.0,2.0,3.0,4.0):
     cx,cy=edge[0]+nx*(gap+L/2),edge[1]+ny*(gap+L/2);poly=M.rect(cx,cy,W,L,ang);buffer=M.rect(cx,cy,W+.4,L+.4,ang);bb=M.box(buffer)
     if not(bounds[0]+.1<=bb[0]and bb[2]<=bounds[1]-.1 and bounds[2]+.1<=bb[1]and bb[3]<=bounds[3]-.1):fails['measured_window']+=1;continue
     if any(M.intersects(buffer,P)for P in near):fails['protected']+=1;continue
     vals=[];okay=True
     for u in M.seq(-W/2,W/2,1.5):
      for v in M.seq(-L/2,L/2,1.5):
       x,y=M.pose(cx,cy,ang,u,v);zz=H(x,y)
       if zz is None:okay=False;break
       vals.append((u,v,zz))
      if not okay:break
     if not okay:fails['occupied']+=1;continue
     best=None
     for su in(-.05,-.03,0.,.03,.05):
      for sv in(-.04,-.02,0.,.02,.04):
       base=max(zz-su*u-sv*v for u,v,zz in vals)+.025;fill=max(base+su*u+sv*v-zz for u,v,zz in vals);front=base+sv*(-side*L/2);rise=front-z;grade=abs(rise)/gap
       if fill>1.3 or abs(rise)>.75 or grade>.25:continue
       score=fill+abs(rise)*.5
       if best is None or score<best[0]:best=(score,base,su,sv,front,fill,rise)
     if best is None:fails['support_or_tie']+=1;continue
     if any(H(edge[0]+nx*gap*t,edge[1]+ny*gap*t,True)is None for t in(.25,.5,.75,1.)):fails['approach']+=1;continue
     _,base,su,sv,front,fill,rise=best;bb=M.box(buffer+[edge]);opts.append(dict(branch=name,road_station_m=(A['station_m']+B['station_m'])/2,center_c1=[cx,cy],yaw_c1_deg=ang,usable_frontage_m=W,depth_m=L,total_area_m2=W*L,market_court_polygon=poly,buffer_polygon=buffer,source_road_edge_row=j,source_road_side=k,source_road_edge_xyz=[*edge,z],approach_run_m=gap,approach_rise_m=rise,source_plane={'center_z':base,'longitudinal_slope':su,'cross_slope':sv,'front_z':front},max_local_fill_screen_m=fill,current_dense_window=[bb[0]-1.5,bb[2]+1.5,bb[1]-1.5,bb[3]+1.5],terrain_grid_pitch_m=.75,status='ACTUAL_GRID_SCREEN_ONLY_NO_PLACEMENT'))
opts.sort(key=lambda q:(-q['total_area_m2'],q['max_local_fill_screen_m'],q['road_station_m']));chosen=[]
for q in opts:
 if any(q['branch']==z['branch']or M.intersects(q['buffer_polygon'],z['buffer_polygon'])for z in chosen):continue
 chosen.append(q)
 if len(chosen)==2:break
assert all(not M.intersects(q['buffer_polygon'],P)for q in chosen for P in protected)
for i,q in enumerate(chosen,1):q['id']='BranchMarketCourtRecon_'+str(i).zfill(2)
out=dict(status='BRANCH_MARKET_COURT_BOUNDED_RECON_NO_PLACEMENT',frame_cm_yaw=frame,source_actual_branch_survey_sha256=sha(D/'spine_branch_street_actual_survey.json'),source_road_profile_sha256=sha(RP),source_branch_house_sha256=sha(P0),candidate_count=len(opts),reject_counts=dict(fails),courts=chosen,scope='Actual fresh 862 branch dense-grid screen plus exact whole reserved16 foot/yard and all old roads. Candidate-only future physical survey and safe road-edge landing required; no placement.')
dest=DOC/'chernokorye-branch-market-court-recon-v1.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('BRANCH MARKET',len(opts),[(q['id'],q['branch'],q['total_area_m2'],q['max_local_fill_screen_m'])for q in chosen],fails,sha(dest))
