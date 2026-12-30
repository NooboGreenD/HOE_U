"""Verify the native editor transaction without mixing with PIE lifetime."""
import unreal as u

def main():
    g=lambda a,p:a.get_editor_property(p)
    w=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world();assert w and "Forgebox_LocomotiveArtTest" in w.get_path_name()
    sub=u.get_editor_subsystem(u.EditorActorSubsystem);v=next(a for a in sub.get_all_level_actors() if a.get_actor_label()=="Forgebox_LocoArt_Lead")
    props=("visual","wheel_front","wheel_rear","rod_left","rod_right")
    def meshes():return [g(g(v,p),"static_mesh").get_name() for p in props]
    api=u.HOEForgeboxRailAuthoring.set_locomotive_art
    def apply(b):
        r=api(v,b);assert (r[0] if isinstance(r,tuple) else r is True or r==""),r
        assert all(m.startswith("SM_Loco07_PBR_" if b else "SM_Forgebox_Loco07_Preview_") for m in meshes())
    assert all(m.startswith("SM_Loco07_PBR_") for m in meshes())
    apply(False);apply(True)
    u.SystemLibrary.execute_console_command(w,"TRANSACTION UNDO");assert all(n.startswith("SM_Forgebox_Loco07_Preview_") for n in meshes()),meshes()
    u.SystemLibrary.execute_console_command(w,"TRANSACTION REDO");assert all(n.startswith("SM_Loco07_PBR_") for n in meshes()),meshes()
    print("HOE LOCO SWAP UNDO CLEAN PASS",meshes())
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).save_current_level()
main()
