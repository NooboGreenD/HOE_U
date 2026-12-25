import sys,time,traceback
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from place_w06_fill import *
def basin():
    for _ in range(75):yield
    print('BASIN_BEGIN',world.get_name(),dirty())
    assert not dirty() and world.get_name()=='Province_West'
    yield from stage()
    while editor.is_in_play_in_editor() or getattr(u.w06_wide_test,'status','exit')!='exit':yield
    for _ in range(40):yield
    from place_w06_basin import run
    yield from run()
if __name__=='__main__':install(basin)
