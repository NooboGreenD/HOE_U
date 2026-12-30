"""Read-only expanded U1Left survey, civic hall complete unscaled envelope,
structural supports, public/service thresholds and future wall reserve.
No spawn, no map load, no actor/component edits, no save/play.
Run only with root's coordinated editor slot and exact candidate map.
"""
import unreal as u, os, math, json, hashlib
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_CIVIC_SURVEY_AUTHORIZED')=='1'
MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
assert os.environ.get('HOE_CHERNOKORYE_CIVIC_SURVEY_MAP')==MAP
OUT=Path(os.environ['HOE_CHERNOKORYE_CIVIC_SURVEY_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
SRC=Path(r'E:/HOE_5/HOE_U/tools/art/w04/house_catalog_candidate/UpperCivicHall')
manifest=json.loads((SRC/'manifest.json').read_text(encoding='utf-8-sig'))
freeze=json.loads((SRC/'freeze_verified_sha256.json').read_text(encoding='utf-8-sig'))
assert manifest['footprint_m']==[23.6,22.0] and manifest['front_source_axis']=='+Y' and manifest['floors_m']==[.2,4.65,8.6]
assert len(freeze)==9 and all(hashlib.sha256((SRC/f).read_bytes()).hexdigest()==h for f,h in freeze.items())
C=(-2314473.0435799686,-905127.9978263649,11962.567521171895,102.35445404052739);co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));V=u.Vector
O=(55.,28.5,.30)
def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(v):
    x=(v.x-C[0])/100;y=(v.y-C[1])/100
    return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
def vec(v):return [float(v.x),float(v.y),float(v.z)]
actors=sub.get_all_level_actors();land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land
assert not any(a.get_actor_label()=='WallSpline_Test' for a in actors),'Old sandbox wall still present; stop'
assert len([a for a in actors if a.get_actor_label()=='C1_Rebuild_WallSegment_01_18m'])==1
ignore=[a for a in actors if a not in land]
def hit(x,y,ig):
    p=world(x,y);q=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ig,u.DrawDebugTrace.NONE,True)
    h=q[1] if isinstance(q,tuple) else q;t=h.to_tuple() if h else None
    if not t or not t[0]:return None
    c=t[10];a=c.get_owner() if c and hasattr(c,'get_owner') else None
    return {'z_local_m':local(t[5])[2],'actor':a.get_actor_label() if a and hasattr(a,'get_actor_label') else None,'component':c.get_name() if c else None}
def point(x,y):
    # Landscape only and highest current scene geometry at same coordinate.
    return {'x_m':x,'y_m':y,'terrain':hit(x,y,ignore),'top':hit(x,y,[])}
def steps(a,b,step):
    n=max(1,math.ceil((b-a)/step));return [a+(b-a)*i/n for i in range(n+1)]
# Full source component envelopes include Trim, Roof and floor projections.
part_bounds=[]
for part in manifest['parts']:
    p=part['pivot_source_m'];lo,hi=part['bounds_local_m']
    x0=O[0]+p[0]+lo[0];x1=O[0]+p[0]+hi[0]
    y0=O[1]-p[1]-hi[1];y1=O[1]-p[1]-lo[1]
    z0=O[2]+p[2]+lo[2];z1=O[2]+p[2]+hi[2]
    part_bounds.append({'part':part['name'],'bounds_c1_m':[[x0,y0,z0],[x1,y1,z1]],'pivot_c1_m':[O[0]+p[0],O[1]-p[1],O[2]+p[2]]})
allmin=[min(r['bounds_c1_m'][0][i] for r in part_bounds) for i in range(3)]
allmax=[max(r['bounds_c1_m'][1][i] for r in part_bounds) for i in range(3)]
regions={
 'HallFullEnvelopeAndEdge':(42.4,67.6,16.3,40.5,1.),
 'PublicApproachAndSpine':(51.,59.,0.,17.5,1.),
 'ServiceLandingAndUphillWalk':(43.,65.6,39.4,43.,1.),
 'FutureWallAndGateExclusionReserve':(31.5,42.85,0.,55.5,2.),
}
rows=[]
for name,(x,X,y,Y,st) in regions.items():
    ps=[point(a,b) for a in steps(x,X,st) for b in steps(y,Y,st)]
    v=[p['terrain']['z_local_m'] for p in ps if p['terrain']];tops={}
    for p in ps:
        h=p['top'];k=h['actor'] if h else 'NO HIT';tops[k]=tops.get(k,0)+1
    row={'name':name,'bounds_local_m':[x,X,y,Y],'max_grid_step_m':st,'count':len(ps),'missing_terrain':len(ps)-len(v),'terrain_range_m':[min(v),max(v)] if v else None,'top_counts':tops,'probes':ps}
    rows.append(row);print('HOE C1 CIVIC SURVEY REGION',name,len(ps),row['missing_terrain'],row['terrain_range_m'],tops)
# Proposed modular support line centres. Include each pad's four corners, no
# actual structure assumption. Heights above terrain to base datum only.
supports=[]
for x in (44.2,50.,56.,62.,65.8):
    for y in (18.5,23.5,28.5,33.5,37.8):
        ps=[point(x+a,y+b) for a,b in [(0,0),(-.75,-.75),(-.75,.75),(.75,-.75),(.75,.75)]]
        v=[p['terrain']['z_local_m'] for p in ps if p['terrain']]
        supports.append({'center_m':[x,y],'pad_size_m':[1.5,1.5],'probes':ps,'height_to_origin_m':[O[2]-max(v),O[2]-min(v)] if len(v)==5 else None})
keypoints=[
 ('PublicArcadeOuter',55.,17.5),('PublicDoor',55.,20.71),('PublicSpineAtY0',55.,0.),
 ('PublicLanding',55.,15.),('ServiceDoor',63.15,39.5),('ServiceLanding',63.15,41.),
 ('ServiceUphillReturn',44.3,41.),('WallCenterNearHall',36.,28.5),('TowerAnchor',36.,52.1)
]
critical=[{'key':k,**point(x,y)} for k,x,y in keypoints]
assert len(sub.get_all_level_actors())==len(actors)
res={'map':MAP,'frame_cm_yaw':C,'origin_c1_m':O,'origin_world_cm':vec(world(*O)),'actor_yaw_deg':C[3],'scale':[1,1,1],
     'source_to_c1_axis':[1,-1,1],'all_source_part_envelope_c1_m':[allmin,allmax],'parts':part_bounds,
     'public_floor_m':O[2]+.2,'service_floor_m':O[2]+.2,
     'ordinary_future_wall_center_x_m':36.,'ordinary_wall_half_width_m':3.84,'nominal_clearance_to_hall_edge_m':allmin[0]-(36.+3.84),
     'regions':rows,'supports':supports,'critical_points':critical,'scope':'readonly; geometry of unplaced future wall, foundations and public/service routes requires independent actual assembly proof'}
OUT.write_text(json.dumps(res,indent=2),encoding='utf-8');print('HOE C1 CIVIC HALL EXPANDED READONLY SURVEY PASS',str(OUT),len(rows),len(supports))
