"""Fit four coupled Weavers street ribbons from fresh actual dense survey, exact old right contour seam and shared internal edges. Offline no placement."""
import json,math,hashlib,os,bisect,collections,functools
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
P=DOC/'chernokorye-contour-link-quarter-reserve-v1.json';RR=D/'right_garden_contour_v1_saved_readback.json';S=D/'link_quarter_actual_survey.json';assert sha(P)=='C9B7248F68D89137799148E76BEEE6BE6F3F0769B5CD491B80EB0D0E8778623B'and sha(RR)=='CA3DAC1F77D976A3E6D2BD97F398C98F3D3CCC780CE03F1D223DE12926A3112A'and sha(S)==os.environ['HOE_C1_LINK_QUARTER_ACTUAL_SURVEY_SHA'].upper();p,rr,s=map(read,(P,RR,S));assert s['status']=='READONLY_CURRENT_LINK_QUARTER_SURVEY_NO_PLACEMENT'and s['source_district_reserve_sha256']==sha(P)and s['source_right_contour_readback_sha256']==sha(RR)and s['no_save']and s['no_placement']and len(s['road_exact_reprobe'])==4 and p['frame_cm_yaw']==s['frame_cm_yaw'];frame=s['frame_cm_yaw'];road_label='C1RightGarden_ConnectedPedestrianContour'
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
 req=[max(ground(*v,allow_seam=(i==0 and name!='LinkQuarterWestCourtLink'))-cross[i][k]for k,v in enumerate(row))+.025 for i,row in enumerate(xy)]
 for i,v in fixed.items():req[i]=v
 sam=[]
 for i in range(N-1):
  for k in range(len(fs)-1):
   poly=[xy[i][k],xy[i+1][k],xy[i+1][k+1],xy[i][k+1]];assert quad_valid(poly),('folded street cell',name,i,k,poly);cs=[]
   for U,V in UV:
    x,y=xyz(poly,U,V);g=ground(x,y,allow_seam=(i==0 and name!='LinkQuarterWestCourtLink'));cs.append((U,V,g))
   sam.append((i,k,cs))
 limit=.18 if name=='LinkQuarterWestCourtLink' else .15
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

# Independent bent arcs. West pair extends 1.6m along final tangent, exactly enough to form crosslink side seam.
west=[];east=None;seam_y=(52.4,54.,55.6)
for idx in (0,1,3):
 route=p['roads'][idx];edge,fs=source_seam(route);P0=route['points'];pts=[v[:2]for v in P0];forced_y=seam_y if idx<2 else ()
 if idx<2:
  A,B=pts[-2:];dx,dy=B[0]-A[0],B[1]-A[1];assert dy>0;pts.append([B[0]+1.6*dx/dy,55.6])
 arc=[0.]
 for A,B in zip(pts,pts[1:]):arc.append(arc[-1]+math.dist(A,B))
 rows=[];seam_indices={};forced={0.,*arc}
 for j,(A,B)in enumerate(zip(pts,pts[1:])):
  L=arc[j+1]-arc[j];forced.update(arc[j]+L*k/max(1,math.ceil(L/1.5))for k in range(max(1,math.ceil(L/1.5))+1))
  for y in forced_y:
   if A[1]<=y<=B[1]and B[1]>A[1]:forced.add(arc[j]+L*(y-A[1])/(B[1]-A[1]))
 ss0=[]
 for st in sorted(forced):
  if not ss0 or st-ss0[-1]>1e-6:ss0.append(st)
 for i,st in enumerate(ss0):
  j=max(0,min(len(pts)-2,bisect.bisect_right(arc,st)-1));A,B=pts[j:j+2];u=(st-arc[j])/(arc[j+1]-arc[j]);x,y=lerp(A,B,u);tx,ty,L=unit(A,B)
  if j>0 and abs(st-arc[j])<1e-6:
   a,b,_=unit(pts[j-1],A);tx,ty=a+tx,b+ty;norm=math.hypot(tx,ty);tx/=norm;ty/=norm
  row=[[x-ty*f*route['width_m']/2,y+tx*f*route['width_m']/2]for f in fs]
  if i==0:row=[v[:2]for v in edge]
  rows.append(row)
  for sy in forced_y:
   if abs(y-sy)<1e-6:seam_indices[str(sy)]=i
 assert len(seam_indices)==len(forced_y);rec=fit(route['id'],rows,ss0,fs,edge);rec.update(source_exact_shared_edge_xyz=edge,source_right_contour_station_m=route['source_right_contour_station_m'],source_row_index=route['source_row_index'],width_m=route['width_m'],seam_indices=seam_indices)
 if idx<2:west.append(rec)
 else:east=rec
# Curved court link, exact shared west and east side edges including source breakpoints. Nominal apex +2.5m; miter at middle.
A,B=west;lo,mid,hi=seam_y
def side_pts(s,k):
 idx=s['seam_indices'];first,mid0,last=idx[str(lo)],idx[str(mid)],idx[str(hi)];p0=s['actual_top_rows'];P=[p0[j][k]for j in range(first,last+1)];ss=[0.]
 for a,b in zip(P,P[1:]):ss.append(ss[-1]+math.dist(a[:2],b[:2]))
 center=ss[mid0-first];fs=[(z-center)/(center if z<=center else ss[-1]-center)for z in ss];return P,fs
W,wf=side_pts(A,0);E,ef=side_pts(B,-1);fs=sorted({round(f,10)for f in (-1.,-.5,0.,.5,1.,*wf,*ef)})
def atfrac(P,F,t):
 j=max(0,min(len(P)-2,bisect.bisect_right(F,t)-1));return lerp(P[j],P[j+1],(t-F[j])/(F[j+1]-F[j]))
W2=[atfrac(W,wf,f)for f in fs];E2=[atfrac(E,ef,f)for f in fs];K=fs.index(0.);centerW,centerE=W2[K][:2],E2[K][:2];apex=[(centerW[0]+centerE[0])/2,(centerW[1]+centerE[1])/2+2.5];lengths=[math.dist(centerW,apex),math.dist(apex,centerE)];L=sum(lengths);assert L>2.;N0=math.ceil(lengths[0]/1.5);N1=math.ceil(lengths[1]/1.5);ss0=[lengths[0]*i/N0 for i in range(N0+1)]+[lengths[0]+lengths[1]*i/N1 for i in range(1,N1+1)];xy=[]
for st in ss0:
 t=st/L;line=lerp(centerW,centerE,t);cur=lerp(centerW,apex,st/lengths[0])if st<=lengths[0]else lerp(apex,centerE,(st-lengths[0])/lengths[1]);dy=cur[1]-line[1];dx=cur[0]-line[0];xy.append([[a[0]+t*(b[0]-a[0])+dx,a[1]+t*(b[1]-a[1])+dy]for a,b in zip(W2,E2)])
route=p['roads'][2];link=fit(route['id'],xy,ss0,fs,W2,E2);link.update(width_m=route['width_m'],west_internal_seam_xyz=W2,east_internal_seam_xyz=E2,west_spine_name=A['name'],east_spine_name=B['name']);routes=west+[link,east];out=dict(status='LINK_QUARTER_FRESH_ACTUAL_ROAD_PROFILE_SOURCE_ONLY',actual_survey_sha256=sha(S),source_district_sha256=sha(P),source_right_contour_readback_sha256=sha(RR),source_current_map_sha256=s['map_sha256'],source_current_actor_count=s['actor_count'],frame_cm_yaw=frame,routes=routes,total_cells=sum(len(q['cells'])for q in routes),source_main_unmodified=True,internal_seams_exact=True,traffic_ready=False,courtyard_reserve=s['court_reserve'],scope='Fresh actual dense survey fit, 3 exact source-contour ties/2 internal link seams; no old guard removal. Court approach remains reserve pending physical fit; no traffic or house claim.')
dest=DOC/'chernokorye-link-quarter-actual-road-profiles-v1.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('LINK QUARTER ACTUAL ROAD PROFILES',[(r['name'],len(r['cells']),r['max_grade_pct'],r['max_fill_m'])for r in routes],sha(dest))
