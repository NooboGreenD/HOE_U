"""Exact actual skewed threshold revision, offline only. Preserves prior v2 and saved V4."""
import json,math,pathlib,hashlib,copy
R=pathlib.Path(r'E:\HOE_5\HOE_U');DOC=R/'docs/w04';D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();v2=DOC/'chernokorye-rear-court-infill-v2.json';ray=D/'rear_court_infill_threshold_diagnostic.json';render=D/'rear_court_infill_threshold_render_diagnostic.json';assert sha(v2)=='97D3EE939D6383EF30C69B6117744959D9DFBAA3B1EB63F1FBE474E6DA8E25A0'and sha(ray)=='52B302815880708170255B74E14888F177A336B0B96AC6D6298FE5943B126460'and sha(render)=='ABA3C0E2CD84BC626D92CC3A0D8F66A88420A8C4C4C03BAE7E43D9CD148F3E1B';p=json.load(open(v2));rr=json.load(open(render));assert rr['status']=='RENDER_DATA_DIAGNOSTIC_COMPLETE'and rr['render_triangles_read']==2336
# Use exact frozen original survey + clipping functions only; never execute old v2 writer.
e={};src=(DOC/'chernokorye-rear-court-infill-v2.py').read_text(encoding='utf-8-sig');exec(src.split('thresholds={}')[0],e);H=e['H'];lerp=e['lerp'];pt=e['pt'];clip=e['clip'];area=e['area'];cross=e['cross'];main=e['main'];C=[]
def cell(owner,kind,A,B,z0,z1):
 Q=[A[0],B[0],B[1],A[1]];cr=[cross(Q[i-1],Q[i],Q[(i+1)%4])for i in range(4)];assert abs(area(Q))>1e-8 and not(min(cr)<-1e-8 and max(cr)>1e-8),(owner,kind,Q)
 g=[];gap=[]
 for u in(0,.25,.5,.75,1):
  for v in(0,.25,.5,.75,1):
   x,y=pt(A,B,u,v);h=H(x,y);z=(1-u)*((1-v)*z0[0]+v*z0[1])+u*((1-v)*z1[0]+v*z1[1]);g.append(h);gap.append(z-h)
 assert min(gap)>=-.015 and max(gap)<=1.1,(owner,kind,min(gap),max(gap),Q);C.append(dict(owner=owner,kind=kind,A=A,B=B,z0=z0,z1=z1,ground_min=min(g),ground_max=max(g),min_clearance=min(gap),max_plinth=max(gap)))
def old(q):cell(q['owner'],q['kind'],q['A'],q['B'],q['z0'],q['z1'])
def rect(owner,kind,x0,x1,y0,y1,z):cell(owner,kind,[[x0,y0],[x1,y0]],[[x0,y1],[x1,y1]],[z,z],[z,z])
for id,ids in [('F4',[1367,1368]),('F5',[1369,1371])]:
 tris=[q['vertices']for q in rr['thresholds'][id]if q['id']in ids];assert len(tris)==2;verts={tuple(x)for t in tris for x in t};assert len(verts)==3;edge=sorted(sorted(verts,key=lambda q:q[1],reverse=True)[:2]);A,B=edge;assert B[0]-A[0]>1.35 and .15<B[1]-A[1]<.3 and .08<B[2]-A[2]<.15;cx=p['thresholds'][id]['door_center_x'];ends=[lerp(A,B,(x-A[0])/(B[0]-A[0]))for x in(cx-.6,cx+.6)];assert all(A[0]<q[0]<B[0]for q in ends);p['thresholds'][id].update(actual_render_outer_edge=edge,actual_seam_1p2m=ends,source_triangle_ids=ids,actual_cross_slope=(ends[1][2]-ends[0][2])/1.2,actual_outer_y_slope=(ends[1][1]-ends[0][1])/1.2)
 # Actual wide simple/complex scan gives independent confirmation of terminal edge within 2cm sampling.
 live=json.load(open(ray))['thresholds'][id]['lanes'];errs=[]
 for lane in live:
  x=cx+lane['offset']
  if A[0]+.03<x<B[0]-.03:
   q=lerp(A,B,(x-A[0])/(B[0]-A[0]));hits=[r for r in lane['rows']if r['foundation_simple']and r['foundation_complex']];r=hits[-1];errs.append((abs(q[1]-r['y']),abs(q[2]-r['foundation_simple']['xyz'][2])))
 assert max(q[0]for q in errs)<.025 and max(q[1]for q in errs)<.015;print(id,'edge',ends,'ray errors',max(q[0]for q in errs),max(q[1]for q in errs))
F4=p['thresholds']['F4']['actual_seam_1p2m'];F5=p['thresholds']['F5']['actual_seam_1p2m'];prior=p['cells'];old(prior[0]);start=prior[0]['z0'][0];E4=[q[:2]for q in F4];z4=[q[2]for q in F4];A=prior[1]['A'];B=prior[5]['B'];risers=[(z-start)/5 for z in z4];assert .10<min(risers)<=max(risers)<.17
for i in range(5):
 a,b=i/5,(i+1)/5;z=[start+(i+1)*v for v in risers];cell('F4','tread',[lerp(A[k],B[k],a)for k in(0,1)],[lerp(A[k],B[k],b)for k in(0,1)],z,z)
cell('F4','upper_landing',E4,B,z4,z4)
for q in prior[7:18]:old(q)
# F5 true continuous ramp from the shared branch to the skewed live threshold; no trip lip near left side. Keep east edge reachable for side stair.
E5=[q[:2]for q in F5];z5=[q[2]for q in F5];B=[[23.25,31.75],[24.45,31.75]];base=-4.4;grades=[(z5[k]-base)/math.dist(E5[k],B[k])for k in(0,1)];assert max(grades)<.08 and min(grades)>0
cell('F5','threshold_ramp',E5,B,z5,[base,base])
for q in prior[21:25]:old(q)
# Side stair follows exact east F5 ramp boundary with seven ≤17cm risers and ≥26cm treads.
benchZ=p['bench_pad']['top'];y0=E5[1][1];y1=y0+1.2;x0=24.45;startZ=[z5[1],z5[1]+(base-z5[1])*1.2/(31.75-y0)];N=7;step=(27.5-x0-1.2)/N;rises=[(z-benchZ)/N for z in startZ];assert step>.26 and max(rises)<.17
for i in range(N):
 t=(i+1)/N;z=[(1-t)*v+t*benchZ for v in startZ];a,b=x0+i*step,x0+(i+1)*step;cell('BenchAccess','tread',[[a,y0],[b,y0]],[[a,y1],[b,y1]],z[:1]*2,z[1:]*2)
rect('BenchAccess','lower_landing',x0+N*step,27.5,y0,y1,benchZ);old(prior[32]);M=[]
for q in main['segments']:
 pairs=[(q['A'],q['B'])]if 'A_poly'not in q else[(q['A_poly'][k:k+2],q['B_poly'][k:k+2])for k in(0,1)];M.extend([A[0],B[0],B[1],A[1]]for A,B in pairs)
Q=[[q['A'][0],q['B'][0],q['B'][1],q['A'][1]]for q in C];over=[]
for i,a in enumerate(Q):
 for j,b in enumerate(M+Q[i+1:]):
  if abs(area(clip(a,b)))>1e-7:over.append((i,j,abs(area(clip(a,b)))))
assert not over,over
# Guard and path support envelope remain within previous rail-safe audit; recalculate exact new polygons.
r={};exec((DOC/'chernokorye-stage2-rail-exclusion.py').read_text(encoding='utf-8-sig').split('areas={}')[0],r);tree=p['props'][0]['xy'];circle=[(tree[0]+.7*math.cos(i*math.tau/32),tree[1]+.7*math.sin(i*math.tau/32))for i in range(32)];assert all(abs(area(clip(circle,T)))<1e-7 for T in M+Q);polys=Q+[circle];rail={}
for key in('ballastrect','depotrect'):rail[key]=min(r['pd']([r['oldlocal'](*v)for v in poly],r[key])for poly in polys)-(5 if key=='depotrect'else 0)
for key,b in(('full',6),('ringline',6),('caveline',20)):rail[key]=min(r['pl']([r['oldlocal'](*v)for v in poly],r[key])-b for poly in polys)
assert min(rail.values())>2;p.update(status='REAR_COURT_INFILL_V3_EXACT_ACTUAL_THRESHOLD_PLAN_NO_PLACEMENT',cells=C,prior_v2_sha256=sha(v2),actual_ray_sha256=sha(ray),actual_render_sha256=sha(render),F4_5_risers=riser if False else risers,F5_single_riser=None,F5_threshold_ramp_grade_pct=[100*x for x in grades],bench_pad=dict(p['bench_pad'],stairs=N,riser_range=rises,tread=step),rail_offline_minimums_m=rail,all_new_vs_main_positive_area_overlaps=0);p['limitations'].append('Actual render edges replace nominal thresholds, both skewed and sloping. F5 continuous ramp replaces discrete approach step. Actual exact physical seam and guard identity still require preflight and same-transaction collision checks.')
out=DOC/'chernokorye-rear-court-infill-v3.json';assert not out.exists();out.write_text(json.dumps(p,indent=2),encoding='utf8');print(sha(out),'cells',len(C),'F4 risers',risers,'F5 grades',grades,'bench',rises,step,'rail',rail)
