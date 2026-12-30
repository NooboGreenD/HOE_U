from pathlib import Path
base=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
for name in ("validate_forgebox_fortress_showcase_scuppers.py","capture_forgebox_fortress_showcase.py"):
    p=base/name;scope={"__name__":"__main__","__file__":str(p)}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)