"""Coherent lower marketвЂ“eastern residential district reserve. Historical actual terrain grid only; current dense proof required."""
import json,math,hashlib,collections,functools,importlib.util,bisect,itertools
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
S=D/'ActualCorridor-20261230_042927.json';A=DOC/'chernokorye-intermediate-public-spine-v1.json';AR=D/'intermediate_public_spine_v1_saved_readback.json';F=D/'spine_infill_dense_actual_prefit.json';B=D/'spine_branch_houses_actual_prefit_v2.json';RB=D/'next_massing_controlled_rebaseline_branchhouses1012.json';assert sha(S)=='0DAD392A706B19381E87DA596C97E645B5D9BA5867C932CDD4CB104283D8B3FC'and sha(A)=='9C1662973B41DB006F4A1EE81EA075EE6DFBCBD9D47EF9A3BD5FC7A4D6737C5B'and sha(AR)=='3DF9B4ED64FF860C4310D009A6ED6433B7D93E295C22731F19AA00CCC5ABD4E5'and sha(F)=='FAA6AD10ED81084C967CE4C2BC7728B8695D4F16AF04A79EA581CFB6F929D4AD'and sha(B)=='540E71ED9A739AD46F6A8D20A97BD7C18DFCF973EF53EE51E0FE80516CD95DB1'and sha(RB)=='D573D4B304347B5FE29A00FC7FEC68E66FD22B732CEFAA7E9686B6637A5A830C';s,a,ar,f,b,rb=map(read,(S,A,AR,F,B,RB));assert rb['current_actor_count']==1012 and rb['current_map_sha256']=='EBC65D23707768ADA7E3C475FC7C03C9E7B21E4A859C1A13530773958E072C58';frame=s['frame_cm_yaw'];assert frame==a['frame_cm_yaw']==f['frame_cm_yaw']==b['frame_cm_yaw']
mp=DOC/'fit_chernokorye_intermediate_terrace_massing.py';assert sha(mp)=='375CE48C28D78A31457FEA6392BF20F4AEE8B2C1EE96F37971E65ACE3E6FF8AE';sp=importlib.util.spec_from_file_location('terrace',mp);M=importlib.util.module_from_spec(sp);sp.loader.exec_module(M)
RG=D/'right_garden_contour_v1_saved_readback.json';OG=D/'right_garden_orchard_v2_saved_readback.json';assert sha(RG)=='CA3DAC1F77D976A3E6D2BD97F398C98F3D3CCC780CE03F1D223DE12926A3112A'and sha(OG)=='E9FEEC8888F3A5506A2CFEA49FBD54F966983CB1A74AFB4B34E662A7FA5E3A84';rg,og=read(RG),read(OG)
all_protected=b['protected_road_polygons']+[z['protected_whole_envelope']for g in b['groups']for z in g['lots']]
orch=[]
for q in og['plots']:
 orch += [[v[:2]for v in cell['vertices']]for cell in q['cells']]
 for plant in q['plants']:
  x,y=plant['xy'];orch.append(M.rect(x,y,5.,5.,0))
GARDEN=DOC/'chernokorye-right-garden-precinct-v2.json';assert sha(GARDEN)=='59A13F236EDA6BB2A876F494E565C651C0939A8F18A448E9A473786599008BC7';garden=read(GARDEN);assert garden['frame_cm_yaw']==frame;orch += [r['polygon']for q in garden['plots']for r in q['rows']]+[r['polygon']for r in garden['rungs']]+[garden['outer_path']['polygon']]+[M.rect(*v['xy'],5.,5.,0)for v in garden['plant_reserves']]
main=[[v[:2]for v in q]for q in rg['surface_cells']];all_protected+=orch+main
hard=all_protected[:-len(main)];protected=all_protected[:];hardlocal=hard[:]
# Most precise actual historical grid wins, no fallback on blocked local samples. Existing lower actual occupancy came from 454 map including all lower homes and streets.
grids=[]
for row in s['rows']:
 if 'bounds'not in row:continue
 B0=row['bounds'];pitch=(B0[1]-B0[0])*(B0[3]-B0[2])/max(1,len(row['points']));grids.append((pitch,B0,M.make_grid(row)[0],row['name']))
grids.sort(key=lambda q:q[0])
@functools.lru_cache(maxsize=250000)
def H(x,y,allow_top=False):
 for pitch,B0,h,n in grids:
  if B0[0]<=x<=B0[1]and B0[2]<=y<=B0[3]:return h(x,y,allow_top),n,pitch
 return None,None,None
tops=rg['actual_top_rows'];ss=[0.]
for p,q in zip(tops,tops[1:]):ss.append(ss[-1]+math.dist(p[1][:2],q[1][:2]))
def atstation(st):
 j=min(len(ss)-2,max(0,bisect.bisect_right(ss,st)-1));t=(st-ss[j])/(ss[j+1]-ss[j]);p,q=tops[j],tops[j+1];center=[x+t*(y-x)for x,y in zip(p[1],q[1])];edges=[[x+t*(y-x)for x,y in zip(p[k],q[k])]for k in(0,2)];edge=max(edges,key=lambda v:v[1]);nx,ny=edge[0]-center[0],edge[1]-center[1];L=math.hypot(nx,ny);return edge,(nx/L,ny/L),j
# Exact 2D screen, no designed road surface. Native profile/mesh fit requires live terrain cross rows.
def strip(A,B,w):return M.rect((A[0]+B[0])/2,(A[1]+B[1])/2,math.dist(A,B),w,math.degrees(math.atan2(B[1]-A[1],B[0]-A[0])))
road_fail=collections.Counter(); examples={}
def road(points,width,ignore_main_tie=False):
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
 if grade>18 or max(q[5]for q in trace)>1.3:road_fail['grade']+=1;examples.setdefault('grade',(points,grade));return None
 return dict(points=[list(q)for q in points],width_m=width,length_m=S0,screen_grade_pct=grade,max_crossfill_m=max(q[5]for q in trace),screen_rows=trace,reserve_polygons=polys,mode='PEDESTRIAN_CONTOUR_RESERVE'if grade>12 else'POTENTIAL_NARROW_SERVICE_STREET_PENDING_LIVE',traffic_ready=False)

RR=D/'next_massing_controlled_rebaseline_weavershouses1407.json';HS=D/'weavers_district_house_actual_prefit.json';WR=D/'weavers_district_roads_v1_saved_readback.json';GS=D/'right_garden_precinct_v4_full_saved_readback.json';DS=D/'weavers_district_actual_survey.json';IT=D/'intermediate_terrace_actual_prefit.json';assert sha(RR)=='B21D12CAAC9C3867B8A85F3D9B4D767951C23E484D0DE5BEA85DD45A3ACA6042' and sha(HS)=='CD277AF42AD4485488CA7D10C7899CD402BC8D6696F935BFBFFA222C8B97004B' and sha(WR)=='75DF6B8E2B97871152486CE3EF49B40B869D51B465D170ABD967203BBC1D0812' and sha(DS)=='2FFFA504EE8567C4671AA954A15D2FC040E12C529085329CDDACC01965E959B5' and sha(IT)=='47B1F970B2BD0434DEB870DD427071511C1B4069675B0D1BAF5AACE85EF95587';rr,hs,wr,gs,ds,it=map(read,(RR,HS,WR,GS,DS,IT));assert rr['current_actor_count']==1407 and rr['current_map_sha256']=='39DA271BB4C005E039A464A7BDA6D69170548C5E26C31CC88FAFDC15BAAAB1E7';assert hs['selected_count']==23
adds=hs['protected_road_polygons']+[z[p]for g in hs['groups']for z in g['lots']for p in ('yard_polygon','roof_polygon')]+[z['roof_polygon_upper_local']for q in(it,f)for g in q['groups']for z in g['lots']]
adds += [[v[:2]for v in z['vertices']]for z in gs['path_cells']]+[[v[:2]for v in z['vertices']]for l in gs['panel_cells'].values()for z in l]+[M.rect(*q['xy'],2*q['radius_m']+1.,2*q['radius_m']+1.,0.)for q in gs['plants']]
C=Path(rr['current_snapshot_path']);E=Path(rr['current_extra_path']);assert sha(C)==rr['current_snapshot_sha256'] and sha(E)==rr['current_extra_sha256'];C0=read(C);assert len(C0)==1407
import re
ct,st=math.cos(math.radians(frame[3])),math.sin(math.radians(frame[3]));known=['C1WeaversHouse_','C1IntermediateTerrace_']
for v in C0.values():
 name=v[0]
 if not name.endswith('_Shell')or any(name.startswith(k)for k in known):continue
 m=re.search(r'translation: \{x: ([\-\d.]+), y: ([\-\d.]+), z: ([\-\d.]+)\}',v[2]);assert m
 X,Y,Z=map(float,m.groups());X=(X-frame[0])/100;Y=(Y-frame[1])/100;x,y=X*ct+Y*st,Y*ct-X*st
 if 285<x<550 and -90<y<100:adds.append(M.rect(x,y,16.,16.,0.))
hardlocal += adds;protected += adds;all_protected += adds
oldH=H;G={}
for row in ds['rows']:
 for q in row['points']:G[(round(q['x'],6),round(q['y'],6))]=q
@functools.lru_cache(maxsize=250000)
def H(x,y,allow_top=False):
 i,j=math.floor(x),math.floor(y);t,u=x-i,y-j;vs=[]
 for X,Y in((i,j),(i+1,j),(i+1,j+1),(i,j+1)):
  q=G.get((X,Y))
  if q is None:return oldH(x,y,allow_top)
  g,gc,tp,tc=q['terrain'],q['terrain_complex'],q['top'],q['top_complex']
  if not all((g,gc,tp,tc))or abs(g['z']-gc['z'])>.035:return None,None,None
  if any(z['label']!=g['label']and abs(z['z']-g['z'])>.025 and not(allow_top and z['label']=='C1RightGarden_ConnectedPedestrianContour')for z in(tp,tc)):return None,None,None
  vs.append(g['z'])
 return sum(w*z for w,z in zip(((1-t)*(1-u),t*(1-u),t*u,(1-t)*u),vs)),'WeaversDistrictActual1m',1.
def spuropts(lo,hi,ys,xo,width):
 out=[]
 for st0 in range(lo,hi+1,3):
  edge,N,j=atstation(st0);x,y,z=edge
  if any(math.dist(edge[:2],[(g['A'][k]+g['B'][k])/2 for k in(0,1)])<3.0 for g in rg['guard_intervals']):continue
  first=[x+N[0]*5,y+N[1]*5]
  for yend in ys:
   for ox in xo:
    tx=x+ox;mid=[(first[0]*.4+tx*.6),max(first[1]+8,(first[1]+yend)*.46)];pts=[edge,first,mid,[tx,yend]]
    if any(B[1]<=A[1]+1e-6 for A,B in zip(pts,pts[1:])):continue
    q=road(pts,width,True)
    if q:q.update(source_right_contour_station_m=st0,source_exact_edge_xyz=edge,source_row_index=j,terminal_xy=[tx,yend]);out.append(q)
 return out
west=spuropts(145,203,(18,30,43,54),(-5,0,5),4.0);east=spuropts(46,72,(30,43,55),(-5,0,5),3.6);print('spurs',len(west),len(east),road_fail,flush=True)
loops=[]
for i,r in enumerate(west):
 for q in west[i+1:]:
  if abs(r['terminal_xy'][1]-q['terminal_xy'][1])>1e-7:continue
  left,right=sorted((r,q),key=lambda q:q['terminal_xy'][0]);A,B=left['terminal_xy'],right['terminal_xy'];L=math.dist(A,B)
  if not(24<=L<=39)or abs(r['source_right_contour_station_m']-q['source_right_contour_station_m'])<22:continue
  if any(M.intersects(P,Q)for P in r['reserve_polygons']for Q in q['reserve_polygons']):continue
  conn=road([A,[(A[0]+B[0])/2,A[1]+2.5],B],3.2)
  if not conn:continue
  court=M.rect((A[0]+B[0])/2,A[1]-8.,8.,9.,0.)
  if any(M.intersects(court,P)for P in hardlocal+main+r['reserve_polygons']+q['reserve_polygons']+conn['reserve_polygons']) or any(H(*v)[0]is None for v in court):continue
  zc=[H(*v)[0]for v in court]
  if max(zc)-min(zc)>1.5:continue
  loops.append(((r['length_m']+q['length_m'],L,-max(r['screen_grade_pct'],q['screen_grade_pct'],conn['screen_grade_pct'])),[left,right,conn],court))
print('loops',len(loops),flush=True)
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
 chosen=[];codes=['F7','B3','C4','T4','E6'];counts=collections.Counter();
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
      if relief>2.65:continue
      front=M.pose(cx,cy,yaw,0,L/2);edge=M.pose(xx,yy,ang,0,side*r['width_m']/2);roadz=min(r['screen_rows'],key=lambda t:math.dist(t[1:3],edge))[3];rise=root+.2-roadz;run=math.dist(front,edge)
      if abs(rise)>1.35 or abs(rise)/run>.42:continue
      if any(H(front[0]+(edge[0]-front[0])*t,front[1]+(edge[1]-front[1])*t,True)[0]is None for t in(.25,.5,.75)):continue
      opts.append(dict(code=code,storeys=q['storeys'],existing_whole_asset=q['existing_whole_asset'],street_index=rid,side=side,station_m=pos,interval=interval,center_c1=[cx,cy],yaw_c1_deg=yaw,footprint_m=[W,L],root_screen_z=root,max_local_support_screen_m=relief,roof_polygon=roof,yard_polygon=yard,front_reserve={'threshold_z':root+.2,'road_edge_xy':edge,'road_screen_z':roadz,'run_m':run,'rise_m':rise},terrain_source_names=sorted({v[3]for v in vals}),coarsest_grid_area=max(v[4]for v in vals)))
   opts.sort(key=lambda q:q['interval'][1]);ends=[q['interval'][1]for q in opts];dp=[((0,0.),[])]
   for i,q in enumerate(opts):
    k=bisect.bisect_right(ends,q['interval'][0],0,i);prior,chain=dp[k];score=(prior[0]+(1.0 if q['storeys']==2 else 1.35 if q['existing_whole_asset']else 1.20),prior[1]+(q['storeys']-2)*.9+(.25 if q['existing_whole_asset']else-.4)-q['max_local_support_screen_m']*.3-counts[q['code']]*.1);dp.append((score,chain+[q])if score>dp[-1][0]else dp[-1])
   for q in dp[-1][1]:
    if any(M.intersects(q['yard_polygon'],p['yard_polygon'])or M.intersects(q['roof_polygon'],p['roof_polygon'])for p in chosen):continue
    chosen.append(q);counts[q['code']]+=1
 return chosen

loops.sort(key=lambda t:t[0],reverse=True);best=None
for i,(score,network,court)in enumerate(loops[:12],1):
 protected.append(court);lots=lotrows(network);protected.pop();lots=[q for q in lots if q['existing_whole_asset']];rank=(len(lots),sum(v['storeys']==3 for v in lots),score)
 if best is None or rank>best[0]:best=(rank,network,lots,court)
 print('west choice',i,len(lots),flush=True)
 if len(lots)>=18:break
if best:_,network,lots,court=best
else:network=[];lots=[];court=[]
east.sort(key=lambda q:(q['length_m'],-q['screen_grade_pct']),reverse=True);be=None
for i,road0 in enumerate(east[:20],1):
 p0=len(protected);protected += [v['yard_polygon']for v in lots]+[v for r in network for v in r['reserve_polygons']]+([court]if court else []);q=lotrows([road0]);del protected[p0:];q=[v for v in q if v['existing_whole_asset']];rank=(len(q),sum(v['storeys']==3 for v in q),-road0['screen_grade_pct'])
 if be is None or rank>be[0]:be=(rank,road0,q)
 print('east choice',i,len(q),flush=True)
 if len(q)>=6:break
if be and be[0][0]>=3:
 _,q,z=be;N=len(network);network.append(q)
 for v in z:v['street_index']=N
 lots+=z
for j,q in enumerate(lots,1):q['id']='LinkQuarterLot_'+str(j).zfill(2)+'_'+q['code'];q['phase']=1 if q['street_index']<3 else 2
for j,q in enumerate(network):q['id']=('LinkQuarterWestArcA','LinkQuarterWestArcB','LinkQuarterWestCourtLink','LinkQuarterEastRow')[j]
assert all(not M.intersects(q['yard_polygon'],P)and not M.intersects(q['roof_polygon'],P)for q in lots for P in all_protected);assert all(not M.intersects(q['yard_polygon'],p['yard_polygon'])for j,q in enumerate(lots)for p in lots[j+1:]);assert not court or all(not M.intersects(q['yard_polygon'],court)for q in lots)
windows=[]
for phase in (1,2):
 qq=[q for q in lots if q['phase']==phase];r0=network[:3]if phase==1 else network[3:];V=[p for q in qq for p in q['yard_polygon']+q['roof_polygon']]+[p for r in r0 for P in r['reserve_polygons']for p in P]+(court if phase==1 else [])
 if V:B0=M.box(V);windows.append(dict(name='LinkQuarterWest'if phase==1 else'LinkQuarterEast',bounds=[math.floor(B0[0]-3),math.ceil(B0[2]+3),math.floor(B0[1]-3),math.ceil(B0[3]+3)],pitch_m=1.,road_ids=[v['id']for v in r0],lot_ids=[v['id']for v in qq]))
result=dict(status='LINK_QUARTER_HISTORICAL_ACTUAL_TERRAIN_RESERVE_ONLY',frame_cm_yaw=frame,current_controlled_rebaseline_sha256=sha(RR),source_current_map_sha256=rr['current_map_sha256'],source_current_actor_count=1407,source_weavers_house_sha256=sha(HS),source_weavers_road_sha256=sha(WR),source_weavers_dense_survey_sha256=sha(DS),source_garden_readback_sha256=sha(GS),source_historical_corridor_sha256=sha(S),source_right_contour_readback_sha256=sha(RG),catalog=catalog,existing_catalog_source_hashes=source_hashes,roads=network,lots=lots,lot_counts=dict(collections.Counter(v['code']for v in lots)),courtyard_reserve_polygon=court,dense_survey_windows=windows,west_candidates=len(loops),east_candidates=len(east),scope='Actual previous terrain screen only; west crooked loop with two contour ties, optional east row; no placement or playable entries, new exact current 1m terrain and road edge/guard/seam probes required. No freight, creek, garden, woodland or old-road edits.')
dest=DOC/'chernokorye-contour-link-quarter-reserve-v1.json';assert not dest.exists();dest.write_text(json.dumps(result,indent=2),encoding='utf8');print('LINK QUARTER',len(lots),result['lot_counts'],[(q['id'],q['length_m'],q['screen_grade_pct'])for q in network],sha(dest),flush=True)
