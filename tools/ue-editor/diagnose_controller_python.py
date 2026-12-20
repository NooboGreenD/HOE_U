import json
from pathlib import Path
import unreal as u

actors = u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
rail = next(a for a in actors if a.get_actor_label() == "HoeBPT_Rail")
native = getattr(u, "HoeRailPathController", None)
result = {
    "actor_class": rail.get_class().get_path_name(),
    "actor_methods": [n for n in dir(rail) if any(k in n.lower() for k in ("preview", "apply", "network", "call", "function", "invoke"))],
    "object_methods": [n for n in dir(u.Object) if any(k in n.lower() for k in ("call", "function", "invoke"))],
    "transform_methods": [n for n in dir(u.Transform) if any(k in n.lower() for k in ("transform", "location", "position"))],
    "math_transform_methods": [n for n in dir(u.MathLibrary) if "transform" in n.lower()],
    "spatial_methods": [n for n in dir(rail) if "spatial" in n.lower()],
    "native_class": str(native),
    "native_methods": [n for n in dir(native) if any(k in n.lower() for k in ("preview", "apply", "network"))] if native else [],
}
try:
    result["spatial_before"] = bool(rail.is_spatially_loaded)
    rail.set_editor_property("bIsSpatiallyLoaded", False)
    result["spatial_after"] = bool(rail.is_spatially_loaded)
except Exception as exc:
    result["spatial_set_error"] = str(exc)
for owner_name, owner in (("actor", rail), ("native", native)):
    if owner is None:
        continue
    for name in ("build_preview", "buildPreview", "BuildPreview"):
        method = getattr(owner, name, None)
        if method is None:
            continue
        try:
            value = method() if owner_name == "actor" else method(rail)
            result[owner_name + "." + name] = {"success": True, "value": str(value)}
        except Exception as exc:
            result[owner_name + "." + name] = {"success": False, "error": str(exc)}
path = Path(__file__).resolve().parents[2] / "HOE/Saved/HoeControllerPythonDiagnostic.json"
path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(result, ensure_ascii=False))
