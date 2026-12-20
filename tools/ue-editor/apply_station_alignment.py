"""Apply the offline-verified six-station rail alignment, without rebuilding engineering yet."""
import json
import math
import sys
from pathlib import Path
import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE)]
import build_east_fill as fill

REQUEST = SAVED / "HoeStationAlignmentRequest.json"
OUTPUT = SAVED / "HoeStationAlignmentApply.json"


def xyz(v):
    return [float(v.x), float(v.y), float(v.z)]


def same(line, source):
    return (line.get_editor_property("section") == source["section"] and
            line.get_editor_property("next_section") == source["next_section"] and
            str(line.get_editor_property("title")) == source["title"] and
            len(line.get_editor_property("points")) == len(source["points"]) and
            all(math.dist(xyz(a), b) < 0.01 for a, b in zip(line.get_editor_property("points"), source["points"])))


def main():
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    if not world or world.get_path_name().split(".")[0] != fill.MAP:
        raise RuntimeError("Open Province_West before station alignment")
    if u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world():
        raise RuntimeError("Stop PIE before station alignment")
    desc_value = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    descs = desc_value[1] if isinstance(desc_value, tuple) else desc_value
    u.WorldPartitionBlueprintLibrary.load_actors([d.get_editor_property("guid") for d in descs
        if str(d.get_editor_property("native_class").get_name()) == "HoeRailNetwork"])
    networks = [a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
                if isinstance(a, u.HoeRailNetwork) and a.get_actor_label() == "RailNetwork_West"]
    if len(networks) != 1:
        raise RuntimeError("Expected one RailNetwork_West")
    network = networks[0]
    actual = list(network.get_editor_property("lines"))
    old = json.loads((SAVED / "HoeEastFillReady.json").read_text(encoding="utf-8"))
    new = json.loads((SAVED / "HoeEastStationAlignedPlan.json").read_text(encoding="utf-8"))
    check = json.loads((SAVED / "HoeStationAlignmentPlan.json").read_text(encoding="utf-8"))
    validation = json.loads((SAVED / "HoeStationAlignmentValidation.json").read_text(encoding="utf-8"))
    if (check.get("status") != "planned_no_unreal_changes" or not check.get("all_grades_within_limit")
            or validation.get("status") != "passed" or validation.get("issues")
            or validation.get("changed_directed_records") != 12
            or validation.get("unchanged_directed_records") != 110):
        raise RuntimeError("The six-station plan has not passed its independent offline gate")
    if len(actual) != 188 or len(old["lines"]) != 122 or len(new["lines"]) != 122:
        raise RuntimeError("Unexpected network or alignment plan size")
    preserved = actual[:-122]
    current = actual[-122:]
    if any(not same(a, b) for a, b in zip(current, old["lines"])):
        raise RuntimeError("Rail paths differ from the repair baseline; refusing alignment")
    changed = [i for i, (a, b) in enumerate(zip(old["lines"], new["lines"])) if a["points"] != b["points"]]
    if len(changed) != 12:
        raise RuntimeError("Expected exactly six forward and six reverse paths")
    summary = {"status": "preflight_passed_no_changes", "network_records": 188,
               "changed_directed_records": len(changed), "changed_sections": [new["lines"][i]["section"] for i in changed],
               "stations": check["results"]}
    if not json.loads(REQUEST.read_text(encoding="utf-8")).get("allow_alignment") is True:
        OUTPUT.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({k: v for k, v in summary.items() if k != "stations"}, ensure_ascii=False))
        return
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if not levels.save_current_level():
        raise RuntimeError("Could not save the alignment recovery point")
    try:
        appended = []
        for source in new["lines"]:
            line = u.HoeRailLine()
            line.set_editor_property("title", source["title"])
            line.set_editor_property("section", source["section"])
            line.set_editor_property("next_section", source["next_section"])
            line.set_editor_property("points", [u.Vector(*p) for p in source["points"]])
            appended.append(line)
        network.modify()
        network.set_editor_property("lines", preserved + appended)
        if len(network.get_editor_property("lines")) != 188:
            raise RuntimeError("Network record count changed")
        if not levels.save_current_level():
            raise RuntimeError("Could not save aligned paths")
        if not u.EditorLoadingAndSavingUtils.save_packages([network.get_package()], False):
            raise RuntimeError("Could not explicitly save the aligned rail network package")
    except Exception as exc:
        REQUEST.write_text(json.dumps({"allow_alignment": False}, indent=2), encoding="utf-8")
        OUTPUT.write_text(json.dumps({"status": "failed_rolled_back", "error": repr(exc)}, ensure_ascii=False, indent=2), encoding="utf-8")
        levels.load_level(fill.MAP)
        raise
    REQUEST.write_text(json.dumps({"allow_alignment": False}, indent=2), encoding="utf-8")
    report = {"status": "saved_requires_engineering_and_timetable_rebuild", "network_records": 188,
              "changed_directed_records": len(changed), "changed_sections": summary["changed_sections"],
              "shared_route_endpoints_preserved": True,
              "engineering_status": "stale_until_changed_branches_rebuilt",
              "timetable_status": "stale_until_live_network_reaudited"}
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    u.log("HOE_STATION_ALIGNMENT " + json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
