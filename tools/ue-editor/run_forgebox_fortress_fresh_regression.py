from pathlib import Path
base=Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
expected=None
for name in ("refresh_forgebox_fortress_detail_fixtures.py","run_forgebox_fortress_detail_live.py"):
    p=base/name;scope={"__name__":"__main__","__file__":str(p),"CAPTURE_AFTER_SIE":True,"EXPECTED_WALL_MESHES":expected}
    exec(compile(p.read_text(encoding="utf-8-sig"),str(p),"exec"),scope,scope)
    expected=scope.get("expected",expected)