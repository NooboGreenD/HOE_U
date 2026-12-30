"""Integrated lower residential massing reserve: actual measured terrain wherever present; no map/write/placement except new report."""
import json,math,pathlib,hashlib,itertools
R=pathlib.Path(r'E:\HOE_5\HOE_U');DOC=R/'docs/w04';D=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();S=D/'lower_posad_stage2_candidate_survey.json';G={(q['x'],q['y']):q for q in json.load(open(S))['coarse_2m_targeted_1m']};assert len(G)==7219
NET=DOC/'chernokorye-lower-street-network-v3.json';net=json.load(open(NET));HIST=D/'next_hauliers_actual_route_survey.json';hist=json.load(open(HIST));assert hist['status']=='ACTUAL_READONLY_ROUTE_SURVEY_COMPLETE_CONDITIONAL_ONLY'and len(hist['route_sections'])==133
CAT=R/'tools/art/w04/house_catalog_candidate/LowerPosadBlockoutCatalog/manifest.json';catalog={q['catalog_code']:q for q in json.load(open(CAT)).values()};saved=D/'rear_infill_v5_saved_snapshot.json';assert len(json.load(open(saved)))==300;BASE=D/'RearInfillV5_SavedBeforeNext.umap';assert sha(BASE)=='B823184186B362D4F764C462AFF1DFAAFBE2045ED93C433FF7D7C0B30E67F4C6'
E={};exec((DOC/'chernokorye-rear-court-infill-v2.py').read_text(encoding='utf-8-sig').split('thresholds={}')[0],E);H=E['H'];clip=E['clip'];area=E['area'];r={};exec((DOC/'chernokorye-stage2-rail-exclusion.py').read_text(encoding='utf-8-sig').split('areas={}')[0],r)
def sample(x,y):
 try:return H(x,y)
 except:return None
def rect(x,y,w,h,ang=0):t=math.radians(ang);c,s=math.cos(t),math.sin(t);return [(x+u*c-v*s,y+u*s+v*c)for u,v in((-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2))]
def poly_gap(a,b):return r['pd'](a,b)
def railway(polys):
 rr={}
 for key in('ballastrect','depotrect'):rr[key]=min(r['pd']([r['oldlocal'](*v)for v in poly],r[key])for poly in polys)-(5 if key=='depotrect'else 0)
 for key,b in(('full',6),('ringline',6),('caveline',20)):rr[key]=min(r['pl']([r['oldlocal'](*v)for v in poly],r[key])-b for poly in polys)
 return rr

def road_candidate(id,control,kind='street',status='conditional'):
 rows=[];polys=[];last=None;s=0.;grades=[];cross=[]
 for A,B in zip(control,control[1:]):
  dx,dy=B[0]-A[0],B[1]-A[1];L=math.hypot(dx,dy);n=math.ceil(L);nx,ny=-dy/L,dx/L;polys.append(rect((A[0]+B[0])/2,(A[1]+B[1])/2,L,8.6 if kind=='street'else 3.2,math.degrees(math.atan2(dy,dx))))
  for i in range(n+1):
   if i==0 and rows:continue
   x,y=A[0]+dx*i/n,A[1]+dy*i/n;ofs=(-4.3,-3.78,-2.4,0,2.4,3.78,4.3)if kind=='street'else(-1.6,0,1.6);v=[sample(x+nx*t,y+ny*t)for t in ofs];cur=dict(xy=[x,y],offsets=ofs,terrain_z=v,station=s+L*i/n);rows.append(cur)
   if all(a is not None for a in v):cross.append(abs(v[-1]-v[0])/(ofs[-1]-ofs[0])*100)
   if last and last['terrain_z'][len(last['terrain_z'])//2]is not None and v[len(v)//2]is not None:grades.append(abs(v[len(v)//2]-last['terrain_z'][len(last['terrain_z'])//2])/(cur['station']-last['station'])*100)
   last=cur
  s+=L
 return dict(id=id,kind=kind,status=status,control=control,rows=rows,length_m=s,screen_max_longitudinal_pct=max(grades,default=None),screen_max_crossfall_pct=max(cross,default=None),missing_station_count=sum(any(v is None for v in q['terrain_z'])for q in rows),polygons=polys,rail_exclusion=railway(polys))
def hauly(x):q=min(net['roads']['Hauliers']['rows'],key=lambda p:abs(p['p'][0]-x));return q['p']
# Main east-west Hauliers remains separately conditional. Two local residential spines instead of a mythical third railroad-size arterial.
X1=-18.;X2=17.;lower=-66.;roads=[road_candidate('R1_B055_Right',[(X1,hauly(X1)[1]),(X1,lower)]),road_candidate('R2_Parallel',[(X2,hauly(X2)[1]),(X2,lower)]),road_candidate('LowerCrosslink',[(X1,lower),(-1,lower),(X2,lower)],status='FRESH_TERRAIN_REQUIRED'),road_candidate('B055_RightTurn', [(-29,-40),(-24,-40),(X1,-40)],'pedestrian_feeder'),road_candidate('GardenLowerArrivalReserve',[(X2,lower),(35,lower),(44,lower-3)],'pedestrian_feeder',status='FRESH_TERRAIN_AND_EXISTING_GARDEN_ANCHOR_REQUIRED')]
# 18 whole-scale reserve lots, not placement. Streets first; north Hauliers branch conditional. Separation avoids two back-to-back deep rows and preserves rear service zone.
lots=[]
def lot(id,code,x,y,yaw,road,stage):
 q=catalog[code];W,L=q['footprint_m'];poly=rect(x,y,W,L,yaw);probe=[];t=math.radians(yaw);c,s=math.cos(t),math.sin(t)
 for i in range(math.ceil(W)+1):
  for j in range(math.ceil(L)+1):
   u=-W/2+W*i/math.ceil(W);v=-L/2+L*j/math.ceil(L);xx,yy=x+u*c-v*s,y+u*s+v*c;probe.append([xx,yy,sample(xx,yy)])
 vals=[a[2]for a in probe if a[2]is not None];miss=len(probe)-len(vals);relief=max(vals)-min(vals)if vals else None;root=max(vals)+.055 if vals and not miss else None;condition='FRESH_SURVEY_REQUIRED'if miss else ('MEASURED_CONDITIONAL_PLATFORM_FIT'if relief<=1.65 else 'MEASURED_REQUIRES_TERRACE_OR_REPOSITION');assert code in catalog
 lots.append(dict(id=id,catalog=code,mesh_set=q['name'],footprint_m=[W,L],center_xy=[x,y],yaw_local_deg=yaw,street_face_source='+Y',root_high_ground_if_complete_m=root,relief_screen_m=relief,terrain_missing=miss,terrain_probe_count=len(probe),condition=condition,stage=stage,frontage_road=road,polygon=poly,actual_probe_points=probe,rail_exclusion=railway([poly]),rooms_later=True,no_scaling=True))
rows=[('R1W',X1,-1,[('E6',-49.5),('E6',-57.)]),('R1E',X1,1,[('E6',-38.5),('K11',-47.2),('E6',-56.)]),('R2W',X2,-1,[('K11',-39.5),('E6',-48.3),('E6',-56.2)]),('R2E',X2,1,[('E6',-38.5),('F7',-46.6),('J10',-55.)])]
for row,x,sign,L in rows:
 for i,(code,y)in enumerate(L):depth=catalog[code]['footprint_m'][1];lot(f'{row}_{i+1}',code,x+sign*(3.78+1.4+depth/2),y,90 if sign>0 else -90,row[:2],1 if row in ('R1W','R1E','R2W')else 2)
for i,(code,x)in enumerate([('E6',-7.5),('K11',2.2),('H9',31.)]):depth=catalog[code]['footprint_m'][1];lot('HAUL_N'+str(i+1),code,x,hauly(x)[1]+3.78+1.9+depth/2,180,'Hauliers',1)
for i,(code,x)in enumerate([('E6',-10.5),('F7',-2.),('E6',6.5),('G8',27.)]):depth=catalog[code]['footprint_m'][1];lot('LOWER_S'+str(i+1),code,x,lower-3.78-1.6-depth/2,0,'LowerCrosslink_or_GardenLowerArrival',3)
assert len(lots)==18
# Exact parcel polygons must never overlap one another or reserved civic square. Road interfaces intentionally connected by actual survey, not automatic generation.
square=rect(-34,-39.3,10,6,135);pair=[]
for i,a in enumerate(lots):
 assert abs(area(clip(a['polygon'],square)))<1e-7,a['id']
 for b in lots[i+1:]:
  overlap=abs(area(clip(a['polygon'],b['polygon'])))
  if overlap>1e-7:pair.append((a['id'],b['id'],overlap))
assert not pair,pair
# Existing exact city protection from saved main plan, east parcel and West massing geometry. Still require real actor footprint/bounds on actual candidate.
accepted=[]
for q in json.load(open(D/'manual_posad_pilot_result.json'))['homes']:
 if q.get('root'):
  x,y,_=q['root'];accepted.append((q['id'],rect(x,y,8.5 if q['family']=='A'else 9.5,10.5 if q['family']=='A'else 11.2)))
for q in json.load(open(DOC/'chernokorye-west-massing-v3.json'))['lots']:
 x,y=q['root_local_xyz'][:2] if 'root_local_xyz'in q else q['root'][:2];W,L=q['footprint_m'] if 'footprint_m'in q else q['dimensions_m'];accepted.append((q['id'],rect(x,y,W,L)))
# Don't assume reserve polygons are surveyed occupancy; boundary evidence report strict no-map and real actor labels required.
allpolys=[q['polygon']for q in lots]+[p for q in roads for p in q['polygons']]+[square];rail=railway(allpolys)
res=dict(status='INTEGRATED_LOWER_CITY_RESERVE_NOT_PLACEMENT',current_saved_map_sha256=sha(BASE),current_saved_snapshot_sha256=sha(saved),current_actor_count=300,source_hashes={k:sha(v)for k,v in [('terrain',S),('street_network',NET),('hauliers',HIST),('catalog',CAT)]},roads=roads,lots=lots,rail_offline_minimums_m=rail,stage_order=['A: Hauliers approved route grade/actual junctions first; connect R1/R2 north arms (no dead-end layout claimed), survey B055 feeder; massing only exact safe portions','B: R1/R2 connected southern crosslink after fresh terrain; inner street parcels and terraces, then outer north and east rows after retaining fits','C: Lower arrival/garden approach beyond urban last street; lower entrance and actual terrain terraces uphill as user approved; southern four whole-building reserves survey before fit'],B055=dict(center=[-34,-39.3],square_preserved=True,feeder='right-turn pedestrian route only, actual square platform and 1.8m link require verified institution frontage'),garden=dict(semantic='further right/outward from last urban row; lower-end arrival from street, terraced pedestrian paths/stairs uphill, actual map anchor/terrain require survey',no_move_without_actual_anchor=True),fresh_survey_envelope=[-40,-86,55,-26],notes=['18 full-size reservations, no building placed. Historic measurement screening cannot attest current occupied surfaces. Road turn nodes need actual T junction approach, no tight corner generation; lower crosslink and garden beyond prior frozen survey are unsurveyed.','Do not mistake terrain relief for approved foundation: >1.65m rejects ordinary blockout fit; a designed terrace/stepped support/cut-fill on candidate only is a separate engineering decision. Preserve 19 existing homes, true doors/lane, rear courtyard and accepted roads.','Hauliers still conditional separate engineering route; no claimed vehicle continuity until actual joined. Training ground and gardens exact geographic orientation require live anchors.'])
out=DOC/'chernokorye-lower-integrated-urban-reserve-v1.json';assert not out.exists();out.write_text(json.dumps(res,indent=2),encoding='utf8');print(sha(out),'lots',len(lots),'rail',rail);print([(q['id'],q['relief_screen_m'],q['terrain_missing'],q['condition'])for q in lots]);print([(q['id'],q['screen_max_longitudinal_pct'],q['screen_max_crossfall_pct'],q['missing_station_count'])for q in roads])
