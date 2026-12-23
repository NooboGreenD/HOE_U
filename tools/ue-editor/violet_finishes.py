"""Regional weathering on W06 architecture only. Reuse the project's linear grunge and relief textures."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from violet_core import *
from build_w05_forest import base,setprops
ash='/Game/HOE/World/West/Ashwood/'
# Dry pigment, salt-stained pigment, grain, roughness, metallic.
pigments={
 'Clay':((.105,.026,.014),(.34,.122,.054),False,.78,0),
 'Oxblood':((.063,.014,.011),(.206,.057,.032),False,.76,0),
 'Bluestone':((.035,.04,.046),(.094,.109,.115),False,.73,0),
 'Reef':((.051,.045,.04),(.183,.149,.112),False,.86,0),
 'Shell':((.241,.185,.126),(.512,.439,.33),False,.89,0),
 'Ochre':((.184,.093,.041),(.374,.235,.133),False,.87,0),
 'Verdigris':((.061,.086,.07),(.139,.246,.209),False,.59,.22),
 'Pitch':((.019,.015,.013),(.069,.052,.045),True,.81,0),
 'SaltOak':((.077,.042,.024),(.226,.159,.092),True,.72,0),
 'FadedBlue':((.021,.043,.052),(.104,.164,.17),True,.75,0),
 'Wine':((.064,.014,.013),(.207,.059,.038),True,.78,0)}
def coat(name,dark,light,timber,rough,metal):
    path=dest+'/M_W06_'+name
    if eal.does_asset_exist(path):return u.load_asset(path)
    base.MAT_DIR=dest
    m=base._new_material('M_W06_'+name)
    e,op=base._expr,base._op
    link=u.MaterialEditingLibrary.connect_material_property
    prop=u.MaterialProperty
    mul,lerp=u.MaterialExpressionMultiply,u.MaterialExpressionLinearInterpolate
    uv=e(m,u.MaterialExpressionTextureCoordinate,-2010,50)
    def sample(y,k,tex):
        at=op(m,mul,-1760,y,uv,None,const_b=k)
        t=u.load_asset(ash+'T_W05_'+tex)
        s=e(m,u.MaterialExpressionTextureSample,-1530,y,texture=t,sampler_type=base._sampler(t))
        base._link(at,s,'UVs')
        return s
    def rgb(x,y,col):return e(m,u.MaterialExpressionConstant3Vector,x,y,constant=u.LinearColor(*col,1))
    main=sample(-90,.86,'Weathered' if timber else 'Scree')
    patina=sample(254,.217,'Scree')
    fine=sample(-379,3.126,'Scree')
    grain=op(m,lerp,-1260,-287,main,fine,None,const_alpha=.32)
    rg=e(m,u.MaterialExpressionComponentMask,-1020,-255,r=False,g=True,b=True,a=False)
    base._link(grain,rg,'')
    grad=op(m,u.MaterialExpressionSubtract,-814,-235,rg,None,const_b=.5)
    gradient=op(m,mul,-610,-236,grad,None,const_b=1.54 if timber else 1.94)
    xyz=op(m,u.MaterialExpressionAppendVector,-401,-237,gradient,e(m,u.MaterialExpressionConstant,-575,-87,r=1.))
    norm=e(m,u.MaterialExpressionNormalize,-184,-219)
    base._link(xyz,norm,'');assert link(norm,'',prop.MP_NORMAL)
    grain_r=e(m,u.MaterialExpressionComponentMask,-994,59,r=True,g=False,b=False,a=False)
    base._link(grain,grain_r,'')
    tone=op(m,lerp,-950,321,rgb(-1265,351,dark),rgb(-1265,558,light),(patina,'R'))
    value=op(m,lerp,-794,96,None,None,grain_r,const_a=.23,const_b=1.68)
    color=op(m,mul,-586,226,tone,value)
    paint=op(m,mul,-321,210,color,e(m,u.MaterialExpressionVertexColor,-559,467))
    assert link(paint,'',prop.MP_BASE_COLOR)
    assert link(op(m,lerp,-98,451,None,None,grain_r,const_a=rough-.21,const_b=min(1.,rough+.14)),'',prop.MP_ROUGHNESS)
    assert link(e(m,u.MaterialExpressionConstant,-94,672,r=metal),'',prop.MP_METALLIC)
    assert link(e(m,u.MaterialExpressionConstant,-92,784,r=.26),'',prop.MP_SPECULAR)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m
def init():
    for k,data in pigments.items():art.pal[k]=coat(k,*data)
    print('VIOLET_PIGMENTS',len(pigments))
if __name__=='__main__':init()
