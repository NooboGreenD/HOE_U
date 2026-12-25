"""Keep only the W06 exterior shells visible with their roof overlays in Province_West."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).parent))
from place_w06_basin import *
def pair():
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    pairs={k:'L1_'+k[len('W06_OldRoof_'):]for k in load('guild')['records'] if k.startswith('W06_OldRoof_')}
    before=dirty();names=set(pairs)|set(pairs.values())
    cur=current(names)
    check(cur,names,before)
    edits=[]
    for k,b in pairs.items():
        a=cur[b];r=cur[k]
        assert isinstance(a,u.StaticMeshActor)and r.actor_has_tag(tag),(k,b)
        assert math.dist(pos(a),pos(r))<1,(k,pos(a),pos(r))
        if a.get_editor_property('is_spatially_loaded')!=r.get_editor_property('is_spatially_loaded'):
            edits.append((a,r))
    for j in range(0,len(edits),15):
        pending=[]
        for a,r in edits[j:j+15]:
            a.modify()
            a.set_editor_property('is_spatially_loaded',r.get_editor_property('is_spatially_loaded'))
            pending.append(a)
        commit(pending,before)
        yield
    print('LINK_PAIRED',len(pairs),len(edits),dirty()-before)
    ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
    for name,p,r in [('harbour_quay',[-496820,986120,-1300],[-15,-68]),('harbour_sunset',[-500500,983570,-2290],[-14,-120])]:
        ed.set_level_viewport_camera_info(u.Vector(*p),u.Rotator(pitch=r[0],yaw=r[1]))
        start=time.monotonic()
        while time.monotonic()-start<5:yield
        u.SystemLibrary.execute_console_command(world,'HighResShot 1 filename='+str(src/(name+'.png')).replace(chr(92),'/'))
        start=time.monotonic()
        while time.monotonic()-start<2:yield
    print('LINK_FINISH')
install(pair)
