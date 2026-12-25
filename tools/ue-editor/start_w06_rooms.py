from pathlib import Path
import sys,time,importlib,traceback
sys.path.insert(0,str(Path(__file__).parent))
from place_w06_basin import *
def stage_rooms():
    for _ in range(56):yield
    assert world.get_name()=='Province_West'
    print('ROOM_READY')
    deadline=time.monotonic()+1800
    f=src/'rooms.go'
    while time.monotonic()<deadline:
        if f.exists():
            mode=f.read_text(encoding='utf-8-sig').strip()
            f.unlink()
            if mode=='end':return
            try:
                import test_w06_rooms
                yield from importlib.reload(test_w06_rooms).run(mode)
            except Exception:u.log_error(traceback.format_exc())
        yield
install(stage_rooms)
