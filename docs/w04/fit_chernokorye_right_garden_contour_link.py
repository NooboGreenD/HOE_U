"""Measured 454-map corridor -> conditional right garden pedestrian route search. No placement. Exact later live preflight mandatory."""
import json,pathlib,math,hashlib,heapq,runpy,itertools,bisect,functools,collections
R=pathlib.Path(r'E:/HOE_5/HOE_U');D=pathlib.Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();A=D/'ActualCorridor-20261230_042927.json';F=D/'intermediate_terrace_actual_prefit.json';G=DOC/'chernokorye-lower-garden-arrival-v1.json';P=DOC/'chernokorye-intermediate-public-spine-v1.json';assert sha(A)=='0DAD392A706B19381E87DA596C97E645B5D9BA5867C932CDD4CB104283D8B3FC' and sha(F)=='47B1F970B2BD0434DEB870DD427071511C1B4069675B0D1BAF5AACE85EF95587' and sha(G)=='A4DE65900F09BA10AA340D4A2EF7C9B82B11D9568B1F7B27485535A313B6A064' # verify actual hash before running; do not silently bypass

assert sha(P)=='9C1662973B41DB006F4A1EE81EA075EE6DFBCBD9D47EF9A3BD5FC7A4D6737C5B';a=json.load(open(A));f=json.load(open(F));g=json.load(open(G));sp=json.load(open(P));m=runpy.run_path(str(DOC/'fit_chernokorye_intermediate_terrace_massing.py'));intersects=m['intersects'];box=m['box'];rect=m['rect'];width=2.4
C1=a['frame_cm_yaw'];LOW=(-2337128.629,-856211.793,3671.268,74.61460876464841);ta,tb=map(math.radians,(LOW[3],C1[3]));ca,sa,cb,sb=math.cos(ta),math.sin(ta),math.cos(tb),math.sin(tb)
def trans(p):x,y=p[:2];X=(LOW[0]+100*(x*ca-y*sa)-C1[0])/100;Y=(LOW[1]+100*(x*sa+y*ca)-C1[1])/100;return [X*cb+Y*sb,-X*sb+Y*cb]+([(LOW[2]-C1[2])/100+p[2]]if len(p)>2 else [])
S=tuple(trans(g['upper_path_end_xy']));arr=tuple(trans(g['lower_arrival_xy']));GG=next(q for q in f['groups']if q['name']=='MiddleRightGarden_Terrace');T=tuple(GG['road']['points'][-1][:2]);U=tuple(GG['road']['points'][0][:2]);ree={q['name']:q for q in a['rows']if 'route_kind'in q};freight=[v for n in ('Historical_ore','Historical_supply')for v in m['path_polys'](ree[n]['control_points'],16.)];roof=[q['roof_polygon_upper_local']for group in f['groups']for q in group['lots']];# Preserve native source alleys and main spine outside intended endpoints. Garden alley excluded because endpoint join is explicit and full route uses existing pad, no independently overlapping geometry.
other_alleys=[q['road']['polygon']for q in f['groups']if q['lots']and q['name']!='MiddleRightGarden_Terrace'];spine=[ [rows[k]['row_xy'][0],rows[k+1]['row_xy'][0],rows[k+1]['row_xy'][-1],rows[k]['row_xy'][-1]]for rows in [sp['rows']]for k in range(len(rows)-1)];obstacles=roof+freight+other_alleys+spine;bb=[box(p)for p in obstacles]
# Covered live terrain sampled in previous actual candidate, including actual top occupancy. Densest box wins; cannot bypass occupied dense grid using broader interpolation.
boxes=[q for q in a['rows']if 'bounds'in q and not q['name'].startswith('Industrial')];boxes.sort(key=lambda q:(q['bounds'][1]-q['bounds'][0])*(q['bounds'][3]-q['bounds'][2]));grids=[(q,m['make_grid'](q)[0])for q in boxes]
@functools.lru_cache(maxsize=200000)
def getz(x,y):
 for q,H in grids:
  x0,x1,y0,y1=q['bounds'];
  if x0-1e-6<=x<=x1+1e-6 and y0-1e-6<=y<=y1+1e-6:return H(x,y,False)
 return None

def clr(poly):
 p=box(poly)
 for o,b in zip(obstacles,bb):
  if p[2]<=b[0]or b[2]<=p[0]or p[3]<=b[1]or b[3]<=p[1]:continue
  if intersects(poly,o):return False
 return True

def profile(A,B,limit=.18):
 L=math.dist(A,B)
 if L<1e-6:return None
 dx,dy=(B[0]-A[0])/L,(B[1]-A[1])/L;nx,ny=-dy,dx;P=[(A[0]-nx*width/2,A[1]-ny*width/2),(B[0]-nx*width/2,B[1]-ny*width/2),(B[0]+nx*width/2,B[1]+ny*width/2),(A[0]+nx*width/2,A[1]+ny*width/2)];
 if not clr(P):return None
 N=max(1,math.ceil(L/2.5));r=[]
 for i in range(N+1):
  t=i/N;x,y=A[0]+t*(B[0]-A[0]),A[1]+t*(B[1]-A[1]);vals=[getz(round(x+nx*v,6),round(y+ny*v,6))for v in(-width/2,0,width/2)]
  if any(v is None for v in vals):return None
  Z=max(vals)+.035;fill=Z-min(vals)
  if fill>1.0:return None
  r.append([x,y,Z,fill,vals[1]])
 if max(abs(x[2]-y[2])/(L/N)for x,y in zip(r,r[1:]))>limit+1e-8:return None
 return r

def seek(start,end,step=5.,limit=.18,margin=55.):
 # Grid with exact endpoint connectors; all edge samples are actual-data cross sections, not straight-line guesses. 8/16 neighbor directions, retain terrain grade cap.
 x0=max(42.,min(start[0],end[0])-margin);x1=min(548.,max(start[0],end[0])+margin);y0=max(-113.,min(start[1],end[1])-margin);y1=min(175.,max(start[1],end[1])+margin)
 X0=math.ceil(x0/step);X1=math.floor(x1/step);Y0=math.ceil(y0/step);Y1=math.floor(y1/step);adj=[(i,j)for i,j in itertools.product(range(-2,3),repeat=2)if(i or j)and math.gcd(abs(i),abs(j))==1 and max(abs(i),abs(j))<=2];nodes={(i*step,j*step)for i in range(X0,X1+1)for j in range(Y0,Y1+1)if getz(i*step,j*step)is not None};nodes.add(start);nodes.add(end)
 near=lambda p:[q for q in nodes if q!=p and math.dist(q,p)<=step*2.7]
 starts=near(start);ends=set(near(end));heap=[(math.dist(start,end),0.,start)];dist={start:0.};last={};visited=0;edgerecs={};endpoint_only=[]
 while heap:
  _,cost,p=heapq.heappop(heap)
  if cost!=dist[p]:continue
  visited+=1
  if p==end:break
  nxt=starts if p==start else [(p[0]+dx*step,p[1]+dy*step)for dx,dy in adj if(p[0]+dx*step,p[1]+dy*step)in nodes]+([end]if p in ends else [])
  for q in nxt:
   if q==start:continue
   rr=profile(p,q,limit)
   if not rr:continue
   L=math.dist(p,q);F=max(x[3]for x in rr);slope=max(abs(x[2]-y[2])/math.dist(x[:2],y[:2])for x,y in zip(rr,rr[1:]));v=cost+L*(1+.4*F+.55*(slope/limit)**2)
   if v<dist.get(q,math.inf):dist[q]=v;last[q]=p;edgerecs[(p,q)]=rr;heapq.heappush(heap,(v+math.dist(q,end),v,q))
 if end not in dist:return dict(found=False,visited=visited,grid_step_m=step,grade_limit_pct=limit*100,bounds=[x0,x1,y0,y1],reachable_nearest=min((math.dist(p,end),p)for p in dist))
 route=[end]
 while route[-1]!=start:route.append(last[route[-1]])
 route.reverse();# deterministic line-of-sight simplification where full profile remains <=limit and no overlap.
 simplified=[route[0]];i=0
 while i<len(route)-1:
  j=len(route)-1
  while j>i+1 and not profile(route[i],route[j],limit):j-=1
  simplified.append(route[j]);i=j
 rows=[]
 for p,q in zip(simplified,simplified[1:]):rr=profile(p,q,limit);rows+=rr if not rows else rr[1:]
 return dict(found=True,visited=visited,grid_step_m=step,grade_limit_pct=limit*100,bounds=[x0,x1,y0,y1],control_points=simplified,terrain_screen_rows=rows,length_m=sum(math.dist(p,q)for p,q in zip(simplified,simplified[1:])),max_screen_fill_m=max(x[3]for x in rows),max_screen_grade_pct=max(abs(x[2]-y[2])/math.dist(x[:2],y[:2])*100 for x,y in zip(rows,rows[1:])),reachable_nearest=[0.,end])
# At garden terminal accepted pad, incoming route should approach exact endpoint along its axis, without crossing reserved house roofs. Exact tangent lead-in mandatory, can reserve separately surveyed connector at either end.
# Lower path exits south in lower frame. Its outward native edge is y=-84.8, x=45.2; upper-space tangent dT=(-sin(a-b),-cos(a-b)); extend 3m before free contour search.
startlead=tuple(trans((45.2,-87.8)));goal_lead=(T[0]+3/math.sqrt(2),T[1]+3/math.sqrt(2));endlead=(U[0]-3/math.sqrt(2),U[1]-3/math.sqrt(2));print('terminals',S,startlead,T,goal_lead,U,endlead,flush=True)
# The start outward 3m crosses actual existing garden edge, broad grid pre-survey predates garden geometry. Live source must independently re-read exact edge; screening remains conditional.
res=[]
for n,aa,bb0 in [('LowerGarden_to_GardenShelfNE',startlead,goal_lead),('GardenShelfSW_to_UpperRightShelf',endlead,(120.,-55.)),('UpperRightShelf_to_TrainingReserve', (120.,-55.),(95.,-65.))]:
 print('search',n,flush=True);q=seek(aa,bb0,5.,.18);q['name']=n;q['start']=aa;q['end']=bb0
 if not q['found']:
  # Secondary stepped route SCREEN only, <=30% longitudinal geometry, requires real stair design/tread and landing later. Not declared traversable.
  print('graded failed',q,flush=True);st=seek(aa,bb0,5.,.30);st['requires_explicit_stepped_terrace']=True;q['stepped_screen']=st
 res.append(q);print(n,q['found'],q.get('length_m'),q.get('max_screen_grade_pct'),q.get('max_screen_fill_m'),q.get('stepped_screen',{}).get('found'),flush=True)
out=dict(status='ACTUAL_DATA_RIGHT_GARDEN_ROUTE_SCREEN_NOT_BUILD_APPROVED',source_actual_sha256=sha(A),terrace_prefit_sha256=sha(F),garden_source_sha256=sha(G),spine_sha256=sha(P),frame_cm_yaw=C1,lower_garden_arrival=arr,lower_garden_source_terminal=S,lower_garden_outward_lead=startlead,detached_garden_entrance=T,detached_garden_exit=U,detached_garden_NE_lead=goal_lead,detached_garden_SW_lead=endlead,detached_garden_alley=GG['road'],routes=res,pedestrian_only=True,traffic_ready=False,requires_current_actual_dense_survey=True,notes=['Actual 5m broad terrain and denser 2.5m shelves only, sampled interpolations not exact current physical path. All existing + planned whole roof footprints and 16m reserved historical ore/supply protected. Exact current lower street/garden/rail/upper structures and seam geometry must re-survey.','Lower Garden V2 not assumed saved; tie to actual source geometry only after independent readback. GardenShelf detached six houses planned but not assumed built, use existing pad if actual saved, no duplicate surfaces.','Stepped alternatives are only screening, exact <=.17m riser / >=.30m tread and level landings, localized retaining, no unsafe freeform path. No final training/upper-gate claim.'])
Pout=D/'chernokorye-right-garden-contour-screen-v1.json';assert not Pout.exists();Pout.write_text(json.dumps(out,indent=2),encoding='utf8');print(sha(Pout))
