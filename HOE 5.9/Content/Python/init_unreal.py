"""HOE editor startup hook (UE runs every Content/Python/init_unreal.py automatically).

If the prototype level /Game/HOE/Maps/BorPassazh does not exist yet, it is built once,
automatically, right after the editor has finished starting (see
tools/ue-editor/build_borpassazh_level.py). An existing map is never touched.

Sprint 28 / F4.3: if the GameFeatureData of the season plugin
(HOE/Plugins/GameFeatures/GF_Season1_Ashes/Content/GF_Season1_Ashes.uasset) is missing or has no register action, it is created/fixed once
the same way (see tools/ue-editor/create_season_game_feature_data.py). Commit it yourself via git-lfs.

Opt out: set environment variable HOE_SKIP_AUTOBUILD=1 before launching the editor.
"""
import os
import sys

import unreal  # type: ignore

_MAP_PATH = "/Game/HOE/Maps/BorPassazh"
_TAG = "[BOR-PASSAZH][startup]"
_MIN_TICKS = 60          # let the editor settle (UI, startup map) before switching levels
_MAX_TICKS = 60 * 120    # give up waiting for the asset registry after ~2 minutes of ticks

_state = {"handle": None, "ticks": 0}


def _map_file_exists():
    content_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_content_dir())
    return os.path.isfile(os.path.join(content_dir, "HOE", "Maps", "BorPassazh.umap"))


def _tools_dir():
    project_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    return os.path.normpath(os.path.join(project_dir, "..", "tools", "ue-editor"))


def _registry_busy():
    try:
        return unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets()
    except Exception:  # noqa: BLE001
        return False


def _stop():
    if _state["handle"] is not None:
        unreal.unregister_slate_post_tick_callback(_state["handle"])
        _state["handle"] = None


def _gfd_file_ready():
    """File exists and contains the register action; without it the plugin activates but the season stays off."""
    project_dir = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
    path = os.path.join(project_dir, "Plugins", "GameFeatures", "GF_Season1_Ashes", "Content", "GF_Season1_Ashes.uasset")
    if not os.path.isfile(path):
        return False
    with open(path, "rb") as handle:
        return b"HoeGameFeatureAction_RegisterSeason" in handle.read()


def _ensure_season_game_feature_data():
    if _gfd_file_ready():
        return
    tools = _tools_dir()
    if not os.path.isfile(os.path.join(tools, "create_season_game_feature_data.py")):
        return
    try:
        if tools not in sys.path:
            sys.path.append(tools)
        import create_season_game_feature_data  # noqa: WPS433
        unreal.log("%s GameFeatureData GF_Season1_Ashes is missing or has no register action - fixing it now" % _TAG)
        create_season_game_feature_data.create()
    except Exception as exc:  # noqa: BLE001
        unreal.log_error("%s GameFeatureData auto-create failed: %s" % (_TAG, exc))


def _on_tick(_delta_seconds):
    _state["ticks"] += 1
    if _state["ticks"] < _MIN_TICKS:
        return
    if _registry_busy() and _state["ticks"] < _MAX_TICKS:
        return
    _stop()

    _ensure_season_game_feature_data()

    if _map_file_exists():
        return
    tools = _tools_dir()
    if not os.path.isfile(os.path.join(tools, "build_borpassazh_level.py")):
        unreal.log_warning("%s builder not found in %s - skipped" % (_TAG, tools))
        return
    try:
        if tools not in sys.path:
            sys.path.append(tools)
        import build_borpassazh_level  # noqa: WPS433
        unreal.log("%s %s is missing - building it now" % (_TAG, _MAP_PATH))
        build_borpassazh_level.build(_MAP_PATH)
    except Exception as exc:  # noqa: BLE001
        unreal.log_error("%s auto-build failed: %s" % (_TAG, exc))


if os.environ.get("HOE_SKIP_AUTOBUILD", "") != "1" and (not _map_file_exists() or not _gfd_file_ready()):
    # Slate ticks only in the interactive editor, so commandlets (cook, etc.) never trigger this.
    _state["handle"] = unreal.register_slate_post_tick_callback(_on_tick)
