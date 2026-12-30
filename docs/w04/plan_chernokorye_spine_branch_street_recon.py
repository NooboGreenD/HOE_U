"""Bounded branching street survey reserves, not designed road or placement. Exact protected roof/yard polygons."""
import json,math,hashlib,importlib.util,bisect,collections
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
P=D/'spine_infill_dense_actual_prefit.json';A=DOC/'chernokorye-intermediate-public-spine-v1.json';assert sha(P)=='FAA6AD10ED81084C967CE4C2BC7728B8695D4F16AF04A79EA581CFB6F929D4AD'and sha(A)=='9C1662973B41DB006F4A1EE81EA075EE6DFBCBD9D47EF9A3BD5FC7A4D6737C5B';p,a=read(P),read(A);mp=DOC/'fit_chernokorye_intermediate_terrace_massing.py';assert sha(mp)=='375CE48C28D78A31457FEA6392BF20F4AEE8B2C1EE96F37971E65ACE3E6FF8AE';sp=importlib.util.spec_from_file_location('terrace',mp);M=importlib.util.module_from_spec(sp);sp.loader.exec_module(M)
rows=a['rows'];ss=[v['station_m']for v in rows];protected=p['protected_road_polygons']+[z['protected_whole_envelope']for z in p['groups'][0]['lots']];path_parts=[]
for j,(v,w) in enumerate(zip(rows,rows[1:])):
 if math.dist(v['center_xy'],w['center_xy'])>1e-8:
  x,y=v['center_xy'];X,Y=w['center_xy'];path_parts.append(M.rect((x+X)/2,(y+Y)/2,math.dist((x,y),(X,Y))+.10,max(v['width_m'],w['width_m'])+.6,math.degrees(math.atan2(Y-y,X-x))))
# First N polygons of dense fit are exactly the path segments in same order. Only actual node intersection is allowed.
assert protected[:len(path_parts)]==[list(map(list,z))for z in path_parts];hard=protected[len(path_parts):]
def route(st):
 k=min(len(rows)-2,max(0,bisect.bisect_right(ss,st)-1));v,w=rows[k:k+2];t=(st-v['station_m'])/(w['station_m']-v['station_m']);x,y=[p+t*(r-p) for p,r in zip(v['center_xy'],w['center_xy'])];ang=math.degrees(math.atan2(w['center_xy'][1]-v['center_xy'][1],w['center_xy'][0]-v['center_xy'][0]));return x,y,ang,v['width_m']+t*(w['width_m']-v['width_m']),v['center_screen_z']+t*(w['center_screen_z']-v['center_screen_z'])
def strip(A,B,w):return M.rect((A[0]+B[0])/2,(A[1]+B[1])/2,math.dist(A,B),w,math.degrees(math.atan2(B[1]-A[1],B[0]-A[0])))
old=read(D/'ActualCorridor-20261230_042927.json');broad=next(v for v in old['rows']if v['name']=='BroadCorridorTerrainCurrent');H,_=M.make_grid(broad)
options=[]
for st in range(50,350,5):
 x,y,ang,width,z=route(st)
 if abs((route(st+4)[2]-route(st-4)[2]+180)%360-180)>25:continue
 for side in(-1,1):
  for turn in(35,55,75,105,125,145):
   yaw=ang+side*turn;u=math.cos(math.radians(yaw));v=math.sin(math.radians(yaw));A=(x,y)
   for length in(45.,55.,65.):
    B=(x+u*length,y+v*length);C=(x+u*6,y+v*6);road=strip(A,B,3.8);tail=strip(C,B,3.8)
    if any(M.intersects(road,P)for P in hard)or any(M.intersects(tail,P)for P in path_parts):continue
    # Whole 4–8 individual narrow/medium parcels, behind both sides of street. Preserve existing roofs, yards, spine.
    lots=[]
    for sgn in(-1,1):
     cursor=8.5;idx=0
     while cursor+7.5<length-2.:
      code=('E6','K11','F7')[idx%3];W,L=M.catalog[code]['footprint_m'];xc=cursor+W/2;xc0,yc0=M.pose(x,y,yaw,xc,sgn*(1.9+1.6+L/2));heading=yaw+(180 if sgn>0 else 0);X,Y=M.pose(xc0,yc0,heading,0,-1.2);yard=M.rect(X,Y,W+.65,L+2.4,heading)
      if not any(M.intersects(yard,P)for P in protected)and not any(M.intersects(yard,q['parcel_polygon'])for q in lots):lots.append(dict(catalog_probe=code,footprint_m=[W,L],center_upper_local=[xc0,yc0],yaw_upper_local_deg=heading,parcel_polygon=yard));cursor+=W+1.;idx+=1
      else:cursor+=2.
    if len(lots)<4:continue
    # No interpolation extrapolation: grade from sparse terrain is diagnostic only; unknown acceptable as survey reserve.
    sample=[(x+u*t,y+v*t,H(x+u*t,y+v*t,True))for t in M.seq(5,length,5.)];known=[v for v in sample if v[2] is not None];grades=[abs(B[2]-A[2])/math.dist(A[:2],B[:2])*100 for A,B in zip(known,known[1:])];mx=max(grades,default=None)
    if mx is not None and mx>35:continue
    lots=lots[:8];bb=M.box(road+[pt for q in lots for pt in q['parcel_polygon']]);window=[bb[0]-1.5,bb[2]+1.5,bb[1]-1.5,bb[3]+1.5];options.append(dict(station_m=st,side=side,start_xy=list(A),end_xy=list(B),road_width_m=3.2,road_reserve_polygon=road,source_spine_center_z=z,route_length_m=length,roof_lots=lots,window=window,coarse_grade_max_pct=mx,coarse_samples_known=len(known),coarse_samples_total=len(sample),status='DENSE_TERRAIN_SURVEY_ONLY_NO_FIT'))
chosen=[]
for lower,upper in ((50,165),(165,255),(255,350)):
 c=[v for v in options if lower<=v['station_m']<upper and all(not M.intersects(v['road_reserve_polygon'],w['road_reserve_polygon']) and not any(M.intersects(q['parcel_polygon'],z['parcel_polygon'])for q in v['roof_lots']for z in w['roof_lots']) for w in chosen)]
 if c:chosen.append(max(c,key=lambda v:(len(v['roof_lots']),-(v['coarse_grade_max_pct']if v['coarse_grade_max_pct'] is not None else 20),-v['route_length_m'])))
for j,v in enumerate(chosen,1):v['name']=f'SpineBranchRecon_{j:02d}';v['terrain_grid_pitch_m']=1.5
out=dict(status='SPINE_BRANCH_STREET_BOUNDED_RECON_NO_GROUND_FIT',frame_cm_yaw=p['frame_cm_yaw'],source_spine_sha256=sha(DOC/'chernokorye-intermediate-public-spine-v1.json'),source_dense_fit_sha256=sha(D/'spine_infill_dense_actual_prefit.json'),option_count=len(options),branches=chosen,scope='Survey reserves only; expected 3.2m pedestrian street, route ties/grade/retaining structure and actual 4–8 contiguous whole-house parcels need fresh actual terrain and occupancy. Existing spine must remain exact.')
dest=DOC/'chernokorye-spine-branch-street-recon-v1.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('BRANCHES',len(options),[(v['name'],v['station_m'],len(v['roof_lots']),v['coarse_grade_max_pct'],v['coarse_samples_known'])for v in chosen],sha(dest))
