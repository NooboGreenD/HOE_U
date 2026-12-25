from pathlib import Path
import sys,time,importlib,traceback
sys.path.insert(0,str(Path(__file__).parent))
from place_w06_basin import *
def main():
    assert world.get_name()=='Province_West'
    cur=current({'Ferry_Ship_00','Ferry_Stop_0','W06_BasinMaster','W06_Quay_7'})
    a=cur['Ferry_Ship_00']
    info={k:[xyz(x) for x in a.get_editor_property(k)]for k in ('westbound','eastbound','landings')}
    info['area']={}
    for k,b in cur.items():
        p=pos(b)
        if math.dist(p[:2],pos(a)[:2])<9200:
            info['area'][k]=[p,b.get_actor_rotation().yaw,xyz(b.get_actor_bounds(False)[1])]
    (src/'ferry_check.json').write_text(json.dumps(info))
    print('MOLE_START',len(info['area']),dirty())
    end=time.monotonic()+1200
    f=src/'mole.go'
    while time.monotonic()<end:
        if f.exists():
            cmd=f.read_text(encoding='utf-8-sig').strip();f.unlink()
            if cmd=='end':return
            try:
                import place_mole
                yield from importlib.reload(place_mole).work(cmd)
            except Exception:u.log_error(traceback.format_exc())
        yield
install(main)
