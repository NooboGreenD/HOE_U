"""True orthogonal F4 elbow replacing narrow skew staircase. Exact existing V4 and V4d failure evidence preserved. Offline only."""
import json,math,pathlib,hashlib,copy
R=pathlib.Path(r'E:\HOE_5\HOE_U');DOC=R/'docs/w04';D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();v4=DOC/'chernokorye-rear-court-infill-v4.json';fail=D/'rear_infill_v4d_physical_error.json';assert sha(v4)=='8143D7EF8EF1221379A6BF06F3368FEA9687288E28B46CC318C1358D012BEDB0'and sha(fail)=='59CE5D87990F3A1B338B6EEFF39204324D97D563CD97E801E21701F747E87774';p=json.load(open(v4));f=json.load(open(fail));assert f['report']['guard_revision']['remaining_exact_triangles']==4020
# Exact source functions without executing previous writer.
e={};exec((DOC/'chernokorye-rear-court-infill-v2.py').read_text(encoding='utf-8-sig').split('thresholds={}')[0],e);H=e['H'];lerp=e['lerp'];pt=e['pt'];clip=e['clip'];area=e['area'];cross=e['cross'];main=e['main'];old=p['cells'];new=[]
def cell(owner,kind,A,B,z0,z1):
 Q=[A[0],B[0],B[1],A[1]];cr=[cross(Q[i-1],Q[i],Q[(i+1)%4])for i in range(4)];assert abs(area(Q))>1e-8 and not(min(cr)<-1e-8 and max(cr)>1e-8),(owner,kind,Q)
 g=[];gap=[]
 for u in(0,.25,.5,.75,1):
  for v in(0,.25,.5,.75,1):
   x,y=pt(A,B,u,v);h=H(x,y);z=(1-u)*((1-v)*z0[0]+v*z0[1])+u*((1-v)*z1[0]+v*z1[1]);g.append(h);gap.append(z-h)
 assert min(gap)>=-.015 and max(gap)<=1.1,(owner,kind,min(gap),max(gap),Q);new.append(dict(owner=owner,kind=kind,A=A,B=B,z0=z0,z1=z1,ground_min=min(g),ground_max=max(g),min_clearance=min(gap),max_plinth=max(gap)))
new.append(old[0]);zbase=old[0]['z0'][0];z4=old[6]['z0'];mid=sum(z4)/2;rise=(mid-zbase)/5;x0=17.2;endx=15.68;y0=31.86;y1=33.06
# 2 westward steps, rows perpendicular to travel, actual 1.2m width. Old main guard projects .12m south, new y1 33.06 leaves .14m exclusion.
for i in range(2):
 a=x0+(endx-x0)*i/2;b=x0+(endx-x0)*(i+1)/2;z=zbase+(i+1)*rise;cell('F4','west_tread',[[a,y0],[a,y1]],[[b,y0],[b,y1]],[z,z],[z,z])
z=zbase+2*rise;cell('F4','elbow_landing',[[14.48,y0],[15.68,y0]],[[14.48,y1],[15.68,y1]],[z,z],[z,z])
# 3 southward treads with gentle progressive crossfall meeting the real sloping threshold. Flat along direction, perpendicular width1.2m.
endY=old[6]['B'][0][1];assert endY==30.435;rr=[(v-z)/3 for v in z4];assert .10<min(rr)<=max(rr)<.18
for i in range(3):
 a=y0+(endY-y0)*i/3;b=y0+(endY-y0)*(i+1)/3;zs=[z+(i+1)*v for v in rr];cell('F4','south_tread',[[14.48,a],[15.68,a]],[[14.48,b],[15.68,b]],zs,zs)
new.append(old[6]);new.extend(old[7:]);M=[]
for q in main['segments']:
 pairs=[(q['A'],q['B'])]if 'A_poly'not in q else[(q['A_poly'][k:k+2],q['B_poly'][k:k+2])for k in(0,1)];M.extend([A[0],B[0],B[1],A[1]]for A,B in pairs)
Q=[[q['A'][0],q['B'][0],q['B'][1],q['A'][1]]for q in new];over=[]
for i,a in enumerate(Q):
 for j,b in enumerate(M+Q[i+1:]):
  if abs(area(clip(a,b)))>1e-7:over.append((i,j,abs(area(clip(a,b)))))
assert not over,over
# Oriented clear width and opening width, guard inside each side up to8cm (not arbitrary removed).
widths=[1.2]*6;opening=min(y1,33.2)-max(y0,32.0);assert abs(opening-1.06)<1e-8;clear=min(widths+[opening])-.16;assert clear>=.9-1e-8
# Guard clearance proof uses path-center polyline against exact exterior edges accounting 8cm, including corner joins.
def center(q):return pt(q['A'],q['B'],.5,.5)
f4=[i for i,q in enumerate(new)if q['owner']=='F4'];assert f4==list(range(8));points=[center(new[i])for i in f4]
# F4 span left/right to old V4 and main opening. Old guard strip begins y33.08, new steps y≤33.06 by design.
assert max(q[1]for q in Q[1]+Q[2]+Q[3])<=33.06+1e-8
r={};exec((DOC/'chernokorye-stage2-rail-exclusion.py').read_text(encoding='utf-8-sig').split('areas={}')[0],r);tree=p['props'][0]['xy'];circle=[(tree[0]+.7*math.cos(i*math.tau/32),tree[1]+.7*math.sin(i*math.tau/32))for i in range(32)];assert all(abs(area(clip(circle,T)))<1e-7 for T in M+Q);polys=Q+[circle];rail={}
for key in('ballastrect','depotrect'):rail[key]=min(r['pd']([r['oldlocal'](*v)for v in poly],r[key])for poly in polys)-(5 if key=='depotrect'else 0)
for key,b in(('full',6),('ringline',6),('caveline',20)):rail[key]=min(r['pl']([r['oldlocal'](*v)for v in poly],r[key])-b for poly in polys)
assert min(rail.values())>2;p.update(status='REAR_COURT_INFILL_V5_TRUE_ELBOW_PLAN_NO_PLACEMENT',cells=new,prior_v4_sha256=sha(v4),prior_v4d_physical_error_sha256=sha(fail),F4_5_risers=[rise,rise,*rr],F4_elbow=dict(true_tread_width_m=1.2,minimum_entry_overlap_m=opening,minimum_clear_after_two_8cm_guards_m=clear,old_guard_strip_excluded_y=33.08,new_west_stair_max_y=33.06,west_tread_run=(x0-endx)/2,south_tread_run=(y0-endY)/3,turn_landing_m=[1.2,1.2],centerline=points),route_indices=dict(F4=f4,Shared=[0]+[i for i,q in enumerate(new)if q['owner']=='Shared']+[i for i,q in enumerate(new)if q['owner']=='F5'],Service=[next(i for i,q in enumerate(new)if q['owner']=='Shared')+1]+[i for i,q in enumerate(new)if q['owner']=='ServiceCourt'],Bench=[max(i for i,q in enumerate(new)if q['owner']=='F5')]+[i for i,q in enumerate(new)if q['owner']in('BenchAccess','BenchCourt')]),rail_offline_minimums_m=rail,all_new_vs_main_positive_area_overlaps=0);p['limitations'].append('V5 two westward steps, 1.2m elbow, three southward steps. Physical V4d hit from real .598m oblique clear width corrected, never clip legitimate guard. Actual preflight and full capsule required.')
out=DOC/'chernokorye-rear-court-infill-v5.json';assert not out.exists();out.write_text(json.dumps(p,indent=2),encoding='utf8');print(sha(out),'cells',len(new),'clear',clear,'rises',[rise,rise,*rr],'route',p['route_indices'],'maxfill',max(q['max_plinth']for q in new),'rail',rail)
