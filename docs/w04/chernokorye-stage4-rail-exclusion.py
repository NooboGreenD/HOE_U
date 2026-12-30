import json,math,pathlib,hashlib
R=pathlib.Path(r'E:\HOE_5\HOE_U\docs\w04');D=pathlib.Path(r'D:\HOEForgeboxBuilds\W04RailSurveyStaging');src=(R/'chernokorye-stage2-rail-exclusion.py').read_text(encoding='utf-8-sig');e={};exec(src.split('areas={}')[0],e)
rear=json.load(open(R/'chernokorye-rear-court-plan-v4.json'));spurs=json.load(open(R/'chernokorye-rear-court-spurs.json'));street=json.load(open(R/'chernokorye-lower-street-network-v3.json'));assert rear['survey_sha256']==street['survey_sha256'];areas={}
for i,q in enumerate(rear['segments']):
 if 'row_fractions' in q:
  for k in (0,1):areas[f'RearV4_{i}_{k}']=[q['A_poly'][k],q['B_poly'][k],q['B_poly'][k+1],q['A_poly'][k+1]]
 else:areas[f'RearV4_{i}']=[q['A'][0],q['B'][0],q['B'][1],q['A'][1]]
for spur in spurs:
 for i,q in enumerate(spur['segments']):areas[f'RearSpur_{spur["id"]}_{i}']=[q['A'][0],q['B'][0],q['B'][1],q['A'][1]]
for name,Q in list(areas.items()):
 c=[sum(x[k]for x in Q)/len(Q)for k in (0,1)];areas[name]=[[p[k]+math.copysign(.12,p[k]-c[k])for k in (0,1)]for p in Q]
def strip(a,b,w=7.44):
 L=math.dist(a,b);n=(-(b[1]-a[1])/L*w/2,(b[0]-a[0])/L*w/2);return [(a[0]+n[0],a[1]+n[1]),(b[0]+n[0],b[1]+n[1]),(b[0]-n[0],b[1]-n[1]),(a[0]-n[0],a[1]-n[1])]
for name,road in street['roads'].items():
 for i,(a,b) in enumerate(zip(road['rows'],road['rows'][1:])):areas[f'{name}_{i}']=strip(a['p'],b['p'])
areas['WestT_MainEnvelope']=e['rect'](-43.,12.75,20.,11.3,0);areas['WestT_SouthEnvelope']=e['rect'](-43.,7.4,7.44,10.,0);E,N,A=[street['east_merge'][k] for k in ('existing_cut','center','haul_cut')];areas['EastMerge_OldArm']=strip(E,N);areas['EastMerge_HaulArm']=strip(A,N);areas['EastMerge_CenterEnvelope']=e['rect'](*N,8.,8.,0)
results={}
for name,poly in areas.items():
 Q=[e['oldlocal'](*p) for p in poly];results[name]={'actual_pilot_ballast_m':e['pd'](Q,e['ballastrect']),'actual_pilot_centerline_m':e['pl'](Q,e['pilotline']),'reserved_haul_axis_m':e['pl'](Q,e['full'])-6.,'reserved_depot_perimeter_m':e['pd'](Q,e['depotrect'])-5.,'reserved_quarry_ring_m':e['pl'](Q,e['ringline'])-6.,'reserved_cavern_approach_m':e['pl'](Q,e['caveline'])-20.}
labels=('RearV4','RearSpur','Market','Hauliers','WestT','EastMerge');summary={name:{k:min((v[k],a)for a,v in results.items()if a.startswith(name))for k in next(iter(results.values()))}for name in labels};assert all(x[0]>2. for d in summary.values()for x in d.values());hashpaths=[D/'W04_QuarryCaveDepot_RouteCandidate.json',D/'W04_QuarryRingReservePlan.json',D/'W04_RebuildCandidate_PilotSaved_20261230_005040.json',D/'W04_RebuildCandidate_ConsistSavedReload_20261230_005648.json',R/'chernokorye-rear-court-plan-v4.json',R/'chernokorye-rear-court-spurs.json',R/'chernokorye-lower-street-network-v3.json'];out=dict(status='OFFLINE_RAIL_EXCLUSION_GEOMETRY_PASS_NOT_LIVE_GUARD',source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest().upper()for p in hashpaths},reserved_buffers_m={'haul_axis':6,'quarry_ring':6,'depot_perimeter':5,'cavern_approach':20},area_count=len(areas),summary=summary,per_area=results,limitations='Actual old ballast pad and source rail/consist saved proof; future rail reserves use frozen source engineering buffers. Rear includes split v4 terminal polyline and guard overhang. New West T uses conservative complete 20x11.3m outer rectangle and south arm. Live current map/rail guard still required by root; no placement authorized.')
with open(R/'chernokorye-stage4-rail-exclusion.json','x',encoding='utf8')as f:json.dump(out,f,indent=2)
print(json.dumps(summary,indent=2));print('areas',len(areas))

