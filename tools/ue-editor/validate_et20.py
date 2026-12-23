"""Refresh the editor preview, then start the isolated test after the display has settled."""
import sys
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from fit_et20 import run as fit
from sculpt_w05_basin import install
def begin():
    fit(True)
    for _ in range(6):yield
    from test_et20 import run,Test
    run()
    u.et20_test=Test()
if __name__=='__main__':install(begin)
