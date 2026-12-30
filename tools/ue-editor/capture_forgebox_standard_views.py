'''Real editor viewport images, no map save or PIE, independent standard steam test only.'''
import unreal as u,time,traceback,shutil
from pathlib import Path
V=u.Vector
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem);sub=u.get_editor_subsystem(u.EditorActorSubsystem)
w=ue.get_editor_world();assert w and 'Forgebox_StandardSteamPlayTest' in w.get_path_name() and not level.is_in_play_in_editor()
shots=Path(r'E:\HOE_5\HOE_U\HOE\Saved\Screenshots\WindowsEditor');before=set(x.name for x in shots.glob('HighresScreenshot*.png'))|set(x.name for x in shots.glob('HighResScreenshot*.png'))
sub.set_selected_level_actors([])
lead=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=='Standard_Steam_232')
p=lead.get_actor_location()
views=[
 ('Locomotive_ThreeQuarter',p+V(1400,-1200,650),p+V(0,0,180),None),
 ('Locomotive_Cab',p+V(-880,-750,390),p+V(-560,0,230),None),
 ('Full_Consist',V(-10400,4500,10500),V(-10400,11000,150),None),
 ('Both_Families',V(-9500,-12500,30000),V(-6000,3000,0),None),
]
for family in ('DayCoach','CompartmentCoach','MailCoach'):
    a=next(x for x in sub.get_all_level_actors() if x.get_actor_label()=='Standard_Car_'+family)
    loc=a.get_actor_location()
    views.append((family+'_InteriorRoofOff',loc+V(0,-450,1450),loc+V(0,0,170),a))
    if family=='DayCoach':views.append((family+'_OpenDoor',loc+V(1050,650,290),loc+V(950,0,180),None))
    if family=='MailCoach':views.append((family+'_CargoDoor',loc+V(230,650,300),loc+V(230,0,180),None))
index=0;phase=0;mark=time.monotonic();handle=None;hidden=[]
def restore_visibility():
    global hidden
    for comp,state in hidden:comp.set_visibility(state,True)
    hidden=[]
u.EditorPythonScripting.set_keep_python_script_alive(True)
def newfiles():
 return {x.name for x in shots.glob('HighresScreenshot*.png')}|{x.name for x in shots.glob('HighResScreenshot*.png')}
def tick(dt):
 global index,phase,mark,handle,before
 try:
  now=time.monotonic()
  if phase==0:
   label,loc,aim,roof_actor=views[index]
   restore_visibility()
   if roof_actor is not None:
    for comp in roof_actor.get_components_by_class(u.StaticMeshComponent):
     mesh=comp.get_editor_property('static_mesh')
     if mesh and mesh.get_name().endswith('_Roof'):
      hidden.append((comp,comp.is_visible()));comp.set_visibility(False,True)
    assert hidden,label
   u.EditorLevelLibrary.set_level_viewport_camera_info(loc,u.MathLibrary.find_look_at_rotation(loc,aim))
   mark=now;phase=1
  elif phase==1 and now-mark>4.:
   u.SystemLibrary.execute_console_command(w,'HighResShot 1');phase=2;mark=now
  elif phase==2:
   fresh=newfiles()-before
   if len(fresh)==1 and now-mark>1.5:
    n=next(iter(fresh));src=shots/n;dest=shots/('Forgebox_27_Standard_'+views[index][0]+'_20261229.png')
    assert src.stat().st_size>10000;shutil.copy2(src,dest)
    print('HOE STANDARD VIEW',views[index][0],dest,dest.stat().st_size)
    before.add(n);index+=1;phase=0
    if index==len(views):
     restore_visibility();print('HOE STANDARD VIEW CAPTURE PASS, roofs restored; map not saved')
     u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
   elif now-mark>25:raise RuntimeError(('screenshot timeout',fresh))
 except Exception as e:
  restore_visibility();u.log_error('HOE STANDARD VIEW FAILURE '+repr(e)+' '+traceback.format_exc());u.unregister_slate_post_tick_callback(handle);u.EditorPythonScripting.set_keep_python_script_alive(False)
handle=u.register_slate_post_tick_callback(tick)
