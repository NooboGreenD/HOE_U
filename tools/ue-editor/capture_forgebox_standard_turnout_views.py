'''Actual UE standard turnout editor views, transient preview poses, no map save.'''
import unreal as u,time,threading,traceback,shutil,hashlib
from pathlib import Path
V=u.Vector;G=lambda a,p:a.get_editor_property(p)
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem);w=ue.get_editor_world()
assert 'Forgebox_StandardTurnoutPlayTest' in w.get_path_name() and not level.is_in_play_in_editor()
turn=next(a for a in sub.get_all_level_actors() if a.get_class()==u.load_class(None,'/Script/HOEWorldBuilderRuntime.HOEStandardRailTurnout'));assert turn.is_measured_kit_aligned();p=turn.get_actor_location();old=G(turn,'preview_alpha')
mapfile=Path(r'E:\HOE_5\HOE_U\HOE\Content\HOE\Maps\Forgebox_StandardTurnoutPlayTest.umap');beforehash=hashlib.sha256(mapfile.read_bytes()).hexdigest()
shots=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Screenshots\WindowsEditor');sub.set_selected_level_actors([])
views=[
 ('Straight',0,p+V(1400,-1700,1800),p+V(1300,120,0)),
 ('Diverging',1,p+V(1400,-1700,1800),p+V(1300,120,0)),
 ('PointsLever',1,p+V(450,480,380),p+V(500,80,30)),
 ('Frog',1,p+V(2100,180,370),p+V(2125,75,25)),
 ('SidingOverview',1,p+V(5500,-2500,9500),p+V(5000,250,0)),
 ('BothRailFamilies',0,p+V(-6500,-9500,28000),p+V(-4500,-3500,0))]
index=0;phase=0;mark=time.monotonic();handle=None
files=lambda:{x.name for x in shots.glob('HighresScreenshot*.png')}|{x.name for x in shots.glob('HighResScreenshot*.png')}
before=files();u.EditorPythonScripting.set_keep_python_script_alive(True)
def restore():turn.set_editor_property('preview_alpha',old);turn.refresh_preview();assert hashlib.sha256(mapfile.read_bytes()).hexdigest()==beforehash

def tick(dt):
 global index,phase,mark,handle,before
 try:
  now=time.monotonic()
  if phase==0:
   label,alpha,loc,aim=views[index];turn.set_editor_property('preview_alpha',alpha);turn.refresh_preview();assert abs(G(turn,'visual_alpha')-alpha)<.01
   u.EditorLevelLibrary.set_level_viewport_camera_info(loc,u.MathLibrary.find_look_at_rotation(loc,aim));mark=now;phase=1
  elif phase==1 and now-mark>4.:
   u.SystemLibrary.execute_console_command(w,'HighResShot 1');phase=2;mark=now
  elif phase==2:
   fresh=files()-before
   if len(fresh)==1 and now-mark>1.5:
    n=next(iter(fresh));src=shots/n;dest=shots/('Forgebox_StandardTurnout_'+views[index][0]+'_20261229.png');assert src.stat().st_size>10000;shutil.copy2(src,dest)
    print('HOE STANDARD TURNOUT ACTUAL VIEW',views[index][0],dest,dest.stat().st_size);before.add(n);index+=1;phase=0
    if index==len(views):
     restore();print('HOE STANDARD TURNOUT CAPTURE PASS, map SHA unchanged and original preview restored');u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
   elif now-mark>25:raise RuntimeError(('screenshot timeout',fresh))
 except Exception as e:
  restore();u.log_error('HOE STANDARD TURNOUT CAPTURE FAILURE '+repr(e)+' '+traceback.format_exc());u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(tick)