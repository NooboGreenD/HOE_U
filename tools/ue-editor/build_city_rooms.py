import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from build_city_train import build
build(['Hall','Market','Library','Sleeper','Rows','Habitat','Commons'],'rooms')
