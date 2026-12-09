#!/usr/bin/env python3
"""Личный транспорт (docs/43): модели ездового и прокатные дворы у всех станций Province_West.

Запуск при закрытом редакторе:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_transport.py" -RenderOffscreen -SCCProvider=None -unattended

HOE_STEP=meshes: только модели, HOE_MESHES="Horse,Yard" выбирает по подстроке. HOE_STEP=map: только дворы на карте.
Место двора считает settlements.rent_yard по плану станции. Дворы с тегом HoeRentYard ставятся заново, остальное на карте не меняется.
"""
import math
import os
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import build_kit_meshes as kit  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402
import transport_meshes as tm  # noqa: E402

TAG = "HoeRentYard"
# Что держат на станции (docs/22 §7): олени в тайге и бору, лошади везде, кроме болот, коляски на больших станциях и в порту.
OFFERS = {
    "home": "horse stag motor", "west": "horse stag", "south": "horse stag", "north_east": "horse stag motor", "border_west": "horse stag motor", "border_east": "horse stag",
    "ford": "horse motor", "harbour": "horse motor", "meadow": "horse motor", "castle": "horse stag motor", "posad": "horse motor",
    "pristan": "horse motor", "shlyuz": "horse motor", "strelka": "horse motor", "most": "horse motor",
}


def log(text):
    unreal.log("[MOUNT] " + text)


def materials():
    """Готовые материалы не пересохраняются, создаются только недостающие."""
    out = {s: base.eal.load_asset("%s/%s" % (base.MAT_DIR, v[0])) for s, v in base.SURFACES.items()}
    out.update({s: base.eal.load_asset("%s/Materials/%s" % (kit.KIT, v[0])) for s, v in kit.SURFACES.items()})
    parent, tools = base.eal.load_asset(base.MAT_DIR + "/M_Ashwood_Surface"), unreal.AssetToolsHelpers.get_asset_tools()
    for slot, (name, rgb, rough, metal, glow) in tm.SURFACES.items():
        path = "%s/Materials/%s" % (kit.KIT, name)
        mi = base.eal.load_asset(path) if base.eal.does_asset_exist(path) else tools.create_asset(
            name, kit.KIT + "/Materials", unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        base.mel.set_material_instance_parent(mi, parent)
        base.mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
        for key, value in (("Roughness", rough), ("Metallic", metal), ("EmissiveStrength", glow)):
            base.mel.set_material_instance_scalar_parameter_value(mi, key, value)
        base.mel.update_material_instance(mi)
        base.eal.save_loaded_asset(mi, False)
        out[slot] = mi
    return out


def build_meshes():
    words = [w for w in os.environ.get("HOE_MESHES", "").split(",") if w]
    ready = materials()
    old, base.MESH_DIR = base.MESH_DIR, kit.KIT + "/Meshes"
    try:
        for name, (fn, collision) in tm.KIT.items():
            if words and not any(w in name for w in words):
                continue
            mesh = fn()
            dyn, slots = base.to_dynamic(mesh)
            sm = base.write_static_mesh(name, dyn, ready, slots, collision)
            base.set_simple_collision(sm, collision, mesh)
            base.eal.save_loaded_asset(sm, False)
            log("%s: %d треугольников" % (name, sum(len(p[3]) for p in mesh.parts.values())))
    finally:
        base.MESH_DIR = old


def station_plans():
    """Планы станций обеих частей карты: (имя станции, план)."""
    import east_settlements as es
    import settlements as st
    import west_settlements as ws
    hubs = {a.get_actor_label().replace("Station_", ""): a for a in base.actors.get_all_level_actors() if isinstance(a, unreal.HoeStationHub)}

    def new(name, code, kind, rank, seed):
        a = hubs[name]
        at = a.get_actor_location()
        return st.Plan(code, name, kind, rank, seed).place((at.x, at.y), math.radians(a.get_actor_rotation().yaw), -1)
    for k, (name, (code, yards, trade)) in enumerate(ws.STATIONS.items()):
        p, style = new(name, code, "station" if yards else "halt", 2 if yards else 0, 500 + k), ws.STYLE.get(name, name)
        yield name, st.station(p, yards, trade, style) if yards else st.halt(p, style)
    # Двудворье: номер и число дворов те же, что в west_settlements.build.
    import province_w05 as w05
    for k, (code, _, _, houses, _) in enumerate(w05.SETTLEMENTS):
        if code == "S3":
            yield "north_east", st.station(new("north_east", code, "station", 2, 520 + k), max(5, houses * 2), "tar", "north_east")
    for k, (name, (code, yards)) in enumerate(es.STATIONS.items()):
        p = new(name, code, "station" if yards else "halt", 2 if yards else 0, 1210 + k)
        yield name, es.dress(st.station(p, yards, "depot", name) if yards else st.halt(p, name))


def ground(world, x, y):
    """Земля под точкой: первый ландшафт на отвесном луче."""
    hits = unreal.SystemLibrary.line_trace_multi(world, unreal.Vector(x, y, 400000), unreal.Vector(x, y, -100000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [],
                                                 unreal.DrawDebugTrace.NONE, True)
    for h in hits or []:
        if isinstance(h.to_tuple()[9], unreal.LandscapeProxy):
            return h.to_tuple()[4].z
    return None


def build_map():
    import build_west_nature as nature
    import settlements as st
    world = nature.open_map()
    for a in base.actors.get_all_level_actors():
        if a.actor_has_tag(TAG):
            base.actors.destroy_actor(a)
    kinds = {"horse": unreal.HoeMountKind.HORSE, "stag": unreal.HoeMountKind.STAG, "motor": unreal.HoeMountKind.MOTOR}
    biome = base.eal.load_asset(nature.MAP_ASSET)
    count = 0
    for name, plan in station_plans():
        spot = st.rent_yard(plan)
        if spot is None:
            raise RuntimeError("у станции %s нет места для проката" % name)
        u, v, yaw = spot
        x, y = plan.to_ue(u, v)
        turn = plan.yaw(yaw)
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        zs = []
        for dx in (-310, 0, 300, 700):
            for dy in (-600, 0, 600):
                px, py = x + dx * c - dy * s, y + dx * s + dy * c
                z = ground(world, px, py)
                zs.append(biome.get_ground_z(px, py) if z is None else z)
        if max(zs) - min(zs) > 60:
            log("ВНИМАНИЕ: у станции %s перепад земли %.0f см" % (name, max(zs) - min(zs)))
        # Начало актора у стойки смотрителя.
        ox, oy = tm.COUNTER
        a = base.actors.spawn_actor_from_class(unreal.HoeRentYard, unreal.Vector(x + ox * c - oy * s, y + ox * s + oy * c, max(zs[:9])), unreal.Rotator(roll=0, pitch=0, yaw=turn))
        a.set_actor_label("RentYard_" + name)
        a.set_editor_property("tags", [TAG])
        a.set_editor_property("offers", [kinds[k] for k in OFFERS[name].split()])
        a.set_folder_path("Stations")
        count += 1
        log("%s: план (%.0f, %.0f) %.0f, карта (%.0f, %.0f, %.0f), перепад %.0f" % (name, u, v, yaw, x, y, max(zs[:9]), max(zs) - min(zs)))
    nature.save()
    log("прокатных дворов %d" % count)


if __name__ == "__main__":
    step = os.environ.get("HOE_STEP", "")
    if step != "map":
        build_meshes()
    if step != "meshes":
        build_map()
