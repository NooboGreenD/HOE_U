"""Actual-survey-derived continuous pedestrian spine integrating four MAIN15 alleys, exact freight avoidance, no cart/final cliff claim."""
import json,pathlib,math,hashlib,bisect,itertools,runpy
R=pathlib.Path(r'E:\HOE_5\HOE_U');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();A=D/'ActualCorridor-20261230_042927.json';F=D/'intermediate_terrace_actual_prefit.json';assert sha(A)=='0DAD392A706B19381E87DA596C97E645B5D9BA5867C932CDD4CB104283D8B3FC'and sha(F)=='47B1F970B2BD0434DEB870DD427071511C1B4069675B0D1BAF5AACE85EF95587';a=json.load(open(A));f=json.load(open(F));m=runpy.run_path(str(DOC/'fit_chernokorye_intermediate_terrace_massing.py'));intersects=m['intersects'];clip=m['clip'];area=m['poly_area'];box=m['box'];rr={q['name']:q for q in a['rows']if 'route_kind'in q};roof=[(q['id'],q['roof_polygon_upper_local'])for g in f['groups']for q in g['lots']];freight=[v for n in ('Historical_ore','Historical_supply')for v in m['path_polys'](rr[n]['control_points'],16.)]
P=[]
for q in f['road_profiles'][:2]:v=[[x['x'],x['y']]for x in q['actual_cross_sections']if x['offset_m']==0];P+=v if not P else v[1:]
assert P[-1]==[175,140];P += [[170,135],[165,130],[165,125],[160,120],[155,115],[150,110],[150,105],[150,100],[150,95],[145,90],[140,90]] # actual broad terrain alternate avoids ore corridor
parts={g['name']:g['road']['points']for g in f['groups']if g['lots']and g.get('road')};repl=[(4,7,[v[:2]for v in reversed(parts['LowerMarketUpper_Terrace'])],'LowerMarketUpper_Terrace'),(18,22,[v[:2]for v in reversed(parts['MiddleLeftTrade_Terrace'])],'MiddleLeftTrade_Terrace'),(29,31,[v[:2]for v in reversed(parts['MiddleLeftFreight_Terrace'])if v[0]>=340]+[[340,140]],'MiddleLeftFreight_Terrace'),(92,99,[v[:2]for v in reversed(parts['UpperLeftShelf_Terrace'])],'UpperLeftShelf_Terrace')]
Q=[];W=[];owner=[];cur=0
for lo,hi,v,name in repl:Q+=P[cur:lo]+v;W += [2.4]*(lo-cur)+[3.2]*len(v);owner+=['main']*(lo-cur)+[name]*len(v);cur=hi+1
Q+=P[cur:];W += [2.4]*(len(P)-cur);owner+=['main']*(len(P)-cur);Q[0]=[470.07961761038865,155.82307594034185];assert len(Q)==len(W)==len(owner)
# Compress straight collinear segments only when width/owner identical, then sample straight spans at <=3m, never tiny folded miter rows.
def unit(a,b):dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);assert L>1e-8;return dx/L,dy/L,L
keep=[0]
for i in range(1,len(Q)-1):
 u=unit(Q[i-1],Q[i]);v=unit(Q[i],Q[i+1]);angle=math.acos(max(-1,min(1,u[0]*v[0]+u[1]*v[1])))
 if angle>1e-6 or W[i-1]!=W[i]or W[i]!=W[i+1]or owner[i-1]!=owner[i]or owner[i]!=owner[i+1]:keep.append(i)
keep.append(len(Q)-1);Q=[Q[i]for i in keep];W=[W[i]for i in keep];owner=[owner[i]for i in keep];pts=[]
for i,(a0,b0)in enumerate(zip(Q,Q[1:])):
 _,_,L=unit(a0,b0);n=max(1,math.ceil(L/3.));
 # preserve >=~1.5m interior spacing to avoid folding miter corners
 if L/n<1.6 and n>1:n-=1
 for j in range(n):t=j/n;pts.append(dict(xy=[(1-t)*a+t*b for a,b in zip(a0,b0)],width=(1-t)*W[i]+t*W[i+1],owner=owner[i]if t<.5 else owner[i+1]))
pts.append(dict(xy=Q[-1],width=W[-1],owner=owner[-1]));
# Actual ground approximation: dense measured shelf/market grid where possible, broad current 5m grid, then actual sampled route strip outside broad bounds.
boxes=[q for q in a['rows']if 'bounds'in q and not q['name'].startswith('Industrial')];boxes.sort(key=lambda q:(q['bounds'][1]-q['bounds'][0])*(q['bounds'][3]-q['bounds'][2]));grids=[(q,m['make_grid'](q)[0])for q in boxes];roadrows=[]
for rr0 in f['road_profiles'][:2]:
 d={}
 for q in rr0['actual_cross_sections']:d.setdefault(q['station_m'],[]).append(q)
 seq=[sorted(v,key=lambda p:p['offset_m'])for _,v in sorted(d.items())];
 for l,r0 in zip(seq,seq[1:]):roadrows.append((l,r0))
def ground(x,y):
 for q,H in grids:
  x0,x1,y0,y1=q['bounds'];
  if x0-1e-6<=x<=x1+1e-6 and y0-1e-6<=y<=y1+1e-6:
   v=H(x,y,True)
   if v is not None:return v
 best=None
 for A,B in roadrows:
  a,b=A[2]['center'],B[2]['center'];dx,dy,L=unit(a,b);u=max(0,min(1,((x-a[0])*dx+(y-a[1])*dy)/L));cx,cy=a[0]+u*(b[0]-a[0]),a[1]+u*(b[1]-a[1]);dis=math.hypot(x-cx,y-cy);v=(x-cx)*(-dy)+(y-cy)*dx
  if dis>6.05:continue
  q=[(1-u)*a['terrain']['z']+u*b['terrain']['z']for a,b in zip(A,B)];offs=[a['offset_m']for a in A];i=max(0,min(len(offs)-2,bisect.bisect_right(offs,v)-1));t=(v-offs[i])/(offs[i+1]-offs[i]);z=(1-t)*q[i]+t*q[i+1]
  if best is None or dis<best[0]:best=(dis,z)
 return best[1]if best else None
# Miter cross rows, width variable. Exact terminal orientation derived from native Market source frame transform.
rows=[];station=0.;source_tangent=(-.9957504035778648,-.09209291933260594)
for i,q in enumerate(pts):
 xy=q['xy'];half=q['width']/2
 if i:station+=math.dist(xy,pts[i-1]['xy'])
 if i==0:normal=(-source_tangent[1],source_tangent[0]);scale=1.
 elif i==len(pts)-1:t=unit(pts[i-1]['xy'],xy);normal=(-t[1],t[0]);scale=1.
 else:
  a0=unit(pts[i-1]['xy'],xy);b0=unit(xy,pts[i+1]['xy']);na=(-a0[1],a0[0]);nb=(-b0[1],b0[0]);n=[na[k]+nb[k]for k in(0,1)];L=math.hypot(*n);assert L>.25;normal=(n[0]/L,n[1]/L);scale=1/(normal[0]*nb[0]+normal[1]*nb[1]);assert scale<=1.5+1e-8,(i,xy,scale)
 row=[[xy[0]+normal[0]*half*scale*o,xy[1]+normal[1]*half*scale*o]for o in(-1,0,1)];g=[ground(*v)for v in row];assert all(v is not None for v in g),('no actual terrain near authored route',i,row);rows.append(dict(station_m=station,center_xy=xy,width_m=q['width'],owner=q['owner'],normal=list(normal),miter_scale=scale,row_xy=row,terrain_screen_z=g))
# Exact profile majorant from actual terrain screens, global transverse zero pedestrian path. Actual UE preflight recomputes actual row terrain and source end Z.
base=[max(q['terrain_screen_z'])+.04 for q in rows];S0=[q['station_m']for q in rows];limit=.18;center=[max(z-limit*abs(v-t)for z,t in zip(base,S0))for v in S0];# first center preliminary old Market native datum screen, actual seam replaces on preflight
marketrow=json.load(open(DOC/'chernokorye-lower-street-network-v3.json'))['roads']['Market']['rows'][-1];estimate=(3671.268-a['frame_cm_yaw'][2])/100+marketrow['center'];
for q,z in zip(rows,center):q['center_screen_z']=z;q['surface_screen_z']=[z,z,z];q['fill_screen_m']=[z-v for v in q['terrain_screen_z']]
polys=[];bad=[]
for i,(a0,b0)in enumerate(zip(rows,rows[1:])):
 for k in(0,1):
  poly=[a0['row_xy'][k],b0['row_xy'][k],b0['row_xy'][k+1],a0['row_xy'][k+1]];cr=[(poly[j][0]-poly[j-1][0])*(poly[(j+1)%4][1]-poly[j][1])-(poly[j][1]-poly[j-1][1])*(poly[(j+1)%4][0]-poly[j][0])for j in range(4)];assert abs(area(poly))>1e-8 and not(min(cr)<-1e-8<max(cr)),('folded miter',i,poly);polys.append((i,k,poly));bad +=[(i,'roof',id)for id,p in roof if intersects(poly,p)]+[(i,'freight',j)for j,p in enumerate(freight)if intersects(poly,p)]
assert not bad,bad
# No positive area self-overlap among any authored cells, exact miter shares boundary.
for i,(ii,kk,A0)in enumerate(polys):
 for jj,ll,B0 in polys[i+1:]:assert not intersects(A0,B0),(ii,kk,jj,ll)
# Group boundaries/branch spur reserve — main route uses full Lower/Trade/Upper alleys, Freight only eastern portion (remaining short west spur later).
res=dict(status='ACTUAL_DATA_INTERMEDIATE_PUBLIC_SPINE_OFFLINE_PLAN_NO_PLACEMENT',actual_survey_sha256=sha(A),terrace_prefit_sha256=sha(F),frame_cm_yaw=a['frame_cm_yaw'],route_length_m=rows[-1]['station_m'],rows=rows,cells_count=len(polys),max_screen_fill_m=max(v for q in rows for v in q['fill_screen_m']),max_screen_grade_pct=max(abs(a['center_screen_z']-b['center_screen_z'])/(b['station_m']-a['station_m'])*100 for a,b in zip(rows,rows[1:])),west_market_terminal=dict(lower_xy=marketrow['p'],upper_xy=Q[0],source_tangent=source_tangent,estimated_center_z=estimate,actual_source_actor='C1WestT_Market',require_actual_end_inward_outward_rays=True),main_terrace_groups=[x[3]for x in repl],freight_west_spur_reserved=[(340,140),(333.5,140)],pedestrian_only=True,traffic_ready=False,cliff_transfer_not_built=True,notes=['Actual 2.4m terrain-supported path, widens to 3.2m through four main terrace alleys integrated in one route (not duplicate pads). Alternative last 67m bypasses freight buffer.','First external Market seam is estimated only until actual native end rays; actual preflight must refit all vertex ground/datum and ensure no cuts/overfill. Upper cliff final transfer not included.','Sharp turns are pedestrian miter plazas, not cart radii. All actual cap/guard/seam tests required before save. Main route only; detached garden/civic shelf paths remain future.'])
Pout=DOC/'chernokorye-intermediate-public-spine-v1.json';assert not Pout.exists();Pout.write_text(json.dumps(res,indent=2),encoding='utf8');print(sha(Pout),'rows',len(rows),'cells',len(polys),'length',res['route_length_m'],'fill',res['max_screen_fill_m'],'start estimate',estimate,'profile',center[0])
