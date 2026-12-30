"""Fit four coupled Weavers street ribbons from fresh actual dense survey, exact old right contour seam and shared internal edges. Offline no placement."""
import json,math,hashlib,os,bisect,collections,functools
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
P=DOC/'chernokorye-central-hillside-reserve-v6.json';RR=D/'intermediate_public_spine_v1_saved_readback.json';BR=D/'spine_branch_streets_v4_saved_readback.json';S=D/'central_hillside_actual_survey.json';assert sha(P)=='0C534F08FBBC2638AE8D356FE186F50E5F420E4AAFE65BED3599A061F6CF4710'and sha(RR)=='3DF9B4ED64FF860C4310D009A6ED6433B7D93E295C22731F19AA00CCC5ABD4E5'and sha(BR)=='16CA433C30E2EA1B8E748B77CDB9846838B690D6A17EDDECB3F9AA1C6AE9C829'and sha(S)==os.environ['HOE_C1_CENTRAL_HILLSIDE_ACTUAL_SURVEY_SHA'].upper();p,rr,s=map(read,(P,RR,S));assert s['status']=='READONLY_CURRENT_CENTRAL_HILLSIDE_SURVEY_NO_PLACEMENT'and s['source_district_reserve_sha256']==sha(P)and s['source_intermediate_spine_readback_sha256']==sha(RR)and s['source_branch_readback_sha256']==sha(BR)and s['no_save']and s['no_placement']and len(s['road_exact_reprobe'])==4 and p['frame_cm_yaw']==s['frame_cm_yaw'];frame=s['frame_cm_yaw'];old_sources={'C1Intermediate_PublicPedestrianSpine','C1SpineBranch_02_PedestrianStreet'};br=read(BR)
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
  for hit in(top,tc):assert hit['label']==g['label']or abs(hit['z']-g['z'])<.025 or(allow_seam and hit['label']in old_sources),('actual occupied road cell',x,y,hit)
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

# Exact existing or newly fitted side edge by arc length. No source geometry mutation.
def source_edge(P,C,width,direction):
 ss=[0.]
 for A,B in zip(P,P[1:]):ss.append(ss[-1]+math.dist(A[:2],B[:2]))
 best=None
 for j,(A,B)in enumerate(zip(P,P[1:])):
  tx,ty,L=unit(A,B);u=max(0.,min(1.,((C[0]-A[0])*tx+(C[1]-A[1])*ty)/L));Q=lerp(A,B,u);d=math.dist(C[:2],Q[:2]);
  if best is None or d<best[0]:best=(d,j,u,Q)
 d,j,u,Q=best;assert d<1e-5 and abs(Q[2]-C[2])<1e-5;center=ss[j]+u*(ss[j+1]-ss[j]);half=width/2;lo,hi=center-half,center+half;assert 0<lo<center<hi<ss[-1]
 def at(st):k=max(0,min(len(ss)-2,bisect.bisect_right(ss,st)-1));return lerp(P[k],P[k+1],(st-ss[k])/(ss[k+1]-ss[k]))
 pos=sorted({round(st,10)for st in (lo,center,hi,center-half/2,center+half/2,*[v for v in ss if lo<v<hi])});edge=[at(v)for v in pos];fs=[(v-center)/half for v in pos];fs[min(range(len(fs)),key=lambda i:abs(fs[i]))]=0.;fs[0]=-1.;fs[-1]=1.;tx,ty,_=unit(C,direction);nx,ny=-ty,tx
 if (edge[-1][0]-edge[0][0])*nx+(edge[-1][1]-edge[0][1])*ny<0:edge=edge[::-1];fs=[-q for q in fs[::-1]]
 return edge,fs

def ribbon_rows(pts,width,fs,first,last=None,forced_y=(),forced_st=()):
 arc=[0.]
 for A,B in zip(pts,pts[1:]):arc.append(arc[-1]+math.dist(A,B))
 forced={0.,*arc,*forced_st}
 for j,(A,B)in enumerate(zip(pts,pts[1:])):
  L=arc[j+1]-arc[j];N=max(1,math.ceil(L/1.5));forced.update(arc[j]+L*k/N for k in range(N+1))
  for y in forced_y:
   if min(A[1],B[1])<=y<=max(A[1],B[1])and abs(B[1]-A[1])>1e-8:forced.add(arc[j]+L*(y-A[1])/(B[1]-A[1]))
 ss=[]
 for st in sorted(forced):
  if not ss or st-ss[-1]>1e-6:ss.append(st)
 xy=[];indices={}
 for i,st in enumerate(ss):
  j=max(0,min(len(pts)-2,bisect.bisect_right(arc,st)-1));A,B=pts[j:j+2];u=(st-arc[j])/(arc[j+1]-arc[j]);x,y=lerp(A,B,u);tx,ty,L=unit(A,B)
  if j>0 and abs(st-arc[j])<1e-6:
   a,b,_=unit(pts[j-1],A);tx,ty=a+tx,b+ty;norm=math.hypot(tx,ty);tx/=norm;ty/=norm
  row=[[x-ty*f*width/2,y+tx*f*width/2]for f in fs]
  if i==0: row=[v[:2]for v in first]
  if i==len(ss)-1 and last is not None:row=[v[:2]for v in last]
  xy.append(row)
  for v in forced_y:
   if abs(y-v)<1e-6:indices[str(v)]=i
  for v in forced_st:
   if abs(st-v)<1e-6:indices['s'+str(round(v,6))]=i
 return xy,ss,indices,arc

# Actual terrain continuous support envelope. Horizontal landing groups share one center Z; exact old and internal side edge datums fixed.
def continuous(name,xy,ss,fs,first,last=None,landings=(),limit=.40,old_source=False):
 K=fs.index(0.);N=len(xy);fixed={0:first[K][2]};
 if last is not None:fixed[N-1]=last[K][2]
 c0=[z[2]-first[K][2]for z in first];c1=[z[2]-last[K][2]for z in last]if last is not None else[0.]*len(fs);cross=[[(a*max(0.,1-t/8.)+b*max(0.,1-(ss[-1]-t)/8.))for a,b in zip(c0,c1)]for t in ss]
 req=[max(ground(*v,allow_seam=(old_source and i==0))-cross[i][k]for k,v in enumerate(row))+.035 for i,row in enumerate(xy)]
 for i,v in fixed.items():req[i]=v
 sam=[]
 for i in range(N-1):
  for k in range(len(fs)-1):
   poly=[xy[i][k],xy[i+1][k],xy[i+1][k+1],xy[i][k+1]];assert quad_valid(poly),('folded street cell',name,i,k,poly);cs=[]
   for U,V in UV:
    x,y=xyz(poly,U,V);g=ground(x,y,allow_seam=old_source and i==0);cs.append((U,V,g))
   sam.append((i,k,cs))
 for iteration in range(40):
  z=[max(r-limit*abs(v-t)for r,t in zip(req,ss))for v in ss]
  for i,val in fixed.items():assert z[i]<=val+1e-7,('fixed exact seam infeasible',name,i,z[i],val);z[i]=val
  changes=[]
  for J in landings:
   h=max(z[i]for i in J)
   for i in J:
    if z[i]<h-1e-8:changes.append((i,h))
  tops=[[[x,y,z0+c]for(x,y),c in zip(row,cc)]for row,z0,cc in zip(xy,z,cross)]
  for i,k,recs in sam:
   P=[tops[i][k],tops[i+1][k],tops[i+1][k+1],tops[i][k+1]]
   for U,V,g in recs:
    d=xyz(P,U,V)[2]-g
    if d<-.012:
     if i in fixed and i+1 in fixed:raise AssertionError(('fixed joint buried',name,i,k,d))
     elif i in fixed:assert U>1e-5;changes.append((i+1,z[i+1]+(-d+.018)/U))
     elif i+1 in fixed:assert U<1-1e-5;changes.append((i,z[i]+(-d+.018)/(1-U)))
     else:changes.extend((j,z[j]+(-d+.018))for j in(i,i+1))
  if not changes:break
  for i,h in changes:req[i]=max(req[i],h)
 else:raise AssertionError(('support/landing convergence',name))
 assert all(math.dist(a,b)<1e-6 for a,b in zip(tops[0],first))and (last is None or all(math.dist(a,b)<1e-6 for a,b in zip(tops[-1],last)));assert all(max(z[i]for i in J)-min(z[i]for i in J)<1e-6 for J in landings)
 return tops,z,cross

# Every supported slope >18% becomes true signed risers <=17cm with >=30cm clear treads. High-end quantization never excavates terrain.
# Continuous solid base from terrain bottom to actual top; no floating box treads. Each row has pre/post-riser geometry and every exact tread cell.
def stepify(name,tops,ss,fs,old_source=False,landings=()):
 K=fs.index(0.);segments=[];origin_rows={};S2=[];before=[];after=[];cells=[];steps=[];fills=[];ramps=[]
 def addrow(st,row):
  if S2 and abs(st-S2[-1])<1e-7:return len(S2)-1
  S2.append(st);before.append(row);after.append(row);return len(S2)-1
 for i,(A,B)in enumerate(zip(tops,tops[1:])):
  length=ss[i+1]-ss[i];za,zb=A[K][2],B[K][2];dz=zb-za;grade=abs(dz)/length;is_step=grade>.180001
  n=math.ceil(abs(dz)/.16)if is_step else 1
  if is_step and length/n<.30-1e-7:
   assert abs(dz)<=.035 and grade<=.30,('short stair interval cannot provide 30cm tread',name,i,length,dz);is_step=False;n=1
  origin_rows[i]=addrow(ss[i],A)
  for j in range(n):
   t0,t1=j/n,(j+1)/n;a=[lerp(v,w,t0)for v,w in zip(A,B)];b=[lerp(v,w,t1)for v,w in zip(A,B)];ia=addrow(ss[i]+length*t0,a);ib=addrow(ss[i]+length*t1,b)
   if is_step:
    zh=max(a[K][2],b[K][2]);a=[[v[0],v[1],zh+v[2]-a[K][2]]for v in a];b=[[v[0],v[1],zh+v[2]-b[K][2]]for v in b]
   after[ia]=a;before[ib]=b;segments.append(dict(start_row=ia,end_row=ib,tread=is_step,run_m=length/n,grade_pct=0. if is_step else grade*100,continuous_original_interval=i))
   for k in range(len(fs)-1):
    P=[a[k],b[k],b[k+1],a[k+1]];assert quad_valid([v[:2]for v in P]);gs=[]
    for U,V in UV:
     x,y,z=xyz(P,U,V);g=ground(x,y,allow_seam=old_source and i==0);gap=z-g;assert -.012<=gap<=1.30,('actual stair/road fill outside bound',name,i,j,k,gap);fills.append(gap);gs.append(g)
    cells.append(dict(row=ia,column=k,vertices=P,bottom=min(gs+[v[2]for v in P])-.12,tread=is_step))
 origin_rows[len(tops)-1]=len(S2)-1
 # Final surface datum exact baseline; pre/post every signed step. First old source before row exact; last internal destination after row exact.
 before[0]=tops[0];after[-1]=tops[-1]
 for j,(A,B)in enumerate(zip(before,after)):
  rise=B[K][2]-A[K][2]
  if abs(rise)>1e-7:
   assert abs(rise)<=.17 and all(abs((b[2]-a[2])-rise)<1e-6 for a,b in zip(A,B));adjacent=[v for v in segments if(v['start_row']==j or v['end_row']==j)and v['tread']];assert adjacent and min(v['run_m']for v in adjacent)>=.30-1e-7;steps.append(dict(row=j,station_m=S2[j],signed_riser_m=rise,before_xyz=A,after_xyz=B,adjacent_tread_min_m=min(v['run_m']for v in adjacent)))
 assert len(segments)==len(S2)-1 and all(v['run_m']>=.30-1e-7 for v in segments if v['tread']);return dict(name=name,actual_top_rows=after,pre_riser_rows=before,rows=[dict(station_m=st,row_xy=[v[:2]for v in row],top_screen_z=[v[2]for v in row])for st,row in zip(S2,after)],center_index=K,fractions=fs,cells=cells,physical_segments=segments,physical_steps=steps,step_count=len(steps),max_grade_pct=max(v['grade_pct']for v in segments),max_fill_m=max(fills),min_fill_m=min(fills),length_m=S2[-1],source_start_datum=tops[0],source_end_datum=tops[-1],original_row_indices=origin_rows,monolithic_supported_treads=True)

# First contour legs head south; extend only 1.6m to exact 3.2m crosslink side boundary. South terminal later guarded.
legs=[];joint_y=(116.4,118.,119.6)
for idx,route in enumerate(p['roads'][:2]):
 if idx==0:P0=[q[-1]for q in rr['actual_top_rows']];source='C1Intermediate_PublicPedestrianSpine'
 else:P0=[q[0]for q in br['routes'][1]['actual_top_rows']];source='C1SpineBranch_02_PedestrianStreet'
 edge,fs=source_edge(P0,route['source_exact_edge_xyz'],route['width_m'],route['points'][1]);pts=[q[:2]for q in route['points']];A,B=pts[-2:];dx,dy=B[0]-A[0],B[1]-A[1];assert dy<0;pts.append([B[0]-1.6*dx/dy,116.4]);xy,ss,ix,arc=ribbon_rows(pts,route['width_m'],fs,edge,forced_y=joint_y);J=tuple(range(ix['119.6'],ix['116.4']+1));tops,z,cross=continuous(route['id'],xy,ss,fs,edge,landings=(J,),limit=.40,old_source=True);rec=stepify(route['id'],tops,ss,fs,True);rec.update(source_exact_shared_edge_xyz=edge,source_actor_label=source,source_route=route['source_route'],width_m=route['width_m'],seam_indices={k:rec['original_row_indices'][i]for k,i in ix.items()});legs.append(rec)
# Crosslink exact side seam from upper leg east to lower leg west. Both sides have true fixed landings.
def side_pts(rec,k):
 ix=rec['seam_indices'];a,b,c=ix['116.4'],ix['118.0'],ix['119.6'];rows=rec['actual_top_rows'];ids=list(range(a,c-1,-1));P=[rows[j][k]for j in ids];ss=[0.]
 assert b in ids
 for A,B in zip(P,P[1:]):ss.append(ss[-1]+math.dist(A[:2],B[:2]))
 center=ss[ids.index(b)];fs=[(v-center)/(center if v<=center else ss[-1]-center)for v in ss];return P,fs
W,wf=side_pts(legs[0],-1);E,ef=side_pts(legs[1],0);fs=sorted({round(f,10)for f in(-1.,-.5,0.,.5,1.,*wf,*ef)});K=fs.index(0.)
def atfrac(P,F,t):j=max(0,min(len(P)-2,bisect.bisect_right(F,t)-1));return lerp(P[j],P[j+1],(t-F[j])/(F[j+1]-F[j]))
W2=[atfrac(W,wf,f)for f in fs];E2=[atfrac(E,ef,f)for f in fs];route=p['roads'][2];pts=[W2[K][:2]]+[v[:2]for v in route['points'][1:-1]]+[E2[K][:2]];arc=[0.]
for A,B in zip(pts,pts[1:]):arc.append(arc[-1]+math.dist(A,B))
mid=arc[2];landmark=[mid-2.0,mid,mid+2.0];xy,ss,ix,arc=ribbon_rows(pts,route['width_m'],fs,W2,E2,forced_st=landmark);ix0=[ix['s'+str(round(st,6))]for st in landmark];J=tuple(range(ix0[0],ix0[-1]+1));tops,z,cross=continuous(route['id'],xy,ss,fs,W2,E2,landings=(J,),limit=.40);rec=stepify(route['id'],tops,ss,fs);idx=[rec['original_row_indices'][i]for i in ix0];rec.update(width_m=route['width_m'],west_internal_seam_xyz=W2,east_internal_seam_xyz=E2,west_spine_name=legs[0]['name'],east_spine_name=legs[1]['name'],middle_seam_indices=idx,middle_landing=True);link=rec
# Center lane starts from full exact crosslink north edge, entire source landing level. Do not duplicate source corridor.
mid_edge=[link['actual_top_rows'][i][-1]for i in range(idx[0],idx[-1]+1)];ss0=[0.]
for A,B in zip(mid_edge,mid_edge[1:]):ss0.append(ss0[-1]+math.dist(A[:2],B[:2]))
center=ss0[idx[1]-idx[0]];fractions=[(v-center)/(center if v<=center else ss0[-1]-center)for v in ss0];fractions[0]=-1.;fractions[-1]=1.;source0=mid_edge[idx[1]-idx[0]];route=p['roads'][3];pts=[source0[:2]]+[v[:2]for v in route['points'][1:]];xy,ss,ix,arc=ribbon_rows(pts,route['width_m'],fractions,mid_edge);tops,z,cross=continuous(route['id'],xy,ss,fractions,mid_edge,limit=.18);rec=stepify(route['id'],tops,ss,fractions);rec.update(width_m=route['width_m'],central_internal_seam_xyz=mid_edge,central_source_route=link['name']);middle=rec
routes=legs+[link,middle];out=dict(status='CENTRAL_HILLSIDE_FRESH_ACTUAL_STAIR_ROAD_PROFILE_SOURCE_ONLY',actual_survey_sha256=sha(S),source_district_sha256=sha(P),source_intermediate_spine_readback_sha256=sha(RR),source_branch_readback_sha256=sha(BR),source_current_map_sha256=s['map_sha256'],source_current_actor_count=s['actor_count'],frame_cm_yaw=frame,routes=routes,total_cells=sum(len(v['cells'])for v in routes),total_steps=sum(v['step_count']for v in routes),source_main_unmodified=True,internal_seams_exact=True,monolithic_tread_bases=True,traffic_ready=False,courtyard_reserve=s['court_reserve'],scope='Fresh actual supported signed staircase and flat landings; <=17cm signed risers >=30cm treads, no terrain cut, <=1.3m local fill. Both old roads untouched, independent actual full capsule+tread/guard/seam proof mandatory. Court not placed.')
dest=DOC/'chernokorye-central-hillside-actual-stair-roads-v1.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('CENTRAL HILLSIDE ACTUAL STAIR PROFILES',[(v['name'],len(v['cells']),v['step_count'],v['max_grade_pct'],v['max_fill_m'])for v in routes],sha(dest))
