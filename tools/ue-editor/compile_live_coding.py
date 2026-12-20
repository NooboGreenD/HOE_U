"""Ask the running editor's Live Coding module to compile current source edits."""
import unreal as u

world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
if world is None or u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
    raise RuntimeError("Open the editor world and stop PIE before Live Coding")
u.SystemLibrary.execute_console_command(world, "LiveCoding.Compile", None)
print("LiveCoding.Compile requested")
u.log("HOE_EAST_COMPILE_REQUESTED")
