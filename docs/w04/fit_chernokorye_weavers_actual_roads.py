"""Fit four coupled Weavers street ribbons from fresh actual dense survey, exact old right contour seam and shared internal edges. Offline no placement."""
import json,math,hashlib,os,bisect,collections,functools
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
P=DOC/'chernokorye-weavers-district-reserve-south-v3.json';RR=D/'right_garden_contour_v1_saved_readback.json';S=D/'weavers_district_actual_survey.json';assert sha(P)=='398F971FFE604A586C17B4563ED087A1E171A7E8F1AFDCB2F6407F43C7BDE18D'and sha(RR)=='CA3DAC1F77D976A3E6D2BD97F398C98F3D3CCC780CE03F1D223DE12926A3112A'and sha(S)==os.environ['HOE_C1_WEAVERS_ACTUAL_SURVEY_SHA'].upper();p,rr,s=map(read,(P,RR,S));assert s['status']=='READONLY_CURRENT_WEAVERS_DISTRICT_SURVEY_NO_PLACEMENT'and s['source_district_reserve_sha256']==sha(P)and s['source_right_contour_readback_sha256']==sha(RR)and s['no_save']and s['no_placement']and len(s['road_exact_reprobe'])==4 and p['frame_cm_yaw']==s['frame_cm_yaw'];frame=s['frame_cm_yaw'];road_label='C1RightGarden_ConnectedPedestrianContour'
# Union aligned 1m windows; every sample must agree. Interpolate only inside actual measured cells, refuse occupied source except intentional old seam.
G={}
for row in s['rows']:
 for z in row['points']:
  key=(round(z['x'],6),round(z['y'],6));assert key not in G or G[key]==z;G[key]=z
@functools.lru_cache(maxsize=200000)
def ground(x,y,allow_seam=False):
 i,j=math.floor(x),math.floor(y);t,u=x-i,y-j;vs=[]
 for X,Y in((i,j),(i+1,j),(i+1,j+1),(i,j+1)):
  q=G.get((X,Y));assert q,('unmeasured actual road geometry',x,y,X,Y);g,gc,top,tc=q['terrain'],q['terrain_complex'],q['top'],q['top_complex'];assert g and gc and top and tc and abs(g['z']-gc['z'])<=.035,('actual terrain missing/mismatch',x,y)
  for hit in(top,tc):assert hit['label']==g['label']or abs(hit['z']-g['z'])<.025 or(allow_seam and hit['label']==road_label),('actual occupied road cell',x,y,hit)
  vs.append(g['z'])
 return sum(w*z for w,z in zip(((1-t)*(1-u),t*(1-u),t*u,(1-t)*u),vs))
def unit(A,B):x,y=B[0]-A[0],B[1]-A[1];L=math.hypot(x,y);assert L>1e-10;return x/L,y/L,L
def lerp(A,B,t):return [a+t*(b-a)for a,b in zip(A,B)]
def polygon_area(P):return sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(P,P[1:]+P[:1]))/2
def quad_valid(P):
 v=[(P[j][0]-P[j-1][0])*(P[(j+1)%4][1]-P[j][1])-(P[j][1]-P[j-1][1])*(P[(j+1)%4][0]-P[j][0])for j in range(4)];return abs(polygon_area(P))>1e-6 and not(min(v)<-1e-8<max(v))
def xyz(P,u,v):
 w=(1-u,u-v,v,0)if u>=v else(1-v,0,u,v-u);return tuple(sum(a*b[k]for a,b in zip(w,P))for k in range(len(P[0])))
UV=((0,0),(1,0),(1,1),(0,1),(.2,.2),(.8,.2),(.5,.5),(.2,.8),(.8,.8))
# Exact old northern side edge, sampled by its own arc length, including every source break and full center.
oldtops=rr['actual_top_rows'];oldedge=[max((q[0],q[-1]),key=lambda v:v[1])for q in oldtops];olds=[0.]
for A,B in zip(oldedge,oldedge[1:]):olds.append(olds[-1]+math.dist(A[:2],B[:2]))
def source_seam(route):
 C=route['source_exact_edge_xyz'];best=None
 for j,(A,B)in enumerate(zip(oldedge,oldedge[1:])):
  tx,ty,L=unit(A,B);t=max(0.,min(1.,((C[0]-A[0])*tx+(C[1]-A[1])*ty)/L));Q=lerp(A,B,t);d=math.dist(C[:2],Q[:2]);
  if best is None or d<best[0]:best=(d,j,t,Q)
 d,j,t,Q=best;assert d<1e-5 and abs(Q[2]-C[2])<1e-5;center=olds[j]+t*(olds[j+1]-olds[j]);half=route['width_m']/2;start,end=center-half,center+half;assert 0<start<center<end<olds[-1]
 def at(s):
  k=max(0,min(len(olds)-2,bisect.bisect_right(olds,s)-1));return lerp(oldedge[k],oldedge[k+1],(s-olds[k])/(olds[k+1]-olds[k]))
 pos=sorted({start,center,end,*[x for x in olds if start<x<end],center-half/2,center+half/2});edge=[at(q)for q in pos];fs=[(q-center)/half for q in pos];tx,ty,L=unit(route['points'][0],route['points'][1]);nx,ny=-ty,tx
 if (edge[-1][0]-edge[0][0])*nx+(edge[-1][1]-edge[0][1])*ny<0:edge=edge[::-1];fs=[-q for q in fs[::-1]]
 assert abs(fs[0]+1)<1e-8 and abs(fs[-1]-1)<1e-8 and 0. in fs;return edge,fs
# Profile fitter with optional exact fixed end seams. Every 1.5m row and source node is retained, no excavation, local fill <=1.3m.
def fit(name,xy,ss,fs,first,last=None,cross=None):
 K=min(range(len(fs)),key=lambda j:abs(fs[j]));assert abs(fs[K])<1e-8;N=len(xy);fixed={0:first[K][2]};
 if last is not None:fixed[N-1]=last[K][2]
 if cross is None:
  c0=[z[2]-first[K][2]for z in first];c1=[z[2]-last[K][2]for z in last]if last is not None else[0.]*len(fs);cross=[[(a*max(0.,1-t/8.)+b*max(0.,1-(ss[-1]-t)/8.))for a,b in zip(c0,c1)]for t in ss]
 req=[max(ground(*v,allow_seam=(i==0 and name.startswith('WeaversSouthSpine')))-cross[i][k]for k,v in enumerate(row))+.025 for i,row in enumerate(xy)]
 for i,v in fixed.items():req[i]=v
 sam=[]
 for i in range(N-1):
  for k in range(len(fs)-1):
   poly=[xy[i][k],xy[i+1][k],xy[i+1][k+1],xy[i][k+1]];assert quad_valid(poly),('folded street cell',name,i,k,poly);cs=[]
   for U,V in UV:
    x,y=xyz(poly,U,V);g=ground(x,y,allow_seam=(i==0 and name.startswith('WeaversSouthSpine')));cs.append((U,V,g))
   sam.append((i,k,cs))
 limit=.18 if name.endswith('Alley')else .15
 for iteration in range(20):
  z=[max(r-limit*abs(v-t)for r,t in zip(req,ss))for v in ss]
  for i,val in fixed.items():assert z[i]<=val+1e-7,('fixed exact seam infeasible',name,i,z[i],val);z[i]=val
  tops=[[[x,y,z0+c]for (x,y),c in zip(row,cc)]for row,z0,cc in zip(xy,z,cross)];assert all(math.dist(a,b)<1e-6 for a,b in zip(tops[0],first));
  if last is not None:assert all(math.dist(a,b)<1e-6 for a,b in zip(tops[-1],last))
  cells=[];fills=[];fail=[]
  for i,k,recs in sam:
   P=[tops[i][k],tops[i+1][k],tops[i+1][k+1],tops[i][k+1]];cells.append(dict(row=i,column=k,vertices=P,bottom=min([q[2]for q in recs]+[v[2]for v in P])-.12))
   for U,V,g in recs:
    vv=xyz(P,U,V);d=vv[2]-g;fills.append(d)
    if d<-.012:
     if i in fixed and i+1 in fixed:raise AssertionError(('fixed joint buried',name,i,k,d))
     elif i in fixed:assert U>1e-5;fail.append((i+1,(-d+.018)/U))
     elif i+1 in fixed:assert U<1-1e-5;fail.append((i,(-d+.018)/(1-U)))
     else:fail.extend((j,-d+.018)for j in(i,i+1))
  if not fail:break
  for j,d in fail:req[j]=max(req[j],z[j]+d)
 else:raise AssertionError(('street convergence',name))
 grade=max(abs(v-u)/(b-a)*100 for u,v,a,b in zip(z,z[1:],ss,ss[1:]));assert grade<=limit*100+1e-5 and max(fills)<=1.30 and min(fills)>=-.012,('street grade/fill',name,grade,min(fills),max(fills));return dict(name=name,rows=[{'station_m':st,'row_xy':row,'top_screen_z':[v[2]for v in top]}for st,row,top in zip(ss,xy,tops)],actual_top_rows=tops,center_index=K,fractions=fs,cells=cells,max_grade_pct=grade,max_fill_m=max(fills),min_fill_m=min(fills),length_m=ss[-1])
# Forced spine rows at crosslink seam endpoints. The terminal spine extends only to y78.2, inside surveyed envelope, forming proper L not a half junction.
spines=[];seam_y=(38.4,40.,41.6,73.8,76.,78.2)
for route in p['roads'][:2]:
 edge,fs=source_seam(route);P0=route['points'];pts=[v[:2]for v in P0]+[[P0[-1][0],78.2]];# final y76 node retained
 arc=[0.]
 for A,B in zip(pts,pts[1:]):arc.append(arc[-1]+math.dist(A,B))
 rows=[];station=[];seam_indices={};forced={0.,*arc}
 for j,(A,B)in enumerate(zip(pts,pts[1:])):
  L=arc[j+1]-arc[j];forced.update(arc[j]+L*k/max(1,math.ceil(L/1.5))for k in range(max(1,math.ceil(L/1.5))+1))
  for y in seam_y:
   if A[1]<=y<=B[1]and B[1]>A[1]:forced.add(arc[j]+L*(y-A[1])/(B[1]-A[1]))
 ss0=[]
 for t in sorted(forced):
  if not ss0 or t-ss0[-1]>1e-6:ss0.append(t)
 for i,t in enumerate(ss0):
  j=max(0,min(len(pts)-2,bisect.bisect_right(arc,t)-1));A,B=pts[j:j+2];u=(t-arc[j])/(arc[j+1]-arc[j]);x,y=lerp(A,B,u);tx,ty,L=unit(A,B)
  if j>0 and abs(t-arc[j])<1e-6:
   a,b,_=unit(pts[j-1],A);tx,ty=a+tx,b+ty;norm=math.hypot(tx,ty);tx/=norm;ty/=norm
  row=[[x-ty*f*route['width_m']/2,y+tx*f*route['width_m']/2]for f in fs];
  if i==0:row=[v[:2]for v in edge]
  rows.append(row)
  for sy in seam_y:
   if abs(y-sy)<1e-6:seam_indices[str(sy)]=i
 assert len(seam_indices)==len(seam_y);rec=fit(route['id'],rows,ss0,fs,edge);rec.update(source_exact_shared_edge_xyz=edge,source_right_contour_station_m=route['source_right_contour_station_m'],source_row_index=route['source_row_index'],width_m=route['width_m'],seam_indices=seam_indices);spines.append(rec)
# Crosslinks attach to exact spine-side vertex rows (including every intermediate break), never overlay either spine.
links=[]
for route,lo,mid,hi in ((p['roads'][2],73.8,76.,78.2),(p['roads'][3],38.4,40.,41.6)):
 west,east=spines;widx=west['seam_indices'];eidx=east['seam_indices'];
 def side_pts(s,idx,k):
  first,mid0,last=idx[str(lo)],idx[str(mid)],idx[str(hi)];p0=s['actual_top_rows'];P=[p0[j][k]for j in range(first,last+1)];ss=[0.]
  for A,B in zip(P,P[1:]):ss.append(ss[-1]+math.dist(A[:2],B[:2]))
  center=ss[mid0-first];fs=[(z-center)/(center if z<=center else ss[-1]-center)for z in ss];return P,fs
 # West edge toward east uses -1 cross fraction for northbound spine (normal points west). East edge toward west uses +1.
 W,wf=side_pts(west,widx,0);E,ef=side_pts(east,eidx,-1);fs=sorted({round(f,10)for f in (-1.,-.5,0.,.5,1.,*wf,*ef)});
 def atfrac(P,F,t):
  j=max(0,min(len(P)-2,bisect.bisect_right(F,t)-1));return lerp(P[j],P[j+1],(t-F[j])/(F[j+1]-F[j]))
 # Fractions included on both end edges; if one side had additional break, interpolated point is collinear on source boundary.
 W2=[atfrac(W,wf,f)for f in fs];E2=[atfrac(E,ef,f)for f in fs];K=fs.index(0.);L=math.dist(W2[K][:2],E2[K][:2]);assert L>2.;N=math.ceil(L/1.5);ss0=[L*i/N for i in range(N+1)];xy=[[lerp(a[:2],b[:2],t/L)for a,b in zip(W2,E2)]for t in ss0];rec=fit(route['id'],xy,ss0,fs,W2,E2);rec.update(width_m=route['width_m'],west_internal_seam_xyz=W2,east_internal_seam_xyz=E2,west_spine_name=west['name'],east_spine_name=east['name']);links.append(rec)
routes=spines+links;out=dict(status='WEAVERS_FRESH_ACTUAL_ROAD_PROFILE_SOURCE_ONLY',actual_survey_sha256=sha(S),source_district_sha256=sha(P),source_right_contour_readback_sha256=sha(RR),source_current_map_sha256=s['map_sha256'],source_current_actor_count=s['actor_count'],frame_cm_yaw=frame,routes=routes,total_cells=sum(len(q['cells'])for q in routes),source_main_unmodified=True,internal_seams_exact=True,traffic_ready=False,scope='Fresh actual dense survey fit; independent exact live terrain/collision preflight and 4-road save/readback required. Guard only exposed nonshared edges, never old right contour or internal junction faces.')
dest=DOC/'chernokorye-weavers-district-actual-road-profiles-v1.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('WEAVERS ACTUAL ROAD PROFILES',[(r['name'],len(r['cells']),r['max_grade_pct'],r['max_fill_m'])for r in routes],sha(dest))
