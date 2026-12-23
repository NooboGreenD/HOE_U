"""One unique shell per service, preserving all initial assets."""
import sys,json
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_et20 import Mesh,art,gear,publish,merge,glass,s,report,body,S
def materials():
    art.pal.update(coal=art.pal['obsidian'],Steel=u.load_asset('/Game/HOE/Art/Environment/Ashwood/Materials/MI_Dress_RailSteel'),BlackMetal=art.pal['iron'],Brass=art.pal['gold'],glass=glass())
    art.pal.update({k:u.load_asset(art.dest+'/M_W05_'+v) for k,v in dict(fir='Fir',oak='Oak',wood='Bark',grey='Silverwood',dark='Tar').items()})
    assert all(art.pal.values())
def head():
    m,c=body('HL01')
    publish('HL01R',m)
    publish('HL01R_Walk',c,True)
    driver=gear('Driver')
    publish('Crank',driver)
    m=Mesh(640)
    for x in (-1980,-1620,1620,1980):merge(m,driver,(x,0,170))
    for x in (-429,429):
        merge(m,gear('Fly'),(x,-346,384))
        m.tube('gold',(x+81,-287,384),((-914 if x<0 else 914),-287,393),12,12,12)
    for d in S:
        for k in (-1800,1800):
            m.tube('copper',(k-102,d*812,170),(k+258,d*812,170),19,19,10)
    publish('HL01Gear',m)
if __name__=='__main__':
    materials()
    head()
    (s/'pilot.json').write_text(json.dumps(report,indent=2))
    from et20_interiors import district,roles,shell
    for role in ['Tender',*roles]:
        m,c=district(role)
        publish(shell(role),m)
        publish(shell(role)+'_Walk',c,True)
    assert len(report)==42
    (s/'districts.json').write_text(json.dumps(report,indent=2))
