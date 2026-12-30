"""Future candidate-only roof support proof. No save, no removals.
On the independent VariationQA map, prove exact last tread top is supported by roof
collision alone with all curved treads disabled; restore all collision flags and retest.
"""
import unreal as u, os, math, time, json, traceback
from pathlib import Path
assert os.environ.get('HOE_FORTRESS_VARIATION_QA_AUTHORIZED')=='1'
TEST='/Game/HOE/Maps/Forgebox_FortressVariationQA'
OUT=Path(r'D:\HOEForgeboxBuilds\Forgebox_FortressShowcase_20261229\VariationQA_RoofOnlySupport.json');assert not OUT.exists()
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
wall=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=='VariationQA_DetailedWall')
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
comps=[c for c in wall.get_components_by_class(u.InstancedStaticMeshComponent) if G(c,'static_mesh')]
name=lambda c:G(c,'static_mesh').get_name()
roofs=[c for c in comps if name(c)=='SM_Fortress_Tower_ObservationRoof_Detailed'];treads=[c for c in comps if name(c)=='SM_Fortress_Tower_CurvedTread4deg_StairStoneCandidate']
assert len(roofs)==len(treads)==1
roof,tread=roofs[0],treads[0];flags={tread:tread.get_collision_enabled()};assert flags[tread]!=u.CollisionEnabled.NO_COLLISION
R=[roof.get_instance_transform(i,True) for i in range(roof.get_instance_count())]
T=[tread.get_instance_transform(i,True) for i in range(tread.get_instance_count())]
assert len(R)==8 and len(T)==2140
rows=[]
for i,r in enumerate(R):
    z=r.translation.z;ids=[j for j,t in enumerate(T) if (t.translation.x-r.translation.x)**2+(t.translation.y-r.translation.y)**2<.05**2 and abs(t.translation.z-z)<.05]
    assert len(ids)==1,(i,ids)
    t=T[ids[0]];assert (t.translation-r.translation).length()<.05
    # Verify measured wedge relative to roof, not "all last" by order alone.
    a=r.inverse_transform_location(t.transform_location(V(500,-17.5,0)));ang=math.degrees(math.atan2(a.y,a.x));assert abs(ang+16.)<.1,(i,ang)
    samples=[]
    for rad in (455.,535.,620.):
        for deg in (-17.5,-16.,-14.5):
            p=r.transform_location(V(rad*math.cos(math.radians(deg)),rad*math.sin(math.radians(deg)),0));samples.append(p)
    opening=r.transform_location(V(0,-535,0))
    rows.append({'roof_index':i,'tread_index':ids[0],'roof_z':z,'samples':samples,'opening':opening})

ignore=[a for a in sub.get_all_level_actors() if a!=wall]
def hit(p,q):
    r=u.SystemLibrary.line_trace_single(w,p,q,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,u.DrawDebugTrace.NONE,True)
    h=r[1] if isinstance(r,tuple) else r
    if not h:return None
    a=h.to_tuple();return a if a[0] else None

def names(h):
    # FHitResult native break layout: impact point index5, component index10, item index13.
    # Do not accept a missing component identity as roof support proof.
    c=h[10];return c.get_name() if c and hasattr(c,'get_name') else str(c),h[13]

def sample(kind,only_roof=False):
    out=[]
    for row in rows:
        for p in row['samples']:
            h=hit(p+V(0,0,20),p-V(0,0,20));assert h,(kind,row['roof_index'],p)
            n,item=names(h);err=abs(h[5].z-p.z);assert err<.2,(kind,row['roof_index'],p,n,item,err)
            if only_roof:assert n==roof.get_name() and item==row['roof_index'],(kind,row['roof_index'],n,item)
            out.append((row['roof_index'],row['tread_index'],[p.x,p.y,p.z],n,item,err))
        if only_roof:
            p=row['opening'];assert hit(p+V(0,0,50),p-V(0,0,50)) is None,(row['roof_index'],'roof hatch filled')
    print('HOE ROOF SUPPORT',kind,len(out),'max error',max(x[-1] for x in out))
    return out

phase=0;when=time.monotonic();handle=None;busy=False;data={}
u.EditorPythonScripting.set_keep_python_script_alive(True)
def restore():
    for c,f in flags.items():c.set_collision_enabled(f)

def tick(dt):
    global phase,when,handle,busy
    if busy or time.monotonic()-when<2.:return
    busy=True
    try:
        if phase==0:
            data['baseline']=sample('baseline');tread.set_collision_enabled(u.CollisionEnabled.NO_COLLISION);assert tread.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION;phase=1;when=time.monotonic()
        elif phase==1:
            data['roof_only']=sample('roof-only',True);restore();phase=2;when=time.monotonic()
        elif phase==2:
            assert tread.get_collision_enabled()==flags[tread]
            data['restored']=sample('restored');assert data['baseline']==data['restored'],'collision restoration differs'
            assert not OUT.exists();OUT.write_text(json.dumps(data,indent=2));print('HOE ROOF SUPPORT PASS all collision flags restored, no save',str(OUT))
            u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
    except Exception:
        restore();print('HOE ROOF SUPPORT FAIL restored/no save',traceback.format_exc());u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(tick)
