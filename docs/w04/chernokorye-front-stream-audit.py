"""Offline actual Province_West watershed evidence and targeted survey contract; no hydrology placement."""
import json,math,pathlib,hashlib,array
R=pathlib.Path(r'E:\HOE_5\HOE_U');P=R/'HOE/Saved/WestSurface';D=pathlib.Path(r'D:\HOEForgeboxBuilds\W04RailSurveyStaging');C=pathlib.Path(r'D:\HOEForgeboxBuilds\Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';source=P/'lines.json';d=json.load(open(source));assert len(d['rivers'])==92;meta=json.load(open(P/'water.json'));proven=json.load(open(P/'verified.json'));assert proven['river_actors']==92
O=(-2314473.044,-905127.998,11962.568);yaw=102.35445404;t=math.radians(yaw);c,s=math.cos(t),math.sin(t)
def loc(p):x,y=(p[0]-O[0])/100,(p[1]-O[1])/100;return(x*c+y*s,-x*s+y*c,(p[2]-O[2])/100)if len(p)>2 else(x*c+y*s,-x*s+y*c)
def world(x,y,z=0):return O[0]+100*(x*c-y*s),O[1]+100*(x*s+y*c),O[2]+100*z
def nearest(p,a,b):u=(b[0]-a[0],b[1]-a[1]);q=(p[0]-a[0],p[1]-a[1]);L=sum(x*x for x in u);f=max(0,min(1,sum(x*y for x,y in zip(u,q))/L))if L else 0;r=tuple(a[k]+f*(b[k]-a[k])for k in range(len(a)));return math.dist(p[:2],r[:2]),r,f
lines=[[loc(p)for p in r]for r in d['rivers']];roads=[[loc(p)for p in r]for r in d['roads']];route=json.load(open(D/'W04_QuarryCaveDepot_RouteCandidate.json'));ring=json.load(open(D/'W04_QuarryRingReservePlan.json'));rs=json.load(open(D/'ProvinceWest_RailSurvey_20261230_002732.json'));assert rs['world']=='/Game/HOE/Maps/Province_West.Province_West' and rs['dirty_before']==rs['dirty_after']==[] and not rs['dirty_changed']
anchors={'old_upper_gate':(0,0),'lower_posad_pilot':(526.308,116.649),'planned_depot':route['depot']['center_local_m'],'quarry_lip':rs['anchors']['quarry_lip']['local_m'],'lower_city_road':rs['anchors']['lower_city_road']['local_m'],'DuesBridge':(1041,-1178)}
def near_lines(p,ls):
 out=[]
 for i,L in enumerate(ls):
  m=min((nearest(p,a,b)[0],j,nearest(p,a,b)[1])for j,(a,b)in enumerate(zip(L,L[1:])));out.append(dict(distance_m=m[0],line_index=i,source_segment=m[1],point_local_m=m[2]))
 return sorted(out,key=lambda a:a['distance_m'])[:3]
nearest_rivers={k:near_lines(v,lines)for k,v in anchors.items()};nearest_roads={k:near_lines(v,roads)for k,v in anchors.items()if k in ('lower_city_road','planned_depot','quarry_lip')};assert all(nearest_rivers[k][0]['line_index']==41 for k in anchors)
actors=json.load(open(C/'city_live_survey_initial.json'))['actors'];by={a['label']:a for a in actors};river_records={k:by[k]for k in ('West_River_41','West_River_42','W04_DuesBridge','C1_StoneGate_01','W04_Burgess_102','W04_Burgess_103')};assert river_records['West_River_41']['meshes'][0]['asset'].startswith('/Game/HOE/World/West/Watershed/SM_West_River_41')
# Read actual previously authored water mesh vertices and source rows, not generated width assumption.
waterrows={};water_selected=[]
for i in (41,42):
 name=f'West_River_{i:02d}';m=next(r for r in meta if r['name']==name);f=P/(name+'.mesh');raw=array.array('f');raw.frombytes(f.read_bytes()[:m['vertices']*44]);assert len(raw)==m['vertices']*11 and m['vertices']%9==0
 v=[loc([raw[j*11+k]+m['center'][k]for k in range(3)])for j in range(m['vertices'])];rows=[v[j:j+9]for j in range(0,len(v),9)];assert m['triangles']==(len(rows)-1)*16
 waterrows[name]=dict(actor=river_records[name],source_center_cm=m['center'],vertices=m['vertices'],triangles=m['triangles'],source_length_m=sum(math.dist(a[:2],b[:2])for a,b in zip(lines[i],lines[i][1:])),source_start_local_m=lines[i][0],source_end_local_m=lines[i][-1],source_file_sha256=hashlib.sha256(f.read_bytes()).hexdigest().upper(),source_mesh_no_collision=True)
 if i==41:
  # Candidate confluence away from existing DuesBridge, exact source rows. Not a chosen outlet or ideal terrain path.
  for label,target in [('WestOutletRecon',(620,-1190)),('CentralOutletRecon',(850,-1182))]:
   j=min(range(len(rows)),key=lambda j:math.dist(rows[j][4][:2],target));row=rows[j];assert math.dist(row[4][:2],(1041,-1178))>100
   n=(row[-1][0]-row[0][0],row[-1][1]-row[0][1]);L=math.hypot(*n);n=(n[0]/L,n[1]/L);probe=[]
   for off in (-40,-30,-24,-20,-16,-12,-8,-4,0,4,8,12,16,20,24,30,40):probe.append([row[4][0]+off*n[0],row[4][1]+off*n[1]])
   water_selected.append(dict(id=label,row=j,center=row[4],source_surface_width_m=L,source_water_level_local_m=row[4][2],vertices_local_m=row,distance_to_DuesBridge_m=math.dist(row[4][:2],(1041,-1178)),cross_section_points_local_m=probe))
# Actual 5m prior rail survey sample nearest each proposed bridge site; no bridge elevation assumed.
G5={tuple(x['xy_local_m']):x for g in rs['grids'].values()for x in g['samples']if x['landscape']};road40=roads[39];bridge_candidates=[]
for k in (4,3,2,5):
 q=route['full_haul_to_depot_axis']['controls'][k]['point_local_m'];x,y,z=q;best=min(G5,key=lambda p:math.dist(p,(x,y)));g=G5[best]['landscape']['z_local_m'];road=near_lines((x,y),[road40])[0]['point_local_m'];rg=min(G5,key=lambda p:math.dist(p,road[:2]));bridge_candidates.append(dict(rail_control_index=k,rail_xy=[x,y],rail_datum_m=z,nearest_actual_land_sample_xy=best,nearest_actual_land_z_m=g,rail_datum_minus_land_m=z-g,nearest_source_road39_xy=road,road_nearest_actual_land_xy=rg,road_nearest_actual_land_z_m=G5[rg]['landscape']['z_local_m'],road_rail_separation_m=math.dist((x,y),road[:2]),status='RECON_ONLY_NO_BRIDGE_APPROVAL'))
# Existing regional actual historical 8m near water/48m coarse elsewhere. Exact source data sampled independently, not current fine-grade proof.
a=array.array('i');h=array.array('f');a.frombytes((P/'xy.bin').read_bytes());h.frombytes((P/'z.bin').read_bytes());assert len(a)==2*len(h);B=[world(x,y)for x in(300,1200)for y in(-1350,250)];xmin,xmax=min(x for x,y,z in B)-5000,max(x for x,y,z in B)+5000;ymin,ymax=min(y for x,y,z in B)-5000,max(y for x,y,z in B)+5000;G={(x,y):z for (x,y),z in zip(zip(a[::2],a[1::2]),h)if xmin<=x<=xmax and ymin<=y<=ymax};base=-41*126*800

def H(x,y):
 X,Y,_=world(x,y)
 for p in (800,4800):
  a=math.floor((X-base)/p)*p+base;b=math.floor((Y-base)/p)*p+base;K=[(a,b),(a+p,b),(a+p,b+p),(a,b+p)]
  if all(k in G for k in K):
   t=(X-a)/p;u=(Y-b)/p;return (sum(q*G[k]for q,k in zip(((1-t)*(1-u),t*(1-u),t*u,(1-t)*u),K))-O[2])/100,p/100
 return None
# Recon lattice, not proposed final path; identify west of quarry ring and actual river banks.
coarse=[dict(x=x,y=y,z_and_grid_m=H(x,y))for y in range(100,-1301,-50)for x in range(400,1101,50)]
zones={'front':[(480.,720.,-215.,-65.,5.)],'downstream':[(530.,825.,-600.,-210.,10.),(530.,1020.,-1220.,-600.,20.)],'confluence':[(q['center'][0]-24,q['center'][0]+24,q['center'][1]-42,q['center'][1]+42,2.)for q in water_selected]}
# Exact 1m bridge reconnaissance cross grids: each local road/rail candidate separately, sample 31m both axes (not road/rail moves).
fine=[]
for q in bridge_candidates:
 for key,pt in [('Road39',q['nearest_source_road39_xy']),('Rail',q['rail_xy'])]:
  x,y=pt;fine.append(dict(id=f'{key}_{q["rail_control_index"]}',center=[x,y],station_spacing_m=1.,axis_probe_xy=[[x+i,y+j]for i in range(-15,16)for j in (-8,-4,0,4,8)]+[[x+i,y+j]for j in range(-15,16)for i in(-8,-4,0,4,8)]))
paths=[source,P/'rivers.json',P/'water.json',P/'verified.json',P/'xy.bin',P/'z.bin',P/'West_River_41.mesh',P/'West_River_42.mesh',D/'W04_QuarryCaveDepot_RouteCandidate.json',D/'W04_QuarryRingReservePlan.json',D/'ProvinceWest_RailSurvey_20261230_002732.json',C/'city_live_survey_initial.json']
result=dict(status='OFFLINE_ACTUAL_WATERSHED_PROBE_CONTRACT_NO_ROUTE_APPROVAL',historical_gate_frame=[*O,yaw],source_hashes={str(p.relative_to(R))if p.is_relative_to(R)else str(p):hashlib.sha256(p.read_bytes()).hexdigest().upper()for p in paths},nearest_rivers=nearest_rivers,nearest_roads=nearest_roads,water_meshes=waterrows,confluence_recon=water_selected,bridge_recon=bridge_candidates,ring_reserve_bbox=ring['bbox_local_m'],terrain_coarse_actual=coarse,live_probe_zones=zones,live_fine_cross_profiles=fine,warnings=['Existing main river #41 is >1.2km from city/depot, not a local decorative creek. Confluence candidates 100m+ from historical DuesBridge.','Source road #39 passes x~627, candidate haul rail x~657-680: distinct crossing opportunities, actual road actor/collision and rail formation still need live proof.','Existing rail axis and ring nearly meet near y−310 (x760 vs ring x763). Do not force a tributary through that pinch or assume only two passages. Find a natural lower corridor or review future alignment with owner.','WestSurface 8/48m survey historical; local coarse terrain can be used to prioritize probes only, never infer continuous bed/grade. Exact 1–2m follow-up along selected channel, actual confluence water visual LOD0 mesh and bed, exact road/rail approach elevation required.','No automatic landscape carving, no main Province_West edits, no placement approved.'])
out=DOC/'chernokorye-front-stream-audit.json';out.write_text(json.dumps(result,indent=2),encoding='utf8');print('W04 AUDIT',hashlib.sha256(out.read_bytes()).hexdigest().upper());print('bridge recon',bridge_candidates);print('outlets',[(q['id'],q['center'],q['source_surface_width_m'],q['distance_to_DuesBridge_m'])for q in water_selected])

