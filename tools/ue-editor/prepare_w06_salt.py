from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from violet_finishes import art,coat,ash,dest,base,u
def tint(name,c,energy):
    path=dest+'/M_W06_'+name
    if u.EditorAssetLibrary.does_asset_exist(path):return u.load_asset(path)
    base.MAT_DIR=dest;m=base._new_material('M_W06_'+name)
    rgb=base._expr(m,u.MaterialExpressionConstant3Vector,-470,60,constant=u.LinearColor(*c,1))
    e=base._op(m,u.MaterialExpressionMultiply,-230,160,rgb,None,const_b=energy)
    mel=u.MaterialEditingLibrary
    assert mel.connect_material_property(rgb,'',u.MaterialProperty.MP_BASE_COLOR)
    assert mel.connect_material_property(e,'',u.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    assert u.EditorAssetLibrary.save_loaded_asset(m,False)
    return m
def palette2():
    # Dark salt stains and sun-bleached faces, with different roughness for wood and fired clay.
    shades={
    'Galena':((.014,.018,.022),(.096,.107,.116),False,.7,.035),
    'Cinder':((.023,.018,.014),(.14,.099,.075),False,.84,0),
    'Fired':((.048,.018,.012),(.244,.083,.045),False,.81,0),
    'Lichen':((.017,.022,.021),(.103,.13,.106),False,.82,.04),
    'Smoke':((.016,.013,.012),(.084,.064,.059),False,.79,0),
    'Limewash':((.117,.095,.073),(.425,.37,.277),False,.91,0),
    'Dun':((.068,.051,.035),(.34,.243,.151),False,.87,0),
    'Pewter':((.065,.07,.065),(.225,.247,.233),False,.91,0),
    'RedEarth':((.073,.028,.019),(.209,.088,.054),False,.9,0),
    'Umber':((.034,.024,.021),(.169,.117,.086),True,.83,0),
    'TarOak':((.012,.011,.01),(.073,.055,.036),True,.78,0),
    'Shipwood':((.048,.034,.02),(.186,.13,.079),True,.85,0),
    'DampStone':((.027,.023,.02),(.128,.124,.107),False,.68,0),
    'Cobble':((.04,.037,.03),(.194,.165,.134),False,.88,0),
    'GreenCopper':((.013,.028,.023),(.083,.136,.112),False,.56,.27)}
    mats={}
    for k,v in shades.items():
        print('PREP_W06',k,flush=True)
        mats[k]=coat('Port'+k,*v)
    for j,e in enumerate([.54,1.64,4.1]):
        mats['Glow'+str(j)]=tint('PortGlow'+str(j),(.97,.492,.182),e)
    art.pal.update({'Port'+k:v for k,v in mats.items()})
    return mats

if __name__=='__main__':
    palette2()
    print('PREP_W06_READY')


