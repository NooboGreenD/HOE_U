"""Read-only measured reserve screening for 297-actor D3E3 saved lower city. No UE/Blender, no placement."""
import json,math,pathlib,hashlib,statistics,collections
R=pathlib.Path(r'E:\HOE_5\HOE_U');DOC=R/'docs/w04';D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');ART=R/'tools/art/w04/house_catalog_candidate'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper()
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
snap=D/'west_massing_saved_snapshot.json';saved=D/'west_massing_saved.json';mapcopy=D/'WestMassing_SavedBeforeNext.umap';S=load(snap);assert len(S)==297 and sha(mapcopy)=='D3E3AF086FC09F2CEC15B8DA4546F4296BA404E686902E7AB3E860C8D69F3326' and sha(snap)==load(saved)['saved_snapshot_sha256']
names={v[0]for v in S.values()};assert all(k in names for k in ('C1WestT_Market','C1WestT_Surface','C1WestT_Curbs','C1WestT_HauliersStub','C1Pilot_Street','C1Stage2A_EastStreet','C1RearCourt_WalkwayAndGuards'))
P=D/'lower_posad_stage2_candidate_survey.json';sur=load(P);G={(v['x'],v['y']):v for v in sur['coarse_2m_targeted_1m']};assert len(G)==7219 and sur['missing_terrain']==sur['missing_top']==0
def H(x,y):
 for pitch in (1,2):
  i=math.floor(x/pitch)*pitch;j=math.floor(y/pitch)*pitch;keys=[(i,j),(i+pitch,j),(i+pitch,j+pitch),(i,j+pitch)]
  if all(k in G for k in keys):
   t=(x-i)/pitch;u=(y-j)/pitch;ws=[(1-t)*(1-u),t*(1-u),t*u,(1-t)*u];a=[G[k]for k in keys]
   return sum(w*q['terrain']['z']for w,q in zip(ws,a)),pitch,sorted({q['top']['actor']for w,q in zip(ws,a)if w>1e-8 and q['top']['actor']!='Landscape'and q['top']['z']-q['terrain']['z']>.05})
 raise ValueError(f'not surveyed {x},{y}')
def h(x,y):return H(x,y)[0]
# Same accepted pilot frame.
O=(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def world(x,y,z=0):return [O[0]+100*(x*c-y*s),O[1]+100*(x*s+y*c),O[2]+100*z]
def pos(x,y,angle,u,v):a=math.radians(angle);ca,sa=math.cos(a),math.sin(a);return x+u*ca-v*sa,y+u*sa+v*ca
def rect(x,y,W,L,ang=0):return [pos(x,y,ang,u,v)for u,v in((-W/2,-L/2),(W/2,-L/2),(W/2,L/2),(-W/2,L/2))]
def edges(p):return list(zip(p,p[1:]+p[:1]))
def sub(a,b):return(a[0]-b[0],a[1]-b[1])
def dot(a,b):return a[0]*b[0]+a[1]*b[1]
def cross(a,b):return a[0]*b[1]-a[1]*b[0]
def inside(p,Q):return all(cross(sub(b,a),sub(p,a))>=-1e-8 for a,b in edges(Q))or all(cross(sub(b,a),sub(p,a))<=1e-8 for a,b in edges(Q))
def pointseg(p,a,b):
 d=sub(b,a);L=dot(d,d);t=max(0,min(1,dot(sub(p,a),d)/L))if L else 0
 return math.hypot(p[0]-a[0]-t*d[0],p[1]-a[1]-t*d[1])
def segdist(a,b,c,d):
 u=sub(b,a);v=sub(d,c);q=sub(c,a);k=cross(u,v)
 if abs(k)>1e-10 and 0<=cross(q,v)/k<=1 and 0<=cross(q,u)/k<=1:return 0.
 return min(pointseg(a,c,d),pointseg(b,c,d),pointseg(c,a,b),pointseg(d,a,b))
def bb(Q):return(min(p[0]for p in Q),min(p[1]for p in Q),max(p[0]for p in Q),max(p[1]for p in Q))
def bgap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))
def pd(A,B):
 if inside(A[0],B)or inside(B[0],A):return 0.
 return min(segdist(a,b,c,d)for a,b in edges(A)for c,d in edges(B))
def pl(A,Q):
 if any(inside(p,A)for p in Q):return 0.
 return min(segdist(a,b,c,d)for a,b in edges(A)for c,d in zip(Q,Q[1:]))
def grid(x,y,ang,W,L,pitch=1.):
 nx,ny=math.ceil(W/pitch),math.ceil(L/pitch)
 return [pos(x,y,ang,-W/2+W*i/nx,-L/2+L*j/ny)for i in range(nx+1)for j in range(ny+1)]
west=load(DOC/'chernokorye-west-massing-v3.json');protected=dict(west['protected_roof_shells']);assert len(protected)==14
for q in west['lots']:
 assert 'C1WestMass_'+q['id']+'_Shell'in names
 protected[q['id']]=q['whole_source_roof_polygon']
assert len(protected)==19
protected['ExistingK02Arch']=rect(10,22.5,6.4,8.2)
# Existing and future reserves separated. Protect rear pathway, every future courtyard infill component and square links.
reserves=dict(west['reserves'])
rear=load(DOC/'chernokorye-rear-court-plan-v4.json')
for i,q in enumerate(rear['segments']):
 if 'A'in q:reserves['RearV4_'+str(i)]=[q['A'][0],q['B'][0],q['B'][1],q['A'][1]]
 elif 'A_poly'in q:
  for j in(0,1):reserves[f'RearV4_{i}_{j}']=[q['A_poly'][j],q['B_poly'][j],q['B_poly'][j+1],q['A_poly'][j+1]]
inf=load(DOC/'chernokorye-rear-court-infill-v2.json');inf3p=DOC/'chernokorye-rear-court-infill-v3.json';assert sha(inf3p)=='A33F285DCA6585E0B34D700F0B519611E8E65BABE032C7F4DF3C0B5C46729569';inf3=load(inf3p)
for i,q in enumerate(inf['cells']):reserves['RearInfillV2_'+str(i)]=[q['A'][0],q['B'][0],q['B'][1],q['A'][1]]
for i,q in enumerate(inf['props']):reserves['RearInfillV2Prop'+str(i)]=rect(*q['xy'],1.4,1.4)if q['kind']=='tree'else rect(*q['xy'],*q['footprint_m'],q.get('yaw_local_deg',0))
for i,q in enumerate(inf3['cells']):reserves['RearInfillV3_'+str(i)]=[q['A'][0],q['B'][0],q['B'][1],q['A'][1]]
for i,q in enumerate(inf3['props']):reserves['RearInfillV3Prop'+str(i)]=rect(*q['xy'],1.4,1.4)if q['kind']=='tree'else rect(*q['xy'],*q['footprint_m'],q.get('yaw_local_deg',0))
sq=load(DOC/'chernokorye-public-square-b055-platform.json')
for i,q in enumerate(sq['links']):
 for j,(A,B)in enumerate(zip(q['points_pilot_m'],q['points_pilot_m'][1:])):
  dx,dy=B[0]-A[0],B[1]-A[1];reserves[f'B055Link{i}_{j}']=rect((A[0]+B[0])/2,(A[1]+B[1])/2,math.hypot(dx,dy)+.7,3.2,math.degrees(math.atan2(dy,dx)))
# Maintain contiguous light/courtyard margin for current west households too, not public rear court closure.
for q in west['lots']:reserves[q['id']+'_private_rear']=q['rear_court_polygon']
# Actual West surface triangles. For candidates direct to West network, recover real paver edge and Z by ray/triangle intersection.
w=load(D/'manual_west_t_saved.json');TR={};RT={}
for q in w['proof']['surface_records']:
 for v in q['union']:
  target=TR if v['kind']=='Paver'else RT if v['kind']=='Road'else None
  if target is not None:target[(v['cell'],v['triangle'])]=v['vertices']
assert TR and RT
tri=[(k,v,bb([p[:2]for p in v]))for k,v in TR.items()]
tri_all=[([p[:2]for p in v],bb([p[:2]for p in v]))for v in list(TR.values())+list(RT.values())]
# Frozen road centerlines: current pilot/East and West T (actual); future Hauliers and residential links remain reserves only.
network=load(DOC/'chernokorye-lower-street-network-v3.json');east=load(D/'manual_posad_stage2a_saved.json')
def hull(P):
 P=sorted(set(tuple(p)for p in P))
 def half(Q):
  r=[]
  for p in Q:
   while len(r)>1 and cross(sub(r[-1],r[-2]),sub(p,r[-1]))<=0:r.pop()
   r.append(p)
  return r
 return half(P)[:-1]+half(P[::-1])[:-1]
reserves['FutureEastMergeJunction']=hull(network['east_merge']['patch_outer_provisional'])
roads={
 'Current_Porters':[(-33.,12.4),(33.,12.4)],
 'Current_East':[tuple(p[:2])for p in east['proof']['road']['points']],
 'Current_WestT':[(-53.,12.4),(-33.,12.4)],
 'Current_Market':[tuple(q['p'])for q in network['roads']['Market']['rows']],
 'Current_Stub':[(-43.,12.4),(-43.,-7.6)],
 'Future_Hauliers':[tuple(q['p'])for q in network['roads']['Hauliers']['rows'] if q['s']>=10.0],
 'Future_Residential_R1':[(-17,-29),(-18,-40),(-18,-53)],
 'Future_Residential_R2':[(7,-30),(5,-42),(4,-53)],
 'Future_Residential_Link':[(-18,-53),(-6,-51),(4,-53)],
 'Future_B055Feeder':[(-29,-40),(-24,-40),(-18,-40)],
}
# Simplify near-collinear sampled centerlines for fast conservative screening. Exact raw vertices retained for selected-check.
def shrink(p,tol=.08):
 if len(p)<3:return p
 out=[p[0]];start=0
 while start<len(p)-1:
  last=start+1
  for end in range(start+2,len(p)):
   if max(pointseg(v,p[start],p[end])for v in p[start+1:end])>tol:break
   last=end
  out.append(p[last]);start=last
 return out
roadsmall={k:shrink(v)for k,v in roads.items()}
# Sample with local tangent around stations; no automatic corners / no new spline creation.
def stations(P,pitch=3.0):
 dist=[0.]
 for a,b in zip(P,P[1:]):dist.append(dist[-1]+math.dist(a,b))
 def at(d):
  for i,(a,b)in enumerate(zip(dist,dist[1:])):
   if d<=b or i==len(dist)-2:
    t=(d-a)/(b-a)if b>a else 0.;return tuple(P[i][k]+t*(P[i+1][k]-P[i][k])for k in(0,1))
 for d in [2+i*pitch for i in range(max(0,math.floor((dist[-1]-4)/pitch)+1))]:
  p=at(d);a=at(max(0,d-1.1));b=at(min(dist[-1],d+1.1));ang=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]));yield d,p,ang
B=ART/'LowerPosadBlockoutCatalog/manifest.json';V=ART/'VariedPosadKit/manifest.json';cat={v['catalog_code']:(k,v,'LowerPosadBlockoutCatalog')for k,v in load(B).items()};cat.update({k.split('_')[-1]:(k,v,'VariedPosadKit')for k,v in load(V).items()})
def extents(m):
 return [[min(p['bounds_local_m'][0][i]+p['pivot_source_m'][i]for p in m['parts'])for i in range(3)],[max(p['bounds_local_m'][1][i]+p['pivot_source_m'][i]for p in m['parts'])for i in range(3)]]
def porch_ray(A,dir):
 hits=[]
 for k,v,box in tri:
  if bgap(box,bb([A,(A[0]+dir[0]*12,A[1]+dir[1]*12)]))>.001:continue
  for a,b in zip(v,v[1:]+v[:1]):
   e=sub(b,a);q=sub(a,A);det=cross(dir,e)
   if abs(det)<1e-9:continue
   t=cross(q,e)/det;u=cross(q,dir)/det
   if -1e-8<=u<=1+1e-8 and 0<=t<=12:hits.append((t,a[2]+u*(b[2]-a[2]),k))
 return min(hits,key=lambda p:p[0])if hits else None
# Rail exact previous source exclusion helpers read only, latest physical actual world AABBs.
env={};exec((DOC/'chernokorye-stage2-rail-exclusion.py').read_text(encoding='utf-8-sig').split('areas={}')[0],env)
rail=load(D/'west_massing_live_rail_exclusion.json')['actual_bounds']
def rail_proof(polys):
 boxes=[bb([world(*p)[:2]for p in poly])for poly in polys]
 gap=min((bgap(a,b)/100,n)for a in boxes for n,b in rail.items())
 P=[[env['oldlocal'](*p)for p in poly]for poly in polys]
 clearance={'actual_ballast':min(env['pd'](p,env['ballastrect'])for p in P),'haul_reserved':min(env['pl'](p,env['full'])-6 for p in P),'depot_reserved':min(env['pd'](p,env['depotrect'])-5 for p in P),'ring_reserved':min(env['pl'](p,env['ringline'])-6 for p in P),'cavern_reserved':min(env['pl'](p,env['caveline'])-20 for p in P)}
 return gap,clearance
# Frozen exclusion rectangles cheap screening.
allblocks={**protected,**reserves};bs=[(k,v,bb(v))for k,v in allblocks.items()]
def clearance(A,items,cap=50):
 a=bb(A);near=cap;name=None
 for k,B,b in items:
  if bgap(a,b)>=near:continue
  d=pd(A,B)
  if d<near:near=d;name=k
  if d<.08:break
 return near,name
def candidate(road,dist,p,ang,side,offset,code,full=False):
 key,m,folder=cat[code];W,L=m['footprint_m'];rot=ang+(180 if side<0 else 0)
 x,y=pos(*p,rot,0,offset+L/2);A=rect(x,y,W,L,rot);lo,hi=extents(m)
 whole=[pos(x,y,rot,u,-v)for u,v in((lo[0],lo[1]),(hi[0],lo[1]),(hi[0],hi[1]),(lo[0],hi[1]))]
 rearx,reary=pos(x,y,rot,0,L/2+1.75);rear=rect(rearx,reary,W,3.5,rot)
 d,n=clearance(whole,bs)
 if d<.20:return None
 dc,nc=clearance(rear,bs)
 if dc<.15:return None
 # All existing/future road carriage+sidewalk corridors must remain open. Grade/curvature not claimed.
 rds={}
 for k,Q in roadsmall.items():
  if bgap(bb(whole),bb(Q))>8 and bgap(bb(rear),bb(Q))>8:continue
  g=min(pl(whole,Q),pl(rear,Q))-(3.78+.08)
  rds[k]=g
  if g<.35:return None
 try:
  coords=grid(x,y,rot,W,L,1.0 if full else 2.0);samples=[H(*p)for p in coords];rc=grid(rearx,reary,rot,W,3.5,1.0 if full else 2.0);rear_s=[H(*p)for p in rc]
 except ValueError:return None
 if any(q[2]for q in samples+rear_s):return None
 z=[q[0]for q in samples];relief=max(z)-min(z)
 if relief>(1.50 if road.startswith('Current_') else 2.05):return None
 root=max(z)+.055
 doorlist=[]
 for q in m.get('window_and_door_voids',m.get('facade_openings',[])):
  if q['axis']!='Y' or q['side']!=1:continue
  k=q.get('kind','work_bay' if q['box'][2]==.2 else'window')
  if k not in ('pedestrian door','open shop/service bay','work_bay','carriage through passage'):continue
  a,b,z0,z1=q['box'];dx=(a+b)/2;pt=pos(x,y,rot,dx,-L/2);p0=pos(*p,rot,dx,3.78);slope='future estimated using terrain at road outer verge only'
  pe=porch_ray(pt,(-math.sin(math.radians(rot))*(-1),-math.cos(math.radians(rot)))) if road in ('Current_WestT','Current_Market','Current_Stub') and full else None
  # Direction toward street is rotated -Y = (sin, -cos).
  if pe:
   tt,ez,ti=pe;ey=pos(*pt,rot,0,-tt);run=tt;edge_source='saved exact West paver triangle '+str(ti)
  else:
   ey=p0;run=math.dist(pt,ey)
   try:ez=h(*ey)+.12
   except ValueError:return None
   edge_source='estimated verge from frozen terrain +.12; new live surface probe required'
  rise=root+z0-ez;N=math.ceil(max(0,rise)/.17);need=N*.26+1.2
  if full and (run<.5 or rise<-.20):return None
  if k in ('open shop/service bay','work_bay') and abs(rise/max(run,.001))>.125:return None
  if k=='pedestrian door' and need>run-.10 and rise>(1.30 if road.startswith('Current_') else 1.65):return None
  doorlist.append({'kind':k,'door_local':[pt[0],pt[1],root+z0],'door_clear_m':[b-a,z1-z0],'paver_or_verge':[ey[0],ey[1],ez],'approach_source':edge_source,'rise_m':rise,'run_m':run,'estimated_ramp_grade_pct':100*rise/max(run,.001),'estimated_min_risers':N,'straight_min_run_with_landing_m':need,'straight_nominal_fit':need<=run-.1})
 if not doorlist:return None
 score=relief+.045*offset+.32*max(abs(q['rise_m'])for q in doorlist)+(.55 if any(not q['straight_nominal_fit'] for q in doorlist)else 0)+(0 if road.startswith('Current_')else .18)+(.06 if code=='E6'else 0)
 record={'road':road,'station_m':dist,'station_xy':p,'catalog':code,'asset_key':key,'catalog_folder':folder,'root_local_xyz':[x,y,root],'root_world_cm':world(x,y,root),'yaw_world_deg':YAW+rot,'unit_scale':[1,1,1],'footprint_m':[W,L],'shell_polygon':A,'whole_source_roof_polygon':whole,'rear_court_polygon':rear,'ground_min':min(z),'ground_max':max(z),'ground_relief_m':relief,'grid_pitch_m':max(q[1]for q in samples),'sample_count':len(samples),'old_grid_obstruction_clear':True,'nearest_protected':[d,n],'nearest_rear_protected':[dc,nc],'road_corridor_margins':rds,'doors':doorlist,'score':score,'floor_levels_m':m.get('floor_levels_m',m.get('floor_z_m')),'stairs_reserve':m.get('stairs_reserve_m',m.get('stairs_openings')),'source_parts':m['parts'],'fresh_actual_probes_required':True}
 if full:
  if road.startswith('Current_West')or road in ('Current_Market','Current_Stub'):
   ad=bb(whole);near=min((pd(whole,v)for v,b in tri_all if bgap(ad,b)<10),default=100.);record['actual_West_surface_clearance_m']=near
   if near<.35:return None
  rr,rr2=rail_proof([whole,rear]);record['rail_actual_world_AABB_gap_m']=rr;record['rail_frozen_corridor_clearance_m']=rr2
  if rr[0]<15 or min(rr2.values())<=2:return None
  record['support_fill_m3_estimate']=W*L*(root-statistics.mean(z))
  record['support_requires_engineered_terrace_review']=relief>1.50
 return record
def main():
 raw=[]
 for road in ('Current_WestT','Current_Market','Current_Stub','Current_East','Future_Hauliers','Future_Residential_R1','Future_Residential_R2','Future_Residential_Link','Future_B055Feeder'):
  for d,p,a in stations(roads[road],3.0):
   for side in (-1,1):
    for offset in (5.6,6.2,7.2,8.2,9.2,10.2):
     for code in ('E6','F7','G8','K11','D5'):
      z=candidate(road,d,p,a,side,offset,code)
      if z:raw.append((z,side,offset,a))
 print('coarse candidates',collections.Counter(z['road']for z,_,_,_ in raw),flush=True)
 # Candidate selection: prioritize current network; conditional continuation lots grouped to avoid scatter.
 selected=[]
 for z,side,off,a in sorted(raw,key=lambda v:(0 if v[0]['road'].startswith('Current_')else 1 if v[0]['road']=='Future_Hauliers' and v[0]['station_m']<52 else 2,v[0]['score']+(.05 if v[0]['catalog']=='E6' else 0))):
  if len(selected)>=10:break
  if z['catalog']=='E6' and sum(q['catalog']=='E6'for q in selected)>=4:continue
  if not z['road'].startswith('Current_') and sum(q['road'].startswith('Future_')for q in selected)>=7:continue
  if z['road'] not in ('Future_Hauliers','Current_Market','Current_Stub','Current_WestT','Current_East') and sum(q['road']==z['road']for q in selected)>=2:continue
  if any(pd(z['whole_source_roof_polygon'],q['whole_source_roof_polygon'])<.30 or pd(z['rear_court_polygon'],q['whole_source_roof_polygon'])<.25 or pd(z['whole_source_roof_polygon'],q['rear_court_polygon'])<.25 or pd(z['rear_court_polygon'],q['rear_court_polygon'])<.08 for q in selected):continue
  q=candidate(z['road'],z['station_m'],z['station_xy'],a,side,off,z['catalog'],True)
  if q:
   q['id']='NEXT_'+str(len(selected)+1).zfill(2)+'_'+q['catalog'];q['status']='DIRECT_CURRENT_FRONTAGE_OFFLINE_RESERVE'if q['road'].startswith('Current_')else'CONDITIONAL_FUTURE_CONNECTED_STREET_RESERVE'
   q['approach_review']=('ENGINEERED_TERRACE_OR_SPLIT_STAIR_REQUIRED' if max(v['rise_m']for v in q['doors'])>1.65 else 'PARALLEL_STAIRS_OR_REVISED_SETBACK_REQUIRED' if any(not v['straight_nominal_fit']for v in q['doors']) else 'NOMINAL_STRAIGHT_FIT_BUT_ACTUAL_SEAM_CAPSULE_REQUIRED')
   selected.append(q);print(q['id'],q['road'],q['root_local_xyz'],q['ground_relief_m'],q['rail_actual_world_AABB_gap_m'],q['doors'],flush=True)
 result={'status':'OFFLINE_MEASURED_GRID_RESERVES_NOT_PLACEMENT_APPROVAL','baseline_map_sha256':sha(mapcopy),'baseline_snapshot_sha256':sha(snap),'baseline_actor_count':297,'protected_house_count':19,'survey_sha256':sha(P),'west_massing_saved_sha256':sha(saved),'source_manifest_sha256':{B.parent.name:sha(B),V.parent.name:sha(V)},'rail_current_proof_sha256':sha(D/'west_massing_live_rail_exclusion.json'),'rear_infill_v2_sha256':sha(DOC/'chernokorye-rear-court-infill-v2.json'),'rear_infill_v3_sha256':sha(inf3p),'screened_counts_by_road':dict(collections.Counter(z['road']for z,_,_,_ in raw)),'lots':selected,'protected':protected,'reserves':reserves,'road_centerlines':roads,'limitations':['Latest source survey terrain samples predate some accepted new city assets; exact saved snapshot/19 footprints/road/rear reserve used for screening. Repeat actual landscape-only+top probes live before enabling placement.','Direct West paver triangle intersection is actual recorded surface, but new approaching ramp/stair and threshold require live support and capsule checks. East curb/road verge is estimated unless new live exact paver probe; no new paver geometry inferred.','Hauliers and residential rows require native connected T/Y design, minR~14m, measured grades/crossfall, cart and pedestrian passage, no abrupt corners; conditional reservations only.','Keep court/market/square/rail captured margins, no modifications to existing actors; recheck all current actor bounds and rail route hashes. Whole source unit scale only; all six blockouts are not finalized interiors.']}
 out=DOC/'chernokorye-lower-massing-next-reserves-v1.json';out.write_text(json.dumps(result,indent=2),encoding='utf-8')
 print('RESULT',len(selected),sha(out),flush=True)
if __name__=='__main__':main()



