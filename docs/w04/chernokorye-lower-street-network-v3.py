"""Frozen-grid lower street next-stage preflight. Offline, does not alter map or actors."""
import math,json,pathlib,bisect,hashlib
R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229')
source=D/'lower_posad_stage2_candidate_survey.json';data=json.load(open(source,encoding='utf8'));assert len(data['coarse_2m_targeted_1m'])==7219 and data['missing_terrain']==data['missing_top']==data['pilot_overlap_max_error_cm']==0
G={(v['x'],v['y']):v for v in data['coarse_2m_targeted_1m']}
def H(x,y):
 for pitch in (1,2):
  i=math.floor(x/pitch)*pitch;j=math.floor(y/pitch)*pitch;keys=[(i,j),(i+pitch,j),(i+pitch,j+pitch),(i,j+pitch)]
  if all(k in G for k in keys):
   t=(x-i)/pitch;u=(y-j)/pitch;w=[(1-t)*(1-u),t*(1-u),t*u,(1-t)*u];a=[G[k]for k in keys];return sum(q['terrain']['z']*f for q,f in zip(a,w)),pitch,sorted({q['top']['actor']for q,f in zip(a,w)if f>1e-8 and q['top']['z']-q['terrain']['z']>.05 and q['top']['actor']!='Landscape'})
 raise ValueError(f'not surveyed {x},{y}')
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,k):return tuple(x*k for x in a)
def sub(a,b):return add(a,mul(b,-1))
def unit(a):return mul(a,1/math.hypot(*a))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def normal(a):return(-a[1],a[0])
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def line(a,b,step=.20):return[add(a,mul(sub(b,a),i/math.ceil(math.dist(a,b)/step)))for i in range(math.ceil(math.dist(a,b)/step)+1)]
def fillet(P,r=16.):
 out=[];last=P[0];prev_d=0
 for i in range(1,len(P)-1):
  a,b,c=P[i-1:i+2];u=unit(sub(b,a));v=unit(sub(c,b));theta=math.atan2(cross(u,v),dot(u,v));d=r*math.tan(abs(theta)/2);assert prev_d+d<math.dist(a,b)-.05,(i,prev_d,d)
  if abs(theta)<1e-6:continue
  q=add(b,mul(u,-d));e=add(b,mul(v,d));C=add(q,mul(normal(u),r*(1 if theta>0 else -1)));ang=math.atan2(q[1]-C[1],q[0]-C[0]);n=max(2,math.ceil(r*abs(theta)/.20));arc=[add(C,(r*math.cos(ang+theta*j/n),r*math.sin(ang+theta*j/n)))for j in range(n+1)];assert math.dist(arc[-1],e)<1e-7
  out+=line(last,q)[:-1]+arc[:-1];last=e;prev_d=d
 assert prev_d<math.dist(P[-2],P[-1]);return out+line(last,P[-1])
def sample(P,step=.5):
 s=[0.]
 for a,b in zip(P,P[1:]):s.append(s[-1]+math.dist(a,b))
 N=math.ceil(s[-1]/step);S=[i*s[-1]/N for i in range(N+1)];out=[]
 for z in S:
  i=min(len(P)-2,max(0,bisect.bisect_right(s,z)-1));t=(z-s[i])/(s[i+1]-s[i]);p=add(P[i],mul(sub(P[i+1],P[i]),t));out.append((z,p,unit(sub(P[i+1],P[i]))))
 return out
# Independent seams; old roads are never trimmed or replaced by this plan.
west_node=(-43.,12.4);east_old=(72.,-8.3);east_t=unit((5.,-6.6));east_node=add(east_old,mul(east_t,8));east_arm_t=unit((19.,10.));east_arm=add(east_node,mul(east_arm_t,-11));
Pmarket=[(-53.,12.4),(-62.,12.4),(-68.,8.5)]
Phaul=[(-43.,2.4),(-43.,-13.),(-25.,-28.),(-5.,-30.),(18.,-29.),(42.,-27.),(57.,-19.),east_arm]
# provisional final tangent exact from last control, then node location adjusted to this tangent if required
Phaul[-2]=add(east_arm,mul(east_arm_t,-10.))
roads={}
for name,P in [('Market',Pmarket),('Hauliers',Phaul)]:
 raw=sample(fillet(P));rows=[];obstacles=set();pitch=1
 for s,p,t in raw:
  n=normal(t);depth=[]
  for off in (-3.72,-3.6,-2.4,0,2.4,3.6,3.72):
   z,h,top=H(*add(p,mul(n,off)));depth.append(z);pitch=max(pitch,h);obstacles.update(top)
  # robust raised cross-section center, slope follows existing transverse ground (clamp 4%)
  slope=max(-.04,min(.04,(depth[-1]-depth[0])/7.44));center=max(z-slope*o+.035 for z,o in zip(depth,(-3.72,-3.6,-2.4,0,2.4,3.6,3.72)))
  rows.append(dict(s=s,p=p,t=t,ground=depth,slope=slope,center=center,fill=max(center+slope*o-z for z,o in zip(depth,(-3.72,-3.6,-2.4,0,2.4,3.6,3.72)))))
 # slope-constrained upper-envelope (no terrain cuts); hard 16.5% max, note 12% target exceedance.
 grade=.165
 for i in range(1,len(rows)):rows[i]['center']=max(rows[i]['center'],rows[i-1]['center']-grade*(rows[i]['s']-rows[i-1]['s']))
 for i in range(len(rows)-2,-1,-1):rows[i]['center']=max(rows[i]['center'],rows[i+1]['center']-grade*(rows[i+1]['s']-rows[i]['s']))
 for q in rows:q['fill']=max(q['center']+q['slope']*o-z for z,o in zip(q['ground'],(-3.72,-3.6,-2.4,0,2.4,3.6,3.72)))
 slopes=[(b['center']-a['center'])/(b['s']-a['s'])for a,b in zip(rows,rows[1:])]; roads[name]=dict(control=P,rows=rows,length=rows[-1]['s'],max_grade_pct=max(map(abs,slopes))*100,grade_over12_length=sum(b['s']-a['s']for a,b,g in zip(rows,rows[1:],slopes)if abs(g)>.12),max_fill=max(q['fill']for q in rows),max_crossfall=max(abs(q['slope'])for q in rows)*100,max_pitch=pitch,obstructions=sorted(obstacles))
print([(name,{k:round(v,3)if isinstance(v,float)else v for k,v in d.items()if k not in ('rows','control')})for name,d in roads.items()]);print('east node',east_node,'arm',east_arm,'market ends',roads['Market']['rows'][0],roads['Market']['rows'][-1]);print('hauliers ends',roads['Hauliers']['rows'][0],roads['Hauliers']['rows'][-1])
# Conservative polygon distances against 14 accepted house/porch packages and frozen reserves.
import csv

def rect(x,y,w,h,ang=0.):
 t=math.radians(ang);u=(math.cos(t),math.sin(t));v=normal(u);return [add((x,y),add(mul(u,a),mul(v,b)))for a,b in((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2))]
def edges(p):return list(zip(p,p[1:]+p[:1]))
def inside(p,Q):
 c=[cross(sub(b,a),sub(p,a))for a,b in edges(Q)];return min(c)>=-1e-8 or max(c)<=1e-8
def ptseg(p,a,b):
 d=sub(b,a);L=dot(d,d);t=max(0,min(1,dot(sub(p,a),d)/L))if L else 0;return math.dist(p,add(a,mul(d,t)))
def segdist(a,b,c,d):
 u=sub(b,a);v=sub(d,c);q=sub(c,a);k=cross(u,v)
 if abs(k)>1e-10 and 0<=cross(q,v)/k<=1 and 0<=cross(q,u)/k<=1:return 0.
 return min(ptseg(a,c,d),ptseg(b,c,d),ptseg(c,a,b),ptseg(d,a,b))
def pd(A,B):return 0. if inside(A[0],B)or inside(B[0],A)else min(segdist(a,b,c,d)for a,b in edges(A)for c,d in edges(B))
def strip(a,b,w=7.44):
 n=mul(normal(unit(sub(b,a))),w/2);return [add(a,n),add(b,n),sub(b,n),sub(a,n)]
pilot=json.load(open(D/'manual_posad_pilot_result.json'));east=json.load(open(D/'manual_posad_stage2a_saved.json'));assert east['status']=='STAGE2A_SAVED_PASS' and len(pilot['homes'])==10 and len(east['proof']['houses'])==4
protected={}
for h in pilot['homes']:
 if h['id']=='H07':protected['H07']=rect((h['minx']+h['maxx'])/2,0.,h['maxx']-h['minx']+.5,15.2);continue
 x,y,z=h['root'];L=10.5 if h['family']=='A'else 11.2;W=h['maxx']-h['minx'];protected[h['id']]=rect(x,y,W+.5,L+1.6)
for q in json.load(open(R/'chernokorye-lower-posad-stage2-porch-options.json')):
 x,y,z=q['root_local_xyz'];W,L=q['whole_dimensions_m'];protected[q['id']]=rect(x,y,W+1,L+8,q['yaw_world_deg']-74.61460876464841)
rear=json.load(open(R/'chernokorye-rear-court-plan-v2.json'));reserves={f'RearPath{i}':[q['A'][0],q['B'][0],q['B'][1],q['A'][1]]for i,q in enumerate(rear['segments'])};reserves.update({f'RearSpur_{s["id"]}_{i}':[q['A'][0],q['B'][0],q['B'][1],q['A'][1]]for s in json.load(open(R/'chernokorye-rear-court-spurs.json'))for i,q in enumerate(s['segments'])})
for q in rear['variants']:
 x,y,z=q['root_local_xyz'];reserves[q['id']]=rect(x,y,q['shell_width_m']+1,q['shell_depth_m']+8)
reserves['B134']=rect(-21.26,44.16,12,16);reserves['B135']=rect(-5.61,44.84,12,16);reserves['B055Square']=rect(-34,-39.3,10,6,135);reserves['B055Institution']=rect(-33.2,-50.8,20,15)
# Preserve both ends of old road: west T patch reaches the true old x=-33 plane only, east merge begins exactly beyond current endpoint plane.
patch_w=[(-53,16.0),(-33,18.4),(-33,7.1),(-39.4,7.1),(-39.4,2.4),(-46.6,2.4),(-46.6,8.8),(-53,8.8)]
# East patch outer hull from exact current terminal and Hauliers terminal: use explicit terminal row, two selected connecting corridors, no automated source suppression.
E=east_old;N=east_node;A=east_arm;en=mul(normal(east_t),3.72);an=mul(normal(east_arm_t),3.72);patch_e=[add(E,en),add(E,mul(en,-1)),sub(N,en),sub(A,an),add(A,an),add(N,en)]
roadpieces={name:[strip(a['p'],b['p'])for a,b in zip(d['rows'],d['rows'][1:])]for name,d in roads.items()};roadpieces['WestT']=[rect(-43,12.4,20,7.2),rect(-43,7.4,7.2,10),[(-33,18.4),(-33,16),(-40,16),(-40,16.8)],[(-33,7.1),(-40,8.1),(-40,8.8),(-33,8.8)]];roadpieces['EastMerge']=[strip(E,N),strip(A,N)]
clearance={name:{k:min(pd(p,v)for p in pieces)for k,v in {**protected,**reserves}.items()}for name,pieces in roadpieces.items()}
print('minimums',[(k,sorted(v.items(),key=lambda z:z[1])[:5])for k,v in clearance.items()])
# Connection to B055 must meet end of pedestrian link; do not extend plaza across cart roadway.
square=json.load(open(R/'chernokorye-public-square-b055-platform.json'));print('B055 links',square['links'])
# rail exclusion by reusing pure exact proven source, stripping its write/report tail only.
rp=R/'chernokorye-stage2-rail-exclusion.py';src=rp.read_text(encoding='utf-8-sig');env={};exec(src.split('areas={}')[0],env);rail={}
for name,pieces in roadpieces.items():
 Q=[[env['oldlocal'](*p)for p in piece]for piece in pieces];rail[name]={'actual_ballast':min(env['pd'](q,env['ballastrect'])for q in Q),'haul_reserved':min(env['pl'](q,env['full'])-6 for q in Q),'depot_reserved':min(env['pd'](q,env['depotrect'])-5 for q in Q),'ring_reserved':min(env['pl'](q,env['ringline'])-6 for q in Q),'cavern_reserved':min(env['pl'](q,env['caveline'])-20 for q in Q)}
print('rail',rail)
result=dict(status='OFFLINE_ACTUAL_GRID_STREET_PLAN_NOT_PLACEMENT_APPROVAL',survey_sha256=hashlib.sha256(source.read_bytes()).hexdigest().upper(),road_radius_m=16.,roads=roads,west_T=dict(center=west_node,existing_east_cut=(-33.,12.4),market_west_cut=(-53.,12.4),hauliers_south_cut=(-43.,2.4),patch_outer_provisional=patch_w),east_merge=dict(center=east_node,existing_cut=east_old,haul_cut=east_arm,patch_outer_provisional=patch_e),protected_polygon_clearances=clearance,rail_exclusion_offline=rail,curb=dict(width_m=.18,top_above_road_m=.14,minimum_clear_walk_m=1.2,material='new opt-in M_W04_Pilot_CurbStone, independent stone texture or variant not street cobble/pavers',transition='flush at actual doors, crossings, ramps, arch and junction approach; no curb across carriageway'),limitations=['old row exact top elevations/geometry must be live-traced, not recovered from frozen terrain alone','no automatic old road source trim/suppression; one independently owned patch starts directly at exact old terminal face','Hauliers 12% target not certified; 16.5% hard candidate requires manual cart route review, exposed retaining support max .79m, no Landscape edit','B055 institution and its existing links remain required; no disconnected square','all proposed house infill deferred pending support, frontage and actual collision; C4/D5 rear reserves not moved','stage2A/old pilot and rear path never modified here'])
with open(R/'chernokorye-lower-street-network-v3.json','x',encoding='utf8')as f:json.dump(result,f,indent=2)
