"""Architectural blockouts for Valt and Oko. Dimensions are in centimetres."""
import math
import sys
from pathlib import Path
import unreal as u

sys.path.insert(0, str(Path(__file__).parent))
import dress_borpassazh_level as base

DEST = '/Game/HOE/World/East/Landmarks'
if not u.EditorAssetLibrary.does_directory_exist(DEST):
    u.EditorAssetLibrary.make_directory(DEST)
materials = {
    'pale': 'Environment/West/Materials/MI_West_Lime',
    'stone': 'Environment/West/Materials/MI_West_WetStone',
    'roof': 'Kit/Materials/MI_Kit_BrassPatina',
    'gold': 'Environment/Ashwood/Materials/MI_Dress_WornBrass',
    'window': 'Kit/Materials/MI_Kit_BlackMetal',
    'copper': 'Kit/Materials/MI_Kit_Copper',
    'timber': 'Environment/West/Materials/MI_West_GreyWood',
    'warm': 'Environment/Ashwood/Materials/MI_Dress_WarmGlow',
    'slate': 'Environment/Ashwood/Materials/MI_Dress_Fieldstone',
}
mats = {k:u.load_asset('/Game/HOE/Art/'+path) for k,path in materials.items()}
assert all(mats.values())


def publish(name, model):
    path = DEST+'/'+name
    dyn, slots = base.to_dynamic(model)
    if not u.EditorAssetLibrary.does_asset_exist(path):
        c = u.GeometryScriptCreateNewStaticMeshAssetOptions()
        c.enable_recompute_normals = False
        u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dyn,path,c)
    asset = u.load_asset(path)
    opt = u.GeometryScriptCopyMeshToAssetOptions()
    opt.replace_materials = True
    opt.new_materials = [mats[k] for k in slots]
    opt.new_material_slot_names = slots
    opt.enable_recompute_normals = False
    opt.emit_transaction = False
    u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(dyn,asset,opt,u.GeometryScriptMeshWriteLOD())
    asset.get_editor_property('body_setup').set_editor_property(
        'collision_trace_flag',u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    assert u.EditorAssetLibrary.save_loaded_asset(asset,False)
    print('EAST_LANDMARK',name,dyn.get_triangle_count())


def polar(a,r):
    return r*math.cos(a),r*math.sin(a)


def spire(m,x,y,h,r,roof='gold',detail=False):
    for mat,lo,hi,r0,r1 in [
        ('slate',-120,.09*h,1.3,1.19),('pale',.09*h,.51*h,1,.96),
        ('gold',.5*h,.524*h,1.13,1.13),('window',.524*h,.635*h,.86,.86),
        ('pale',.635*h,.66*h,1,1.12),(roof,.66*h,.69*h,1.31,.84),
        (roof,.69*h,.94*h,.84,.05),('gold',.94*h,h,.09,.02)]:
        m.tube(mat,(x,y,lo),(x,y,hi),r*r0,r*r1,12)
    for k in range(8):
        a = k*math.pi/4
        dx,dy = polar(a,r*.93)
        m.tube('pale',(x+dx,y+dy,h*.515),(x+dx,y+dy,h*.64),.106*r,.095*r,6)
        if detail:
            dx,dy=polar(a,.986*r)
            m.box('window',(x+dx,y+dy,.333*h),(.085*r,.23*r,.214*h),k*45)
            dx,dy=polar(a+.39,1.01*r)
            m.tube('pale',(x+dx,y+dy,0),(x+dx,y+dy,h*.46),.16*r,.075*r,6)


def hall(m,x,y,w,d,h,yaw,stone,roof,detail=False):
    m.box(stone,(x,y,h/2-60),(w,d,h+120),yaw)
    for sign in (-1,1):
        a=math.radians(yaw)
        dx,dy=polar(a,sign*w/4)
        m.box(roof,(x+dx,y+dy,h+.126*w),(.60*w,d+75,65),yaw,-sign*27)
        if detail:
            for j in range(5):
                off=(j-2)*d*.175
                xx,yy=x+dx*2-off*math.sin(a),y+dy*2+off*math.cos(a)
                m.box('window',(xx,yy,.6*h),(21,d*.095,h*.48),yaw)
                m.box('gold',(xx,yy,.6*h),(25,d*.012,h*.49),yaw)


def chapel():
    m=base.Mesh(606)
    for i in range(6):
        m.tube('slate' if not i else 'pale',(0,0,-300 if not i else i*14),(0,0,i*14+14),
               2520-i*65,2520-i*65,24)
    hall(m,-400,0,1580,2900,1350,90,'pale','gold',True)
    hall(m,-400,0,1400,2450,1170,0,'pale','roof',True)
    spire(m,-380,0,6750,567,'gold',True)
    for sign in [-1,1]:
        spire(m,1050,sign*655,3640,244,'roof',True)
        spire(m,-1580,sign*605,2850,210,'gold')
        hall(m,-900,sign*3700,1020,4990,730,90,'pale','roof',True)
        hall(m,-4100,sign*1850,1210,2670,800,0,'pale','gold',True)
        for k in range(10):
            x=-3900+k*945
            y=sign*4860
            m.tube('slate',(x,y,-100),(x,y,120),77,63)
            m.tube('pale',(x,y,120),(x,y,650),42,39)
            m.tube('gold',(x,y,650),(x,y,807),60,9)
        for k in range(6):
            x=2320+k*750
            m.box('pale',(x,sign*777,100),(95,95,390))
            m.box('gold',(x,sign*777,310),(120,120,40))
    m.box('window',(1065,0,509),(40,547,860))
    m.box('gold',(1110,0,991),(193,750,95))
    m.box('stone',(4300,0,-42),(4280,1280,108))
    return m


def city():
    m=base.Mesh(1010)
    # Three lines of 40 m walls with open gates and projecting bastions.
    for ring,radius in enumerate([89300,65500,39300]):
        for n in range(96):
            a=math.tau*n/96
            if n%12 in (0,11):
                continue
            b=a+math.tau/96
            r0=radius+(3050 if n%6==0 else 0)
            r1=radius+(3050 if (n+1)%6==0 else 0)
            x,y=polar(a,r0)
            xx,yy=polar(b,r1)
            ln=math.hypot(xx-x,yy-y)
            yaw=math.degrees(math.atan2(yy-y,xx-x))
            m.box('slate',((x+xx)/2,(y+yy)/2,1880),(ln+280,1260,4240),yaw)
            m.box('pale',((x+xx)/2,(y+yy)/2,3910),(ln+260,1420,210),yaw)
            for i in range(6):
                f=(i+.5)/6
                m.box('stone',(x+f*(xx-x),y+f*(yy-y),4170),(ln/12,1150,335),yaw)
            if n%6==0 or n%12 in (1,10):
                for mat,lo,hi,ra,rb in [('stone',-180,4450,2140,1830),('pale',4450,4790,2150,2150),('roof',4790,6980,2260,47)]:
                    m.tube(mat,(x,y,lo),(x,y,hi),ra,rb,10)
        for j in range(8):
            a=math.tau*j/8
            x,y=polar(a,radius-90)
            span=2*radius*math.sin(math.pi/48)
            m.box('stone',(x,y,3650),(1960,span+310,1760),45*j)
            m.box('gold',(x,y,4590),(2050,span+370,185),45*j)
            for sign in (-1,1):
                dx,dy=polar(a+sign*math.pi/2,span*.48)
                m.tube('slate',(x+dx,y+dy,-150),(x+dx,y+dy,5300),1600,1250,8)
                m.tube('copper',(x+dx,y+dy,5300),(x+dx,y+dy,7500),1500,110,8)
    for r,num in [(18200,32),(27100,48),(32900,56),(47100,80),(54700,88),(60300,96),(72000,112),(77700,120),(83300,128)]:
        for i in range(num):
            a=math.tau*(i+.5)/num
            if abs(math.sin(a*4))*r<8500 or m.rng.random()<.14:
                continue
            x,y=polar(a,r+m.rng.uniform(-460,460))
            hall(m,x,y,2300,m.rng.uniform(2000,3100),m.rng.uniform(1050,2820),
                 math.degrees(a),m.rng.choice(['pale','slate','timber']),m.rng.choice(['roof','copper','stone']))
    for k in range(8):
        a=math.tau*k/8
        x,y=polar(a+.19,28900 if k%2 else 55200)
        spire(m,x,y,7750,990,'roof')
        x,y=polar(a,9600)
        spire(m,x,y,9600+1500*(k%2),1340,'gold',True)
    m.tube('pale',(0,0,-150),(0,0,3370),8500,7400,24)
    m.tube('gold',(0,0,3370),(0,0,4700),7750,4120,24)
    spire(m,0,0,15000,3190,'gold',True)
    return m


if __name__ == '__main__':
    publish('SM_Oko_Chapel',chapel())
    publish('SM_Valt_Rings',city())

