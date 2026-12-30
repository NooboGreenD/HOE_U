"""Read-only staged actual survey for 18 whole-building city reservations, no placement/saving. Root only, current candidate."""
import unreal as u,json,math,os,hashlib,time,traceback
from pathlib import Path
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');DOC=R/'docs/w04';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest().upper();P=DOC/'chernokorye-lower-integrated-urban-reserve-v1.json';assert sha(P)=='08EEB300F33A171B2F1AEFA0FB612D550F57D765CC89641387FFCF2E7FC051A8';plan=json.load(open(P));assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1';mode=os.environ.get('HOE_C1_INTEGRATED_SURVEY_STAGE','A');assert mode in('A','B','C','ALL');stages=['A','B','C']if mode=='ALL'else[mode];assert sha(D/'lower_posad_stage2_candidate_survey.json')==plan['source_hashes']['terrain'];G={(v['x'],v['y']):v for v in json.load(open(D/'lower_posad_stage2_candidate_survey.json'))['coarse_2m_targeted_1m']};assert len(G)==7219
MP=R/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';start_sha=sha(MP);expect=os.environ.get('HOE_C1_INTEGRATED_EXPECTED_MAP_SHA256',plan['current_saved_map_sha256']).upper();assert start_sha==expect,('live candidate disk hash mismatch',start_sha,expect);baseline=json.load(open(D/'rear_infill_v5_saved_snapshot.json'));assert sha(D/'rear_infill_v5_saved_snapshot.json')==plan['current_saved_snapshot_sha256'];current_base=Path(os.environ['HOE_C1_INTEGRATED_BASELINE_PATH']) if 'HOE_C1_INTEGRATED_BASELINE_PATH'in os.environ else D/'rear_infill_v5_saved_snapshot.json';assert current_base.parent==D and sha(current_base)==os.environ.get('HOE_C1_INTEGRATED_BASELINE_SHA256',plan['current_saved_snapshot_sha256']).upper();current=json.load(open(current_base));assert len(current)>=300 and all(current.get(k)==v for k,v in baseline.items())
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w.get_path_name()=='/Game/HOE/Maps/Chernokorye_RebuildCandidate.Chernokorye_RebuildCandidate' and not level.is_in_play_in_editor();orig=list(sub.get_all_level_actors());names={a.get_name():a.get_actor_label()for a in orig};assert len(names)==len(current) and names=={k:v[0]for k,v in current.items()};land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land;ignore=[a for a in orig if a not in land];by={a.get_actor_label():a for a in orig};V=u.Vector;GEP=lambda a,p:a.get_editor_property(p);O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;t=math.radians(YAW);c,s=math.cos(t),math.sin(t)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
def dirty():return ([p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name()for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])
def trace(x,y,ig,complex=False):
 p=at(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,18000),p-V(0,0,18000),u.TraceTypeQuery.ECC_VISIBILITY,complex,ig,u.DrawDebugTrace.NONE,True);h=r[1]if isinstance(r,tuple)else r;raw=h.to_tuple()if h and h.to_tuple()[0]else None;return dict(actor=raw[9].get_actor_label(),xyz=local(raw[5]),normal=str(raw[6]))if raw and raw[9]else None
assert dirty()==([],[]);report=dict(status='INCOMPLETE',stage=mode,map=w.get_path_name(),map_sha256=start_sha,actor_count=len(orig),protected_actor_names_preserved=True,no_save=True,new_placement=False,plan_sha256=sha(P),roads={},lots={},junctions={},grid={},anchor_candidates=[],rail={},missing_terrain=0,missing_top=0,old_grid_exact_overlap_count=0,old_grid_max_error_cm=0.,obstruction_counts={});cache={}
def probe(x,y,kind):
 key=(round(x,5),round(y,5))
 if key not in cache:
  g=trace(x,y,ignore);top=trace(x,y,[]);co=trace(x,y,[],True);r=dict(x=x,y=y,terrain=g,top_simple=top,top_complex=co);cache[key]=r
  if not g:report['missing_terrain']+=1
  if not top or not co:report['missing_top']+=1
  if key in G and g:report['old_grid_exact_overlap_count']+=1;report['old_grid_max_error_cm']=max(report['old_grid_max_error_cm'],abs(g['xyz'][2]-G[key]['terrain']['z'])*100)
  if top and(top['actor'] not in {a.get_actor_label()for a in land}):report['obstruction_counts'][top['actor']]=report['obstruction_counts'].get(top['actor'],0)+1
 return cache[key]
def rect_grid(x0,y0,x1,y1,step):return [(x0+(x1-x0)*i/math.ceil((x1-x0)/step),y0+(y1-y0)*j/math.ceil((y1-y0)/step))for i in range(math.ceil((x1-x0)/step)+1)for j in range(math.ceil((y1-y0)/step)+1)]
def footprint(q):
 x,y=q['center_xy'];W,L=q['footprint_m'];t=math.radians(q['yaw_local_deg']);c,s=math.cos(t),math.sin(t);return [(x+u*c-v*s,y+u*s+v*c)for u,v in rect_grid(-W/2-.5,-L/2-2,W/2+.5,L/2+2,1.)]
try:
 for stage in stages:
  roadids={'A':['R1_B055_Right','R2_Parallel','B055_RightTurn'],'B':['LowerCrosslink'],'C':['GardenLowerArrivalReserve']}[stage]
  for road in plan['roads']:
   if road['id']not in roadids:continue
   rr=[]
   for row in road['rows']:
    x,y=row['xy'];offsets=row['offsets'];# derive local road tangent from neighboring rows (all current controls are piecewise straight, no final curve claimed)
    i=len(rr);rows=road['rows'];a=rows[max(0,i-1)]['xy'];b=rows[min(len(rows)-1,i+1)]['xy'];dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);assert L>0;nx,ny=-dy/L,dx/L;rr.append(dict(station=row['station'],center=[x,y],cross=[probe(x+nx*v,y+ny*v,'road')for v in offsets]))
   report['roads'][road['id']]=rr
  for q in plan['lots']:
   if q['stage']!={'A':1,'B':2,'C':3}[stage]:continue
   rows=[probe(x,y,'lot')for x,y in footprint(q)];vals=[v['terrain']['xyz'][2]for v in rows if v['terrain']];occupied=sorted({v['top_simple']['actor']for v in rows if v['top_simple']and v['terrain']and v['top_simple']['actor']!=v['terrain']['actor']});report['lots'][q['id']]=dict(catalog=q['catalog'],footprint_m=q['footprint_m'],xy=q['center_xy'],yaw=q['yaw_local_deg'],probes=rows,missing=len(rows)-len(vals),terrain_relief_m=max(vals)-min(vals)if vals else None,ground_max=max(vals)if vals else None,ground_min=min(vals)if vals else None,actual_occupied_actor_labels=occupied,placement_not_approved=True)
  # Node survey exact 0.5m grid, separate T arms, no generation. B055 feeder exact pedestrian approach.
  nodes={'A':[('R1_Hauliers',plan['roads'][0]['control'][0]),('R2_Hauliers',plan['roads'][1]['control'][0]),('B055_RightTurn',[-18,-40]),('B055_Forecourt',[-29,-40])],'B':[('R1_Lower',[-18,-66]),('R2_Lower',[17,-66])],'C':[('GardenLowerArrival',[35,-66]),('GardenOuter',[44,-69])]}[stage]
  for name,(x,y) in nodes:report['junctions'][name]=[probe(a,b,'junction')for a,b in rect_grid(x-4.3,y-4.3,x+4.3,y+4.3,1.)]
  # Fresh lower and outer survey only, bounded 2m grid; no main terrain modification.
  if stage=='B':report['grid']['lower_crosslink_fresh']=[probe(x,y,'grid')for x,y in rect_grid(-40,-73,25,-57,2.)]
  if stage=='C':report['grid']['lower_garden_outer_fresh']=[probe(x,y,'grid')for x,y in rect_grid(-18,-86,55,-57,2.)]
 # Read actual loaded protected actor AABBs and semantic anchors; absence means not yet located, never infer orientation.
 for a in orig:
  name=a.get_actor_label();n=name.lower()
  if any(k in n for k in ('garden','training','orchard','harvest','civic','gate','market','quarry','rail','ballast','depot','train')):
   p,e=a.get_actor_bounds(False);report['anchor_candidates'].append(dict(label=name,center=local(p),world_bounds_cm=[p.x-e.x,p.y-e.y,p.z-e.z,p.x+e.x,p.y+e.y,p.z+e.z]))
 physical=['W04_Candidate_Pilot_BallastSupport','W04_Candidate_Pilot_Track','W04_Candidate_Train_R479','W04_Candidate_Train_Ore01'];assert all(n in by for n in physical);bounds={}
 for n in physical:p,e=by[n].get_actor_bounds(False);assert e.x>0 and e.y>0;bounds[n]=[p.x-e.x,p.y-e.y,p.x+e.x,p.y+e.y]
 def bb(q):vs=[at(x+dx,y+dy)for x,y in q for dx in(-.5,.5)for dy in(-.5,.5)];return [min(v.x for v in vs),min(v.y for v in vs),max(v.x for v in vs),max(v.y for v in vs)]
 def gap(a,b):return math.hypot(max(a[0]-b[2],b[0]-a[2],0),max(a[1]-b[3],b[1]-a[3],0))/100
 ps=[(q['id'],q['polygon'])for q in plan['lots']]+[(q['id'],p)for q in plan['roads']for p in q['polygons']];m=min((gap(bb(p),b),id,n)for id,p in ps for n,b in bounds.items());report['rail']=dict(minimum_world_AABB_gap_m=m,actual_bounds=bounds,offline_route_exclusion=plan['rail_offline_minimums_m']);assert m[0]>=15.
 report['unique_probe_count']=len(cache);report['status']='ACTUAL_SURVEY_COMPLETE_CONDITIONAL_NO_PLACEMENT'if report['missing_terrain']==report['missing_top']==0 else'ACTUAL_SURVEY_INCOMPLETE_MISSING_PROBES_NO_PLACEMENT'
except Exception:report['status']='ACTUAL_SURVEY_ERROR_NO_PLACEMENT';report['error']=traceback.format_exc()
finally:
 assert dirty()==([],[]) and {a.get_name():a.get_actor_label()for a in sub.get_all_level_actors()}==names and sha(MP)==start_sha;out=D/('lower_integrated_urban_actual_'+mode+'_'+time.strftime('%Y%m%d_%H%M%S')+'.json');assert not out.exists();out.write_text(json.dumps(report,indent=2),encoding='utf8');print('LOWER INTEGRATED URBAN SURVEY',report['status'],report.get('unique_probe_count'),str(out),report['missing_terrain'],report['missing_top'])
if report['status']=='ACTUAL_SURVEY_ERROR_NO_PLACEMENT':raise RuntimeError(report['error'])

