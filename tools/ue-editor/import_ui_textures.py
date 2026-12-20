"""Переносит картинки интерфейса в /Game/HOE/Art/UI.

Запуск при закрытом редакторе:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../import_ui_textures.py" -SCCProvider=None -unattended

Детали окон рисуют tools/ui/make_ui_textures.py и make_gear_textures.py, значки снаряжения снимает с моделей render_gear_icons.py, табличка входа в зону берётся из docs/assets/ui/labels.
HOE_UI_LABELS: другая папка с табличками. HOE_UI_READY: папка с уже готовыми картинками, переносятся только они; лист карты рисуется несколько минут.
"""
import os
import shutil
import sys

import unreal

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools", "ui"))
import make_gear_textures  # noqa: E402
import make_map_texture  # noqa: E402
import make_ui_textures  # noqa: E402

DEST = "/Game/HOE/Art/UI"


def run():
    src = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_intermediate_dir()), "HoeUi")
    if os.environ.get("HOE_UI_READY"):
        src = os.environ["HOE_UI_READY"]
    else:
        make_ui_textures.make(src)
        make_gear_textures.make(src)
        make_map_texture.make(src)
        make_map_texture.make_east(src)
        make_map_texture.make_sea(src)
        make_map_texture.make_cradle(src)
        labels = os.environ.get("HOE_UI_LABELS") or os.path.join(ROOT, "docs", "assets", "ui", "labels")
        shutil.copyfile(os.path.join(labels, "label-zone-banner-west.png"), os.path.join(src, "T_UI_BannerWest.png"))
    tasks = []
    for name in sorted(os.listdir(src)):
        t = unreal.AssetImportTask()
        for k, v in (("filename", os.path.join(src, name)), ("destination_path", DEST), ("automated", True), ("replace_existing", True), ("save", False)):
            t.set_editor_property(k, v)
        tasks.append(t)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks(tasks)
    for t in tasks:
        path = "%s/%s" % (DEST, os.path.splitext(os.path.basename(t.get_editor_property("filename")))[0])
        tex = unreal.EditorAssetLibrary.load_asset(path)
        if tex is None:
            raise RuntimeError("не перенесена картинка " + path)
        for k, v in (("compression_settings", unreal.TextureCompressionSettings.TC_EDITOR_ICON), ("lod_group", unreal.TextureGroup.TEXTUREGROUP_UI),
                     ("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_SIMPLE_AVERAGE if "/T_UI_Gear_" in path else unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS), ("never_stream", True), ("srgb", True)):
            tex.set_editor_property(k, v)
        if not unreal.EditorAssetLibrary.save_loaded_asset(tex, False):
            raise RuntimeError("не сохранена картинка " + path)
        unreal.log("[UI] " + path)


run()
