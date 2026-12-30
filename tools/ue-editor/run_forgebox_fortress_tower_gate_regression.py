from pathlib import Path
base=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
for name in ("import_forgebox_fortress_tower_gate.py","run_forgebox_fortress_detail_live.py"):
    p=base/name;scope={"__name__":"__main__","__file__":str(p),"CAPTURE_AFTER_SIE":True,"TOWER_GATE_AFTER_SIE":True}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)