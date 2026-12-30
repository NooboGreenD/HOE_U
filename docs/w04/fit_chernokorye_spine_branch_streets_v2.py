"""Actual 862-actor branch survey + saved exact spine side geometry. Three supported pedestrian streets, no overlapping old mesh or placement."""
import json,pathlib,math,hashlib,runpy,bisect,itertools,copy
R=pathlib.Path(r'E:/HOE_5/HOE_U');D=pathlib.Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();A=D/'spine_branch_street_actual_survey.json';P=DOC/'chernokorye-spine-branch-street-recon-v1.json';SP=DOC/'chernokorye-intermediate-public-spine-v1.json';RR=D/'intermediate_public_spine_v1_saved_readback.json';DENSE=D/'spine_infill_dense_actual_prefit.json';assert sha(A)=='D4F986B998D4EEAF928D782DB95CBC56A95D6DF522D4FEA87438E9D6C05F38D9'and sha(P)=='B89842276EBDC5860AE160FEA06817B7FC59C5C6FE6336B662522173C0ACDA0C'and sha(SP)=='9C1662973B41DB006F4A1EE81EA075EE6DFBCBD9D47EF9A3BD5FC7A4D6737C5B'and sha(RR)=='3DF9B4ED64FF860C4310D009A6ED6433B7D93E295C22731F19AA00CCC5ABD4E5'and sha(DENSE)=='FAA6AD10ED81084C967CE4C2BC7728B8695D4F16AF04A79EA581CFB6F929D4AD';actual=json.load(open(A));p=json.load(open(P));sp=json.load(open(SP));rr=json.load(open(RR));dense=json.load(open(DENSE));assert actual['actor_count']==862 and actual['no_save'] and actual['no_placement'] and rr['status']=='INTERMEDIATE_PUBLIC_SPINE_SAVED_READBACK_PASS';m=runpy.run_path(str(DOC/'fit_chernokorye_intermediate_terrace_massing.py'));intersects=m['intersects'];area=m['poly_area'];box=m['box'];ss=[q['station_m']for q in sp['rows']];tops=rr['actual_top_rows'];oldpolys=[ [v[:2]for v in q] for q in rr['surface_cells']];protected=dense['protected_road_polygons'][len(sp['rows'])-1:]+[z['protected_whole_envelope']for z in dense['groups'][0]['lots']];# All accepted main lots from actual prefit; unrelated protected road polygons already present in dense plan.

def unit(a,b):dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);return dx/L,dy/L,L
def linehit(A,dir,B,C):
 u,v=dir;dx,dy=C[0]-B[0],C[1]-B[1];det=u*dy-v*dx
 if abs(det)<1e-8:return None
 X,Y=B[0]-A[0],B[1]-A[1];s=(X*dy-Y*dx)/det;t=(X*v-Y*u)/det
 return (s,t) if s>=0 and 0<=t<=1 else None
def xyz(P,u,v):
 a,b,c,d=P;weights=(1-u,u-v,v,0)if u>=v else(1-v,0,u,v-u);return tuple(sum(w*p[k]for w,p in zip(weights,P))for k in range(len(P[0])))
UV=((0,0),(1,0),(1,1),(0,1),(.2,.2),(.8,.2),(.5,.5),(.2,.8),(.8,.8))
allroutes=[]
for q,a in zip(p['branches'],actual['rows']):
 assert q['name']==a['name'];A0,B0=q['start_xy'],q['end_xy'];tx,ty,L=unit(A0,B0);N=(-ty,tx);edge=0 if q['side']<0 else 2;ix=bisect.bisect_right(ss,q['station_m'])-1;E=[v[edge]for v in tops];hits=[];entry=(tx,ty);curved=q['name']=='SpineBranchRecon_02'
 if curved:
  # Nominal 55-degree branch fails conservative seam orientation. Start orthogonal to exact old spine side, then a short authored cubic returns to nominal axis before any frontage.
  et=unit(E[ix],E[ix+1])[:2];left=(-et[1],et[0]);entry=left if left[0]*tx+left[1]*ty>0 else(-left[0],-left[1])
 entryN=(-entry[1],entry[0])
 for i in range(ix-3,ix+4):
  h=linehit(A0,entry,E[i],E[i+1]);
  if h:hits.append((h[0],i,h[1]))
 assert len(hits)==1,(q['name'],hits);trim,i,t=hits[0];C=[A0[0]+entry[0]*trim,A0[1]+entry[1]*trim];z0=E[i][2]+t*(E[i+1][2]-E[i][2]);oldT=unit(E[i],E[i+1])[:2];orient=1 if oldT[0]*entryN[0]+oldT[1]*entryN[1]>0 else-1;across=(oldT[0]*orient,oldT[1]*orient);dot=across[0]*entryN[0]+across[1]*entryN[1];assert dot>.85
 # Source mesh side straight in exact XY over seam; use every old boundary break station as a cross row vertex for piecewise exact Z. No old triangle overlap/no source mesh rewrite.
 def edge_z(offs):
  X,Y=C[0]+offs*across[0],C[1]+offs*across[1];cand=[]
  for j in range(i-3,i+4):
   x,y,z=E[j];X0,Y0,Z0=E[j+1];dx,dy=X0-x,Y0-y;d=dx*dx+dy*dy;t=((X-x)*dx+(Y-y)*dy)/d
   if -1e-6<=t<=1+1e-6 and abs((X-x)*dy-(Y-y)*dx)<1e-5:cand.append(z+t*(Z0-z))
  assert cand and max(cand)-min(cand)<1e-5,(q['name'],offs,cand);return cand[0]
 # Allow old spine top samples only for terrain interpolation at the shared boundary; all final cells exact polygons are independently nonoverlapping.
 a1=copy.deepcopy(a)
 for pt in a1['points']:
  if pt['top']and pt['top']['label']=='C1Intermediate_PublicPedestrianSpine':pt['top']=pt['terrain']
 H,G=m['make_grid'](a1)
 def H0(x,y):return H(x,y,False)
 # 3.6m urban foot street (3.2m clear center + .20m stone edging each), within all nominal 3.8m frontages. Try down to 3.2 only if actual physical screen requires.
 fits=[]
 for width in (3.6,3.2):
  try:
   half=width/2;sh=half/dot;fractions=[-1.,-.5,0.,.5,1.]
   for e in E[i-2:i+4]:
    off=(e[0]-C[0])*across[0]+(e[1]-C[1])*across[1];dist=math.hypot(e[0]-C[0]-off*across[0],e[1]-C[1]-off*across[1]);
    if dist<1e-5 and abs(off)<sh-1e-7:fractions.append(off/sh)
   fs=sorted(set(round(f,11)for f in fractions));assert fs[0]==-1 and fs[-1]==1 and 0 in fs;K=fs.index(0.);seamrow=[[C[0]+f*sh*across[0],C[1]+f*sh*across[1],edge_z(f*sh)]for f in fs];seam=[r[:2]for r in seamrow];
   # Guards must not touch the exact proposed opening. Opposite-side rail excluded from overlap by exact geometry, no removal accepted.
   for g in rr['guard_intervals']:
    for X,Y in (g['A'][:2],g['B'][:2]):
     off=(X-C[0])*across[0]+(Y-C[1])*across[1];dist=abs((X-C[0])*across[1]-(Y-C[1])*across[0]);assert not(dist<.12 and abs(off)<=sh+.12),('old guard in proposed seam',q['name'],g)
   if curved:
    # Authored C1-continuous cubic entry, true first tangent normal to existing spine, returns to nominal 55-degree branch axis at station8.0m before house reserve. Exact derivative normals, no weakened seam gate.
    join=8.;J=[A0[0]+tx*join,A0[1]+ty*join];U=[C[0]+entry[0]*2.5,C[1]+entry[1]*2.5];V=[J[0]-tx*2.5,J[1]-ty*2.5];centers=[(C,entry)]
    for j in range(1,6):
     t=j/5;v=1-t;X,Y=[v**3*C[k]+3*v*v*t*U[k]+3*v*t*t*V[k]+t**3*J[k]for k in(0,1)];d=[3*v*v*(U[k]-C[k])+6*v*t*(V[k]-U[k])+3*t*t*(J[k]-V[k])for k in(0,1)];dl=math.hypot(*d);assert dl>1e-6;centers.append(([X,Y],(d[0]/dl,d[1]/dl)))
    n=math.ceil((L-join)/2.5)
    for j in range(1,n+1):v=join+(L-join)*j/n;centers.append(([A0[0]+tx*v,A0[1]+ty*v],(tx,ty)))
   else:
    rem=L-trim;n=math.ceil(rem/2.5);centers=[(C,(tx,ty))]+[([C[0]+tx*rem*j/n,C[1]+ty*rem*j/n],(tx,ty))for j in range(1,n+1)]
   pts=[dict(station_m=0.,center_xy=C,row_xy=seam)];rem=0.
   for j,(XY,T0)in enumerate(centers[1:],1):
    rem+=math.dist(XY,centers[j-1][0]);X,Y=XY;N0=(-T0[1],T0[0]);pts.append(dict(station_m=rem,center_xy=XY,row_xy=[[X+N0[0]*f*half,Y+N0[1]*f*half]for f in fs]))
   groundscreen=[];samples=[];polys=[];bad=[]
   for j,r in enumerate(pts):
    gs=[H0(*X)for X in r['row_xy']];assert all(v is not None for v in gs),('no covered ground/occupied cell',j,r['row_xy']);r['terrain_screen_z']=gs;groundscreen.append(gs)
   for j,(r,s)in enumerate(zip(pts,pts[1:])):
    for k in range(len(fs)-1):
     poly=[r['row_xy'][k],s['row_xy'][k],s['row_xy'][k+1],r['row_xy'][k+1]];cr=[(poly[l][0]-poly[l-1][0])*(poly[(l+1)%4][1]-poly[l][1])-(poly[l][1]-poly[l-1][1])*(poly[(l+1)%4][0]-poly[l][0])for l in range(4)];assert abs(area(poly))>1e-9 and not(min(cr)<-1e-8<max(cr)),('folded side seam row',j,k);assert not any(intersects(poly,v)for v in oldpolys),('old source mesh overlap',j,k);assert not any(intersects(poly,v)for v in protected),('protected current polygon',j,k);polys.append(poly);rec=[]
     for U,VV in UV:
      x,y=xyz(poly,U,VV);g0=H0(x,y);assert g0 is not None,('no free actual branch ground',j,k,x,y);rec.append((U,VV,x,y,g0))
     samples.append((j,k,rec))
   for j,A in enumerate(polys):
    for B in polys[j+1:]:assert not intersects(A,B),('self-overlap branch surface',j)
   ss0=[r['station_m']for r in pts];cross=[[(v[2]-z0)*max(0,1-s/8.)for v in seamrow]for s in ss0];base=[max(g-v for g,v in zip(row,cr))+.025 for row,cr in zip(groundscreen,cross)];base[0]=z0;limit=.18
   for iteration in range(12):
    center=[max(z-limit*abs(v-t)for z,t in zip(base,ss0))for v in ss0];assert center[0]<=z0+1e-6,('fixed exact seam cannot climb actual branch',q['name'],center[0],z0);center[0]=z0;T=[[[x,y,z+cross[j][k]]for k,(x,y)in enumerate(r['row_xy'])]for j,(r,z)in enumerate(zip(pts,center))];fill=[];fail=[]
    for j,k,recs in samples:
     poly=[T[j][k],T[j+1][k],T[j+1][k+1],T[j][k+1]]
     for U,VV,x,y,g0 in recs:
      z=xyz(poly,U,VV)[2];d0=z-g0;fill.append(d0)
      if d0<-.012:
       if j==0:assert U>1e-6,('old exact source edge buried',q['name'],x,y,z,g0);fail.append((1,(-d0+.018)/U))
       else:fail.extend((v,-d0+.018)for v in(j,j+1))
    if not fail:break
    for j,d0 in fail:base[j]=max(base[j],center[j]+d0)
   else:raise AssertionError(('actual branch fit did not converge',q['name']))
   grade=max(abs(v-u)/(b-a)*100 for u,v,a,b in zip(center,center[1:],ss0,ss0[1:]));assert max(fill)<=1.05 and grade<=18.0001,('local fill/grade',q['name'],max(fill),grade)
   for r,t0 in zip(pts,T):r['top_screen_z']=[v[2]for v in t0]
   fits.append(dict(name=q['name'],width_m=width,clear_walkway_m=width-.4,source_main_station_m=q['station_m'],source_side=q['side'],source_edge_indices=[i-2,i+3],source_exact_shared_edge_xyz=seamrow,source_tangent=list(across),outward_branch_tangent=list(entry),nominal_branch_tangent=[tx,ty],perpendicular_curved_entry=curved,trim_from_source_center_m=trim,length_m=rem,rows=pts,fractions=fs,center_index=K,cells_count=len(polys),surface_polygons=polys,max_screen_grade_pct=grade,max_screen_fill_m=max(fill),min_screen_fill_m=min(fill),frontage_axis=[C,B0],source_roof_reserve_halfwidth_m=1.9,traffic_ready=False,source_main_mesh_unmodified=True));break
  except AssertionError as e:print(q['name'],'width',width,'reject',str(e),flush=True)
 if not fits:allroutes.append(dict(name=q['name'],status='NO_SAFE_FIXED_SEAM_PROFILE'));continue
 allroutes.append(fits[0]);print(q['name'],'PASS',width,'trim',trim,'grade',grade,'fill',max(fill),'rows',len(pts),'cross columns',len(fs),flush=True)
assert len(allroutes)==3 and all('rows'in q for q in allroutes),allroutes
out=dict(status='SPINE_BRANCH_STREET_CURRENT_ACTUAL_DATA_PROFILE_NOT_PLACEMENT',actual_survey_sha256=sha(A),branch_recon_sha256=sha(P),spine_actual_readback_sha256=sha(RR),source_map_sha256=actual['map_sha256'],source_actor_count=actual['actor_count'],frame_cm_yaw=actual['frame_cm_yaw'],routes=allroutes,pedestrian_only=True,traffic_ready=False,source_main_unmodified=True,notes=['Three streets terminate at exact existing spine side edge; every existing source boundary break included, no old mesh duplicate/guard removal. Clear center 3.2m + narrow edging where terrain supports.','Source actual1.5m grid, current 862 actors, no cut and localized retaining screen. Fresh exact current per-cell/seam/physical/rail verification mandatory before save, no cart traffic claim.'])
p=DOC/'chernokorye-spine-branch-street-profiles-v2.json';assert not p.exists();p.write_text(json.dumps(out,indent=2),encoding='utf8');print(sha(p))
