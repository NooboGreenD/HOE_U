"""Read-only visual attribution of two reported shimmer regions; future exclusive editor session only.
Temporarily toggles only one generated render component at a time on the new variation QA map.
Restores every original flag, never saves map or assets. Uses actual viewport images, not concept art.
"""
import unreal as u, os, time, math, traceback
assert os.environ.get('HOE_FORTRESS_VARIATION_QA_AUTHORIZED')=='1'
TEST='/Game/HOE/Maps/Forgebox_FortressVariationQA'
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and TEST in w.get_path_name() and not level.is_in_play_in_editor()
wall=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=='VariationQA_DetailedWall')
comps=[c for c in wall.get_components_by_class(u.StaticMeshComponent) if G(c,'static_mesh')]
name=lambda c:G(c,'static_mesh').get_name()
def instances(c):
    if isinstance(c,u.InstancedStaticMeshComponent):return [c.get_instance_transform(i,True) for i in range(c.get_instance_count())]
    return [c.get_world_transform()]

def samecenter(a,b):return (a.x-b.x)**2+(a.y-b.y)**2<25.
# Retain exact visibility for all temporarily changed components.
flags={c:bool(G(c,'visible')) for c in comps}
changed=set();views=[]
def reset():
    for c in list(changed):c.set_visibility(flags[c],False)
    changed.clear()
def shot(label,pos,aim,c=None):views.append((label,pos,aim,c))

def gatepoint(t,x,y,z):return t.transform_location(V(x/3.,y/(3500/1880),z/(2500/1200)))
# Actual map overview and a verified supported wall deck material view.
import json
from pathlib import Path
ledger=json.loads(Path(r'D:\HOEForgeboxBuilds\Forgebox_FortressShowcase_20261229\VariationQA_Geometry.json').read_text(encoding='utf-8'))
shot('00_VariationWide',V(26000,-28000,14000),V(26000,0,1200))
pts=ledger['floor_samples'];sample=min(pts,key=lambda r:abs(r['station_cm']-24000));p=V(*sample['position']);shot('01_WallDeckMaterial',p+V(0,-120,175),p+V(500,0,70))
gates=[(c,t) for c in comps if 'GatehouseFinalLanding' in name(c) for t in instances(c)];assert len(gates)==1
cgate,gt=gates[0]
parapets=[c for c in comps if 'Parapet610' in name(c) and isinstance(c,u.SplineMeshComponent)]
assert parapets

def endpoint_distance(c,p):
    t=c.get_world_transform();a=t.transform_location(c.get_start_position());b=t.transform_location(c.get_end_position())
    return min((a-p).length(),(b-p).length())
for side in (-1,1):
    seam=gatepoint(gt,0,side*1870,2300);adj=min(parapets,key=lambda c:endpoint_distance(c,seam));dist=endpoint_distance(adj,seam);assert dist<350,(side,dist)
    for rim in (-1,1):
        aim=gatepoint(gt,rim*350,side*1870,2450);pos=gatepoint(gt,0,side*1640,2530)
        k='Gate_%s_Rim_%s'%(side,rim)
        shot(k+'_Both',pos,aim);shot(k+'_GateHidden',pos,aim,cgate);shot(k+'_WallHidden',pos,aim,adj)
        print('HOE SHIMMER GATE REGION',k,'actual adjacent',adj.get_path_name(),'distance cm',dist,'gate',cgate.get_path_name())

roofs=[(c,t) for c in comps if 'ObservationRoof' in name(c) for t in instances(c)]
treads=[(c,t) for c in comps if 'CurvedTread4deg' in name(c) for t in instances(c)]
landings=[(c,t) for c in comps if 'RadialLanding' in name(c) or 'LandingGuardRoofEntry' in name(c) for t in instances(c)]
assert roofs and treads
for roof,rt in roofs:
    local=[(c,t) for c,t in treads if samecenter(t.translation,rt.translation)]
    if not local:continue
    tread,tt=max(local,key=lambda a:a[1].translation.z)
    if abs(tt.translation.z-rt.translation.z)>20:continue
    q=tt.transform_location(V(535,-18,0));pos=rt.translation+V(0,0,145)
    direction=q-rt.translation;direction.z=0;direction=direction/max(direction.length(),.001);right=V(-direction.y,direction.x,0)
    for side in (-1,1):
        aim=q+right*(side*70)+V(0,0,12);cam=pos+right*(side*120)
        key='TowerRoof_Rim_%s'%side
        shot(key+'_Both',cam,aim);shot(key+'_RoofHidden',cam,aim,roof);shot(key+'_TreadHidden',cam,aim,tread)
        guards=[(c,t) for c,t in landings if 'LandingGuardRoofEntry' in name(c) and samecenter(t.translation,rt.translation)]
        if guards:shot(key+'_RoofEntryGuardHidden',cam,aim,guards[0][0])
        print('HOE SHIMMER TOWER REGION',key,roof.get_path_name(),tread.get_path_name(),'roof Z',rt.translation.z,'tread Z',tt.translation.z)
    break
else:raise AssertionError('No verified tower roof/tread pair')

# Keep each image from its actual scene position. Temporal flicker requires human
# observation/pan as well; captures alone may miss it. Component toggle is evidence
# only if effect disappears/reappears, not just if geometry is hidden.
sub.set_selected_level_actors([]);u.EditorPythonScripting.set_keep_python_script_alive(True)
idx=0;phase=-1;when=time.monotonic();handle=None;busy=False

def tick(dt):
    global idx,phase,when,handle,busy
    if busy:return
    busy=True
    try:
        now=time.monotonic()
        if phase==-1 and now-when>10:phase=0
        if phase==0:
            reset();label,pos,aim,c=views[idx]
            if c is not None:c.set_visibility(False,False);changed.add(c)
            u.EditorLevelLibrary.set_level_viewport_camera_info(pos,u.MathLibrary.find_look_at_rotation(pos,aim));phase=1;when=now
        elif phase==1 and now-when>3:
            print('HOE SHIMMER ACTUAL SHOT',views[idx][0]);u.SystemLibrary.execute_console_command(w,'HighResShot 1');phase=2;when=now
        elif phase==2 and now-when>3:
            idx+=1
            if idx==len(views):
                reset();assert all(bool(G(c,'visible'))==v for c,v in flags.items())
                print('HOE SHIMMER CAPTURE COMPLETE',idx,'visibility restored, no save');u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
            else:phase=0
    except Exception:
        reset();print('HOE SHIMMER CAPTURE FAIL',traceback.format_exc());u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
    finally:busy=False
handle=u.register_slate_post_tick_callback(tick)

