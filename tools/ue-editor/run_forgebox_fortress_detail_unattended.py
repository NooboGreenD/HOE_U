"""Run import and authoring regression once, in an isolated editor session."""
import unreal as u
from pathlib import Path
base=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
for name in ("import_forgebox_fortress_detail.py","prepare_forgebox_fortress_detail.py","validate_forgebox_fortress_detail.py"):
    p=base/name;scope={"__name__":"__main__","__file__":str(p)}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
print("HOE FORTRESS UNATTENDED AUTHORING PASS")
