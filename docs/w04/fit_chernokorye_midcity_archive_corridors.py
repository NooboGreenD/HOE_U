"""Historical archive Landscape-only screen; not actual present map, no placement. Find walkable/conditional carriage routes and block terrace reserves."""
import json,pathlib,math,heapq,hashlib,itertools
R=pathlib.Path(r'E:\HOE_5\HOE_U');D=R/'docs/w04';SRC=R/'HOE/Saved/Zasevye/castle_grid.json';raw=json.load(open(SRC));frame,grid=raw;assert len(grid)==181 and len(grid[0])==177;sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();G={(-200+i*5,-440+j*5):(r[0]-frame[2])/100 for i,row in enumerate(grid)for j,r in enumerate(row)if r[0]is not None and r[1]and 'Landscape'in r[1]};assert len(G)>20000
# Lower actual Market terminus transformed by distinct pilot frame; nearest archive sample only, not current location proof.
O=(-2337128.629,-856211.793,3671.268);t=math.radians(74.61460876464841);c,s=math.cos(t),math.sin(t);T=math.radians(frame[3]);C,S=math.cos(T),math.sin(T)
def convert(x,y):wx,wy=O[0]+100*(x*c-y*s),O[1]+100*(x*s+y*c);return ((wx-frame[0])*C+(wy-frame[1])*S)/100,(-(wx-frame[0])*S+(wy-frame[1])*C)/100
start=convert(-68,8.5);startgrid=min(G,key=lambda p:math.dist(p,start));end=(35,0);assert end in G;directions=[(5,0),(5,5),(0,5),(-5,5),(-5,0),(-5,-5),(0,-5),(5,-5)]
# Avoid direct unusable cliff if no slope-constrained path. Archive terrain-only step grades; no current built obstruction truth.
def route(A,B,limit,turn=True):
 if A not in G or B not in G:return None
 pq=[];startstate=(A,-1);heapq.heappush(pq,(math.dist(A,B),0,startstate));g={startstate:0};parent={};goal=None
 while pq:
  _,cost,state=heapq.heappop(pq);p,h=state
  if cost!=g.get(state):continue
  if p==B:goal=state;break
  for d,(dx,dy)in enumerate(directions):
   if h!=-1 and turn and min((d-h)%8,(h-d)%8)>1:continue
   q=(p[0]+dx,p[1]+dy)
   if q not in G or not(-180<=q[0]<=620 and -300<=q[1]<=320):continue
   # No cut corner across unknown historical built-actor cells.
   if dx and dy and ((p[0]+dx,p[1])not in G or(p[0],p[1]+dy)not in G):continue
   L=math.hypot(dx,dy);slope=abs(G[q]-G[p])/L
   if slope>limit:continue
   # Penalize crossfall at coarse adjacent 5m perpendicular anchors, avoid huge ledge even if longitudinal grade low.
   nx,ny=-dy,dx;u=(p[0]+nx,p[1]+ny);v=(p[0]-nx,p[1]-ny);cross=abs(G[u]-G[v])/(2*L)if u in G and v in G else .24
   tc=(0 if h==-1 or d==h else .35*L);nc=cost+L*(1+2*slope/limit+max(0,cross-.12)*5)+tc;k=(q,d)
   if nc<g.get(k,1e99):g[k]=nc;parent[k]=state;heapq.heappush(pq,(nc+math.dist(q,B),nc,k))
 if goal is None:return None
 path=[];k=goal
 while True:
  path.append(k[0]);
  if k==startstate:break
  k=parent[k]
 path.reverse();L=sum(math.dist(a,b)for a,b in zip(path,path[1:]));grades=[abs(G[a]-G[b])/math.dist(a,b)*100 for a,b in zip(path,path[1:])];cross=[]
 for a,b in zip(path,path[1:]):
  dx,dy=b[0]-a[0],b[1]-a[1];u=(a[0]-dy,a[1]+dx);v=(a[0]+dy,a[1]-dx)
  if u in G and v in G:cross.append(abs(G[u]-G[v])/(2*math.dist(a,b))*100)
 bends=sum(1 for a,b,c in zip(path,path[1:],path[2:])if(b[0]-a[0],b[1]-a[1])!=(c[0]-b[0],c[1]-b[1]));return dict(points=[[x,y,G[(x,y)]]for x,y in path],length_m=L,max_grade_pct=max(grades),elevation_gain_m=G[B]-G[A],max_crossfall_screen_pct=max(cross,default=None),bend_count=bends,archive_only=True)
# Terraces nominated by wall agent, measured archive Landscape neighborhoods. No fabricated density or road connections.
way=[startgrid,(450,145),(385,135),(340,140),(175,140),(140,90),(35,0)];candidates={}
for lim in(.12,.15,.18):
 q=route(startgrid,end,lim);candidates[f'direct_{int(lim*100)}pct']=q;print('direct',lim,None if q is None else(q['length_m'],q['max_grade_pct'],q['max_crossfall_screen_pct'],q['bend_count']))
# Multiple terrace links, higher cliff final can be a separately engineered stepped pedestrian ascent/lift if grade path impossible.
links=[]
for A,B in zip(way,way[1:]):
 a=min(G,key=lambda p:math.dist(p,A));b=min(G,key=lambda p:math.dist(p,B));q=route(a,b,.12);target=.12
 if q is None:q=route(a,b,.18);target=.18
 links.append(dict(from_xy=a,to_xy=b,route=q,slope_limit_pct=target*100,pedestrian_only=target>.12 or q is None));print(a,b,None if q is None else(q['length_m'],q['max_grade_pct'],q['max_crossfall_screen_pct']))
rects=[('Lower_market_transition',440,465,130,165),('Mid_lower_terrace',375,400,120,150),('Mid_craft_terrace',330,355,125,155),('Mid_civic_terrace',295,340,-80,-45),('Upper_foothill_terrace',150,195,120,160)];terraces=[]
for id,x0,x1,y0,y1 in rects:
 vals=[G[(x,y)]for x in range(x0,x1+1,5)for y in range(y0,y1+1,5)if(x,y)in G];count=(1+(x1-x0)//5)*(1+(y1-y0)//5);terraces.append(dict(id=id,bounds=[x0,y0,x1,y1],actual_archive_landscape_count=len(vals),unknown_cells=count-len(vals),z_range=[min(vals),max(vals)]if vals else None,relief_m=max(vals)-min(vals)if vals else None,stage='fresh actual ground/top survey required; no parcel placement'))
out=dict(status='ARCHIVE_LANDSCAPE_ONLY_CORRIDOR_SCREEN_NOT_CURRENT_MAP',archive_sha256=sha(SRC),frame=frame,lower_market_actual_to_upper_local_xy=start,archive_start=startgrid,archive_goal=end,terrain_samples=len(G),routes=candidates,terrace_links=links,terrace_reserves=terraces,limits=['Only historical Landscape/StreamingProxy hits; old actor cells treated unknown. Current real candidate survey and exact current geometry/rail/wall clearance required.','5m grid, coarse turn constraint ≤45° per node; actual 10–14m bend radius, cut/fill, road width and proper terraces need detailed design. Do not spawn this route.','Original direct x60→80 cliff severe, upper gate connection may need dedicated hillside stairs/lift or contour switchback. Protect freight route, city existing 37 lower homes and upper wall.'])
p=D/'chernokorye-midcity-archive-corridor-screen.json';assert not p.exists();p.write_text(json.dumps(out,indent=2),encoding='utf8');print(sha(p),start,startgrid,len(G))
