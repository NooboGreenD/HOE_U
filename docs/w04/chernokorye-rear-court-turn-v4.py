"""Fix true folded first landing in rear V3: preserve the entire rest of the approved path and exact grade/height, no UE."""
import json,math,pathlib,hashlib
R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');P=R/'chernokorye-rear-court-plan-v3.json';plan=json.load(open(P));S=plan['segments'];assert len(S)==75 and S[9]['B'][0][0]==11.2 and S[9]['A'][0][0]==11.8;env={};exec((R/'chernokorye-rear-court-plan.py').read_text(encoding='utf-8-sig').split('# Straight arch exit')[0],env);H=env['H']
# Full 1.2m clear level landing extends beyond miter inner tip x11.8. First 8 treads retained exact risers, shorter .525m treads.
S[9]['B']=[[13.,33.2],[13.,36.8]]
for i in range(10,18):
 a=13.+(17.2-13.)*(i-10)/8;b=13.+(17.2-13.)*(i-9)/8;S[i]['A']=[[a,33.2],[a,36.8]];S[i]['B']=[[b,33.2],[b,36.8]]
assert S[17]['B']==S[18]['A']
def area(P):return sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(P,P[1:]+P[:1]))/2
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def clip(P,Q):
 # Sutherland-Hodgman (convex), report actual interior intersection area.
 Q=Q if area(Q)>0 else Q[::-1];p=P[:]
 for a,b in zip(Q,Q[1:]+Q[:1]):
  if not p:return []
  out=[]
  for x,y in zip(p,p[1:]+p[:1]):
   X,Y=cross(a,b,x),cross(a,b,y);ix,iy=X>=-1e-10,Y>=-1e-10
   if ix!=iy:
    t=X/(X-Y);out.append([(1-t)*x[k]+t*y[k]for k in(0,1)])
   if iy:out.append(y)
  p=out
 return p
# Exact ground and new geometry checks over final visible top, no folded shape.
for i in range(9,18):
 q=S[i];A,B=q['A'],q['B'];h=[];gap=[]
 for n in range(21):
  for j in range(11):
   t=n/20;v=j/10;p=[(1-t)*((1-v)*A[0][k]+v*A[1][k])+t*((1-v)*B[0][k]+v*B[1][k])for k in (0,1)];g=H(*p);z=q['z0'][0];h.append(g);gap.append(z-g)
 assert min(gap)>=-.015 and max(gap)<=1.1,(i,min(gap),max(gap));q.update(length_m=math.dist([(A[0][k]+A[1][k])/2 for k in (0,1)],[(B[0][k]+B[1][k])/2 for k in (0,1)]),ground_min=min(h),ground_max=max(h),min_clearance=min(gap),max_plinth=max(gap),grade_pct=0.)
parts=[]
for i,q in enumerate(S):
 rr=[(q['A'],q['B'])]if 'A_poly' not in q else [(q['A_poly'][k:k+2],q['B_poly'][k:k+2])for k in (0,1)]
 for j,(A,B)in enumerate(rr):
  P=[A[0],B[0],B[1],A[1]];cr=[cross(P[k-1],P[k],P[(k+1)%4])for k in range(4)];assert not(min(cr)<-1e-8 and max(cr)>1e-8),(i,j,P);assert abs(area(P))>1e-6;parts.append((i,j,P))
overlaps=[]
for n,(i,j,P)in enumerate(parts):
 for I,J,Q in parts[n+1:]:
  aa=abs(area(clip(P,Q))); 
  if aa>1e-7:overlaps.append((i,j,I,J,aa))
assert not overlaps,overlaps
plan['turn_fix']={'old_folded_landing':9,'old_first_tread_overlap_probe':[11.575,33.92],'new_landing_end_x':13.,'clear_inner_landing_length_m':1.2,'first_flight_tread_depth_m':(17.2-13.)/8,'first_flight_riser_count':8,'all_convex_subquads':len(parts),'pairwise_positive_area_overlaps':0,'source_v3_sha256':hashlib.sha256((R/'chernokorye-rear-court-plan-v3.json').read_bytes()).hexdigest().upper()};plan['notes']+=' V4 fixes actual folded corner landing and first tread intersection; exact later seams unchanged.'
new=R/'chernokorye-rear-court-plan-v4.json';withfile=new.open('x',encoding='utf8');json.dump(plan,withfile,indent=2);withfile.close();print('V4',hashlib.sha256(new.read_bytes()).hexdigest().upper(),'parts',len(parts),'length',sum(q['length_m']for q in S),'new supports',[(i,round(S[i]['min_clearance'],3),round(S[i]['max_plinth'],3))for i in range(9,18)])
