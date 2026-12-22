"""Furnish W05 in authored plan coordinates. Do not modify the building shells."""
import sys,json,math
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import towns,keeper,spawn,current,commit,tag,actors,dirty,src,out
layouts={'Tavern':(3200,2400,-90,'Bar'),'VokzalHome':(3600,1000,90,'Waiting'),
         'VokzalNorthEast':(2400,1000,90,'Waiting'),'Warehouse':(3200,1600,-90,'Clerk'),'Izba':(1600,1200,90,'Hearth')}
def manifest():
    homes={k:towns[k] for k in towns if k+'_In' in towns and k.split('_')[1] in layouts}
    homes['W05_Keeper']=dict(xyz=keeper,yaw=-90)
    result={}
    for name,row in sorted(homes.items()):
        role='Izba' if name=='W05_Keeper' else name.split('_')[1]
        w,h,turn,decor=layouts[role]
        angle=row['yaw']+turn
        a=math.radians(angle)
        def add(key,x,y,z,yaw,cls,tags=(),mesh=None):
            X,Y,Z=row['xyz']
            x-=w/2
            y-=h/2
            point=[X+x*math.cos(a)-y*math.sin(a),Y+x*math.sin(a)+y*math.cos(a),Z+36+z]
            result['W05_Life_'+name+'_'+key]=[cls,point,angle+yaw,list(tags),mesh]
        def chair(k,x,y,yaw,extra=()):
            add('Seat'+str(k),x,y,0,yaw,'HoeBench',['RoomSeat',*extra])
        def marker(n,x,y,yaw):
            add(n,x,y,0,yaw,'TargetPoint',['HOE_FutureNPC',n])
        def scrap(x,y,z):
            add('Salvage',x,y,z+.35,17,'HoeResourceNode',['LooseBrass'],'Fitting')
        add('Props',0,0,0,0,'StaticMeshActor',(),decor)
        if role=='Tavern':
            marker('Barkeep',2140,330,180)
            chair(0,1052,366,90,['TableSeat'])
            chair(1,927,1293,-90,['TableSeat'])
            t=.5-math.pi/2
            chair(2,1392+80*math.cos(t),2167+80*math.sin(t),math.degrees(t)+180,['TableSeat','SingleChair'])
            scrap(1454,520,80)
        elif role.startswith('Vokzal'):
            chair(0,107,955.5,-90)
            chair(1,1287 if role=='VokzalHome' else 1087,44.5,90)
            chair(2,430,413,90,['TableSeat','SingleChair'])
            scrap(390,476,80)
        elif role=='Warehouse':
            marker('Storekeeper',2507,664,90)
        else:
            marker('MastKeeper' if name=='W05_Keeper' else 'Resident',646,500,-51)
            chair(0,1447,1155.5,-90)
            if name in ('W05_Keeper','S2_Izba_01','S5_Izba_02'):scrap(1215,401,80)
    return result
def main():
    before=dirty()
    sel=actors.get_selected_level_actors()
    plan=manifest()
    cur=current(set(plan)|set(towns)|{'W05_Keeper','W05_Keeper_In'})
    meshes={m:u.load_asset(out+'SM_W05_'+m) for _,_,_,_,m in plan.values() if m}
    assert all(meshes.values())
    created=[]
    for n,(cls,p,yaw,tags,mesh) in plan.items():
        a=cur.get(n)
        if a:
            assert a.actor_has_tag(tag) and a.get_class().get_name()==cls
            continue
        a=spawn(getattr(u,cls),n,p,yaw,True,tags)
        if mesh:
            c=a.get_component_by_class(u.StaticMeshComponent)
            c.set_static_mesh(meshes[mesh])
            c.set_relative_scale3d(u.Vector(1,1,1))
            c.set_collision_profile_name('NoCollision')
            c.set_editor_property('ld_max_draw_distance',6400)
        q=a.get_actor_location()
        assert math.dist([q.x,q.y,q.z],p)<.1,n
        created.append(a)
        cur[n]=a
    commit(created,before)
    actors.set_selected_level_actors(sel)
    (src/'life.json').write_text(json.dumps(plan,indent=2))
    print('W05_LIFE_SAVED',len(plan),len(created),list(dirty()-before)[:5])
if __name__=='__main__':main()
