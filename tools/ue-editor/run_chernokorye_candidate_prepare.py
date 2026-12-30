import unreal as u, os, runpy, traceback,json
from pathlib import Path
assert os.environ.get("HOE_CHERNOKORYE_REBUILD_AUTHORIZE")=="1"
R=Path(r"E:/HOE_5/HOE_U/tools/ue-editor")
D=Path(r"D:/HOEForgeboxBuilds/Chernokorye_BeforeRebuild_20261229")
ue=u.get_editor_subsystem(u.UnrealEditorSubsystem);level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert not level.is_in_play_in_editor()
assert ue.get_editor_world().get_name()=="Chernokorye_CityBuilding"
errors=[];done=[]
def execute(p):
 try:runpy.run_path(str(p),run_name="__main__");done.append(str(p));return True
 except Exception:
  errors.append({"file":str(p),"trace":traceback.format_exc()});u.log_error(errors[-1]["trace"]);return False
if execute(R/"prepare_chernokorye_rebuild_candidate.py"):
 assert ue.get_editor_world().get_name()=="Chernokorye_RebuildCandidate"
 execute(Path(r"E:/HOE_5/HOE_U/tools/art/w04/house_catalog_candidate/DenseRowKit/import_dense_row_pilot_ue.py"))
 # Height pilot only on candidate at exact matching actual surveyed points, no save or retained preview.
 os.environ["HOE_CHERNOKORYE_WALL_PILOT_AUTHORIZED"]="1"
 os.environ["HOE_CHERNOKORYE_WALL_PILOT_MAP"]="/Game/HOE/Maps/Chernokorye_RebuildCandidate"
 os.environ["HOE_CHERNOKORYE_WALL_PILOT_REPORT"]=str(D/"wall_height_pilot.json")
 os.environ["HOE_CHERNOKORYE_WALL_PILOT_CAPTURE"]="0"
 execute(R/"prepare_chernokorye_fortress_height_pilot.py")
save=u.EditorLoadingAndSavingUtils
dirty=[p.get_path_name() for p in list(save.get_dirty_map_packages())+list(save.get_dirty_content_packages())]
(D/"manual_candidate_prepare_result.json").write_text(json.dumps({"done":done,"errors":errors,"dirty":dirty,"map":ue.get_editor_world().get_path_name()},ensure_ascii=False,indent=2),encoding="utf-8")
print("CHERNOKORYE_CANDIDATE_PREPARE_RESULT",len(done),len(errors),dirty)
