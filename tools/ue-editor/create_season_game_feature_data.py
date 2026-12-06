#!/usr/bin/env python3
"""Create the GameFeatureData asset of the season plugin GF_Season1_Ashes (Sprint 28 / F4.3, docs/16 section 4).

EASIEST WAY:
    Editor menu  Tools -> Execute Python Script...  -> pick this file.

OR one line in the Output Log console (mode "Cmd"):
    py "E:/HOE_5/HOE_U/tools/ue-editor/create_season_game_feature_data.py"

What it does (safe to re-run):
  1. Loads the plugin module HoeSeasonAshes so its C++ classes are visible to Python.
  2. Creates /GF_Season1_Ashes/GF_Season1_Ashes (GameFeatureData) if missing
     -> file HOE/Plugins/GameFeatures/GF_Season1_Ashes/Content/GF_Season1_Ashes.uasset
  3. Adds the action "HOE: Register Season (S1 Ashes)" (UHoeGameFeatureAction_RegisterSeason) to Actions.
     Without this action the plugin activates but the season never registers in the HOE core.
  4. Creates and fills /GF_Season1_Ashes/Data/DA_SeasonCampaign_S1_Ashes (chapter catalog, optional).
  5. Saves. The .uasset files are binary LFS assets: commit them yourself (git lfs lock / add / commit).

AUTOMATIC: HOE/Content/Python/init_unreal.py runs create() on editor startup if the GameFeatureData file is missing
or was saved without the register action.

MANUAL FALLBACK (if a step fails, the log says which one):
  Content Browser -> Settings -> Show Plugin Content -> GF_Season1_Ashes Content ->
  right click -> Miscellaneous -> Data Asset -> GameFeatureData -> name GF_Season1_Ashes ->
  open it -> Actions -> + -> "HOE: Register Season (S1 Ashes)" -> Save.
"""
import os

import unreal  # type: ignore


TAG = "[GF S1 ASHES]"
PLUGIN_NAME = "GF_Season1_Ashes"
MODULE_NAME = "HoeSeasonAshes"
GFD_DIR = "/" + PLUGIN_NAME
GFD_NAME = PLUGIN_NAME
ACTION_CLASS = "HoeGameFeatureAction_RegisterSeason"
CATALOG_DIR = GFD_DIR + "/Data"
CATALOG_NAME = "DA_SeasonCampaign_S1_Ashes"
CATALOG_CLASS = "HoeSeasonCampaignCatalogAsset"


def gfd_file_path():
    project_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    return os.path.join(project_dir, "Plugins", "GameFeatures", PLUGIN_NAME, "Content", GFD_NAME + ".uasset")


def gfd_file_exists():
    return os.path.isfile(gfd_file_path())


def gfd_file_ready():
    """True when the asset file exists AND references the register action (name table of the .uasset is plain text)."""
    if not gfd_file_exists():
        return False
    with open(gfd_file_path(), "rb") as handle:
        return ACTION_CLASS.encode("ascii") in handle.read()


def _find_class(name):
    """Python exposes only Blueprint-visible classes as unreal.<Name>; others are reachable by /Script path."""
    cls = getattr(unreal, name, None)
    if cls is not None:
        return cls
    try:
        return unreal.load_class(None, "/Script/%s.%s" % (MODULE_NAME, name))
    except Exception:  # noqa: BLE001
        return None


def _load_plugin_module():
    loader = getattr(unreal, "load_module", None)
    if loader is None:
        return
    try:
        loader(MODULE_NAME)
    except Exception as exc:  # noqa: BLE001
        unreal.log_warning("%s load_module(%s) failed: %s (build the editor target first)" % (TAG, MODULE_NAME, exc))


def _create_data_asset(asset_tools, eal, pkg_dir, name, cls):
    full_path = "%s/%s" % (pkg_dir, name)
    if eal.does_asset_exist(full_path):
        return eal.load_asset(full_path), False
    if not eal.does_directory_exist(pkg_dir):
        eal.make_directory(pkg_dir)
    factory = unreal.DataAssetFactory()
    factory.set_editor_property("data_asset_class", cls)
    return asset_tools.create_asset(name, pkg_dir, cls, factory), True


def _ensure_register_action(gfd):
    action_cls = _find_class(ACTION_CLASS)
    if action_cls is None:
        unreal.log_error("%s class %s not found - is the plugin module %s compiled?" % (TAG, ACTION_CLASS, MODULE_NAME))
        return False
    try:
        actions = list(gfd.get_editor_property("actions") or [])
    except Exception as exc:  # noqa: BLE001
        unreal.log_error("%s cannot read GameFeatureData.Actions (%s) - add the action manually" % (TAG, exc))
        return False
    for action in actions:
        if action is not None and action.get_class().get_name() == ACTION_CLASS:
            unreal.log("%s action %s already present" % (TAG, ACTION_CLASS))
            return True
    try:
        action = unreal.new_object(action_cls, outer=gfd)
        actions.append(action)
        gfd.set_editor_property("actions", actions)
    except Exception as exc:  # noqa: BLE001
        unreal.log_error("%s cannot add %s (%s) - add it manually: Actions -> + -> HOE: Register Season" % (TAG, ACTION_CLASS, exc))
        return False
    unreal.log("%s action %s added" % (TAG, ACTION_CLASS))
    return True


def create():
    """Returns True when the GameFeatureData exists and contains the register action."""
    _load_plugin_module()
    eal = unreal.EditorAssetLibrary
    asset_tools = unreal.AssetToolsHelpers.get_asset_tools()

    gfd_cls = getattr(unreal, "GameFeatureData", None)
    if gfd_cls is None:
        unreal.log_error("%s unreal.GameFeatureData missing - enable the GameFeatures plugin (HOE.uproject)" % TAG)
        return False

    try:
        gfd, created = _create_data_asset(asset_tools, eal, GFD_DIR, GFD_NAME, gfd_cls)
    except Exception as exc:  # noqa: BLE001
        unreal.log_error("%s cannot create %s/%s: %s (is the plugin mounted? see MANUAL FALLBACK)" % (TAG, GFD_DIR, GFD_NAME, exc))
        return False
    if gfd is None:
        unreal.log_error("%s GameFeatureData %s/%s was not created - see MANUAL FALLBACK in this script" % (TAG, GFD_DIR, GFD_NAME))
        return False
    if created:
        unreal.log("%s created %s/%s" % (TAG, GFD_DIR, GFD_NAME))

    ok = _ensure_register_action(gfd)
    if not eal.save_loaded_asset(gfd, False):
        unreal.log_error("%s cannot save %s (read-only file? git lfs lock it first)" % (TAG, gfd_file_path()))
        ok = False

    catalog_cls = getattr(unreal, CATALOG_CLASS, None)
    if catalog_cls is not None:
        try:
            catalog, cat_created = _create_data_asset(asset_tools, eal, CATALOG_DIR, CATALOG_NAME, catalog_cls)
            if catalog is not None:
                if hasattr(catalog, "populate_canonical_season_s1_ashes"):
                    catalog.populate_canonical_season_s1_ashes()
                eal.save_loaded_asset(catalog, False)
                if cat_created:
                    unreal.log("%s created %s/%s" % (TAG, CATALOG_DIR, CATALOG_NAME))
        except Exception as exc:  # noqa: BLE001
            unreal.log_warning("%s catalog %s skipped: %s" % (TAG, CATALOG_NAME, exc))

    if ok:
        unreal.log("%s DONE. Commit via LFS: HOE/Plugins/GameFeatures/%s/Content/*.uasset" % (TAG, PLUGIN_NAME))
        unreal.log("%s Check in PIE: console 'hoe.Season.Status' -> active S1_Ashes" % TAG)
    return ok


if __name__ == "__main__":
    create()
