"""Opt-in candidate-only VISIBLE TEMPORARY manor skyline using four existing
baked Keep meshes. NOT final residence, no interiors/functional collision.
No accepted source changes, no fake gate, no full square fortress. Reversible
by exact uniquely tagged actor group. Save only with explicit root permission.
"""
import unreal as u,os,json,math,hashlib,time,traceback,re
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');FILE=Path(r'E:/HOE_5/HOE_U/HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap');H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert os.environ.get('HOE_C1_MANOR_SKYLINE_AUTHORIZED')=='1';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';assert os.environ['HOE_C1_MANOR_SKYLINE_MAP']==MAP
mode=os.environ['HOE_C1_MANOR_SKYLINE_MODE'];assert mode in ('PREVIEW','SAVE','READBACK');old=H(FILE);assert old==os.environ['HOE_C1_MANOR_SKYLINE_EXPECTED_SHA256'].lower()
if mode=='SAVE':assert os.environ.get('HOE_C1_MANOR_SKYLINE_SAVE_AUTHORIZED')=='1'
OUT=Path(os.environ['HOE_C1_MANOR_SKYLINE_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
S=Path(D/'upper_manor_after_sandbox_removal.json');J=json.loads(S.read_text());C=J['frame_cm_yaw'];assert J['manor_scale']==[1,1,1];O=J['manor_baked_origin_world_cm'];YAW=J['manor_yaw_deg'];assert abs(YAW-12.3544540405274)<1e-8
V=u.Vector;G=lambda a,p:a.get_editor_property(p);co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));BASE='/Game/HOE/World/West/Chernokorye/Keep/SM_';parts=('KeepDonjonStone','KeepDonjonTrim','KeepPalaceStone','KeepPalaceTrim');names={'C1_TemporaryManorSkyline_'+k for k in parts};tag='C1_ManorSkyline_TEMP_VISUAL_ONLY_20261230'

def local(v):
    x=(v.x-C[0])/100;y=(v.y-C[1])/100;return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def bounds(points):return [[min(p[k] for p in points) for k in range(3)],[max(p[k] for p in points) for k in range(3)]]
def norm(v):return re.sub(r'0x[0-9A-Fa-f]+','0xADDR',str(v))
def snap(a):
    rows=[]
    for c in a.get_components_by_class(u.SceneComponent):
        r=[c.get_name(),c.get_class().get_path_name(),norm(c.get_world_transform())]
        if isinstance(c,u.StaticMeshComponent):
            m=G(c,'static_mesh');r += [m.get_path_name() if m else None,[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())],str(c.get_collision_enabled()),str(c.get_collision_profile_name())]
            if isinstance(c,u.InstancedStaticMeshComponent):r += [c.get_instance_count(),[norm(c.get_instance_transform(i,False)) for i in range(c.get_instance_count())]]
            if isinstance(c,u.SplineMeshComponent):r += [norm(c.get_start_position()),norm(c.get_end_position()),norm(c.get_start_tangent()),norm(c.get_end_tangent())]
        if isinstance(c,u.LightComponent):
            d={}
            for k in ('intensity','light_color','temperature','use_temperature','cast_shadows','attenuation_radius','source_radius','source_length'):
                try:d[k]=norm(G(c,k))
                except Exception:pass
            r.append(d)
        rows.append(r)
    return [a.get_actor_label(),a.get_class().get_path_name(),norm(a.get_actor_transform()),sorted(rows,key=lambda x:x[0]),norm(G(a,'tags'))]
def snapshot():return {a.get_name():snap(a) for a in sub.get_all_level_actors() if a.get_actor_label() not in names}
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,ensure_ascii=True).encode()).hexdigest()
actors=sub.get_all_level_actors();assert len(actors)==int(os.environ['HOE_C1_MANOR_SKYLINE_EXPECTED_ACTORS']);labels=[a.get_actor_label() for a in actors];assert labels.count('C1_Rebuild_WallSegment_01_18m')==1 and labels.count('StreetSpline_Test2')==1
assert not any('ManorCentralPavilion' in a.get_actor_label() for a in actors),'Real pavilion already present; temporary alternative refused'
baseline=snapshot();land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land;ig=[a for a in actors if a not in land];ig_old=[a for a in actors if a.get_actor_label() in names]
def hit(x,y,ignore):
    p=world(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True);h=r[1] if isinstance(r,tuple) else r;t=h.to_tuple() if h else None;assert t and t[0];return local(t[5])[2],t[10].get_owner().get_actor_label()
meshes={};pre=[];allbounds={}
# Exact rigid transform of baked imported source. No scale/axis approximation.
for name in parts:
    r=next(r for r in J['prepared_assets'] if r['asset']==name);m=u.load_asset(BASE+name);assert isinstance(m,u.StaticMesh);bb=m.get_bounding_box();actual=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];assert max(abs(x-y) for a,b in zip(actual,r['actual_bounds_cm']) for x,y in zip(a,b))<.01 and m.get_num_triangles(0)==r['actual_triangles'];meshes[name]=m
    b=bounds([[y/100-88.5,172-x/100,z/100-6] for x in (bb.min.x,bb.max.x) for y in (bb.min.y,bb.max.y) for z in (bb.min.z,bb.max.z)]);allbounds[name]=b
    x,y=b[0][:2];X,Y=b[1][:2];nx=math.ceil((X-x)/2);ny=math.ceil((Y-y)/2);errors=[]
    for i in range(nx+1):
        for j in range(ny+1):
            xx=x+(X-x)*i/nx;yy=y+(Y-y)*j/ny;z,who=hit(xx,yy,ig);q,top=hit(xx,yy,ig_old if mode=='READBACK' else []);assert who.startswith('Landscape') and top.startswith('Landscape') and abs(q-z)<.02 and abs(z)<.10,(name,xx,yy,z,q,who,top);errors.append(abs(z))
    pre.append({'name':name,'actual_terrain_extent_probes':len(errors),'max_ground_abs_m':max(errors),'c1_bounds':b})
created={};proof=None
if mode=='READBACK':
    R=Path(os.environ['HOE_C1_MANOR_SKYLINE_SAVED_REPORT']);proof=json.loads(R.read_text());assert proof['status']=='SAVED_TEMP_VISUAL_ONLY' and proof['saved_map_sha256']==old and proof['baseline_sha256']==digest(baseline)
    for name in parts:
        q=[a for a in actors if a.get_actor_label()=='C1_TemporaryManorSkyline_'+name];assert len(q)==1;created[name]=q[0]
else:
    assert not names.intersection(labels)
    for name,m in meshes.items():
        a=sub.spawn_actor_from_class(u.StaticMeshActor,V(*O));assert a;created[name]=a;a.set_actor_location(V(*O),False,True);a.set_actor_rotation(u.Rotator(yaw=YAW),True);a.set_actor_scale3d(V(1,1,1));a.set_actor_label('C1_TemporaryManorSkyline_'+name);a.set_folder_path('C1_Rebuild/TEMP_VISUAL_MANOR_SKYLINE');a.set_editor_property('tags',[tag,'NoGameplayCollision','ReplaceWithPlayableManor']);c=a.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(m);c.set_collision_profile_name('NoCollision');c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)

def verify():
    rows=[]
    for name,a in created.items():
        assert (a.get_actor_location()-V(*O)).length()<.02 and abs(a.get_actor_rotation().yaw-YAW)<1e-4 and (a.get_actor_scale3d()-V(1,1,1)).length()<1e-6 and tag in [str(t) for t in G(a,'tags')]
        c=a.get_components_by_class(u.StaticMeshComponent)[0];assert G(c,'static_mesh')==meshes[name] and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        bb=meshes[name].get_bounding_box();t=c.get_world_transform();b=bounds([local(t.transform_location(V(x,y,z))) for x in (bb.min.x,bb.max.x) for y in (bb.min.y,bb.max.y) for z in (bb.min.z,bb.max.z)]);e=max(abs(x-y) for p,q in zip(b,allbounds[name]) for x,y in zip(p,q));assert e<.002,(name,b,allbounds[name],e);rows.append({'label':a.get_actor_label(),'asset':meshes[name].get_path_name(),'c1_bounds':b,'max_bounds_error_m':e,'collision':'NoCollision; TEMP VISUAL ONLY'})
    assert snapshot()==baseline;return rows

def clean():
    for a in created.values():assert sub.destroy_actor(a)
    assert snapshot()==baseline and H(FILE)==old
try:
    rows=verify();status='PREVIEW_TEMP_VISUAL_ONLY';saved=None
    if mode=='READBACK':assert rows==proof['parts'];status='READBACK_PASS';saved=old
    elif mode=='SAVE':assert H(FILE)==old;assert level.save_current_level();saved=H(FILE);status='SAVED_TEMP_VISUAL_ONLY'
    else:clean()
    OUT.write_text(json.dumps({'status':status,'mode':mode,'old_map_sha256':old,'saved_map_sha256':saved,'baseline_actor_count':len(baseline),'baseline_sha256':digest(baseline),'preflight':pre,'parts':rows,'scope':'REVERSIBLE VISUAL TEMPORARY MASSING, no functional collision/interior; replace by true open manor parts'},indent=2),encoding='utf-8');print('HOE C1 MANOR SKYLINE',status,len(rows))
except Exception:
    if mode!='READBACK' and H(FILE)==old:clean()
    raise
