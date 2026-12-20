#!/usr/bin/env python3
"""Add only the E09 pilot service, one raised yard and one bounded habitat patch.

Requires a verified Province_West snapshot. Never reimports Landscape, rebuilds
E09, changes the saved rail graph, clears actors, or bulk-saves dirty packages.
"""
import hashlib
import json
import math
import os
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

import unreal as u

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path.insert(0, str(HERE))
import build_cradle_sketch as cradle  # noqa: E402
import build_kit_meshes as kit  # noqa: E402
import east  # noqa: E402

base = cradle.base
WEST = "/Game/HOE/Art/Environment/West/Meshes/"
ASHWOOD = "/Game/HOE/Art/Environment/Ashwood/Meshes/"
PREFIX = "E09_Pilot_"
FOLDER = "East/E09 Rail Pilot"
HUB_LABELS = ("Station_pristan", "Station_shlyuz", "Station_strelka", "Station_most")


def log(msg):
    u.log("[E09-BUILD] " + msg)


def xyz(v):
    return v.x, v.y, v.z


def asset(path):
    obj = u.EditorAssetLibrary.load_asset(path)
    if not obj:
        raise RuntimeError("Missing existing asset: " + path)
    return obj


def confirm_backup():
    if os.environ.get("HOE_E09_ALLOW_ADD") != "1":
        raise RuntimeError("An explicit additive map write is required (HOE_E09_ALLOW_ADD=1)")
    backup = Path(os.environ["HOE_E09_BACKUP"]).resolve(strict=True)
    if not backup.is_relative_to(SAVED.resolve()):
        raise RuntimeError("Use a verified project-local snapshot")
    manifest = json.loads((backup / "manifest.json").read_text(encoding="utf-8"))
    rel = "HOE/Content/HOE/Maps/Province_West.umap"
    rec = next(r for r in manifest["files"] if r[0] == rel)
    if len(manifest["files"]) < 1000:
        raise RuntimeError("Checkpoint does not cover the World Partition packages")
    for path in (ROOT / rel, backup / rel):
        if hashlib.sha256(path.read_bytes()).hexdigest() != rec[2]:
            raise RuntimeError("Level and checkpoint differ: " + str(path))
    return backup


def save_pilot_level(levels, backup):
    """Do not let Save Current Level silently save dirty legacy WP packages."""
    manifest = json.loads((backup / "manifest.json").read_text(encoding="utf-8"))
    content = "HOE/Content/"
    level = content + "HOE/Maps/Province_West.umap"
    originals = [(p, size, sha) for p, size, sha in manifest["files"] if p.startswith(content) and p != level]
    protected = {"/Game/" + p.removeprefix(content).rsplit(".", 1)[0] for p, _, _ in originals}
    dirty = {p.get_path_name() for p in u.EditorLoadingAndSavingUtils.get_dirty_map_packages()}
    legacy = sorted(protected & dirty)
    if legacy:
        raise RuntimeError(f"Refusing level save: {len(legacy)} original packages are dirty, e.g. {legacy[:3]}. Keep the checkpoint.")
    if not levels.save_current_level():
        raise RuntimeError("Could not save the existing gameplay level")
    changed = []
    for name, size, sha in originals:
        p = ROOT / name
        if not p.is_file() or p.stat().st_size != size or hashlib.sha256(p.read_bytes()).hexdigest() != sha:
            changed.append(name)
    if changed:
        raise RuntimeError(f"Level save rewrote {len(changed)} protected packages, e.g. {changed[:3]}. Do not accept this save.")


def coach():
    m = kit.Mesh(921)
    underframe(m)
    for side in (-1, 1):
        y = side * 252
        windows = (-722, -347, -118, 118, 347, 722)
        holes = [(-655, -455, 110, 336), (455, 655, 110, 336)] + [(x - 39, x + 39, 219, 302) for x in windows]
        kit.slab_wall(m, "PaintTeal", -800, 800, y, 110, 344, holes)
        for x in windows:
            kit.window_x(m, x, y, 260, 78, 83, side, "PaintCream")
        for x in (-655, -455, 455, 655):
            m.box("Timber", (x, y, 223), (8, 24, 226))
        for x in (-555, 555):
            m.box("FreshWood", (x, side * 280, 84), (184, 47, 9))
        for x in (-340, -110, 110, 340):
            m.box("CabWood", (x, side * 163, 151), (76, 110, 14))
            m.box("CabWood", (x - 34, side * 163, 182), (8, 110, 64))
        for x0, x1 in ((-800, -655), (-455, 455), (655, 800)):
            m.box("Brass", ((x0 + x1) * 0.5, side * 263, 189), (x1 - x0, 3, 5))
    for x in (-792, 792):
        m.box("PaintTeal", (x, 0, 227), (16, 496, 234))
    kit.arch_roof(m, "BlackMetal", -819, 819, 267, 344, 34)
    for x in (-365, 0, 365):
        m.tube("Brass", (x, 0, 374), (x, 0, 394), 14, 18, 10)
    return m


def underframe(m):
    m.box("BlackMetal", (0, 0, 76), (1590, 315, 36))
    for side in (-1, 1):
        m.box("Steel", (0, side * 248, 86), (1595, 22, 35))
    for end in (-1, 1):
        m.box("PaintRust", (end * 796, 0, 88), (18, 508, 34))
        for y in (-146, 146):
            m.tube("BlackMetal", (end * 800, y, 86), (end * 841, y, 86), 20, 20, 12)
    for x in (-544, 544):
        kit.bogie(m, x)
    for k in range(40):
        m.box("FreshWood" if k % 4 == 0 else "Timber", (-780 + k * 40, 0, 105), (39, 501, 10))


def flatcar():
    m = kit.Mesh(922)
    underframe(m)
    for side in (-1, 1):
        for x in (-736, -520, -299, 299, 520, 736):
            m.box("PaintRust", (x, side * 247, 142), (10, 14, 63))
        for x in (-502, 502):
            m.box("Timber", (x, side * 249, 132), (476, 9, 37))
    for end in (-1, 1):
        m.box("Timber", (end * 768, 0, 147), (12, 476, 60))
    return m


def build_bodies():
    """Use the same rail-kit frame, wheels and old material instances, but new single-storey bodies."""
    old = base.MESH_DIR
    stats = []
    base.MESH_DIR = kit.KIT + "/Meshes"
    try:
        for name, fn in (("SM_Kit_E09LocalCoach", coach), ("SM_Kit_E09LocalFlatcar", flatcar)):
            path = base.MESH_DIR + "/" + name
            geom = fn()
            triangles = sum(len(p[3]) for p in geom.parts.values())
            if not u.EditorAssetLibrary.does_asset_exist(path):
                dyn, slots = base.to_dynamic(geom)
                materials = {}
                for slot in slots:
                    directory, table = (kit.KIT + "/Materials", kit.SURFACES) if slot in kit.SURFACES else (base.MAT_DIR, base.SURFACES)
                    materials[slot] = asset(directory + "/" + table[slot][0])
                mesh = base.write_static_mesh(name, dyn, materials, slots, "none")
                if not mesh or not u.EditorAssetLibrary.save_loaded_asset(mesh, False):
                    raise RuntimeError("Cannot save new body " + name)
            stats.append({"asset": path, "triangles_in_source": triangles})
    finally:
        base.MESH_DIR = old
    return stats


def descriptors():
    v = u.WorldPartitionBlueprintLibrary.get_actor_descs()
    return v[1] if isinstance(v, tuple) else v


def near_actors(ds, around):
    load = []
    boxes = []
    for d in ds:
        label = str(d.get_editor_property("label"))
        bounds = d.get_editor_property("bounds")
        lo = xyz(bounds.get_editor_property("min"))
        hi = xyz(bounds.get_editor_property("max"))
        if label in HUB_LABELS or label == "RailNetwork_West":
            load.append(d.get_editor_property("guid"))
        if max(hi[0] - lo[0], hi[1] - lo[1]) < 100000 and lo[0] - 34000 <= around[0] <= hi[0] + 34000 and lo[1] - 34000 <= around[1] <= hi[1] + 34000:
            boxes.append((label, lo, hi))
            load.append(d.get_editor_property("guid"))
    u.WorldPartitionBlueprintLibrary.load_actors(load)
    return boxes


def old_clear(boxes, x, y, margin, skip=()):
    return all(math.hypot(max(0, a[0]-x, x-b[0]), max(0, a[1]-y, y-b[1])) >= margin
               for label,a,b in boxes if label not in skip and "Fog" not in label and b[2]-a[2] > 20)


def near_segment(x, y, a, b):
    vx,vy=b[0]-a[0],b[1]-a[1]
    t=max(0,min(1,((x-a[0])*vx+(y-a[1])*vy)/max(1,vx*vx+vy*vy)))
    return math.hypot(x-a[0]-t*vx,y-a[1]-t*vy)


def terrain_trace(world, xy, ground, *, check_old=False):
    x, y = xy
    def got(z): return u.Vector(x,y,z)
    hits = u.SystemLibrary.line_trace_multi_for_objects(world, got(ground + 4200), got(ground - 4200),
                   [u.ObjectTypeQuery.OBJECT_TYPE_QUERY1], False, [], u.DrawDebugTrace.NONE, True)
    if isinstance(hits, tuple) and len(hits) == 2 and isinstance(hits[0],bool): hits=hits[1]
    found = False
    for hit in hits or []:
        h = hit.to_tuple()
        actor = next((obj for obj in h if isinstance(obj,u.Actor)),None)
        if isinstance(actor,u.LandscapeProxy) and abs(h[4].z-ground) <= 125: found=True
        elif check_old and actor and not actor.get_actor_label().startswith(PREFIX) and ground+25 < h[4].z < ground+710:
            return False
    return found


def pose_on(mesh, label, sub, at, dims=None, yaw=0.0, pitch=0.0, top=False, solid=True):
    """Top or bottom of a real prefab, not its arbitrary mesh pivot."""
    bounds=mesh.get_bounding_box()
    low=xyz(bounds.get_editor_property("min")); high=xyz(bounds.get_editor_property("max"))
    size=[b-a for a,b in zip(low,high)]
    scale=tuple(d/max(1,n) if d else 1.0 for d,n in zip(dims or (0,0,0),size))
    x,y,z=at
    z -= (high[2] if top else low[2])*scale[2]
    a=base.place_mesh(mesh,PREFIX+label,"",(x,y,z),yaw)
    a.set_actor_scale3d(u.Vector(*scale))
    a.set_actor_rotation(u.Rotator(pitch=pitch,yaw=yaw,roll=0),False)
    a.set_folder_path(FOLDER+"/"+sub)
    a.set_editor_property("tags",["HoeE09Pilot"])
    c=a.static_mesh_component
    c.set_collision_profile_name("BlockAll" if solid else "NoCollision")
    c.set_editor_property("can_ever_affect_navigation",solid)
    return a


def run():
    backup=confirm_backup()
    prior=json.loads((SAVED/"Reports/e09_pilot_preflight.json").read_text(encoding="utf-8"))
    world,levels,_,_=cradle.open_production()
    ds=descriptors()
    if any(str(d.get_editor_property("label")).startswith(PREFIX) for d in ds):
        raise RuntimeError("Pilot already present: never drop another copy of the district")
    boxes=near_actors(ds,prior["stations"]["Station_H2"]["location"])
    actors=base.actors.get_all_level_actors()
    net=cradle.unique(actors,"RailNetwork_West",u.HoeRailNetwork)
    land=cradle.unique(actors,cradle.ROOT_LABEL,u.Landscape)
    hubs=[cradle.unique(actors,k,u.HoeStationHub) for k in HUB_LABELS]
    if any(a.get_editor_property("home_station") for a in hubs):
        raise RuntimeError("Unexpected western/home station in pilot scope")
    rail=[]
    track=net.get_editor_property("lines")
    for l in prior["lines"]:
        got=track[l["index"]]
        pts=[xyz(p) for p in got.get_editor_property("points")]
        if got.get_editor_property("section")!=l["section"] or got.get_editor_property("next_section")!=l["next"] or pts!=[tuple(p) for p in l["points"]]:
            raise RuntimeError("The real E09 rail graph changed after preflight")
        rail.extend(zip(pts,pts[1:]))
    sides=[l for l in prior["lines"] if l["section"]==211]
    if len(sides)!=2 or not sides[1]["title"].endswith("обход"):
        raise RuntimeError("Cannot identify the stored Strelka bypass")
    p=sides[1]["points"]
    q=p[24]
    x,y,rz=q
    span=math.dist(q[:2],p[25][:2]); dx,dy=(p[25][0]-x)/span,(p[25][1]-y)/span
    yaw=math.degrees(math.atan2(dy,dx)); top=rz+110
    def loc(s,o): return x+s*dx-o*dy,y+s*dy+o*dx
    side=max((-1,1),key=lambda s:min(near_segment(*loc(0,800*s),a,b) for a,b in zip(sides[0]["points"],sides[0]["points"][1:])))
    dxy=loc(0,580*side)
    corners=[loc(s,side*o) for s in (-1040,-520,0,520,1040,1350,1680) for o in (380,580,780)]
    g=u.HoeWorldBuilderLibrary.sample_saved_landscape(land,[u.Vector2D(*p) for p in corners])
    if len(g)!=len(corners) or any(not math.isfinite(z) or not 55<=top-z<=280 for z in g):
        raise RuntimeError("Yard cannot be supported without altering the saved terrain")
    if not all(terrain_trace(world,c,z,check_old=True) for c,z in zip(corners,g)):
        raise RuntimeError("Existing collision or missing saved ground at proposed yard footprint")
    if not all(old_clear(boxes,*c,230,skip=HUB_LABELS) for c in corners):
        raise RuntimeError("The yard would occupy an existing external actor footprint")
    gauge=min(min(near_segment(*c,a,b) for a,b in rail) for c in corners)
    if gauge<358:
        raise RuntimeError("Yard enters the verified loading gauge")
    # Select an additive patch outside old actor bounds and all E09 tracks/roads.
    province=east.Province()
    roads=[p for line in east.ROADS for p in zip([province.to_ue(*east.moved(q)) for q in line],[province.to_ue(*east.moved(q)) for q in line[1:]])]
    variation=random.Random(90521)
    patches=[]
    # The junction is a true marsh. Survey one separate, small patch along the dry heath/meadow edge.
    for local in ((418,332),(433,332),(412,345),(437,345),(450,342),(397,337)):
        centre=province.to_ue(*east.moved(local))
        landscape_boxes=near_actors(ds,centre)
        a=[]
        for kind,count,rad in (("Trees",12,2600),("Shrubs",22,2380),("Grass",67,2190),("Reed",24,2220),("Stones",11,2050)):
            for _ in range(count):
                ang=variation.random()*math.tau;r=math.sqrt(variation.random())*rad
                px,py=centre[0]+math.cos(ang)*r,centre[1]+math.sin(ang)*r*0.76
                if not old_clear(landscape_boxes,px,py,500 if kind=="Trees" else 180) or min(near_segment(px,py,a,b) for a,b in rail) < 1050:
                    continue
                if min(near_segment(px,py,a,b) for a,b in roads)<450:continue
                ref=province.to_map(px,py)
                if province.is_land(*ref):a.append((kind,px,py,province.biome(*ref),variation.random()*360,variation.uniform(0.7,1.22)))
        patches.append((centre,a))
    all_points=[(x,y) for _,a in patches for k,x,y,biome,yaw,s in a]
    probes=[(x+ox,y+oy) for x,y in all_points for ox,oy in ((0,0),(240,0),(0,240))]
    heights=iter(u.HoeWorldBuilderLibrary.sample_saved_landscape(land,[u.Vector2D(*q) for q in probes]))
    choices=[]
    for centre, a in patches:
        groups=defaultdict(list)
        for k,px,py,biome,heading,s in a:
            z,hx,hy=(next(heights) for _ in range(3))
            if not all(math.isfinite(h) for h in (z,hx,hy)) or max(abs(hx-z),abs(hy-z))/240 > 0.28:continue
            above=z-cradle.cs.SEA
            if k=="Reed" and (biome!=east.MARSH or not -70<above<140):continue
            if k=="Trees" and (above<140 or biome==east.MARSH):continue
            if k not in ("Reed","Trees") and above<45:continue
            if k=="Trees" and any(math.dist((px,py),q[:2])<500 for q in groups[k]):continue
            groups[k].append((px,py,z,heading,s))
        if len(groups["Trees"])>=4 and len(groups["Shrubs"])>=7 and len(groups["Grass"])>=18:
            choices.append((sum(map(len,groups.values())),centre,groups))
    if not choices:
        raise RuntimeError("No collision-free suitable heath edge in the E09 pilot survey")
    _,centre,groups=max(choices,key=lambda q:q[0])
    if not all(terrain_trace(world,(px,py),pz,check_old=True) for rows in groups.values() for px,py,pz,_,_ in rows):
        # Remove only invalid proposed instances before placing anything, never existing content.
        groups={k:[row for row in rows if terrain_trace(world,row[:2],row[2],check_old=True)] for k,rows in groups.items()}
    if len(groups["Trees"])<4 or len(groups["Shrubs"])<7 or len(groups["Grass"])<18:
        raise RuntimeError("Physical ramp/planting checks rejected the chosen patch")
    log("survey PASS: yard 21 checks, habitat " + repr({k:len(v) for k,v in groups.items()}))
    bodies=build_bodies()
    deck=asset(WEST+"SM_West_Causeway")
    crane=asset(WEST+"SM_West_HandCrane")
    peat=asset(WEST+"SM_West_PeatStack")
    placed=[]
    placed.append(pose_on(deck,"YardDeck","Yard",(*dxy,top),(2100,400,0),yaw,top=True))
    gx,gy=loc(1370,side*580); ramp_z=top-52
    placed.append(pose_on(deck,"YardRamp","Yard",(gx,gy,ramp_z),(620,340,0),yaw,pitch=-9.4,top=True))
    placed.append(pose_on(crane,"HandCrane","Yard",(*loc(300,side*590),top),yaw=yaw-90,solid=False))
    cargo=pose_on(peat,"DeliveredPeat","Yard",(*loc(-525,side*580),top),yaw=yaw,solid=False)
    cargo.set_editor_property("is_spatially_loaded",False) # explicitly referenced by persistent timetable
    cargo.set_actor_hidden_in_game(True)
    placed.append(cargo)

    plants={"Trees":(WEST+"SM_West_Oak_A",True,36000,True), "Shrubs":(WEST+"SM_West_Shrub",False,17000,False),
            "Grass":(WEST+"SM_West_Meadow",False,9500,False), "Reed":(WEST+"SM_West_Reeds",False,13000,False),
            "Stones":(ASHWOOD+"SM_Ashwood_Rock_B",False,14000,True)}
    patch=None
    orig_height=base.height
    try:
        for k,rows in groups.items():
            if not rows:continue
            name,solid,cull,shadow=plants[k]
            zg={(px,py):z for px,py,z,hd,s in rows}
            base.height=lambda x,y:zg[x,y]
            patch=base.place_instances(asset(name),PREFIX+"Habitat", "",[(px,py,hd,s) for px,py,z,hd,s in rows],solid,cull,shadow,patch)
    finally:
        base.height=orig_height
    if not patch:raise RuntimeError("Habitat was not created")
    patch.set_actor_label(PREFIX+"Habitat")
    patch.set_folder_path(FOLDER+"/Nature")
    patch.set_editor_property("tags",["HoeE09Pilot"])
    placed.append(patch)
    pilot=base.actors.spawn_actor_from_class(u.HoeE09RailPilot,u.Vector(*dxy,top))
    if not pilot:raise RuntimeError("Could not place service controller")
    pilot.set_actor_label(PREFIX+"Dispatch")
    pilot.set_folder_path(FOLDER)
    pilot.set_editor_property("tags",["HoeE09Pilot"])
    for prop,value in (("rail_network",net),("passenger_hubs",hubs[:3]),("delivery_rail_point",u.Vector(*q)),("delivery_visual",cargo)):
        pilot.set_editor_property(prop,value)
    placed.append(pilot)
    save_pilot_level(levels, backup)
    report={"world":world.get_path_name(),"rollback":str(backup),"new_actors":[{"label":a.get_actor_label(),"class":a.get_class().get_name()} for a in placed],
            "preserved_stations":[a.get_editor_property("station_title") for a in hubs], "bodies":bodies,
            "delivery_rail_cm":q,"yard_centre_cm":[*dxy,top],"yard_footprint_m":[21,4.0],"closest_rail_clearance_cm":gauge,"yard_probe_count":len(g),"height_clearance_cm":[min(top-z for z in g),max(top-z for z in g)],
            "habitat_centre_xy_cm":centre,"habitat_ground_cm":sum(q[2] for rows in groups.values() for q in rows)/sum(map(len,groups.values())),"habitat_instances":{k:len(v) for k,v in groups.items() if v},"rail_side":side,"yaw_deg":yaw}
    out=SAVED/"Reports/e09_pilot_build.json"
    with out.open("x",encoding="utf-8") as f:json.dump(report,f,ensure_ascii=False,indent=2)
    log("saved additive pilot: "+str(out))


if __name__ == "__main__":
    run()
