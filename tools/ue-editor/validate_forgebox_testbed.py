"""Read-only live editor validation. Run only on Chernokorye_CityBuilding."""
import json
import unreal

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
if not world or "Chernokorye_CityBuilding" not in world.get_path_name():
    raise RuntimeError("Not the authorized Forgebox test level")
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
cls = unreal.load_class(None, "/Script/HOEWorldBuilderRuntime.HOEWorldSplineActor")
if not cls:
    raise RuntimeError("HOE-Forgebox runtime class missing")
report = []
routes = {}
issues = []

def get(actor, prop, fallback=None):
    try:
        return actor.get_editor_property(prop)
    except Exception:
        return fallback

for actor in actors:
    if actor.get_class().get_path_name() != cls.get_path_name():
        continue
    label = actor.get_actor_label()
    if not label.startswith("Forgebox_"):
        continue
    paths = actor.get_components_by_class(unreal.SplineComponent)
    if len(paths) != 1:
        issues.append(f"{label}: expected exactly one spline")
        continue
    path = paths[0]
    meshes = actor.get_components_by_class(unreal.SplineMeshComponent)
    instanced = actor.get_components_by_class(unreal.HierarchicalInstancedStaticMeshComponent)
    count = len(meshes) + sum(c.get_instance_count() for c in instanced)
    expected = get(actor, "generated_pieces", -1)
    generates = get(actor, "generate_geometry", True)
    route = str(get(actor, "route_id", "None"))
    section = int(get(actor, "section_index", 0))
    points = path.get_number_of_spline_points()
    length = path.get_spline_length()
    if count != expected:
        issues.append(f"{label}: generated component count {count} != {expected}")
    if not generates and count:
        issues.append(f"{label}: authoring master still has geometry")
    if generates and count == 0:
        issues.append(f"{label}: active section generated no geometry")
    if count > get(actor, "max_generated_pieces", 10000):
        issues.append(f"{label}: piece budget exceeded")
    if points < 2:
        issues.append(f"{label}: fewer than two spline points")
    if generates and route not in ("None", "") and points >= 2:
        start = path.get_location_at_spline_point(0, unreal.SplineCoordinateSpace.WORLD)
        end = path.get_location_at_spline_point(points-1, unreal.SplineCoordinateSpace.WORLD)
        routes.setdefault(route, []).append((section, label, start, end))
    report.append(dict(label=label, route=route, section=section, points=points,
                       length_cm=round(length, 2), components=count, expected=expected,
                       generation_status=str(get(actor, "generation_status", ""))))

for route, sections in routes.items():
    sections.sort(key=lambda x: x[0])
    if len(sections) != len({s[0] for s in sections}):
        issues.append(f"{route}: duplicate section indices")
    for a, b in zip(sections, sections[1:]):
        if b[0] == a[0] + 1 and (a[3] - b[2]).length() > 2.0:
            issues.append(f"{route}: {a[1]} and {b[1]} spline endpoints differ by more than 2cm")

print("HOE FORGEBOX VALIDATION", json.dumps(dict(actors=report, issues=issues), ensure_ascii=False))
if not report:
    raise RuntimeError("No tagged Forgebox test actors")
if issues:
    raise RuntimeError("Forgebox validation failed; inspect report")
print("HOE FORGEBOX VALIDATION PASS", len(report))

