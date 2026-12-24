from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
import build_w06_approach as kit
kit.init()
kit.plan=kit.read('wide')
original=kit.save
def revised(n,m,p,y=0,solid=True):original('Wide'+n,m,p,y,solid)
kit.save=revised
kit.viaduct()
(kit.src/'wide_decks.json').write_text(kit.json.dumps(kit.records))
print('VIOLET_WIDE',len(kit.records))
