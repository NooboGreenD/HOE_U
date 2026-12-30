"""Cook single-draw world-space precipitation and spores, plus transient wet ground."""
from w06_fen import *
from w06_downs import expr, setprops
import dress_borpassazh_level as base, build_w05_forest as core

E=base._expr
P=u.MaterialProperty
T=u.CustomMaterialOutputType
def scalar(m,key,v,y):
    return E(m,u.MaterialExpressionScalarParameter,-1240,y,parameter_name=key,default_value=v)
def material(key):
    old=base.MAT_DIR
    try:
        base.MAT_DIR=dest+'/Air'
        return base._new_material('M_W06_'+key)
    finally:base.MAT_DIR=old
def finish(m,pins):
    for node,key in pins:
        assert u.MaterialEditingLibrary.connect_material_property(node,'',key)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)

def dust(rain):
    key='RainVeil' if rain else 'SporeCloud'
    m=material(key)
    setprops(m,blend_mode=u.BlendMode.BLEND_TRANSLUCENT,shading_model=u.MaterialShadingModel.MSM_UNLIT,two_sided=True)
    seed=E(m,u.MaterialExpressionVertexColor,-1430,-50)
    uv=E(m,u.MaterialExpressionTextureCoordinate,-1360,515)
    time=E(m,u.MaterialExpressionTime,-1360,-332)
    strength=scalar(m,'Amount',.6,811)
    site=E(m,u.MaterialExpressionWorldPosition,-1430,236)
    eye=E(m,u.MaterialExpressionCameraPositionWS,-1450,409)
    # Anchor vertices within 100 cm of the same 200 cm grid point. A full
    # period of 32 m lets the camera cross cell boundaries without popping.
    move="""
    float3 cell=round(Site.xyz/200.)*200.;
    float3 key=frac(sin(float3(dot(Salt.rgb,float3(23.,17.,7.)),dot(Salt.rgb,float3(13.,47.,3.)),dot(Salt.rgb,float3(5.,11.,31.))))*527.4);
    float3 drift=key*3200.;
    """+("""
    drift+=float3(235.,-105.,-2320.)*fmod(Age,640.);
    """ if rain else """
    drift+=float3(45.,15.,12.)*fmod(Age,3200.);
    drift+=float3(63.*sin(Age*.84+Salt.g*25.),52.*cos(Age*.63+Salt.r*25.),35.*sin(Age*1.12+Salt.b*22.));
    """)+"""
    return drift-3200.*floor((cell-Eye.xyz+drift+1600.)/3200.);
    """
    bend=expr(m,move,T.CMOT_FLOAT3,'World lattice with soft wrapping',-566,-372,Site=site,Eye=eye,Age=time,Salt=seed)
    alpha="""
    float d=distance(Site.xyz,Eye.xyz);
    float2 q=UV*2.-1.;
    float edge=1.-smoothstep(.0,1.,dot(q,q));
    float range=smoothstep(70.,240.,d)*(1.-smoothstep(1020.,1520.,d));
    """+("""
    float2 streak=q*float2(1.46,2.13);
    float drop=1.-smoothstep(0.,1.,dot(streak,streak));
    return drop*range*smoothstep(165.,515.,d)*Amount*.31;
    """ if rain else """
    float blink=.82+.18*sin(Age*1.72+Salt.r*43.);
    return range*edge*blink*.84*smoothstep(Salt.b-.08,Salt.b+.04,Amount)*saturate(Amount*7.);
    """)
    op=expr(m,alpha,T.CMOT_FLOAT1,'Range and density',-514,251,Site=site,Eye=eye,Age=time,UV=uv,Salt=seed,Amount=strength)
    hue=expr(m,'return lerp(float3(.29,.335,.37),float3(.71,.75,.81),Salt.g);' if rain else 'return lerp(float3(.84,.59,.22),float3(1.7,1.58,.85),Salt.g);',T.CMOT_FLOAT3,'Scattering',-511,-98,Salt=seed)
    finish(m,[(op,P.MP_OPACITY),(hue,P.MP_EMISSIVE_COLOR),(bend,P.MP_WORLD_POSITION_OFFSET)])
    cloud=core.Model(195+int(rain));r=cloud.r
    for _ in range(2280 if rain else 1180):
        x,y,z=[r.randint(-7,7)*200 for _ in range(3)]
        tint=tuple(r.uniform(.002,.99)for _ in range(3))
        w=r.uniform(.44,1.12)if rain else r.uniform(.65,2.1)
        h=r.uniform(17,44)if rain else w
        a=r.uniform(0,pi)
        for ang in [a,a+pi/2]:
            cloud.face([(x+i*w*cos(ang)-(.101*j*h if rain else 0),y+i*w*sin(ang)+(.045*j*h if rain else 0),z+j*h)
                        for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]],tint,uv=[(0,0),(1,0),(1,1),(0,1)])
    old=core.dest
    try:
        core.dest=dest+'/Air'
        cloud.publish(key,{False:m},'SM_W06_')
    finally:core.dest=old

def cook():
    if not eal.does_directory_exist(dest+'/Air'):eal.make_directory(dest+'/Air')
    for rain in [False,True]:
        dust(rain)
        print('WEIR_DUST',rain)
        yield
    wet()
    yield
def wet():
    m=material('RainSoil')
    setprops(m,blend_mode=u.BlendMode.BLEND_TRANSLUCENT,material_domain=u.MaterialDomain.MD_DEFERRED_DECAL)
    p=E(m,u.MaterialExpressionWorldPosition,-1430,-260)
    eye=E(m,u.MaterialExpressionCameraPositionWS,-1230,-580)
    amount=scalar(m,'Amount',.8,290)
    ground=scalar(m,'GroundZ',0.,509)
    t=u.load_asset('/Game/HOE/World/West/Ashwood/T_W05_Scree')
    grit=E(m,u.MaterialExpressionTextureObject,-997,-329,texture=t,sampler_type=base._sampler(t))
    basin=expr(m,"""
    float flat=abs(normalize(cross(ddx(Site.xyz),ddy(Site.xyz))).z);
    float soil=Texture2DSample(Grit,GritSampler,Site.xy*.00033).r;
    float grit=Texture2DSample(Grit,GritSampler,Site.xy*.0029).g;
    float depth=.51+.19*sin(Site.x*.011+soil*7.)+.18*sin(Site.y*.018+soil*4.)+.12*grit;
    return smoothstep(.994,.9998,flat)*smoothstep(1.38,1.52,depth+Amount*.83);
    """,T.CMOT_FLOAT1,'Shallow pools on near-horizontal ground',-673,-57,Site=p,Grit=grit,Amount=amount)
    op=expr(m,"""
    float up=abs(normalize(cross(ddx(Site.xyz),ddy(Site.xyz))).z);
    float mask=smoothstep(.70,.96,up)*(1.-smoothstep(1900.,3410.,distance(Site.xy,Eye.xy)));
    return mask*(1.-smoothstep(95.,360.,abs(Site.z-Level)))*Amount*(.37+.51*Pool);
    """,T.CMOT_FLOAT1,'Absorption and drying',-356,215,Site=p,Level=ground,Amount=amount,Pool=basin,Eye=eye)
    tint=expr(m,'return lerp(float3(.036,.024,.016),float3(.054,.066,.073),Pool);',T.CMOT_FLOAT3,'Peat to reflecting water',-311,-174,Pool=basin)
    gloss=expr(m,'return lerp(.22,.038,Pool);',T.CMOT_FLOAT1,'Water film',-309,-42,Pool=basin)
    finish(m,[(op,P.MP_OPACITY),(tint,P.MP_BASE_COLOR),(gloss,P.MP_ROUGHNESS)])
    print('WEIR_RAIN_SOIL',m.get_path_name())

