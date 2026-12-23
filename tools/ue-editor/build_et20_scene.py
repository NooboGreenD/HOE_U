"""Static editor display parts, western viaduct bays and Ashwood waterline PCG."""
import sys,json
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from build_et20 import art,Mesh,publish,gear,merge,eal,s
from build_w05_courts import point_layers

def viaduct():
    m=Mesh(2401)
    for side in (-1,1):
        for y in [480*side,720*side]:
            m.box('iron',(0,y,-123),(1210,24,176))
            for z in [-38,-209]:
                m.box('Steel',(0,y,z),(1210,58,14))
            for x in range(-540,550,180):
                m.box('iron',(x,y,-122),(12,53,168))
                for z in (-68,-178):
                    m.tube('copper',(x,y-32,z),(x,y+32,z),7,7,8)
        m.box('wood',(0,side*842,-51),(1210,138,20))
        for x in (-300,300):
            m.tube('iron',(0,side*700,-516),(x*2,side*700,-209),24,24,8)
    for x in (-480,-240,0,240,480):
        m.box('iron',(x,0,-94),(27,1790,84))
    for k in range(4):
        z=-234-640*k
        a=740+k*68
        m.box('stone' if k==3 else 'iron',(0,0,z),(131,2*a+172,60))
        for d in (-1,1):
            for y in (a,402):
                p=(0,d*y,z)
                q=(0,d*(y+68 if y==a else y),z-640)
                m.tube('iron',p,q,46,54,10)
                m.tube('copper',p,(0,p[1],z-57),58,58,10)
                if k==3:m.box('stone',q,(228,225,314))
            m.tube('iron',(35,d*402,z), (35,d*(a+68),z-640),19,19,7)
            m.tube('iron',(-35,d*a,z),(-35,d*402,z-640),19,19,7)
            m.tube('iron',(40*d,d*396,z),(40*d,-d*396,z-640),21,21,7)
    return m

def main():
    art.pal.update(coal=art.pal['obsidian'],Steel=u.load_asset('/Game/HOE/Art/Environment/Ashwood/Materials/MI_Dress_RailSteel'),BlackMetal=art.pal['iron'],Brass=art.pal['gold'])
    art.pal.update({k:u.load_asset(art.dest+'/M_W05_'+v) for k,v in dict(wood='Bark',grey='Silverwood',dark='Tar').items()})
    assert all(art.pal.values())
    m=Mesh(656)
    for i in range(-5,6):merge(m,gear('Gauge'),(i*120,0,0))
    publish('RailPreview',m)
    for name,xs,z in [('Bogie',(-1922,-1678,1678,1922),112),('Tender',(-1312,-1068,1678,1922),112),('Engine',(-1980,-1620,1620,1980),170)]:
        m=Mesh(675)
        for x in xs:merge(m,gear('Driver' if name=='Engine' else 'Axle'),(x,0,z))
        if name=='Engine':
            for x in (-429,429):
                merge(m,gear('Fly'),(x,-346,384))
                m.tube('gold',(x+132,-287,384),(x+511,-287,355),12,12,12)
        publish(name+'Preview',m)
    publish('Viaduct',viaduct(),True)
    if not eal.does_asset_exist(art.dest+'/SM_W05_DriftLog'):
        m=Mesh(302)
        m.tube('wood',(-151,6,19),(4,-4,16),21,16,10,'cut')
        m.tube('grey',(1,-4,16),(143,5,11),16,9,10,'cut')
        for a,b,r in [((-124,4,19),(-168,49,38),9),((-112,4,16),(-165,-21,23),7),((0,-2,16),(51,-38,55),6),((33,-25,40),(62,-61,44),3),((94,1,14),(143,38,28),5),((132,4,12),(166,-4,9),4)]:
            m.tube('wood',a,b,r,r*.44,7,'cut')
        art.publish('DriftLog',m)
    spec={'Slipstone':(.57,1.76,45,.88,188,[('Pebbles',5),('Gravel',2)]),
          'AlderEdge':(.56,1.53,79,.78,596,[('Pinelet',4),('Sapling',8),('Pine',1)]),
          'SeedBed':(.52,1.23,144,.89,240,[('Bilberry',4),('Briar',3),('Heather',2)]),
          'ReedTongue':(.67,1.38,91,.94,252,[('Sedge',4),('Cattails',5)]),
          'Deadfall':(.5,1.4,65,.81,341,[('DriftLog',1)]),
          'TracksideVerge':(.36,.79,110,.86,191,[('Sedge',7),('Heather',2),('Wildflower',1),('Pebbles',2)])}
    point_layers('PCG_W05_Waterline',spec,'bank20.json','.bank')
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level('/Game/HOE/Maps/Province_West')
    bays={}
    for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
        label=a.get_actor_label()
        if 'unnel' in label or 'restle' in label or 'Viaduct' in label:
            p=a.get_actor_location()
            c=getattr(a,'static_mesh_component',None)
            bays[label]=[[p.x,p.y,p.z],a.get_actor_rotation().yaw,c.static_mesh.get_name() if c and c.static_mesh else '']
    (s/'bays.json').write_text(json.dumps(bays))
    print('ET20_BAYS',len(bays))
if __name__=='__main__':main()
