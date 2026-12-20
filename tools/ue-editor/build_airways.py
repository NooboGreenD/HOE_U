#!/usr/bin/env python3
"""Воздушный транспорт (docs/44): модели лайнера, мачт и жилолёта, мачты и лайнеры на Province_West.

Запуск при закрытом редакторе:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_airways.py" -RenderOffscreen -SCCProvider=None -unattended

HOE_STEP=meshes: только модели, HOE_MESHES="Mast,Flyer" выбирает по подстроке. HOE_STEP=map: только карта.
Места мачт, путь и расписание берутся из tools/world/airways.json, его проверяет tools/world/airways.py.
Акторы с тегом HoeAirways ставятся заново. Лес вокруг мачт расчищается в картах природы BM_*.
"""
import os
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import air_meshes as am  # noqa: E402
import build_kit_meshes as kit  # noqa: E402
import build_transport as bt  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402

TAG = "HoeAirways"
CLEAR = 2500.0              # вокруг мачты ничего не растёт, см


def log(text):
    unreal.log("[KIT] " + text)


def build_meshes():
    words = [w for w in os.environ.get("HOE_MESHES", "").split(",") if w]
    ready = bt.materials()
    old, base.MESH_DIR = base.MESH_DIR, kit.KIT + "/Meshes"
    try:
        for name, (fn, collision) in am.KIT.items():
            if words and not any(w in name for w in words):
                continue
            mesh = fn()
            lost = [s for s in mesh.parts if ready.get(s) is None]
            if lost:
                raise RuntimeError("%s: нет материала %s" % (name, lost))
            dyn, slots = base.to_dynamic(mesh)
            sm = base.write_static_mesh(name, dyn, ready, slots, collision)
            # По упрощённой запасной сетке движок считает столкновения: палубе и перилам нужна полная.
            sub = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
            nanite = sub.get_nanite_settings(sm)
            nanite.set_editor_property("fallback_target", unreal.NaniteFallbackTarget.PERCENT_TRIANGLES)
            nanite.set_editor_property("fallback_percent_triangles", 1.0)
            sub.set_nanite_settings(sm, nanite, True)
            base.set_simple_collision(sm, collision, mesh)
            base.eal.save_loaded_asset(sm, False)
            log("%s: %d треугольников" % (name, sum(len(p[3]) for p in mesh.parts.values())))
    finally:
        base.MESH_DIR = old


def build_map():
    import build_west_nature as nature
    # Validate all calls before opening a map or replacing even one mast.
    world_tools = os.path.join(os.path.dirname(HERE), "world")
    if world_tools not in sys.path:
        sys.path.insert(0, world_tools)
    from airways import load_service
    data = load_service()
    world = nature.open_map()
    customs = data["masts"]["customs"]
    for a in base.actors.get_all_level_actors():
        at = a.get_actor_location()
        mesh = a.static_mesh_component.static_mesh if isinstance(a, unreal.StaticMeshActor) else None
        if a.actor_has_tag(TAG):
            base.actors.destroy_actor(a)
        elif mesh and mesh.get_name() == "SM_West_AirMast":      # прежняя мачта острова, только вид
            log("убрана прежняя мачта (%.0f, %.0f)" % (at.x, at.y))
            base.actors.destroy_actor(a)
        elif mesh and max(abs(at.x - customs["x"]), abs(at.y - customs["y"])) < 2600:
            log("рядом с мачтой острова: %s %s (%.0f, %.0f)" % (a.get_actor_label(), mesh.get_name(), at.x - customs["x"], at.y - customs["y"]))
    looks = {"Larch": unreal.HoeMastLook.LARCH, "Granite": unreal.HoeMastLook.GRANITE, "White": unreal.HoeMastLook.WHITE, "Light": unreal.HoeMastLook.LIGHT, "Iron": unreal.HoeMastLook.IRON}
    forests = [base.eal.load_asset("%s/BM_%s" % (nature.DIR, n)) for n in ("West", "East", "Isles")]
    changed = set()
    for code, m in data["masts"].items():
        zs = []
        for dx in (-900, 0, 900):
            for dy in (-900, 0, 900):
                z = bt.ground(world, m["x"] + dx, m["y"] + dy)
                if z is not None:
                    zs.append(z)
        if zs and (max(zs) > m["z"] + 15 or min(zs) < m["z"] - 320):
            log("ВНИМАНИЕ: %s: земля %.0f..%.0f, порог мачты %.0f" % (m["title"], min(zs), max(zs), m["z"]))
        a = base.actors.spawn_actor_from_class(unreal.HoeAirMast, unreal.Vector(m["x"], m["y"], m["z"]), unreal.Rotator(roll=0, pitch=0, yaw=m["yaw"]))
        a.set_actor_label("AirMast_" + code)
        a.set_editor_property("tags", [TAG])
        a.set_editor_property("code", code)
        a.set_editor_property("title", m["title"])
        a.set_editor_property("look", looks[m["look"]])
        a.set_folder_path("Airways")
        for forest in forests:
            if forest.clear_around(unreal.Vector2D(m["x"], m["y"]), CLEAR):
                changed.add(forest)
        log("%s: (%.0f, %.0f, %.0f), земля %s" % (m["title"], m["x"], m["y"], m["z"], "%.0f..%.0f" % (min(zs), max(zs)) if zs else "не найдена"))
    for forest in changed:
        base.eal.save_loaded_asset(forest, False)
    for line in data["lines"]:
        keys = [unreal.Vector4(*k) for k in line["keys"]]
        for index, ship in enumerate(line["ships"]):
            x, y, z, yaw = line["keys"][720 * index]
            a = base.actors.spawn_actor_from_class(unreal.HoeAirship, unreal.Vector(x, y, z), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
            a.set_actor_label("Airship_" + "AB"[index] + "_" + line["stops"][0][0])
            a.set_editor_property("tags", [TAG])
            a.set_editor_property("ship_name", ship)
            a.set_editor_property("line_title", line["title"])
            a.set_editor_property("ship_index", index)
            a.set_editor_property("keys", keys)
            calls = []
            for code, start, end in line["stops"]:
                c = unreal.HoeAirCall()
                c.set_editor_property("mast", code)
                c.set_editor_property("from_minute", start)
                c.set_editor_property("to_minute", end)
                calls.append(c)
            a.set_editor_property("calls", calls)
            a.set_folder_path("Airways")
    nature.save()
    log("мачт %d, лайнеров %d" % (len(data["masts"]), sum(len(q["ships"]) for q in data["lines"])))


if __name__ == "__main__":
    step = os.environ.get("HOE_STEP", "")
    if step != "map":
        build_meshes()
    if step != "meshes":
        build_map()
