"""Exact piecewise provisional pedestrian/city skeleton cells, no UE or placement; future Hauliers trimmed off."""
import json,pathlib,math,hashlib,bisect,itertools
R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();P=R/'chernokorye-lower-connected-streets-prefit-v2.json';F=R/'chernokorye-B055-feeder-exact-seam-v1.json';assert sha(P)=='17E887AA009D5440C67AA89A04224446A9EC29F5EFF6ADEA64A0B9E18CB43DCC'and sha(F)=='DDA3E9F5AC6954E5A7D934EC087BC29366DC8F7433845BDA473CC98A87438441';p=json.load(open(P));f=json.load(open(F));cells=[];routes={};seams=[]
def row_at(rows,t):
 ss=[q['station']for q in rows];i=max(0,min(len(rows)-2,bisect.bisect_right(ss,t)-1));a,b=rows[i:i+2];u=(t-a['station'])/(b['station']-a['station']);assert -1e-8<=u<=1+1e-8;return dict(station=t,center_xy=[(1-u)*a['center_xy'][k]+u*b['center_xy'][k]for k in(0,1)],center_z=(1-u)*a['center_z']+u*b['center_z'],offsets=a['offsets'],z=[(1-u)*v+u*w for v,w in zip(a['z'],b['z'])])
def cell(id,mat,P):
 assert len(P)==4 and abs(sum(a[0]*b[1]-a[1]*b[0]for a,b in zip(P,P[1:]+P[:1])))>1e-7;cells.append(dict(id=id,mat=mat,vertices=P))
for id,q in p['roads'].items():
 rows=q['rows'];start=rows[0]['station'];end=rows[-1]['station'];trim=(start+6.5 if id=='R1_B055_Right'else start+4.5 if id=='R2_Parallel'else start);stations=[trim]+[v['station']for v in rows if trim+1e-8<v['station']<end-1e-8]+[end]
 if id=='R1_B055_Right':
  # Insert exact feeder y-grid intersections at the west sidewalk boundary.
  y0=rows[0]['center_xy'][1];stations=sorted(set(stations+[y0-y for y in f['seam']['ys']]));assert trim<min(y0-y for y in f['seam']['ys'])
 clean=[]
 for st in sorted(stations):
  if not clean or st-clean[-1]>1e-6:clean.append(st)
 stations=clean
 rr=[row_at(rows,t)for t in stations];dx=rr[-1]['center_xy'][0]-rr[0]['center_xy'][0];dy=rr[-1]['center_xy'][1]-rr[0]['center_xy'][1];L=math.hypot(dx,dy);nx,ny=-dy/L,dx/L;assert abs(L-(end-trim))<1e-5;route=[]
 for a,b in zip(rr,rr[1:]):
  route.append((*a['center_xy'],a['center_z']));ofs=a['offsets'];assert ofs==[-3.78,-2.4,0,2.4,3.78]
  # R1 northernmost strip split at future exact Hauliers edge knots; keep every other existing exact seam row unchanged.
  split=ofs[:]
  if id=='R1_B055_Right' and abs(a['station']-trim)<1e-6:
   h=json.load(open(R/'chernokorye-hauliers-explicit-rows-v5.json'));assert sha(R/'chernokorye-hauliers-explicit-rows-v5.json')=='3E388F3D9EBAD7C9B8D432885007D7D735CA789489D1A7328018CAA9067F68A1';xx=[-18.9,-18,-17.1]+[v['paver_vertices_xyz'][0][0]for v in h['rows']if -18.9<v['paver_vertices_xyz'][0][0]<-17.1];split=sorted(set(ofs+[x+18 for x in xx]))
  def pos(q,o):return [q['center_xy'][0]+nx*o,q['center_xy'][1]+ny*o,q['center_z']-.04*o]
  for u,v in zip(split,split[1:]):cell(id,'Paver'if id=='LowerCrosslink'or abs((u+v)/2)>2.4 else'Cobble',[pos(a,u),pos(b,u),pos(b,v),pos(a,v)])
 route.append((*rr[-1]['center_xy'],rr[-1]['center_z']));routes[id]=route
# Actual lower corner plaza squares, exact connected row vertices at road cross-section bands.
for id,n in p['nodes'].items():
 X,Y=n['x'],n['y'];Z,ax,ay=n['plane'];offsets=[-3.78,-2.4,0,2.4,3.78]
 def pt(x,y):return [X+x,Y+y,Z+ax*x+ay*y]
 for a,b in zip(offsets,offsets[1:]):
  # Only R2 east perimeter strip split at future garden 1.8m opening; no changes to other seams.
  ys=sorted(set(offsets+[-.9,.9])) if id=='R2_Lower' and abs(b-3.78)<1e-8 else offsets
  for c,d in zip(ys,ys[1:]):cell(id,'Paver',[pt(a,c),pt(b,c),pt(b,d),pt(a,d)])
 routes[id]=[(X,Y,Z)]
# Feeder, exact seam at R1 outer paver row knots. Separate owner, no overlap, width 1.8m.
rr=f['rows'];routes['B055_Feeder']=[(q['x'],-40,q['center_z'])for q in rr]
for a,b in zip(rr,rr[1:]):
 assert a['ys']==b['ys'];
 for k in range(len(a['ys'])-1):cell('B055_Feeder','Paver',[[a['x'],a['ys'][k],a['z'][k]],[b['x'],b['ys'][k],b['z'][k]],[b['x'],b['ys'][k+1],b['z'][k+1]],[a['x'],a['ys'][k+1],a['z'][k+1]]])
# Exact occupied cell polygons (all straight) no positive area overlap. Verify all connected adjacent boundary cross points present at same height.
e={};exec((R/'chernokorye-rear-court-infill-v2.py').read_text(encoding='utf-8-sig').split('thresholds={}')[0],e);clip=e['clip'];area=e['area'];polys=[[v[:2]for v in q['vertices']]for q in cells];boxes=[[min(v[i]for v in P)for i in(0,1)]+[max(v[i]for v in P)for i in(0,1)]for P in polys];over=[]
for i,A in enumerate(polys):
 a=boxes[i]
 for j in range(i+1,len(polys)):
  b=boxes[j]
  if a[2]<=b[0]+1e-8 or b[2]<=a[0]+1e-8 or a[3]<=b[1]+1e-8 or b[3]<=a[1]+1e-8:continue
  k=abs(area(clip(A,polys[j])))
  if k>1e-7:over.append((i,j,k))
assert not over,over
verts={}
for q in cells:
 for x,y,z in q['vertices']:verts.setdefault((round(x,7),round(y,7)),[]).append((q['id'],z))
for xy,v in verts.items():
 if len({a for a,z in v})>1:err=max(z for a,z in v)-min(z for a,z in v);assert err<1e-7,(xy,v);seams.append(dict(xy=xy,owners=sorted({a for a,z in v}),error_m=err))
pairs=[('R1_B055_Right','R1_Lower'),('R1_Lower','LowerCrosslink'),('R2_Parallel','R2_Lower'),('R2_Lower','LowerCrosslink'),('R1_B055_Right','B055_Feeder')]
for a,b in pairs:
 n=sum(a in v['owners'] and b in v['owners'] for v in seams);assert n==5,(a,b,n)
# Actual path routes through lower node to crosslink. Exact surface points; use full capsule above grade. Future north ends reserved, no traffic or B055 forecourt certified.
route_sequence=[['R1_B055_Right','R1_Lower','LowerCrosslink','R2_Lower','R2_Parallel_reverse'],['B055_Feeder']];out=dict(status='LOWER_STREET_SKELETON_AUTHORED_CELLS_NO_PLACEMENT',profile_sha256=sha(P),feeder_sha256=sha(F),cells=cells,routes=routes,route_sequence=route_sequence,shared_exact_seam_vertices=seams,pair_positive_area_overlap_count=0,north_ends_trimmed_m={"R1":6.5,"R2":4.5},temporary_garden_gate=dict(x=20.78,y_range=[-66.9,-65.1],width_m=1.8,requires_actual_negative_capsule=True),vehicle_turns_certified=False,Hauliers_connector_built=False,forecourt_not_built=True,structure='Provisional pedestrian/city contours, visible cobble spine strips/paver shoulders, all-paver lower pedestrian promenade and square corner walking plazas. Actual retaining supports and safety guards required where drops exceed .45m; no main terrain mutation.')
p=R/'chernokorye-lower-street-skeleton-cells-v4.json';assert not p.exists();p.write_text(json.dumps(out,indent=2),encoding='utf8');print(sha(p),'cells',len(cells),'seams',len(seams),'max',max(q['error_m']for q in seams))





