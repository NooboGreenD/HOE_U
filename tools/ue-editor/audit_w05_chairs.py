import unreal as u
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/HOE/Maps/Province_West')
import test_w05_interiors as probe
probe.current(set(probe.read(probe.src/'towns.json')))
probe.check()
