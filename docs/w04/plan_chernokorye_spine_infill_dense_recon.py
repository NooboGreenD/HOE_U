"""Connected dense-reprobe windows for unsampled mid-spine, NOT proposed building support/placement."""
import json,math,hashlib,importlib.util,bisect
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U/docs/w04');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
S=D/'ActualCorridor-20261230_042927.json';F=D/'intermediate_terrace_actual_prefit.json';A=R/'chernokorye-intermediate-public-spine-v1.json';I=R/'chernokorye-spine-infill-reserves-v2.json'
assert sha(S)=='0DAD392A706B19381E87DA596C97E645B5D9BA5867C932CDD4CB104283D8B3FC' and sha(F)=='47B1F970B2BD0434DEB870DD427071511C1B4069675B0D1BAF5AACE85EF95587' and sha(A)=='9C1662973B41DB006F4A1EE81EA075EE6DFBCBD9D47EF9A3BD5FC7A4D6737C5B' and sha(I)=='99EDD8A934DC202AD15445C9563C98B55D452781E131C338ADD1AA64CE076E81'
s,f,a,i=read(S),read(F),read(A),read(I);Mpath=R/'fit_chernokorye_intermediate_terrace_massing.py';spec=importlib.util.spec_from_file_location('terrace',Mpath);M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
broad=next(q for q in s['rows']if q['name']=='BroadCorridorTerrainCurrent');bounds=broad['bounds'];H,_=M.make_grid(broad);rows=a['rows'];ss=[q['station_m']for q in rows];protected=[]
for q,r in zip(rows,rows[1:]):
 x,y=q['center_xy'];X,Y=r['center_xy'];protected.append(M.rect((x+X)/2,(y+Y)/2,math.dist((x,y),(X,Y))+.10,max(q['width_m'],r['width_m'])+.6,math.degrees(math.atan2(Y-y,X-x))))
for g in f['groups']:
 if not g['lots']:continue
 protected.append(g['road']['polygon'])
 for q in g['lots']:
  protected.append(q['roof_polygon_upper_local']);W,L=q['footprint_m'];x,y=q['center_upper_local'];ang=q['yaw_upper_local_deg'];X,Y=M.pose(x,y,ang,0,-1.2);protected.append(M.rect(X,Y,W+1.2,L+3.4,ang))
for q in i['lots']:protected.append(q['protected_whole_envelope'])
for q in s['rows']:
 if q['name']in('Historical_ore','Historical_supply'):protected+=M.path_polys(q['control_points'],12.)
 if q['name']in('IndustrialLiftAndShaftReserve','UpperCliffShelfTransition','CivicAndUpperGateApproach'):
  x0,x1,y0,y1=q['bounds'];protected.append(M.rect((x0+x1)/2,(y0+y1)/2,x1-x0,y1-y0,0))
for u,v in zip(a['freight_west_spur_reserved'],a['freight_west_spur_reserved'][1:]):protected.append(M.rect((u[0]+v[0])/2,(u[1]+v[1])/2,math.dist(u,v)+1,8.,math.degrees(math.atan2(v[1]-u[1],v[0]-u[0]))))
def route(st):
 k=min(len(rows)-2,max(0,bisect.bisect_right(ss,st)-1));q,r=rows[k:k+2];t=(st-q['station_m'])/(r['station_m']-q['station_m']);x,y=[v+t*(w-v)for v,w in zip(q['center_xy'],r['center_xy'])];ang=math.degrees(math.atan2(r['center_xy'][1]-q['center_xy'][1],r['center_xy'][0]-q['center_xy'][0]));return x,y,ang,q['width_m']+t*(r['width_m']-q['width_m']),q['center_screen_z']+t*(r['center_screen_z']-q['center_screen_z'])
cands=[];codes=['E6','F7','K11','G8','H9']
for st in range(190,346,5):
 x,y,ang,width,z=route(st)
 if abs((route(st+4)[2]-route(st-4)[2]+180)%360-180)>25:continue
 for side in(-1,1):
  for code in codes:
   W,L=M.catalog[code]['footprint_m'];setback=3.0;X,Y=M.pose(x,y,ang,0,side*(width/2+setback+L/2));yaw=ang+(180 if side>0 else 0);xx,yy=M.pose(X,Y,yaw,0,-1.75);yard=M.rect(xx,yy,W+1.2,L+3.5,yaw);bb=M.box(yard)
   # Entire candidate window needs new terrain; where historical grid covers it and is blocked, do not treat as unknown.
   if any(M.intersects(yard,P)for P in protected):continue
   probe=[*yard,(X,Y)];unknown=sum(not(bounds[0]<=u<=bounds[1]and bounds[2]<=v<=bounds[3])for u,v in probe)
   if unknown<3 or any(H(u,v)is None for u,v in probe if bounds[0]<=u<=bounds[1]and bounds[2]<=v<=bounds[3]):continue
   edge=M.pose(x,y,ang,0,side*width/2);bb=M.box(yard+[edge]);win=[bb[0]-.8,bb[2]+.8,bb[1]-.8,bb[3]+.8];cands.append({'station_m':st,'side':side,'catalog_probe':code,'footprint_probe_m':[W,L],'center_upper_local':[X,Y],'yaw_upper_local_deg':yaw,'source_route_center':[x,y,z],'front_setback_m':setback,'prospective_whole_yard_polygon':yard,'dense_window_bounds_upper_local':win,'unknown_point_count':unknown,'status':'UNSURVEYED_DENSE_REPROBE_ONLY'})
# Prioritize spread and 5 mixed types; no terrain assumption. Nonoverlapping windows adjacent to same spine.
chosen=[];count={k:0 for k in codes};bins={}
while cands and len(chosen)<16:
 q=min(cands,key=lambda q:(bins.get(q['station_m']//20,0)*2+count[q['catalog_probe']]*.40,-q['unknown_point_count']*.01,q['station_m']));cands.remove(q)
 if any(M.intersects(q['prospective_whole_yard_polygon'],v['prospective_whole_yard_polygon'])for v in chosen):continue
 chosen.append(q);count[q['catalog_probe']]+=1;bins[q['station_m']//20]=bins.get(q['station_m']//20,0)+1
chosen.sort(key=lambda q:q['station_m'])
for n,q in enumerate(chosen):q.update(id=f'SpineRecon_{n+1:02d}',dense_probe_pitch_m=1.,height_support=None,placement_not_approved=True)
out={'status':'BOUNDED_CONNECTED_DENSE_SURVEY_ONLY_NO_TERRAIN_SUPPORT_CLAIM','actual_spine_sha256':sha(A),'prior_prefit_sha256':sha(F),'strict_actual_infill_sha256':sha(I),'frame_cm_yaw':a['frame_cm_yaw'],'known_infill_count':len(i['lots']),'recon_windows':chosen,'total_potential_homes_after_actual_reprobe':len(i['lots'])+len(chosen),'scope':'Actual spine adjacency only; house site ground unavailable outside old Y185 broad survey. Whole candidate windows protect freight, planned roofs/yards, pads and main spine. NO ground datum, support or placement claim.'}
dest=R/'chernokorye-spine-dense-infill-recon-v1.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('RECON WINDOWS',len(chosen),count,'SHA',sha(dest))