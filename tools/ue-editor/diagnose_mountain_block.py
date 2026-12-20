import json, math
from pathlib import Path
import unreal as u
server = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
client = u.find_object(None, server.get_path_name().replace("UEDPIE_0_", "UEDPIE_1_", 1)) if server else None
pawn = u.GameplayStatics.get_player_character(client, 0) if client else None
if pawn:
    pos = pawn.get_actor_location()
    yaw_value = pawn.get_actor_rotation().yaw
else:
    client = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    latest = Path("E:/HOE_5/HOE_U/HOE/Saved/HoeMountainWalk_EF_E01B.json")
    previous = json.loads(latest.read_text(encoding="utf-8")) if latest.exists() else {}
    at = previous.get("actual_end_cm", [6764266.052365655, -3844239.314897012, 61669.860468270024])
    pos = u.Vector(*at)
    yaw_value = previous.get("samples", [{}])[-1].get("control_yaw", -63.2982063293457)
yaw = math.radians(yaw_value)
forward = u.Vector(math.cos(yaw), math.sin(yaw), 0)
rows = []
for dz in (-80, -40, 0, 40, 80, 120, 160):
    start = u.Vector(pos.x, pos.y, pos.z + dz)
    end = start + forward * 300.0
    hit = u.SystemLibrary.line_trace_single(client, start, end, u.TraceTypeQuery.ECC_VISIBILITY, False, [], u.DrawDebugTrace.NONE, True)
    row = {"offset_z": dz, "hit": bool(hit)}
    if hit:
        d = hit.to_dict()
        point = d["impact_point"]
        actor, component = d["hit_actor"], d["hit_component"]
        row.update(actor=actor.get_actor_label() if actor else None,
                   component=component.get_name() if component else None,
                   point=[point.x, point.y, point.z], distance=d["distance"])
    rows.append(row)
report = {"position": [pos.x,pos.y,pos.z], "yaw": yaw_value, "traces": rows}
Path("E:/HOE_5/HOE_U/HOE/Saved/HoeMountainBlock.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False))
