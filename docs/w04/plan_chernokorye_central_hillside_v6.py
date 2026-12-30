"""Coherent lower marketР В Р’В Р вЂ™Р’В Р В Р’В Р Р†Р вЂљР’В Р В Р’В Р вЂ™Р’В Р В Р вЂ Р В РІР‚С™Р РЋРІвЂћСћР В Р’В Р В РІР‚В Р В Р’В Р Р†Р вЂљРЎв„ўР В Р Р‹Р РЋРІвЂћСћeastern residential district reserve. Historical actual terrain grid only; current dense proof required."""
import json,math,hashlib,collections,functools,importlib.util,bisect,itertools
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
S=D/'ActualCorridor-20261230_042927.json';A=DOC/'chernokorye-intermediate-public-spine-v1.json';AR=D/'intermediate_public_spine_v1_saved_readback.json';F=D/'spine_infill_dense_actual_prefit.json';B=D/'spine_branch_houses_actual_prefit_v2.json';RB=D/'next_massing_controlled_rebaseline_branchhouses1012.json';assert sha(S)=='0DAD392A706B19381E87DA596C97E645B5D9BA5867C932CDD4CB104283D8B3FC'and sha(A)=='9C1662973B41DB006F4A1EE81EA075EE6DFBCBD9D47EF9A3BD5FC7A4D6737C5B'and sha(AR)=='3DF9B4ED64FF860C4310D009A6ED6433B7D93E295C22731F19AA00CCC5ABD4E5'and sha(F)=='FAA6AD10ED81084C967CE4C2BC7728B8695D4F16AF04A79EA581CFB6F929D4AD'and sha(B)=='540E71ED9A739AD46F6A8D20A97BD7C18DFCF973EF53EE51E0FE80516CD95DB1'and sha(RB)=='D573D4B304347B5FE29A00FC7FEC68E66FD22B732CEFAA7E9686B6637A5A830C';s,a,ar,f,b,rb=map(read,(S,A,AR,F,B,RB));assert rb['current_actor_count']==1012 and rb['current_map_sha256']=='EBC65D23707768ADA7E3C475FC7C03C9E7B21E4A859C1A13530773958E072C58';frame=s['frame_cm_yaw'];assert frame==a['frame_cm_yaw']==f['frame_cm_yaw']==b['frame_cm_yaw']
mp=DOC/'fit_chernokorye_intermediate_terrace_massing.py';assert sha(mp)=='375CE48C28D78A31457FEA6392BF20F4AEE8B2C1EE96F37971E65ACE3E6FF8AE';sp=importlib.util.spec_from_file_location('terrace',mp);M=importlib.util.module_from_spec(sp);sp.loader.exec_module(M)

# Latest exact city core, all 139 whole homes preserved. Existing spine and branch2 anchors are separately measured actual surfaces.
RB2=D/'next_massing_controlled_rebaseline_linkquarterhouses1666.json';assert sha(RB2)=='8018C70999B6C9C299733840B953C9CF2483A02A36A1BDF1B9EBF4CBCE6BB764';base=read(RB2);assert base['current_actor_count']==1666 and base['current_map_sha256']=='35D9BA7C322238FFFAF07629E6416CD1257F8C402482AB9AB7F30E2587FEFE64';assert sha(Path(base['current_snapshot_path']))==base['current_snapshot_sha256'] and sha(Path(base['current_extra_path']))==base['current_extra_sha256']
BR=D/'spine_branch_streets_v4_saved_readback.json';IT=D/'intermediate_terrace_actual_prefit.json';WH=D/'weavers_district_house_actual_prefit.json';LH=D/'link_quarter_house_actual_prefit.json';WG=D/'peripheral_woodland_v3_saved_readback.json';DS=D/'spine_branch_street_actual_survey.json';IS=D/'spine_infill_dense_actual_survey.json';assert sha(BR)=='16CA433C30E2EA1B8E748B77CDB9846838B690D6A17EDDECB3F9AA1C6AE9C829' and sha(IT)=='47B1F970B2BD0434DEB870DD427071511C1B4069675B0D1BAF5AACE85EF95587' and sha(WH)=='CD277AF42AD4485488CA7D10C7899CD402BC8D6696F935BFBFFA222C8B97004B' and sha(LH)=='7191EC0E332003330FCA1D860C12B13BB13DAF53847441B391605CD4BF4D8305' and sha(DS)=='D4F986B998D4EEAF928D782DB95CBC56A95D6DF522D4FEA87438E9D6C05F38D9' and sha(IS)=='3269246B25EC3E5C8FDAD6A90693C6C31A94E2518F0FFC07B05610B44D6F992E';br,it,wh,lh,wg,ds,is0=map(read,(BR,IT,WH,LH,WG,DS,IS));assert wh['selected_count']==23 and lh['selected_count']==22
main=[[v[:2]for v in z]for z in ar['surface_cells']]+[[v[:2]for v in z['vertices']]for z in br['routes'][1]['cells']]
protected=[]
# All old whole units; include conservative 1m expanded lot reserve around original intermediate roof where yard unspecified.
for report in (it,f,b,wh,lh):
 for g in report['groups']:
  for v in g['lots']:
   for key in ('roof_polygon_upper_local','roof_polygon','protected_whole_envelope','yard_polygon','rear_yard_polygon'):
    if key in v:protected.append(v[key])
   if 'protected_whole_envelope'not in v and 'yard_polygon'not in v:
    W,L=v['footprint_m'];protected.append(M.rect(*v['center_upper_local'],W+1.6,L+2.6,v['yaw_upper_local_deg']))
protected += [[v[:2]for v in z['vertices']]for j in (0,2)for z in br['routes'][j]['cells']]+wh['protected_road_polygons']+lh['protected_road_polygons']
# Protected historical ore/supply and actual industrial reception envelope, no crossing from north into freight. Woodland not entered.
for row in s['rows']:
 if row['name'] in ('Historical_ore','Historical_supply','Historical_hauliers'):
  protected+=M.path_polys(row['control_points'],12.)
protected += [M.rect(155,77.5,80,65,0),M.rect(185,97,20,20,0)]
# Actual woodland source reserve outside both proposed windows. Conservative no build y>=200 and x<=300 in this central stage.
protected += [M.rect(185,220,230,40,0)]
# Relevant detached terraces and exact earlier alley road reserves.
for g in it['groups']:
 if g['name']in ('MiddleRightGarden_Terrace','UpperLeftCivic_Terrace')and g.get('road'):protected.append(g['road']['polygon'])
all_protected=protected+main;full_protected=all_protected[:];# Spatial index only: all source polygons retained for final exact assertion.
within=lambda p: not(M.box(p)[2]<170 or M.box(p)[0]>325 or M.box(p)[3]<98 or M.box(p)[1]>202)
protected=[p for p in protected if within(p)];main=[p for p in main if within(p)];hardlocal=protected[:];protected+=main
# Terrain from highest actual resolution; no extrapolation and no silent fallback where a denser current sample is blocked.
grids=[]
for src in (ds,is0,s):
 for row in src['rows']:
  if 'bounds'not in row:continue
  B0=row['bounds'];pitch=(B0[1]-B0[0])*(B0[3]-B0[2])/max(1,len(row['points']));grids.append((pitch,B0,M.make_grid(row)[0],row['name']))
grids.sort(key=lambda q:q[0])
@functools.lru_cache(maxsize=250000)
def H(x,y,allow_top=False):
 for pitch,B0,h,n in grids:
  if B0[0]<=x<=B0[1]and B0[2]<=y<=B0[3]:return h(x,y,allow_top),n,pitch
 return None,None,None
def strip(A,B,w):return M.rect((A[0]+B[0])/2,(A[1]+B[1])/2,math.dist(A,B),w,math.degrees(math.atan2(B[1]-A[1],B[0]-A[0])))
road_fail=collections.Counter(); examples={}
def road(points,width,ignore_main_tie=False,stair_link=False):
 re=[];gs=[];trace=[];polys=[];S0=0.
 for j,(A,B)in enumerate(zip(points,points[1:])):
  length=math.dist(A[:2],B[:2]);ang=math.degrees(math.atan2(B[1]-A[1],B[0]-A[0]));P=strip(A[:2],B[:2],width+.5)
  if any(M.intersects(P,p)for p in hardlocal):road_fail['protected']+=1;examples.setdefault('protected',(A,B));return None
  if j>0 or not ignore_main_tie:
   if any(M.intersects(P,p)for p in main):road_fail['main_overlap']+=1;examples.setdefault('main_overlap',(A,B));return None
  polys.append(P)
  for dt in M.seq(0,length,2.0)[:-1]:
   x,y=M.pose(*A[:2],ang,dt,0);vals=[H(*M.pose(x,y,ang,0,o),allow_top=ignore_main_tie and j==0 and dt<2.)[0]for o in(-width/2,0,width/2)]
   if any(v is None for v in vals):road_fail['missing']+=1;examples.setdefault('missing',(A,B,vals));return None
   z=max(vals[0]-.03*width/2,vals[1],vals[2]+.03*width/2)+.04;fill=max(z+.03*width/2-vals[0],z-vals[1],z-.03*width/2-vals[2]);
   if fill>1.3:road_fail['fill']+=1;examples.setdefault('fill',(A,B,fill));return None
   trace.append([S0+dt,x,y,z,vals,fill]);gs.append(z)
  S0+=length
 A,B=points[-2:];ang=math.degrees(math.atan2(B[1]-A[1],B[0]-A[0]));vals=[H(*M.pose(*B[:2],ang,0,o))[0]for o in(-width/2,0,width/2)];
 if any(v is None for v in vals):road_fail['missing']+=1;examples.setdefault('missing',(A,B,vals));return None
 z=max(vals[0]-.03*width/2,vals[1],vals[2]+.03*width/2)+.04;fill=max(z+.03*width/2-vals[0],z-vals[1],z-.03*width/2-vals[2]);trace.append([S0,*B[:2],z,vals,fill]);grade=max(abs(v[3]-u[3])/(v[0]-u[0])*100 for u,v in zip(trace,trace[1:])if v[0]-u[0]>1e-6)
 if ignore_main_tie:
  if abs(trace[0][3]-points[0][2])>.50:road_fail['tie']+=1;examples.setdefault('tie',(points[0],trace[0]));return None
 steep=[(u[0],v[0],abs(v[3]-u[3])/(v[0]-u[0])*100)for u,v in zip(trace,trace[1:])if v[0]-u[0]>1e-6 and abs(v[3]-u[3])/(v[0]-u[0])>.18];step_len=sum(b-a for a,b,g in steep if g>22);
 if grade>40 or step_len>(50.0 if stair_link else 14.0) or max(q[5]for q in trace)>1.3:road_fail['grade']+=1;examples.setdefault('grade',(points,grade));return None
 return dict(points=[list(q)for q in points],width_m=width,length_m=S0,screen_grade_pct=grade,max_crossfill_m=max(q[5]for q in trace),screen_rows=trace,reserve_polygons=polys,steep_sections=steep,stair_reserve_total_m=step_len,mode='PEDESTRIAN_STAIR_OR_GRADE_TRANSITION_RESERVE'if grade>18 else'PEDESTRIAN_CONTOUR_RESERVE',traffic_ready=False)

def ties(top,K,guard,kind,rrange,side):
 for j in rrange:
  row=top[j];a=row[0]if side==0 else row[-1];b=top[j+1][0]if side==0 else top[j+1][-1];edge=[(u+v)/2 for u,v in zip(a,b)];c=[(u+v)/2 for u,v in zip(row[K],top[j+1][K])];dx,dy=edge[0]-c[0],edge[1]-c[1];L=math.hypot(dx,dy);N=(dx/L,dy/L)
  if any(math.dist(edge[:2],[(g['A'][k]+g['B'][k])/2 for k in(0,1)])<3.0 for g in guard):continue
  yield edge,N,j,kind
T0=list(ties(ar['actual_top_rows'],1,ar['guard_intervals'],'MainSpineEast',range(124,130),2));B2=br['routes'][1];T1=list(ties(B2['actual_top_rows'],B2['center_index'],B2['guard_intervals'],'Branch02West',range(17,27),0));print('ties',len(T0),len(T1),flush=True)
def legs(T,txs,tys,width):
 out=[]
 for edge,N,j,kind in T:
  x,y,z=edge;first=[x+N[0]*4.,y+N[1]*4.]
  for X in txs:
   for Y in tys:
    mid=[(first[0]+X)/2,y-9.];turn=[X,y-16.];pts=[edge,first,mid,turn,[X,Y]]
    if any(v[1]<112 or v[1]>190 or v[0]<195 or v[0]>300 for v in pts):continue
    q=road(pts,width,True)
    if q:q.update(source_exact_edge_xyz=edge,source_row_index=j,source_route=kind,terminal_xy=[X,Y]);out.append(q)
 return out
upper=legs(T0,(208,213,218),(118,124,130),3.6);lower=legs(T1,(248,253,258),(118,124,130),3.6);print('legs',len(upper),len(lower),road_fail,examples,flush=True)
# Sort early for bounded top viable pairs; both paths meet existing network, link curved and preserves free civic court.
upper.sort(key=lambda q:(q['screen_grade_pct'],q['max_crossfill_m'],-q['length_m']));lower.sort(key=lambda q:(q['screen_grade_pct'],q['max_crossfill_m'],-q['length_m']));pairs=[];pair_fail=collections.Counter()
for r in upper[:18]:
 for q in lower[:18]:
  A,B=r['terminal_xy'],q['terminal_xy'];L=math.dist(A,B)
  if not(23<=L<=56)or any(M.intersects(P,Q)for P in r['reserve_polygons']for Q in q['reserve_polygons']):pair_fail['distance/leg overlap']+=1;continue
  for bend in (0.,4.,8.):
   X=(A[0]+B[0])/2;Y=min(A[1],B[1])-bend
   pts=[A,[(A[0]*2+B[0])/3,(A[1]+Y)/2],[X,Y],[(B[0]*2+A[0])/3,(B[1]+Y)/2],B]
   if any(v[1]<112 for v in pts):continue
   if any(v[1]>184 for v in pts):pair_fail['link beyond frame']+=1;continue
   conn=road(pts,3.2,stair_link=True)
   if not conn:pair_fail['profile']+=1;continue
   # Avoid link crossing other leg except terminal shared joint. Terminal overlap only last segment and first/last link.
   if any(M.intersects(P,Q)for P in r['reserve_polygons'][:-1]for Q in conn['reserve_polygons'])or any(M.intersects(P,Q)for P in q['reserve_polygons'][:-1]for Q in conn['reserve_polygons']):pair_fail['link crosses prior leg']+=1;continue
   courts=[]
   for dx in(-5.,0.,5.):
    for dy in(8.,12.,16.):
     C0=M.rect(X+dx,Y+dy,6.,10.,0.);zs=[H(*v)[0]for v in C0]
     if any(v is None for v in zs)or max(zs)-min(zs)>1.9 or any(M.intersects(C0,P)for P in protected+r['reserve_polygons']+q['reserve_polygons']+conn['reserve_polygons']):continue
     courts.append(C0)
   court=courts[0]if courts else[];pair_fail['no court']+=not bool(court)
   score=(sum(v['length_m']for v in(r,q,conn)),-max(v['screen_grade_pct']for v in(r,q,conn)),-max(v['max_crossfill_m']for v in(r,q,conn)));pairs.append((score,[r,q,conn],court))
print('pairs',len(pairs),road_fail,pair_fail,flush=True)
ART=R/'tools/art/w04/house_catalog_candidate';catalog={};source_hashes={}
for sub,family,code in [('LowerPosadBlockoutCatalog','F7','F7'),('DenseRowKit','SM_W04_DenseCraftHome_B','B3'),('VariedPosadKit','SM_W04_PosadCorner_C4','C4'),('LowerPosadBlockoutCatalog','E6','E6')]:
 d=read(ART/sub/'manifest.json');i=read(ART/sub/'UE_import_validation.json');source_hashes[sub]={'manifest':sha(ART/sub/'manifest.json'),'import':sha(ART/sub/'UE_import_validation.json')};q=next(v for k,v in d.items()if k==family or isinstance(v,dict)and v.get('catalog_code')==family);pk=[v for n,v in i['parts'].items()if n.startswith(q.get('name',family)+'_') and 'Collision'not in n];
 if not pk:pk=[v for n,v in i['parts'].items()if n.startswith(family+'_') and 'Collision'not in n]
 assert pk;roof=[min(v['bounds_cm'][j]+v.get('relative_pivot_cm',[0,0,0])[j]for v in pk)/100 for j in(0,1)]+[max(v['bounds_cm'][j+3]+v.get('relative_pivot_cm',[0,0,0])[j]for v in pk)/100 for j in(0,1)];height=max(v['bounds_cm'][5]+v.get('relative_pivot_cm',[0,0,0])[2]for v in pk)/100;catalog[code]=dict(footprint_m=q['footprint_m'],storeys=3 if code!='E6' else 2,roof_bounds_m=roof,height_m=height,asset_family=q.get('name',family),import_folder=sub,existing_whole_asset=True)
# Future 4-storey row reserve uses realistic full floor envelopes, not a placed asset.
catalog['T4']=dict(footprint_m=[9.4,11.0],storeys=4,roof_bounds_m=[-4.9,-5.85,4.9,5.85],height_m=16.0,asset_family=None,existing_whole_asset=False,source_requirement='Create and verify independent 4-storey room-capable full-scale asset; 3.1m intervals, doors/stairs, party-wall eaves, exact pivot.')
def lotrows(network):
 roadpolys=[P for q in network for P in q['reserve_polygons']];bbox_protected=[(M.box(P),P)for P in protected+roadpolys]
 def hits(P):
  A=M.box(P);return any(not(B[2]<=A[0]or B[0]>=A[2]or B[3]<=A[1]or B[1]>=A[3])and M.intersects(P,Q)for B,Q in bbox_protected)
 chosen=[];codes=['F7','B3','C4','E6'];counts=collections.Counter();
 for rid,r in enumerate(network):
  pp=r['points'];ss0=[0.]
  for A,B in zip(pp,pp[1:]):ss0.append(ss0[-1]+math.dist(A[:2],B[:2]))
  def loc(st):
   j=max(0,min(len(pp)-2,bisect.bisect_right(ss0,st)-1));A,B=pp[j:j+2];t=(st-ss0[j])/(ss0[j+1]-ss0[j]);x,y=[u+t*(v-u)for u,v in zip(A[:2],B[:2])];ang=math.degrees(math.atan2(B[1]-A[1],B[0]-A[0]));return x,y,ang,j
  for side in(-1,1):
   opts=[]
   for pos in M.seq(5.5,ss0[-1]-5.5,.75):
    xx,yy,ang,j=loc(pos);yaw=ang+(180 if side>0 else 0)
    for code in codes:
     q=catalog[code];W,L=q['footprint_m'];interval=[pos-W/2-.4,pos+W/2+.4];
     if interval[0]<2.8 or interval[1]>ss0[-1]-2.8:continue
     # No long house facade across sharp street bend. Keep exact main road tie clear.
     if abs((loc(max(0.,pos-W/2))[2]-loc(min(ss0[-1],pos+W/2))[2]+180)%360-180)>20:continue
     for setback in(1.5,2.,2.8,3.8):
      cx,cy=M.pose(xx,yy,ang,0,side*(r['width_m']/2+setback+L/2));X,Y=M.pose(cx,cy,yaw,0,-1.2);yard=M.rect(X,Y,W+.7,L+2.4,yaw);roof=[M.pose(cx,cy,yaw+180,u,v)for u,v in((q['roof_bounds_m'][0],q['roof_bounds_m'][1]),(q['roof_bounds_m'][2],q['roof_bounds_m'][1]),(q['roof_bounds_m'][2],q['roof_bounds_m'][3]),(q['roof_bounds_m'][0],q['roof_bounds_m'][3]))];
      if (hits(yard)or hits(roof))or any(M.intersects(yard,p['yard_polygon'])for p in chosen):continue
      vals=[];okay=True
      for u in M.seq(-W/2,W/2,2.):
       for v in M.seq(-L/2,L/2,2.):
        x,y=M.pose(cx,cy,yaw,u,v);z,name,pitch=H(x,y)
        if z is None:okay=False;break
        vals.append((u,v,z,name,pitch))
       if not okay:break
      if not okay or any(H(*p)[0]is None for p in yard+roof):continue
      root=max(v[2]for v in vals)+.055;relief=root-min(v[2]for v in vals)
      if relief>2.80:continue
      front=M.pose(cx,cy,yaw,0,L/2);edge=M.pose(xx,yy,ang,0,side*r['width_m']/2);roadz=min(r['screen_rows'],key=lambda t:math.dist(t[1:3],edge))[3];rise=root+.2-roadz;run=math.dist(front,edge)
      if abs(rise)>1.55 or abs(rise)/run>.45:continue
      if any(H(front[0]+(edge[0]-front[0])*t,front[1]+(edge[1]-front[1])*t,True)[0]is None for t in(.25,.5,.75)):continue
      opts.append(dict(code=code,storeys=q['storeys'],existing_whole_asset=q['existing_whole_asset'],street_index=rid,side=side,station_m=pos,interval=interval,center_c1=[cx,cy],yaw_c1_deg=yaw,footprint_m=[W,L],root_screen_z=root,max_local_support_screen_m=relief,roof_polygon=roof,yard_polygon=yard,front_reserve={'threshold_z':root+.2,'road_edge_xy':edge,'road_screen_z':roadz,'run_m':run,'rise_m':rise},terrain_source_names=sorted({v[3]for v in vals}),coarsest_grid_area=max(v[4]for v in vals)))
   opts.sort(key=lambda q:q['interval'][1]);ends=[q['interval'][1]for q in opts];dp=[((0,0.),[])]
   for i,q in enumerate(opts):
    k=bisect.bisect_right(ends,q['interval'][0],0,i);prior,chain=dp[k];score=(prior[0]+(1.0 if q['storeys']==2 else 1.35 if q['existing_whole_asset']else 1.20),prior[1]+(q['storeys']-2)*.9+(.25 if q['existing_whole_asset']else-.4)-q['max_local_support_screen_m']*.3-counts[q['code']]*.1);dp.append((score,chain+[q])if score>dp[-1][0]else dp[-1])
   for q in dp[-1][1]:
    if any(M.intersects(q['yard_polygon'],p['yard_polygon'])or M.intersects(q['roof_polygon'],p['roof_polygon'])for p in chosen):continue
    chosen.append(q);counts[q['code']]+=1
 return chosen

pairs.sort(key=lambda q:q[0],reverse=True);best=None
for i,(score,net,court)in enumerate(pairs[:10],1):
 A=net[2]['points'][2];X,Y=A[:2];options=[]
 for dx in(-2.,2.):
  for end in(168.,182.):
   pts=[A,[X+dx,Y+14.],[X+dx*.5,(Y+end)/2],[X,end]];lane=road(pts,3.2)
   if not lane or any(M.intersects(P,Q)for P in lane['reserve_polygons'] for r0 in net[:2]for Q in r0['reserve_polygons']) or any(M.intersects(P,Q)for P in lane['reserve_polygons'][1:]for Q in net[2]['reserve_polygons']):continue
   if court and any(M.intersects(court,P)for P in lane['reserve_polygons']):continue
   options.append(lane)
 options.sort(key=lambda q:(q['length_m'],-q['screen_grade_pct']),reverse=True)
 for lane in options[:2]:
  net1=net+[lane]
  if court:protected.append(court)
  lots=lotrows(net1)
  if court:protected.pop()
  rank=(len(lots),sum(v['storeys']==3 for v in lots),score)
  if best is None or rank>best[0]:best=(rank,net1,lots,court)
  print('network',i,len(lots),'court',bool(court),'central lane',lane['length_m'],flush=True)
 if best and best[0][0]>=15:break
if best:_,network,lots,court=best
else:network=[];lots=[];court=[]
for j,q in enumerate(lots,1):q['id']='CentralHillsideLot_'+str(j).zfill(2)+'_'+q['code'];q['phase']=1 if q['street_index']==1 else 2
for j,q in enumerate(network):q['id']=('CentralUpperContour','CentralLowerContour','CentralSwitchbackCourtLink','CentralMiddleContour')[j]
assert all(not M.intersects(q['yard_polygon'],P)and not M.intersects(q['roof_polygon'],P)for q in lots for P in full_protected);assert all(not M.intersects(q['yard_polygon'],p['yard_polygon'])for j,q in enumerate(lots)for p in lots[j+1:]);assert not court or all(not M.intersects(q['yard_polygon'],court)for q in lots)
V=[p for q in lots for p in q['yard_polygon']+q['roof_polygon']]+[p for r in network for P in r['reserve_polygons']for p in P]+court;windows=[]
if V:
 B0=M.box(V);windows=[dict(name='CentralHillEast',bounds=[math.floor((B0[0]+B0[2])/2)-3,math.ceil(B0[2]+3),math.floor(B0[1]-3),math.ceil(B0[3]+3)],pitch_m=1.),dict(name='CentralHillWest',bounds=[math.floor(B0[0]-3),math.ceil((B0[0]+B0[2])/2)+3,math.floor(B0[1]-3),math.ceil(B0[3]+3)],pitch_m=1.)]
result=dict(status='CENTRAL_HILLSIDE_HISTORICAL_ACTUAL_TERRAIN_RESERVE_ONLY',frame_cm_yaw=frame,current_controlled_rebaseline_sha256=sha(RB2),source_current_map_sha256=base['current_map_sha256'],source_current_actor_count=1666,source_actual_corridor_sha256=sha(S),source_intermediate_spine_readback_sha256=sha(AR),source_branch_readback_sha256=sha(BR),source_branch_actual_survey_sha256=sha(DS),source_dense_actual_survey_sha256=sha(IS),source_link_houses_sha256=sha(LH),source_weavers_houses_sha256=sha(WH),catalog=catalog,existing_catalog_source_hashes=source_hashes,roads=network,lots=lots,lot_counts=dict(collections.Counter(v['code']for v in lots)),courtyard_reserve_polygon=court,dense_survey_windows=windows,upper_candidates=len(upper),lower_candidates=len(lower),paired_candidates=len(pairs),scope='Actual previous terrain screen only; two existing spine/branch2 anchors, connecting stair/court street, and central contour lane. Local >22% only if combined <=14m on residential contours and <=50m on dedicated stair link, <=40% as explicit stair/landing reserve, not vehicle or continuous walk proof. North of freight envelope, no woodland/industrial/city/garden/rail mutation. Fresh exact current terrain, old source seams, road profile/stair and house support required.')
dest=DOC/'chernokorye-central-hillside-reserve-v6.json';assert not dest.exists();dest.write_text(json.dumps(result,indent=2),encoding='utf8');print('CENTRAL HILLSIDE',len(lots),result['lot_counts'],[(q['id'],q['length_m'],q['screen_grade_pct'])for q in network],sha(dest),flush=True)
