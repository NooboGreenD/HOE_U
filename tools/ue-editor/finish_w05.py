"""Final live W05 pass. Run only on Province_West after sculpt_w05_basin."""
from pathlib import Path
import sys,traceback,importlib
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import place_w05_basin as basin
import place_w05_life as life
import test_w05_interiors as interaction
importlib.reload(basin)
importlib.reload(life)
importlib.reload(interaction)
def finish():
    yield from basin.run()
    yield
    life.main()
    yield
    interaction.check()
    print('W05_FINISHED')
if __name__=='__main__':basin.install(finish)
