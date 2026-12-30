"""Frozen v2 path + exact accepted Stage2A outer paver polyline, source-only."""
import json,math,pathlib,hashlib,sys
R=pathlib.Path(r'E:\HOE_5\HOE_U');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');doc=R/'docs/w04';old=doc/'chernokorye-rear-court-plan-v2.json';plan=json.load(open(old));assert len(plan['segments'])==74
src=(doc/'chernokorye-rear-court-plan.py').read_text(encoding='utf-8-sig');env={};exec(src.split('# Straight arch exit')[0],env);H=env['H'];sys.path.insert(0,str(R/'tools/ue-editor'));import chernokorye_stage2a_road_curve as curve
saved=json.load(open(D/'manual_posad_stage2a_saved.json'));assert saved['status']=='STAGE2A_SAVED_PASS';pts=saved['proof']['road']['points'];r=curve.stations();assert len(r)==len(pts) and max(math.dist(q['p'],v[:2])for q,v in zip(r,pts))<1e-8
edge=[];inner=[]
for i in range(len(r)):
 x,y=r[i]['p'];dx,dy=r[i]['leave'];L=math.hypot(dx,dy);n=(-dy/L,dx/L);d=3.6+2.4*max(0.,1.-(x-33.)/3.);e=(x+n[0]*d,y+n[1]*d);edge.append(e);inner.append((x+n[0]*2.4,y+n[1]*2.4))
# Connect exactly to two consecutive authored segments (4->5->6), preserving their bend and each original endpoint height.
B=edge[4:7];Z=[H(*p)+.12 for p in B];lengths=[math.dist(a,b)for a,b in zip(B,B[1:])];width=sum(lengths);assert width>=1.6;fractions=[0.,lengths[0]/width,1.]
# Straight retained ramp to x36,y22; new tapered route 3.6 to 1.64m then exact polyline seam.
segments=plan['segments'][:61];A=segments[-1]['B'];za=segments[-1]['z1'];import itertools
# Endpoint row orientations follow actual southbound west->east order.
rows=[A,[(35.25,20.2),(37.05,20.2)],[(36.10,18.05),(37.75,17.90)],B]
# Fit endpoint top from source and same v2 sidewalk material, no independent higher approach slab.
zs=[za,[0.,0.],[0.,0.],Z]
for k in (1,2):
 zs[k]=[max(H(*p)+.08,(1-k/3)*za[j]+(k/3)*Z[0 if j==0 else -1]) for j,p in enumerate(rows[k])]
def splitrow(row,v):
 if len(row)==2:return [(1-v)*a+v*b for a,b in zip(row[0],row[1])]
 i=0 if v<=fractions[1] else 1;t=(v-fractions[i])/(fractions[i+1]-fractions[i]);return [(1-t)*a+t*b for a,b in zip(row[i],row[i+1])]
def splitz(z,v):
 if len(z)==2:return (1-v)*z[0]+v*z[1]
 i=0 if v<=fractions[1]else 1;t=(v-fractions[i])/(fractions[i+1]-fractions[i]);return (1-t)*z[i]+t*z[i+1]
def Lerp(a,b,t):return [(1-t)*x+t*y for x,y in zip(a,b)]
def pt(a,b,u,v):return Lerp(splitrow(a,v),splitrow(b,v),u)
def top(a,b,u,v):return (1-u)*splitz(a,v)+u*splitz(b,v)
# Use center row targets, check edge grade and all sample clearance. Do not waive actual top occupancy after planning.
for k in range(len(rows)-1):
 a,b=rows[k:k+2];z0,z1=zs[k:k+2];n=math.ceil(math.dist(splitrow(a,.5),splitrow(b,.5))/.55)
 for j in range(n):
  u0,u1=j/n,(j+1)/n;vs=fractions if len(b)==3 else [0.,1.];A1=[pt(a,b,u0,v)for v in vs];B1=[pt(a,b,u1,v)for v in vs];Z0=[top(z0,z1,u0,v)for v in vs];Z1=[top(z0,z1,u1,v)for v in vs];gaps=[];gg=[]
  for i in range(9):
   for v in (0.,.125,.25,.375,.5,.625,.75,.875,1.):
    p=pt(A1,B1,i/8,v);g=H(*p);gg.append(g);gaps.append(top(Z0,Z1,i/8,v)-g)
  grade=max(abs(splitz(Z1,v)-splitz(Z0,v))/math.dist(splitrow(A1,v),splitrow(B1,v))*100 for v in vs)
  assert min(gaps)>=-.015 and max(gaps)<.85 and grade<9.,(k,j,min(gaps),max(gaps),grade)
  q=dict(kind='ramp',A=[A1[0],A1[-1]],B=[B1[0],B1[-1]],z0=[Z0[0],Z0[-1]],z1=[Z1[0],Z1[-1]],length_m=math.dist(splitrow(A1,.5),splitrow(B1,.5)),grade_pct=grade,ground_min=min(gg),ground_max=max(gg),min_clearance=min(gaps),max_plinth=max(gaps))
  if len(vs)==3:q.update(row_fractions=fractions,A_poly=A1,B_poly=B1,z0_poly=Z0,z1_poly=Z1)
  segments.append(q)
plan['segments']=segments;plan['expected_sidewalk_seam_local']=[[*p,z]for p,z in zip(B,Z)];plan['east_seam']={'actor_label':'C1Stage2A_FittedStone','source_stage2a_saved_sha256':hashlib.sha256((D/'manual_posad_stage2a_saved.json').read_bytes()).hexdigest().upper(),'outer_polyline_indices':[4,5,6],'polyline':B,'paver_heights':Z,'clear_edge_length_m':width,'fractions':fractions,'probe_inward_unit':[(inner[i][0]-edge[i][0])/math.dist(inner[i],edge[i]),(inner[i][1]-edge[i][1])/math.dist(inner[i],edge[i])] if False else [[(inner[i][0]-edge[i][0])/math.dist(inner[i],edge[i]),(inner[i][1]-edge[i][1])/math.dist(inner[i],edge[i])]for i in (4,5,6)]};plan['notes']+=' Revised end: exact two-segment Stage2A outer sidewalk boundary, no west overlap; live collision and head clearance mandatory.'
with open(doc/'chernokorye-rear-court-plan-v3.json','x',encoding='utf8')as f:json.dump(plan,f,indent=2)
print('seam',plan['east_seam'],'segments',len(segments),'length',sum(q['length_m']for q in segments),'last clearance',min(q['min_clearance']for q in segments[61:]),'last grade',max(q['grade_pct']for q in segments[61:]))

