"""Read-only evidence: reopen blend and per-part FBX, validate pivot/scale, UV, PBR paths and rail fit.
No UE operations. Capsule fit is static Blender geometry only, not character animation or UE collision.
"""
import bpy,json,math,sys,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
BASE=Path(__file__).resolve().parent
def xyz(v):return [float(x) for x in v]
def bnds(obj):
    pts=[obj.matrix_world@Vector(v) for v in obj.bound_box]
    return [[min(p[i] for p in pts) for i in range(3)],[max(p[i] for p in pts) for i in range(3)]]
def diff(a,b):
    return max(abs(a[i][j]-b[i][j]) for i in range(2) for j in range(3))
def capsule_tree(center,radius=.35,half=.90):
    cx,cy,cz=center
    # ring stack + rounded ends, 24×12. For static fit this is conservative at radial extremes.
    pts=[]; rings=[]; n=24
    for i in range(9): 
        a=-math.pi/2+(math.pi/2)*i/8
        rr=max(.00001,radius*math.cos(a));z=cz-(half-radius)+radius*math.sin(a);rings.append((rr,z))
    for i in range(9):
        a=(math.pi/2)*i/8
        rr=max(.00001,radius*math.cos(a));z=cz+(half-radius)+radius*math.sin(a);rings.append((rr,z))
    for r,z in rings:
        pts += [(cx+r*math.cos(j*2*math.pi/n),cy+r*math.sin(j*2*math.pi/n),z) for j in range(n)]
    faces=[]
    for i in range(len(rings)-1):
        for j in range(n):k=(j+1)%n;faces.append((i*n+j,i*n+k,(i+1)*n+k,(i+1)*n+j))
    faces.extend([tuple(reversed(range(n))),tuple(range((len(rings)-1)*n,len(rings)*n))])
    return BVHTree.FromPolygons(pts,faces,all_triangles=False)
def cap_fit(names):
    meshes=[]
    for name in names:
        o=bpy.data.objects[name]; me=o.data; pts=[o.matrix_world@v.co for v in me.vertices]
        faces=[tuple(p.vertices) for p in me.polygons]
        b=BVHTree.FromPolygons(pts,faces,all_triangles=False)
        meshes.append((name,b,pts))
    results=[]
    for i in range(14):
        y=-1.87+i*.122
        center=(-7.085,y,1.538+.90+.022)
        cap=capsule_tree(center)
        hits=[]
        for name,b,pts in meshes:
            # overlap precise primitive face hit; vertex-inside test catches a small obstacle inside the capsule
            if b.overlap(cap):
                hits.append(name);continue
            px,py,pz=center
            for v in pts:
                if abs(v.x-px)>.35 or abs(v.y-py)>.35 or abs(v.z-pz)>.90:continue
                dz=max(0,abs(v.z-pz)-(.90-.35))
                if (v.x-px)**2+(v.y-py)**2+dz**2 < .35**2-1e-6:
                    hits.append(name);break
        results.append({'y_m':round(y,3),'hits':hits})
    return results

assets=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Locomotive_232','Tender','DayCoach','CompartmentCoach','MailCoach','Boxcar','Flatcar','Gondola']
res={}; overall=True
for a in assets:
    dest=BASE/a; man=json.loads((dest/'manifest.json').read_text(encoding='utf-8')); parts=man['parts']
    bpy.ops.wm.open_mainfile(filepath=str(dest/(a+'.blend')),load_ui=False)
    bpy.context.view_layer.update()
    errors=[]; evidence=[]; wheels=[]
    for p in parts:
        name=p['name']; o=bpy.data.objects.get(name)
        if not o or o.type!='MESH':
            errors.append(name+': missing source mesh');continue
        if max(abs(o.location[i]-p['pivot_m'][i]) for i in range(3))>1e-4:errors.append(name+': source pivot mismatch')
        if diff(bnds(o),p['bounds_world_m'])>1e-4:errors.append(name+': source bounds mismatch')
        if not o.data.uv_layers:errors.append(name+': source UV missing')
        if any(not all(math.isfinite(x) for x in v.co) for v in o.data.vertices):errors.append(name+': nonfinite verts')
        if 'Wheel_' in name or '_Driver_' in name:
            pts=[o.matrix_world@v.co for v in o.data.vertices]
            # Tread plane spans the full 70mm railhead without interior vertices.
            # Raycast at the actual center of each rail head at each axle.
            tree=BVHTree.FromPolygons(pts,[tuple(f.vertices) for f in o.data.polygons],all_triangles=False)
            lows=[]
            for side in (-1,1):
                hit=tree.ray_cast(Vector((o.location.x,side*.7525,-.10)),Vector((0,0,1)),2.0)[0]
                lows.append(float(hit.z) if hit is not None else None)
            flange=[v for v in pts if v.z<-.001]
            flange_y=max((abs(v.y) for v in flange),default=100.)
            minz=min(v.z for v in pts)
            check=all(v is not None and abs(v)<.00012 for v in lows) and flange_y<.7175 and abs(minz+.031)<.00012
            wheels.append({'wheel':name,'tread_center_rays_z_m':[round(v,6) if v is not None else None for v in lows],'max_below_rail_abs_y_m':round(flange_y,6),'flange_low_z_m':round(minz,6),'pass':check})
            if not check:errors.append(name+': tread or flange contact failure')
    track={}
    if a=='StandardTrack':
        o=bpy.data.objects['SM_StdTrack_Rail4m']; pts=[o.matrix_world@v.co for v in o.data.vertices]
        top=[v.y for v in pts if abs(v.z-.28)<1e-5]
        track={'rail_length_m':max(v.x for v in pts)-min(v.x for v in pts),'rail_min_z_m':min(v.z for v in pts),'rail_max_z_m':max(v.z for v in pts),'head_width_m':max(top)-min(top),'sleeper_bounds_m':bnds(bpy.data.objects['SM_StdTrack_Sleeper65']),'fastener_bounds_m':bnds(bpy.data.objects['SM_StdTrack_FastenerSingle'])}
        if abs(track['rail_length_m']-4)>1e-4 or abs(track['rail_min_z_m']-.10)>1e-4 or abs(track['rail_max_z_m']-.28)>1e-4 or abs(track['head_width_m']-.07)>1e-4:errors.append('track exact cross-section failure')
        sb=track['sleeper_bounds_m']
        if max(abs((sb[1][i]-sb[0][i])-v) for i,v in enumerate([.25,2.6,.1]))>1e-4: errors.append('sleeper dimension mismatch')
    missing=[]
    for im in bpy.data.images:
        if im.source=='FILE' and im.filepath and not Path(bpy.path.abspath(im.filepath)).exists():missing.append(im.filepath)
    if missing:errors.extend(['missing texture: '+x for x in missing])
    caps=cap_fit([p['name'] for p in parts if p['name'].endswith('_Body') or 'EntryGate_' in p['name']]) if a=='Locomotive_232' else []
    # reopen each serialized file in independent empty scene, compare local-space bounds represented in FBX
    for p in parts:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        s=bpy.context.scene;s.unit_settings.system='METRIC';s.unit_settings.scale_length=1
        f=BASE/p['file']
        bpy.ops.import_scene.fbx(filepath=str(f),use_custom_normals=True)
        imported=[o for o in bpy.context.scene.objects if o.type=='MESH']
        if len(imported)!=1:
            errors.append(p['name']+': FBX mesh count '+str(len(imported)));continue
        ob=imported[0];b=bnds(ob)
        expected=[[p['bounds_world_m'][k][i]-p['pivot_m'][i] for i in range(3)] for k in range(2)]
        err=diff(b,expected)
        e={'part':p['name'],'bounds_error_m':round(err,6),'origin_m':xyz(ob.matrix_world.translation),'uv_layers':len(ob.data.uv_layers),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
        evidence.append(e)
        if err>.0004:errors.append(p['name']+': FBX local dimension/axis error '+str(err))
        if ob.matrix_world.translation.length>.0001:errors.append(p['name']+': FBX origin nonzero')
        if not ob.data.uv_layers:errors.append(p['name']+': FBX UV missing')
    cr=all(not x['hits'] for x in caps)
    if not cr:errors.append('standing capsule intersects model; inspect sample hits')
    summary={'pass':not errors,'part_count':len(parts),'fbx_count':len(evidence),'wheel_checks':wheels,'track_dimensions':track,'capsule_static_sweep':caps,
        'part_bounds_max_error_m':max(e['bounds_error_m'] for e in evidence) if evidence else None,
        'errors':errors,'fbx':evidence}
    res[a]=summary; overall=overall and not errors
    print(a,'PASS' if not errors else 'FAIL',len(evidence),'parts',len(wheels),'wheelsets','errors',errors,flush=True)
(BASE/'verification.json').write_text(json.dumps({'pass':overall,'assets':res,'scope':'Blender reopen/FBX reimport; actual tread geometry and static cab doorway checks; no UE/collision/rig acceptance'},indent=2,ensure_ascii=False),encoding='utf-8')
if not overall: raise SystemExit(2)
