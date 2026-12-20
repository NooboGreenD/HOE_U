#!/usr/bin/env python3
"""Legacy East helpers. The old production writer has been retired."""
import hashlib
import json
import math
import shutil
import sys
from collections import Counter
from pathlib import Path

import unreal as u

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SAVED = ROOT / "HOE/Saved"
sys.path[:0] = [str(HERE)]
import build_continental_rolling_stock as rolling  # noqa: E402
import build_kit_meshes as kit  # noqa: E402

MAP = "/Game/HOE/Maps/Province_West"
TAG = "HoeContinentalTransport"
actors = u.get_editor_subsystem(u.EditorActorSubsystem)
levels = u.get_editor_subsystem(u.LevelEditorSubsystem)
world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()


def component(actor, name):
    return next((c for c in actor.get_components_by_class(u.ActorComponent) if c.get_name() == name), None)


def main():
    raise RuntimeError("Legacy East generation retired. Do not reapply install_continental_transport to Province_West.")


if __name__ == "__main__":
    main()
