"""Refine ONLY the five newly authored river material graphs and capture fresh warm editor screenshots."""
import pathlib
base=pathlib.Path(r"E:\HOE_5\HOE_U\tools\ue-editor")
p=base/"prepare_forgebox_river_sandbox.py"
env={"__name__":"__main__","__file__":str(p),"REFINE_ONLY":True}
exec(compile(p.read_text(encoding="utf-8"),str(p),"exec"),env,env)
shot=base/"capture_forgebox_river_views.py"
exec(compile(shot.read_text(encoding="utf-8"),str(shot),"exec"),globals(),globals())
