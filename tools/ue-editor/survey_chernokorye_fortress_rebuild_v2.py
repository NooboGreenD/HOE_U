"""Read-only C1 fortress reconstruction survey. Never starts UE, loads a map,
loads streaming cells, spawns, modifies properties or saves. Run only on an
explicitly authorized loaded city map after root coordinates editor ownership.
Output is a new D-drive QA ledger, not city/map changes.
"""
import unreal as u, os, math, json, time
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_SURVEY_AUTHORIZED')=='1'
expected=os.environ.get('HOE_CHERNOKORYE_SURVEY_MAP')
assert expected and expected.startswith('/Game/HOE/Maps/'), 'Specify exact approved loaded city map'
OUT=Path(os.environ['HOE_CHERNOKORYE_SURVEY_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and w.get_path_name().split(".",1)[0]==expected and not level.is_in_play_in_editor(), (w,expected)
V=u.Vector
# Historical UE C1_StoneGate_01 frame, unchanged reference. Archive local +X to toll road.
C=(-2314473.044,-905127.998,11962.568,102.35445404052739);co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]))
# Proposed centerline envelope, not final spline. Keep exact horizontal gate frontage y[-75,75].
R=[(-119,-36),(-99,-63),(-36,-78),(-5,-83),(18,-86),(31,-83),(36,-75),(36,-52.1),(36,0),(36,52.1),(36,75),(31,83),(18,87),(0,82),(-53,76),(-97,61),(-119,33),(-119,-36)]

def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(p):
    dx=(p.x-C[0])/100;dy=(p.y-C[1])/100;return [dx*co+dy*si,dy*co-dx*si,(p.z-C[2])/100]
def vec(x):return [float(x.x),float(x.y),float(x.z)]
actors=sub.get_all_level_actors();land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land,'City Landscape not loaded: no mutation, request correct map/cells'
ignore=[a for a in actors if a not in land];assert len(ignore)>0

def trace(x,y,ignore):
    p=world(x,y,0);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    if not h:return None
    a=h.to_tuple()
    if not a[0]:return None
    hit=a[5];owner=a[9] if len(a)>9 else None;comp=a[10] if len(a)>10 else None
    if comp and hasattr(comp,'get_owner'):owner=comp.get_owner()
    return {'world_cm':vec(hit),'local_m':local(hit),'actor':owner.get_actor_label() if owner and hasattr(owner,'get_actor_label') else str(owner),'component':comp.get_name() if comp and hasattr(comp,'get_name') else str(comp)}

def point(x,y,tag):return {'tag':tag,'x_m':x,'y_m':y,'terrain':trace(x,y,ignore),'top':trace(x,y,[])}
# Read actual loaded anchor if present; never silently use a displaced gate axis.
a=[a for a in actors if a.get_actor_label()=='C1_StoneGate_01'];anchor=None
if len(a)==1:
    anchor={'world_cm':vec(a[0].get_actor_location()),'yaw':a[0].get_actor_rotation().yaw}
    assert (a[0].get_actor_location()-world(0,0)).length()<1.0 and abs((anchor['yaw']-C[3]+180.)%360.-180.)<.01,'Historical frame differs from loaded city; reframe explicitly'

# 5m max interval and cross section at center, ±wall/tower clearance, ±outer rock shelf.
route=[];length=0.
for j,(a,b) in enumerate(zip(R,R[1:])):
    dx,dy=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dy);n=max(1,math.ceil(l/5));nx,ny=-dy/l,dx/l
    for k in range(n+(j==len(R)-2)):
        t=k/n;x=a[0]+t*dx;y=a[1]+t*dy
        route.append({'station_m':length+t*l,'segment':j,'center':[x,y],'cross':[point(x+off*nx,y+off*ny,'offset_%g'%off) for off in (-12.,-6.5,0.,6.5,12.)]})
    length+=l
# Old city independent lower gallery, approach, production shafts and gateway anchors.
critical=[]
for tag,pts in {'upper_gate':[(36,-52.1),(36,-18.7),(36,0),(36,18.7),(36,52.1)],'upper_road':[(25,0),(49,0),(64,0),(104,0),(146,0),(185.6,0)],'lower_toll':[(186,0),(190.4,0),(194.36,0),(196,0),(207,0)],'gallery':[(151.5,0),(151.5,25),(151.5,65),(151.5,85),(151.5,100)],'foundry_shafts':[(126,54),(143,54),(160,54),(177,54)],'flanks':[(x,s*y) for x in (-150,-120,-80,-40,0,40,80,120,160,194,236,289,343,400) for s in (-1,1) for y in (65,80,100,130)]}.items():
    critical.extend(point(x,y,tag) for x,y in pts)
# Owner historical asymmetry: looking uphill from lower entry toward local -X,
# +Y is the left steep foundry/cavern flank; -Y the right gentler garden flank.
for sign,tag in ((1,'entry_left_steep_warehouse_furnaces'),(-1,'entry_right_garden_terraces')):
    for x in (45,85,105,126,151.5,177,194,215,236,289,343,387):
        for y in (54,65,75,85,95,105,115,130,145):critical.append(point(x,sign*y,tag))
# Actual historic road profiles include physical center Z; sample top/landscape at these
# axes and independent capsule passages. A hit is an issue to investigate, not an
# automatic clearance denial: old archived road datum may differ from today's surface.
hist=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Zasevye\suburbways.json');roads=json.loads(hist.read_text(encoding='utf-8'))
paths={'upper_road':[(x,0,z) for x,z in [(25,.091),(72,.091),(95,-5),(114,-5),(136,-10),(157,-10),(179,-14),(192,-14)]],
       'lower_gallery':[(186,0,-26.5),(151.5,0,-26.5),(151.5,65,-26.5),(151.5,81.97,-26.5)],
       'lower_toll':[(186,0,-26.5),(190.4,0,-26.5),(194.36,0,-26.5),(196,0,-26.5)]}
for role in ('ore','garden','orchard','bow','supply','eastern'):
    raw=roads[role];ix=list(range(0,len(raw),8));ix+=[] if ix[-1]==len(raw)-1 else [len(raw)-1];paths[role]=[(float(raw[i][0]),float(raw[i][1]),float(raw[i][5])) for i in ix]
path_checks={}
for name,pts in paths.items():
    info=[]
    for x,y,z in pts:
        row=point(x,y,'historic_path_'+name);row['archived_road_z_m']=z;critical.append(row)
    for p,q in zip(pts,pts[1:]):
        start=world(*p)+V(0,0,90.);end=world(*q)+V(0,0,90.);r=u.SystemLibrary.capsule_trace_single(w,start,end,35.,90.,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
        h=r[1] if isinstance(r,tuple) else r;t=h.to_tuple() if h else None
        owner=None
        if t and t[0] and t[10] and hasattr(t[10],'get_owner'):owner=t[10].get_owner()
        info.append({'start_local_m':p,'end_local_m':q,'blocked':bool(t and t[0]),'hit_actor':owner.get_actor_label() if owner and hasattr(owner,'get_actor_label') else None,'hit_local_m':local(t[5]) if t and t[0] else None})
    path_checks[name]=info
# Coarse actor envelopes only; exact geometry overlap must follow from actual per-point traces.
keys=('C1_','W04_Demesne_','W04_Blackroot_','W04_Ward_','W04_Burgess','W04_Adits','W04_Headgear','W04_PitCage','Forgebox_')
rows=[]
for a in actors:
    label=a.get_actor_label()
    if not label.startswith(keys):continue
    origin,extent=a.get_actor_bounds(False,True);rows.append({'label':label,'class':a.get_class().get_path_name(),'world_cm':vec(a.get_actor_location()),'local_m':local(a.get_actor_location()),'yaw':a.get_actor_rotation().yaw,'bounds_center_local_m':local(origin),'bounds_extent_cm':vec(extent),'mesh_names':[c.get_editor_property('static_mesh').get_path_name() for c in a.get_components_by_class(u.StaticMeshComponent) if c.get_editor_property('static_mesh')]})
missing=sum(p['terrain'] is None for r in route for p in r['cross'])
report={'map':expected,'historical_frame_cm_yaw':C,'actual_anchor':anchor,'loaded_actor_count':len(actors),'loaded_landscape_count':len(land),'proposed_polyline_m':R,'polyline_length_m':length,'route_cross_sections':route,'critical_points':critical,'historic_path_capsule_checks':path_checks,'entry_orientation':'looking toward -X: +Y left steep industrial, -Y right garden','missing_terrain_samples':missing,'actor_envelopes':rows,'scope':'read-only; top trace is not structural bearing test; lower passages need horizontal and headroom traces separately; no import or new actors'}
assert len(sub.get_all_level_actors())==len(actors),'Actor inventory changed during read-only survey'
OUT.write_text(json.dumps(report,indent=2),encoding='utf-8');print('HOE CHERNOKORYE READ ONLY SURVEY',expected,len(route),'sections',missing,'missing',len(rows),'envelopes',str(OUT))