#!/usr/bin/env python3
"""Окрестности Бор-Пассажа: межевые вехи заданий и места зверей. Раньше их создавала сама станция (AHoeStationHub).

Запуск при закрытом редакторе:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../place_station_surroundings.py" -RenderOffscreen -SCCProvider=None -unattended

HOE_MAP=west: Province_West, вехи у печей, у капища и в лесу за путями. HOE_MAP=bor: прототип BorPassazh, места прежние,
вдобавок его кольцо путей становится обычной сетью AHoeRailNetwork. Без HOE_MAP обе карты.
Акторы с тегом HoeStationSurroundings ставятся заново, остальное на карте не меняется.
"""
import math
import os
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "world")]
import build_transport as bt  # noqa: E402
import dress_borpassazh_level as base  # noqa: E402

TAG = "HoeStationSurroundings"
BEACONS = {     # код места для заданий: название, что хранит металл
    "ShardWoods": ("Веха «Лес Осколков»", "Обшивка Ковчега поёт на низкой ноте — сто лет назад здесь осел первый осколок"),
    "PitchKiln": ("Веха «Смолокуренная вырубка»", "В зарубках рельса застыла тёплая живица и клеймо третьей смены жестянщиков"),
    "ShrineLake": ("Веха «Капище-озеро»", "Металл влажный и зеркальный: со дна поднимается тихий звон старого капища"),
}
BEASTS = {"Stag": unreal.HoeBrassStagEnemy, "Burrower": unreal.HoeBurrowerEnemy, "Bear": unreal.HoeMycoBearEnemy, "Pilgrim": unreal.HoeEchoPilgrim}
# Кольцо прототипа в осях станции: 900 м, радиус дуг не меньше 66 м. Те же точки в мировых осях держит RAIL в dress_borpassazh_level.py.
RING = [(-7625, 545), (-4813, 545), (-2000, 545), (813, 545), (3625, 545), (6438, 545), (9217, 896), (11734, 2123), (13715, 4102), (14946, 6617), (15300, 9395),
        (15026, 12184), (13885, 14741), (11975, 16788), (9503, 18104), (6738, 18545), (3925, 18545), (1113, 18545), (-1700, 18545), (-4513, 18545), (-7325, 18545),
        (-10138, 18545), (-12917, 18194), (-15434, 16967), (-17415, 14988), (-18646, 12473), (-19000, 9695), (-18726, 6906), (-17585, 4349), (-15675, 2302),
        (-13203, 986), (-10438, 545)]


def log(text):
    unreal.log("[SETTLE] " + text)


def put(cls, label, at, yaw=0.0, folder="Stations", **props):
    a = base.actors.spawn_actor_from_class(cls, unreal.Vector(*at), unreal.Rotator(roll=0, pitch=0, yaw=yaw))
    a.set_actor_label(label)
    a.set_editor_property("tags", [TAG])
    a.set_folder_path(folder)
    for k, v in props.items():
        a.set_editor_property(k, v)
    log("%s: (%.0f, %.0f, %.0f)" % (label, *at))
    return a


def place(world, beacons, beasts, vent, perch, hub):
    def at(p):
        z = bt.ground(world, *p)
        if z is None:       # у BorPassazh земля из меша, высоту знает её скрипт
            z = base.height(*p)
        # Над местом вехи или зверя не должно быть ни дома, ни навеса.
        hits = unreal.SystemLibrary.sphere_trace_multi(world, unreal.Vector(p[0], p[1], z + 3000), unreal.Vector(p[0], p[1], z + 130), 60.0,
                                                       unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
        over = sorted({h.to_tuple()[9].get_actor_label() for h in hits or [] if h.to_tuple()[9] and not isinstance(h.to_tuple()[9], unreal.LandscapeProxy)})
        if over:
            log("ВНИМАНИЕ: над (%.0f, %.0f) стоит %s" % (p[0], p[1], ", ".join(over)))
        return p[0], p[1], z
    yaw = hub.get_actor_rotation().yaw
    for tag, p in beacons.items():
        title, note = BEACONS[tag]
        put(unreal.HoeSurveyBeacon, "Beacon_" + tag, at(p), yaw, landmark_tag=tag, landmark_title=title, memory_note=note, universal_field_beacon=False)
    for name, p in beasts.items():
        put(unreal.HoeEnemySpawnPoint, "Beast_" + name, at(p), yaw, "SpawnPoints/Beasts", enemy_class=BEASTS[name], max_alive=1, respawn_seconds=600.0, min_player_distance_cm=2500.0)
    put(unreal.HoeSteamVent, "Beast_BearVent", at(vent), yaw, "SpawnPoints/Beasts")
    put(unreal.HoeBellbirdPerch, "Perch_Woods", at(perch), yaw)


def clean():
    for a in base.actors.get_all_level_actors():
        if a.actor_has_tag(TAG):
            base.actors.destroy_actor(a)


def home():
    return next(a for a in base.actors.get_all_level_actors() if isinstance(a, unreal.HoeStationHub) and a.get_editor_property("home_station"))


def local(hub, x, y):
    p = hub.get_actor_transform().transform_location(unreal.Vector(x, y, 0))
    return p.x, p.y


def west():
    import build_west_nature as nature
    world = nature.open_map()
    clean()
    hub = home()
    plan = next(p for name, p in bt.station_plans() if name == "home")
    kilns = [q for q in plan.items if q[0] == "Kiln"]
    ku, kv = (sum(q[i] for q in kilns) / len(kilns) for i in (1, 2))
    _, su, sv = next(q for q in plan.items if q[0] == "ShardEgg")[:3]
    down = 1 if ku > 0 else -1
    place(world,
          {"ShardWoods": local(hub, 11340, 6600), "PitchKiln": plan.to_ue(ku + 15.5 * down, kv - 4), "ShrineLake": plan.to_ue(su - 5, sv - 17)},
          {"Stag": local(hub, 10860, 9000), "Burrower": plan.to_ue(ku + 70 * down, kv + 45), "Bear": plan.to_ue(su + 60, sv + 120), "Pilgrim": plan.to_ue(su, sv + 50)},
          plan.to_ue(su + 66, sv + 122), local(hub, 10980, 6440), hub)
    net = next(a for a in base.actors.get_all_level_actors() if isinstance(a, unreal.HoeRailNetwork))
    ends = [net.get_actor_transform().transform_location(p) for line in net.get_editor_property("lines") for p in line.get_editor_property("points")]
    for a in base.actors.get_all_level_actors():
        if a.actor_has_tag(TAG):
            q = a.get_actor_location()
            log("%s: до рельсов %.0f м" % (a.get_actor_label(), min(math.dist((q.x, q.y), (e.x, e.y)) for e in ends) / 100))
    nature.save()


def bor():
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level("/Game/HOE/Maps/BorPassazh"):
        raise RuntimeError("не открыта BorPassazh")
    base.actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    clean()
    hub = home()
    woods, kiln, lake = (8300, 5200), (-500, 10800), (-14200, 5500)     # сдвиги трёх подзон в осях станции
    spot = lambda zone, x, y: local(hub, zone[0] + x, zone[1] + y)
    place(world,
          {"ShardWoods": spot(woods, 3040, 1400), "PitchKiln": spot(kiln, 3040, 3800), "ShrineLake": spot(lake, -900, 4640)},
          {"Stag": spot(woods, 2560, 1580), "Burrower": spot(kiln, 2580, 3960), "Bear": spot(lake, -1280, 4320), "Pilgrim": spot(lake, -620, 4520)},
          spot(lake, -1060, 4220), spot(woods, 2680, 1240), hub)
    line = unreal.HoeRailLine()
    line.set_editor_property("title", "Кольцо Бор-Пассажа")
    line.set_editor_property("section", 0)
    line.set_editor_property("points", [unreal.Vector(x, y, 0) for x, y in RING + RING[:1]])
    q = hub.get_actor_location()
    put(unreal.HoeRailNetwork, "RailNetwork_BorPassazh", (q.x, q.y, q.z), hub.get_actor_rotation().yaw, "Rails", lines=[line], cruise_speed_cm=1100.0)
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("карта не сохранена")
    log("BorPassazh готова")


if __name__ == "__main__":
    which = os.environ.get("HOE_MAP", "")
    if which != "bor":
        west()
    if which != "west":
        bor()
