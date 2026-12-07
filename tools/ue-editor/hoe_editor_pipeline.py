#!/usr/bin/env python3
"""
Editor-Python пайплайн ассетов и валидатор конвенций UE 5.8 («Звёздный Тлен» / HOE_U, спринт 16).
Источники правды: docs/09_ue_project_setup.md §6–7, §10 и docs/13_biome_visual_construction.md §3.4, §5, §15.

Два режима запуска:
1) Внутри Unreal Editor 5.8 (Tools -> Execute Python Script... -> выбрать этот файл):
   - создаёт каноническое дерево папок `/Game/HOE/...` (docs/09 §6);
   - генерирует и заполняет Data Assets:
       `/Game/HOE/Gameplay/Economy/DA_CraftCatalog_Ashwood` (60 предметов / 20 имплантов)
       `/Game/HOE/Gameplay/Contracts/DA_ContractCatalog_Ashwood` (30 контрактов бора);
   - генерирует 9 базовых Material Instances (`MI_*`) по 5 трим-листам (docs/13 §3.4, §6)
     в `/Game/HOE/Art/Environment/Ashwood/Materials/` (их автоматически подхватывает C++ `FHoePaletteHelper`);
   - запускает валидатор нейминга, запрета ассетов вне `/Game/HOE/`, бюджета уникальных мешей зоны (<= 180)
     и модульной сетки 400 см, сохраняя отчёт в `HOE/Saved/Validation/latest_asset_audit.md`.

2) Из командной строки / CI (без запущенного UE):
   - `python3 tools/ue-editor/hoe_editor_pipeline.py --audit-repo` — проверка структуры и C++ префиксов репозитория;
   - `python3 tools/ue-editor/hoe_editor_pipeline.py --self-test` — модульные тесты всех правил нейминга, путей, сетки 400 см и лимита 180 ассетов.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
import re
import sys
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# Канон структуры папок, префиксов и 9 MI-выкрасок «Пепельного бора»
# ---------------------------------------------------------------------------

CANON_CONTENT_DIRS: Tuple[str, ...] = (
    "/Game/HOE/Core",
    "/Game/HOE/Gameplay/Combat",
    "/Game/HOE/Gameplay/Interaction",
    "/Game/HOE/Gameplay/Resonance",
    "/Game/HOE/Gameplay/Economy",
    "/Game/HOE/Gameplay/Contracts",
    "/Game/HOE/Art/Characters",
    "/Game/HOE/Art/Environment/Ashwood/Materials",
    "/Game/HOE/Art/Props",
    "/Game/HOE/Art/Vehicles",
    "/Game/HOE/Art/FX",
    "/Game/HOE/Maps/Graybox",
    "/Game/HOE/Maps/Zones",
    "/Game/HOE/Maps/VWS",
    "/Game/HOE/Audio",
    "/Game/HOE/UI",
    "/Game/HOE/Localization",
)

# Обязательные префиксы ассетов (docs/09 §7)
CLASS_PREFIX_RULES: Dict[str, Tuple[str, ...]] = {
    "StaticMesh": ("SM_",),
    "SkeletalMesh": ("SK_",),
    "Material": ("M_",),
    "MaterialInstanceConstant": ("MI_",),
    "MaterialFunction": ("MF_",),
    "Texture2D": ("T_",),
    "NiagaraSystem": ("NS_",),
    "MetaSoundSource": ("MS_", "MSS_"),
    "Blueprint": ("BP_", "ABP_"),
    "WidgetBlueprint": ("W_",),
    "AnimSequence": ("A_",),
    "AnimMontage": ("AM_",),
    "InputAction": ("IA_",),
    "InputMappingContext": ("IMC_",),
    "DataAsset": ("DA_",),
    "HoeCraftCatalogAsset": ("DA_",),
    "HoeContractCatalogAsset": ("DA_",),
    "HoeAudioCatalogAsset": ("DA_",),
    "HoeBiomeCatalogAsset": ("DA_",),
    "HoeSeasonCampaignCatalogAsset": ("DA_",),
    "CurveFloat": ("CV_",),
    "CurveLinearColor": ("CV_",),
    "World": ("L_", "LI_"),
    "DataLayerAsset": ("DL_",),
}

ASHWOOD_MATERIAL_INSTANCES: Tuple[Tuple[str, Tuple[float, float, float, float], float], ...] = (
    ("MI_Stone_Fieldstone", (0.115, 0.106, 0.092, 1.0), 0.90),
    ("MI_Timber_Tarred", (0.052, 0.032, 0.020, 1.0), 0.84),
    ("MI_Brick_Kiln", (0.165, 0.058, 0.042, 1.0), 0.86),
    ("MI_Brass_Worn", (0.480, 0.285, 0.075, 1.0), 0.28),
    ("MI_Brass_Patina", (0.095, 0.205, 0.165, 1.0), 0.48),
    ("MI_Rail_Steel", (0.042, 0.047, 0.055, 1.0), 0.34),
    ("MI_Vein_Flesh", (0.016, 0.024, 0.032, 1.0), 0.36),
    ("MI_Shrine_BlackMetal", (0.024, 0.027, 0.036, 1.0), 0.22),
    ("MI_Ashwood_LarchFoliage", (0.460, 0.115, 0.024, 1.0), 0.82),
)

MODULAR_GRID_CM: float = 400.0
GRID_TOLERANCE_CM: float = 1.0
MAX_UNIQUE_ZONE_ASSETS: int = 180
ASCII_PASCAL_RE = re.compile(r"^[A-Za-z0-9_]+$")
BAD_VERSION_RE = re.compile(r"(final_final|copy|new_new|\s)", re.IGNORECASE)


@dataclass
class AuditReport:
    checked_assets: int = 0
    unique_level_meshes: int = 0
    checked_grid_actors: int = 0
    created_items: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return len(self.errors) == 0

    def to_markdown(self) -> str:
        stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        verdict = "✅ PASS" if self.passed else "❌ FAIL"
        lines = [
            "# Аудит контент-пайплайна HOE (docs/09 §6–7, docs/13 §15)",
            "",
            f"- **Сгенерировано:** `{stamp}`",
            f"- **Статус:** **{verdict}**",
            f"- **Проверено ассетов / файлов:** `{self.checked_assets}`",
            f"- **Уникальных мешей на уровне (бюджет ≤ {MAX_UNIQUE_ZONE_ASSETS}):** `{self.unique_level_meshes}`",
            f"- **Проверено модульных кит-акторов (сетка {int(MODULAR_GRID_CM)} см):** `{self.checked_grid_actors}`",
            "",
        ]
        if self.created_items:
            lines.append("## Сгенерированные / обновлённые элементы")
            lines.extend(f"- `{item}`" for item in self.created_items)
            lines.append("")
        if self.errors:
            lines.append(f"## Ошибки конвенций ({len(self.errors)})")
            lines.extend(f"- ❌ {err}" for err in self.errors)
            lines.append("")
        if self.warnings:
            lines.append(f"## Предупреждения ({len(self.warnings)})")
            lines.extend(f"- ⚠️ {warn}" for warn in self.warnings)
            lines.append("")
        if not self.errors and not self.warnings:
            lines.append("_Нарушений нейминга, структуры `/Game/HOE/` и бюджетов зоны не обнаружено._")
            lines.append("")
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Чистые функции валидации (одинаково работают в Unreal Editor и в CLI/CI)
# ---------------------------------------------------------------------------

def validate_asset_entry(package_path: str, asset_name: str, class_name: str) -> List[str]:
    issues: List[str] = []

    if not package_path.startswith("/Game/HOE/"):
        issues.append(f"Ассет вне корня `/Game/HOE/` запрещён (docs/09 §6): `{package_path}/{asset_name}`")

    if "/Misc" in package_path or package_path.endswith("/Misc"):
        issues.append(f"Запрещена свалка `Misc/` (docs/09 §6): `{package_path}/{asset_name}`")

    if not ASCII_PASCAL_RE.match(asset_name) or BAD_VERSION_RE.search(asset_name):
        issues.append(
            f"Некорректное имя ассета `{asset_name}` (docs/09 §7: только латиница/цифры/`_`, без пробелов и `final_final`)"
        )

    expected_prefixes = CLASS_PREFIX_RULES.get(class_name)
    if expected_prefixes and not any(asset_name.startswith(p) for p in expected_prefixes):
        joined = " / ".join(expected_prefixes)
        issues.append(f"Класс `{class_name}` требует префикс `{joined}` (docs/09 §7): `{asset_name}`")

    if class_name == "Texture2D" and asset_name.startswith("T_"):
        if not any(asset_name.endswith(suf) for suf in ("_D", "_N", "_ORM", "_M", "_E", "_Mask")):
            issues.append(f"Текстура `{asset_name}` должна иметь суффикс канала (`_D`, `_N`, `_ORM`, `_M`, `_E`)")

    return issues


def is_aligned_to_modular_grid(x_cm: float, y_cm: float, grid_cm: float = MODULAR_GRID_CM) -> bool:
    for coord in (x_cm, y_cm):
        rem = abs(coord) % grid_cm
        dist = min(rem, grid_cm - rem)
        if dist > GRID_TOLERANCE_CM:
            return False
    return True


def validate_level_kit_metrics(
    unique_mesh_paths: Sequence[str],
    kit_actor_positions: Sequence[Tuple[str, float, float]],
) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []

    if len(set(unique_mesh_paths)) > MAX_UNIQUE_ZONE_ASSETS:
        errors.append(
            f"Превышен бюджет уникальных мешей зоны: {len(set(unique_mesh_paths))} > {MAX_UNIQUE_ZONE_ASSETS} (docs/13 §15)"
        )

    for actor_label, x_cm, y_cm in kit_actor_positions:
        if not is_aligned_to_modular_grid(x_cm, y_cm):
            warnings.append(
                f"Кит-актор `{actor_label}` ({x_cm:.1f}, {y_cm:.1f} см) вне модульной сетки {int(MODULAR_GRID_CM)} см (docs/13 §15)"
            )

    return errors, warnings


# ---------------------------------------------------------------------------
# Интеграция с Unreal Editor 5.8 (`import unreal`)
# ---------------------------------------------------------------------------

def run_inside_unreal_editor(unreal_mod) -> AuditReport:
    report = AuditReport()
    eal = unreal_mod.EditorAssetLibrary
    asset_tools = unreal_mod.AssetToolsHelpers.get_asset_tools()

    # 1. Создание дерева каталогов /Game/HOE/...
    for directory in CANON_CONTENT_DIRS:
        if not eal.does_directory_exist(directory):
            eal.make_directory(directory)
            report.created_items.append(directory)

    # 2. Генерация и автозаполнение Data Assets каталогов (60 предметов / 44 контракта / 13 аудио-слотов / 9 биомов мира)
    da_specs = (
        ("/Game/HOE/Gameplay/Economy", "DA_CraftCatalog_Ashwood", "HoeCraftCatalogAsset"),
        ("/Game/HOE/Gameplay/Contracts", "DA_ContractCatalog_Ashwood", "HoeContractCatalogAsset"),
        ("/Game/HOE/Audio", "DA_AudioCatalog_Ashwood", "HoeAudioCatalogAsset"),
        ("/Game/HOE/Gameplay/Resonance", "DA_BiomeCatalog_World", "HoeBiomeCatalogAsset"),
        # DA_SeasonCampaign_S1_Ashes со Спринта 28 живёт в Game Feature-плагине:
        # /GF_Season1_Ashes/Data/ — создаётся tools/ue-editor/create_season_game_feature_data.py.
    )
    for pkg_dir, asset_name, cpp_class_name in da_specs:
        full_path = f"{pkg_dir}/{asset_name}"
        asset_obj = eal.load_asset(full_path) if eal.does_asset_exist(full_path) else None
        if asset_obj is None:
            cls = getattr(unreal_mod, cpp_class_name, None)
            if cls is not None:
                factory = unreal_mod.DataAssetFactory()
                factory.set_editor_property("data_asset_class", cls)
                asset_obj = asset_tools.create_asset(asset_name, pkg_dir, cls, factory)
                if asset_obj is not None:
                    report.created_items.append(full_path)
            else:
                report.warnings.append(f"C++ класс `{cpp_class_name}` не найден в отражении — соберите модуль HOE")

        if asset_obj is not None:
            if hasattr(asset_obj, "populate_from_default_catalog"):
                asset_obj.populate_from_default_catalog()
                eal.save_loaded_asset(asset_obj, False)
            elif hasattr(asset_obj, "populate_default_slots"):
                asset_obj.populate_default_slots()
                eal.save_loaded_asset(asset_obj, False)
            elif hasattr(asset_obj, "populate_canonical_nine_biomes"):
                asset_obj.populate_canonical_nine_biomes()
                eal.save_loaded_asset(asset_obj, False)
            elif hasattr(asset_obj, "populate_canonical_season_s1_ashes"):
                asset_obj.populate_canonical_season_s1_ashes()
                eal.save_loaded_asset(asset_obj, False)

    # 3. Генерация 9 канонических MI_* выкрасок по 5 трим-листам (docs/13 §3.4, §6)
    parent_mat = eal.load_asset("/Engine/BasicShapes/BasicShapeMaterial")
    mat_dir = "/Game/HOE/Art/Environment/Ashwood/Materials"
    mel = getattr(unreal_mod, "MaterialEditingLibrary", None)
    if parent_mat is not None and mel is not None:
        for mi_name, rgba, roughness in ASHWOOD_MATERIAL_INSTANCES:
            mi_path = f"{mat_dir}/{mi_name}"
            mi_obj = eal.load_asset(mi_path) if eal.does_asset_exist(mi_path) else None
            if mi_obj is None:
                mi_factory = unreal_mod.MaterialInstanceConstantFactoryNew()
                mi_obj = asset_tools.create_asset(
                    mi_name,
                    mat_dir,
                    unreal_mod.MaterialInstanceConstant,
                    mi_factory,
                )
                if mi_obj is not None:
                    report.created_items.append(mi_path)
            if mi_obj is not None:
                mel.set_material_instance_parent(mi_obj, parent_mat)
                color_val = unreal_mod.LinearColor(rgba[0], rgba[1], rgba[2], rgba[3])
                mel.set_material_instance_vector_parameter_value(mi_obj, "Color", color_val)
                mel.set_material_instance_scalar_parameter_value(mi_obj, "Roughness", roughness)
                mel.update_material_instance(mi_obj)
                eal.save_loaded_asset(mi_obj, False)

    # 4. Аудит всех ассетов в /Game
    registry = unreal_mod.AssetRegistryHelpers.get_asset_registry()
    all_assets = registry.get_assets_by_path("/Game", recursive=True) or []
    for asset_data in all_assets:
        pkg_path = str(asset_data.package_path)
        asset_name = str(asset_data.asset_name)
        if hasattr(asset_data, "asset_class_path"):
            class_name = str(asset_data.asset_class_path.asset_name)
        else:
            class_name = str(getattr(asset_data, "asset_class", ""))
        report.checked_assets += 1
        report.errors.extend(validate_asset_entry(pkg_path, asset_name, class_name))

    # 5. Аудит открытого уровня (бюджет <= 180 мешей + модульная сетка 400 см на SM_-китах)
    actor_subsys = unreal_mod.get_editor_subsystem(unreal_mod.EditorActorSubsystem)
    unique_meshes: List[str] = []
    kit_positions: List[Tuple[str, float, float]] = []
    if actor_subsys is not None:
        for actor in actor_subsys.get_all_level_actors():
            smc = actor.get_component_by_class(unreal_mod.StaticMeshComponent)
            if smc is None:
                continue
            sm = smc.get_editor_property("static_mesh")
            if sm is None:
                continue
            sm_path = sm.get_path_name()
            unique_meshes.append(sm_path)
            if sm.get_name().startswith("SM_"):
                loc = actor.get_actor_location()
                kit_positions.append((actor.get_actor_label(), float(loc.x), float(loc.y)))

    report.unique_level_meshes = len(set(unique_meshes))
    report.checked_grid_actors = len(kit_positions)
    lvl_errs, lvl_warns = validate_level_kit_metrics(unique_meshes, kit_positions)
    report.errors.extend(lvl_errs)
    report.warnings.extend(lvl_warns)

    # Сохранение Markdown-отчёта в HOE/Saved/Validation/latest_asset_audit.md
    saved_dir = Path(unreal_mod.Paths.project_saved_dir()) / "Validation"
    saved_dir.mkdir(parents=True, exist_ok=True)
    out_file = saved_dir / "latest_asset_audit.md"
    md = report.to_markdown()
    out_file.write_text(md, encoding="utf-8")
    unreal_mod.log(f"[HOE PIPELINE] Отчёт сохранён: {out_file} (ошибок: {len(report.errors)}, предупр.: {len(report.warnings)})")
    return report


# ---------------------------------------------------------------------------
# CLI-аудит репозитория и self-test без запущенного Unreal Editor
# ---------------------------------------------------------------------------

def audit_game_feature_plugins(repo_root: Path) -> List[str]:
    """Проверка HOE/Plugins/GameFeatures/*: префикс GF_, .uplugin как Game Feature, заголовки Hoe*, запись в .uproject."""
    import json

    errors: List[str] = []
    gf_root = repo_root / "HOE" / "Plugins" / "GameFeatures"
    if not gf_root.is_dir():
        return errors
    uproject_path = repo_root / "HOE" / "HOE.uproject"
    enabled_plugins = set()
    if uproject_path.is_file():
        try:
            uproject = json.loads(uproject_path.read_text(encoding="utf-8"))
            enabled_plugins = {p.get("Name") for p in uproject.get("Plugins", []) if p.get("Enabled")}
        except ValueError as exc:
            errors.append(f"`HOE/HOE.uproject` не парсится как JSON: {exc}")
    for required in ("GameFeatures", "ModularGameplay"):
        if gf_root.is_dir() and required not in enabled_plugins:
            errors.append(f"В `HOE/HOE.uproject` не включён плагин `{required}` (нужен для Game Feature-плагинов)")

    for plugin_dir in sorted(p for p in gf_root.iterdir() if p.is_dir()):
        name = plugin_dir.name
        rel = plugin_dir.relative_to(repo_root)
        if not name.startswith("GF_"):
            errors.append(f"Game Feature-плагин `{rel}` нарушает префикс `GF_` (docs/09 §7)")
        uplugin = plugin_dir / f"{name}.uplugin"
        if not uplugin.is_file():
            errors.append(f"Нет `{rel}/{name}.uplugin`")
            continue
        try:
            desc = json.loads(uplugin.read_text(encoding="utf-8"))
        except ValueError as exc:
            errors.append(f"`{rel}/{name}.uplugin` не парсится как JSON: {exc}")
            continue
        if desc.get("ExplicitlyLoaded") is not True:
            errors.append(f"`{name}.uplugin`: нужен `\"ExplicitlyLoaded\": true` (Game Feature грузит GameFeaturesSubsystem)")
        if desc.get("BuiltInInitialFeatureState") not in ("Installed", "Registered", "Loaded", "Active"):
            errors.append(f"`{name}.uplugin`: нет корректного `BuiltInInitialFeatureState`")
        dep_names = {d.get("Name") for d in desc.get("Plugins", [])}
        if "GameFeatures" not in dep_names:
            errors.append(f"`{name}.uplugin`: нет зависимости от плагина `GameFeatures`")
        if name not in enabled_plugins:
            errors.append(f"Плагин `{name}` не включён в `HOE/HOE.uproject`")
        for module in desc.get("Modules", []):
            mod_name = module.get("Name", "")
            mod_dir = plugin_dir / "Source" / mod_name
            if not (mod_dir / f"{mod_name}.Build.cs").is_file():
                errors.append(f"`{name}`: нет `Source/{mod_name}/{mod_name}.Build.cs`")
            public_dir = mod_dir / "Public"
            if public_dir.is_dir():
                for header in sorted(public_dir.rglob("*.h")):
                    if not header.name.startswith("Hoe"):
                        errors.append(f"Заголовок `{header.relative_to(repo_root)}` нарушает префикс `Hoe*` (docs/09 §7)")
    return errors


def audit_zone_kits(repo_root: Path) -> List[str]:
    """Ассет-листы зон (tools/building-plans/kits.json, docs/20): бюджет и имена SM-модулей."""
    script = repo_root / "tools" / "building-plans" / "make_kits.py"
    if not script.is_file():
        return []
    import importlib.util

    spec = importlib.util.spec_from_file_location("hoe_make_kits", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    kits, buildings = mod.load()
    if int(kits.get("budget_sm", 0)) != MAX_UNIQUE_ZONE_ASSETS:
        return [f"kits.json: budget_sm={kits.get('budget_sm')} не совпадает с MAX_UNIQUE_ZONE_ASSETS={MAX_UNIQUE_ZONE_ASSETS}"]
    errors, _warnings, _data = mod.analyse(kits, buildings)
    return [f"Ассет-лист зон (docs/20): {e}" for e in errors]


def audit_repository_tree(repo_root: Path) -> AuditReport:
    report = AuditReport()
    public_dir = repo_root / "HOE" / "Source" / "HOE" / "Public"
    if not public_dir.is_dir():
        report.errors.append(f"Не найден каталог заголовков `{public_dir}`")
        return report

    class_decl_re = re.compile(r"\b(?:class|struct)\s+(?:HOE_API\s+)?([A-Za-z0-9_]+)")
    allowed_cpp_prefixes = ("AHoe", "UHoe", "FHoe", "EHoe", "FFactionRep", "HOE")

    for header in sorted(public_dir.rglob("*.h")):
        report.checked_assets += 1
        if not header.name.startswith("Hoe") and header.name != "HOE.h":
            report.errors.append(f"Заголовок `{header.relative_to(repo_root)}` нарушает префикс `Hoe*` (docs/09 §7)")
        text = header.read_text(encoding="utf-8")
        for match in class_decl_re.finditer(text):
            sym = match.group(1)
            if sym.startswith(("U", "A", "F", "E")) and len(sym) > 3:
                # Игнорируем forward-декларации движковых типов (UWorld, APawn, UStaticMeshComponent, FVector...)
                line_start = text.rfind("\n", 0, match.start()) + 1
                line_end = text.find("\n", match.end())
                line = text[line_start : len(text) if line_end == -1 else line_end].strip()
                if line.endswith(";"):
                    continue
                if not sym.startswith(allowed_cpp_prefixes):
                    report.warnings.append(f"Символ `{sym}` в `{header.name}` вне префикса `Hoe`")

    # Спринт 28 / F4.3: Game Feature-плагины сезонов (docs/09 §7 — префикс GF_, docs/16 §4).
    report.errors.extend(audit_game_feature_plugins(repo_root))

    # docs/20: ассет-листы зон — бюджет <= 180 SM и нейминг модулей до моделирования.
    report.errors.extend(audit_zone_kits(repo_root))

    content_dir = repo_root / "HOE" / "Content"
    if content_dir.is_dir():
        for uasset in sorted(content_dir.rglob("*.uasset")):
            rel = uasset.relative_to(content_dir)
            parts = rel.parts
            pkg_path = "/Game/" + "/".join(parts[:-1]) if len(parts) > 1 else "/Game"
            asset_name = uasset.stem
            report.checked_assets += 1
            report.errors.extend(validate_asset_entry(pkg_path, asset_name, ""))

    return report


def run_self_test(repo_root: Path) -> int:
    # 1. Валидные канонические ассеты
    assert validate_asset_entry("/Game/HOE/Art/Environment/Ashwood/Materials", "MI_Timber_Tarred", "MaterialInstanceConstant") == []
    assert validate_asset_entry("/Game/HOE/Gameplay/Economy", "DA_CraftCatalog_Ashwood", "HoeCraftCatalogAsset") == []
    assert validate_asset_entry("/Game/HOE/Art/Environment/Ashwood", "T_Timber_D", "Texture2D") == []

    # 2. Негативные кейсы (вне /Game/HOE/, неверный префикс, Misc/, final_final)
    assert len(validate_asset_entry("/Game/StarterContent", "SM_Chair", "StaticMesh")) >= 1
    assert len(validate_asset_entry("/Game/HOE/Art/Props", "Wall_Timber_02", "StaticMesh")) >= 1
    assert len(validate_asset_entry("/Game/HOE/Misc", "SM_Box_01", "StaticMesh")) >= 1
    assert len(validate_asset_entry("/Game/HOE/Art/Props", "SM_Wall_final_final", "StaticMesh")) >= 1

    # 3. Модульная сетка 400 см и бюджет 180 мешей
    assert is_aligned_to_modular_grid(0.0, 0.0)
    assert is_aligned_to_modular_grid(-1200.0, 800.0)
    assert not is_aligned_to_modular_grid(250.0, 400.0)

    errs, warns = validate_level_kit_metrics(
        [f"/Game/HOE/Art/SM_{i}" for i in range(185)],
        [("SM_Wall_01", 400.0, 800.0), ("SM_Wall_Misplaced", 415.0, 800.0)],
    )
    assert len(errs) == 1 and len(warns) == 1

    # 4. Проверка реального дерева C++ заголовков репозитория
    repo_report = audit_repository_tree(repo_root)
    print(repo_report.to_markdown())
    return 0 if repo_report.passed else 1


def main(argv: Optional[Sequence[str]] = None) -> int:
    # Автоопределение запуска внутри Unreal Editor
    try:
        import unreal  # type: ignore

        report = run_inside_unreal_editor(unreal)
        print(report.to_markdown())
        return 0 if report.passed else 1
    except ImportError:
        pass

    parser = argparse.ArgumentParser(description="HOE UE 5.8 Asset Pipeline & Naming/Grid Validator")
    parser.add_argument("--audit-repo", action="store_true", help="Проверить C++ заголовки и Content/ репозитория")
    parser.add_argument("--self-test", action="store_true", help="Запустить модульные тесты правил пайплайна")
    args = parser.parse_args(argv)

    repo_root = Path(__file__).resolve().parents[2]
    if args.self_test:
        return run_self_test(repo_root)

    report = audit_repository_tree(repo_root)
    print(report.to_markdown())
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
