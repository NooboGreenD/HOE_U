import json
from pathlib import Path
import unreal as u

qualified = "/Game/__ExternalActors__/HOE/Maps/Province_Ashwood/6/FH/6OMB185BCQSAG9IJB4EJRA.BP_SettlementController_C_UAID_2A074C010147C61D03_2077376318"
obj = u.load_object(None, qualified)
if obj is None:
    raise RuntimeError("Saved HoeBPT settlement was not found")
obj.set_editor_property("bIsSpatiallyLoaded", False)
obj.modify()
saved = u.EditorLoadingAndSavingUtils.save_packages([obj.get_package()], False)
result = {"saved": bool(saved), "spatial": bool(obj.is_spatially_loaded), "package": obj.get_package().get_path_name()}
path = Path(__file__).resolve().parents[2] / "HOE/Saved/HoeSettlementSpatialFix.json"
path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
if not saved:
    raise RuntimeError("Could not save spatial-loading fix")
