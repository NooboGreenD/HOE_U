import json
from pathlib import Path
import unreal as u

package = "/Game/__ExternalActors__/HOE/Maps/Province_Ashwood/6/FH/6OMB185BCQSAG9IJB4EJRA"
qualified = package + ".BP_SettlementController_C_UAID_2A074C010147C61D03_2077376318"
result = {}
for name, load in (("asset", lambda: u.EditorAssetLibrary.load_asset(package)), ("object", lambda: u.load_object(None, package)),
                   ("qualified", lambda: u.load_object(None, qualified))):
    try:
        obj = load()
        result[name] = {"object": str(obj), "class": obj.get_class().get_path_name() if obj else None,
                        "path": obj.get_path_name() if obj else None}
    except Exception as exc:
        result[name] = {"error": str(exc)}
path = Path(__file__).resolve().parents[2] / "HOE/Saved/HoeSettlementPackageProbe.json"
path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
