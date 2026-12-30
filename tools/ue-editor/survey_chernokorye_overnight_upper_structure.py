"""Read-only overnight upper silhouette and fortress-route survey. Does not spawn, save, Play, alter geometry or profile.
Report-only, not a placement approval; future generated gate/roof clearances separately required.
"""
import os, math, json, hashlib
from pathlib import Path
import unreal as u
assert os.environ.get('HOE_UPPER_STRUCTURE_SURVEY')=='1'
MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
assert os.environ['HOE_UPPER_STRUCTURE_MAP']==MAP
OUT=Path(os.environ['HOE_UPPER_STRUCTURE_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
FILE=Path(r'E:/HOE_5/HOE_U/HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap')
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
oldsha=sha(FILE);assert oldsha==os.environ['HOE_UPPER_STRUCTURE_EXPECTED_SHA256'].lower()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();assert len(actors)==int(os.environ['HOE_UPPER_STRUCTURE_EXPECTED_ACTORS'])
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
# Separate actual proposed runs, no arbitrary closed-loop generator. Existing
# segment01 endpoint reaches (-36,-78); proposed connector remains unbuilt.
routes={
 'FrontGateStraight':[(36.,-52.1),(36.,52.1)],
 'BackWest': [(-119.,33.),(-119.,-36.)],
 'NorthwestFlank':[(-53.,76.),(-97.,61.)],
 'SouthJoinReserve':[(-36.,-78.),(-5.,-83.)],
 'SouthCornerNeedsFoundation':[(-5.,-83.),(18.,-86.),(31.,-83.),(36.,-75.),(36.,-52.1)],
 'NorthCornerNeedsFoundation':[(36.,52.1),(36.,75.),(31.,83.),(18.,87.),(0.,82.),(-53.,76.)],
 'RearSouthJoinReserve':[(-119.,-36.),(-99.,-63.)],
 'RearNorthJoinReserve':[(-97.,61.),(-119.,33.)],
}
for name,pts in routes.items():
    p=[];station=0.
    for (x,y),(X,Y) in zip(pts,pts[1:]):
        length=math.dist((x,y),(X,Y));nx=-(Y-y)/length;ny=(X-x)/length
        for t in steps(0.,length,2.):
            c=(x+(X-x)*t/length,y+(Y-y)*t/length)
            for off in (-12.,-6.5,-3.84,0.,3.84,6.5,12.):
                p.append({'station_m':station+t,'offset_m':off,**pt(c[0]+nx*off,c[1]+ny*off)})
        station+=length
    def summary(q):
        terrain=[r['terrain']['z'] for r in q if r['terrain']];tops={}
        for r in q:
            k=r['top']['label'] if r['top'] else 'NO HIT';tops[k]=tops.get(k,0)+1
        return {'count':len(q),'missing_terrain':len(q)-len(terrain),'terrain_range':[min(terrain),max(terrain)] if terrain else None,'top_counts':tops}
    rows.append({'name':name,'route_kind':'proposed survey only, not wall generated','control_points':pts,'polyline_length_m':station,'center':summary([r for r in p if r['offset_m']==0]),'core_footprint':summary([r for r in p if abs(r['offset_m'])<=3.84]),'full_tower_reserve':summary(p),'points':p})
# Dense actual local terrain around manor core and the public/private parcels.
for name,x0,x1,y0,y1,st in [('ManorPavilionFrozenEnvelope',-77.7,-56.,-12.8,12.8,1.),('GreatHallRearReserve',-101.,-79.,-27.,27.,2.),('ManorLeftWingReserve',-83.,-49.,18.,54.,2.),('ManorRightWingReserve',-80.,-49.,-54.,-18.,2.),('PrivateForecourt',-47.,24.,-12.,12.,2.),('Guardhouse',8.,25.,22.,35.,1.),('ServiceYard',-42.,10.,25.,56.,2.),('FrontRightExerciseCourt',-8.,18.,-31.,-15.,1.),('PrivateGarden',-42.,-18.,-61.,-34.,2.),('PublicCivicSpine',36.,60.,-5.,17.,1.),('FrontGateTowerSouth',24.,48.,-64.1,-40.1,1.),('FrontGateTowerNorth',24.,48.,40.1,64.1,1.),('GateAndCivicConflictReserve',31.5,46.,0.,55.5,1.)]:
    rows.append(box(name,x0,x1,y0,y1,st))
assert sha(FILE)==oldsha and sorted(a.get_actor_label() for a in sub.get_all_level_actors())==labels
OUT.write_text(json.dumps({'scope':'READONLY_CURRENT_UPPER_STRUCTURE; no proposed gate/tower generated; existing segment unchanged; actual complete city not claimed','map':MAP,'map_sha256':oldsha,'actor_count':len(actors),'frame_cm_yaw':C,'rows':rows},indent=2),encoding='utf-8');print('HOE UPPER STRUCTURE SURVEY COMPLETE',str(OUT),len(rows))