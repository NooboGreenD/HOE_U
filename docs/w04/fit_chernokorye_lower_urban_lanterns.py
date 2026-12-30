"""Restrained lower cobbled-city street lamp pockets. Existing actual imported profile assets only; no pedestrian trail lighting or placement."""
import json,pathlib,math,hashlib,runpy,bisect,itertools,collections
R=pathlib.Path(r'E:/HOE_5/HOE_U');D=pathlib.Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();sources={DOC/'chernokorye-hauliers-explicit-rows-v5.json':'3E388F3D9EBAD7C9B8D432885007D7D735CA789489D1A7328018CAA9067F68A1',DOC/'chernokorye-lower-street-network-v3.json':'A3ABCCF8ED1750D2786441578C4EAD009D9E265FD5ED338743123652F15588D4',DOC/'chernokorye-lower-street-skeleton-cells-v4.json':'BADBA984EBF8201882D2079D4FB43D2EA5FF6C9D68E7D06E656E739279935256',D/'manual_posad_stage2a_saved.json':'46A176BD9515DDD542BE72F736AF8F067A4FDAEDC672E4C3A75D9CD2DC06F434',D/'manual_posad_pilot_result.json':'B4AC5BDC855C632AAEFA152CD9EBBD777E925BE111AD4F72B5C393524C202416',D/'lower_posad_stage2_candidate_survey.json':'617098B4DD076D5C458B8E65762983AD8D9874C2E7D3287E139665BBB02FC0B8',D/'lower_integrated_urban_actual_ALL_20261230_034417.json':'1A7A279F75BEF957DFE629A8D9B165BA8ABCC7E3CB61E6FDF3DF01507B3E4D2D',D/'lower_integrated_actual_prefit.json':'00BC250E32B45117ECF94584578DB91685FC6C9A0C622B450FAC95EEF332B840',DOC/'chernokorye-west-massing-v3.json':'AAE3C3166F18CF5D2EAC6E5C72C430883B0A3C133082D3996A5D53128CAC8530'};assert all(sha(p)==v for p,v in sources.items());d={p.name:json.load(open(p))for p in sources};MAN=R/'tools/art/forgebox/RoadLamps/manifest.json';assert sha(MAN)=='42D7CF87E8AC59E4ECA9AF6B27E70212EFAF8CCE33C7EAD413805F0079BA1CC6';manifest=json.load(open(MAN));assetroot=R/'HOE/Content/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Lamps';backup=pathlib.Path(r'D:/HOEForgeboxBuilds/RoadsideJunctionAquatic_Verified_20261229/HOE/Content/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Lamps');assets={n:sha(assetroot/f'SM_Forgebox_RoadLamp_{n}.uasset')for n in manifest};assert all(v==sha(backup/f'SM_Forgebox_RoadLamp_{n}.uasset')for n,v in assets.items());
# Source data old actual terrain/top, plus already accepted road geometry. No current top/house clearance assumed until fresh live preflight.
old=d['lower_posad_stage2_candidate_survey.json']['coarse_2m_targeted_1m'];survey=d['lower_integrated_urban_actual_ALL_20261230_034417.json'];terrain=[]
for q in old:
 if q['terrain']and q['top']:terrain.append((q['x'],q['y'],q['terrain']['z'],q['top']['actor']=='Landscape' or abs(q['top']['z']-q['terrain']['z'])<.025))
for road in survey['roads'].values():
 for row in road:
  for q in row['cross']:
   if q['terrain']and q['top_simple']:terrain.append((q['x'],q['y'],q['terrain']['xyz'][2],q['top_simple']['actor']=='Landscape' or abs(q['top_simple']['xyz'][2]-q['terrain']['xyz'][2])<.025))
for val in survey['grid'].values():
 for q in val:
  if q['terrain']and q['top_simple']:terrain.append((q['x'],q['y'],q['terrain']['xyz'][2],q['top_simple']['actor']=='Landscape' or abs(q['top_simple']['xyz'][2]-q['terrain']['xyz'][2])<.025))
bins=collections.defaultdict(list)
for q in terrain:bins[(math.floor(q[0]/3),math.floor(q[1]/3))].append(q)
def ground(x,y):
 i,j=math.floor(x/3),math.floor(y/3);N=sorted((math.hypot(a-x,b-y),z,ok,a,b)for I,J in itertools.product(range(i-1,i+2),range(j-1,j+2))for a,b,z,ok in bins[I,J]);N=[q for q in N if q[0]<2.2][:5]
 if not N:return None
 if N[0][0]<1e-5:return (N[0][1],N[0][0],N[0][2])
 # Conservative nearby occupancy, old exact source known. Fresh actual current will select final candidates.
 return sum(q[1]/(q[0]**2+.03)for q in N)/sum(1/(q[0]**2+.03)for q in N),N[0][0],all(q[2]for q in N if q[0]<.8)
m=runpy.run_path(str(DOC/'fit_chernokorye_intermediate_terrace_massing.py'));rect,intersects=m['rect'],m['intersects'];polys=[];doors=[]
# Full existing lower integrated house footprints (source bounds expanded .45m, explicit front/rear door XY reserves) and WestT whole source roof outlines.
for q in d['lower_integrated_actual_prefit.json']['lots']:
 if not q['status'].startswith('SUPPORTED'):continue
 x,y=q['xy'];W,L=q['footprint_m'];yaw=q['yaw_local_deg'];polys.append(rect(x,y,W+.9,L+.9,yaw));a=math.radians(yaw);c,s=math.cos(a),math.sin(a)
 for dr in q['door_reserve']:
  if dr['kind']!='pedestrian door':continue
  off=(dr['box'][0]+dr['box'][1])/2;u,v=(off,dr['side']*L/2)if dr['axis']=='Y'else(dr['side']*W/2,off);doors.append((x+c*u-s*v,y+s*u+c*v,2.4))
for q in d['chernokorye-west-massing-v3.json']['lots']:
 polys.append(q['whole_source_roof_polygon']);doors.extend((*x['door_local'][:2],2.4)for x in q['doors'])
for q in d['manual_posad_pilot_result.json']['homes']:
 if q.get('door'):doors.append((*q['door'][:2],2.4))
# Actual arch passage x8.12–11.88, main junction/other pedestrian portals not to be blocked. Additional actual live actor/portal check mandatory.
no_nodes=[(-43,12.4,5.5),(-18,-28.7,5.0),(17,-29.04,5.),(-18,-40.,3.2),(-18,-66.,5.),(17,-66.,5.),(10.,12.4,4.2),(-68.,8.5,4.)]
roads={}
def add(name,pts,outer,source,scope):
 rows=[];st=0.
 for i,v in enumerate(pts):
  x,y=v[:2]
  if i:st+=math.dist(v[:2],pts[i-1][:2])
  a=pts[max(0,i-1)];b=pts[min(len(pts)-1,i+1)];dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);assert L>0;rows.append((st,x,y,dx/L,dy/L))
 roads[name]=dict(rows=rows,outer=outer,source=source,scope=scope)
add('Pilot',[(x,12.4)for x in range(-33,34)],3.78,'C1Pilot_Street','accepted main cobbled street/continuous curb')
add('East',d['manual_posad_stage2a_saved.json']['proof']['road']['points'],3.78,'C1Stage2A_Street','accepted East cobbled extension')
add('WestMarket',[v['p']for v in d['chernokorye-lower-street-network-v3.json']['roads']['Market']['rows']],3.78,'C1WestT_Market','accepted Market cobble only; avoid junction and uphill trail end')
add('Hauliers',[v['xy']for v in d['chernokorye-hauliers-explicit-rows-v5.json']['rows']],3.78,'C1HauliersStage1_NativeSource','accepted asymmetric paved extension, avoid R1 approach and terminal barrier')
for n in ('R1_B055_Right','R2_Parallel'):add(n,d['chernokorye-lower-street-skeleton-cells-v4.json']['routes'][n],3.78,'C1LowerStreetSkeleton_ConnectedPedestrian','4.8m paved lower city spine (not narrow feeder or all-paver trail)')
# Slots restrained ~14–21m when several along one street. Each fixed label may choose an ordered nearby alternate only after identical actual preflight; all selected mandatory stage slots or report failure.
slots=[('Pilot_West','Pilot',10.,4.),('Pilot_Center','Pilot',30.,5.),('Pilot_East','Pilot',51.,5.),('East_Lower','East',14.,6.),('WestMarket','WestMarket',8.,3.),('Hauliers_West','Hauliers',12.,5.),('Hauliers_East','Hauliers',44.,5.),('R1_City','R1_B055_Right',17.,6.),('R2_City','R2_Parallel',17.,6.)]
res=[]
for label,route,target,spread in slots:
 r=roads[route];candidates=[];L=r['rows'][-1][0]
 for st,x,y,tx,ty in r['rows']:
  if not (max(4.,target-spread)<=st<=min(L-4.,target+spread)):continue
  for side in(-1,1):
   nx,ny=-ty*side,tx*side
   for extra in (.43,.58,.75):
    off=r['outer']+extra;X,Y=x+nx*off,y+ny*off;poly=rect(X,Y,.84,.84,0);base=rect(X,Y,.49,.49,0)
    if any(math.hypot(X-a,Y-b)<r0 for a,b,r0 in no_nodes+doors)or any(intersects(poly,q)for q in polys):continue
    # Source evidence coarse estimate of actual ground suitable; never use a distant arbitrary point. Actual exact 9+ crown/top probes mandatory.
    G=[ground(a,b)for a,b in [(X,Y)]+base]
    if any(v is None or not v[2] for v in G):continue
    delta=max(v[0]for v in G)-min(v[0]for v in G)
    if delta>.10:continue
    # Arm logical +Y towards road, world yaw offset; unit scale and no exaggerated fixture spacing.
    yaw=74.61460876464841+math.degrees(math.atan2(-ny,-nx))-90;score=abs(st-target)+delta*20+max(v[1]for v in G)*.4+(extra-.43)*2
    candidates.append((score,dict(route=route,station_m=st,centerline_xy=[x,y],pole_xy=[X,Y],outward=[nx,ny],tangent=[tx,ty],offset_from_center_m=off,paved_outer_halfwidth_m=r['outer'],base_footprint_m=.49,arm_towards_road=True,yaw_world_deg=yaw,terrain_screen_z=G[0][0],terrain_screen_relief_m=delta,nearest_source_probe_m=max(v[1]for v in G),source_road_actor=r['source'],source_scope=r['scope'])))
 candidates.sort(key=lambda q:q[0]);chosen=[]
 for _,c in candidates:
  if all(math.dist(c['pole_xy'],q['pole_xy'])>.85 for q in chosen):chosen.append(c)
  if len(chosen)>=6:break
 if chosen:res.append(dict(label='C1UrbanLamp_'+label,route=route,target_station_m=target,alternatives=chosen))
 else:print('NO SAFE OFFLINE CANDIDATE',label)
out=dict(status='LOWER_COBBLED_CITY_LAMP_POCKETS_OFFLINE_ACTUAL_DATA_SCREEN_NOT_PLACEMENT',sources={p.name:v for p,v in sources.items()},existing_lamp_assets_sha256=assets,manifest_sha256=sha(MAN),asset='/Game/HOE/Art/Infrastructure/Forgebox/RoadProfilesNatural/Lamps/SM_Forgebox_RoadLamp_Cobbled',logical_emitter_cm=[0,54,273],expected_base_m=.49,height_m=3.13872981,unit_scale=True,slots=res,notes=['Cobbled tall metal on stone foot only, gravel/dirt variants exist but not suitable for these city cobbles. No lamps on narrow rear/garden/upper/connector trails, B055 feeder or all-paver lower crosslink.','Pole base ≥.43m outside accepted paved outer edge: full existing pedestrian sidewalk width remains clear. Existing meshes have no imported collision; this is decorative nonblocking mesh stage, not light gameplay/time-of-day. Actual ground/top/crown, exact old sidewalk width and full-size capsule must prove before save.','Only fixed slot alternatives from actual terrain and accepted source geometry. Fresh current actual source occupancy/house/entrance/rail/live terrain can reject some; never move houses or force a pole through a door. Prior candidate terrain/roof screen is not final build approval.'])
p=DOC/'chernokorye-lower-urban-lanterns-v1.json';assert not p.exists();p.write_text(json.dumps(out,indent=2),encoding='utf8');print(sha(p),len(res),[(q['label'],len(q['alternatives']),q['alternatives'][0]['pole_xy'],q['alternatives'][0]['terrain_screen_relief_m'])for q in res])
