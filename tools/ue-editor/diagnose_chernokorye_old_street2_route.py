"""Read-only exact current StreetSpline_Test2 control/mesh route diagnostic.
No spawn, no rebuild, no hidden flag or map save. Never remove this real road
without separately approved replacement circulation and backup.
"""
import unreal as u, os, math, json, hashlib, collections
from pathlib import Path
assert os.environ.get('HOE_C1_OLD_STREET2_SURVEY')=='1';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';assert os.environ['HOE_C1_OLD_STREET2_MAP']==MAP
FILE=Path(r'E:/HOE_5/HOE_U/HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap');H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();old=H(FILE);assert old==os.environ['HOE_C1_OLD_STREET2_EXPECTED_SHA256'].lower()
OUT=Path(os.environ['HOE_C1_OLD_STREET2_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
actors=sub.get_all_level_actors();labels=sorted(a.get_actor_label() for a in actors);assert len(labels)==int(os.environ['HOE_C1_OLD_STREET2_EXPECTED_ACTORS'])
q=[a for a in actors if a.get_actor_label()=='StreetSpline_Test2'];assert len(q)==1;a=q[0];assert a.get_name()=='BP_HOE_StreetSpline_C_1' and a.get_class().get_path_name()=='/Game/HOE/Editor/Tools/BP_HOE_StreetSpline.BP_HOE_StreetSpline_C';assert (a.get_actor_location()-u.Vector(-2313653,-902128,11970)).length()<.1
V=u.Vector;G=lambda a,p:a.get_editor_property(p);C=(-2314473.0435799686,-905127.9978263649,11962.567521171895,102.35445404052739);co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));
def local(v):
    x=(v.x-C[0])/100;y=(v.y-C[1])/100;return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
def vec(v):return [v.x,v.y,v.z]
def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def bounds(points):return [[min(p[k] for p in points) for k in range(3)],[max(p[k] for p in points) for k in range(3)]]
def trace(p,ig):
    r=u.SystemLibrary.line_trace_single(w,p+V(0,0,3500),p-V(0,0,5000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ig,u.DrawDebugTrace.NONE,True);h=r[1] if isinstance(r,tuple) else r;t=h.to_tuple() if h else None
    if not t or not t[0]:return None
    c=t[10];o=c.get_owner() if c else None;return {'z':local(t[5])[2],'actor':o.get_actor_label() if o else None,'component':c.get_name() if c else None}
ss=a.get_components_by_class(u.SplineComponent);assert ss;routes=[]
land=[o for o in actors if 'Landscape' in o.get_class().get_name()];ignore_land=[o for o in actors if o not in land]
for s in ss:
    n=s.get_number_of_spline_points();L=s.get_spline_length();points=[];samples=[]
    for i in range(n):
        p=s.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD);t=s.get_tangent_at_spline_point(i,u.SplineCoordinateSpace.WORLD);d=s.get_distance_along_spline_at_spline_point(i);points.append({'index':i,'station_cm':d,'world_cm':vec(p),'c1_m':local(p),'tangent_world_cm':vec(t),'type':str(s.get_spline_point_type(i))})
    N=max(1,math.ceil(L/200.))
    for i in range(N+1):
        d=L*i/N;p=s.get_location_at_distance_along_spline(d,u.SplineCoordinateSpace.WORLD);X,Y,Z=local(p);top=trace(p,[]);ground=trace(p,ignore_land);without=trace(p,[a]);samples.append({'station_cm':d,'c1_m':[X,Y,Z],'current_top':top,'terrain':ground,'without_old_road_top':without,'front_gate_ordinary_envelope':32.16<=X<=39.84 and -52.1<=Y<=52.1,'front_gate_tower_south_reserve':24<=X<=48 and -64.1<=Y<=-40.1,'front_gate_tower_north_reserve':24<=X<=48 and 40.1<=Y<=64.1})
    # Endpoint neighbourhoods: report actual nearest existing roads/components
    # as detected by cross-grid; never infer functional continuity from name.
    ends=[]
    for ep in (points[0],points[-1]):
        x,y,z=ep['c1_m'];grid=[]
        for dx in range(-10,11,2):
            for dy in range(-10,11,2):
                p=world(x+dx,y+dy,z);grid.append({'x':x+dx,'y':y+dy,'current':trace(p,[]),'without_old_road':trace(p,[a])})
        ends.append({'endpoint':ep,'neighbourhood':grid})
    routes.append({'component':s.get_name(),'closed':s.is_closed_loop(),'length_cm':L,'points':points,'samples':samples,'endpoint_neighbourhoods':ends})
meshes=[]
for c in a.get_components_by_class(u.SplineMeshComponent):
    m=G(c,'static_mesh');t=c.get_world_transform();p0=t.transform_location(c.get_start_position());p1=t.transform_location(c.get_end_position());center,ex,_=u.SystemLibrary.get_component_bounds(c)
    bb=bounds([local(V(x,y,z)) for x in (center.x-ex.x,center.x+ex.x) for y in (center.y-ex.y,center.y+ex.y) for z in (center.z-ex.z,center.z+ex.z)])
    meshes.append({'component':c.get_name(),'mesh':m.get_path_name() if m else None,'start_c1_m':local(p0),'end_c1_m':local(p1),'start_tangent_cm':vec(c.get_start_tangent()),'end_tangent_cm':vec(c.get_end_tangent()),'start_scale':[c.get_start_scale().x,c.get_start_scale().y],'end_scale':[c.get_end_scale().x,c.get_end_scale().y],'bounds_c1_m_conservative':bb,'collision_profile':str(c.get_collision_profile_name()),'materials':[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(len(G(m,'static_materials')))] if m else []})
assert H(FILE)==old and sorted(o.get_actor_label() for o in sub.get_all_level_actors())==labels
OUT.write_text(json.dumps({'scope':'READONLY ACTUAL COPIED ROAD; no placement/removal or route reconfiguration','map':MAP,'map_sha256':old,'actor_count':len(actors),'frame_cm_yaw':C,'actor':{'name':a.get_name(),'label':a.get_actor_label(),'class':a.get_class().get_path_name(),'world_cm':vec(a.get_actor_location()),'component_count':len(a.get_components_by_class(u.ActorComponent))},'spline_routes':routes,'generated_spline_meshes':meshes},indent=2),encoding='utf-8');print('HOE OLD STREET2 READONLY ROUTE COMPLETE',len(routes),len(meshes),str(OUT))
