"""Weathered granite fan courses and warm running-bond street stone in W06."""
from pathlib import Path
import sys,unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import dress_borpassazh_level as base
base.MAT_DIR='/Game/HOE/World/West/Violet'
pattern="""
float2 q = P.xy + float2(496877,-995104);
float2 w = float2(dot(q,float2(.9701,.2425)),dot(q,float2(-.2425,.9701)));
float2 uv = w / float2(SIZEX,SIZEY);
float grain = Noise.r;
uv += .019*(Noise.rg-.5)+.028*float2(sin(w.y*.009),sin(w.x*.006));
float row = floor(uv.y);
uv.x = uv.x * (1.+.13*sin(row*19.117)) + .5*row + .064*sin(row*3.1);
float2 cell = floor(uv);
float2 b = frac(uv)-.5;
float hash=frac(52.982*frac(dot(cell,float2(.06711056,.00583715))));
float2 rim=(.5-abs(b))*float2(SIZEX,SIZEY);
float d=min(min(rim.x,rim.y),.72*(rim.x+rim.y)-.94)+.56*(grain-.55);
float fade=1.-smoothstep(.26,1.3,max(fwidth(w.x),fwidth(w.y))/SIZEY);
float joint=smoothstep(.35,1.62,d);
float2 bevel=normalize(sign(b)*saturate((2.9-rim)/2.3)+float2(.0001,.0001));
float2 n=bevel*(1.-smoothstep(.85,2.7,d))*.32*joint;
"""
def make(name,size,colour):
    if u.EditorAssetLibrary.does_asset_exist(base.MAT_DIR+'/'+name):return
    m=base._new_material(name)
    e=base._expr
    wp=e(m,u.MaterialExpressionWorldPosition,-1550,-270)
    uv=e(m,u.MaterialExpressionComponentMask,-1350,80,r=True,g=True,b=False,a=False)
    base._link(wp,uv,'')
    tex=u.load_asset('/Game/HOE/World/West/Ashwood/T_W05_Scree')
    def layer(y,scale):
        xy=base._op(m,u.MaterialExpressionMultiply,-1130,y,uv,None,const_b=1/scale)
        t=e(m,u.MaterialExpressionTextureSample,-926,y,texture=tex,sampler_type=base._sampler(tex))
        base._link(xy,t,'UVs')
        return t
    noise=layer(0,193.)
    wash=layer(322,1831.)
    def expr(y,tail,prop):
        node=e(m,u.MaterialExpressionCustom,-535,y,code=pattern.replace('SIZEX',str(size[0])).replace('SIZEY',str(size[1]))+tail,
               output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,description='Masonry')
        pins=[]
        for key in ['P','Noise','Weather']:
            p=u.CustomInput();p.set_editor_property('input_name',key);pins.append(p)
        node.set_editor_property('inputs',pins)
        for src,key in zip([wp,noise,wash],['P','Noise','Weather']):base._link(src,node,key)
        assert u.MaterialEditingLibrary.connect_material_property(node,'',prop)
    expr(-165,'float3 c=float3'+str(colour)+''';
      float3 face=c*(.74+.45*hash)*(.76+.53*grain)*(.85+.4*Weather.g);
      return lerp(c*(.76+.32*Weather.g),lerp(c*.31,face,joint),fade);''',u.MaterialProperty.MP_BASE_COLOR)
    expr(186,'return normalize(float3((n+(Noise.gb-.5)*.084)*fade,1.));',u.MaterialProperty.MP_NORMAL)
    assert u.MaterialEditingLibrary.connect_material_property(e(m,u.MaterialExpressionConstant,-233,570,r=.79),'',u.MaterialProperty.MP_ROUGHNESS)
    u.MaterialEditingLibrary.recompile_material(m)
    assert u.EditorAssetLibrary.save_loaded_asset(m,False)
if __name__=='__main__':
    make('M_W06_CourtSetts',(43.,29.),(.129,.123,.114))
    make('M_W06_CarriageStone',(77.,47.),(.215,.181,.143))
    print('W06_SETTS_READY')
