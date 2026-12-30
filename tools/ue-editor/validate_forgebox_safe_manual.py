'''Smoke-test the exact manual launcher; programmatic PIE Stop stands in for user stopping the session.'''
import unreal as u,time,runpy
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
runpy.run_path(r'E:\HOE_5\HOE_U\tools\ue-editor\start_forgebox_play_safe.py')
when=time.monotonic();handle=None

def stop(dt):
    global handle
    w=ue.get_game_world()
    if w and level.is_in_play_in_editor() and u.GameplayStatics.get_time_seconds(w)>4:
        h=u.GameplayStatics.get_player_pawn(w,0);assert h and h.get_class().get_name()=='HoeCharacter'
        print('HOE SAFE MANUAL SMOKE POSSESSED PASS',h.get_actor_location());u.unregister_slate_post_tick_callback(handle);handle=None;level.editor_request_end_play()
    elif time.monotonic()-when>45:
        u.log_error('HOE SAFE MANUAL SMOKE timeout');u.unregister_slate_post_tick_callback(handle);handle=None
        if level.is_in_play_in_editor():level.editor_request_end_play()
handle=u.register_slate_post_tick_callback(stop)
