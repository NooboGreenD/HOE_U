"""Roads, keeper's lodge, passenger crossing and tactile W05 surfaces."""
import sys,json,math,random
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_w05_yards import art,Mesh,merge,kit,centers,src,butt,roof
from build_w05_forest import Model,rgb,scaled,dest,eal,base,setprops
from math import cos,sin,pi
def textured(key,tint,wood):
    path=dest+'/M_W05_'+key
    if eal.does_asset_exist(path):return u.load_asset(path)
    name='T_W05_'+('Weathered' if wood else 'Scree')
    if not eal.does_asset_exist(dest+'/'+name):
        task=setprops(u.AssetImportTask(),filename=str(src/(name+'.tga')),destination_path=dest,automated=True,save=False)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        tex=u.load_asset(dest+'/'+name)
        setprops(tex,srgb=False,compression_settings=u.TextureCompressionSettings.TC_MASKS)
        assert eal.save_loaded_asset(tex,False)
    tex=u.load_asset(dest+'/'+name)
    base.MAT_DIR=dest
    m=base._new_material('M_W05_'+key)
    e,op=base._expr,base._op
    link=u.MaterialEditingLibrary.connect_material_property
    prop=u.MaterialProperty
    mul,plus,lerp=u.MaterialExpressionMultiply,u.MaterialExpressionAdd,u.MaterialExpressionLinearInterpolate
    uv=e(m,u.MaterialExpressionTextureCoordinate,-1720,31)
    samples=[]
    for i,sc in enumerate([.79,3.83]):
        x=op(m,mul,-1524,260*i,uv,None,const_b=sc)
        sample=e(m,u.MaterialExpressionTextureSample,-1300,260*i,texture=tex,sampler_type=base._sampler(tex))
        base._link(x,sample,'UVs')
        samples.append(sample)
    mix=op(m,lerp,-1002,110,*samples,None,const_alpha=.26)
    gb=e(m,u.MaterialExpressionComponentMask,-798,-70,r=False,g=True,b=True,a=False)
    base._link(mix,gb,'')
    shift=op(m,u.MaterialExpressionSubtract,-608,-70,gb,None,const_b=.5)
    normal=op(m,mul,-414,-70,shift,None,const_b=1.28 if wood else 1.65)
    vec=op(m,u.MaterialExpressionAppendVector,-184,-102,normal,e(m,u.MaterialExpressionConstant,-387,50,r=1.))
    norm=e(m,u.MaterialExpressionNormalize,51,-88)
    base._link(vec,norm,'')
    assert link(norm,'',prop.MP_NORMAL)
    red=e(m,u.MaterialExpressionComponentMask,-793,231,r=True,g=False,b=False,a=False)
    base._link(mix,red,'')
    factor=op(m,lerp,-561,233,None,None,red,const_a=.18,const_b=1.72)
    vc=e(m,u.MaterialExpressionVertexColor,-603,411)
    tone=op(m,mul,-376,340,vc,e(m,u.MaterialExpressionConstant3Vector,-615,521,constant=u.LinearColor(*tint,1)))
    final=op(m,mul,-108,256,tone,factor)
    assert link(final,'',prop.MP_BASE_COLOR)
    assert link(op(m,lerp,-139,529,None,None,red,const_a=.59,const_b=.97),'',prop.MP_ROUGHNESS)
    assert link(e(m,u.MaterialExpressionConstant,-100,715,r=.19),'',prop.MP_SPECULAR)
    u.MaterialEditingLibrary.recompile_material(m)
    assert eal.save_loaded_asset(m,False)
    return m
def paths(code,ways,material):
    m=Model(55131+ord(code[-1]))
    x,y=centers[code]
    for num,path in enumerate(ways):
        rows=path['rows']
        c={'mast':(139,112,81),'post':(123,97,65),'lane':(129,103,71)}[path['kind']]
        def local(p):return (p[0]-x,p[1]-y,p[2]+num*.057)
        # Shared vertex tones keep the rut continuous over changes of grade.
        shades=[]
        for i,row in enumerate(rows):
            col=[]
            for j,p in enumerate(row):
                lum=[.45,.63,.87,.96,1.18,1.06,1.17,.92,.79,.63,.48][j]
                if path['kind']=='mast' and j in (3,7):lum*=.67
                col.append(scaled(rgb(*c),lum*m.r.uniform(.77,1.16)*(.96+.085*sin(i*.27))))
            shades.append(col)
        for i in range(len(rows)-1):
            for j in range(len(rows[i])-1):
                ids=[(i,j),(i+1,j),(i+1,j+1),(i,j+1)]
                pts=[local(rows[r][s]) for r,s in ids]
                x0,y0,z0=pts[0]
                # Unreal winding is clockwise from the normal.
                if (pts[1][0]-x0)*(pts[2][1]-y0)-(pts[1][1]-y0)*(pts[2][0]-x0)>0:
                    ids.reverse()
                    pts.reverse()
                m.face(pts,(1,1,1),uv=[(a/259,b/259) for a,b,h in pts],normal=(0,0,1))
                m.parts[False][2][-4:]=[shades[r][s] for r,s in ids]
            for _ in range(m.r.randrange(1,6)):
                p=local(rows[i][m.r.choice((1,2,2,3,7,8,8,9))])
                a,b,h=p[0]+m.r.uniform(-11,11),p[1]+m.r.uniform(-11,11),p[2]-1
                rad=m.r.uniform(2,10)
                stone=rgb(*m.r.choice([(75,65,57),(126,114,106),(95,79,69)]))
                ring=[(a+rad*cos(t*pi/3),b+rad*.67*sin(t*pi/3),h-4) for t in range(6)]
                for k in range(6):m.face([ring[k-1],ring[k],(a,b,h+rad*.67)],scaled(stone,m.r.uniform(.71,1.25)),(a,b,h-6))
    m.publish(code+'_Footways',{False:material})
def beacon(m,x,y,h):
    art.post(m,x,y,h+283,h-79,13)
    for dz in [17,241]:
        m.tube('gold',(x,y,h+dz),(x,y,h+dz+11),18,18,8)
    art.lantern(m,x,y,h+283)
def crossing():
    m=Mesh(494)
    # Twin running surfaces on both tracks. Keep the 16 cm heads above the planks.
    edges=[760]
    for center in (1345,2545):
        for offset in (-204,-130,130,204):
            edges.extend((center+offset-18,center+offset+18))
    edges.append(3102)
    for a,b in zip(edges[::2],edges[1::2]):
        n=round((b-a)/28)
        w=(b-a)/n
        for j in range(n):
            x=a+(j+.5)*w
            h=14.2+m.rng.uniform(-.45,.6)
            m.box(m.rng.choice(['fir','oak','fir','fir']),(x,0,h-8.5),(w-1.6,302+m.rng.uniform(-7,8),17),m.rng.uniform(-.21,.21))
            for s in (-1,1):
                m.tube('iron',(x,131*s,h-.8),(x,131*s,h+.63),2,2,7)
    for x,s in [(760,-1),(3102,1)]:m.box('oak',(x+s*67,0,2),(135,295,12),0,-s*5.2)
    for x in (662,3194):
        for s in (-1,1):
            beacon(m,x,215*s,0)
            for i in range(2):
                xx=x+(1 if x>1000 else -1)*(68+i*65)
                art.post(m,xx,s*210,98,-42,10)
                m.tube('wood',(xx-64*(1 if x>1000 else -1),s*210,81),(xx,s*210,87),7,8,6)
            m.box('rust',(x,215*s,176),(20,35,32))
    return m
def marker(m,x,y,z,yaw):
    a=Mesh(78)
    beacon(a,0,0,z)
    a.box('fir',(0,0,z+208),(24,244,72))
    # Both faces point along local +Y. Mirroring the board must not reverse the arrow.
    for side in (-1,1):
        x=24*side
        a.box('paint',(16*side,0,z+208),(11,230,59))
        a.tube('cream',(x,-12,z+208),(x,93,z+208),5,5,8)
        for s in (-1,1):a.tube('gold',(x,95,z+208),(x,62,z+208+s*20),6,6,8)
        for i in range(14):
            a.tube('copper',(x,-97+5*i,z+214),(x,-92+5*i,z+214),5+10*sin(i*pi/14),5+10*sin((i+1)*pi/14),9)
        a.box('cream',(x,-62,z+193),(9,29,9))
        for y in (-105,105):a.tube('gold',(x,y,z+208),(x+side*4,y,z+208),3,3,7)
    merge(m,a,(x,y,0),yaw)
def verge(ways):
    m=Mesh(3107)
    rows=ways[1]['rows']
    for i in range(7,len(rows)-5,23):
        s=(i//23)%2
        a,b,h=rows[i][0 if s else -1]
        q=rows[i][5]
        beacon(m,a+.44*(a-q[0]),b+.44*(b-q[1]),h-3)
    for start,length,side in [(14,16,0),(41,13,-1),(79,21,0),(112,16,-1)]:
        prev=None
        for i in range(start,min(len(rows),start+length),3):
            p=rows[i][side]
            q=rows[i][5]
            a,b,h=p[0]*1.47-q[0]*.47,p[1]*1.47-q[1]*.47,p[2]
            art.post(m,a,b,h+m.rng.uniform(83,111),h-40,9)
            if prev:
                for dz in (38,78):m.tube('fir',(*prev[:2],prev[2]+dz),(a,b,h+dz),6,7,6)
            prev=(a,b,h)
    for path,i,j in [(ways[0],13,32),(ways[1],10,31),(ways[1],97,123)]:
        edge=path['rows'][i]
        p=edge[5]
        q=path['rows'][j][5]
        # Leave the walking surface clear, including the bend by the keeper.
        e=max((edge[0],edge[-1]),key=lambda v:v[1])
        a,b=p[0]+1.52*(e[0]-p[0]),p[1]+1.52*(e[1]-p[1])
        yaw=math.degrees(math.atan2(q[1]-b,q[0]-a))-90
        marker(m,a,b,e[2]-4,yaw)
    return m

def lodge():
    m=Mesh(1321)
    roof0=Mesh(1315)
    roof(roof0,1600,1200,346,600,55)
    merge(m,roof0,(0,0,0),90)
    for x in (-415,-92,256,598):
        for y in (-806,806):
            m.box('oak',(x,y,180),(19,19,364))
    # Watchman's porch and three shallow treads on the slope, towards the branch path.
    for j in range(10):m.box('fir',(798,-801+j*44,18),(218,42.4,15))
    for j in range(3):m.box('oak',(924+38*j,-600,-1-j*20),(39,416,24))
    for y in (-802,-402):
        art.post(m,876,y,337,-142,12)
        m.tube('oak',(876,y,224),(712,y,337),10,10,7)
        m.tube('oak',(891,y,102),(995,y,34),7,8,7)
    for j in range(15):m.box('fir',(742,-865+j*38,371),(393,36,13),0,-17)
    m.box('copper',(927,-600,320),(13,576,16))
    for y in (-832,-368):art.lantern(m,897,y,217)
    # Steam gauge and wall-mounted collector. Narrow vein filament inside a copper regulator.
    for y in (283,461):
        m.tube('copper',(674,y,21),(674,y,518),11,11,12)
        for z in range(65,506,75):m.tube('iron',(674,y,z),(674,y,z+12),15,15,12)
        m.tube('copper',(674,y,515),(367,y,515),10,10,8)
    m.tube('iron',(687,369,75),(687,369,264),61,61,24)
    for z in (80,104,197,245):m.tube('gold',(687,369,z),(687,369,z+11),68,68,22)
    for y in (345,369,393):m.tube('vein',(748,y,126),(748,y,183),2.6,2.6,8)
    m.tube('copper',(726,369,291),(757,369,291),45,44,22)
    m.tube('cream',(756,369,291),(760,369,291),37,37,22)
    m.tube('iron',(762,369,291),(762,390,309),3,2,6)
    art.timber(m,6,926,-2,5,4,753)
    for i in range(3):butt(m,760+i*6,578+i*84,-32,37)
    return m
def main():
    materials={'Road':((1.,1.,1.),False),'Oak':((.114,.061,.031),True),'Fir':((.195,.122,.069),True),
               'Tar':((.068,.046,.032),True),'Silverwood':((.143,.127,.1),True),'Granite':((.145,.128,.116),False),
               'Lime':((.368,.31,.215),False),'Bark':((.093,.049,.026),True)}
    library={k:textured(k,*v) for k,v in materials.items()}
    art.pal.update(fir=library['Fir'],oak=library['Oak'],wood=library['Bark'],grey=library['Silverwood'],dark=library['Tar'])
    data=json.loads((src/'travel.json').read_text())
    for code,ways in data['routes'].items():paths(code,ways,library['Road'])
    for k,f in [('FootCrossing',crossing),('Waymarks',lambda:verge(data['routes']['BP'])),('KeeperTrim',lodge)]:
        if not eal.does_asset_exist(dest+'/SM_W05_'+k):art.publish(k,f())
    print('W05_TRAVEL_BUILT')
if __name__=='__main__':main()
