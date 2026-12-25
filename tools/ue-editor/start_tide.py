from pathlib import Path
import sys,time,importlib,traceback
sys.path.insert(0,str(Path(__file__).parent))
from place_w06_basin import *
def stage_tide():
    for _ in range(50):yield
    print('TIDE_READY',world.get_name())
    assert world.get_name()=='Province_West'
    f=src/'tide.run'
    until=time.monotonic()+1800
    while time.monotonic()<until:
        if f.exists():
            what=f.read_text(encoding='utf-8-sig').strip()
            f.unlink()
            if what=='end':return
            try:
                import place_tide
                yield from importlib.reload(place_tide).work(what)
            except Exception:u.log_error(traceback.format_exc())
        yield
install(stage_tide)
