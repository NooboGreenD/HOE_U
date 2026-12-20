#!/usr/bin/env python3
"""Read-only Eternal Train inventory in Unreal Editor; no PIE, build or save.

-ExecutePythonScript=<this script> -NullRHI -unattended -UserDir=<isolated path>
Optional HOE_ET_AUDIT names the new JSON in the checkout's HOE/Saved/Reports.
"""
import hashlib
import json
import math
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

import unreal as u

ROOT = Path(__file__).resolve().parents[2]
MAPS = ("Province_West", "Province_W05", "Province_Ashwood", "BorPassazh")
KIT = "/Game/HOE/Art/Kit/Meshes/"
COMMON = ("Locomotive", "Tender", "WheelDriver", "WheelPilot", "WheelBogie", "SideRod", "MainRod", "TrackSegment")
ROLE_ART = tuple(f"TrainCar_{i:02d}" for i in range(12)) + tuple(f"TrainIn_{i:02d}" for i in range(12))
PILOT_ART = ("E09LocalCoach", "E09LocalFlatcar")
TRAIN_RE = re.compile(r"(?:Hoe(?:Train|Rail|Station|DriverSeat|E09RailPilot)|EternalTrain|SM_Kit_(?:Locomotive|Tender|TrainCar|TrainIn|Wheel|E09Local|SideRod|MainRod))", re.I)


def vec(v):
    return v.x, v.y, v.z


def local_property(v, name):
    return v.get_editor_property(name)


def stamp(path):
    with path.open("rb") as f:
        return {"bytes": path.stat().st_size, "sha256": hashlib.file_digest(f, "sha256").hexdigest()}


def content_path(package):
    return ROOT / "HOE/Content" / (package.removeprefix("/Game/") + ".uasset")


def lens(pts):
    return [math.dist(a, b) for a, b in zip(pts, pts[1:])]


def radius(points, step):
    result = []
    for a, b, c in zip(points, points[step:], points[2*step:]):
        ab, bc, ac = math.dist(a[:2], b[:2]), math.dist(b[:2], c[:2]), math.dist(a[:2], c[:2])
        if min(ab, bc, ac) < 300.0:
            continue
        area2 = abs((b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]))
        if area2 > 1.0:
            result.append(ab*bc*ac/(2*area2)/100)
    return min(result, default=None)


def project(at, pts):
    """Closest projection along polyline in XY (not a USplineComponent test)."""
    best = None
    walked = 0
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        dx, dy, dz = (v-w for w, v in zip(a, b))
        xy = math.hypot(dx, dy)
        length = math.hypot(xy, dz)
        if xy > 1e-4:
            t = max(0., min(1., ((at[0]-a[0])*dx+(at[1]-a[1])*dy)/(xy*xy)))
            p = a[0]+t*dx, a[1]+t*dy, a[2]+t*dz
            dist = math.dist(at[:2], p[:2])
            if best is None or dist < best[0]:
                best = dist, p, (dx/xy, dy/xy), walked+t*length, i
        walked += length
    return best


def near_straight(pts, hit):
    """Contiguous points on this edge, inside +/-0.5 m XY and +/-1% grade at the dock."""
    _, p, (dx, dy), along, ix = hit
    out = []
    for run in (list(reversed(pts[:ix+1])), pts[ix+1:]):
        last = 0.
        for q in run:
            x, y, z = (v-w for w, v in zip(p, q))
            s = abs(x*dx+y*dy)
            if abs(x*dy-y*dx) > 50.0 or abs(z) > max(12.0, 0.01*s) or s < last:
                break
            last = s
        out.append(round(last/100, 2))
    return out


def lines_for(net):
    transform = net.get_actor_transform()
    out = []
    for idx, line in enumerate(local_property(net, "lines")):
        pts = [vec(u.MathLibrary.transform_location(transform, p)) for p in local_property(line, "points")]
        out.append({"index": idx,"section": local_property(line,"section"),"next": local_property(line,"next_section"),
                    "title": str(local_property(line,"title")),"points": pts})
    return out


def graph_metrics(lines, runtime_num_sections):
    # GetNextSection treats a serialized INDEX_NONE as the next sequential
    # section, wrapping to zero. This is used by the earlier standalone maps.
    def next_section(row):
        return (row["section"]+1) % runtime_num_sections if row["next"] == -1 else row["next"]

    starts = defaultdict(list)
    for row in lines:
        starts[row["section"]].append(row)
    summaries = []
    joins = []
    for row in lines:
        pts = row["points"]
        length = sum(lens(pts))
        r1, r3 = radius(pts, 1), radius(pts, 3)
        grades = [abs(a[2]-b[2])/d*100 for a,b in zip(pts,pts[1:]) if (d:=math.dist(a[:2],b[:2])) >= 1000]
        for next_row in starts.get(next_section(row), []):
            joins.append(math.dist(pts[-1], next_row["points"][0]))
        summaries.append({k: row[k] for k in ("index","section","next","title")} | {
            "runtime_next": next_section(row),"points": len(pts),"length_m": round(length/100,2),"min_xy_radius_adjacent_m": None if r1 is None else round(r1,2),
            "min_xy_radius_span6_m": None if r3 is None else round(r3,2),"max_abs_grade_percent_seg_ge_10m": round(max(grades,default=0),2)})
    def reach(reverse=False):
        if 0 not in starts:
            return []
        adj = defaultdict(set)
        for row in lines:
            a,b = row["section"],next_section(row)
            if reverse:
                a,b=b,a
            adj[a].add(b)
        todo, visited = [0], set()
        while todo:
            a=todo.pop()
            if a not in visited:
                visited.add(a)
                todo.extend(adj[a]-visited)
        return sorted(visited)
    return {"rows": len(lines),"sections": len(starts),"total_m_including_alternatives": round(sum(r["length_m"] for r in summaries),2),
            "max_saved_join_endpoint_cm": round(max(joins,default=0),3),"graph_sha256": hashlib.sha256(json.dumps(lines,ensure_ascii=False,separators=(",",":")).encode()).hexdigest(),
            "reachable_from_section_0": reach(), "can_return_to_section_0": reach(True),"lines":summaries}


def station_record(actor, lines):
    yaw = actor.get_actor_rotation().yaw
    dock = vec(u.MathLibrary.transform_location(actor.get_actor_transform(), u.Vector(-2000, 545, 0)))
    result = {"label": actor.get_actor_label(),"title": str(local_property(actor,"station_title")),
              "home": local_property(actor,"home_station"), "dock_cm": dock, "yaw_deg": yaw,
              "scale": vec(actor.get_actor_scale3d()),"package": actor.get_package().get_path_name(),
              "platform_model": str(local_property(actor,"platform_model")), "canopy_model": str(local_property(actor,"canopy_mesh"))}
    components = actor.get_components_by_class(u.BoxComponent)
    for component in components:
        if component.get_name() == "PlatformFloor":
            result["platform_collision_dims_m"] = [round(d/50,3) for d in vec(component.get_scaled_box_extent())]
            break
    hits = [(h,row) for row in lines if (h:=project(dock,row["points"])) is not None]
    if hits:
        hit, row = min(hits, key=lambda x:x[0][0])
        parallel = [h[0] for h, r in hits if r is not row and 100 < h[0] < 10000 and
                    abs(sum(x*y for x,y in zip(h[2],hit[2]))) >= .95 and abs(h[1][2]-hit[1][2]) < 250]
        result.update(nearest_index=row["index"], nearest_section=row["section"], centre_error_cm=round(hit[0],2),
                      grade_separation_cm=round(dock[2]-hit[1][2],2), straight_before_after_m=near_straight(row["points"],hit),
                      nearest_parallel_centreline_m=round(min(parallel)/100,2) if parallel else None)
    return result


def study_map(name):
    levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
    worlds = u.get_editor_subsystem(u.UnrealEditorSubsystem)
    editor = u.get_editor_subsystem(u.EditorActorSubsystem)
    path = "/Game/HOE/Maps/" + name
    world = worlds.get_editor_world()
    if not world or world.get_path_name().split(".")[0] != path:
        if not levels.load_level(path):
            raise RuntimeError("Could not open " + path)
        world = worlds.get_editor_world()
    wp = u.WorldPartitionBlueprintLibrary
    result = wp.get_actor_descs()
    descs = (result[1] if isinstance(result,tuple) else result) or []
    wanted = [d for d in descs if local_property(d,"native_class").get_name() in
              ("HoeRailNetwork","HoeStationHub","HoeTrainSegment","HoeE09RailPilot","HoeRailSwitch")]
    if wanted:
        wp.load_actors([local_property(d,"guid") for d in wanted])
    actors = editor.get_all_level_actors()
    nets = [a for a in actors if isinstance(a,u.HoeRailNetwork)]
    hubs = [a for a in actors if isinstance(a,u.HoeStationHub)]
    data = {"world": world.get_path_name(), "wp_actor_descriptors": len(descs),
            "saved_actor_types": dict(Counter(str(local_property(d,"native_class").get_name()) for d in wanted)),
            "saved_train_actors_loaded": [a.get_actor_label() for a in actors if isinstance(a,u.HoeTrainSegment)],
            "saved_e09_actors_loaded": [a.get_actor_label() for a in actors if isinstance(a,u.HoeE09RailPilot)]}
    if len(nets) > 1:
        raise RuntimeError(f"Ambiguous rail graph on {name}")
    lines = lines_for(nets[0]) if nets else []
    data["hubs"] = sorted((station_record(a,lines) for a in hubs),key=lambda x:x["label"])
    if nets:
        data["network"] = nets[0].get_actor_label()
        data["network_origin_cm"] = vec(nets[0].get_actor_location())
        data["network_package"] = nets[0].get_package().get_path_name()
        data["cruise_speed_cm_per_s"] = local_property(nets[0],"cruise_speed_cm")
        data["west_graph"] = graph_metrics([r for r in lines if r["section"] < 200], max((r["section"] for r in lines), default=-1)+1)
        data["e09_rows"] = sum(r["section"] >= 200 for r in lines)
    u.log(f"[ET-AUDIT] {name}: {len(nets)} networks, {len(hubs)} hubs, {len(lines)} lines")
    return data


def assets_report():
    asset_lib = u.EditorAssetLibrary
    mesh_editor = u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    registry = u.AssetRegistryHelpers.get_asset_registry()
    registry.wait_for_completion()
    bps = registry.get_assets_by_class(u.TopLevelAssetPath("/Script/Engine", "Blueprint"), True)
    matched = []
    options = u.AssetRegistryDependencyOptions(include_hard_package_references=True, include_soft_package_references=True,
                                                include_searchable_names=False, include_soft_management_references=False,
                                                include_hard_management_references=False)
    names = {str(bp.package_name) for bp in bps}
    mesh_names = COMMON + ROLE_ART + PILOT_ART
    seen_refs = set()
    for n in mesh_names:
        package = KIT + "SM_Kit_" + n
        refs = registry.get_referencers(package, options) or []
        seen_refs.update(str(r) for r in refs if str(r) in names)
    for bp in bps:
        package = str(bp.package_name)
        native = bp.get_tag_value("NativeParentClass") or ""
        parent = bp.get_tag_value("ParentClass") or ""
        if TRAIN_RE.search(" ".join((package,str(native),str(parent)))) or package in seen_refs:
            matched.append({"package":package,"native_parent":str(native),"parent":str(parent),"kit_reference":package in seen_refs})
    meshes = {}
    for n in mesh_names:
        package = KIT + "SM_Kit_" + n
        mesh = asset_lib.load_asset(package)
        if not mesh:
            meshes[n] = {"missing": True}
            continue
        box = mesh.get_bounding_box()
        lo,hi = vec(local_property(box,"min")),vec(local_property(box,"max"))
        meshes[n] = {"dims_m": [round((b-a)/100,3) for a,b in zip(lo,hi)], "local_bounds_cm": [lo,hi],
                     "nanite": local_property(mesh_editor.get_nanite_settings(mesh),"enabled"), "lod_count":mesh.get_num_lods(),
                     "material_slots": mesh_editor.get_number_materials(mesh), **stamp(content_path(package))}
    return {"blueprint_assets_scanned_registry":len(bps), "blueprint_name_parent_or_kit_refs":sorted(matched,key=lambda x:x["package"]), "mesh_packages":meshes}


def run():
    name = os.environ.get("HOE_ET_AUDIT", "eternal_train_audit_20261210.json")
    if Path(name).name != name or not name.endswith(".json"):
        raise ValueError("Set a report basename, not a path")
    report = ROOT/"HOE/Saved/Reports"/name
    if report.exists():
        raise FileExistsError(report)
    result = {"status":"FAIL", "mode":"Unreal Editor dry inventory (NullRHI, no PIE, no saves)", "engine":u.SystemLibrary.get_engine_version(), "maps":{}}
    try:
        for name in MAPS:
            result["maps"][name] = study_map(name)
        result.update(assets_report())
        if not result["maps"]["Province_West"].get("west_graph") or result["mesh_packages"]["Locomotive"].get("missing"):
            raise RuntimeError("Production rail graph or shared locomotive was not verified")
        result["status"]="PASS"
    except Exception as err:
        result["error"] = repr(err)
        u.log_error("[ET-AUDIT] " + repr(err))
        raise
    finally:
        with report.open("x",encoding="utf-8") as f:
            json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
        u.log("[ET-AUDIT] " + result["status"] + ": " + str(report))


if __name__ == "__main__":
    run()
