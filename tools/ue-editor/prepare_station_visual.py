"""Load one repaired station and produce an external viewport capture pose."""
import json
import math
from pathlib import Path
import unreal as u

ROOT = Path(__file__).resolve().parents[2]
SAVED = ROOT / "HOE/Saved"
title = "Мостовой пол. на Ржавице"
value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
descs = value[1] if isinstance(value, tuple) else value
ids = [d.get_editor_property("guid") for d in descs
       if str(d.get_editor_property("native_class").get_name()) in
       ("HoeStationHub", "HoeRailNetwork", "Landscape", "LandscapeStreamingProxy")
       or str(d.get_editor_property("label")).startswith(("EastFill_Tunnel_", "EastFill_Portal_"))]
u.WorldPartitionBlueprintLibrary.load_actors(ids)
hubs = [a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
        if isinstance(a, u.HoeStationHub) and str(a.get_editor_property("station_title")) == title]
if len(hubs) != 1:
    raise RuntimeError("Expected one repaired station")
hub = hubs[0]
at = hub.get_actor_location()
yaw = hub.get_actor_rotation().yaw
c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
def world(x, y, z):
    return [at.x + x*c - y*s, at.y + x*s + y*c, at.z + z]
loc = world(-10500, 7000, 3600)
target = world(0, 0, 500)
d = [target[i] - loc[i] for i in range(3)]
report = {"station": title, "hub": [at.x, at.y, at.z], "yaw": yaw,
          "location": loc, "target": target,
          "rotation": [math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))),
                       math.degrees(math.atan2(d[1], d[0])), 0]}
(SAVED / "HoeStationVisualPose.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
