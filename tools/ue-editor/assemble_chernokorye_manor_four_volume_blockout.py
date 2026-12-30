"""Four independent wealthy-estate architectural blockout volumes, candidate only.
Root-exclusive editor slot and exact current map/actor guard. Actual measured
terrain, visible ashlar/slate, real facade openings/roofs/porches. TEMP visual
only, no gameplay collision or interiors. PREVIEW never saves. SAVE separate.
"""
import unreal as u,os,json,math,hashlib,sys,re,traceback
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');ROOT=Path(r'E:/HOE_5/HOE_U');FILE=ROOT/'HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap';H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert os.environ.get('HOE_C1_MANOR_BLOCKOUT_AUTHORIZED')=='1';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';assert os.environ['HOE_C1_MANOR_BLOCKOUT_MAP']==MAP
mode=os.environ['HOE_C1_MANOR_BLOCKOUT_MODE'];assert mode in ('PREFLIGHT','PREVIEW','SAVE','READBACK');old=H(FILE);assert old==os.environ['HOE_C1_MANOR_BLOCKOUT_EXPECTED_SHA256'].lower()
if mode=='SAVE':assert os.environ.get('HOE_C1_MANOR_BLOCKOUT_SAVE_AUTHORIZED')=='1'
OUT=Path(os.environ['HOE_C1_MANOR_BLOCKOUT_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
S=D/'Upper-survey-20261230_034003.json';assert H(S)=='450f62502ed53387c56ce579a3ae486a6fc5191d7ebe3c37a8b61a835e6ee5ed';C=json.loads(S.read_text())['frame_cm_yaw'];V=u.Vector;G=lambda a,p:a.get_editor_property(p);co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));YAW=C[3];Z=.30
# No blind scaling: independent footprints and ridge datums in actual C1 m.
# Long rear great hall, lower forward pavilion, asymmetric court side wings.
# MAX outer extension includes porch and 0.35m roof eaves. No old solid Keep.
PLAN=[
 {'id':'GreatHall','bounds':[-100.,-80.,-26.,26.],'eave':30.,'ridge':40.,'stories':5,'porch':.85,'bays':13,'style':'long high rear hall'},
 {'id':'CentralPavilion','bounds':[-77.3,-56.4,-12.3,12.3],'eave':14.5,'ridge':22.36,'stories':3,'porch':2.,'bays':7,'style':'low ceremonial foreground pavilion'},
 {'id':'LeftWing','bounds':[-77.8,-49.,18.,48.],'eave':22.5,'ridge':31.2,'stories':4,'porch':.85,'bays':9,'style':'longer taller service wing'},
 {'id':'RightWing','bounds':[-77.,-50.,-44.,-18.],'eave':19.,'ridge':27.1,'stories':4,'porch':.85,'bays':7,'style':'lower garden wing'},
]
BASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/ManorBlockoutV1';tag='C1_ManorBlockout_TEMP_VISUAL_ONLY_20261230';names={'C1_TemporaryManorBlockout_'+q['id'] for q in PLAN};e=u.EditorAssetLibrary

def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(v):
    x=(v.x-C[0])/100;y=(v.y-C[1])/100;return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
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
actors=sub.get_all_level_actors();labels=[a.get_actor_label() for a in actors];assert len(labels)==int(os.environ['HOE_C1_MANOR_BLOCKOUT_EXPECTED_ACTORS']);assert labels.count('StreetSpline_Test2')==1 and labels.count('C1_Rebuild_WallSegment_01_18m')==1
assert not any('TemporaryManorSkyline' in x or 'ManorCentralPavilion' in x for x in labels),'Other manor alternative already placed'
baseline=snapshot();land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land;ig=[a for a in actors if a not in land];ig_current=[a for a in actors if a.get_actor_label() in names]
def hit(x,y,ignore):
    p=world(x,y);r=u.SystemLibrary.line_trace_single(w,p+V(0,0,35000),p-V(0,0,45000),u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True);h=r[1] if isinstance(r,tuple) else r;t=h.to_tuple() if h else None;assert t and t[0];return local(t[5])[2],t[10].get_owner().get_actor_label()
pre=[]
for q in PLAN:
    x,X,y,Y=q['bounds'];q['center']=[(x+X)/2,(y+Y)/2,Z];q['envelope']=[x-.45,X+q['porch']+.4,y-.45,Y+.45];a,b,c,d=q['envelope'];nx=math.ceil((b-a)/1.5);ny=math.ceil((d-c)/1.5);err=[]
    for i in range(nx+1):
        for j in range(ny+1):
            xx=a+(b-a)*i/nx;yy=c+(d-c)*j/ny;z,who=hit(xx,yy,ig);qz,top=hit(xx,yy,ig_current);assert who.startswith('Landscape') and top.startswith('Landscape') and abs(qz-z)<.02 and abs(z)<.10,(q['id'],xx,yy,z,qz,who,top);err.append(abs(z))
    pre.append({'id':q['id'],'terrain_probes':len(err),'max_ground_abs_m':max(err),'envelope':q['envelope']})
for i,a in enumerate(PLAN):
    for b in PLAN[i+1:]:
        p,q=a['envelope'],b['envelope'];assert not(p[0]<q[1] and p[1]>q[0] and p[2]<q[3] and p[3]>q[2]),('overlap',a['id'],b['id'])
if mode=='PREFLIGHT':
    assert H(FILE)==old and snapshot()==baseline;OUT.write_text(json.dumps({'status':'PREFLIGHT_PASS','map_sha256':old,'baseline_actor_count':len(baseline),'baseline_sha256':digest(baseline),'plan':PLAN,'preflight':pre,'scope':'temporary visual only; no placement'},indent=2));print('HOE MANOR BLOCKOUT PREFLIGHT PASS',sum(r['terrain_probes'] for r in pre));raise SystemExit(0)

sys.path.insert(0,str(ROOT/'tools/ue-editor'));import dress_borpassazh_level as base
base.MESH_DIR=BASE
MBASE='/Game/HOE/World/West/Chernokorye/RebuildPilot/';mat={k:u.load_asset(p) for k,p in {'Stone':MBASE+'UpperCivicHall/Materials/M_W04_CivicAshlar','Trim':MBASE+'StreetLookdev/Materials/M_W04_Pilot_FoundationStone','Roof':MBASE+'DenseRowKit/Materials/M_DensePilot_W04_Slate','Glass':MBASE+'DenseRowKit/Materials/M_DensePilot_W04_Glass','Wood':MBASE+'DenseRowKit/Materials/M_DensePilot_W04_OakDark','Iron':MBASE+'DenseRowKit/Materials/M_DensePilot_W04_Iron'}.items()};assert all(isinstance(m,u.MaterialInterface) for m in mat.values())

def geometry(q):
    x,X,y,Y=q['bounds'];W=X-x;B=Y-y;a=W/2;b=B/2;H=q['eave'];ridge=q['ridge'];N=q['stories'];n=q['bays'];bay=(2*b-.7)/n;rise=(H-.8)/N;M=base.Mesh(29)
    def box(k,c,s):M.box(k,tuple(100*v for v in c),tuple(100*v for v in s))
    def face(k,p,out):M.face(k,[tuple(100*v for v in r) for r in p],tuple(100*v for v in out),shade=.85)
    # Genuine base contact extends below current flat terrain (world Z+.30).
    box('Trim',(0,0,-.17),(W,B,.40));box('Stone',(0,0,.03),(W-.1,B-.1,.22))
    # Front and rear real apertures: separate stone piers and lintels instead
    # of opaque full boxes behind texture. No finished interior; glass infill.
    for front in (-1,1):
        xx=front*(a-.30);left=-b+.35
        box('Stone',(xx,-b+.175,H/2),(.60,.35,H));box('Stone',(xx,b-.175,H/2),(.60,.35,H))
        for i in range(n):
            y0=left+i*bay;y1=y0+bay;yc=(y0+y1)/2;opening=min(2.0,bay-.65)
            if i==n//2:door=min(2.7,bay-.40)
            else:door=0
            for j in range(N):
                z0=.40+j*rise;z1=.40+(j+1)*rise;floor=0 if j==0 else .7
                isdoor=j==0 and i==n//2 and front==1;clear=door if isdoor else opening
                bot=z0 if isdoor else z0+.65;top=min(z1-.55,bot+(2.9 if isdoor else 2.7));l=yc-clear/2;r=yc+clear/2
                for lo,hi in ((y0,l),(r,y1)):
                    if hi-lo>.001:box('Stone',(xx,(lo+hi)/2,(z0+z1)/2),(.60,hi-lo,z1-z0))
                if bot>z0:box('Stone',(xx,yc,(z0+bot)/2),(.60,clear,bot-z0))
                box('Stone',(xx,yc,(top+z1)/2),(.60,clear,z1-top))
                # Inset glass only; central front door remains clearly open.
                if not isdoor:box('Glass',(xx-front*.18,yc,(bot+top)/2),(.04,clear-.10,top-bot-.10))
                trimx=front*(a+.06)
                for yy in (l-.085,r+.085):box('Trim',(trimx,yy,(bot+top)/2),(.18,.17,top-bot+.10))
                box('Trim',(trimx,yc,top+.10),(.22,clear+.34,.20))
                if not isdoor:box('Trim',(trimx,yc,bot-.06),(.28,clear+.35,.14))
        # continuous low belt cornices and high eaves
        for j in range(N+1):
            z=.4+j*rise;box('Trim',(front*(a+.04),0,z),(.20,B+.10,.18))
    # Visible side walls with pilasters/small glazed opening rhythm, no square
    # fortress towers. Side wall bodies are placeholder visual walls only.
    for side in (-1,1):
        yy=side*(b-.30);box('Stone',(0,yy,H/2),(W-1.2,.60,H))
        for i in range(1,5):
            xc=-a+i*W/5
            for j in range(N):
                z=(j+.55)*rise;box('Glass',(xc,side*(b+.025),z),(.85,.05,1.5));box('Trim',(xc,side*(b+.08),z+.85),(1.2,.16,.15))
        for j in range(N+1):box('Trim',(0,side*(b+.04),.4+j*rise),(W,.20,.18))
    # Hipped slate roof, true slope faces and ridge; no square keep or battlement.
    E=.35;r=min(b*.65,max(0.,b-a*.65));z=H;A=(-a-E,-b-E,z);B1=(a+E,-b-E,z);C1=(a+E,b+E,z);D1=(-a-E,b+E,z);R0=(0,-r,ridge);R1=(0,r,ridge);out=(0,0,H-1.)
    for f in ((A,B1,R0),(B1,C1,R1,R0),(C1,D1,R1),(D1,A,R0,R1),(D1,C1,B1,A)):face('Roof',f,out)
    box('Trim',(0,0,H-.05),(W+.65,B+.65,.28))
    for yy in (-r*.65,r*.65):box('Stone',(-a*.45,yy,H+1.),(.9,1.15,3.8));box('Trim',(-a*.45,yy,H+2.9),(1.1,1.35,.20))
    # Ceremonial front portico is separate open apron/columns/pediment, not a
    # door-blocking wall. Shallow wings, deeper central pavilion. Steps face +X.
    porch=q['porch'];pw=min(7.5,2*b*.55);box('Trim',(a+porch*.50,0,.08),(porch,pw,.30));box('Trim',(a+porch+.14,0,-.08),(.30,pw+.20,.22))
    for yy in (-pw*.42,-pw*.14,pw*.14,pw*.42):
        box('Trim',(a+porch*.80,yy,1.7),(.35,.38,3.25));box('Trim',(a+porch*.80,yy,3.33),(.52,.56,.20))
    box('Trim',(a+porch*.50,0,3.5),(porch+.20,pw+.30,.28));face('Roof',[(a-.05,-pw/2-.2,3.65),(a+porch+.17,-pw/2-.2,3.65),(a+porch+.17,pw/2+.2,3.65),(a-.05,pw/2+.2,3.65)],(a+porch*.5,0,3.0))
    # Entrance is marked by actual open central ground facade bay and porch;
    # reserved courtyard and connecting wing walks remain clear at scene level.
    return M

created={};assets={};source={};proof=None
if mode=='READBACK':
    R=Path(os.environ['HOE_C1_MANOR_BLOCKOUT_SAVED_REPORT']);proof=json.loads(R.read_text());assert proof['status']=='SAVED_TEMP_VISUAL_ONLY' and proof['saved_map_sha256']==old and proof['baseline_sha256']==digest(baseline)
else:assert not names.intersection(labels) and not(e.does_directory_exist(BASE) and e.list_assets(BASE,recursive=True))
try:
    for q in PLAN:
        M=geometry(q);name='SM_W04_ManorBlockout_'+q['id'];points=[v for part in M.parts.values() for v in part[0]];lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)];n=sum(len(p[3]) for p in M.parts.values());source[q['id']]={'triangles':n,'bounds_cm':[lo,hi],'slots':sorted(M.parts)}
        if mode=='READBACK':m=u.load_asset(BASE+'/'+name);a=next(a for a in actors if a.get_actor_label()=='C1_TemporaryManorBlockout_'+q['id'])
        else:
            base.NO_NANITE=tuple(base.NO_NANITE)+(name,);dyn,slots=base.to_dynamic(M);m=base.write_static_mesh(name,dyn,mat,slots,'none');assert m
            a=sub.spawn_actor_from_class(u.StaticMeshActor,world(*q['center']),u.Rotator(yaw=YAW));assert a;a.set_actor_label('C1_TemporaryManorBlockout_'+q['id']);a.set_folder_path('C1_Rebuild/TEMP_VISUAL_MANOR_BLOCKOUT');a.set_editor_property('tags',[tag,'NoGameplayCollision','ReplaceWithPlayableManor']);a.set_actor_scale3d(V(1,1,1));c=a.get_components_by_class(u.StaticMeshComponent)[0];c.set_static_mesh(m);c.set_collision_profile_name('NoCollision');c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        assert isinstance(m,u.StaticMesh);created[q['id']]=a;assets[q['id']]=m
    rows=[]
    for q in PLAN:
        a=created[q['id']];m=assets[q['id']];c=a.get_components_by_class(u.StaticMeshComponent)[0];bb=m.get_bounding_box();s=source[q['id']];actual=[[bb.min.x,bb.min.y,bb.min.z],[bb.max.x,bb.max.y,bb.max.z]];err=max(abs(x-y) for p,r in zip(actual,s['bounds_cm']) for x,y in zip(p,r));assert err<.1 and m.get_num_triangles(0)==s['triangles'] and not G(u.get_editor_subsystem(u.StaticMeshEditorSubsystem).get_nanite_settings(m),'enabled')
        assert G(c,'static_mesh')==m and c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION and (a.get_actor_location()-world(*q['center'])).length()<.02 and abs(a.get_actor_rotation().yaw-YAW)<1e-4 and (a.get_actor_scale3d()-V(1,1,1)).length()<1e-6
        assert {str(G(k,'material_slot_name')) for k in G(m,'static_materials')}==set(s['slots']);rows.append({'label':a.get_actor_label(),'asset':m.get_path_name(),'center':q['center'],'yaw':YAW,'bounds_cm':actual,'triangles':s['triangles'],'slots':s['slots'],'collision':'NoCollision; TEMP VISUAL ONLY'})
    assert snapshot()==baseline;status='PREVIEW_TEMP_VISUAL_ONLY';saved=None
    if mode=='READBACK':assert rows==proof['parts'];status='READBACK_PASS';saved=old
    elif mode=='SAVE':
        assert H(FILE)==old
        for m in assets.values():assert e.save_loaded_asset(m,False)
        assert level.save_current_level();saved=H(FILE);status='SAVED_TEMP_VISUAL_ONLY'
    else:
        for a in created.values():assert sub.destroy_actor(a)
        assert snapshot()==baseline and H(FILE)==old
    OUT.write_text(json.dumps({'status':status,'mode':mode,'old_map_sha256':old,'saved_map_sha256':saved,'baseline_actor_count':len(baseline),'baseline_sha256':digest(baseline),'preflight':pre,'plan':PLAN,'parts':rows,'scope':'REVERSIBLE VISUAL TEMPORARY 4 VOLUMES; no gameplay collision/interiors, preserved entrances/courtyard; later replace with playable art'},indent=2),encoding='utf-8');print('HOE MANOR FOUR VOLUMES',status,len(rows),sum(r['triangles'] for r in rows))
except Exception:
    if mode!='READBACK' and H(FILE)==old:
        for a in created.values():sub.destroy_actor(a)
    raise
