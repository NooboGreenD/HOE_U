"""Build the 20 individually addressable section shells and walk volumes."""
from pathlib import Path
import sys,json
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_et20_districts import materials,publish,s,report
from et_city import city,roles,names,kit
def build(selection,label):
    materials()
    assert not set(''.join(names.values())).difference(kit.GLYPHS),set(''.join(names.values())).difference(kit.GLYPHS)
    for r in selection:
        m,c=city(r)
        publish('City_'+r+'_Hull',m)
        publish('City_'+r+'_Walk',c,True)
    (s/(label+'.json')).write_text(json.dumps(report,indent=2))
if __name__=='__main__':build(['HL01','Tender']+[r for r in roles if r not in ('Hall','Commons','Rows','Market','Library','Sleeper','Habitat')],'city')
