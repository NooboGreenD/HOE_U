"""Read-only terrain and prepared Crown visual mesh bounds survey on the exact
isolated rebuild candidate. Never loads a map, spawns, edits, changes visibility,
regenerates or saves. The synthetic Crown source has baked project coordinates;
this script tests the proposed rigid placement, not direct import.
"""
import unreal as u, os, math, json, gzip
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_UPPER_SURVEY_AUTHORIZED')=='1';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';assert os.environ.get('HOE_CHERNOKORYE_UPPER_SURVEY_MAP')==MAP
OUT=Path(os.environ['HOE_CHERNOKORYE_UPPER_SURVEY_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
C=(-2314473.0435799686,-905127.9978263649,11962.567521171895,102.35445404052739);co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));V=u.Vector

def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(p):
    a=(p.x-C[0])/100;b=(p.y-C[1])/100;return [a*co+b*si,b*co-a*si,(p.z-C[2])/100]
def vec(v):return [float(v.x),float(v.y),float(v.z)]
actors=sub.get_all_level_actors();land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land;ignore=[a for a in actors if a not in land]

def hit(x,y,ignore):
    p=world(x,y);q=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True);h=q[1] if isinstance(q,tuple) else q;t=h.to_tuple() if h else None
    if not t or not t[0]:return None
    c=t[10];a=c.get_owner() if c and hasattr(c,'get_owner') else None
    return {'z_local_m':local(t[5])[2],'actor':a.get_actor_label() if a and hasattr(a,'get_actor_label') else None,'component':c.get_name() if c else None}

# Proposed manual terrain-aligned parcels. Rectangles are survey envelopes, not
# finalized asset placements; U3 left is a structural gallery, not terrain fill.
regions={
 'ManorDonjon':(-100.05,-63.38,-29.09,29.09,0.),
 'ManorPalace':(-82.71,-47.88,-55.27,55.27,0.),
 'ManorCloister':(-55.85,-48.13,-27.11,27.11,0.),
 'ProcessionalForecourt':(-47.,24.,-12.,12.,0.),
 'ServiceYard':(-42.,10.,25.,56.,0.),'Guardhouse':(8.,25.,22.,35.,0.),
 'TrainingCourt':(-39.,-10.,-30.,-14.,0.),'TrainingFrontRight':(-8.,18.,-31.,-15.,0.),'Chapel':(-3.,17.,-55.,-34.,0.),'RightGarden':(-42.,-18.,-61.,-34.,0.),
 'U1Right':(45.,62.,-48.,-12.,-2.5),'U1Left':(45.,60.,12.,43.,-2.5),
 'U2RightHigh':(74.,82.,-52.,-14.,-17.),'U2RightLow':(83.,94.,-52.,-14.,-23.),
 'U2LeftHigh':(74.,82.,14.,41.,-20.),'U2LeftLow':(84.,94.,14.,41.,-28.),
 'U3RightHigh':(98.,118.,-52.,-14.,-29.),'U3RightLow':(120.,137.,-52.,-14.,-35.),
 'U3LeftIndustrialGallery':(118.,190.,14.,45.,-26.5)}

def steps(a,b):
    n=max(1,math.ceil((b-a)/5.));return [a+(b-a)*i/n for i in range(n+1)]
rows=[]
for name,(x,X,y,Y,z) in regions.items():
    ps=[]
    for i in steps(x,X):
        for j in steps(y,Y):ps.append({'x_m':i,'y_m':j,'terrain':hit(i,j,ignore),'top':hit(i,j,[])})
    v=[p['terrain']['z_local_m'] for p in ps if p['terrain']];row={'name':name,'bounds_local_m':[x,X,y,Y],'floor_proposal_z_m':z,'probe_count':len(ps),'missing':len(ps)-len(v),'terrain_range_m':[min(v),max(v)] if v else None,'max_fill_m':max(0.,z-min(v)) if v else None,'max_cut_m':max(0.,max(v)-z) if v else None,'probes':ps};rows.append(row);print('HOE C1 UPPER REGION',name,row['probe_count'],row['missing'],row['terrain_range_m'],row['max_fill_m'],row['max_cut_m'])
# Actual prepared source geometry versus imported static mesh bounds. No new imports.
base='/Game/HOE/World/West/Chernokorye';root=Path(r'E:\HOE_5\HOE_U\tools\art\w04\rebuild');meshes=[]
for zone in ('Keep','Base','Rim'):
    spec=json.loads((root/zone/'manifest.json').read_text(encoding='utf-8-sig'))
    for name,e in spec['meshes'].items():
        m=u.load_asset(base+'/'+zone+'/SM_'+name);raw=json.load(gzip.open(root/zone/e['file'],'rt',encoding='utf-8-sig'));pts=[v for q in raw.values() for v in q[0]];lo=[min(v[i] for v in pts) for i in range(3)];hi=[max(v[i] for v in pts) for i in range(3)]
        row={'zone':zone,'asset':name,'source_bounds_cm':[lo,hi],'source_triangles':sum(len(q[3]) for q in raw.values()),'source_collision_contract':e['collision'],'actual_import_exists':bool(m)}
        if m:
            b=m.get_bounding_box();actual=[vec(b.min),vec(b.max)];row['actual_bounds_cm']=actual;row['max_bounds_delta_cm']=max(abs(x-y)for a,b in zip(actual,[lo,hi]) for x,y in zip(a,b));row['actual_triangles']=m.get_num_triangles(0);row['actual_material_slots']=len(m.get_editor_property('static_materials'))
        meshes.append(row);print('HOE C1 UPPER ASSET',zone,name,row.get('actual_triangles'),row.get('max_bounds_delta_cm'))
# Actor inventory allows a later exact overlap audit; no broad deletion/visibility change.
wall_rows=[]
for a in actors:
    n=a.get_actor_label();tags=[str(t) for t in a.get_editor_property('tags')]
    if n.startswith(('C1_Rebuild','W04_Demesne','W04_Blackroot','Crown_')) or 'C1_Rebuild_Verified_WallSegment01_20261229' in tags:
        o,e=a.get_actor_bounds(False,True);wall_rows.append({'label':n,'class':a.get_class().get_path_name(),'local_m':local(a.get_actor_location()),'bounds_center_local_m':local(o),'bounds_extent_cm':vec(e),'tags':tags})
assert len(sub.get_all_level_actors())==len(actors),'Actor inventory changed during read-only survey'
OUT.write_text(json.dumps({'map':MAP,'frame_cm_yaw':C,'manor_baked_origin_world_cm':vec(world(-88.5,172.,-6.)),'manor_yaw_deg':C[3]-90.,'manor_scale':[1,1,1],'regions':rows,'prepared_assets':meshes,'existing_candidate_actors':wall_rows,'scope':'readonly; no load/save/spawn; surveys are top and Landscape, not support structure approval'},indent=2),encoding='utf-8');print('HOE C1 UPPER MANOR SURVEY PASS READ ONLY',len(rows),len(meshes),str(OUT))