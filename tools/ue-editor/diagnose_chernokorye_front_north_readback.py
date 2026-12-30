"""Opt-in two independent terrain-clear C1 rear wall runs. Root slot only.
ASSEMBLE default no-save preview; SAVE requires separate approval; READBACK
repeats actual collision/roof/transform and compares exact source snapshots.
No gate, no StreetSpline_Test2 edits, no primary map or BP changes.
"""
import unreal as u,os,json,math,time,hashlib,traceback,re
from pathlib import Path
D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229');FILE=Path(r'E:/HOE_5/HOE_U/HOE/Content/HOE/Maps/Chernokorye_RebuildCandidate.umap');H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert os.environ.get('HOE_C1_FRONT_FLANK_AUTHORIZED')=='1';MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate';assert os.environ['HOE_C1_FRONT_FLANK_MAP']==MAP
mode=os.environ['HOE_C1_FRONT_FLANK_MODE'];assert mode=='READBACK'
if mode=='SAVE':assert os.environ.get('HOE_C1_FRONT_FLANK_SAVE_AUTHORIZED')=='1'
old=H(FILE);assert old==os.environ['HOE_C1_FRONT_FLANK_EXPECTED_SHA256'].lower()
def inputfile(k):
    p=Path(os.environ[k]);assert p.parent==D and p.is_file()and H(p)==os.environ[k+'_SHA256'].lower(),k;return p
SUR=inputfile('HOE_C1_FRONT_FLANK_SURVEY')
oldcore=json.loads(inputfile('HOE_C1_FRONT_FLANK_BASE_CORE').read_text(encoding='utf-8-sig'));oldextra=json.loads(inputfile('HOE_C1_FRONT_FLANK_BASE_EXTRA').read_text(encoding='utf-8-sig'))
assert len(oldcore)==len(oldextra)and set(oldcore)==set(oldextra)
if mode=='SAVE':
    preview=json.loads(inputfile('HOE_C1_FRONT_FLANK_PREVIEW_REPORT').read_text());assert preview['status']=='PREVIEW_PASS'and preview['previous_map_sha256']==old
if mode=='READBACK':
    savedproof=json.loads(inputfile('HOE_C1_FRONT_FLANK_SAVED_REPORT').read_text());assert savedproof['status']=='SAVED'and savedproof['saved_map_sha256']==old
    savedcore=json.loads(inputfile('HOE_C1_FRONT_FLANK_SAVED_CORE').read_text());savedextra=json.loads(inputfile('HOE_C1_FRONT_FLANK_SAVED_EXTRA').read_text())
J=json.loads(SUR.read_text());assert J['map']==MAP and J['map_sha256'].lower()==(savedproof['previous_map_sha256']if mode=='READBACK'else old);OUT=Path(os.environ['HOE_C1_FRONT_FLANK_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world();assert w and w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
V=u.Vector;G=lambda a,p:a.get_editor_property(p);C=J['frame_cm_yaw'];co=math.cos(math.radians(C[3]));si=math.sin(math.radians(C[3]));P='/Game/HOE/Art/Infrastructure/Forgebox/FortressWall/BP_HOE_FortressWallSpline_Detailed_StairStoneSeamCandidate';cls=u.load_class(None,P+'.'+P.rsplit('/',1)[1]+'_C');assert cls
KEY=os.environ['HOE_C1_FRONT_FLANK_KEY'];assert KEY=='FrontNorth'
RUNS=[('FrontNorth','C1_Rebuild_WallSegment_04_FrontNorth_18m',(30.,12.),(30.,52.))]if KEY=='FrontNorth'else[('FrontSouthReturnCollinear','C1_Rebuild_WallSegment_05_FrontSouthReturn_18m',(12.,-89.42857142857143),(-36.,-78.))]
if mode=='SAVE':assert preview['flank_key']==KEY
if mode=='READBACK':assert savedproof['flank_key']==KEY
tag='C1_Rebuild_FrontFlank_20261230';names={r[1] for r in RUNS};walls={};labels=[];initial=[];states=[];handle=None;busy=False;phase=0

def world(x,y,z=0):return V(C[0]+100*(x*co-y*si),C[1]+100*(x*si+y*co),C[2]+100*z)
def local(v):
    x=(v.x-C[0])/100;y=(v.y-C[1])/100;return [x*co+y*si,y*co-x*si,(v.z-C[2])/100]
def norm(v):return re.sub(r'0x[0-9A-Fa-f]+','0xADDR',str(v))
def prop(a,n,v=None):
    for key in (n,re.sub(r'(?<!^)(?=[A-Z])','_',n).lower()):
        try:
            if v is not None:a.set_editor_property(key,v,notify_mode=u.PropertyAccessChangeNotifyMode.ALWAYS)
            return G(a,key)
        except Exception as e:last=e
    raise last

def spline(a):ss=a.get_components_by_class(u.SplineComponent);assert len(ss)==1;return ss[0]
def snap(a):
    rows=[]
    for c in a.get_components_by_class(u.SceneComponent):
        r=[c.get_name(),c.get_class().get_path_name(),norm(c.get_world_transform())]
        if isinstance(c,u.StaticMeshComponent):
            m=G(c,'static_mesh');r += [m.get_path_name() if m else None,[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())],str(c.get_collision_enabled()),str(c.get_collision_profile_name())]
            if isinstance(c,u.InstancedStaticMeshComponent):r += [c.get_instance_count(),[norm(c.get_instance_transform(i,False)) for i in range(c.get_instance_count())]]
            if isinstance(c,u.SplineMeshComponent):r += [norm(c.get_start_position()),norm(c.get_end_position()),norm(c.get_start_tangent()),norm(c.get_end_tangent()),norm(c.get_start_scale()),norm(c.get_end_scale())]
        if isinstance(c,u.LightComponent):
            p={}
            for k in ('intensity','light_color','temperature','use_temperature','cast_shadows','attenuation_radius','source_radius','source_length'):
                try:p[k]=norm(G(c,k))
                except Exception:pass
            r.append(p)
        rows.append(r)
    return [a.get_actor_label(),a.get_class().get_path_name(),norm(a.get_actor_transform()),sorted(rows,key=lambda x:x[0]),norm(G(a,'tags'))]
def snapshot(exclude):return {a.get_name():snap(a) for a in sub.get_all_level_actors() if a.get_actor_label() not in exclude}
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True,ensure_ascii=True).encode()).hexdigest()
def generated_digest(a):
    # Normal construction may recreate transient NODE component names. Compare
    # exact generated class, transform, spline geometry, mesh and collision, not
    # editor-generated component identity. Prior actors still exact full snapshot.
    s=snap(a);s[3]=sorted([r[1:] for r in s[3]],key=lambda r:json.dumps(r,sort_keys=True));return digest(s)
normalize=lambda v:re.sub(r'0x[0-9A-Fa-f]+','0xADDR',str(v))
# Identical core and extra schema to existing verified PUBLIC v4 chain.
def root_snap(a):
 rows=[]
 for c in a.get_components_by_class(u.SceneComponent):
  row=[c.get_name(),c.get_class().get_path_name(),normalize(c.get_world_transform())]
  if isinstance(c,u.StaticMeshComponent):
   m=G(c,'static_mesh');row += [m.get_path_name() if m else None,[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]]
   if isinstance(c,u.InstancedStaticMeshComponent):
    n=c.get_instance_count();row += [n,[normalize(c.get_instance_transform(i,False)) for i in range(n)]]
  if isinstance(c,u.LightComponent):
   props={}
   for k in ('intensity','light_color','temperature','use_temperature','cast_shadows','attenuation_radius','source_radius','source_length'):
    try:props[k]=normalize(G(c,k))
    except Exception:pass
   row += [props]
  rows.append(row)
 return [a.get_actor_label(),a.get_class().get_path_name(),normalize(a.get_actor_transform()),sorted(rows,key=lambda x:x[0])]
def extra(a):
 props={};rows=[]
 for k in ('tags','hidden','is_editor_only_actor','actor_enable_collision'):
  try:props[k]=normalize(G(a,k))
  except Exception:pass
 for k in ('get_actor_enable_collision','is_hidden'):
  try:props[k]=normalize(getattr(a,k)())
  except Exception:pass
 for c in a.get_components_by_class(u.SceneComponent):
  v={}
  for k in ('mobility','visible','hidden_in_game','cast_shadow','collision_profile_name','collision_enabled'):
   try:v[k]=normalize(G(c,k))
   except Exception:pass
  for k in ('is_visible','get_collision_enabled','get_collision_profile_name','get_num_sections'):
   try:v[k]=normalize(getattr(c,k)())
   except Exception:pass
  if isinstance(c,u.MeshComponent):v['materials']=[c.get_material(i).get_path_name() if c.get_material(i) else None for i in range(c.get_num_materials())]
  if isinstance(c,u.SplineComponent):
   n=c.get_number_of_spline_points();v['spline_points']=[normalize(c.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD)) for i in range(n)];v['spline_tangents']=[normalize(c.get_tangent_at_spline_point(i,u.SplineCoordinateSpace.WORLD)) for i in range(n)]
  rows.append([c.get_name(),c.get_class().get_path_name(),v])
 if isinstance(a,u.HOERoadProfileActor):
  for k in ('profile','terrain_fit','rebuild_on_construction','last_build_valid','road_collision'):
   try:props[k]=normalize(G(a,k))
   except Exception:pass
 if a.get_actor_label()=='C1HauliersStage1_NativeSource':
  props['explicit_authored_cross_sections']=[list(G(q,'top_z_cm'))for q in G(a,'authored_cross_sections')];props['uv_origin_cm']=G(a,'uv_origin_cm')
 return [props,sorted(rows,key=lambda x:x[0])]
def allcore():return {a.get_name():root_snap(a) for a in sub.get_all_level_actors()}
def allextra():return {a.get_name():extra(a) for a in sub.get_all_level_actors()}
def dirty():return ([p.get_path_name() for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()],[p.get_path_name() for p in u.EditorLoadingAndSavingUtils.get_dirty_content_packages()])

def trace(p,q,ignore,capsule=False,complex=False):
    args=(u.TraceTypeQuery.TRACE_TYPE_QUERY1,complex,ignore,u.DrawDebugTrace.NONE,True);r=u.SystemLibrary.capsule_trace_single(w,p,q,35.,90.,*args) if capsule else u.SystemLibrary.line_trace_single(w,p,q,*args);h=r[1] if isinstance(r,tuple) else r;t=h.to_tuple() if h else None;return t if t and t[0] else None

def ground(p,ignore):
    h=trace(p+V(0,0,35000),p-V(0,0,45000),ignore);assert h;return local(h[5])[2],h[10].get_owner().get_actor_label()

def road_check(ignore):
    # Old road actual survey physical samples are protected, not inferred from
    # control-point distance. Preserve full generated paver/curb top and actual
    # center/±2m walking sweep results including any pre-existing blocker.
    tops=[];walk=[]
    for row in J['road_cross_sections']:
        p=row['center_c1'];t=row['unit_tangent']
        for q in row['samples']:
            if not q['kind']:continue
            o=q['offset_m'];v=world(p[0]-t[1]*o,p[1]+t[0]*o);h=trace(v+V(0,0,35000),v-V(0,0,45000),ignore)
            assert h and h[10].get_owner().get_actor_label()=='StreetSpline_Test2' and h[10].get_name()==q['top']['component'] and abs(local(h[5])[2]-q['top']['z'])<.01,('protected old road top changed',row['station_m'],o,h[10].get_owner().get_actor_label()if h else None)
            tops.append([row['station_m'],o,q['top']['component'],round(local(h[5])[2],6)])
    for off in (-2.,0.,2.):
        points=[]
        for row in J['road_cross_sections']:
            p=row['center_c1'];t=row['unit_tangent'];q=next(q for q in row['samples']if abs(q['offset_m']-off)<1e-8)
            points.append(world(p[0]-t[1]*off,p[1]+t[0]*off,q['top']['z']+1.)if q['kind']else None)
        for i,(p,q)in enumerate(zip(points,points[1:])):
            if p is None or q is None:continue
            h=trace(p,q,ignore,True)
            walk.append([off,i,False,None,None]if not h else [off,i,True,h[10].get_owner().get_actor_label(),h[10].get_name()])
    assert tops and walk
    return {'top_count':len(tops),'top_sha256':digest(tops),'walking_sweeps':walk}
def close():
    global handle
    if handle is not None:u.unregister_slate_post_tick_callback(handle);handle=None
    u.EditorPythonScripting.set_keep_python_script_alive(False)
def cleanup():
    for a in list(walls.values()):assert sub.destroy_actor(a)
    assert snapshot(names)==baseline and allcore()==oldcore and allextra()==oldextra and H(FILE)==old

actors=sub.get_all_level_actors();labels=[a.get_actor_label() for a in actors];assert len(labels)==int(os.environ['HOE_C1_FRONT_FLANK_EXPECTED_ACTORS']);assert labels.count('C1_Rebuild_WallSegment_01_18m')==1 and labels.count('StreetSpline_Test2')==1
baseline=snapshot(names);land=[a for a in actors if 'Landscape' in a.get_class().get_name()];assert land;pre=[]
assert dirty()==([],[]);live=allcore();ex=allextra();assert set(live)==set(ex)
assert all(live.get(k)==v and ex.get(k)==oldextra[k]for k,v in oldcore.items())
def compare_reload(live,ex):
    # All pre-existing actor/component records remain fully exact, no rewrite.
    assert set(live)==set(ex)and all(live.get(k)==v and ex.get(k)==oldextra[k]for k,v in oldcore.items())
    nk=set(live)-set(oldcore);sk=set(savedcore)-set(oldcore)
    assert len(nk)==len(sk)==1 and nk==sk and {live[k][0]for k in nk}==names,('new actor key identity differs',nk,sk)
    k=next(iter(nk));a,b=live[k],savedcore[k];ae,be=ex[k],savedextra[k]
    result={'actor_key':k,'label':a[0],'old_actor_count':len(oldcore),'strict_core_exact':a==b,'strict_extra_exact':ae==be,'actor_header_exact':a[:3]==b[:3],'actor_extra_props_exact':ae[0]==be[0],'old_component_count':len(b[3]),'live_component_count':len(a[3]),'name_only_changes':[],'stable_mismatches':[],'fingerprint_mismatches':[]}
    def transient(n,cls):
        return (cls=='/Script/Engine.SplineMeshComponent'and re.fullmatch(r'NODE_AddSplineMeshComponent-\d+(?:_\d+)?',n))or(cls=='/Script/Engine.BillboardComponent'and re.fullmatch(r'BillboardComponent_\d+',n))
    def records(c,e):
        cc={r[0]:r for r in c[3]};ee={r[0]:r for r in e[1]};assert len(cc)==len(c[3])and len(ee)==len(e[1])and set(cc)==set(ee)
        stable={};generated={}
        for n,r in cc.items():
            z=ee[n];assert r[1]==z[1];fp=json.dumps([r[1:],z[1:]],sort_keys=True,ensure_ascii=True)
            if transient(n,r[1]):generated.setdefault(fp,[]).append(n)
            else:stable[n]=fp
        return stable,generated
    sa,ga=records(a,ae);sb,gb=records(b,be)
    for n in sorted(set(sa)|set(sb)):
        if sa.get(n)!=sb.get(n):result['stable_mismatches'].append({'name':n,'old':sb.get(n),'live':sa.get(n)})
    for fp in sorted(set(ga)|set(gb)):
        oldnames=sorted(gb.get(fp,[]));newnames=sorted(ga.get(fp,[]))
        if len(oldnames)!=len(newnames):result['fingerprint_mismatches'].append({'fingerprint':fp,'old_names':oldnames,'live_names':newnames})
        elif oldnames!=newnames:result['name_only_changes'].append({'class':json.loads(fp)[0][0],'old_names':oldnames,'live_names':newnames,'fingerprint_sha256':hashlib.sha256(fp.encode()).hexdigest()})
    result['semantic_exact']=result['actor_header_exact']and result['actor_extra_props_exact']and len(a[3])==len(b[3])and not result['stable_mismatches']and not result['fingerprint_mismatches']
    return result
diagnostic=compare_reload(live,ex)
# Export actual live snapshots even if semantic diagnostic fails, for evidence;
# no new map save. Only actual physical PASS will authorize downstream use.
for k,val in [('CORE',live),('EXTRA',ex)]:
    p=Path(os.environ['HOE_C1_FRONT_FLANK_OUTPUT_'+k]);assert p.parent==D and not p.exists();p.write_text(json.dumps(val,indent=2),encoding='utf8')
dp=Path(os.environ['HOE_C1_FRONT_FLANK_DIAGNOSTIC_REPORT']);assert dp.parent==D and not dp.exists();dp.write_text(json.dumps(diagnostic,indent=2),encoding='utf8')
print('HOE FRONT NORTH IDENTITY DIAGNOSTIC',diagnostic['semantic_exact'],len(diagnostic['name_only_changes']),len(diagnostic['stable_mismatches']),len(diagnostic['fingerprint_mismatches']))
assert diagnostic['semantic_exact'],('actual new actor geometry/metadata differs; refuse',str(dp))

# Repeat actual current terrain+top every surveyed point (even if other city
# work has changed map). Do not use prior terrain-only as permission to place.
for key,label,A,B in RUNS:
    r=next(r for r in J['front_flank_reserves']if r['id']==key);assert r['a']==list(A)and r['b']==list(B)
    ig=[a for a in actors if a not in land];ig_top=[a for a in actors if mode=='READBACK'and a.get_actor_label()in names];errors=[];allowed_seam=[]
    for q in r['body']+r['tower']:
        p=world(q['x'],q['y']);z,who=ground(p,ig);zz,top=ground(p,ig_top);assert who.startswith('Landscape')and abs(z-q['terrain']['z'])<.02,(label,q,z,who)
        # Existing old wall allowed only at collinear shared end +/-0.5m,
        # exact subsequent isolated top ownership + full sweep required.
        seam=key=='FrontSouthReturnCollinear'and q.get('station_m',-1)>r['length_m']-.51 and top=='C1_Rebuild_WallSegment_01_18m'
        assert (top.startswith('Landscape')and abs(zz-z)<.02)or seam,(label,'occupied front flank',q,top,zz,z)
        if seam:allowed_seam.append([q['x'],q['y'],zz])
        errors.append(abs(z-q['terrain']['z']))
    pre.append({'label':label,'actual_current_probes':len(errors),'max_terrain_delta_m':max(errors),'old_seam_top_samples':allowed_seam})
road_before=road_check([a for a in actors if a.get_actor_label()in names])
if mode=='READBACK':
    proof=savedproof;assert proof['baseline_sha256']==digest(baseline)
    for key,label,A,B in RUNS:
        q=[a for a in actors if a.get_actor_label()==label];assert len(q)==1;walls[label]=q[0]
else:
    assert not names.intersection(labels)
    try:
        for key,label,A,B in RUNS:
            s0=world(*A);s1=world(*B);L=(s1-s0).length();a=sub.spawn_actor_from_class(cls,s0);assert a;walls[label]=a;a.set_actor_location(s0,False,True);a.set_actor_rotation(u.MathLibrary.find_look_at_rotation(s0,s1),True);a.set_actor_label(label);a.set_folder_path('C1_Rebuild/VerifiedWallSegments');a.set_editor_property('tags',[tag,label])
            for n,v in [('ModularTowers',True),('CurvedWallSections',True),('ClosedLoop',False),('GateEnabled',False),('TowerSpacingCm',9000.)]:assert prop(a,n,v)==v
            s=spline(a);s.set_spline_points([V(),V(L,0,0)],u.SplineCoordinateSpace.LOCAL,False);s.set_spline_point_type(0,u.SplinePointType.LINEAR,False);s.set_spline_point_type(1,u.SplinePointType.LINEAR,False);s.update_spline();s.set_editor_property('spline_has_been_edited',True,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER);assert prop(a,'WallHeightCm',1800.)==1800.
    except Exception:
        cleanup();raise

def validate(label,A,B):
    a=walls[label];s=spline(a);s0=world(*A);s1=world(*B);L=(s1-s0).length();d=(s1-s0)/L;side=V(-d.y,d.x,0)
    assert a.get_class().get_path_name()==cls.get_path_name() and not prop(a,'GateEnabled') and prop(a,'WallHeightCm')==1800. and abs(s.get_spline_length()-L)<.1 and (s.get_location_at_spline_point(0,u.SplineCoordinateSpace.WORLD)-s0).length()<.1 and (s.get_location_at_spline_point(1,u.SplineCoordinateSpace.WORLD)-s1).length()<.1
    ts=list(prop(a,'ResolvedTowerStationsCm'));assert len(ts)==1 and abs(ts[0])<.1,(label,ts)
    roof=str(u.HOEForgeboxFortressRoofPrune.prune_verified_roof_treads(a,False));assert '9 samples' in roof and '0 redundant tread candidates' in roof,(label,roof)
    r,t=([c for c in a.get_components_by_class(u.InstancedStaticMeshComponent) if c.get_name()==n] for n in ('ModularObservationRoofs','ModularTreads'));assert len(r)==len(t)==1 and r[0].get_instance_count()==1 and t[0].get_instance_count()==129
    ignore=[v for v in sub.get_all_level_actors() if v!=a];igland=[v for v in sub.get_all_level_actors() if v not in land];stations=list(range(1000,int(L)-1000,200))+[L-1000.];fe=[];ce=[];sweeps=0;foot=[]
    def at(x,y,z):return s.get_location_at_distance_along_spline(x,u.SplineCoordinateSpace.WORLD)+side*y+V(0,0,1640+z)
    for off in (-200.,0.,200.):
        for x in stations:
            p=at(x,off,0);h=trace(p+V(0,0,250),p-V(0,0,250),ignore);assert h;fe.append(abs(h[5].z-p.z));c=trace(at(x,off,135),at(x,off,70),ignore,True);assert c and not c[1] and c[6].z>.9;ce.append(abs(c[4].z-at(x,off,90).z))
        for x,y in zip(stations,stations[1:]):
            for z in (95.,100.):assert trace(at(x,off,z),at(y,off,z),ignore,True) is None,(label,x,y,off,'isolated blocked')
            assert trace(at(x,off,100),at(y,off,100),[],True) is None,(label,x,y,off,'full scene blocked');sweeps+=1
    assert max(fe)<.1 and max(ce)<1.
    # Near-ground face exists at real side terrain +10cm. Refuse hanging
    # core rather than assuming entire actor lower bounds are its foundation.
    for x in range(1500,int(L)-1000,300):
        base=s.get_location_at_distance_along_spline(x,u.SplineCoordinateSpace.WORLD)
        for sign in (-1,1):
            edge=base+side*(sign*384);z,_=ground(edge,igland);p=base+side*(sign*550);q=base;p.z=q.z=C[2]+100*z+10.;h=trace(p,q,ignore);assert h,(label,'near-ground side face missing',x,sign,z);foot.append({'station_cm':x,'side':sign,'ground_z_m':z,'face_hit_c1_m':[round(v,6) for v in local(h[5])],'mesh':G(h[10],'static_mesh').get_path_name() if isinstance(h[10],u.StaticMeshComponent) and G(h[10],'static_mesh') else h[10].get_class().get_path_name()})
    # Actual new generated component bounds vs all saved visual-only manor,
    # estate, rock reservations. Conservative overlap rejects, never clips.
    bboxes=[]
    for c in a.get_components_by_class(u.StaticMeshComponent):
        m=G(c,'static_mesh')
        if not m:continue
        if isinstance(c,u.SplineMeshComponent):
            o,e,_=u.SystemLibrary.get_component_bounds(c);pts=[local(V(x,y,z))for x in(o.x-e.x,o.x+e.x)for y in(o.y-e.y,o.y+e.y)for z in(o.z-e.z,o.z+e.z)];boxes=[pts]
        else:
            bb=m.get_bounding_box();T=[c.get_instance_transform(i,True)for i in range(c.get_instance_count())]if isinstance(c,u.InstancedStaticMeshComponent)else[c.get_world_transform()]
            boxes=[[local(t.transform_location(V(x,y,z)))for x in(bb.min.x,bb.max.x)for y in(bb.min.y,bb.max.y)for z in(bb.min.z,bb.max.z)]for t in T]
        for pts in boxes:
            b=[[min(p[k]for p in pts)for k in range(3)],[max(p[k]for p in pts)for k in range(3)]]
            for q in J['existing_visual_bounds']:
                r=q['bounds_c1_m'];assert not all(b[0][i]<r[1][i]-.01 and b[1][i]>r[0][i]+.01 for i in range(3)),('conservative generated wall vs prior visual',label,c.get_name(),q['label'],b,r)
            # Future civic reserved footprint and northern lift approach. No new physical wall shape crosses.
            for name,r in [('CivicFuture',[[42.85,14.55,-11.],[67.115,48.,18.36]]),('NorthLiftArrival',[[30.,55.,-6.],[55.,70.,4.]])]:
                assert not all(b[0][i]<r[1][i]-.01 and b[1][i]>r[0][i]+.01 for i in range(3)),('future reserve overlap',label,c.get_name(),name,b,r)
            bboxes.append(b)
    seam=[]
    if KEY=='FrontSouthReturnCollinear':
        oldwall=next(o for o in sub.get_all_level_actors()if o.get_actor_label()=='C1_Rebuild_WallSegment_01_18m')
        ospl=spline(oldwall);end=ospl.get_location_at_distance_along_spline(ospl.get_spline_length(),u.SplineCoordinateSpace.WORLD);assert (end-s1).length()<.1
        onlyold=[v for v in sub.get_all_level_actors()if v!=oldwall];onlynew=[v for v in sub.get_all_level_actors()if v!=a]
        for y in(-200.,0.,200.):
            for x in[-200.+10.*i for i in range(41)]:
                p=s1+d*x+side*y+V(0,0,1640);ho=trace(p+V(0,0,250),p-V(0,0,250),onlyold);hn=trace(p+V(0,0,250),p-V(0,0,250),onlynew);hall=trace(p+V(0,0,250),p-V(0,0,250),[])
                assert hall and abs(hall[5].z-p.z)<.1,('seam deck gap/elevation',x,y)
                if x<-.1:assert hn and abs(hn[5].z-p.z)<.1 and not ho,('old/new deck overlap or missing new side',x,y)
                elif x>.1:assert ho and abs(ho[5].z-p.z)<.1 and not hn,('old/new deck overlap or missing old side',x,y)
                else:assert ho or hn,('exact butt boundary gap',x,y)
                seam.append({'offset_cm':[x,y],'old_hit':bool(ho),'new_hit':bool(hn),'full_deck_error_cm':abs(hall[5].z-p.z)})
            p=s1-d*200+side*y+V(0,0,1740);q=s1+d*200+side*y+V(0,0,1740);assert trace(p,q,[],True)is None and trace(q,p,[],True)is None,('seam full capsule blocked',y)
    return {'label':label,'length_cm':L,'roof':roof,'flank_key':KEY,'actual_generated_bounds_count':len(bboxes),'seam_deck_probes':seam,'tower_stations':ts,'treads':129,'deck_probes':len(fe),'max_deck_error_cm':max(fe),'max_capsule_contact_error_cm':max(ce),'full_scene_short_sweeps':sweeps,'near_ground_face_probes':foot,'generated_geometry_sha256':generated_digest(a)}
when=time.monotonic()
def tick(dt):
    global phase,when,busy
    if busy or time.monotonic()-when<2.:return
    busy=True
    try:
        if mode!='READBACK' and phase==0:
            initial.extend([{'label':k,'roof':str(u.HOEForgeboxFortressRoofPrune.prune_verified_roof_treads(a,False))} for k,a in walls.items()]);[prop(a,'WallHeightCm',1800.) for a in walls.values()];phase=1;when=time.monotonic();return
        st=[validate(label,A,B) for _,label,A,B in RUNS];rproof=road_check([]);assert rproof==road_before,'protected old road collision changed';st[0]['protected_old_road']=rproof;states.append(st);assert snapshot(names)==baseline;live2=allcore();ex2=allextra();assert all(live2.get(k)==v and ex2.get(k)==oldextra[k]for k,v in oldcore.items())and {live2[k][0]for k in set(live2)-set(oldcore)}==names
        if mode!='READBACK' and phase==1:[prop(a,'WallHeightCm',1800.) for a in walls.values()];phase=2;when=time.monotonic();return
        if mode=='READBACK':
            assert st==proof['stable_states'][-1],('saved geometry/collision readback differs',st,proof['stable_states'][-1]);status='READBACK_PASS';saved=old
        else:
            assert states[0]==states[1],('normal rebuilds differ',states);status='PREVIEW_PASS';saved=None
            if mode=='SAVE':
                assert H(FILE)==old and st==preview['stable_states'][-1] and preview['baseline_sha256']==digest(baseline) and set(dirty()[0])=={MAP} and not dirty()[1];close();assert level.save_current_level()and allcore()==live2 and allextra()==ex2 and dirty()==([],[]);saved=H(FILE);status='SAVED'
            else:cleanup()
        if mode in ('SAVE','READBACK'):
            if mode=='READBACK':assert live2==live and ex2==ex and compare_reload(live2,ex2)==diagnostic and dirty()==([],[])
            assert mode=='READBACK'
        close();OUT.write_text(json.dumps({'status':status,'mode':mode,'flank_key':KEY,'scope':'independent no-gate flank; open road/gate reserve; no closed perimeter claim','readback_identity_diagnostic':diagnostic,'survey_sha256':H(SUR),'previous_map_sha256':old,'saved_map_sha256':saved,'baseline_actor_count':len(baseline),'baseline_sha256':digest(baseline),'preflight':pre,'initial_roof_not_counted_as_pass':initial,'stable_states':states},indent=2),encoding='utf-8');print('HOE C1 FRONT FLANK',status,len(baseline),[r['deck_probes'] for r in st])
    except Exception:
        e=traceback.format_exc()
        try:
            if mode!='READBACK' and H(FILE)==old:cleanup()
        finally:close()
        if not OUT.exists():OUT.write_text(json.dumps({'status':'FAIL','traceback':e,'initial':initial,'states':states},indent=2),encoding='utf-8')
        print('HOE C1 FRONT FLANK FAIL',e)
    finally:busy=False
u.EditorPythonScripting.set_keep_python_script_alive(True);handle=u.register_slate_post_tick_callback(tick)





