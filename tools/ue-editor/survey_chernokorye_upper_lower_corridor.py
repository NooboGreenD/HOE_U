"""Read-only current upper/lower city corridor and terrace feasibility survey. Does not spawn, save, Play, alter geometry or profile.
Report-only, not a placement approval; future generated gate/roof clearances separately required.
"""
import os, math, json, hashlib
from pathlib import Path
import unreal as u
assert os.environ.get('HOE_C1_CORRIDOR_SURVEY')=='1'
MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
assert os.environ['HOE_C1_CORRIDOR_MAP']==MAP
OUT=Path(os.environ['HOE_C1_CORRIDOR_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
FILE=Path(r'E:/HOE_5/HOE_U/HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap')
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
oldsha=sha(FILE);assert oldsha==os.environ['HOE_C1_CORRIDOR_EXPECTED_SHA256'].lower()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();assert len(actors)==int(os.environ['HOE_C1_CORRIDOR_EXPECTED_ACTORS'])
labels=sorted(a.get_actor_label() for a in actors);assert 'WallSpline_Test' not in labels and labels.count('C1_Rebuild_WallSegment_01_18m')==1
land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land;ignore=[a for a in actors if a not in land]
C=(-2314473.0435799686,-905127.9978263649,11962.567521171895,102.35445404052739);co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));V=u.Vector

def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def hit(x,y,ig):
    p=world(x,y);q=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ig,u.DrawDebugTrace.NONE,True)
    h=q[1] if isinstance(q,tuple) else q;t=h.to_tuple() if h else None
    if not t or not t[0]:return None
    c=t[10];a=c.get_owner() if c and hasattr(c,'get_owner') else None
    return {'z':(t[5].z-C[2])/100,'label':a.get_actor_label() if a and hasattr(a,'get_actor_label') else None,'component':c.get_name() if c else None}
def steps(a,b,s):
    n=max(1,math.ceil((b-a)/s));return [a+(b-a)*i/n for i in range(n+1)]
def pt(x,y):return {'x':x,'y':y,'terrain':hit(x,y,ignore),'top':hit(x,y,[])}
def box(name,x0,x1,y0,y1,step):
    points=[pt(x,y) for x in steps(x0,x1,step) for y in steps(y0,y1,step)]
    terrain=[r['terrain']['z'] for r in points if r['terrain']];top_counts={}
    for r in points:
        k=r['top']['label'] if r['top'] else 'NO HIT';top_counts[k]=top_counts.get(k,0)+1
    return {'name':name,'bounds':[x0,x1,y0,y1],'count':len(points),'missing_terrain':len(points)-len(terrain),'terrain_range':[min(terrain),max(terrain)] if terrain else None,'top_counts':top_counts,'points':points}
# Historical design evidence, not current terrain or automatic road placement.
ROOT=Path(r'E:/HOE_5/HOE_U');SRC=ROOT/'HOE/Saved/Zasevye/suburbways.json';GRID=ROOT/'HOE/Saved/Zasevye/castle_grid.json';HOLD=ROOT/'tools/ue-editor/w04_hold.py';LOWER=ROOT/'docs/w04/chernokorye-lower-street-network-v3.json'
assert sha(SRC)=='b9cfa0ebb4c063d748012614bae0e2641de38a8f92966db4cc877c51c2bd16e8' and sha(GRID)=='6d50e9af7e58070941bb31f3a01cdd358328c128eb6e1fe53f84944f4003b728' and sha(HOLD)=='6cb2da358e10b9ac85caa567bd409c6c1951cacf06e7bc68984fe13c6e086b52' and sha(LOWER)=='a3abccf8ed1750d2786441578c4ead009d9e265fd5ed338743123652f15588d4'
oldways=json.loads(SRC.read_text());low=json.loads(LOWER.read_text());A=(-2337128.629,-856211.793,3671.268,74.61460876464841);ac=math.cos(math.radians(A[3]));asi=math.sin(math.radians(A[3]))
def lower_to_c1(x,y,z=0):
    v=V(A[0]+100*(x*ac-y*asi),A[1]+100*(x*asi+y*ac),A[2]+100*z);X=(v.x-C[0])/100;Y=(v.y-C[1])/100;return [X*co+Y*si,Y*co-X*si,(v.z-C[2])/100]
market=low['roads']['Market']['control'][-1];assert market==[-68.,8.5];tip=lower_to_c1(*market);sq=min(oldways['square'],key=lambda p:math.dist(tip[:2],p[:2]));assert math.dist(tip[:2],sq[:2])<3.
rows=[]
# Full continuous landscape survey covers central/left/right slopes, cliffs,
# adjacent parcels and both original crest/lower anchors without moving either.
rows.append(box('BroadCorridorTerrainCurrent',40.,550.,-115.,185.,5.))
# Current actual lower arrival and historical square are only 2.62m apart in
# plan. Need actual top collision/grade and exact existing Market road edge.
rows.append(box('CurrentMarketHistoricSquareTie',tip[0]-12,tip[0]+12,tip[1]-12,tip[1]+12,1.))
# Independent specific natural reserve patches, all archive Landscape, need
# current actual proof. Narrower buildable house rows within each are later.
for name,x0,x1,y0,y1 in [('LowerMarketUpper_Terrace',440,465,130,165),('LowerLinkSouth_Terrace',450,485,70,105),('MiddleLeftTrade_Terrace',375,400,120,150),('MiddleLeftFreight_Terrace',330,355,125,155),('MiddleRightGarden_Terrace',295,340,-80,-45),('MiddleRightSmall_Terrace',300,325,-70,-45),('UpperLeftShelf_Terrace',150,195,120,160),('UpperLeftSmall_Terrace',165,190,130,155),('UpperLeftCivic_Terrace',90,120,145,175),('UpperRightTerrace',90,110,-75,-50),('UpperRightSmall',115,135,-45,-20),('MidContourLeft',210,235,130,160),('CentralLink',400,435,20,45),('LowerMarketShelf',445,475,135,160),('CivicAndUpperGateApproach',36,80,-25,43)]:
    rows.append(box(name,x0,x1,y0,y1,2.5))
# Dense cliff cross sections on the historically raised upper spine. Distinct
# industrial x153+ / y100 ore/lift preserved, no public shortcut through shaft.
rows.append(box('UpperCliffShelfTransition',50,110,-85,85,5.))
rows.append(box('IndustrialLiftAndShaftReserve',115,195,45,110,5.))
# Existing historical source routes, exact points plus archive planned road deck
# (not current ground). Downsample to <=~5m and preserve segment endpoints.
def route(name,pts,kind):
    p=[];station=0.
    for i,(A,B) in enumerate(zip(pts,pts[1:])):
        x,y,z=A;X,Y,Z=B;length=math.dist((x,y),(X,Y));nx=-(Y-y)/length if length>1e-6 else 0;ny=(X-x)/length if length>1e-6 else 0
        if length<1e-6:continue
        nn=max(1,math.ceil(length/5.))
        for k in range(nn+(1 if i==len(pts)-2 else 0)):
            t=k/nn;cx=x+(X-x)*t;cy=y+(Y-y)*t;cz=None if z is None or Z is None else z+(Z-z)*t
            for off in (-6.,-3.,0.,3.,6.):
                q=pt(cx+nx*off,cy+ny*off);q.update(station_m=station+length*t,offset_m=off,planned_historic_deck_m=cz,center=[cx,cy]);p.append(q)
        station+=length
    def summary(q):
        vs=[r['terrain']['z'] for r in q if r['terrain']];tops={}
        for r in q:
            k=r['top']['label'] if r['top'] else 'NO HIT';tops[k]=tops.get(k,0)+1
        return {'count':len(q),'missing_terrain':len(q)-len(vs),'terrain_range':[min(vs),max(vs)] if vs else None,'top_counts':tops}
    center=[r for r in p if r['offset_m']==0];deltas=[r['planned_historic_deck_m']-r['terrain']['z'] for r in center if r['planned_historic_deck_m'] is not None and r['terrain']]
    grade=[]
    for a,b in zip(center,center[1:]):
        if a['terrain'] and b['terrain'] and b['station_m']>a['station_m']+1e-5:grade.append(abs(b['terrain']['z']-a['terrain']['z'])/(b['station_m']-a['station_m'])*100)
    rows.append({'name':name,'route_kind':kind,'length_m':station,'control_points':pts,'center':summary(center),'cross':summary(p),'historic_deck_minus_actual_ground_range_m':[min(deltas),max(deltas)] if deltas else None,'current_center_max_raw_grade_pct':max(grade) if grade else None,'points':p})
for key in ('square','hauliers','smoke','ore','supply','eastern','garden','orchard'):
    # Original routes are sampled around 1.5m; use every third record + endpoint.
    raw=oldways[key];sample=raw[::3];sample=sample if sample[-1]==raw[-1] else sample+[raw[-1]]
    route('Historical_'+key,[[p[0],p[1],p[5]] for p in sample],'industrial/freight reserve, do not use as public street' if key in ('ore','supply') else 'historical source route, no current grade approval')
route('Historical_UpperRaisedSpine',[[x,0,z] for x,z in [(25,.091),(72,.091),(95,-5.),(114,-5.),(136,-10.),(157,-10.),(179,-14.),(192,-14.)]],'historical elevated terrace design, not existing road')
route('Historical_LowerRaisedSpine',[[x,0,z] for x,z in [(115,-26.5),(196,-26.5),(228,-34.),(245,-34.),(282,-43.7),(296,-43.7),(335,-53.5),(352,-53.5),(421,-68.93)]],'historical elevated terrace design, not existing road')
# Immediate connected public sequence approved for investigation only:
# current Market -> old square plan -> intermediate left trade/freight shelf;
# source archival paths need actual grade/switchback feasibility, no automatic fit.
route('CurrentMarketToHistoricalSquare',[[tip[0],tip[1],None],[sq[0],sq[1],None],[454.,148.,None],[454.7959,134.9904,None]],'candidate short tie to historical square/hauliers, actual fit required')
route('SequentialLeftTerraceReserve',[[454.7959,134.9904,None],[440,148,None],[400,145,None],[375,135,None],[355,145,None],[330,140,None],[260,150,None],[230,145,None],[190,145,None],[165,145,None],[120,150,None],[90,160,None]],'directional reserve, not proposed final road; slopes require switchback or pedestrian/industrial lift')
# Optional separately approved source route plan from collaborating planner.
extra=os.environ.get('HOE_C1_CORRIDOR_EXTRA_ROUTE_PLAN')
if extra:
    ep=Path(extra);assert ep.is_absolute() and ep.drive.upper()=='D:' and sha(ep)==os.environ['HOE_C1_CORRIDOR_EXTRA_ROUTE_SHA256'].lower()
    plan=json.loads(ep.read_text());assert 1<=len(plan['routes'])<=4
    for p in plan['routes']:
        assert 2<=len(p['points'])<=500 and all(len(q)==2 and 20<=q[0]<=620 and -220<=q[1]<=220 for q in p['points'])
        route('Extra_'+p['name'],[[q[0],q[1],None] for q in p['points']],'offline contour proposal, actual terrain/width required')
assert sha(FILE)==oldsha and sorted(a.get_actor_label() for a in sub.get_all_level_actors())==labels
OUT.write_text(json.dumps({'scope':'READONLY_CURRENT_CORRIDOR; historic route deck is reference only; no new roads, lots or terrain edits; actual grade/rock/support feasibility pending','map':MAP,'map_sha256':oldsha,'actor_count':len(actors),'frame_cm_yaw':C,'lower_anchor_cm_yaw':A,'lower_anchor_c1_m':lower_to_c1(0,0),'actual_lower_market_terminal_c1_plan':tip,'historic_square_nearest':sq,'source_sha':{str(p):sha(p) for p in (SRC,GRID,HOLD,LOWER)},'rows':rows},indent=2),encoding='utf-8');print('HOE C1 UPPER LOWER CORRIDOR READONLY COMPLETE',len(rows),str(OUT))