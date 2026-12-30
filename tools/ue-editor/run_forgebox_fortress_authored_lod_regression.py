from pathlib import Path
base=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
expected=None
for name in ("import_forgebox_fortress_authored_lods.py","run_forgebox_fortress_detail_live.py"):
    p=base/name;scope={"__name__":"__main__","__file__":str(p),"CAPTURE_AFTER_SIE":True,"TOWER_GATE_AFTER_SIE":True,"EXPECTED_WALL_MESHES":expected}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
    if name.startswith("import_"):expected=[m.get_name() for m in scope["new"]]