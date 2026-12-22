"""Regional PCG and the W05 shallow-water material. No shared material changes."""
import sys,json,struct
from pathlib import Path
from math import sin,cos,pi
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_w05_forest import Model,rgb,scaled,dest,src,eal,material,base,add,diff,setprops
from build_west_banks import mesh_entry
prefix=dest+'/SM_W05_'
def grass(kind):
    m=Model(3437+kind)
    r=m.r
    leaf=rgb(*[(123,107,48),(144,107,49),(78,98,45),(102,111,52),(96,106,66)][kind])
    count=[54,38,33,38,23][kind]
    for i in range(count):
        a=i*2.39
        f=(i/count)**.68
        radius=[89,71,41,20,43][kind]*f
        x,y=radius*cos(a),radius*sin(a)
        h=r.uniform(.67,1.31)*(1-.36*f)*[58,155,96,44,119][kind]
        l=r.uniform(.41,1.32)*[5,3.8,14,9,16][kind]
        lean=r.uniform(.21,.78)
        p0=(x,y,-11)
        p1=(x+h*cos(a)*lean*.32,y+h*sin(a)*lean*.32,h*.67)
        tip=(x+h*cos(a)*lean,y+h*sin(a)*lean,h)
        d=(-l*sin(a),l*cos(a),0)
        c=scaled(leaf,r.uniform(.62,1.34))
        for sign in (-1,1):
            inner=(x+sign*90*cos(a),y+sign*90*sin(a),-10)
            m.face([diff(p0,d),add(p0,d),add(p1,d),diff(p1,d)],scaled(c,.62),inner,normal=(0,0,1))
            m.face([diff(p1,d),add(p1,d),tip],c,inner,normal=(0,0,1))
        if kind==1 and i%6==0:
            end=(x+6*cos(a),y+6*sin(a),h*1.35)
            m.pole(p0,end,1.7,1.1,rgb(144,100,41),3)
            m.pole(end,add(end,(3*cos(a),3*sin(a),27)),3.7,2.1,rgb(93,56,33),5)
        if kind in (2,4) and i%4==0:
            m.pole(p0,tip,1.9,1.1,rgb(86,68,31),4)
            for j in range(4):
                t=a+j*1.571
                m.face([tip,add(tip,(7*cos(t),7*sin(t),6)),add(tip,(-7*sin(t),7*cos(t),6))],
                      rgb(214,154,83) if kind==2 else rgb(188,126,133),normal=(0,0,1))
    return m

def shingle(k):
    m=Model(509+k)
    r=m.r
    for i in range(8):
        x,y=(0,0) if not i else (r.uniform(-118,118),r.uniform(-89,89))
        size=(r.uniform(59,100) if not i else r.uniform(8,38))*(1 if not k else .71)
        c=scaled(rgb(109,93,78) if k else rgb(86,85,80),r.uniform(.59,1.33))
        ring=[]
        for j in range(6):
            a=pi*j/3
            ring.append((x+size*cos(a)*r.uniform(.82,1.15),y+size*sin(a)*.67,r.uniform(-.11,.14)*size))
        for j in range(6):
            m.face([ring[j-1],ring[j],(x+size*.1,y,size*.48)],scaled(c,r.uniform(.74,1.25)),(x,y,0))
            m.face([ring[j],ring[j-1],(x,y,-100)],scaled(c,.58),(x,y,-8))
    return m

def flow(world=False):
    name='M_W05_Basin' if world else 'M_W05_River'
    if eal.does_asset_exist(dest+'/'+name):return
    base.MAT_DIR=dest
    path=dest+'/T_W05_Current'
    if not eal.does_asset_exist(path):
        task=setprops(u.AssetImportTask(),filename=str(src/'T_W05_Current.tga'),destination_path=dest,automated=True,replace_existing=False,save=False)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex=u.load_asset(path)
    if not world:
        setprops(tex,srgb=False,compression_settings=u.TextureCompressionSettings.TC_MASKS)
        assert eal.save_loaded_asset(tex,False)
    m=base._new_material(name)
    e,op=base._expr,base._op
    link=u.MaterialEditingLibrary.connect_material_property
    prop=u.MaterialProperty
    mul,plus,lerp=u.MaterialExpressionMultiply,u.MaterialExpressionAdd,u.MaterialExpressionLinearInterpolate
    if world:
        # A continuous basis across forks, lakes and junctions with coincident flow knots.
        xy=e(m,u.MaterialExpressionComponentMask,-2150,70,r=True,g=True,b=False,a=False)
        base._link(e(m,u.MaterialExpressionWorldPosition,-2400,70),xy,'')
        uv=op(m,mul,-1910,75,xy,None,const_b=.00067)
        m.set_editor_property('tangent_space_normal',False)
    else:uv=e(m,u.MaterialExpressionTextureCoordinate,-1810,100)
    samples=[]
    for i,(scale,speed) in enumerate([(1.28,.018),(3.25,.041)]):
        y=i*311
        xy=op(m,mul,-1600,y,uv,None,const_b=scale)
        pan=e(m,u.MaterialExpressionPanner,-1410,y,speed_x=([.017,-.022][i] if world else .00083*(i-.5)),speed_y=speed)
        base._link(xy,pan,'Coordinate')
        node=e(m,u.MaterialExpressionTextureSample,-1210,y,texture=tex,sampler_type=base._sampler(tex))
        base._link(pan,node,'UVs')
        samples.append(node)
    blend=op(m,lerp,-937,115,*samples,None,const_alpha=.39)
    rg=e(m,u.MaterialExpressionComponentMask,-743,21,r=True,g=True,b=False,a=False)
    base._link(blend,rg,'')
    shift=op(m,u.MaterialExpressionSubtract,-540,-128,rg,None,const_b=.5)
    normal=op(m,mul,-320,-120,shift,None,const_b=.83 if world else 1.28)
    vec=op(m,u.MaterialExpressionAppendVector,-129,-130,normal,e(m,u.MaterialExpressionConstant,-318,-29,r=1.))
    norm=e(m,u.MaterialExpressionNormalize,70,-120)
    base._link(vec,norm,'')
    assert link(norm,'',prop.MP_NORMAL)
    vc=e(m,u.MaterialExpressionVertexColor,-810,510)
    color=e(m,u.MaterialExpressionConstant3Vector,-800,611,constant=u.LinearColor(.68,.79,.69,1))
    tint=op(m,mul,-620,495,vc,color)
    wave=op(m,lerp,-825,304,(samples[0],'B'),(samples[1],'B'),None,const_alpha=.38)
    high=e(m,u.MaterialExpressionPower,-601,333,const_exponent=3.45)
    base._link(wave,high,'Base')
    factor=op(m,lerp,-379,410,None,None,wave,const_a=.62,const_b=1.26)
    shade=op(m,mul,-151,410,factor,tint)
    glints=op(m,mul,-334,218,high,None,const_b=.079 if world else .15)
    final=op(m,plus,26,336,shade,glints)
    assert link(final,'',prop.MP_BASE_COLOR)
    assert link(e(m,u.MaterialExpressionConstant,-81,656,r=.22),'',prop.MP_ROUGHNESS)
    assert link(e(m,u.MaterialExpressionConstant,-81,726,r=.57),'',prop.MP_SPECULAR)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    print('W05_FLOW_CREATED')

def models(name):
    return {'Grove':[('Rust',4),('Bronze',2),('Pine',3),('Honey',2)],
            'Reeds':[('Cattails',4),('Sedge',1)],'Rushes':[('Sedge',5),('Wildflower',2)],
            'Shrubs':[('Heather',5),('Sapling',1)],'Shingle':[('Gravel',2),('Pebbles',3)],
            'Pioneer':[('Sapling',4),('Bronze',2),('Pine',5),('Rust',2)],
            'Garden':[('Greens',1)],'Hazel':[('Heather',4),('Wildflower',3)],
            'Moss':[('Sedge',7),('Wildflower',2)]}[name]

def revised(code):
    path='/Game/HOE/World/West/Watershed/PCG_'+code+'_Riverbanks'
    out=dest+'/PCG_'+code+'_Riverbanks'
    g=u.load_asset(out) if eal.does_asset_exist(out) else eal.duplicate_asset(path,out)
    assert g and g.get_path_name().startswith(dest+'/')
    for n in g.get_editor_property('nodes'):
        b=n.get_settings()
        if not isinstance(b,u.PCGStaticMeshSpawnerSettings):continue
        name=str(n.get_editor_property('node_title')).split(' -')[0]
        end=dict(Grove=2150,Reeds=614,Rushes=381,Shrubs=620)[name]
        entries=[mesh_entry(prefix+m,w,end,name=='Grove') for m,w in models(name)]
        setprops(b.get_editor_property('mesh_selector_parameters'),mesh_entries=entries)
        setprops(b,seed=78659+end)
    g.force_notification_for_editor()
    assert eal.save_loaded_asset(g,False)
    print('W05_MARGIN_READY',code)

def floor():
    name='PCG_W05_Clearings'
    if eal.does_asset_exist(dest+'/'+name):return
    g=u.AssetToolsHelpers.get_asset_tools().create_asset(name,dest,u.PCGGraph,u.PCGGraphFactory())
    assert g
    manifest=json.loads((src/'floor.json').read_text())
    for i,(label,r) in enumerate(manifest.items()):
        sink,end,lo,hi,ratio={'Garden':(2,197,.83,1.28,.90),'Pioneer':(17,1170,.58,1.22,.81),
            'Shingle':(5,673,.5,1.42,.94),'Hazel':(10,334,.68,1.74,.81),'Moss':(5,268,.76,1.71,.89)}[label]
        samples=[]
        for j,(x,y,z) in enumerate(struct.iter_unpack('<fff',(src/(label+'.pcg')).read_bytes())):
            p=u.PCGPoint()
            p.transform=u.Transform(u.Vector(x,y,z-sink))
            p.density=1.
            p.seed=7141+13*i+j*15401
            samples.append(p)
        assert len(samples)==r['count']
        points,c=g.add_node_of_type(u.PCGCreatePointsSettings)
        setprops(c,coordinate_space=u.PCGCoordinateSpace.WORLD,cull_points_outside_volume=False,points_to_create=samples)
        select,q=g.add_node_of_type(u.PCGSelectPointsSettings)
        setprops(q,ratio=ratio,seed=8113+i)
        vary,v=g.add_node_of_type(u.PCGTransformPointsSettings)
        setprops(v,rotation_min=u.Rotator(yaw=-179.9),rotation_max=u.Rotator(yaw=179.9),
            scale_min=u.Vector(lo,lo,lo),scale_max=u.Vector(hi,hi,hi),uniform_scale=True,seed=5138+i)
        spawn,b=g.add_node_of_type(u.PCGStaticMeshSpawnerSettings)
        b.set_mesh_selector_type(u.PCGMeshSelectorWeighted)
        entries=[mesh_entry(prefix+m,w,end,label=='Pioneer') for m,w in models(label)]
        setprops(b.get_editor_property('mesh_selector_parameters'),mesh_entries=entries)
        setprops(b,seed=13491+i)
        seq=[points,select,vary,spawn]
        for j,n in enumerate(seq):
            n.set_node_position(171+370*j,i*251)
            setprops(n,node_title=label+[' - Position',' - Density',' - Scale',' - Species'][j])
            if j:assert g.add_edge(seq[j-1],'Out',n,'In')
    g.force_notification_for_editor()
    assert eal.save_loaded_asset(g,False)
    print('W05_CLEARINGS_READY',len(g.get_editor_property('nodes')))
if __name__=='__main__':
    materials={False:material(False)}
    for k,n in enumerate(('Sedge','Cattails','Wildflower','Greens','Heather')):grass(k).publish(n,materials)
    for k,n in enumerate(('Gravel','Pebbles')):shingle(k).publish(n,materials)
    for code in ('W05','W05_Sites'):revised(code)
    floor()
    flow()
