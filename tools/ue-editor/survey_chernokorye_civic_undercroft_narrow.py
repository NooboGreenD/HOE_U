"""Read-only narrow follow-up to 5430-point undercroft preflight. Does not spawn, save, Play, alter geometry or profile.
Report-only, not a placement approval; future generated gate/roof clearances separately required.
"""
import os, math, json, hashlib
from pathlib import Path
import unreal as u
assert os.environ.get('HOE_CIVIC_NARROW_SURVEY')=='1'
MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
assert os.environ['HOE_CIVIC_NARROW_MAP']==MAP
OUT=Path(os.environ['HOE_CIVIC_NARROW_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
FILE=Path(r'E:/HOE_5/HOE_U/HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap')
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
oldsha=sha(FILE);assert oldsha==os.environ['HOE_CIVIC_NARROW_EXPECTED_SHA256'].lower()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();assert len(actors)==int(os.environ['HOE_CIVIC_NARROW_EXPECTED_ACTORS'])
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
rows=[]
# Full independent front arcade footing pads. Include the formerly unmeasured
# south/downhill outline; individual foundation step-course geometry follows.
for x in (44.2,50.,56.,62.,65.8):
    half=.75 if x<62 else 1.0 if x==62 else 1.2
    r=box('FrontArcadePad_'+str(x),x-half,x+half,15.75-half,15.75+half,.25)
    r['candidate_foot_bottom']=r['terrain_range'][0]-.20 if r['terrain_range'] else None
    r['terrain_relief']=r['terrain_range'][1]-r['terrain_range'][0] if r['terrain_range'] else None
    rows.append(r)
# Full-width 0.6m independent rib pads; do not extend into prior access lane.
for y in (1.,4.,8.,12.,14.5):
    for x in (53.3,56.7):
        rows.append(box('PublicRibPad_%s_%s'%(x,y),x-.30,x+.30,y-.30,y+.30,.10))
rows.append(box('PublicTieActual',52.,53.,0.,2.,.125))
rows.append(box('PublicApronBearingFront',43.2,66.8,15.35,16.15,.25))
# Survey the candidate stair at every riser side plus exact middle. Include
# entire top/landing and final tie. Never infer the future tower envelope.
risers=(45.82,46.13,46.44,46.75)
for i,y in enumerate(risers):
    r=box('ServiceRiser_%s'%i,43.4,45.2,y-.125,y+.125,.0625);rows.append(r)
rows.append(box('ServiceUpperLanding',43.4,45.2,42.2,45.82,.125))
rows.append(box('ServiceLowerLanding',43.4,45.2,46.75,48.,.125))
rows.append(box('ServiceWestExitTie',42.85,43.4,46.75,48,.0625))
for x in (43.2,66.8):
    for y in (17.5,39.5):rows.append(box('ShellBearingCorner_%s_%s'%(x,y),x-.30,x+.30,y-.30,y+.30,.10))
# Actual current world only. This is a reserve, not a fictional gate fixture.
rows.append(box('CurrentWallOrdinaryReserve',39.84,42.885,15.,43.,.5))
rows.append(box('CurrentTowerAdjacentReserve',39.84,45.2,42.,55.5,.5))
rows.append(box('CurrentGateTransitionReserve',39.84,43.2,14.,20.,.25))
# Evaluate proposed walking surfaces without installing them. Exact rise lines
# have upper and lower surfaces: record the lower datum (conservative for burial).
for r in rows:
    if r['name'].startswith('ServiceRiser') or r['name'] in ('ServiceUpperLanding','ServiceLowerLanding'):
        gaps=[.30-.135*sum(p['y']>=v-1e-8 for v in risers)-p['terrain']['z'] for p in r['points'] if p['terrain']]
        r['candidate_top_gap_m']=[min(gaps),max(gaps)] if gaps else None
        r['candidate_buried_point_count']=sum(g < -1e-6 for g in gaps)
    elif r['name'].startswith('PublicRibPad'):
        r['candidate_deck_above_terrain']=[min(-.30+.60*min(max((p['y']-2)/11.5,0),1)-p['terrain']['z'] for p in r['points'] if p['terrain']),max(-.30+.60*min(max((p['y']-2)/11.5,0),1)-p['terrain']['z'] for p in r['points'] if p['terrain'])] if r['terrain_range'] else None
# No actual future walls are created or claimed present.
missing=sum(r['missing_terrain'] for r in rows)
assert sha(FILE)==oldsha and sorted(a.get_actor_label() for a in sub.get_all_level_actors())==labels
OUT.write_text(json.dumps({'scope':'READONLY_CURRENT_NARROW_SURVEY; proposed stairs and pad datums only; unplaced future gate/tower exact generated fixture needed independently; no construction or placement approval','map':MAP,'map_sha256':oldsha,'actor_count':len(actors),'frame_cm_yaw':C,'count':sum(r['count'] for r in rows),'missing_terrain':missing,'rows':rows},indent=2),encoding='utf-8')
print('HOE CIVIC NARROW READONLY SURVEY COMPLETE',str(OUT),len(rows),'missing',missing)