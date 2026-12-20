#!/usr/bin/env python3
"""Build the two ET-P1 section interiors on an isolated, non-WP test level.

No legacy package writes. Rebuilding the owned QA map requires ETP1_UPDATE_OWN=1
and locally archives that specific map first. Run with -ExecutePythonScript.
"""
import hashlib
import json
import math
import os
import shutil
from collections import defaultdict
from pathlib import Path

import unreal as u

ROOT = Path(__file__).resolve().parents[2]
QA = ROOT / "HOE/Saved/ET_P1"
MAP = "/Game/HOE/EternalTrain/QA/ET_P1_TransitLab"
MAP_DISK = ROOT / "HOE/Content/HOE/EternalTrain/QA/ET_P1_TransitLab.umap"
TAG = "ETP1Authored"
ASH = "/Game/HOE/Art/Environment/Ashwood/Materials/MI_Dress_"
KIT = "/Game/HOE/Art/Kit/Materials/MI_Kit_"
COLOURS = {"ink": KIT+"BlackMetal", "brass": ASH+"WornBrass", "copper": KIT+"Copper",
           "teal": KIT+"PaintTeal", "olive": KIT+"PaintGreen", "rust": KIT+"PaintRust",
           "cream": KIT+"PaintCream", "grain": ASH+"FreshWood", "oak": ASH+"TarredTimber",
           "stone": ASH+"Fieldstone", "iron": ASH+"RailSteel", "red": KIT+"RedCloth",
           "cloth": KIT+"WaxedCanvas", "warm": ASH+"WarmGlow", "green": ASH+"DryGrass"}
CUBE = "/Engine/BasicShapes/Cube.Cube"
LEVELS = (260.,660.,1120.,1550.)
FRONT = 19800.
REAR = FRONT-2750.
DOCKX = FRONT+250.
A = u.get_editor_subsystem(u.EditorActorSubsystem)
L = u.get_editor_subsystem(u.LevelEditorSubsystem)
W = u.get_editor_subsystem(u.UnrealEditorSubsystem)
S = u.get_engine_subsystem(u.SubobjectDataSubsystem)
M = {}


def v(x,y,z): return u.Vector(float(x),float(y),float(z))
def r(yaw=0,pitch=0,roll=0): return u.Rotator(roll=float(roll),pitch=float(pitch),yaw=float(yaw))
def put(o, **kw):
    for k,value in kw.items(): o.set_editor_property(k,value)


def asset(path):
    m=u.EditorAssetLibrary.load_asset(path)
    if not m: raise RuntimeError("Missing read-only dependency: " + path)
    return m


def actor(cls, label, point=(0,0,0), yaw=0, folder="Structure"):
    a=A.spawn_actor_from_class(cls,v(*point),r(yaw))
    if not a: raise RuntimeError("Spawn failed: " + label)
    a.set_actor_label(label)
    a.set_folder_path("ET-P1/"+folder)
    put(a,tags=[TAG])
    return a


def add_component(owner, type_):
    before=owner.get_components_by_class(type_)
    root=S.k2_gather_subobject_data_for_instance(owner)[0]
    S.add_new_subobject(u.AddNewSubobjectParams(parent_handle=root,new_class=type_,blueprint_context=None))
    out=[c for c in owner.get_components_by_class(type_) if c not in before]
    if len(out)!=1: raise RuntimeError(f"Failed to author {type_} on {owner.get_actor_label()}")
    return out[0]


class Batch:
    def __init__(self, owner, moving):
        self.actor=owner
        self.moving=moving
        self.batches=defaultdict(list)
        self.lights=[]
        self.signs=[]
        self.rooms=[]
        self.solids=[]

    def box(self, color, at, size, solid=True, yaw=0, pitch=0, roll=0, mesh=CUBE):
        if min(size)<=0: raise RuntimeError(f"Bad box: {color} {at} {size}")
        if self.moving and solid:
            if mesh!=CUBE: raise RuntimeError("Collision proxy expects exact authored solids")
            self.solids.append((at,size,yaw,pitch,roll))
        self.batches[color,solid and not self.moving,mesh].append(u.Transform(v(*at),r(yaw,pitch,roll),v(*(d/100 for d in size))))

    def slab(self, mat, x1,x2,y1,y2,z, depth=28, solid=True):
        self.box(mat,((x1+x2)/2,(y1+y2)/2,z-depth/2),(x2-x1,y2-y1,depth),solid)

    def skin(self, mat, x1,x2,y1,y2,z1,z2, solid=True):
        self.box(mat,((x1+x2)/2,(y1+y2)/2,(z1+z2)/2),(x2-x1,y2-y1,z2-z1),solid)

    def floor(self, hx, z, mat, holes):
        ends=sorted({-1100.,1100.,*(i for _,_,a,b in holes for i in (a,b))})
        for lo,hi in zip(ends,ends[1:]):
            current=-hx
            for a,b,l,h in sorted(holes):
                if l<hi and h>lo:
                    if a>current: self.slab(mat,current,a,lo,hi,z)
                    current=max(b,current)
            if current<hx: self.slab(mat,current,hx,lo,hi,z)

    def wall(self,hx,y,z,height,color,openings=()):
        cur=-hx
        for a,b in sorted(openings):
            if a>cur:self.skin(color,cur,a,y-16,y+16,z,z+height)
            if height>312:self.skin(color,a,b,y-16,y+16,z+312,z+height)
            for xx in (a-7,b+7): self.box("brass",(xx,y,z+156),(14,43,312),False)
            self.box("brass",((a+b)/2,y,z+310),(b-a+25,48,14),False)
            cur=b
        if hx>cur:self.skin(color,cur,hx,y-16,y+16,z,z+height)

    def beam(self,mat,a,b,width,height,solid):
        dx,dy,dz=(v-u for u,v in zip(a,b)); center=tuple((u+v)/2 for u,v in zip(a,b))
        self.box(mat,center,(math.dist(a,b),width,height),solid,math.degrees(math.atan2(dy,dx)),math.degrees(math.atan2(dz,math.hypot(dx,dy))))

    def stair(self, lo,hi,y,z0,z1,direction):
        width=240.; steps=math.ceil((z1-z0)/20.); dx=(hi-lo)/steps
        start,end=(lo,hi) if direction>0 else (hi,lo)
        for i in range(steps):
            xx=start+direction*(i+.5)*dx; top=z0+(i+1)*(z1-z0)/steps
            self.box("oak",(xx,y,(z0+top)/2),(dx+.3,width,top-z0))
            self.box("brass",(xx-direction*dx*.43,y,top-1),(4,width,3),False)
        for side in (-1,1):
            yy=y+side*(width/2+8)
            self.beam("brass",(start,yy,z0+104),(end,yy,z1+104),12,11,True)
            for i in range(0,steps+1,5):
                xx=start+direction*i*dx; zz=z0+i*(z1-z0)/steps
                self.box("iron",(xx,yy,zz+51),(10,10,102),False)

    def guard(self, a,b,z, mat="brass"):
        x,y=a; xx,yy=b
        for dz in (59,106): self.beam(mat,(x,y,z+dz),(xx,yy,z+dz),10,12,True)
        for i in range(0,math.ceil(math.dist(a,b)/145.)+1):
            n=max(1,math.ceil(math.dist(a,b)/145.)); f=i/n
            self.box("iron",(x+(xx-x)*f,y+(yy-y)*f,z+52),(12,12,108),False)

    def corridor_trim(self,hx,z,mat):
        self.box(mat,(0,0,z+1),(2*hx-35,195,2),False)
        for y in (-268,268): self.box("brass",(0,y,z+2),(2*hx-35,3,4),False)

    def light(self, pos, watts=1600, radius=630, rgb=(255,218,177)):
        self.lights.append((pos,watts,radius,rgb))
        self.box("warm",pos,(30,24,18),False)

    def sign(self,msg,at,yaw=0,size=22): self.signs.append((msg,at,yaw,size))

    def commit(self):
        out={"draw_groups":0,"moving_colliders":0,"instances":0,"lights":len(self.lights),"signs":len(self.signs),"rooms":self.rooms}
        for (color,solid,mesh),transforms in self.batches.items():
            c=add_component(self.actor,u.InstancedStaticMeshComponent)
            c.set_static_mesh(asset(mesh) if mesh!=CUBE else M["cube"])
            put(c,mobility=u.ComponentMobility.MOVABLE if self.moving else u.ComponentMobility.STATIC,
                can_ever_affect_navigation=False,cast_shadow=color!="warm",affect_distance_field_lighting=False,
                generate_overlap_events=False)
            c.set_collision_profile_name(("BlockAllDynamic" if self.moving else "BlockAll") if solid else "NoCollision")
            if color:c.set_material(0,M[color])
            c.add_instances(transforms,False,False)
            if c.get_instance_count()!=len(transforms): raise RuntimeError(f"{self.actor.get_actor_label()}: missing instances")
            out["instances"]+=len(transforms);out["draw_groups"]+=1
            if solid and self.moving:out["moving_colliders"]+=len(transforms)
        if self.solids:
            body=add_component(self.actor,u.StaticMeshComponent)
            body.set_static_mesh(make_proxy(self.actor.get_actor_label(),self.solids))
            put(body,mobility=u.ComponentMobility.MOVABLE,can_ever_affect_navigation=False,cast_shadow=False,
                affect_distance_field_lighting=False,generate_overlap_events=False)
            body.set_visibility(False,False)
            body.set_collision_profile_name("BlockAllDynamic")
            body.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
            out["moving_colliders"]=1
            out["authored_collision_solids"]=len(self.solids)
        for pos,power,range_,rgb in self.lights:
            c=add_component(self.actor,u.PointLightComponent)
            put(c,mobility=u.ComponentMobility.MOVABLE,relative_location=v(*pos),intensity=float(power),
                attenuation_radius=float(range_),cast_shadows=False,light_color=u.Color(*rgb,255))
        for msg,pos,yaw,size in self.signs:
            c=add_component(self.actor,u.TextRenderComponent)
            put(c,mobility=u.ComponentMobility.MOVABLE if self.moving else u.ComponentMobility.STATIC,
                relative_location=v(*pos),relative_rotation=r(yaw),text=msg,world_size=float(size),
                horizontal_alignment=u.HorizTextAligment.EHTA_CENTER,text_render_color=u.Color(239,220,172,255))
        return out



def make_proxy(label, solids):
    """Exact boxes as one kinematic, query-only triangle collision proxy per frame."""
    label="SM_ETP1_HospitalCollision" if "Hospital" in label else "SM_ETP1_CivicCollision"
    folder=MAP.rsplit("/",1)[0]
    path=f"{folder}/{label}"
    source=ROOT/"HOE/Content/HOE/EternalTrain/QA"/(label+".uasset")
    if u.EditorAssetLibrary.does_asset_exist(path):
        if os.environ.get("ETP1_UPDATE_OWN")!="1" or source.resolve()!=source:raise RuntimeError("Protected collision output")
        data=source.read_bytes()
        out=QA/(label+"_before_"+hashlib.sha256(data).hexdigest()[:16]+".uasset")
        if not out.exists():
            with out.open("xb") as f:f.write(data)
    dyn=u.new_object(u.DynamicMesh)
    primitive=u.GeometryScriptPrimitiveOptions()
    for at,size,yaw,pitch,roll in solids:
        dyn.append_box(primitive,u.Transform(v(*at),r(yaw,pitch,roll),v(1,1,1)),*size,0,0,0,u.GeometryScriptPrimitiveOriginMode.CENTER)
    if not u.EditorAssetLibrary.does_asset_exist(path):
        settings=u.GeometryScriptCreateNewStaticMeshAssetOptions()
        u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,path,settings)
    mesh=asset(path)
    options=u.GeometryScriptCopyMeshToAssetOptions()
    put(options,emit_transaction=False)
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,mesh,options,u.GeometryScriptMeshWriteLOD())
    put(mesh.get_editor_property("body_setup"),collision_trace_flag=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    # Apply the new cook before the explicit, single-asset save.
    editor=u.get_editor_subsystem(u.StaticMeshEditorSubsystem)
    nanite=editor.get_nanite_settings(mesh)
    put(nanite,enabled=False)
    editor.set_nanite_settings(mesh,nanite,True)
    if not u.EditorAssetLibrary.save_loaded_asset(mesh,False):raise RuntimeError("Cannot save isolated collision mesh")
    return mesh


def furnished(b,mode,x,y,z):
    if mode=="bed":
        b.box("oak",(x,y,z+24),(228,103,48))
        b.box("cream",(x,y,z+53),(216,100,15),False)
        b.box("teal",(x+29,y,z+62),(146,100,10),False)
        b.box("cream",(x-77,y,z+65),(48,83,14),False)
        b.box("brass",(x-112,y,z+53),(12,109,104),False)
    elif mode=="bench":
        b.box("oak",(x,y,z+45),(215,53,20))
        b.box("teal",(x,y+19,z+71),(215,15,54),False)
        for dx in (-80,80):b.box("iron",(x+dx,y,z+18),(12,47,36),False)
    elif mode=="shelf":
        b.box("oak",(x,y,z+103),(158,49,206))
        for dz in (42,91,139,187):
            b.box("grain",(x,y-4,z+dz),(162,55,7),False)
            for dx in (-50,-22,19,53):b.box("cream" if dx>0 else "teal",(x+dx,y-20,z+dz+11),(17,15,22),False)
    elif mode=="desk":
        b.box("oak",(x,y,z+42),(186,76,85)); b.box("brass",(x,y,z+86),(200,84,9),False)
        b.box("cream",(x+44,y,z+93),(33,27,3),False)
    elif mode=="plant":
        b.box("rust",(x,y,z+24),(55,55,48),False)
        b.box(None,(x,y,z+58),(143,143,143),False,22,mesh="/Game/HOE/Art/Environment/West/Meshes/SM_West_Shrub.SM_West_Shrub")


def shell(b,hx,is_hospital):
    for j,z in enumerate(LEVELS):
        next_z=(*LEVELS[1:],2000)[j]; h=next_z-z
        main=(828,535,828); escape=(-785,-520,-785)
        holes=[] if j==0 else [(-850,-30,main[j-1]-128,main[j-1]+128),(-1085,-355,escape[j-1]-128,escape[j-1]+128)]
        if not is_hospital and j>=2: holes.append((-605,605,-385,385))
        b.floor(hx,z,"stone" if j==0 else "grain",holes)
        endpoints=(-hx,hx)
        face="teal" if is_hospital else "olive"
        for side in (-1,1):
            y=side*1086
            breaks=[(-hx,-760),(-760,-420),(-420,-80),(-80,120),(120,380),(380,770),(770,hx)]
            for n,(lo,hi) in enumerate(breaks):
                if is_hospital and j==0 and side==-1 and n==4:
                    for xx in (lo+6,hi-6): b.box("brass",(xx,y,z+155),(12,43,310))
                    b.box("brass",((lo+hi)/2,y,z+313),(hi-lo+12,40,15),False)
                    b.skin(face,lo,hi,y-14,y+14,z+321,z+h)
                elif j==0 or n in (0,6): b.skin(face,lo,hi,y-14,y+14,z,z+h)
                else:
                    b.skin(face,lo,hi,y-14,y+14,z,z+131)
                    b.skin(face,lo,hi,y-14,y+14,z+h-91,z+h)
                    b.skin("iron",lo,lo+26,y-19,y+19,z+131,z+h-91)
                    b.box("brass",((lo+hi)/2,y,z+132),(hi-lo,53,19),False)
                    b.box("iron",((lo+hi)/2,y,z+206),(hi-lo,12,6),True)
            b.box("brass",(0,side*1102,z+14),(2*hx,10,12),False)
        for side,xx in zip((-1,1),endpoints):
            is_joint=(side==-1 if is_hospital else side==1) and j<2
            if is_joint:
                b.skin(face,xx-14,xx+14,-1100,-207,z,z+h)
                b.skin(face,xx-14,xx+14,207,1100,z,z+h)
                b.skin(face,xx-14,xx+14,-207,207,z+326,z+h)
                for yy in (-208,208):b.box("brass",(xx,yy,z+163),(39,18,325),False)
                b.box("brass",(xx,0,z+322),(43,408,13),False)
            else:
                b.skin(face,xx-14,xx+14,-1100,1100,z,z+h)
        if j>=1:
            for x0,x1,ya,yb in holes[:2]:
                b.guard((x0,ya),(x1,ya),z); b.guard((x0,yb),(x1,yb),z)
        if j<3:
            b.stair(-850,-25,main[j],z,LEVELS[j+1],1 if j%2==0 else -1)
            b.stair(-1080,-360,escape[j],z,LEVELS[j+1],-1 if j%2==0 else 1)
        if j<2 or is_hospital:b.corridor_trim(hx,z,"teal" if is_hospital else "rust")
        if j>=2 and not is_hospital:
            b.guard((-605,-385),(605,-385),z); b.guard((-605,385),(605,385),z)
            b.guard((-605,-385),(-605,385),z); b.guard((605,-385),(605,385),z)
        for x in (-760,80,850):b.light((x,0,next_z-65),1850 if j else 1320,740 if j==1 else 640)
        for side in (-1,1):
            for x in (-610,570):b.light((x,side*716,next_z-67),1290 if is_hospital else 1050,640)
        b.sign(f"L{j}  |  STAIR / REFUGE",(-925,530,z+240),90,18)
        b.sign(f"L{j}  |  ESCAPE STAIR",(-368,-545,z+235),-90,17)
    for side in (-1,1):
        b.box("ink",(0,side*746,1986),(2*hx+2,730,28))
        b.box("copper",(0,side*453,1995),(2*hx+2,56,34),False)
        b.box("ink",(0,side*790,159),(2*hx+17,51,78),False)
        for x in (-hx+420,hx-420):
            b.box("iron",(x,side*220,80),(312,145,51),False)
            for o in (-88,88):b.box("ink",(x+o,side*195,52),(86,42,94),False)
    for x in range(-int(hx)+135,int(hx),360):
        b.box("brass",(x,0,1981),(28,2190,24),False)
        for side in (-1,1): b.box("brass",(x,side*1111,1180),(20,13,1560),False)
    if is_hospital: b.box("stone",(0,0,1995),(2*hx+2,875,10))


def hospital(b):
    b.rooms.extend(["L0 linen stores / hygiene / passenger airlock / two refuges",
                    "L1 reception and waiting, triage, operation theatre, treatment bays",
                    "L2 ward, recovery, drug store and clinical office",
                    "L3 staff quarters, isolation and rooftop services"])
    for j,z in enumerate(LEVELS):
        h=(*LEVELS[1:],2000)[j]-z-28; wall="cream" if j in (1,2) else "teal"
        b.wall(1204,320,z,h,wall,((-1000,-740),(-30,290),(635,910)))
        b.wall(1204,-320,z,h,wall,((-1200,-1035),(-900,-655),(-265,-10),(90,400),(655,910)))
        # The reserve stairs and dock corridor each have a clear bypass.
        if j!=0:
            b.skin(wall,403,430,-1098,-330,z,z+h)
            b.skin(wall,420,447,342,1098,z,z+h)
        if j>=2:
            b.box("oak",(1040,474,z+126),(135,22,252),False)
        b.sign(("LINEN / CLEAN STORE","TRIAGE / HOSPITAL","RECOVERY / WARD","STAFF / ISOLATION")[j],(292,314,z+229),-90,25)
    for x in (-770,-515,-240,25,720):furnished(b,"shelf",x,-1010,260)
    for x in (-500,30,650):furnished(b,"desk",x,553,260)
    for x in (117,383): b.skin("teal",x-14,x+14,-1073,-331,260,632)
    b.skin("cream",-355,-329,-1090,-331,660,1092)
    b.skin("cream",-377,-351,-1090,-331,1120,1522)
    b.sign("REFUGE / SECOND STAIR",(-1130,-355,710),90,16)
    b.sign("P1  /  BERTH AIRLOCK",(250,-359,460),90,22)
    for y in (-812,-874):b.box("teal",(108,y,414),(18,58,304),False)
    for x in (-98,130):furnished(b,"bench",x,-569,660)
    furnished(b,"desk",786,-762,660)
    for p_ in [(-135,-827,661),(179,-891,661),(791,697,661)]:
        b.box(None,p_,(100,100,100),False,90,mesh="/Game/HOE/Art/Kit/Meshes/SM_Kit_InfirmaryTable.SM_Kit_InfirmaryTable")
        b.light((p_[0]-15,p_[1],994),990,415)
    for y in (-579,-973):
        for x in (-215,35,282):furnished(b,"bed",x,y,1120)
    for x in (-105,167):
        b.box("teal",(x,-800,1256),(8,300,256),False)
        b.box("brass",(x,-800,1391),(14,330,12),False)
    for x in (590,790,990):furnished(b,"shelf",x,-1010,1120)
    for x in (680,1000):furnished(b,"bed",x,805,1120)
    for x in (-100,180,655,964):furnished(b,"bed",x,-945,1550)
    for x in (580,995):furnished(b,"desk",x,765,1550)
    # Keep the switchable door leaves separate. The rest of the near-berth
    # corridor must admit a real capsule without relying on their visibility.
    centre=(250,-710,351); extent=(40,378,89)
    for at,size,yaw,pitch,roll in b.solids:
        if not (yaw or pitch or roll) and all(abs(a-c)<width/2+margin for a,c,width,margin in zip(at,centre,size,extent)):
            raise RuntimeError(f"P1 swept clearway obstructed by authored solid at {at}")


def civic(b):
    b.rooms.extend(["L0 mail and cargo staging, accessible concourse and two refuges",
                    "L1 double-height civic hall, help desk, seating and community stalls",
                    "L2 balcony promenade, reading room and bureau",
                    "L3 high gallery, workers lounge and services"])
    for z in (260,660):
        b.sign("SERVICE CONCOURSE" if z<300 else "CIVIC HALL / MAIN STREET",(-435,-385,z+274),90,27)
    for x in (-790,0,760):
        furnished(b,"desk",x,-750,260); furnished(b,"shelf",x,525,260)
        furnished(b,"desk",x,-743,660)
    for x in (-1025,-650,-255,225,645,1030):
        for y in (-495,482):
            b.box("teal",(x,y,1139),(32,32,957),False)
            b.box("brass",(x,y,684),(60,60,45),False)
            b.box("brass",(x,y,1585),(58,58,42),False)
    for x in (-880,-365,160,694,1020):
        furnished(b,"bench",x,496,660)
        if x%2==0:furnished(b,"plant",x,-495,660)
    for x in (-900,-388,180,870):
        for z in (1120,1550):furnished(b,"bench",x,-527,z)
        furnished(b,"shelf",x,-1015,1120)
    for z in (1120,1550):
        for x in (-1060,650,960):furnished(b,"desk",x,486,z)
        b.sign("READING GALLERY" if z==1120 else "UPPER WALK / LOOKOUT",(800,-572,z+218),90,24)
    for x in (-475,0,475):
        b.beam("brass",(x,0,1960),(x,0,1612),9,9,False)
        b.box("copper",(x,0,1610),(105,73,22),False)
        b.light((x,0,1586),2250,1020)
    for y in (-570,570):b.box("brass",(0,y,1102),(2510,15,24),False)
    b.sign("ET-P1 // ASSEMBLY",(1045,128,1230),180,26)


def door(frame, label, at, yaw, decor, dock=False, opened=False, width=245):
    t=frame.get_actor_transform().transform_location(v(*at))
    d=actor(u.HoeEtP1Door,"P1_"+label,(t.x,t.y,t.z),yaw,"Access")
    put(d,frame=frame,floor_local=v(*at),local_yaw=float(yaw),width_cm=float(width),door_id=label,
        outer_dock_door=dock,initially_open=opened)
    for o in (d.leaf_a,d.leaf_b):o.set_material(0,M[decor])
    return d


def bridge(label, idx, width):
    b=actor(u.HoeEtP1Bridge,label,(FRONT-1350,0,650 if idx==2 else 250),folder="Access")
    put(b,bridge_id=idx,width_cm=float(width))
    b.deck.set_material(0,M["oak"])
    for o in (b.side_left,b.side_right):o.set_material(0,M["iron"])
    for o in (b.barrier_a,b.barrier_b):o.set_material(0,M["rust"])
    return b


def grounds():
    owner=actor(u.Actor,"P1_Isolated_Alignment",folder="Test terrain")
    b=Batch(owner,False)
    b.slab("green",-28200,53200,-14800,45000,-4,120)
    loop=48000+2*math.pi*16000
    f=u.HoeEtP1Lab
    n=math.ceil(loop/440.)
    for i in range(n):
        a=i*loop/n
        end=(i+1)*loop/n
        pa,pb=f.preview_rail_point(a),f.preview_rail_point(end)
        delta=pb-pa; h=delta/math.sqrt(delta.x**2+delta.y**2+delta.z**2); side=v(-h.y,h.x,0); angle=math.degrees(math.atan2(h.y,h.x)); pitch=math.degrees(math.asin(h.z))
        mid=(pa+pb)*.5
        def at(d,z): return mid.x+side.x*d,mid.y+side.y*d,mid.z+z
        for dist in (-149,149):b.box("iron",at(dist,-5),(447,14,14),False,angle,pitch)
        b.box("oak",at(0,-16),(26,435,20),False,angle,pitch)
    # High, empty test platform and its land-side service stair. No province terrain.
    b.slab("stone",DOCKX-1820,DOCKX+1580,-3500,-1450,260,90)
    for x in range(int(DOCKX-1720),int(DOCKX+1600),380):b.box("stone",(x,-2060,83),(150,1450,182))
    b.slab("brass",DOCKX-1740,DOCKX+1540,-1520,-1450,262,3,False)
    b.stair(DOCKX-2640,DOCKX-1815,-2700,0,260,1)
    for x in (DOCKX-1500,DOCKX+1380):
        b.box("ink",(x,-3200,516),(59,58,520)); b.light((x,-3200,790),2800,900)
        furnished(b,"bench",x,-2950,260)
    b.sign("ET-P1 TRIAL BERTH  /  P1",(DOCKX-700,-3190,530),90,63)
    oak="/Game/HOE/Art/Environment/West/Meshes/SM_West_Oak_A.SM_West_Oak_A"
    for i in range(48):
        x=-14000+(i*2851)%51900;y=-10800 if i%2 else 40400+(i%4)*1020
        sc=75+(i%7)*10
        b.box(None,(x,y,-5),(sc,sc,sc),False,(i*121)%360,mesh=oak)
    return b.commit()


def run():
    if not (QA/"Checkpoint_Pre_ET_P1/manifest.json").is_file():raise RuntimeError("Missing pre-P1 checkpoint")
    if u.EditorAssetLibrary.does_asset_exist(MAP):
        if os.environ.get("ETP1_UPDATE_OWN")!="1": raise RuntimeError("QA map exists; require explicit owned-map update")
        if MAP_DISK.resolve()!=MAP_DISK:raise RuntimeError("Unexpected map redirect")
        data=MAP_DISK.read_bytes(); dest=QA/("own_map_before_"+hashlib.sha256(data).hexdigest()[:16]+".umap")
        if not dest.exists():
            with dest.open("xb") as f:f.write(data)
        if not L.load_level(MAP):raise RuntimeError("Cannot open ET-P1")
        actors=A.get_all_level_actors()
        for a in actors:
            if TAG not in [str(k) for k in a.get_editor_property("tags")] and a.get_class().get_name() not in {"DefaultPhysicsVolume","WorldSettings","LevelBounds"}:
                raise RuntimeError("QA level contains unauthorised manually placed actor: "+a.get_actor_label())
        for a in actors:
            if TAG in [str(k) for k in a.get_editor_property("tags")]: A.destroy_actor(a)
    elif not L.new_level(MAP,False): raise RuntimeError("Cannot create non-partitioned ET-P1 map")
    world=W.get_editor_world()
    if world.get_package().get_path_name()!=MAP:raise RuntimeError("Wrong world; refusing to author")
    put(world.get_world_settings(),default_game_mode=u.HoeEtP1GameMode.static_class(), kill_z=-2200.)
    for k,path in COLOURS.items():M[k]=asset(path)
    M["cube"]=asset(CUBE)
    data={}
    ha=actor(u.HoeEtP1Frame,"P1_D6_F4_Hospital",(FRONT,0,0))
    ci=actor(u.HoeEtP1Frame,"P1_D7_F1_CivicHall",(REAR,0,0))
    for obj,hh,which in ((ha,1210,0),(ci,1260,1)):
        put(obj,body_half_cm=float(hh),frame_id=which)
        b=Batch(obj,True);shell(b,hh,not which)
        (civic if which else hospital)(b)
        data[obj.get_actor_label()]=b.commit()
    gates=[door(ha,"P1_outer",(250,-1092,260),90,"olive",True),door(ha,"P1_inner",(250,-716,260),90,"teal"),
           door(ha,"Operating",(-145,-320,660),90,"teal",width=236),door(ha,"Treatment",(775,320,660),90,"teal",width=246),
           door(ha,"Ward",(-145,-320,1120),90,"teal",opened=True,width=236),door(ha,"Staff",(770,-320,1550),90,"teal",width=226)]
    overlap=bridge("P1_Articulated_L1",2,392); service=bridge("P1_Articulated_L0",3,392); berth=bridge("P1_DockBridge",4,244)
    lab=actor(u.HoeEtP1Lab,"P1_TrialSchedule",folder="Access")
    put(lab,hospital=ha,plaza=ci,bridge_l0=service,bridge_l1=overlap,berth=berth,doors=gates)
    start=actor(u.PlayerStart,"P1_Start_Hospital",(FRONT+730,0,754),180,"Start")
    put(start,player_start_tag="ETP1_Hospital")
    start=actor(u.PlayerStart,"P1_Start_Berth",(DOCKX,-2080,354),90,"Start")
    put(start,player_start_tag="ETP1_Dock")
    data["isolated_alignment"]=grounds()
    sun=actor(u.DirectionalLight,"P1_Afternoon",(0,0,5000),-40,"Lighting")
    sun.set_actor_rotation(r(-40,-37),False)
    put(sun.get_editor_property("light_component"),mobility=u.ComponentMobility.MOVABLE,intensity=4.2, light_color=u.Color(255,232,196,255))
    sky=actor(u.SkyLight,"P1_Sky",(0,0,4500),folder="Lighting")
    put(sky.get_editor_property("light_component"),mobility=u.ComponentMobility.MOVABLE,real_time_capture=True,intensity=1.25)
    actor(u.SkyAtmosphere,"P1_Atmosphere",folder="Lighting")
    fog=actor(u.ExponentialHeightFog,"P1_Mist",(0,0,-2600),folder="Lighting")
    put(fog.get_component_by_class(u.ExponentialHeightFogComponent),fog_density=.012,fog_height_falloff=.24)
    # Explicit level package only, never SaveAll / never touching any other loaded map.
    if not u.EditorLoadingAndSavingUtils.save_packages([world.get_package()],True):raise RuntimeError("Cannot save ET-P1 package")
    report={"status":"PASS","map":MAP,"native_gamemode":"HoeEtP1GameMode","decks_cm":list(LEVELS),"pitch_m":[27,28],
            "shell_m":[22,20],"gates":len(gates),"sections_and_track":data,"package_bytes":MAP_DISK.stat().st_size,
            "map_sha256":hashlib.sha256(MAP_DISK.read_bytes()).hexdigest()}
    name=os.environ.get("ETP1_BUILD_RECEIPT","build_initial.json")
    if Path(name).name!=name or not name.endswith(".json"):raise ValueError("Receipt basename only")
    with (QA/name).open("x",encoding="utf-8") as f:json.dump(report,f,indent=2)
    u.log(f"[ET-P1] BUILD PASS {MAP}")


if __name__=="__main__":run()
