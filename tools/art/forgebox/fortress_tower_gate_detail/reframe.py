import bpy as b
from pathlib import Path
p=Path(__file__).parent/'01_Tower'
b.ops.wm.open_mainfile(filepath=str(p/'Detail.blend'));sc=b.context.scene;sc.camera.data.ortho_scale=49;sc.render.resolution_y=905
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(p/'Detail.blend'),compress=True)
sc.render.filepath=str(p/'three.png');b.ops.render.render(write_still=True)
