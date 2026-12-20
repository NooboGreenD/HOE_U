#!/usr/bin/env python3
"""Upgrade the two existing map-sheet actors. Never rebuild or remove terrain."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import unreal as u  # type: ignore

sys.dont_write_bytecode = True
WORKSPACE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_cradle_sketch as b  # noqa: E402


def run():
    saved = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_saved_dir()))
    report_path = saved / "Reports/cradle_integration_districts.json"
    if report_path.exists():
        raise RuntimeError("Map sheets already recorded: " + str(report_path))
    report = json.loads((saved / "Reports/cradle_integration_build.json").read_text(encoding="utf-8"))
    world, levels, actors, packages = b.open_production()
    land = b.unique(actors, b.ROOT_LABEL, u.Landscape)
    mesh = b.inspect_landscape(land, *report["components_xy"])
    cradle = b.unique(actors, "Districts_Cradle", u.HoeDistrictMap)
    east = b.unique(actors, "Districts_East", u.HoeDistrictMap)
    tiles = b.cs.load_tiles()
    x0, y0, px, py = b.cs.extent(tiles)
    nx, ny = report["coarse_samples"]
    if [x0, y0] != report["origin_cm"] or [px * b.cs.COMPONENT, py * b.cs.COMPONENT] != report["span_cm"]:
        raise RuntimeError("Tile geometry differs from the saved Landscape")
    labels = [b.cs.province_at_canvas(tiles, *b.cs.Sketch.to_canvas(x0 + i * b.cs.STEP, y0 + j * b.cs.STEP))
              for j in range(ny) for i in range(nx)]
    backup = Path(report["backup"]).resolve(strict=True) / "Before_District_Mask"
    if not backup.is_relative_to(saved.resolve()) or not (backup / "source_manifest.json").is_file():
        raise RuntimeError("No verified source rollback directory for the map update")
    rels = [Path("HOE/Content/HOE/Maps/Province_West.umap")]
    touched = []
    for a in (cradle, east):
        package = packages[a.get_path_name()]
        if not package.startswith("/Game/__ExternalActors__/HOE/Maps/Province_West/"):
            raise RuntimeError("Unexpected map-sheet package: " + package)
        touched.append(package)
        rels.append(Path("HOE/Content") / (package.removeprefix("/Game/") + ".uasset"))
    receipts = {}
    for p in rels:
        src, dst = WORKSPACE / p, backup / p
        dst.parent.mkdir(parents=True, exist_ok=True)
        if not dst.exists():
            shutil.copy2(src, dst)
        if src.read_bytes() != dst.read_bytes():
            raise RuntimeError("Pre-update snapshot differs: " + str(p))
        receipts[p.as_posix()] = hashlib.sha256(dst.read_bytes()).hexdigest()
    b.install_province_grids(cradle, east, x0, y0, nx, ny, labels)
    if not levels.save_current_level():
        raise RuntimeError("Cannot save the two updated district sheets")
    result = {"world": world.get_path_name(), "untouched_landscape": mesh, "mask": [nx, ny], "step_cm": b.cs.STEP,
              "saved_sheet_actor_packages": touched, "mask_backup_sha256": receipts}
    with report_path.open("x", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    b.log(f"saved {nx}x{ny} province grid on Districts_Cradle and Districts_East; Landscape unchanged")


if __name__ == "__main__":
    run()
