"""Fit whole route-facing street houses only within fresh actual 734 survey cells."""
import json,math,hashlib,importlib.util,bisect,collections
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
S=D/'spine_infill_dense_actual_survey.json';assert sha(S)=='3269246B25EC3E5C8FDAD6A90693C6C31A94E2518F0FFC07B05610B44D6F992E';s=read(S);assert s['actor_count']==734 and s['map_sha256']=='8714749B11A47844EE5FA7CC3E31FD67AFA190CD65B0EACAC60A1D7A7DFA054B' and s['rebaseline_sha256']=='E5349C8C3A8B2314ED19024E9CBF6012FF9EB7AE502BEF78C147304B75681C34'
F=D/'intermediate_terrace_actual_prefit.json';A=DOC/'chernokorye-intermediate-public-spine-v1.json';I=DOC/'chernokorye-spine-infill-reserves-v2.json';Q=DOC/'chernokorye-spine-dense-infill-recon-v1.json';assert sha(F)=='47B1F970B2BD0434DEB870DD427071511C1B4069675B0D1BAF5AACE85EF95587' and sha(A)==s['source_infill_sha256'].replace(s['source_infill_sha256'],'9C1662973B41DB006F4A1EE81EA075EE6DFBCBD9D47EF9A3BD5FC7A4D6737C5B') and sha(I)==s['source_infill_sha256'] and sha(Q)==s['source_recon_sha256'];f,a,i,q=map(read,(F,A,I,Q));frame=s['frame_cm_yaw'];assert frame==f['frame_cm_yaw']==a['frame_cm_yaw']
mp=DOC/'fit_chernokorye_intermediate_terrace_massing.py';assert sha(mp)=='375CE48C28D78A31457FEA6392BF20F4AEE8B2C1EE96F37971E65ACE3E6FF8AE';sp=importlib.util.spec_from_file_location('terrace',mp);M=importlib.util.module_from_spec(sp);sp.loader.exec_module(M)
rows=a['rows'];ss=[v['station_m']for v in rows];protected=[]
for j,(v,w) in enumerate(zip(rows,rows[1:])):
 if math.dist(v['center_xy'],w['center_xy'])>1e-8:
  x,y=v['center_xy'];X,Y=w['center_xy'];protected.append(M.rect((x+X)/2,(y+Y)/2,math.dist((x,y),(X,Y))+.10,max(v['width_m'],w['width_m'])+.6,math.degrees(math.atan2(Y-y,X-x))))
for g in f['groups']:
 if not g['lots']:continue
 protected.append(g['road']['polygon'])
 for z in g['lots']:
  W,L=z['footprint_m'];x,y=z['center_upper_local'];ang=z['yaw_upper_local_deg'];X,Y=M.pose(x,y,ang,0,-1.2);protected.extend([z['roof_polygon_upper_local'],M.rect(X,Y,W+1.2,L+3.4,ang)])
for u,v in zip(a['freight_west_spur_reserved'],a['freight_west_spur_reserved'][1:]):protected.append(M.rect((u[0]+v[0])/2,(u[1]+v[1])/2,math.dist(u,v)+1,8.,math.degrees(math.atan2(v[1]-u[1],v[0]-u[0]))))
old=read(D/'ActualCorridor-20261230_042927.json')
for v in old['rows']:
 if v['name'] in ('Historical_ore','Historical_supply'):protected+=M.path_polys(v['control_points'],12.)
 if v['name'] in ('IndustrialLiftAndShaftReserve','UpperCliffShelfTransition','CivicAndUpperGateApproach'):
  x0,x1,y0,y1=v['bounds'];protected.append(M.rect((x0+x1)/2,(y0+y1)/2,x1-x0,y1-y0,0))
def route(st):
 k=min(len(rows)-2,max(0,bisect.bisect_right(ss,st)-1));v,w=rows[k:k+2];t=(st-v['station_m'])/(w['station_m']-v['station_m']);x,y=[p+t*(r-p) for p,r in zip(v['center_xy'],w['center_xy'])];ang=math.degrees(math.atan2(w['center_xy'][1]-v['center_xy'][1],w['center_xy'][0]-v['center_xy'][0]));return x,y,ang,v['width_m']+t*(w['width_m']-v['width_m']),v['center_screen_z']+t*(w['center_screen_z']-v['center_screen_z'])
def grid(row):
 G={(round(p['x'],6),round(p['y'],6)):p for p in row['points']};X=sorted({x for x,y in G});Y=sorted({y for x,y in G});assert len(X)*len(Y)==len(G)
 def interp(x,y,allow_spine=False):
  if x<X[0] or x>X[-1] or y<Y[0] or y>Y[-1]:return None
  j=max(0,min(len(X)-2,bisect.bisect_right(X,x)-1));k=max(0,min(len(Y)-2,bisect.bisect_right(Y,y)-1));a,b=X[j:j+2];c,d=Y[k:k+2];t=(x-a)/(b-a);u=(y-c)/(d-c);pps=[G[z]for z in((a,c),(b,c),(b,d),(a,d))];weights=((1-t)*(1-u),t*(1-u),t*u,(1-t)*u)
  for p in pps:
   g,gc=p['terrain'],p['terrain_complex'];tp,tc=p['top'],p['top_complex']
   if not all((g,gc,tp,tc))or abs(g['z']-gc['z'])>.035:return None
   for hit in(tp,tc):
    if hit['label']!=g['label'] and abs(hit['z']-g['z'])>.025 and not(allow_spine and hit['label']=='C1Intermediate_PublicPedestrianSpine'):return None
  return sum(w*p['terrain']['z'] for w,p in zip(weights,pps))
 return interp
source={z['id']:z for z in i['lots']+q['recon_windows']};selected=[];outcomes=[];pool=[]
for row in s['rows']:
 name=row['name'];v=source[name];st=v['station_m'];side=v['side'];H=grid(row);bounds=row['bounds'];reject=collections.Counter();candidates=[]
 for delta in(0,-.8,.8,-1.5,1.5,-2.5,2.5):
  x,y,ang,width,z=route(st+delta);yaw=ang+(180 if side>0 else 0)
  for code in ('E6','K11','F7','G8','H9'):
   W,L=M.catalog[code]['footprint_m'];
   for setback in(2.,2.5,3.,3.5,4.):
    cx,cy=M.pose(x,y,ang,0,side*(width/2+setback+L/2));xx,yy=M.pose(cx,cy,yaw,0,-1.25);yard=M.rect(xx,yy,W+.9,L+2.5,yaw);bb=M.box(yard)
    if not(bounds[0]+.10<=bb[0] and bb[2]<=bounds[1]-.10 and bounds[2]+.10<=bb[1] and bb[3]<=bounds[3]-.10):reject['window']+=1;continue
    if any(M.intersects(yard,P)for P in protected):reject['reserve_overlap']+=1;continue
    if any(H(*pt)is None for pt in yard):reject['yard_occupancy']+=1;continue
    lot=M.candidate_lot(code,cx,cy,yaw,H,bounds,protected,[],frame)
    if not lot or lot['max_local_basement_m']>2.65:reject['house_support_or_occupancy']+=1;continue
    # Actual source door opening center in asset coordinates (negative Y frontage, rotated +180).
    door=next(p for p in M.catalog[code]['window_and_door_voids']if p['kind']=='pedestrian door'and p['side']==-1);du=-(door['box'][0]+door['box'][1])/2
    front=M.pose(cx,cy,yaw,du,L/2);edge=M.pose(cx,cy,yaw,du,L/2+setback);run=math.dist(front,edge);rise=lot['root_screen_z']+.2-z
    vals=[H(*(front[0]+(edge[0]-front[0])*t,front[1]+(edge[1]-front[1])*t),allow_spine=True)for t in(.05,.25,.5,.75,.9)]
    if any(j is None for j in vals)or abs(rise)>1.35 or abs(rise)/run>.36:reject['front_grade_or_occupancy']+=1;continue
    lot.update(id=name+'_'+code,source_window=name,station_m=st+delta,side=side,front_setback_m=setback,protected_whole_envelope=yard,rear_yard_polygon=yard,front_reserve={'threshold_screen_z':lot['root_screen_z']+.2,'source_door_center_approx':front,'public_edge_approx':edge,'run_m':run,'rise_m':rise,'max_grade_pct_nominal':abs(rise)/run*100,'mode':'LEVEL_OR_RAMP_RESERVE'if abs(rise)/run<=.125 else'STAIR_RESERVE_NOT_DESIGNED'},actual_dense_reprobe_required=True)
    candidates.append(lot)
 pool.extend(candidates);outcomes.append({'window':name,'candidate_count':len(candidates),'reject_counts':dict(reject),'rail_margin_m':row['actual_rail_margin_m']})
# One whole house per distinct dense window, non-overlapping yards, route continuity, mixed profile.
counts=collections.Counter();used=set();remain=pool[:]
while remain:
 lot=min(remain,key=lambda z:(z['max_local_basement_m']*.85+z['front_reserve']['max_grade_pct_nominal']*.018+counts[z['catalog']]*.17+abs(z['front_setback_m']-3.)*.06,z['station_m']));remain.remove(lot)
 if lot['source_window']in used or any(M.intersects(lot['protected_whole_envelope'],p['protected_whole_envelope'])for p in selected):continue
 selected.append(lot);used.add(lot['source_window']);counts[lot['catalog']]+=1
selected.sort(key=lambda z:z['station_m']);out={'status':'ACTUAL_SPINE_DENSE_PREFIT_NO_PLACEMENT','actual_survey_sha256':sha(S),'actual_candidate_map_sha256':s['map_sha256'],'actual_candidate_actor_count':734,'frame_cm_yaw':frame,'catalog_sha256':sha(M.CAT),'import_manifest_sha256':sha(M.IMP),'groups':[{'name':'SpineDense_Infill','status':'ACTUAL_DENSE_PREFIT','lots':selected}], 'whole_unit_scale':True,'roof_positive_overlap_count':0,'protected_road_polygons':protected,'catalog_counts':dict(counts),'window_outcomes':outcomes,'selected_count':len(selected),'scope':'Actual dense grid interpolation screen only, exact fresh physical preflight necessary before saving. Closed placeholder doors, no route/entry certification; reserve stair/yard, no new road/pad.'}
dest=D/'spine_infill_dense_actual_prefit.json';assert not dest.exists();dest.write_text(json.dumps(out,indent=2),encoding='utf8');print('DENSE FIT',len(selected),counts,[(v['source_window'],v['catalog'],round(v['max_local_basement_m'],2),round(v['front_reserve']['rise_m'],2))for v in selected],sha(dest))
