#!/usr/bin/env python3
"""Тело, одежда, доспехи, оружие и импланты персонажа: /Game/HOE/Art/Character/{Materials,Gear,Weapons} (docs/42 §5).

Запуск в редакторе UE 5.8:  py "E:/HOE_5/HOE_U/tools/ue-editor/build_character_gear.py"
HOE_GEAR_ONLY="Empire,Staff": только вещи, в имени которых есть одна из подстрок.

Одежда и доспехи: скиннед-меши на скелете манекена. Форма снята с поверхности тела со сдвигом наружу,
веса костей взяты у тех же вершин, поэтому вещь гнётся вместе с телом. Имя: SK_Gear_<Look>.
Железо не гнётся: каждая пластина целиком сидит на одной кости (skin_weights).
Оружие: статик-меши SM_Gear_<Look>. Ноль в ладони, +Z вдоль клинка или древка, лезвие и ствол на +Y.
Щит: ноль у ручки, лицом на +X, верх +Z.
Слот Accent перекрашивает C++ по качеству вещи.
Импланты: SK_Gear_<код образца>, у парных правый _0 и левый _1. Протезы рук и ног стоят на месте живых:
тело и одежду под ними срезает cut_mask() по custom primitive data 0..3, которую пишет HoeBodyComponent.

Пространство тела: стоит лицом на +Y, правая рука на -X, пол Z=0.
"""
import math
import os
import random
import sys

import unreal  # type: ignore

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dress_borpassazh_level as base  # noqa: E402

ART = "/Game/HOE/Art/Character"
BODY = "/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple"
SKELETON = "/Game/Characters/Mannequins/Meshes/SK_Mannequin"
Mesh = base.Mesh
U = unreal

# (цвет, шероховатость, металл, свечение)
SURFACES = {
    "Linen": ((0.360, 0.300, 0.215), 0.92, 0, 0),
    "Canvas": ((0.205, 0.160, 0.098), 0.82, 0, 0),
    "Leather": ((0.098, 0.046, 0.024), 0.50, 0, 0),
    "DarkLeather": ((0.036, 0.024, 0.018), 0.46, 0, 0),
    "Felt": ((0.120, 0.112, 0.100), 0.97, 0, 0),
    "GreenCloth": ((0.044, 0.070, 0.050), 0.90, 0, 0),
    "TealCloth": ((0.040, 0.092, 0.092), 0.92, 0, 0),
    "RedCloth": ((0.260, 0.038, 0.030), 0.90, 0, 0),
    "Silk": ((0.014, 0.013, 0.018), 0.34, 0, 0),
    "Bone": ((0.440, 0.370, 0.255), 0.70, 0, 0),
    "Steel": ((0.180, 0.188, 0.200), 0.38, 1, 0),
    "DarkSteel": ((0.060, 0.064, 0.074), 0.36, 1, 0),
    "Brass": ((0.480, 0.285, 0.075), 0.34, 1, 0),
    "Copper": ((0.420, 0.150, 0.065), 0.36, 1, 0),
    "Wood": ((0.130, 0.068, 0.034), 0.66, 0, 0),
    "Oak": ((0.165, 0.092, 0.044), 0.55, 0, 0),
    "Hair": ((0.040, 0.024, 0.014), 0.72, 0, 0),
    "Skin": ((0.420, 0.225, 0.150), 0.58, 0, 0),
    "Black": ((0.006, 0.006, 0.007), 0.30, 0, 0),
    "Vein": ((0.060, 0.950, 0.880), 0.40, 0, 3.0),
    "Fire": ((1.000, 0.200, 0.030), 0.60, 0, 4.0),
    "Amber": ((1.000, 0.420, 0.050), 0.25, 0, 1.6),
    "Accent": ((0.200, 0.185, 0.170), 0.50, 1, 0),
}
# Отделка по качеству: обычное, необычное, редкое, эпическое, легендарное, уникальное.
GRADES = [
    ((0.160, 0.150, 0.140), 0.55, 1, 0.0),
    ((0.420, 0.170, 0.075), 0.42, 1, 0.0),
    ((0.560, 0.350, 0.095), 0.28, 1, 0.0),
    ((0.080, 0.620, 0.600), 0.30, 1, 0.35),
    ((0.950, 0.640, 0.160), 0.16, 1, 0.12),
    ((0.720, 0.045, 0.035), 0.22, 1, 0.30),
]


# ---------------------------------------------------------------------------
# Материалы
# ---------------------------------------------------------------------------
def material(name):
    path = "%s/Materials/%s" % (ART, name)
    mat = base.eal.load_asset(path) if base.eal.does_asset_exist(path) else None
    if mat is None:
        mat = U.AssetToolsHelpers.get_asset_tools().create_asset(name, ART + "/Materials", U.Material, U.MaterialFactoryNew())
    base.mel.delete_all_material_expressions(mat)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    return mat


def noise_node(mat, scale, y):
    tex = base.eal.load_asset("/Engine/EngineMaterials/Good64x64TilingNoiseHighFreq")
    uv = base._expr(mat, U.MaterialExpressionTextureCoordinate, -1100, y, u_tiling=scale, v_tiling=scale)
    s = base._expr(mat, U.MaterialExpressionTextureSample, -900, y, texture=tex, sampler_type=base._sampler(tex))
    base._link(uv, s, "UVs")
    return (s, "R")


CUT_HLSL = """
float3 q = float3(abs(P.x), P.y, P.z);
float arm = P.x < 0 ? C.x : C.y;
float leg = P.x < 0 ? C.z : A;
if (arm > 0.5 && q.x > 29 && q.z > 80 && dot(q - float3(35, -1.9, 120.9), float3(0.470, 0.646, -0.602)) > 1.5) return 0;
if (arm > 1.5)
{
    float3 d = q - float3(19, -2.6, 143.6), u = float3(0.576, 0.025, -0.817);
    float t = dot(d, u);
    if (t > 8.5 && t < 30 && length(d - u * t) < 10) return 0;
}
if (leg > 0.5)
{
    float3 d = q - float3(12.3, 2.6, 50.3), u = float3(0.043, -0.085, -0.995);
    float t = dot(d, u), r = length(d - u * t);
    if (t > 2 && r < (q.z < 13 ? 26 : 13)) return 0;
}
if (leg > 1.5)
{
    float3 d = q - float3(10, 2.6, 93.5), u = float3(0.053, 0, -0.9986);
    float t = dot(d, u);
    if (t > 14 && t < 46 && length(d - u * t) < 11.5) return 0;
}
return 1;
"""


def cut_mask(mat):
    """Срезать руку ниже локтя (1) или плеча (2) и ногу ниже колена (1) или бедра (2): там стоит протез."""
    ex = base._expr
    mat.set_editor_property("blend_mode", U.BlendMode.BLEND_MASKED)
    pos = ex(mat, U.MaterialExpressionPreSkinnedPosition, -2000, 1500)
    via = ex(mat, U.MaterialExpressionVertexInterpolator, -1800, 1500)
    base._link(pos, via, "")
    cut = ex(mat, U.MaterialExpressionVectorParameter, -1800, 1650, parameter_name="Cut", default_value=U.LinearColor(0, 0, 0, 0),
             use_custom_primitive_data=True, primitive_data_index=0)
    node = ex(mat, U.MaterialExpressionCustom, -1400, 1500, code=CUT_HLSL, output_type=U.CustomMaterialOutputType.CMOT_FLOAT1, description="HoeCut")
    pins = []
    for name in ("P", "C", "A"):
        pin = U.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    node.set_editor_property("inputs", pins)
    base._link(via, node, "P")
    base._link(cut, node, "C")
    base._link((cut, "A"), node, "A")
    base.mel.connect_material_property(node, "", U.MaterialProperty.MP_OPACITY_MASK)


def build_body_material():
    """Тело без доспехов: кожа, рубаха, штаны и ботинки по точке тела в позе скелета. Тлен: параметры Taint и TaintColor."""
    ex, op, P, mel = base._expr, base._op, U.MaterialProperty, base.mel
    mat = material("M_Hoe_Body")
    pos = ex(mat, U.MaterialExpressionPreSkinnedPosition, -2000, 0)
    via = ex(mat, U.MaterialExpressionVertexInterpolator, -1800, 0)
    base._link(pos, via, "")

    def axis(y, **ch):
        e = ex(mat, U.MaterialExpressionComponentMask, -1600, y, **dict(dict(r=False, g=False, b=False, a=False), **ch))
        base._link(via, e, "")
        return e
    z = axis(200, b=True)
    side = ex(mat, U.MaterialExpressionAbs, -1450, 0)
    base._link(axis(0, r=True), side, "")

    def above(src, edge, y, k=2.0):
        d = op(mat, U.MaterialExpressionSubtract, -1250, y, src, None, const_b=edge)
        return base._saturate(mat, -1000, y, op(mat, U.MaterialExpressionMultiply, -1120, y, d, None, const_b=k))

    def flat(name, y):
        c = SURFACES[name][0]
        return ex(mat, U.MaterialExpressionConstant3Vector, -900, y, constant=U.LinearColor(c[0], c[1], c[2], 1))
    c = op(mat, U.MaterialExpressionLinearInterpolate, -700, 0, flat("DarkLeather", -300), flat("Felt", -200), above(z, 26, 0))
    c = op(mat, U.MaterialExpressionLinearInterpolate, -580, 0, c, flat("DarkLeather", -100), above(z, 96.5, 120))
    c = op(mat, U.MaterialExpressionLinearInterpolate, -460, 0, c, flat("Linen", 0), above(z, 101, 240))
    skin = flat("Skin", 100)
    hands = above(side, 45.5, 360)
    head = above(z, 151.5, 480)
    bare = base._saturate(mat, -800, 420, op(mat, U.MaterialExpressionAdd, -880, 420, hands, head))
    c = op(mat, U.MaterialExpressionLinearInterpolate, -340, 0, c, skin, bare)
    grain = op(mat, U.MaterialExpressionLinearInterpolate, -340, 250, None, None, noise_node(mat, 14.0, 700), const_a=0.80, const_b=1.15)
    c = op(mat, U.MaterialExpressionMultiply, -220, 0, c, grain)
    taint = ex(mat, U.MaterialExpressionScalarParameter, -700, 900, parameter_name="Taint", default_value=0.0)
    tone = ex(mat, U.MaterialExpressionVectorParameter, -700, 1000, parameter_name="TaintColor", default_value=U.LinearColor(0.155, 0.048, 0.245, 1))
    soft = op(mat, U.MaterialExpressionMultiply, -500, 900, taint, None, const_b=0.6)
    mel.connect_material_property(op(mat, U.MaterialExpressionLinearInterpolate, -80, 0, c, tone, soft), "", P.MP_BASE_COLOR)
    vein = above(noise_node(mat, 3.0, 1200), 0.66, 1150, 8.0)
    glow = op(mat, U.MaterialExpressionMultiply, -300, 1000, op(mat, U.MaterialExpressionMultiply, -400, 1000, vein, taint), tone)
    mel.connect_material_property(op(mat, U.MaterialExpressionMultiply, -150, 1000, glow, None, const_b=4.0), "", P.MP_EMISSIVE_COLOR)
    mel.connect_material_property(op(mat, U.MaterialExpressionLinearInterpolate, -80, 300, None, None, bare, const_a=0.9, const_b=0.55), "", P.MP_ROUGHNESS)
    cut_mask(mat)
    mel.recompile_material(mat)
    base.eal.save_loaded_asset(mat, False)


def build_materials():
    ex, op, P, mel = base._expr, base._op, U.MaterialProperty, base.mel
    mat = material("M_Hoe_Gear")
    color = ex(mat, U.MaterialExpressionVectorParameter, -900, 0, parameter_name="Color", default_value=U.LinearColor(0.1, 0.1, 0.1, 1))
    grain = op(mat, U.MaterialExpressionLinearInterpolate, -650, 250, None, None, noise_node(mat, 9.0, 300), const_a=0.72, const_b=1.22)
    tint = op(mat, U.MaterialExpressionMultiply, -480, 200, (ex(mat, U.MaterialExpressionVertexColor, -900, 150), "R"), grain)
    mel.connect_material_property(op(mat, U.MaterialExpressionMultiply, -300, 50, color, tint), "", P.MP_BASE_COLOR)
    rough = ex(mat, U.MaterialExpressionScalarParameter, -650, 450, parameter_name="Roughness", default_value=0.8)
    mel.connect_material_property(op(mat, U.MaterialExpressionMultiply, -300, 420, rough, grain), "", P.MP_ROUGHNESS)
    mel.connect_material_property(ex(mat, U.MaterialExpressionScalarParameter, -500, 560, parameter_name="Metallic", default_value=0.0), "", P.MP_METALLIC)
    glow = ex(mat, U.MaterialExpressionScalarParameter, -500, 660, parameter_name="EmissiveStrength", default_value=0.0)
    mel.connect_material_property(op(mat, U.MaterialExpressionMultiply, -300, 640, color, glow), "", P.MP_EMISSIVE_COLOR)
    cut_mask(mat)
    mel.recompile_material(mat)
    base.eal.save_loaded_asset(mat, False)

    build_body_material()
    out = {}
    table = dict(SURFACES)
    for i, v in enumerate(GRADES):
        table["Grade%d" % i] = v
    for slot, (rgb, r, met, em) in table.items():
        name = "MI_Gear_" + slot
        path = "%s/Materials/%s" % (ART, name)
        mi = base.eal.load_asset(path) if base.eal.does_asset_exist(path) else None
        if mi is None:
            mi = U.AssetToolsHelpers.get_asset_tools().create_asset(
                name, ART + "/Materials", U.MaterialInstanceConstant, U.MaterialInstanceConstantFactoryNew())
        mel.set_material_instance_parent(mi, mat)
        mel.set_material_instance_vector_parameter_value(mi, "Color", U.LinearColor(rgb[0], rgb[1], rgb[2], 1))
        for pn, pv in (("Roughness", r), ("Metallic", met), ("EmissiveStrength", em)):
            mel.set_material_instance_scalar_parameter_value(mi, pn, pv)
        mel.update_material_instance(mi)
        base.eal.save_loaded_asset(mi, False)
        out[slot] = mi
    return out


# ---------------------------------------------------------------------------
# Поверхность тела
# ---------------------------------------------------------------------------
JOINTS = {
    "upperarm": ((19.0, -2.6, 143.6), (35.0, -1.9, 120.9)),
    "lowerarm": ((35.0, -1.9, 120.9), (47.8, 15.7, 104.5)),
    "hand": ((47.8, 15.7, 104.5), (60.0, 31.0, 91.0)),
    "thigh": ((10.0, 2.6, 93.5), (12.3, 2.6, 50.3)),
    "calf": ((12.3, 2.6, 50.3), (14.1, -1.0, 8.2)),
}


def sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def add(a, b, k=1.0):
    return (a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def unit(a):
    ln = math.sqrt(dot(a, a)) or 1.0
    return (a[0] / ln, a[1] / ln, a[2] / ln)


def label_of(bone):
    for key, name in (("spine", "torso"), ("clavicle", "torso"), ("pelvis", "pelvis"), ("neck", "neck"), ("head", "head"),
                      ("upperarm", "upperarm"), ("lowerarm", "lowerarm"), ("hand", "hand"), ("thigh", "thigh"),
                      ("calf", "calf"), ("foot", "foot"), ("ball", "foot")):
        if bone.startswith(key):
            return name
    if any(bone.startswith(k) for k in ("thumb", "index", "middle", "ring", "pinky")):
        return "finger"
    return "torso"


def mix(items):
    """Сложить веса костей [(веса, доля)] и привести сумму к единице."""
    out = {}
    for w, k in items:
        for bone, v in w.items():
            out[bone] = out.get(bone, 0.0) + v * k
    top = sorted(out.items(), key=lambda e: -e[1])[:8]
    total = sum(v for _, v in top) or 1.0
    return {bone: v / total for bone, v in top if v > 0.004 * total}


class Body:
    """Вершины манекена: точка, нормаль, часть тела и доля длины кости."""

    def __init__(self):
        sk = base.eal.load_asset(BODY)
        self.dyn = U.new_object(U.DynamicMesh)
        lod = U.GeometryScriptMeshReadLOD()
        lod.set_editor_property("lod_index", 2)
        U.GeometryScript_AssetUtils.copy_mesh_from_skeletal_mesh(sk, self.dyn, U.GeometryScriptCopyMeshFromAssetOptions(), lod)
        lst = U.GeometryScript_List
        got = self.dyn.get_all_vertex_positions(False)
        self.V = [p.to_tuple() for p in lst.convert_vector_list_to_array(self.pick(got, U.GeometryScriptVectorList))]
        got = self.dyn.get_all_triangle_indices(False)
        self.T = [(t.x, t.y, t.z) for t in lst.convert_triangle_list_to_array(self.pick(got, U.GeometryScriptTriangleList))]
        names = {}
        for info in self.pick(self.dyn.get_all_bones_info(), U.Array):
            names[info.get_editor_property("index")] = str(info.get_editor_property("name"))
        self.L, self.t = [], []
        for i in range(len(self.V)):
            w = self.pick(self.dyn.get_largest_vertex_bone_weight(i), U.GeometryScriptBoneWeight)
            self.L.append(label_of(names.get(w.get_editor_property("bone_index"), "spine")))
        self.bones = {n: i for i, n in names.items()}
        self.W = []
        for i in range(len(self.V)):
            got = self.pick(self.dyn.get_vertex_bone_weights(i), U.Array)
            self.W.append(mix([({names[w.get_editor_property("bone_index")]: w.get_editor_property("weight") for w in got}, 1.0)]))
        for _ in range(4):
            self.split(2.6)
        for lab, p in zip(self.L, self.V):
            seg = JOINTS.get("hand" if lab == "finger" else lab)
            t = 0.0
            if seg:
                d = sub(seg[1], seg[0])
                t = dot(sub((abs(p[0]), p[1], p[2]), seg[0]), d) / dot(d, d)
            self.t.append(t)
        self.N = self.normals(self.V, self.T)
        self.near = {}
        for a, b, c in self.T:
            for i, j in ((a, b), (b, c), (c, a)):
                self.near.setdefault(i, set()).add(j)
                self.near.setdefault(j, set()).add(i)

    def split(self, longest):
        """Разрезать длинные рёбра: иначе край вещи идёт зубцами крупных треугольников."""
        mid = {}

        def cut(a, b):
            key = (a, b) if a < b else (b, a)
            if key not in mid:
                d = sub(self.V[a], self.V[b])
                if dot(d, d) <= longest * longest:
                    mid[key] = None
                else:
                    mid[key] = len(self.V)
                    self.V.append(add(self.V[b], d, 0.5))
                    self.L.append(self.L[a])
                    self.W.append(mix([(self.W[a], 1.0), (self.W[b], 1.0)]))
            return mid[key]
        out = []
        for a, b, c in self.T:
            for _ in range(3):  # поворот до известного случая
                x, y, z = cut(a, b), cut(b, c), cut(c, a)
                if (x is None) == (y is None) == (z is None) and (x is None) == (z is None):
                    break
                if x is not None and z is None:
                    break
                a, b, c = b, c, a
            if x is None and y is None and z is None:
                out.append((a, b, c))
            elif x is not None and y is not None and z is not None:
                out += [(a, x, z), (x, b, y), (z, y, c), (x, y, z)]
            elif y is None:
                out += [(a, x, c), (x, b, c)]
            else:
                out += [(x, b, y), (a, x, y), (a, y, c)]
        self.T = out

    @staticmethod
    def pick(got, cls):
        for item in got if isinstance(got, tuple) else (got,):
            if isinstance(item, cls):
                return item
        raise RuntimeError("нет %s в ответе" % cls)

    @staticmethod
    def normals(V, T):
        N = [(0.0, 0.0, 0.0)] * len(V)
        for a, b, c in T:
            n = cross(sub(V[c], V[a]), sub(V[b], V[a]))
            for i in (a, b, c):
                N[i] = add(N[i], n)
        return [unit(n) for n in N]

    def surf(self, x, z, side=1, parts=("torso", "pelvis")):
        """Y поверхности спереди (side=1) или сзади (-1) в точке x, z."""
        best = None
        for i, p in enumerate(self.V):
            if self.L[i] in parts and abs(p[0] - x) < 4 and abs(p[2] - z) < 4:
                best = p[1] * side if best is None else max(best, p[1] * side)
        return (best if best is not None else 10.0) * side


class Wear(Mesh):
    """Вещь на теле: оболочки по поверхности плюс обычные детали."""

    def __init__(self, body, seed=1):
        Mesh.__init__(self, seed)
        self.b = body
        self.src = {}  # материал -> {вершина: номер вершины тела или готовые веса}

    def shell(self, mat, where, off, smooth=9, rim=1.2, shade=0.9):
        """where(часть, доля, точка) выбирает поверхность, off: сдвиг наружу (число или функция с теми же аргументами)."""
        b = self.b
        pick = [where(b.L[i], b.t[i], b.V[i]) for i in range(len(b.V))]
        tris = [t for t in b.T if pick[t[0]] and pick[t[1]] and pick[t[2]]]
        if not tris:
            raise RuntimeError("пустая оболочка " + mat)
        used = sorted({i for t in tris for i in t})
        P = {}
        for i in used:
            o = off(b.L[i], b.t[i], b.V[i]) if callable(off) else off
            P[i] = add(b.V[i], b.N[i], o)
        # Ткань и железо не повторяют каждую мышцу: сгладить, но не внутрь тела.
        keep = {i: P[i] for i in used}
        for _ in range(smooth):
            Q = {}
            for i in used:
                ring = [j for j in b.near[i] if j in P]
                if len(ring) < 3:
                    Q[i] = P[i]
                    continue
                m = (0.0, 0.0, 0.0)
                for j in ring:
                    m = add(m, P[j], 1.0 / len(ring))
                q = add((P[i][0] * 0.45, P[i][1] * 0.45, P[i][2] * 0.45), m, 0.55)
                low = dot(sub(q, keep[i]), b.N[i])
                Q[i] = add(q, b.N[i], -low) if low < 0 else q
            P = Q
        # Край: ровная линия вместо зубцов.
        edges = {}
        for a, c, d in tris:
            for e in ((a, c), (c, d), (d, a)):
                edges[e] = 1
        border = [e for e in edges if (e[1], e[0]) not in edges]
        ends = {}
        for a, c in border:
            ends.setdefault(a, []).append(c)
            ends.setdefault(c, []).append(a)
        low = {i: add(b.V[i], b.N[i], -rim) for i in ends}
        for _ in range(6):
            for table in (P, low):
                moved = {i: add(add((0, 0, 0), table[i], 0.5), add(table[n[0]], table[n[1]]), 0.25) for i, n in ends.items() if len(n) == 2}
                table.update(moved)
        idx = {i: k for k, i in enumerate(used)}
        pos = [P[i] for i in used]
        T = [(idx[a], idx[c], idx[d]) for a, c, d in tris]
        nrm = Body.normals(pos, T)
        part = self.parts.setdefault(mat, ([], [], [], []))
        start = len(part[0])
        part[0].extend(pos)
        part[1].extend(nrm)
        part[2].extend(shade * (0.86 + 0.14 * math.sin(p[0] * 0.31 + p[2] * 0.23 + p[1] * 0.4)) for p in pos)
        part[3].extend((a + start, c + start, d + start) for a, c, d in T)
        src = self.src.setdefault(mat, {})
        src.update((start + k, i) for k, i in enumerate(used))
        # Толщина края до тела.
        for a, c in border:
            ia, ic = low[a], low[c]
            n = unit(add(cross(sub(ic, P[a]), sub(P[c], P[a])), (0, 0, 0)))
            k = len(part[0])
            src.update({k: a, k + 1: c, k + 2: c, k + 3: a})
            part[0].extend((P[a], P[c], ic, ia))
            part[1].extend((tuple(-v for v in n),) * 4)
            part[2].extend((shade * 0.6,) * 4)
            part[3].extend(((k, k + 2, k + 1), (k, k + 3, k + 2)))
        return self

    def both(self, fn):
        for s in (1, -1):
            fn(s)

    def limb(self, bone, t, s=1):
        a, c = JOINTS[bone]
        p = add(a, sub(c, a), t)
        return (p[0] * s, p[1], p[2])

    def cuff(self, mat, bone, t, r, w, s, sides=12, r2=None):
        self.tube(mat, self.limb(bone, t, s), self.limb(bone, t + w, s), r, r2 or r, sides)

    def hoop(self, mat, center, rx, ry, thick, sides=20, arc=(0.0, 360.0), tilt=0.0):
        """Кольцо вокруг тела в горизонтальной плоскости."""
        n = max(3, int(sides * (arc[1] - arc[0]) / 360.0))
        pts = []
        for k in range(n + 1):
            a = math.radians(arc[0] + (arc[1] - arc[0]) * k / n)
            pts.append((center[0] + rx * math.cos(a), center[1] + ry * math.sin(a), center[2] + tilt * math.sin(a)))
        for k in range(n):
            self.tube(mat, pts[k], pts[k + 1], thick, thick, 6)

    def skirt_cloth(self, mat, z0, z1, r0, r1, arc=(0.0, 360.0), y=1.5, folds=9, steps=5, sides=40):
        """Полы: рваный на складки конус от пояса вниз. Двусторонний."""
        start = len(self.parts[mat][0]) if mat in self.parts else 0
        rows = []
        for s in range(steps + 1):
            f = s / float(steps)
            row = []
            for k in range(sides + 1):
                a = math.radians(arc[0] + (arc[1] - arc[0]) * k / sides)
                w = 1.0 + 0.07 * f * math.sin(a * folds)
                rx, ry = (r0[i] + (r1[i] - r0[i]) * f for i in (0, 1))
                row.append((rx * w * math.cos(a), y + ry * w * math.sin(a), z0 + (z1 - z0) * f))
            rows.append(row)
        for s in range(steps):
            for k in range(sides):
                q = [rows[s][k], rows[s][k + 1], rows[s + 1][k + 1], rows[s + 1][k]]
                mid = (0, y, q[0][2])
                sh = 0.72 + 0.2 * math.sin(math.radians(arc[0] + (arc[1] - arc[0]) * k / sides) * folds)
                self.face(mat, q, mid, sh)
                inner = [add(p, unit((p[0], p[1] - y, 0)), -0.7) for p in q]
                far = (q[0][0] * 9, y + (q[0][1] - y) * 9, q[0][2])
                self.face(mat, inner, far, 0.4)
        # Полы ведут обе ноги: посередине поровну, к бокам своя, у пояса таз.
        src, pos = self.src.setdefault(mat, {}), self.parts[mat][0]
        for k in range(start, len(pos)):
            f = min(1.0, max(0.0, (z0 - pos[k][2]) / 45.0))
            u = min(1.0, max(0.0, (pos[k][0] + 15.0) / 30.0))
            leg, left = 0.85 * f * (2 - f), u * u * (3 - 2 * u)
            src[k] = {"pelvis": 1 - leg, "thigh_l": leg * left, "thigh_r": leg * (1 - left)}

    def hold(self, weights, fn):
        """Всё, что построит fn, сидит на этих костях."""
        was = {mat: len(p[0]) for mat, p in self.parts.items()}
        fn()
        for mat, p in self.parts.items():
            self.src.setdefault(mat, {}).update((k, weights) for k in range(was.get(mat, 0), len(p[0])))

    def rivets(self, mat, pts, r=0.7):
        for p in pts:
            self.box(mat, p, (r * 1.6, r * 1.6, r * 1.6), 45)

    def wheel_sign(self, mat, at, r, side=1, spokes=8, thick=0.8):
        """Колесо Державы в плоскости XZ."""
        for k in range(16):
            a, c = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
            self.tube(mat, (at[0] + r * math.cos(a), at[1], at[2] + r * math.sin(a)),
                      (at[0] + r * math.cos(c), at[1], at[2] + r * math.sin(c)), thick, thick, 5)
        for k in range(spokes):
            a = 2 * math.pi * k / spokes
            self.tube(mat, at, (at[0] + r * math.cos(a), at[1], at[2] + r * math.sin(a)), thick * 0.7, thick * 0.7, 4)
        self.tube(mat, at, (at[0], at[1] + side * 1.6, at[2]), r * 0.24, r * 0.16, 8)

    def cog_sign(self, mat, at, r, side=1, eye="Black"):
        """Печать Синода: одиннадцать зубцов и сомкнутое око."""
        self.tube(mat, (at[0], at[1] - side, at[2]), (at[0], at[1] + side * 0.8, at[2]), r, r * 0.94, 22)
        for k in range(11):
            a = math.pi / 2 + 2 * math.pi * k / 11
            c, s = math.cos(a), math.sin(a)
            self.tube(mat, (at[0] + r * 0.9 * c, at[1], at[2] + r * 0.9 * s), (at[0] + r * 1.25 * c, at[1], at[2] + r * 1.25 * s), r * 0.15, r * 0.12, 4)
        y = at[1] + side * 1.2
        for k in range(6):
            a, c = math.pi + math.pi * k / 6, math.pi + math.pi * (k + 1) / 6
            self.tube(eye, (at[0] + r * 0.6 * math.cos(a), y, at[2] + r * (0.1 + 0.32 * math.sin(a))),
                      (at[0] + r * 0.6 * math.cos(c), y, at[2] + r * (0.1 + 0.32 * math.sin(c))), r * 0.07, r * 0.07, 4)


# --- Выборки поверхности ---------------------------------------------------
def face_zone(p):
    """Лицо: перед головы от подбородка до лба."""
    return p[1] > 5.5 and 157 < p[2] < 173 and abs(p[0]) < 8.5


def is_head(l, p):
    return l == "head" or (l == "neck" and p[2] > 158)


def hair(m):
    m.shell("Hair", lambda l, t, p: is_head(l, p) and not (p[1] > 4.5 and p[2] < 174) and not (p[2] < 160), 0.9, 2)


def features(m):
    """Глаза, брови, нос: у манекена лица нет."""
    y = max(p[1] for i, p in enumerate(m.b.V) if m.b.L[i] == "head" and 164 < p[2] < 169)
    for s in (1, -1):
        m.blob("Bone", (s * 3.1, y - 1.9, 167.6), (1.45, 1.2, 0.85), 10, 6, 0)
        m.blob("Black", (s * 3.1, y - 1.0, 167.6), (0.62, 0.5, 0.62), 8, 5, 0)
        m.tube("Hair", (s * 1.5, y - 0.4, 169.6), (s * 4.9, y - 1.7, 169.9), 0.5, 0.32, 5)
    m.tube("Skin", (0, y - 1.0, 168.6), (0, y + 1.3, 164.4), 0.75, 1.25, 7)
    m.tube("Skin", (-1.7, y - 0.2, 161.0), (1.7, y - 0.2, 161.0), 0.5, 0.5, 5)


def body_base(m):
    hair(m)
    features(m)


def carver_hood(m):
    features(m)
    m.shell("Canvas", lambda l, t, p: is_head(l, p) and not face_zone(p) and p[2] > 155, lambda l, t, p: 2.6 + (1.2 if p[1] < -6 else 0))
    m.shell("Leather", lambda l, t, p: is_head(l, p) and p[0] > 1 and p[2] > 168 and not face_zone(p), 3.3)
    m.shell("RedCloth", lambda l, t, p: (l in ("neck", "torso", "head")) and 147 < p[2] < 161 and abs(p[0]) < 11 and not (p[1] > 7 and p[2] > 158), 2.8, 4)
    m.hoop("Accent", (0, 1.5, 149), 9.5, 9.5, 0.8, 18)


def carver_jacket(m):
    up = lambda l, t, p: l in ("torso", "upperarm", "pelvis") and p[2] < 152 or (l == "lowerarm" and t < 0.72)
    skirt = lambda l, t, p: 2.0 + (1.8 if l in ("pelvis", "thigh") else 0)
    m.shell("Leather", lambda l, t, p: up(l, t, p) or (l == "thigh" and t < 0.18), skirt)
    m.shell("Canvas", lambda l, t, p: l == "torso" and p[0] > 4 and p[2] < 128, 2.5)
    m.shell("Felt", lambda l, t, p: l == "upperarm" and p[0] < 0 and 0.25 < t < 0.75, 2.6)
    m.shell("RedCloth", lambda l, t, p: l == "torso" and p[0] < -5 and p[2] > 122 and p[1] > 0 and p[2] < 136, 2.6)
    m.shell("Canvas", lambda l, t, p: l == "lowerarm" and p[0] > 0 and 0.2 < t < 0.5, 2.6)
    m.shell("DarkLeather", lambda l, t, p: l in ("pelvis", "torso") and 100 < p[2] < 106, 3.6, 1)
    y = m.b.surf(0, 103)
    m.box("Accent", (0, y + 4.2, 103), (6, 1.6, 5))
    for s in (1, -1):
        m.box("DarkLeather", (s * 12, m.b.surf(s * 12, 100) + 4.5, 98), (6, 4, 7))
        m.box("Accent", (s * 12, m.b.surf(s * 12, 100) + 6.7, 98.5), (1.6, 0.8, 1.6))
    for k in range(5):
        m.box("Accent", (2.0, m.b.surf(2, 112 + k * 7) + 2.8, 112 + k * 7), (1.6, 1.0, 1.6))


def carver_wraps(m):
    m.shell("Linen", lambda l, t, p: (l == "lowerarm" and t > 0.3) or (l == "hand"),
            lambda l, t, p: 1.0 + 0.5 * math.sin(t * 34) if l == "lowerarm" else 0.7, 0)
    m.both(lambda s: m.cuff("Accent", "lowerarm", 0.36, 5.4, 0.05, s))
    m.both(lambda s: m.cuff("Leather", "lowerarm", 0.82, 4.4, 0.09, s))


def boots(m, mat, top, off=1.3, sole="DarkLeather"):
    m.shell(mat, lambda l, t, p: (l == "calf" and t > top) or l == "foot", lambda l, t, p: off if l == "calf" else off * 0.8)
    m.shell(sole, lambda l, t, p: l == "foot" and p[2] < 3.2, off + 0.6, 1)


def carver_boots(m):
    m.shell("Canvas", lambda l, t, p: l in ("thigh",) and t > 0.3 or (l == "calf" and t < 0.4), 1.2)
    boots(m, "Felt", 0.3, 1.7)
    m.both(lambda s: m.cuff("Leather", "calf", 0.34, 7.4, 0.06, s))
    m.both(lambda s: m.cuff("Accent", "calf", 0.72, 5.6, 0.04, s))


def echo_mask(m):
    m.shell("TealCloth", lambda l, t, p: (is_head(l, p) or l == "neck") and not face_zone(p), lambda l, t, p: 2.8 + (1.5 if p[1] < -5 else 0))
    m.shell("Bone", lambda l, t, p: l == "head" and p[1] > 4.5 and 156 < p[2] < 174, 1.8, 5)
    y = max(p[1] for i, p in enumerate(m.b.V) if m.b.L[i] == "head")
    for s in (1, -1):
        m.box("Black", (s * 3.3, y + 1.6, 167.5), (3.2, 2.4, 1.1), s * -12)
    m.tube("Vein", (0, y + 2.0, 170), (0, y + 2.1, 175), 0.35, 0.35, 5)
    m.tube("Vein", (0, y + 2.4, 158), (0, y + 2.4, 164), 0.35, 0.35, 5)
    m.hoop("Accent", (0, 2.0, 174.5), 10.2, 12.2, 0.7, 22)


def echo_robe(m):
    m.shell("TealCloth", lambda l, t, p: l in ("torso", "pelvis", "upperarm") and p[2] < 153 or (l == "lowerarm" and t < 0.3), lambda l, t, p: 2.6)
    m.skirt_cloth("TealCloth", 101, 34, (20.0, 16.0), (31.0, 29.0))
    m.shell("Felt", lambda l, t, p: l == "torso" and p[2] > 141 and abs(p[0]) < 17, 3.8, 4)
    for k, z in enumerate((101, 103.4)):
        m.hoop("Linen", (0, 2, z), 20.4, 17.0, 1.1, 24, tilt=1.5 - 3 * k)
    y = m.b.surf(0, 100) + 6
    for x, d in ((2, 30), (5, 24)):
        m.tube("Linen", (x, y, 101), (x + 1, y + 3, 101 - d), 0.8, 0.9, 6)
        m.tube("Accent", (x + 1, y + 3, 101 - d), (x + 1, y + 3, 97 - d), 1.4, 1.0, 8)
    z = 131
    y = m.b.surf(0, z) + 3.2
    for s in (1, -1):  # камертон на груди
        m.tube("Accent", (s * 2.2, y, z), (s * 2.2, y, z + 9), 0.6, 0.6, 6)
    m.tube("Accent", (-2.2, y, z), (2.2, y, z), 0.6, 0.6, 6)
    m.tube("Accent", (0, y, z), (0, y - 0.5, z - 7), 0.6, 0.6, 6)


def echo_sleeves(m):
    m.shell("TealCloth", lambda l, t, p: l == "lowerarm" and 0.1 < t < 0.95, lambda l, t, p: 2.0 + 4.5 * max(0.0, t) ** 2, 2, 0.4)
    m.shell("Linen", lambda l, t, p: l == "hand", 0.7, 1)
    for k in range(4):
        m.both(lambda s: m.cuff("Accent" if k == 0 else "Linen", "lowerarm", 0.2 + 0.11 * k, 6.5, 0.025, s))


def echo_skirt(m):
    m.shell("Felt", lambda l, t, p: l == "thigh" and t > 0.1, 1.2)
    m.shell("Linen", lambda l, t, p: l == "calf", lambda l, t, p: 1.1 + 0.5 * math.sin(t * 40), 0)
    m.shell("Felt", lambda l, t, p: l == "foot", 1.2)
    m.both(lambda s: m.cuff("Accent", "calf", 0.08, 7.0, 0.05, s))


def tinker_goggles(m):
    hair(m)
    features(m)
    y = max(p[1] for i, p in enumerate(m.b.V) if m.b.L[i] == "head" and 164 < p[2] < 169)
    m.hoop("Leather", (0, 1.5, 168), 9.2, y - 1.0, 1.1, 22)
    for s in (1, -1):
        m.tube("Brass", (s * 3.5, y - 2.5, 167.6), (s * 3.7, y + 2.6, 167.6), 2.9, 2.5, 14)
        m.tube("Accent", (s * 3.7, y + 2.2, 167.6), (s * 3.7, y + 3.0, 167.6), 2.9, 2.9, 14)
        m.tube("Vein" if s < 0 else "Black", (s * 3.7, y + 2.9, 167.6), (s * 3.7, y + 3.2, 167.6), 2.0, 2.0, 12)
    m.tube("Brass", (-8.0, y - 4, 171), (-6.5, y + 3, 171), 1.6, 1.4, 10)
    m.tube("Fire", (-6.5, y + 3, 171), (-6.5, y + 3.2, 171), 1.0, 1.0, 10)
    m.shell("Canvas", lambda l, t, p: l in ("neck", "torso") and 146 < p[2] < 157 and abs(p[0]) < 11, 2.2, 4)


def tinker_apron(m):
    m.shell("Linen", lambda l, t, p: l in ("torso", "pelvis", "upperarm") and p[2] < 151, 1.1)
    m.shell("Canvas", lambda l, t, p: l in ("torso", "pelvis") and p[1] > -1 and abs(p[0]) < 15 and p[2] < 142, 2.6, 4)
    m.skirt_cloth("Canvas", 100, 48, (19.0, 16.5), (25.0, 23.0), arc=(28, 152), folds=5)
    m.shell("Brass", lambda l, t, p: l == "torso" and p[1] > 3 and abs(p[0]) < 11.5 and 119 < p[2] < 139, 3.4, 6)
    m.rivets("Accent", [(x, m.b.surf(x, z) + 4.1, z) for z in (121, 137) for x in (-9, -3, 3, 9)])
    for s in (1, -1):
        m.shell("Leather", lambda l, t, p: l == "torso" and 7 < p[0] * s < 11 and p[2] > 112, 2.9, 2)
    m.shell("Leather", lambda l, t, p: l in ("pelvis", "torso") and 101 < p[2] < 106, 3.4, 1)
    for x, h, mat in ((-13, 12, "Steel"), (-9, 9, "Brass"), (11, 11, "Steel"), (14, 8, "Copper")):  # инструмент на поясе
        y = m.b.surf(x, 103) + 4.6
        m.tube(mat, (x, y, 106), (x, y, 106 - h), 0.8, 0.5, 6)
        m.box("Leather", (x, y - 0.4, 102), (3, 2.2, 4))
    m.box("Accent", (0, m.b.surf(0, 103) + 4.0, 103.5), (5, 1.4, 4.4))


def tinker_gloves(m):
    m.shell("Leather", lambda l, t, p: l in ("hand", "finger"), 0.7, 1)
    m.shell("Leather", lambda l, t, p: l == "lowerarm" and t > 0.32, lambda l, t, p: 1.4 + 2.6 * (1 - t), 2)
    m.both(lambda s: m.cuff("Accent", "lowerarm", 0.32, 7.3, 0.05, s, r2=7.0))
    m.shell("Brass", lambda l, t, p: l == "lowerarm" and 0.5 < t < 0.82 and p[2] > 109, 3.0, 3)


def knee(m, mat, off=2.6):
    m.shell(mat, lambda l, t, p: ((l == "thigh" and t > 0.88) or (l == "calf" and t < 0.16)) and p[1] > 2.0, off, 3)


def tinker_greaves(m):
    m.shell("Canvas", lambda l, t, p: l == "thigh" and t > 0.04 or (l == "calf" and t < 0.5), 1.5)
    knee(m, "Brass", 3.2)
    m.both(lambda s: m.tube("Accent", (s * 12.3, 11.5, 50.5), (s * 12.3, 13.0, 50.5), 2.2, 1.6, 10))
    boots(m, "Leather", 0.4, 1.6)
    for t in (0.5, 0.68, 0.86):
        m.both(lambda s: m.cuff("DarkLeather", "calf", t, 6.6 - 2.2 * (t - 0.5), 0.04, s))


def track_cap(m):
    hair(m)
    features(m)
    m.shell("DarkSteel", lambda l, t, p: l == "head" and p[2] > 171.5, 2.6, 5)
    m.hoop("Steel", (0, 2.0, 171.8), 11.0, 13.0, 1.0, 26)
    m.tube("Steel", (0, 2, 171.2), (0, 2, 172.4), 13.4, 11.8, 24)
    m.box("Leather", (0, -9.2, 166), (15, 1.6, 11))
    y = 14.0
    m.tube("Accent", (0, y, 175.0), (0, y - 0.4, 179.0), 2.2, 0.9, 10)  # колокол в петле
    m.tube("Accent", (0, y, 174.2), (0, y, 175.0), 2.5, 2.3, 10)
    for k in range(10):
        a, c = 2 * math.pi * k / 10, 2 * math.pi * (k + 1) / 10
        m.tube("Brass", (3.6 * math.cos(a), y - 0.6, 177 + 3.6 * math.sin(a)), (3.6 * math.cos(c), y - 0.6, 177 + 3.6 * math.sin(c)), 0.4, 0.4, 4)


def track_brigandine(m):
    m.shell("GreenCloth", lambda l, t, p: l in ("torso", "pelvis") and p[2] < 150 or (l == "thigh" and t < 0.2), lambda l, t, p: 2.8 + (1.2 if l != "torso" else 0), 5)
    m.shell("GreenCloth", lambda l, t, p: l == "upperarm" or (l == "lowerarm" and t < 0.2), 1.6)
    m.shell("DarkSteel", lambda l, t, p: l == "upperarm" and t < 0.5 and dot(sub(p, (0, p[1], 100)), (1 if p[0] > 0 else -1, 0, 0.9)) > 55, 3.4, 4)
    pts = []
    for z in range(108, 146, 7):
        for x in range(-12, 13, 6):
            for side in (1, -1):
                pts.append((x, m.b.surf(x, z, side) + side * 3.6, z))
    m.rivets("Brass", pts, 0.65)
    m.shell("Leather", lambda l, t, p: l in ("pelvis", "torso") and 100 < p[2] < 106, 4.2, 1)
    m.box("Accent", (0, m.b.surf(0, 103) + 4.8, 103), (6.5, 1.6, 5.5))
    m.shell("Leather", lambda l, t, p: l in ("torso", "neck") and 146 < p[2] < 153 and abs(p[0]) < 12, 3.2, 4)
    m.box("Accent", (7, m.b.surf(7, 138) + 4.2, 138), (4, 1, 4), 0)


def track_gauntlets(m):
    m.shell("DarkLeather", lambda l, t, p: l in ("hand", "finger"), 1.0, 1)
    m.shell("Canvas", lambda l, t, p: l == "lowerarm" and t > 0.45, lambda l, t, p: 2.0 + 1.6 * (1 - t), 2)
    m.both(lambda s: m.cuff("Steel", "lowerarm", 0.45, 7.0, 0.1, s, r2=6.6))
    m.both(lambda s: m.cuff("Accent", "lowerarm", 0.9, 4.8, 0.06, s))


def track_boots(m):
    m.shell("GreenCloth", lambda l, t, p: l == "thigh" and t > 0.06 or (l == "calf" and t < 0.45), 1.5)
    knee(m, "Leather", 2.4)
    boots(m, "DarkLeather", 0.22, 1.9, "Steel")
    m.shell("Steel", lambda l, t, p: l == "foot" and p[1] > 13, 1.9, 2)
    m.both(lambda s: m.cuff("Accent", "calf", 0.24, 7.6, 0.05, s))


def empire_helm(m):
    m.shell("Steel", lambda l, t, p: l == "head" or (l == "neck" and p[2] > 154), 3.2, 9)
    ymax = max(p[1] for i, p in enumerate(m.b.V) if m.b.L[i] == "head") + 3.4
    m.box("DarkSteel", (0, ymax - 0.9, 163.5), (13, 2.6, 13))
    m.box("Black", (0, ymax + 0.3, 168), (11.5, 1.2, 1.5))
    for k in range(4):
        for s in (1, -1):
            m.box("Black", (s * (2 + k * 1.1), ymax + 0.4, 160 + k * 0.1), (0.5, 0.6, 4))
    m.hoop("Accent", (0, 1.8, 171.5), 12.0, 13.6, 0.9, 24)
    m.tube("Steel", (0, 0, 182), (0, 0, 187), 2.6, 2.0, 10)
    m.tube("Copper", (0, 0, 187), (0, 0, 188.2), 3.2, 3.2, 10)
    m.wheel_sign("Accent", (0, ymax + 0.2, 175.5), 3.4)
    for s in (1, -1):
        m.tube("Brass", (s * 10.5, 2, 166), (s * 13, 2, 166), 3.0, 2.4, 12)


def pauldron(m, mat, s, size, rim="Accent"):
    c = (s * 22.5, -2.5, 147)
    side = "_l" if s > 0 else "_r"
    for k in range(3):  # верхняя пластина на ключице, нижняя на плече
        f = 1 - 0.13 * k
        m.hold(mix([({"clavicle" + side: 1.0}, 2 - k), ({"upperarm" + side: 1.0}, k)]),
               lambda: m.blob(mat, (c[0] + s * 3.4 * k, c[1], c[2] - 5.0 * k), (size * f, size * 1.08 * f, size * 0.66 * f), 14, 8, 0))
    for k in range(9):
        a, b2 = math.radians(-75 + 150 * k / 9.0), math.radians(-75 + 150 * (k + 1) / 9.0)
        p = [(c[0] + s * (6.6 + size * 0.72 * math.cos(v)), c[1] + size * 0.95 * math.sin(v), c[2] - 12.5) for v in (a, b2)]
        m.hold({"upperarm" + side: 1.0}, lambda: m.tube(rim, p[0], p[1], 0.8, 0.8, 5))


def empire_cuirass(m):
    m.shell("DarkLeather", lambda l, t, p: l in ("upperarm", "pelvis") or (l == "lowerarm" and t < 0.2) or l == "torso" and p[2] < 151, 1.2)
    m.shell("Steel", lambda l, t, p: l == "torso" and 107 < p[2] < 147 and abs(p[0]) < 19, lambda l, t, p: 4.2 + (1.4 if p[1] > 0 else 0), 10)
    m.shell("DarkSteel", lambda l, t, p: l in ("torso", "pelvis") and 99 < p[2] < 109, 4.6, 3)
    m.shell("Steel", lambda l, t, p: l == "thigh" and t < 0.42 and abs(p[0]) > 5, lambda l, t, p: 4.6 + 4 * t, 4)
    m.shell("Accent", lambda l, t, p: l == "thigh" and 0.28 < t < 0.42 and abs(p[0]) > 5, 6.6, 3)
    for s in (1, -1):
        pauldron(m, "Steel", s, 11.5)
    y = m.b.surf(0, 131) + 6.6
    m.wheel_sign("Accent", (0, y, 130), 8.0, thick=0.95)
    m.rivets("Brass", [(x, m.b.surf(x, z) + 6.0, z) for z in (111, 144) for x in (-13, -6, 6, 13)])
    back = m.b.surf(0, 128, -1) - 5
    for s in (1, -1):  # котёл на спине
        m.tube("Copper", (s * 6.2, back - 5, 110), (s * 6.2, back - 5, 141), 5.4, 5.4, 14)
        m.blob("Copper", (s * 6.2, back - 5, 141), (5.4, 5.4, 4), 12, 6, 0)
        for z in (114, 126, 138):
            m.tube("DarkSteel", (s * 6.2, back - 5, z), (s * 6.2, back - 5, z + 1.8), 5.8, 5.8, 14)
        m.tube("Brass", (s * 6.2, back - 5, 144), (s * 17, back + 1, 152), 1.2, 1.2, 7)
    m.tube("DarkSteel", (0, back - 9, 139), (0, back - 11, 160), 2.2, 1.8, 10)
    m.tube("Fire", (0, back - 10.8, 116), (0, back - 11.4, 116), 2.6, 2.6, 10)
    m.hoop("Steel", (0, 0.5, 150), 12.5, 12.0, 2.2, 22)


def heavy_gloves(m, plate, cloth):
    m.shell(cloth, lambda l, t, p: l in ("hand", "finger"), 0.7, 1)
    m.shell(plate, lambda l, t, p: l == "lowerarm" and t > 0.16, lambda l, t, p: 2.4 + 1.6 * (1 - t), 5)
    m.shell(plate, lambda l, t, p: l == "hand" and p[2] > 99, 1.9, 3)
    m.both(lambda s: m.cuff("Accent", "lowerarm", 0.18, 8.2, 0.06, s))
    m.both(lambda s: m.cuff("Accent", "lowerarm", 0.86, 5.2, 0.06, s))


def empire_gauntlets(m):
    heavy_gloves(m, "Steel", "DarkLeather")
    m.both(lambda s: m.tube("Copper", add(m.limb("lowerarm", 0.28, s), (s * 5, -3, 3)), add(m.limb("lowerarm", 0.8, s), (s * 4, -2.4, 3)), 0.9, 0.9, 7))


def heavy_legs(m, plate, cloth):
    m.shell(cloth, lambda l, t, p: l == "thigh" and t > 0.02 or (l == "calf" and t < 0.3), 1.1)
    m.shell(plate, lambda l, t, p: l == "thigh" and 0.4 < t < 0.86, 2.6, 5)
    m.shell(plate, lambda l, t, p: l == "calf" and 0.16 < t < 0.95, 2.8, 6)
    knee(m, plate, 4.2)
    m.shell(plate, lambda l, t, p: l == "foot", 1.9, 3)
    m.shell("Black", lambda l, t, p: l == "foot" and p[2] < 2.5, 2.4, 1)
    m.both(lambda s: m.cuff("Accent", "calf", 0.17, 8.2, 0.05, s))


def empire_greaves(m):
    heavy_legs(m, "Steel", "DarkLeather")
    m.both(lambda s: m.tube("Brass", (s * 12.3, 13.0, 50.5), (s * 12.3, 14.6, 50.5), 2.8, 2.0, 12))
    m.both(lambda s: m.tube("Copper", (s * 20.5, 1, 45), (s * 20.0, -1, 18), 1.0, 1.0, 7))


def synod_helm(m):
    m.shell("Silk", lambda l, t, p: l in ("neck", "torso", "head") and 145 < p[2] < 162 and abs(p[0]) < 14, 2.4, 5)
    m.shell("Brass", lambda l, t, p: l == "head" and p[2] > 156, 3.0, 9)
    y = max(p[1] for i, p in enumerate(m.b.V) if m.b.L[i] == "head") + 3.0
    for s in (1, -1):
        m.box("Black", (s * 3.4, y - 0.2, 166.6), (4.2, 1.8, 1.0), s * -14)
        m.box("Accent", (s * 3.4, y + 0.3, 168.2), (5.2, 1.4, 0.8), s * -14)
    m.box("Brass", (0, y + 0.4, 163), (1.6, 2.0, 10))
    m.cog_sign("Accent", (0, y - 0.4, 173.8), 3.6)
    for k in range(11):  # венец из зубцов
        a = 2 * math.pi * k / 11 + math.pi / 2
        x, yy = 10.6 * math.cos(a), 2 + 11.8 * math.sin(a)
        m.tube("Accent", (x * 0.9, yy * 0.9, 175), (x, yy, 182), 1.5, 0.7, 4)


def synod_plate(m):
    m.shell("Silk", lambda l, t, p: l in ("upperarm", "pelvis") or (l == "lowerarm" and t < 0.3) or l == "torso" and p[2] < 151, 1.3)
    m.shell("Brass", lambda l, t, p: l == "torso" and 106 < p[2] < 147 and abs(p[0]) < 18.5, 3.2, 9)
    m.shell("Silk", lambda l, t, p: l == "torso" and abs(p[0]) < 8.5 and 104 < p[2] < 149, 4.2, 6)
    for arc in ((52, 128), (232, 308)):
        m.skirt_cloth("Silk", 105, 40, (21.5, 18.0), (30.0, 29.0), arc=arc, folds=4, sides=16)
    m.skirt_cloth("Silk", 104, 66, (20.0, 16.5), (25.0, 21.0), folds=12)
    for s in (1, -1):
        pauldron(m, "Brass", s, 9.5)
        m.tube("Accent", (s * 8.6, m.b.surf(8, 145) + 4.6, 145), (s * 8.6, m.b.surf(8, 110) + 4.6, 108), 0.6, 0.6, 6)
    m.cog_sign("Accent", (0, m.b.surf(0, 131) + 5.4, 131), 6.2)
    m.shell("DarkLeather", lambda l, t, p: l in ("pelvis", "torso") and 101 < p[2] < 106, 4.8, 1)
    m.box("Accent", (0, m.b.surf(0, 103) + 5.6, 103.5), (6, 1.4, 5))
    m.hoop("Brass", (0, 0.0, 151), 10.5, 10.5, 1.8, 22)


def synod_gauntlets(m):
    heavy_gloves(m, "Brass", "Silk")


def synod_greaves(m):
    heavy_legs(m, "Brass", "Silk")


# --- Импланты: видны и поверх одежды ---------------------------------------
def spot(m, bone, t, angle, r, s):
    """Точка вокруг оси конечности: доля длины, угол, радиус. Слева зеркально."""
    a, c = JOINTS[bone]
    d = unit(sub(c, a))
    u = unit(cross(d, (0, 0, 1) if abs(d[2]) < 0.9 else (0, 1, 0)))
    v = cross(d, u)
    p = add(add(add(a, sub(c, a), t), u, r * math.cos(angle)), v, r * math.sin(angle))
    return (p[0] * s, p[1], p[2])


def rods(m, mat, bone, t0, t1, n, r0, r1, thick, s, turn=0.0):
    for k in range(n):
        a = 2 * math.pi * k / n + turn
        m.tube(mat, spot(m, bone, t0, a, r0, s), spot(m, bone, t1, a, r1, s), thick, thick, 7)


def coil(m, mat, bone, t0, t1, turns, r, thick, s, r1=None):
    n = int(turns * 9)
    pts = [spot(m, bone, t0 + (t1 - t0) * k / n, 2 * math.pi * turns * k / n, r + ((r1 or r) - r) * k / n, s) for k in range(n + 1)]
    for p, q in zip(pts, pts[1:]):
        m.tube(mat, p, q, thick, thick, 5)


def strip(m, mat, pts, width, thick, x):
    """Лист рессоры: полоса шириной width по точкам (y, z)."""
    for (y0, z0), (y1, z1) in zip(pts, pts[1:]):
        ln = math.hypot(y1 - y0, z1 - z0) or 1.0
        ny, nz = -(z1 - z0) / ln * thick / 2, (y1 - y0) / ln * thick / 2
        mid = (x, (y0 + y1) / 2, (z0 + z1) / 2)
        l, r = x - width / 2, x + width / 2
        for k in (1, -1):
            m.face(mat, [(l, y0 + ny * k, z0 + nz * k), (r, y0 + ny * k, z0 + nz * k), (r, y1 + ny * k, z1 + nz * k), (l, y1 + ny * k, z1 + nz * k)], mid, 0.95)
        for e in (l, r):
            m.face(mat, [(e, y0 + ny, z0 + nz), (e, y0 - ny, z0 - nz), (e, y1 - ny, z1 - nz), (e, y1 + ny, z1 + nz)], mid, 0.7)


def on_side(p, s):
    return p[0] * s > 0


def arm_socket(m, s, mat="DarkLeather"):
    m.shell(mat, lambda l, t, p: on_side(p, s) and ((l == "upperarm" and t > 0.80) or (l == "lowerarm" and t < 0.14)), 1.7, 3)
    m.cuff("Accent", "lowerarm", 0.06, 5.9, 0.07, s)


def hand_shell(m, s, palm, fingers, off=0.4):
    m.shell(palm, lambda l, t, p: on_side(p, s) and (l == "hand" or (l == "lowerarm" and t > 0.90)), off, 1)
    m.shell(fingers, lambda l, t, p: on_side(p, s) and l == "finger", off * 0.8, 0)


def hand_grip(s):
    """Стальная хватка: гладкая сталь Державы."""
    def make(m):
        arm_socket(m, s)
        m.shell("Steel", lambda l, t, p: on_side(p, s) and l == "lowerarm" and 0.08 < t < 0.62, 0.9, 6)
        m.shell("DarkSteel", lambda l, t, p: on_side(p, s) and l == "lowerarm" and t > 0.55, 0.0, 4)
        hand_shell(m, s, "Steel", "DarkSteel", 0.6)
        rods(m, "Steel", "lowerarm", 0.50, 0.98, 3, 4.6, 3.5, 0.65, s, 0.5)
        m.cuff("Accent", "lowerarm", 0.58, 5.2, 0.06, s)
        m.cuff("Accent", "lowerarm", 0.95, 3.9, 0.05, s)
    return make


def hand_scar(s):
    """Шовный шрам: кость и сырая жила вместо предплечья."""
    def make(m):
        arm_socket(m, s, "Leather")
        rods(m, "Bone", "lowerarm", 0.02, 1.0, 3, 2.9, 2.1, 1.05, s, 0.4)
        m.tube("Black", m.limb("lowerarm", 0.0, s), m.limb("lowerarm", 1.0, s), 1.3, 1.1, 8)
        coil(m, "Vein", "lowerarm", 0.10, 0.96, 2.6, 2.5, 0.62, s, 2.0)
        for t in (0.34, 0.64):
            m.cuff("DarkLeather", "lowerarm", t, 4.4 - t, 0.05, s)
        hand_shell(m, s, "DarkLeather", "Bone", 0.3)
        m.cuff("Accent", "lowerarm", 0.92, 3.7, 0.07, s)
        m.tube("Vein", spot(m, "lowerarm", 0.95, 1.2, 2.4, s), spot(m, "hand", 0.42, 1.2, 1.9, s), 0.5, 0.35, 6)
    return make


def hand_piston(s):
    """Латунное сухожилие: сквозная рука с возвратной пружиной."""
    def make(m):
        arm_socket(m, s)
        m.tube("Brass", m.limb("lowerarm", 0.04, s), m.limb("lowerarm", 0.40, s), 3.4, 2.7, 14)
        m.tube("Steel", m.limb("lowerarm", 0.38, s), m.limb("lowerarm", 1.0, s), 1.1, 1.1, 10)
        coil(m, "Copper", "lowerarm", 0.42, 0.86, 6, 2.4, 0.42, s)
        rods(m, "Brass", "lowerarm", 0.12, 0.96, 2, 4.0, 3.0, 0.6, s, 1.2)
        m.cuff("Accent", "lowerarm", 0.38, 3.9, 0.05, s)
        m.cuff("Accent", "lowerarm", 0.86, 3.6, 0.07, s)
        hand_shell(m, s, "Brass", "Brass", 0.3)
    return make


def hand_cleaver(s):
    """Кисть Жестянщика: вся рука от плеча, с приводом на локте."""
    def make(m):
        m.shell("DarkLeather", lambda l, t, p: on_side(p, s) and l == "upperarm" and 0.12 < t < 0.42, 1.8, 3)
        m.cuff("Accent", "upperarm", 0.36, 7.4, 0.07, s)
        m.shell("DarkSteel", lambda l, t, p: on_side(p, s) and ((l == "upperarm" and t > 0.34) or (l == "lowerarm" and t < 0.2)), 0.8, 6)
        rods(m, "Copper", "upperarm", 0.42, 0.90, 3, 6.4, 6.0, 0.85, s)
        m.shell("Copper", lambda l, t, p: on_side(p, s) and l == "lowerarm" and 0.12 < t < 0.94, lambda l, t, p: 2.9 - 0.8 * t, 6)
        e = m.limb("lowerarm", 0.0, s)
        for dx, mat, r in ((5.0, "Brass", 5.0), (6.6, "Accent", 3.6)):
            m.tube(mat, (e[0] + s * (dx - 1.4), e[1] - 1.5, e[2]), (e[0] + s * dx, e[1] - 1.5, e[2]), r, r, 16)
        for k in range(10):
            a = 2 * math.pi * k / 10
            m.box("Brass", (e[0] + s * 4.3, e[1] - 1.5 + 5.4 * math.cos(a), e[2] + 5.4 * math.sin(a)), (1.4, 1.5, 1.5))
        for t in (0.24, 0.5, 0.76):
            m.rivets("Steel", [spot(m, "lowerarm", t, 2 * math.pi * k / 7, 7.3 - 1.8 * t, s) for k in range(7)], 0.55)
        m.cuff("Accent", "lowerarm", 0.90, 5.6, 0.08, s)
        hand_shell(m, s, "DarkSteel", "Steel", 1.4)
    return make


def leg_socket(m, s, mat="DarkLeather"):
    m.shell(mat, lambda l, t, p: on_side(p, s) and ((l == "thigh" and t > 0.80) or (l == "calf" and t < 0.12)), 1.9, 3)
    m.cuff("Accent", "calf", 0.05, 7.6, 0.06, s)
    m.cuff("Steel", "thigh", 0.82, 8.6, 0.03, s)


def foot_shell(m, s, mat, sole, off=0.5):
    m.shell(mat, lambda l, t, p: on_side(p, s) and (l == "foot" or (l == "calf" and t > 0.90)), off, 2)
    m.shell(sole, lambda l, t, p: on_side(p, s) and l == "foot" and p[2] < 2.8, off + 0.5, 1)


def leg_quiet(s):
    """Костяная голень Резчика: кость, жила, войлочная подошва."""
    def make(m):
        leg_socket(m, s, "Leather")
        rods(m, "Bone", "calf", 0.04, 0.96, 3, 3.6, 2.3, 1.35, s, 0.5)
        m.tube("Black", m.limb("calf", 0.0, s), m.limb("calf", 0.96, s), 1.5, 1.2, 8)
        coil(m, "Vein", "calf", 0.10, 0.90, 3.0, 2.9, 0.6, s, 2.0)
        for t in (0.30, 0.55, 0.78):
            m.cuff("DarkLeather", "calf", t, 5.4 - 1.6 * t, 0.035, s)
        foot_shell(m, s, "DarkLeather", "Felt", 0.5)
        m.cuff("Accent", "calf", 0.90, 4.6, 0.05, s)
    return make


def leg_spring(s):
    """Рессорная стопа артели: листы вагонной рессоры вместо голени и ступни."""
    def make(m):
        leg_socket(m, s)
        x = 13.2 * s
        m.tube("DarkSteel", m.limb("calf", 0.04, s), m.limb("calf", 0.34, s), 4.8, 3.8, 14)
        m.cuff("Accent", "calf", 0.30, 4.8, 0.06, s)
        curve = [(1.5, 38), (-2.0, 32), (-5.8, 25), (-7.6, 18), (-6.6, 11), (-2.5, 5.5), (4.0, 2.0), (11.0, 1.0), (17.0, 1.9)]
        strip(m, "Steel", curve, 6.4, 1.1, x)
        strip(m, "DarkSteel", [(y + 1.2, z + 0.9) for y, z in curve[1:7]], 5.6, 0.9, x)
        strip(m, "Steel", [(y + 2.4, z + 1.8) for y, z in curve[1:5]], 4.8, 0.9, x)
        strip(m, "DarkLeather", [(y, z - 0.9) for y, z in curve[6:]], 6.8, 0.6, x)
        for y, z in ((-2.0, 32.6), (-6.2, 18.6)):
            m.box("Accent", (x, y, z), (7.6, 4.4, 2.0))
    return make


def leg_piston(s):
    """Поршневая нога Державы: цилиндр, шток, стальной сапог."""
    def make(m):
        leg_socket(m, s)
        m.shell("Steel", lambda l, t, p: on_side(p, s) and ((l == "thigh" and t > 0.9) or (l == "calf" and t < 0.14)) and p[1] > 2, 3.6, 3)
        m.tube("Steel", m.limb("calf", 0.05, s), m.limb("calf", 0.54, s), 6.0, 5.6, 18)
        m.tube("DarkSteel", m.limb("calf", 0.52, s), m.limb("calf", 0.58, s), 6.4, 6.4, 18)
        m.tube("Brass", m.limb("calf", 0.56, s), m.limb("calf", 0.95, s), 2.7, 2.7, 14)
        rods(m, "Copper", "calf", 0.12, 0.92, 2, 7.0, 5.0, 0.9, s)
        m.rivets("DarkSteel", [spot(m, "calf", 0.16, 2 * math.pi * k / 9, 6.1, s) for k in range(9)], 0.5)
        m.cuff("Accent", "calf", 0.34, 6.4, 0.06, s)
        foot_shell(m, s, "Steel", "Black", 1.5)
        m.cuff("Accent", "calf", 0.90, 5.4, 0.05, s)
    return make


def leg_strut(s):
    """Опора паломника: латунная ферма от бедра."""
    def make(m):
        m.shell("DarkLeather", lambda l, t, p: on_side(p, s) and l == "thigh" and 0.16 < t < 0.46, 1.7, 3)
        m.cuff("Accent", "thigh", 0.40, 9.4, 0.05, s)
        m.tube("DarkSteel", m.limb("thigh", 0.34, s), m.limb("thigh", 1.0, s), 2.2, 2.2, 10)
        rods(m, "Brass", "thigh", 0.42, 0.98, 4, 7.2, 4.4, 1.0, s, math.pi / 4)
        for t, r in ((0.60, 7.0), (0.78, 6.0)):
            m.cuff("Brass", "thigh", t, r, 0.025, s, 16)
        k = m.limb("calf", 0.0, s)
        m.tube("DarkSteel", (k[0] - 5.5, k[1], k[2]), (k[0] + 5.5, k[1], k[2]), 4.2, 4.2, 16)
        m.cog_sign("Accent", (k[0], k[1] + 5.6, k[2]), 4.0)
        m.tube("DarkSteel", m.limb("calf", 0.04, s), m.limb("calf", 0.96, s), 1.9, 1.6, 10)
        rods(m, "Brass", "calf", 0.06, 0.94, 4, 4.4, 2.8, 0.9, s, math.pi / 4)
        for t, r in ((0.30, 4.8), (0.56, 4.3), (0.80, 3.8)):
            m.cuff("Brass", "calf", t, r, 0.025, s, 16)
        foot_shell(m, s, "Brass", "DarkSteel", 0.6)
        m.cuff("Accent", "calf", 0.92, 4.2, 0.05, s)
    return make


def eye(kind):
    def side(s):
        def make(m):
            y = max(p[1] for i, p in enumerate(m.b.V) if m.b.L[i] == "head" and 164 < p[2] < 169)
            x, z = 3.4 * s, 167.6
            deep = {"Amber": 1.0, "Fog": 4.2, "Shard": 2.0, "Synod": 1.2}[kind]
            lens = {"Amber": "Amber", "Fog": "Bone", "Shard": "Vein", "Synod": "Black"}[kind]
            m.tube("Accent", (x, y - 3, z), (x, y + 0.6, z), 2.7, 2.5, 16)
            m.tube("Brass" if kind != "Fog" else "DarkSteel", (x, y + 0.4, z), (x, y + deep, z), 2.2, 1.8, 14)
            m.tube(lens, (x, y + deep - 0.1, z), (x, y + deep + 0.35, z), 1.5, 1.2, 12)
            if kind == "Fog":
                m.tube("Accent", (x, y + 2.2, z), (x, y + 2.9, z), 2.3, 2.3, 14)
            elif kind == "Shard":
                for k in range(3):
                    a = 2 * math.pi * k / 3 + 0.5
                    m.tube("Steel", (x + 2.2 * math.cos(a), y, z + 2.2 * math.sin(a)), (x + 3.4 * math.cos(a), y + 2.6, z + 3.4 * math.sin(a)), 0.45, 0.1, 5)
            elif kind == "Synod":
                for k in range(11):
                    a = 2 * math.pi * k / 11
                    m.box("Accent", (x + 2.9 * math.cos(a), y - 0.2, z + 2.9 * math.sin(a)), (0.8, 1.2, 0.8))
            m.tube("Copper", (x * 1.6, y - 1.6, z + 0.9), (s * 8.6, 4.5, 171), 0.5, 0.5, 6)
        return make
    return side


def ear(kind):
    def side(s):
        def make(m):
            x, y, z = s * 8.4, 0.9, 166
            m.tube("Accent", (x - s, y, z), (x + s * 1.4, y, z), 3.2, 2.9, 16)
            if kind == "Vein":
                m.tube("Brass", (x + s, y, z), (x + s * 2.6, y, z), 2.4, 1.8, 14)
                m.tube("Vein", (x + s * 2.5, y, z), (x + s * 2.9, y, z), 1.2, 1.2, 10)
                m.tube("Copper", (x + s, -1.5, 168), (x + s * 2, -6, 177), 0.45, 0.3, 6)
            elif kind == "Bell":
                m.tube("Copper", (x + s * 1.2, y, z), (x + s * 2.4, y, z + 0.5), 0.8, 0.8, 8)
                m.tube("Brass", (x + s * 2.4, y, z + 1.2), (x + s * 2.4, y, z - 3.4), 0.9, 2.2, 14)
                m.blob("Steel", (x + s * 2.4, y, z - 3.9), (0.7, 0.7, 0.7), 8, 5, 0)
            elif kind == "Echo":
                pts = [(x + s * (1.4 + 0.10 * k), y + (2.9 - 0.12 * k) * math.cos(k * 0.6), z + (2.9 - 0.12 * k) * math.sin(k * 0.6)) for k in range(22)]
                for k, (p, q) in enumerate(zip(pts, pts[1:])):
                    m.tube("Bone", p, q, 0.95 - 0.03 * k, 0.92 - 0.03 * k, 6)
                m.blob("Vein", pts[-1], (0.7, 0.7, 0.7), 8, 5, 0)
            else:
                m.tube("Brass", (x + s, y, z), (x + s * 3.0, y, z), 0.8, 0.8, 8)
                for k in range(12):
                    a, c = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
                    m.tube("Steel", (x + s * 3, y + 2.3 * math.cos(a), z + 2.3 * math.sin(a)), (x + s * 3, y + 2.3 * math.cos(c), z + 2.3 * math.sin(c)), 0.4, 0.4, 5)
                for k in range(3):
                    a = math.pi * k / 3
                    m.tube("Steel", (x + s * 3, y - 2.3 * math.cos(a), z - 2.3 * math.sin(a)), (x + s * 3, y + 2.3 * math.cos(a), z + 2.3 * math.sin(a)), 0.3, 0.3, 4)
            m.tube("Copper", (x, -1, 163.6), (s * 5.5, -5.5, 154), 0.6, 0.6, 6)
        return make
    return side


def heart(kind):
    def make(m):
        z, x = 133.0, 5.5
        if kind == "Lungs":
            for s in (1, -1):
                y = m.b.surf(s * 7, z) + 3.6
                m.tube("DarkSteel", (s * 7, y - 4, z), (s * 7, y + 0.8, z), 5.0, 4.6, 16)
                for k in range(4):
                    m.box("Brass", (s * 7, y + 1.0, z - 3 + 2 * k), (7.6 - abs(k - 1.5), 1.0, 0.9))
            y = m.b.surf(0, z + 6) + 3.4
            m.tube("Copper", (-7, y, z + 5), (7, y, z + 5), 1.0, 1.0, 8)
            m.tube("Accent", (0, y, z + 5), (0, y + 1.8, z + 5), 2.2, 1.8, 12)
            return
        y = m.b.surf(x, z) + 4.2
        for dx, dz in ((-9, 10), (8, 11), (-8, -11)):
            m.tube("Copper", (x + dx * 0.4, y, z + dz * 0.4), (x + dx, m.b.surf(x + dx, z + dz) + 2.5, z + dz), 0.9, 0.8, 7)
        m.tube("Accent", (x, y - 5, z), (x, y + 1.0, z), 5.6, 5.2, 20)
        if kind == "Bellows":
            for k in range(4):
                m.tube("Leather" if k % 2 else "Brass", (x, y + 1.0 * k + 0.8, z), (x, y + 1.0 * k + 1.8, z), 4.4 - 0.5 * (k % 2), 4.4 - 0.5 * (k % 2), 16)
            m.tube("Brass", (x, y + 4.6, z), (x, y + 5.2, z), 2.0, 1.6, 10)
        elif kind == "Furnace":
            m.tube("DarkSteel", (x, y + 0.9, z), (x, y + 2.4, z), 4.6, 4.4, 18)
            m.tube("Fire", (x, y + 2.3, z), (x, y + 2.7, z), 3.2, 3.0, 14)
            for k in range(3):
                m.box("DarkSteel", (x - 2 + 2 * k, y + 2.9, z), (0.7, 0.7, 6.4))
        else:
            m.tube("DarkSteel", (x, y + 0.9, z), (x, y + 1.8, z), 4.4, 4.4, 18)
            m.blob("Vein", (x, y + 2.0, z), (2.3, 1.6, 2.3), 12, 8, 0)
            for k in range(8):
                a = 2 * math.pi * k / 8
                m.tube("Bone", (x + 4.4 * math.cos(a), y + 1.2, z + 4.4 * math.sin(a)), (x + 2.2 * math.cos(a), y + 3.0, z + 2.2 * math.sin(a)), 0.7, 0.3, 6)
    return make


def spine(kind):
    def make(m):
        back = lambda z: m.b.surf(0, z, -1) - 3.4
        if kind == "Rail":
            for s in (1, -1):
                for k in range(8):
                    z0, z1 = 104 + k * 5.4, 104 + (k + 1) * 5.4
                    m.tube("Steel", (s * 2.6, back(z0) - 1.2, z0), (s * 2.6, back(z1) - 1.2, z1), 0.9, 0.9, 6)
            for k in range(9):
                m.box("Wood" if k % 4 else "Accent", (0, back(104 + k * 5.4), 104 + k * 5.4), (9.0, 2.4, 2.2))
            return
        for k in range(9):
            z = 104 + k * 5.2
            y = back(z)
            if kind == "Frame":
                m.box("Accent" if k % 2 else "Brass", (0, y, z), (6.6 - 0.2 * k, 4.4, 4.2))
                for s in (1, -1):
                    m.tube("Brass", (s * 3, y, z), (s * 8.4, y + 3.2, z + 1.0), 0.9, 0.6, 6)
            elif kind == "Buffer":
                m.box("DarkSteel", (0, y, z), (4.4, 3.0, 1.6))
                if k < 8:
                    m.tube("Copper", (0, y - 0.6, z + 0.8), (0, back(z + 5.2) - 0.6, z + 4.4), 1.7, 1.7, 10)
                    m.tube("Accent", (0, y - 0.6, z + 2.2), (0, y - 0.6, z + 3.0), 2.1, 2.1, 10)
            else:
                m.box("DarkSteel", (0, y, z), (4.6, 3.4, 3.0))
                m.box("Vein", (0, y - 2.0, z), (1.4, 0.9, 3.4))
                m.tube("Bone", (0, y - 1.6, z + 1.2), (0, y - 5.4, z + 3.4), 0.9, 0.15, 6)
                for s in (1, -1):
                    m.tube("Vein" if k % 3 == 0 else "Accent", (s * 2.2, y, z), (s * 6.8, y + 2.6, z - 1.4), 0.6, 0.3, 6)
        if kind == "Frame":
            m.tube("Vein", (0, back(106) - 2.6, 104), (0, back(144) - 2.6, 146), 0.8, 0.8, 8)
    return make


IMPLANT_PAIRS = {
    "ImplEyeAmber": eye("Amber"), "ImplEyeFog": eye("Fog"), "ImplEyeShard": eye("Shard"), "ImplEyeSynod": eye("Synod"),
    "ImplEar": ear("Vein"), "ImplEarBell": ear("Bell"), "ImplEarEcho": ear("Echo"), "ImplEarValve": ear("Valve"),
    "ImplGrip": hand_grip, "ImplScar": hand_scar, "ImplHandPiston": hand_piston, "ImplHandCleaver": hand_cleaver,
    "ImplLegQuiet": leg_quiet, "ImplLegSpring": leg_spring, "ImplLegPiston": leg_piston, "ImplLegStrut": leg_strut,
}


WORN = {
    "Head": body_base,
    "CarverHood": carver_hood, "CarverJacket": carver_jacket, "CarverWraps": carver_wraps, "CarverBoots": carver_boots,
    "EchoMask": echo_mask, "EchoRobe": echo_robe, "EchoSleeves": echo_sleeves, "EchoSkirt": echo_skirt,
    "TinkerGoggles": tinker_goggles, "TinkerApron": tinker_apron, "TinkerGloves": tinker_gloves, "TinkerGreaves": tinker_greaves,
    "TrackCap": track_cap, "TrackBrigandine": track_brigandine, "TrackGauntlets": track_gauntlets, "TrackBoots": track_boots,
    "EmpireHelm": empire_helm, "EmpireCuirass": empire_cuirass, "EmpireGauntlets": empire_gauntlets, "EmpireGreaves": empire_greaves,
    "SynodHelm": synod_helm, "SynodPlate": synod_plate, "SynodGauntlets": synod_gauntlets, "SynodGreaves": synod_greaves,
    "ImplLungs": heart("Lungs"), "ImplHeartBellows": heart("Bellows"), "ImplHeartFurnace": heart("Furnace"), "ImplHeartArk": heart("Ark"),
    "CoreFrame": spine("Frame"), "ImplSpineRail": spine("Rail"), "ImplSpineBuffer": spine("Buffer"), "ImplSpineSeam": spine("Seam"),
}
for _name, _make in IMPLANT_PAIRS.items():
    WORN[_name + "_0"], WORN[_name + "_1"] = _make(-1), _make(1)


# ---------------------------------------------------------------------------
# Оружие
# ---------------------------------------------------------------------------
def blade(m, mat, pts, thick, edge="Steel"):
    """Клинок по точкам (z, y обуха, y лезвия): ромб в сечении."""
    for (z0, a0, b0), (z1, a1, b1) in zip(pts, pts[1:]):
        c0, c1 = (a0 + b0) / 2, (a1 + b1) / 2
        t0 = thick * min(1.0, abs(b0 - a0) / 3.0)
        t1 = thick * min(1.0, abs(b1 - a1) / 3.0)
        mid = (0, (c0 + c1) / 2, (z0 + z1) / 2)
        for s in (1, -1):
            m.face(mat, [(0, a0, z0), (s * t0, c0, z0), (s * t1, c1, z1), (0, a1, z1)], mid)
            m.face(edge, [(s * t0, c0, z0), (0, b0, z0), (0, b1, z1), (s * t1, c1, z1)], mid, 1.0)


def grip(m, lo, hi, r=1.5, mat="Leather", pommel="Accent"):
    m.tube(mat, (0, 0, lo), (0, 0, hi), r, r * 0.92, 10)
    for k in range(int((hi - lo) / 2.6)):
        m.tube("DarkLeather", (0, 0, lo + 1 + k * 2.6), (0, 0, lo + 1.6 + k * 2.6), r * 1.1, r * 1.1, 10)
    if pommel:
        m.blob(pommel, (0, 0, lo - 1.2), (r * 1.5, r * 1.5, r * 1.3), 10, 6, 0)


def w_synod_sword():
    m = Mesh(1)
    grip(m, -8, 8)
    m.tube("Accent", (-1.2, 0, 8.8), (1.2, 0, 8.8), 4.6, 4.6, 22)
    for k in range(11):
        a = 2 * math.pi * k / 11
        m.box("Accent", (0, 5.2 * math.cos(a), 8.8 + 5.2 * math.sin(a)), (2, 1.6, 1.6))
    m.box("Brass", (0, 0, 13.4), (2.6, 6.4, 3))
    blade(m, "Steel", [(13, -2.6, 2.6), (70, -2.3, 2.3), (84, -1.9, 1.9), (92, 0, 0.1)], 0.55)
    m.box("Brass", (0, 0, 30), (1.3, 0.8, 30))
    return m


def w_baron_sabre():
    m = Mesh(2)
    grip(m, -8, 8, mat="Wood")
    m.tube("Accent", (0, -3, 9), (0, 6, 9), 1.0, 1.0, 8)
    pts = [(0, 6, 9), (0, 8, 3), (0, 6.6, -5), (0, 1.5, -9.4)]
    for a, b in zip(pts, pts[1:]):
        m.tube("Accent", a, b, 0.75, 0.75, 7)
    curve = lambda z: -0.0021 * (z - 9) ** 2
    zs = [9, 22, 36, 50, 62, 72]
    blade(m, "Steel", [(z, curve(z) - 1.7, curve(z) + 1.9 + (0.8 if z > 45 else 0)) for z in zs] + [(81, curve(81) - 0.6, curve(81) - 0.4)], 0.5)
    return m


def w_carver_knife():
    m = Mesh(3)
    grip(m, -6, 7, 1.4, "Bone", None)
    m.box("DarkSteel", (0, 0, 7.6), (2.6, 5, 1.2))
    blade(m, "DarkSteel", [(8, -1.6, 1.6), (18, -1.8, 2.8), (28, -1.2, 3.4), (36, 1.2, 2.6), (41, 2.6, 2.7)], 0.5)
    for k in range(4):
        m.tube("DarkSteel", (0, -1.4, 13 + k * 4), (0, -3.6, 14.6 + k * 4), 0.6, 0.1, 5)
    m.tube("RedCloth", (0, 0, -6), (0.6, -1.5, -14), 0.8, 0.4, 6)
    m.box("Accent", (0, 0, -6.4), (2.8, 2.8, 1.4))
    return m


def w_resonator():
    m = Mesh(4)
    grip(m, -8, 8)
    m.tube("Brass", (0, 0, 8), (0, 0, 15), 3.2, 2.4, 12)
    m.tube("Vein", (-3.4, 0, 11.4), (3.4, 0, 11.4), 1.3, 1.3, 10)
    m.tube("Accent", (0, 0, 14.6), (0, 0, 16), 3.2, 3.2, 12)
    for s in (1, -1):  # два зуба камертона, между ними жила
        for (z0, y0), (z1, y1) in zip([(16, 1.2), (30, 2.6), (64, 2.2)], [(30, 2.6), (64, 2.2), (74, 0.8)]):
            c0, c1 = (0, s * y0, z0), (0, s * y1, z1)
            m.tube("Steel", c0, c1, 1.1, 0.95 if z1 < 70 else 0.15, 4)
    m.tube("Vein", (0, 0, 16), (0, 0, 66), 0.65, 0.3, 6)
    for z in (28, 44, 58):
        m.box("Copper", (0, 0, z), (1.0, 6.6, 1.2))
    return m


def haft(m, lo, hi, r=1.7, mat="Wood"):
    m.tube(mat, (0, 0, lo), (0, 0, hi), r, r * 0.94, 10)


def w_track_maul():
    m = Mesh(5)
    haft(m, -48, 74)
    m.tube("DarkLeather", (0, 0, -42), (0, 0, -24), 2.0, 2.0, 10)
    m.tube("DarkLeather", (0, 0, -8), (0, 0, 8), 2.0, 2.0, 10)
    m.tube("DarkSteel", (0, -14, 72), (0, 14, 72), 6.2, 6.2, 8)
    for y in (-14, 11):
        m.tube("Steel", (0, y, 72), (0, y + 3, 72), 6.9, 6.9, 8)
    m.tube("Accent", (0, -3, 72), (0, 3, 72), 7.0, 7.0, 8)
    m.tube("Steel", (0, 0, 78), (0, 0, 82), 2.6, 1.2, 8)
    m.tube("Steel", (0, 0, -52), (0, 0, -47), 2.2, 2.4, 8)
    return m


def w_baron_axe():
    m = Mesh(6)
    haft(m, -46, 78, mat="Oak")
    m.tube("Leather", (0, 0, -40), (0, 0, -22), 2.1, 2.1, 10)
    m.tube("Leather", (0, 0, -8), (0, 0, 8), 2.1, 2.1, 10)
    m.box("DarkSteel", (0, -2, 66), (5, 11, 12))
    for s in (1, -1):
        for a, b in (((3, 60, 72), (20, 48, 80)),):
            m.face("DarkSteel", [(s * 2.2, a[0], a[1]), (s * 2.2, a[0], a[2]), (s * 0.7, b[0] - 4, b[2]), (s * 0.7, b[0] - 4, b[1])], (0, 10, 66))
            m.face("Steel", [(s * 0.7, b[0] - 4, b[1]), (s * 0.7, b[0] - 4, b[2]), (0, b[0], b[2] + 1), (0, b[0], b[1] - 1)], (0, 10, 66), 1.0)
    m.face("DarkSteel", [(-2.2, 3, 72), (2.2, 3, 72), (0.7, 16, 80), (-0.7, 16, 80)], (0, 10, 66))
    m.face("DarkSteel", [(-2.2, 3, 60), (2.2, 3, 60), (0.7, 16, 48), (-0.7, 16, 48)], (0, 10, 66))
    m.box("Accent", (0, -8, 66), (6, 2.4, 8))
    m.tube("Accent", (0, 0, 73), (0, 0, 76), 2.8, 2.4, 10)
    m.tube("Accent", (0, 0, -49), (0, 0, -45), 2.3, 2.3, 8)
    return m


def w_empire_pike():
    m = Mesh(7)
    haft(m, -70, 118, 1.6)
    m.tube("RedCloth", (0, 0, 108), (0, 0, 115), 2.4, 3.4, 10)
    m.tube("Accent", (0, 0, 115), (0, 0, 121), 2.6, 2.0, 10)
    blade(m, "Steel", [(120, -1.4, 1.4), (126, -4.2, 4.2), (134, -3.0, 3.0), (152, 0, 0.1)], 1.0)
    for s in (1, -1):
        m.tube("Steel", (0, 0, 119), (0, s * 9, 124), 1.0, 0.3, 6)
    m.tube("Steel", (0, 0, -76), (0, 0, -69), 0.5, 1.9, 8)
    m.tube("DarkLeather", (0, 0, -10), (0, 0, 10), 1.9, 1.9, 10)
    m.tube("DarkLeather", (0, 0, 36), (0, 0, 62), 1.9, 1.9, 10)
    return m


def w_echo_staff():
    m = Mesh(8)
    haft(m, -104, 62, 1.6, "Oak")
    m.tube("DarkLeather", (0, 0, -9), (0, 0, 9), 1.95, 1.95, 10)
    m.tube("Accent", (0, 0, 58), (0, 0, 66), 2.6, 2.2, 10)
    for s in (1, -1):
        for a, b in (((0, 66), (6.2, 72)), ((6.2, 72), (6.2, 104))):
            m.tube("Steel", (0, s * a[0], a[1]), (0, s * b[0], b[1]), 1.5, 1.4, 8)
        m.blob("Accent", (0, s * 6.2, 104.6), (1.9, 1.9, 1.9), 8, 6, 0)
    m.blob("Vein", (0, 0, 80), (2.4, 2.4, 5.0), 8, 6, 0.08)
    m.tube("Copper", (0, 0, 66), (0, 0, 76), 0.8, 0.8, 6)
    for k in range(5):
        m.tube("Linen", (0, 0, 40 + k * 3), (0, 0, 41.4 + k * 3), 1.95, 1.95, 8)
    m.tube("Steel", (0, 0, -108), (0, 0, -102), 1.4, 1.9, 8)
    return m


def w_chaplain_staff():
    m = Mesh(9)
    haft(m, -104, 66, 1.6, "DarkSteel")
    m.tube("Silk", (0, 0, -9), (0, 0, 9), 1.95, 1.95, 10)
    for k in range(12):
        a, b = math.pi * (-0.5 + 1.6 * k / 12), math.pi * (-0.5 + 1.6 * (k + 1) / 12)
        m.tube("Brass", (0, 9 * math.cos(a), 78 + 12 * math.sin(a)), (0, 9 * math.cos(b), 78 + 12 * math.sin(b)), 1.2, 1.2, 8)
    m.tube("Copper", (0, 0, 72), (0, 0, 84), 5.6, 2.4, 14)
    m.tube("Accent", (0, 0, 70.6), (0, 0, 72.4), 6.2, 5.8, 14)
    m.tube("Copper", (0, 0, 84), (0, 0, 90), 1.0, 1.0, 6)
    m.blob("Vein", (0, 0, 70), (1.6, 1.6, 1.6), 8, 6, 0)
    m.tube("Accent", (0, 0, 60), (0, 0, 66), 2.4, 2.8, 10)
    m.tube("Brass", (0, 0, -108), (0, 0, -102), 1.4, 1.9, 8)
    return m


def w_boiler_shield():
    m = Mesh(10)
    cols = 7
    for k in range(cols):  # гнутый лист котла
        a0, a1 = (math.radians(-36 + 72.0 * j / cols) for j in (k, k + 1))
        p = lambda a, r: (-34 + r * math.cos(a), r * math.sin(a))
        (x0, y0), (x1, y1) = p(a0, 46), p(a1, 46)
        (u0, v0), (u1, v1) = p(a0, 44), p(a1, 44)
        for q in ([(x0, y0, -38), (x1, y1, -38), (x1, y1, 36), (x0, y0, 36)], [(u0, v0, -38), (u1, v1, -38), (u1, v1, 36), (u0, v0, 36)]):
            m.face("DarkSteel", q, (-34, 0, 0) if q[0][0] == x0 else (60, 0, 0), m.rng.uniform(0.75, 0.95))
        for z in (-38, 36):
            m.face("DarkSteel", [(x0, y0, z), (x1, y1, z), (u1, v1, z), (u0, v0, z)], (5, 0, 0))
        for z in (-35, 0, 33):
            m.tube("Steel" if z else "Accent", (x0, y0, z), (x1, y1, z), 1.5, 1.5, 6)
            m.box("Brass", ((x0 + x1) / 2 + 1.2, (y0 + y1) / 2, z), (1.8, 1.8, 1.8), 45)
    for s in (1, -1):
        a = math.radians(36 * s)
        m.tube("Steel", (-34 + 45 * math.cos(a), 45 * math.sin(a), -38), (-34 + 45 * math.cos(a), 45 * math.sin(a), 36), 1.6, 1.6, 6)
    m.tube("Brass", (11, 0, 14), (15, 0, 14), 6, 5, 14)
    m.tube("Accent", (14.8, 0, 14), (15.6, 0, 14), 3.6, 3.6, 12)
    m.tube("Leather", (0, 0, -8), (0, 0, 8), 1.4, 1.4, 8)
    for z in (-8, 8):
        m.tube("Steel", (0, 0, z), (9, 0, z), 0.9, 0.9, 6)
    return m


def w_wheel_shield():
    m = Mesh(11)
    m.tube("Wood", (6, 0, 0), (8.5, 0, 0), 35, 34, 24)
    for k in range(24):
        a, b = 2 * math.pi * k / 24, 2 * math.pi * (k + 1) / 24
        m.tube("Steel", (8, 35 * math.cos(a), 35 * math.sin(a)), (8, 35 * math.cos(b), 35 * math.sin(b)), 2.2, 2.2, 7)
    for k in range(8):
        a = 2 * math.pi * k / 8
        m.tube("Steel", (9.4, 6 * math.cos(a), 6 * math.sin(a)), (9.0, 34 * math.cos(a), 34 * math.sin(a)), 1.9, 1.4, 6)
        m.box("Brass", (10, 27 * math.cos(a), 27 * math.sin(a)), (2.4, 2.4, 2.4), 45)
    m.tube("Accent", (8, 0, 0), (14, 0, 0), 9, 6, 16)
    m.blob("Steel", (14, 0, 0), (3, 5, 5), 12, 6, 0)
    m.tube("Leather", (0, 0, -8), (0, 0, 8), 1.4, 1.4, 8)
    for z in (-8, 8):
        m.tube("Steel", (0, 0, z), (7, 0, z), 0.9, 0.9, 6)
    return m


def rifle(m, stock, body, barrel, length):
    """Ладонь на рукояти, ствол на +Y."""
    m.tube(stock, (0, -1.5, -8), (0, 1.0, 4), 1.9, 2.0, 8)
    for a, b, r0, r1 in (((0, -2, 5), (0, -14, 3.5), 2.4, 2.6), ((0, -14, 3.5), (0, -30, 1.0), 2.6, 4.2)):
        m.tube(stock, a, b, r0, r1, 8)
    m.box("DarkLeather", (0, -30.8, 1.0), (4.6, 2, 11))
    m.box(body, (0, 9, 7), (5, 24, 6.4))
    m.tube(barrel, (0, 18, 8.6), (0, length, 8.6), 1.7, 1.45, 10)
    m.tube(stock, (0, 20, 5.2), (0, 46, 5.8), 2.3, 1.8, 8)
    m.tube("Steel", (0, 7.5, 0.6), (0, 7.5, 3.6), 0.5, 0.5, 5)
    m.tube("Steel", (0, 1.5, 0.8), (0, 7.5, 0.6), 0.4, 0.4, 5)
    m.box("Steel", (0, length - 3, 11), (0.8, 2, 2.2))


def w_synod_rifle():
    m = Mesh(12)
    rifle(m, "Oak", "Brass", "DarkSteel", 78)
    for s in (1, -1):  # две паровые каморы
        m.tube("Copper", (s * 2.6, -2, 12.6), (s * 2.6, 17, 12.6), 2.4, 2.4, 12)
        m.tube("Accent", (s * 2.6, 17, 12.6), (s * 2.6, 18.4, 12.6), 2.7, 2.7, 12)
        m.tube("Vein", (s * 2.6, -3, 12.6), (s * 2.6, -2, 12.6), 1.5, 1.5, 10)
        m.tube("Brass", (s * 2.6, 18, 12.6), (0, 26, 9.4), 0.7, 0.7, 6)
    for k in range(11):
        a = 2 * math.pi * k / 11
        m.box("Accent", (2.9, 9 + 2.9 * math.cos(a), 6.8 + 2.9 * math.sin(a)), (0.8, 1.1, 1.1))
    for y in (34, 50, 66):
        m.tube("Brass", (0, y, 8.6), (0, y + 2, 8.6), 2.4, 2.4, 10)
    return m


def w_empire_rifle():
    m = Mesh(13)
    rifle(m, "Wood", "DarkSteel", "Steel", 92)
    m.tube("DarkSteel", (0, -3, 13), (0, 16, 13), 3.1, 3.1, 12)
    m.tube("Copper", (0, 3, 13), (0, 5, 13), 3.5, 3.5, 12)
    m.tube("Accent", (0, 15.6, 13), (0, 17, 13), 3.4, 3.4, 12)
    m.tube("Copper", (2.2, 16, 12), (1.6, 30, 9), 0.7, 0.7, 6)
    m.tube("Brass", (3.0, 1, 13), (4.4, 1, 13), 1.8, 1.8, 10)
    for y in (46, 70):
        m.tube("Accent", (0, y, 7.6), (0, y + 2, 7.6), 2.9, 2.9, 10)
    m.tube("Steel", (0, 86, 6.4), (0, 92, 6.4), 0.8, 0.8, 6)
    return m


def w_hook_claw():
    """Крюк «Тяги»: ноль там, где трос упёрся в опору, +Z в неё."""
    m = Mesh(1)
    m.tube("DarkSteel", (0, 0, -16), (0, 0, -3), 1.3, 2.0, 10)
    m.tube("Accent", (0, 0, -18), (0, 0, -15), 1.9, 1.9, 10)
    for k in range(3):
        a = 2 * math.pi * k / 3
        c, s = math.cos(a), math.sin(a)
        pts = [(1.2 * c, 1.2 * s, -4), (6.0 * c, 6.0 * s, -6), (9.0 * c, 9.0 * s, -2), (8.0 * c, 8.0 * s, 4)]
        for i, (p, q) in enumerate(zip(pts, pts[1:])):
            m.tube("Steel", p, q, 1.2 - 0.25 * i, 0.95 - 0.35 * i, 6)
    return m


WEAPONS = {
    "SynodSword": w_synod_sword, "BaronSabre": w_baron_sabre, "CarverKnife": w_carver_knife, "ResonatorBlade": w_resonator,
    "TrackMaul": w_track_maul, "BaronAxe": w_baron_axe, "EmpirePike": w_empire_pike, "EchoStaff": w_echo_staff,
    "ChaplainStaff": w_chaplain_staff, "BoilerShield": w_boiler_shield, "WheelShield": w_wheel_shield,
    "SynodRifle": w_synod_rifle, "EmpireRifle": w_empire_rifle, "HookClaw": w_hook_claw,
}


# ---------------------------------------------------------------------------
# Запись
# ---------------------------------------------------------------------------
HARD = ("Steel", "DarkSteel", "Brass", "Copper", "Bone", "Accent")


def plate_bone(weights):
    """Кость, на которой пластина сидит целиком. Кисть и стопа гнутся по суставам: None."""
    total = {}
    for w in weights:
        for bone, v in w.items():
            part = label_of(bone)
            if part in ("finger", "foot"):
                key = None
            elif part == "pelvis" or bone == "spine_01":
                key = "pelvis"
            elif part in ("torso", "neck"):
                key = "spine_04"
            elif part == "head":
                key = "head"
            else:
                key = part + bone[-2:]
            total[key] = total.get(key, 0.0) + v
    return None if total.get(None, 0.0) > 0.2 * sum(total.values()) else max((k for k in total if k), key=total.get)


def islands(pos, tris):
    """Связные куски: вершины с одной точкой считаются одной."""
    up = {}

    def root(k):
        while up.setdefault(k, k) != k:
            up[k] = up[up[k]]
            k = up[k]
        return k
    key = [tuple(round(v, 2) for v in p) for p in pos]
    for t in tris:
        for k in t[1:]:
            up[root(key[k])] = root(key[t[0]])
    out = {}
    for i, k in enumerate(key):
        out.setdefault(root(k), []).append(i)
    return out.values()


class Nearby:
    """Ближайшая из точек, у которых веса уже известны."""
    CELL = 4.0

    def __init__(self, items):
        self.grid = {}
        for p, w in items:
            self.grid.setdefault(tuple(int(v // self.CELL) for v in p), []).append((p, w))

    def find(self, p, reach):
        c = [int(v // self.CELL) for v in p]
        best, got = reach * reach, None
        n = int(reach // self.CELL) + 1
        for x in range(c[0] - n, c[0] + n + 1):
            for y in range(c[1] - n, c[1] + n + 1):
                for z in range(c[2] - n, c[2] + n + 1):
                    for q, w in self.grid.get((x, y, z), ()):
                        d = sub(p, q)
                        d = dot(d, d)
                        if d < best:
                            best, got = d, w
        return got


def skin_weights(mesh, body):
    """Веса всех вершин вещи по материалам. Ткань берёт их у тела, железо и мелкие детали жёсткие."""
    out, done, loose = {}, [], []
    for mat, (pos, _, _, tris) in mesh.parts.items():
        src = mesh.src.get(mat, {})
        out[mat] = got = [None] * len(pos)
        for isle in islands(pos, tris):
            if any(k not in src for k in isle):
                loose.append((mat, isle))
                continue
            for k in isle:
                got[k] = src[k] if isinstance(src[k], dict) else body.W[src[k]]
            if mat in HARD and not any(isinstance(src[k], dict) for k in isle):
                bone = plate_bone([got[k] for k in isle])
                if bone:
                    for k in isle:
                        got[k] = {bone: 1.0}
            done += [(pos[k], got[k]) for k in isle]
    # Заклёпки, пряжки, трубки: жёсткие, едут с тем, на чём лежат.
    own, skin = Nearby(done), None
    for mat, isle in loose:
        pos = mesh.parts[mat][0]
        some = isle[::max(1, len(isle) // 24)]
        near = [w for w in (own.find(pos[k], 6.0) for k in some) if w]
        if not near:
            skin = skin or Nearby(zip(body.V, body.W))
            near = [w for w in (skin.find(pos[k], 12.0) or skin.find(pos[k], 40.0) for k in some) if w]
        w = mix([(v, 1.0) for v in near])
        for k in isle:
            out[mat][k] = w
    return out


def write_skinned(name, mesh, body, skeleton, materials):
    dyn, slots = base.to_dynamic(mesh)
    weights = skin_weights(mesh, body)
    body.dyn.copy_bones_from_mesh(dyn)
    body.dyn.transfer_bone_weights_from_mesh(dyn)
    flat = [w for s in slots for w in weights[s]]
    if len(flat) != dyn.get_vertex_count():
        raise RuntimeError("%s: вершин %d, весов %d" % (name, dyn.get_vertex_count(), len(flat)))
    ready = {}
    for i, w in enumerate(flat):
        if id(w) not in ready:
            ready[id(w)] = [U.GeometryScriptBoneWeight(bone_index=body.bones[b], weight=v) for b, v in w.items()]
        dyn.set_vertex_bone_weights(i, ready[id(w)])
    path = "%s/Gear/SK_Gear_%s" % (ART, name)
    if base.eal.does_asset_exist(path):
        base.eal.delete_asset(path)
    opts = U.GeometryScriptCreateNewSkeletalMeshAssetOptions()
    opts.set_editor_property("enable_recompute_tangents", True)
    opts.set_editor_property("materials", {s: materials[s] for s in slots})
    got = U.GeometryScript_NewAssetUtils.create_new_skeletal_mesh_asset_from_mesh(dyn, skeleton, path, opts)
    sk = base.eal.load_asset(path)
    if sk is None:
        raise RuntimeError("не создан %s: %s" % (path, got))
    base.eal.save_loaded_asset(sk, False)
    return slots


def build():
    only = [w for w in os.environ.get("HOE_GEAR_ONLY", "").split(",") if w]
    wanted = lambda n: not only or any(w in n for w in only)
    materials = build_materials()
    skeleton = base.eal.load_asset(SKELETON)
    body = Body()
    unreal.log("[GEAR] тело: %d вершин, %d треугольников" % (len(body.V), len(body.T)))
    for name, fn in WORN.items():
        if not wanted(name):
            continue
        mesh = Wear(body)
        fn(mesh)
        slots = write_skinned(name, mesh, body, skeleton, materials)
        unreal.log("[GEAR] %s: %d треугольников, %s" % (name, sum(len(p[3]) for p in mesh.parts.values()), ",".join(slots)))
    old = base.MESH_DIR
    base.MESH_DIR = ART + "/Weapons"
    try:
        for name, fn in WEAPONS.items():
            if not wanted(name):
                continue
            mesh = fn()
            dyn, slots = base.to_dynamic(mesh)
            base.NO_NANITE = set(base.NO_NANITE) | {"SM_Gear_" + name}
            sm = base.write_static_mesh("SM_Gear_" + name, dyn, materials, slots, "none")
            base.set_simple_collision(sm, "none", mesh)
            base.eal.save_loaded_asset(sm, False)
            unreal.log("[GEAR] оружие %s: %d треугольников" % (name, sum(len(p[3]) for p in mesh.parts.values())))
    finally:
        base.MESH_DIR = old
    unreal.log("[GEAR] готово")


if __name__ == "__main__":
    build()
