"""Offline rear-court route. Actual frozen candidate survey, new planning JSON only."""
import json,math,pathlib,hashlib
R=pathlib.Path(r'E:\HOE_5\HOE_U');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');doc=R/'docs/w04';P=D/'lower_posad_stage2_candidate_survey.json';data=json.load(open(P));assert data['missing_terrain']==data['missing_top']==0 and data['pilot_overlap_max_error_cm']==0
G={(v['x'],v['y']):v for v in data['coarse_2m_targeted_1m']};assert len(G)==7219
O=(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def world(x,y,z):return [O[0]+100*(x*c-y*s),O[1]+100*(x*s+y*c),O[2]+100*z]
def H(x,y):
 for pitch in (1,2):
  i=max(-80,min(85-pitch,math.floor(x/pitch)*pitch));j=max(-60,min(50-pitch,math.floor(y/pitch)*pitch));K=[(i,j),(i+pitch,j),(i,j+pitch),(i+pitch,j+pitch)]
  if all(k in G for k in K) and i-.001<=x<=i+pitch+.001 and j-.001<=y<=j+pitch+.001:
   a=(x-i)/pitch;b=(y-j)/pitch;wg=((1-a)*(1-b),a*(1-b),(1-a)*b,a*b);assert all(G[k]['top']['actor']=='Landscape' or G[k]['top']['z']-G[k]['terrain']['z']<.05 for k,w in zip(K,wg) if w>1e-8),(x,y);return sum(w*G[k]['terrain']['z']for k,w in zip(K,wg))
 raise ValueError(('not surveyed',x,y))
def unit(a,b):dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);return dx/L,dy/L
def norm(u):return -u[1],u[0]
def row(pt,width,prev,next):
 a=unit(prev,pt) if prev else unit(pt,next);b=unit(pt,next)if next else a;n1,n2=norm(a),norm(b);x,y=n1[0]+n2[0],n1[1]+n2[1];L=math.hypot(x,y);assert L>.4;n=(x/L,y/L);m=1/(n[0]*n2[0]+n[1]*n2[1]);assert m<1.6
 return [[pt[0]+side*n[0]*width/2*m,pt[1]+side*n[1]*width/2*m]for side in (-1,1)]
def rowheight(r):return max(H(*r[0]),H(*r[1]),H((r[0][0]+r[1][0])/2,(r[0][1]+r[1][1])/2))
def samplequad(a,b):return [H((1-u)*((1-v)*a[0][0]+v*a[1][0])+u*((1-v)*b[0][0]+v*b[1][0]),(1-u)*((1-v)*a[0][1]+v*a[1][1])+u*((1-v)*b[0][1]+v*b[1][1]))for u in (0,.25,.5,.75,1.) for v in (0,.5,1.)]
# Straight arch exit y26.6 (existing floor root); corner at (10,35), full 3.6m clear.
corner=row((10.,35.),3.6,(10.,26.6),(31.,35.));first=row((10.,26.6),3.6,None,(10.,35.));startZ=-2.647544278595742;cornerZ=max(rowheight(corner)+.06,-2.90)
segments=[]
def add(kind,A,B,z0,z1):
 h=samplequad(A,B);lo=min(h);hi=max(h);zs=[*z0,*z1];assert min(zs)>=lo-.01
 # Compare interpolated top to terrain locally per sample; no terrain cuts.
 gaps=[]
 for i,u in enumerate((0,.25,.5,.75,1.)):
  for j,v in enumerate((0,.5,1.)):
   z=(1-u)*((1-v)*z0[0]+v*z0[1])+u*((1-v)*z1[0]+v*z1[1]);gaps.append(z-h[i*3+j])
 assert min(gaps)>=-.015,(kind,A,B,min(gaps));center0=((A[0][0]+A[1][0])/2,(A[0][1]+A[1][1])/2);center1=((B[0][0]+B[1][0])/2,(B[0][1]+B[1][1])/2);length=math.dist(center0,center1);maxgrade=max(abs(z1[k]-z0[k])/max(.01,math.dist(A[k],B[k]))*100 for k in (0,1));segments.append(dict(kind=kind,A=A,B=B,z0=z0,z1=z1,length_m=length,grade_pct=maxgrade,ground_min=lo,ground_max=hi,min_clearance=min(gaps),max_plinth=max(gaps)))
# Arch seam fixed at expected old floor. Under-road transitions later fixed to actual sidewalk height; guard both live.
# Subdivide arch ramp <=1m and interpolate mitred corner row exactly.
n=9
for i in range(n):
 A=[[first[k][j]+(corner[k][j]-first[k][j])*i/n for j in (0,1)]for k in (0,1)];B=[[first[k][j]+(corner[k][j]-first[k][j])*(i+1)/n for j in (0,1)]for k in (0,1)];z0=startZ+(cornerZ-startZ)*i/n;z1=startZ+(cornerZ-startZ)*(i+1)/n;add('ramp',A,B,[z0]*2,[z1]*2)
# Broad 0.75m treads, 1.2m landings, all rise<=.17, never above .6m exposed without later edge guard.
# Begin/end mitered row, preserve same 3.6m clear width. Landings every six/seven steps.
endcorner=row((31.,35.),3.6,(10.,35.),(34.,33.));prev=cornerZ;prior=corner
# Three stair flights, constant rise within each flight; level landings between flights.
def Xrow(x):return endcorner if x==31. else row((x,35.),3.6,(10.,35.),(31.,35.))
B=Xrow(11.2);add('landing',prior,B,[prev]*2,[prev]*2);prior=B
for start,end,landing_end in ((11.2,17.2,18.4),(18.4,24.4,25.6),(25.6,29.8,31.)):
 count=math.ceil((end-start)/.75);steps=[];A=prior
 for i in range(count):
  B=Xrow(start+(end-start)*(i+1)/count);target=max(samplequad(A,B))+.06;steps.append((A,B,target));A=B
 landing=Xrow(landing_end);target_land=max(samplequad(A,landing))+.06
 r=min(.17,*((prev-q[2])/(i+1) for i,q in enumerate(steps)),(prev-target_land)/count);assert .08<=r<=.17,(start,r)
 for i,(A,B,target) in enumerate(steps):
  top=prev-r;add('tread',A,B,[top]*2,[top]*2);segments[-1]['riser_from_previous']=r;prev=top
 add('landing',steps[-1][1],landing,[prev]*2,[prev]*2);prior=landing
# Bent return path, taper to 1.6m public sidewalk connection on existing x33 edge.
pts=[(31.,35.,3.6),(34.,33.,3.6),(36.,28.,3.6),(36.,22.,3.6),(36.,20.,1.6),(34.5,17.2,1.6),(33.,17.2,1.6)]
rows=[row(q[:2],q[2],pts[i-1][:2]if i else (10.,35.),pts[i+1][:2]if i+1<len(pts)else None)for i,q in enumerate(pts)]
# Avoid an abrupt lip at taper/turn. Set each waypoint level above actual highest edge, final follows existing sidewalk +.12 precisely.
z=[prev]+[rowheight(r)+.06 for r in rows[1:-1]]+[max(H(*r)+.12 for r in rows[-1])]
# Smooth height envelope by raising low waypoints as needed, with max center grade8%.
for _ in range(10):
 for i in range(len(pts)-1):
  lim=min(math.dist(rows[i][k],rows[i+1][k])for k in (0,1))*.08
  if i>0 and z[i]<z[i+1]-lim:z[i]=z[i+1]-lim
  if i+1<len(pts)-1 and z[i+1]<z[i]-lim:z[i+1]=z[i]-lim
for i,(A,B) in enumerate(zip(rows,rows[1:])):
 n=max(1,math.ceil(math.dist(pts[i][:2],pts[i+1][:2])/.6));zA=[z[i]]*2;zB=[z[i+1]]*2 if i+1<len(rows)-1 else [H(*r)+.12 for r in B]
 for j in range(n):
  a=[[A[k][m]+(B[k][m]-A[k][m])*j/n for m in (0,1)]for k in (0,1)];b=[[A[k][m]+(B[k][m]-A[k][m])*(j+1)/n for m in (0,1)]for k in (0,1)];h0=[zA[k]+(zB[k]-zA[k])*j/n for k in (0,1)];h1=[zA[k]+(zB[k]-zA[k])*(j+1)/n for k in (0,1)];add('ramp',a,b,h0,h1)
variants=[]
# Roomy north rear; do not commit buildings until actual UE art import/readback, rail exclusion and service access.
for key,X,Y,W,L in [('D5',15.,44.2,10.,10.),('C4',28.,44.5,9.2,10.4)]:
 zz=[H(X-W/2+W*i/math.ceil(W),Y-L/2+L*j/math.ceil(L))for i in range(math.ceil(W)+1)for j in range(math.ceil(L)+1)];high=max(zz);low=min(zz);z=high+.055;variants.append(dict(id=key,root_local_xyz=[X,Y,z],root_world_cm=world(X,Y,z),yaw_world_deg=YAW,shell_width_m=W,shell_depth_m=L,relief_m=high-low,estimated_fill_m3=W*L*(z-sum(zz)/len(zz)),front_y=Y-L/2,approved=False,reason='C4 exact corner exposed +X reserve; D5 workshop service/cart ramp not proven; both require actual asset collision and rail exclusion.'))
result=dict(survey_sha256=hashlib.sha256(P.read_bytes()).hexdigest().upper(),pilot_arch_exit_local=[10.,26.6,startZ],expected_sidewalk_seam_local=[[r[0],r[1],H(*r)+.12]for r in rows[-1]],segments=segments,variants=variants,notes='Pedestrian courtyard route; steps not cart-accessible. No terrain cuts. Owner direction approved; exact rail-depot exclusion separate. No UE changes.')
with open(doc/'chernokorye-rear-court-plan-v2.json','x',encoding='utf8') as f:json.dump(result,f,indent=2)
print('segments',len(segments),'length',round(sum(q['length_m']for q in segments),2),'risers',sum(q.get('riser_from_previous',0)>.02 for q in segments),'max rise',max(q.get('riser_from_previous',0)for q in segments),'max ramp grade',max(q['grade_pct']for q in segments if q['kind']=='ramp'),'max plinth',max(q['max_plinth']for q in segments),'min clearance',min(q['min_clearance']for q in segments));print(variants)

