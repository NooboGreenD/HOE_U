#!/usr/bin/env python3
"""Дальний вид Province_Ashwood: подробные ячейки грузятся в радиусе 768 м, дальше стоит лёгкий слой HLOD без коллизии.

Запуск при закрытом редакторе, после build_province_ashwood.py и build_province_landmarks.py, в два шага:
  UnrealEditor-Cmd.exe HOE.uproject -ExecutePythonScript=".../build_province_far_view.py" -RenderOffscreen -SCCProvider=None -unattended
  UnrealEditor-Cmd.exe HOE.uproject /Game/HOE/Maps/Province_Ashwood -run=WorldPartitionBuilderCommandlet
      -Builder=WorldPartitionHLODsBuilder -AllowCommandletRendering -SCCProvider=None -unattended

Второй шаг повторять после каждой правки леса, домов или ориентиров: иначе вдали останется старый вид.
"""
import os
import sys

import unreal  # type: ignore

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_province_ashwood as prov  # noqa: E402

LOADING_RANGE = 76800
MIN_EXTENT = 600.0      # мельче этого за 768 м не видно: камни, бочки, кусты в дальний слой не попадают


def build():
    if not unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).load_level(prov.MAP_PATH):
        raise RuntimeError("не открыта карта " + prov.MAP_PATH)
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    layer = unreal.load_asset(prov.MAP_PATH + "_HLODLayer_Instanced")
    # Слияние всего леса в один меш (второй слой шаблона) съело бы память: хватает экземпляров.
    layer.set_editor_property("parent_layer", None)
    layer.set_editor_property("is_spatially_loaded", False)
    rules = layer.get_editor_property("hlod_builder_settings")
    rules.set_editor_property("instance_filtering_type", unreal.InstanceFilteringType.FILTER_MINIMUM_EXTENT)
    rules.set_editor_property("minimum_extent", MIN_EXTENT)
    unreal.EditorAssetLibrary.save_loaded_asset(layer, False)
    if not unreal.HoeWorldBuilderLibrary.set_streaming_grid(world, int(prov.CELL), LOADING_RANGE, layer):
        raise RuntimeError("не заданы ячейки подгрузки")
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("карта не сохранена")
    unreal.log("[FARVIEW] готово, теперь шаг WorldPartitionHLODsBuilder")


if __name__ == "__main__":
    build()
