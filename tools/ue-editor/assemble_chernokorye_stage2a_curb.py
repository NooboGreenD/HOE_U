"""Opt-in Stage2A East curbs only. Modes preflight, assemble, readback.
Default no save; root explicit map-save permission and preexisting exact snapshot.
Source-only until editor owner launches. No road/paver/house/terrain changes.
"""
import unreal as u, os, sys, json, math, hashlib, re, time, traceback
from pathlib import Path
assert os.environ.get('HOE_CHERNOKORYE_REBUILD_AUTHORIZE')=='1'
assert os.environ.get('HOE_C1_STAGE2A_CURB_AUTHORIZED')=='1'
mode=os.environ.get('HOE_C1_STAGE2A_CURB_MODE','preflight');assert mode in ('preflight','assemble','readback')
save=os.environ.get('HOE_C1_STAGE2A_CURB_SAVE_AUTHORIZED')=='1';assert not save or mode=='assemble'
R=Path(r'E:/HOE_5/HOE_U');D=Path(r'D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229')
OUT=Path(os.environ['HOE_C1_STAGE2A_CURB_REPORT']);assert OUT.is_absolute() and OUT.drive.upper()=='D:' and not OUT.exists()
BASELINE=Path(os.environ['HOE_C1_STAGE2A_CURB_BASELINE']);assert BASELINE.is_absolute() and BASELINE.drive.upper()=='D:'
MAP='/Game/HOE/Maps/Chernokorye_RebuildCandidate'
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world()
assert w.get_path_name().split('.',1)[0]==MAP and not level.is_in_play_in_editor()
def dirty():return [p.get_path_name() for p in list(u.EditorLoadingAndSavingUtils.get_dirty_map_packages())+list(u.EditorLoadingAndSavingUtils.get_dirty_content_packages())]
assert not dirty(),'Need clean saved candidate'
V=u.Vector;G=lambda a,p:a.get_editor_property(p);S=lambda a,p,v:a.set_editor_property(p,v)
O=V(-2337128.629,-856211.793,3671.268);YAW=74.61460876464841;theta=math.radians(YAW);c,s=math.cos(theta),math.sin(theta)
def at(x,y,z=0):return O+V(100*(x*c-y*s),100*(x*s+y*c),100*z)
def local(v):x,y=(v.x-O.x)/100,(v.y-O.y)/100;return x*c+y*s,y*c-x*s,(v.z-O.z)/100
LABEL='C1Stage2A_CurbStone';TAG='C1_Rebuild_Stage2A_Curb_20261230'
ASSET='/Game/HOE/World/West/Chernokorye/RebuildPilot/Stage2A/SM_W04_Stage2A_CurbStone'
MAT='/Game/HOE/World/West/Chernokorye/RebuildPilot/StreetLookdevCurb/Materials/M_W04_Pilot_CurbStone'
eal=u.EditorAssetLibrary;meshed=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
actors=sub.get_all_level_actors()
def one(n):a,=[a for a in actors if a.get_actor_label()==n];return a
road=one('C1Stage2A_EastStreet');oldroad=one('C1Pilot_Street');f=one('C1Stage2A_FittedStone');oldf=one('C1Pilot_Foundations')
curbs=[a for a in actors if a.get_actor_label()==LABEL or TAG in [str(t) for t in G(a,'tags')]]
assert len(curbs)==(1 if mode=='readback' else 0)
assert eal.does_asset_exist(ASSET)==(mode=='readback'),'No overwrite or duplicate asset'
orig=[a for a in actors if a not in curbs]
land=[a for a in orig if isinstance(a,u.LandscapeProxy)];assert land
assert G(road,'last_build_valid') and G(oldroad,'last_build_valid')
for a in (road,oldroad):
    pr=G(a,'profile');assert abs(G(pr,'carriageway_width_cm')-480.)<.01 and abs(G(pr,'left_shoulder_cm')-120.)<.01 and abs(G(pr,'right_shoulder_cm')-120.)<.01
saved=json.loads((D/'manual_posad_stage2a_saved.json').read_text(encoding='utf8'));assert saved['status']=='STAGE2A_SAVED_PASS'
rp=saved['proof']['road'];assert rp['width_m']==4.8 and rp['shoulder_m']==1.2
points=rp['points'];assert len(points)==73
sys.path.insert(0,str(R/'tools/ue-editor'));import chernokorye_stage2a_road_curve as curve
Q=curve.stations(.65);assert len(Q)==len(points) and curve.check()['min_analytic_radius_m']>14.
sp=G(road,'path_spline');assert sp.get_number_of_spline_points()==len(Q)
for i,(q,p) in enumerate(zip(Q,points)):
    assert math.dist(q['p'],p[:2])<1e-8 and math.dist(local(sp.get_location_at_spline_point(i,u.SplineCoordinateSpace.WORLD)),p)<.02
    v=sp.get_leave_tangent_at_spline_point(i,u.SplineCoordinateSpace.WORLD)
    a,b,_=local(O+v);dx,dy=q['leave'];assert (a*dx+b*dy)/math.hypot(a,b)/math.hypot(dx,dy)>.999
oldsp=G(oldroad,'path_spline');end=local(oldsp.get_location_at_spline_point(oldsp.get_number_of_spline_points()-1,u.SplineCoordinateSpace.WORLD));assert math.dist(end,points[0])<.025
def pt(i,off):
    x,y=Q[i]['p'];dx,dy=Q[i]['leave'];n=math.hypot(dx,dy)
    return (x-dy*off/n,y+dx*off/n)
def between(i,t,off):return tuple((1-t)*a+t*b for a,b in zip(pt(i,off),pt(i+1,off)))
def trace(x,y,ig,zhi=180.,zlo=-180.,tc=False):
    r=u.SystemLibrary.line_trace_single(w,at(x,y,zhi),at(x,y,zlo),u.TraceTypeQuery.ECC_VISIBILITY,tc,ig,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple)else r;t=h.to_tuple() if h else None
    return {'actor':t[9].get_actor_label(),'z':local(t[5])[2]} if t and t[0] and t[9] else None
def ground(x,y):
    h=trace(x,y,[a for a in sub.get_all_level_actors() if a not in land]);assert h and h['actor'].startswith('Landscape');return h['z']
def only(x,y,target,tc=False):
    return trace(x,y,[a for a in sub.get_all_level_actors() if a!=target],tc=tc)
def capsule(a,b):
    r=u.SystemLibrary.capsule_trace_single(w,at(*a),at(*b),35.,90.,u.TraceTypeQuery.ECC_VISIBILITY,False,[],u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple)else r;t=h.to_tuple() if h else None
    return {'blocked':bool(t and t[0]),'actor':t[9].get_actor_label() if t and t[0] and t[9] else None}
def canonical(x):return re.sub(r'0x[0-9A-Fa-f]+','0xADDR',str(x))
def snap(a):
    rows=[]
    for co in a.get_components_by_class(u.SceneComponent):
        row=[co.get_name(),co.get_class().get_path_name(),canonical(co.get_world_transform())]
        if isinstance(co,u.StaticMeshComponent):
            m=G(co,'static_mesh');row += [m.get_path_name() if m else None,[co.get_material(i).get_path_name() if co.get_material(i) else None for i in range(co.get_num_materials())]]
            if isinstance(co,u.InstancedStaticMeshComponent):
                n=co.get_instance_count();row += [n,[canonical(co.get_instance_transform(i,False)) for i in range(n)]]
        if isinstance(co,u.LightComponent):
            vals={}
            for key in ('intensity','light_color','temperature','use_temperature','cast_shadows','attenuation_radius','source_radius','source_length'):
                try:vals[key]=canonical(G(co,key))
                except Exception:pass
            row += [vals]
        rows.append(row)
    return [a.get_actor_label(),a.get_class().get_path_name(),canonical(a.get_actor_transform()),sorted(str(t) for t in G(a,'tags')),sorted(rows,key=lambda a:json.dumps(a,sort_keys=True))]
def snapshot():return sorted([snap(a) for a in sub.get_all_level_actors() if a.get_actor_label()!=LABEL],key=lambda a:json.dumps(a,sort_keys=True))
# Exact original 73 paver stations, side offsets 2.4..2.58m. Top relative
# Landscape .155m as in V2 existing curb; thickness extends .25m downward,
# no duplicate interior caps and no new cap against existing old x33 cap.
rows={};seams=[];roadtests=[];walktests=[];access=[]
for side in (-1,1):
    rr=[];arc=0.
    for i in range(len(Q)):
        a=pt(i,side*2.4);b=pt(i,side*2.58);za=ground(*a)+.155;zb=ground(*b)+.155
        center=((a[0]+b[0])/2,(a[1]+b[1])/2,(za+zb)/2)
        if rr:arc+=math.dist(center,rr[-1]['center'])
        rr.append({'i':i,'inner':[*a,za],'outer':[*b,zb],'center':center,'u_m':arc})
    rows[str(side)]=rr
    # Confirm exact V2 endpoint top at old curb center, shoulder preserved.
    for off in (2.42,2.49,2.56):
        x,y=32.999,12.4+side*off;h=only(x,y,oldf);assert h
        pred=ground(x,y)+.155;assert abs(h['z']-pred)<.015,('old curb shape unexpected',side,off,h,pred)
        seams.append({'side':side,'offset':off,'old':h,'expected':pred})
    for i in range(len(Q)-1):
        for off in (2.45,2.54):
            x,y=between(i,.5,side*off);h=only(x,y,f);assert h
            assert abs(h['z']-(ground(x,y)+.12))<.035,('existing paver fit mismatch',i,side,off,h)
            actual=trace(x,y,curbs);assert actual and actual['actor']==f.get_actor_label(),('actual crossing or access blocker in curb footprint; require explicit break',i,side,off,actual)
        # 1.02m remaining shoulder; capsule centre offset3.09 keeps .51m
        # from curb outer edge and .51m from standard outer shoulder edge.
        a=between(i,.01,side*3.09);b=between(i,.99,side*3.09)
        ha=only(*a,f);hb=only(*b,f);assert ha and hb,('paver support',side,i)
        walktests.append({'kind':'sidewalk','side':side,'i':i,'a':[*a,ha['z']+1.12],'b':[*b,hb['z']+1.12]})
        for off in (side*2.20,0.,side*3.09):
            x,y=between(i,.5,off);h=trace(x,y,curbs);assert h
            roadtests.append({'side':side,'i':i,'off':off,'xy':[x,y],'baseline':h})
    assert arc>40.
# Retain all four accepted home door capsules and shoulder entry offsets.
plan=json.loads((R/'docs/w04/chernokorye-lower-posad-stage2-porch-options.json').read_text(encoding='utf8'));houses={x['id']:x for x in saved['proof']['houses']}
def signed_distance(p):
    best=(1e9,0.)
    for a,b in zip(points,points[1:]):
        x,y=b[0]-a[0],b[1]-a[1];t=max(0.,min(1.,((p[0]-a[0])*x+(p[1]-a[1])*y)/(x*x+y*y)))
        dx,dy=p[0]-a[0]-t*x,p[1]-a[1]-t*y;d=math.hypot(dx,dy)
        if d<best[0]:best=(d,math.copysign(d,x*dy-y*dx))
    return best[1]
for q in plan:
    X,Y,_=q['root_local_xyz'];ang=math.radians(q['yaw_world_deg']-YAW);a,b=math.cos(ang),math.sin(ang);W,L=q['whole_dimensions_m'];d=2.38 if q['id'].endswith('A')else 2.66;front=-L/2
    def pos(x,y):return X+x*a-y*b,Y+x*b+y*a
    z=houses[q['id']]['actual_root_z']+.20+1.12;aa=[*pos(d,front-.65),z];bb=[*pos(d,front+1.5),z]
    foot=q.get('shoulder_connection_xy') or q['shoulder_xy'];lat=signed_distance(foot);assert abs(lat)>2.58+.35,('front approach intersects curb',q['id'],lat)
    access.append({'owner':q['id'],'shoulder_point':foot,'signed_lateral_m':lat,'a':aa,'b':bb})
# Existing public routes and exact porch/top records in full scene must not
# intersect a future curb. These are protected independent of visual success.
porches=[]
for q in saved['proof']['support_probe_records']:
    if q['kind'] not in ('tread','landing','approach_ramp'):continue
    x,y=q['xy'];hit=trace(x,y,curbs,q['z']+.25,q['z']-.25);assert hit
    assert abs(signed_distance((x,y)))>2.58,('existing porch footprint intersects curb',q)
    porches.append({'kind':q['kind'],'owner':q['owner'],'xy':[x,y],'z':q['z'],'baseline':hit})
before=snapshot()
def caps_baseline():
    return [dict(t,baseline=capsule(t['a'],t['b'])) for t in walktests+access]
proof={'map':MAP,'road_station_count':len(Q),'width_m':4.8,'old_shoulder_m':1.2,'curb_width_m':.18,'curb_top_above_landscape_m':.155,'remaining_nominal_shoulder_m':1.02,'rows':rows,'old_seams':seams,'road_paver_top':roadtests,'porches':porches,'access':access,'uv0':'U longitudinal 3D metres; V physical transverse/height metres; dedicated four-block 2.4m tile × .24m','source_road_report_sha256':hashlib.sha256((D/'manual_posad_stage2a_saved.json').read_bytes()).hexdigest(),'breaks':[],'note':'No crossing on this East interval authored; old V2 arch break outside x33. Preserve porch connections from outside curb and one terminal cap per side.'}
if mode=='preflight':
    proof['capsules']=caps_baseline();assert all(not t['baseline']['blocked'] for t in proof['capsules'] if 'owner' in t)
    assert not dirty() and snapshot()==before
    OUT.write_text(json.dumps(proof,indent=2),encoding='utf8');print('HOE C1 EAST CURB PREFLIGHT PASS',len(Q),len(porches),len(access))
else:
    if mode=='assemble':
        assert not BASELINE.exists()
        proof['capsules']=caps_baseline();assert all(not t['baseline']['blocked'] for t in proof['capsules'] if 'owner' in t)
        BASELINE.write_text(json.dumps({'snapshot':before,'proof':proof},indent=2),encoding='utf8')
    else:
        savedbase=json.loads(BASELINE.read_text(encoding='utf8'));assert savedbase['snapshot']==before
        proof=savedbase['proof']
    mat=u.load_asset(MAT);assert isinstance(mat,u.MaterialInterface),('dedicated curb material missing; run verified importer first',MAT)
    matproof=json.loads((R/'tools/art/w04/house_catalog_candidate/StreetLookdevCurb/UE_import_validation.json').read_text(encoding='utf8'));assert matproof['status'].startswith('IMPORT PASS') and matproof['material'].split('.',1)[0]==MAT
    def mesh_data():
        vertices=[];normals=[];uvs=[];tris=[]
        def face(ids,coords,tex,out):
            p=[coords[i] for i in ids];uv=[tex[i] for i in ids]
            A,B,C=p[:3];v=[(C[i]-A[i]) for i in range(3)];t=[(B[i]-A[i])for i in range(3)]
            n=[v[1]*t[2]-v[2]*t[1],v[2]*t[0]-v[0]*t[2],v[0]*t[1]-v[1]*t[0]]
            ln=math.sqrt(sum(x*x for x in n));assert ln>1e-7
            center=[sum(q[i]for q in p)/len(p) for i in range(3)]
            if sum((center[i]-out[i])*n[i] for i in range(3))<0:p.reverse();uv.reverse();n=[-v for v in n]
            n=[v/ln for v in n];start=len(vertices);vertices.extend([V(*(100*x for x in q))for q in p]);normals.extend([V(*n)]*len(p));uvs.extend([u.Vector2D(*q)for q in uv])
            tris.extend([u.IntVector(start,start+i,start+i+1) for i in range(1,len(p)-1)])
        for side in (-1,1):
            rr=proof['rows'][str(side)]
            for i,(A,B) in enumerate(zip(rr,rr[1:])):
                p=[A['inner'],B['inner'],B['outer'],A['outer']]
                p += [[x,y,z-.25] for x,y,z in p]
                q=[sum(v[j]for v in p)/8 for j in range(3)]
                ua,ub=A['u_m'],B['u_m'];top=[(ua,0.),(ub,0.),(ub,.18),(ua,.18)]*2
                inner=[(ua,.25),(ub,.25),(ub,.25),(ua,.25),(ua,0.),(ub,0.),(ub,0.),(ua,0.)]
                # Shared cross sections exactly, individual triangle normals
                # maintain hard edge, UV metric continuous over interior joins.
                for ids,tex in [((0,1,2),top),((0,2,3),top),((4,7,6),top),((4,6,5),top),((0,4,5),inner),((0,5,1),inner),((3,2,6),inner),((3,6,7),inner)]:
                    face(ids,p,tex,q)
                if i==len(rr)-2:
                    cap=[(0.,.25),(0.,.25),(.18,.25),(.18,.25),(0.,0.),(0.,0.),(.18,0.),(.18,0.)]
                    face((1,5,6),p,cap,q);face((1,6,2),p,cap,q)
        assert len(tris)==(len(Q)-1)*2*8+4
        dyn=u.new_object(u.DynamicMesh);buf=u.GeometryScriptSimpleMeshBuffers()
        S(buf,'vertices',vertices);S(buf,'normals',normals);S(buf,'uv0',uvs);S(buf,'triangles',tris);S(buf,'vertex_colors',[u.LinearColor(1,1,1,1)]*len(vertices))
        dyn.append_buffers_to_mesh(buf,0)
        return dyn,len(tris)
    if mode=='assemble':
        dyn,n=mesh_data();import dress_borpassazh_level as meshbase
        meshbase.MESH_DIR=ASSET.rsplit('/',1)[0];m=meshbase.write_static_mesh(ASSET.rsplit('/',1)[1],dyn,{'Curb':mat},['Curb'],'complex');assert m
        nan=meshed.get_nanite_settings(m);S(nan,'enabled',False);meshed.set_nanite_settings(m,nan,True);assert not G(meshed.get_nanite_settings(m),'enabled')
        meshed.remove_collisions(m);S(m,'lod_for_collision',0);S(G(m,'body_setup'),'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        with u.ScopedEditorTransaction('HOE C1 East curb one separate ribbon actor'):
            curb=sub.spawn_actor_from_class(u.StaticMeshActor,O,u.Rotator(yaw=YAW));assert curb;curb.set_actor_label(LABEL);curb.set_folder_path('C1 Rebuild/02A East Manual Quartet');S(curb,'tags',[TAG,'C1_Rebuild_Stage2A_20261229'])
            co=curb.get_component_by_class(u.StaticMeshComponent);co.set_static_mesh(m);co.set_mobility(u.ComponentMobility.STATIC);co.set_collision_profile_name('BlockAll');curb.set_actor_scale3d(V(1,1,1))
    else:
        curb,=curbs;co=curb.get_component_by_class(u.StaticMeshComponent);m=G(co,'static_mesh');n=(len(Q)-1)*2*8+4
    def validate():
        assert m and m.get_path_name().split('.',1)[0]==ASSET and G(co,'static_mesh')==m and co.get_material(0)==mat
        assert m.get_num_triangles(0)==n,(m.get_num_triangles(0),n)
        assert not G(meshed.get_nanite_settings(m),'enabled') and G(G(m,'body_setup'),'collision_trace_flag')==u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
        assert snapshot()==before and len(sub.get_all_level_actors())==len(orig)+1
        assert math.dist(local(curb.get_actor_location()),(0.,0.,0.))<.001 and abs(curb.get_actor_rotation().yaw-YAW)<.001 and math.dist((curb.get_actor_scale3d().x,curb.get_actor_scale3d().y,curb.get_actor_scale3d().z),(1.,1.,1.))<1e-8
        curb_probes=[];maxerr=0.
        for side in (-1,1):
            rr=proof['rows'][str(side)]
            for i,(a,b) in enumerate(zip(rr,rr[1:])):
                A,B,C,E=a['inner'],b['inner'],b['outer'],a['outer']
                # Exact two top triangle centroids; both real collision channels
                # and full scene must hit the independent curb, no occlusion.
                for tri in ((A,B,C),(A,C,E)):
                    x,y,z=[sum(v[k]for v in tri)/3 for k in range(3)]
                    for tc in (False,True):
                        h=only(x,y,curb,tc);assert h and h['actor']==LABEL and abs(h['z']-z)<.012,(side,i,tc,h,z)
                        maxerr=max(maxerr,abs(h['z']-z))
                    h=trace(x,y,[],z+.25,z-.25);assert h and h['actor']==LABEL and abs(h['z']-z)<.012,('occluded or gap',side,i,h,z)
                    curb_probes.append([side,i,x,y,z])
            # Actual adjacent old/new seam centre at x33, no cap overlap;
            # sample slightly either side and insist same top datum.
            for off in (2.43,2.49,2.55):
                a=only(32.999,12.4+side*off,oldf);b=only(33.001,12.4+side*off,curb)
                assert a and b and abs(a['z']-b['z'])<.015,('curb seam',side,off,a,b)
        for t in proof['road_paver_top']+proof['porches']:
            h=trace(*t['xy'],[],t.get('z',180.)+.25 if 'z' in t else 180.,t.get('z',-180.)-.25 if 'z' in t else -180.)
            old=t['baseline'];assert h and old and h['actor']==old['actor'] and abs(h['z']-old['z'])<.01,('prior road/paver/porch changed',t,h)
        caps=[]
        for t in proof['capsules']:
            r=capsule(t['a'],t['b']);assert r==t['baseline'],('new access/sidewalk obstruction',t,r)
            caps.append(r)
        return {'map':MAP,'mode':mode,'actor':LABEL,'asset':ASSET,'material':MAT,'prior_actors_exact':len(before),'new_actor_count':1,'triangles':n,'curb_top_centroid_probes':len(curb_probes),'max_top_error_cm':maxerr*100,'old_seam_probes':6,'road_paver_unchanged':len(proof['road_paver_top']),'porch_unchanged':len(proof['porches']),'access_and_shoulder_capsules_unchanged':len(caps),'baseline_blocked_capsules':sum(x['blocked']for x in caps),'saved':False}
    u.EditorPythonScripting.set_keep_python_script_alive(True);when=time.monotonic();handle=None;busy=False
    def tick(dt):
        global handle,busy
        if busy or time.monotonic()-when<3.:return
        busy=True;h=handle;handle=None;u.unregister_slate_post_tick_callback(h)
        try:
            result=validate()
            if mode=='assemble' and save:
                assert set(dirty())<={MAP,ASSET},('Unexpected dirty package',dirty())
                assert eal.save_loaded_asset(m,False) and level.save_current_level();result['saved']=True
            elif mode=='readback':assert not dirty()
            OUT.write_text(json.dumps(result,indent=2),encoding='utf8');print('HOE C1 EAST CURB',mode,'PASS',result)
        except Exception:
            print('HOE C1 EAST CURB FAIL NO FURTHER SAVE',traceback.format_exc())
            if mode=='assemble':sub.destroy_actor(curb)
        finally:u.EditorPythonScripting.set_keep_python_script_alive(False)
    handle=u.register_slate_post_tick_callback(tick)

