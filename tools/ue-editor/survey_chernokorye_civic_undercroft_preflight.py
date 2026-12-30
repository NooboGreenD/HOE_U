"""Read-only actual undercroft preflight. Does not spawn, save, Play, alter geometry or profile.
Report-only, not a placement approval; future generated gate/roof clearances separately required.
"""
import os, math, json, hashlib
from pathlib import Path
import unreal as u
assert os.environ.get('HOE_CIVIC_UNDERCROFT_SURVEY')=='1'
MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
assert os.environ['HOE_CIVIC_UNDERCROFT_MAP']==MAP
OUT=Path(os.environ['HOE_CIVIC_UNDERCROFT_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
FILE=Path(r'E:/HOE_5/HOE_U/HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap')
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
oldsha=sha(FILE);assert oldsha==os.environ['HOE_CIVIC_UNDERCROFT_EXPECTED_SHA256'].lower()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();assert len(actors)==int(os.environ['HOE_CIVIC_UNDERCROFT_EXPECTED_ACTORS'])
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
# Full 2m low pier/2.4m downhill buttress at 0.25m sampling. Uphill pads 1.5m retained.
for x in (44.2,50.,56.,62.,65.8):
    for y in (18.5,23.5,28.5,33.5,37.8):
        half=.75 if x<62 else 1.0 if x==62 else 1.2
        r=box('HallPad_%s_%s'%(x,y),x-half,x+half,y-half,y+half,.25)
        r['candidate_foot_bottom']=r['terrain_range'][0]-.20 if r['terrain_range'] else None
        r['terrain_relief']=r['terrain_range'][1]-r['terrain_range'][0] if r['terrain_range'] else None
        rows.append(r)
# Actual bearing ring, source inner facade and original threshold support.
for name,x0,x1,y0,y1 in [('BearingUphill',43.2,43.8,17.5,39.5),('BearingDownhill',66.2,66.8,17.5,39.5),('BearingFront',43.2,66.8,17.5,18.1),('BearingRear',43.2,66.8,38.9,39.5),('BearingInnerArcade',43.2,66.8,20.5,21.1)]:
    rows.append(box(name,x0,x1,y0,y1,.5))
rows.append(box('PublicApron',43.2,66.8,15,17.5,.5))
for x in (47.4,51.2,55,58.8,62.6):rows.append(box('PublicTread_'+str(x),x-1.6,x+1.6,17.03,17.5,.25))
rows.append(box('PublicRoute',53,57,0,15,.5));rows.append(box('PublicTie',52,58,-2,2,.25))
rows.append(box('ServiceTread',62.42,63.88,39.5,39.96,.25));rows.append(box('ServiceBridge',43.4,64.8,39.5,42.2,.5))
for x in (45,50,55,60,63.15):rows.append(box('ServicePier_'+str(x),x-.9,x+.9,40.4,42.2,.25))
rows.append(box('ServiceReturn',43.4,45.2,42.2,48,.25));rows.append(box('ServiceTie',43.4,45.2,46,49,.25))
rows.append(box('FutureWallReserve',39.84,42.885,0,55.5,.75));rows.append(box('FutureTowerCorner',39.84,45.2,46,55.5,.5))
# Report mismatch rather than fit to an unknown future wall. No autoplacement.
missing=sum(r['missing_terrain'] for r in rows)
assert sha(FILE)==oldsha and sorted(a.get_actor_label() for a in sub.get_all_level_actors())==labels
OUT.write_text(json.dumps({'scope':'READONLY_CURRENT_SURVEY_ONLY; unplaced future wall exclusion unresolved; no support construction','map':MAP,'map_sha256':oldsha,'actor_count':len(actors),'frame_cm_yaw':C,'count':sum(r['count'] for r in rows),'missing_terrain':missing,'rows':rows},indent=2),encoding='utf-8')
print('HOE CIVIC UNDERCROFT READONLY PREFLIGHT COMPLETE',str(OUT),len(rows),'missing',missing)
