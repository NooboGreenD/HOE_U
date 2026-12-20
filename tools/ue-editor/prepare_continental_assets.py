"""Build transport visual assets without spawning classes awaiting a full compile."""
import json
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import build_continental_rolling_stock as rolling
import build_kit_meshes as kit

rolling.build()
kit.build_map_material("MapEast")
material = u.EditorAssetLibrary.load_asset("/Game/HOE/Art/Kit/Materials/M_Kit_MapEast")
if not material:
    raise RuntimeError("M_Kit_MapEast was not created")
if not u.EditorAssetLibrary.save_loaded_asset(material, False):
    raise RuntimeError("M_Kit_MapEast was not saved")
report = {"status": "assets_saved", "rolling_stock_meshes": 8,
          "map_material": material.get_path_name(), "cpp_classes_ready": False}
path = Path(u.Paths.project_saved_dir()) / "HoeContinentalAssets.json"
path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
u.log("HOE_CONTINENTAL_ASSETS_SAVED")
