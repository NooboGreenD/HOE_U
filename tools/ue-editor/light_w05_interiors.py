"""Small movable lights at decorated desks. Make the caretaker's stairs and the waiting area solid."""
from pathlib import Path
import math,sys,json,importlib
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,actors,read,dirty,commit,current,out,spawn,tag
import test_w05_interiors as interaction
def layout():
    rows={}
    solid={'W05_KeeperTrim'}
    for n,(cls,p,yaw,tags,mesh) in read(src/'life.json').items():
        if not n.endswith('_Props'):continue
        if mesh=='Waiting':solid.add(n)
        if mesh=='Hearth' and not n.endswith('W05_Keeper_Props'):continue
        a=math.radians(yaw)
        coords={'Hearth':[(831,813,119,24,396,False)],
                'Clerk':[(2468,741,119,14,310,True)],
                'Waiting':[(476,503,123,24,406,False)],
                'Bar':[(2007,405,149,18,355,True),(1927,279,205,41,474,False),(1109,442,119,18,371,False),(984,1217,119,20,387,False)]}
        for j,(x,y,z,lum,r,blue) in enumerate(coords[mesh]):
            loc=[p[0]+x*math.cos(a)-y*math.sin(a),p[1]+x*math.sin(a)+y*math.cos(a),p[2]+z]
            rows[n[:-5]+'Lamp'+str(j)]=[loc,lum,r,blue]
    rows['W05_KeeperDoorLight']=[[9190,-3290,328],26,605,False]
    return rows,solid
def apply():
    before=dirty()
    selection=actors.get_selected_level_actors()
    rows,solid=layout()
    cur=current(set(rows)|solid|set(read(src/'travel_applied.json')['assets'])|set(read(src/'towns.json')))
    updates=[]
    for n in solid:
        a=cur[n]
        assert a.actor_has_tag(tag)
        c=a.static_mesh_component
        if str(c.get_collision_profile_name())=='NoCollision':
            a.modify()
            c.modify()
            c.set_collision_profile_name('BlockAll')
            updates.append(a)
    for n,(p,lum,r,blue) in rows.items():
        if n in cur:
            assert cur[n].actor_has_tag(tag)
            continue
        a=spawn(u.PointLight,n,p,0,True,['W05_Practical'])
        c=a.point_light_component
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_intensity_units(u.LightUnits.CANDELAS)
        c.set_intensity(lum)
        c.set_light_color(u.LinearColor(*((.19,.86,.75) if blue else (1,.54,.231)),1))
        c.set_attenuation_radius(r)
        c.set_cast_shadows(False)
        c.set_editor_property('max_draw_distance',4200)
        c.set_editor_property('max_distance_fade_range',840)
        updates.append(a)
    commit(updates,before)
    actors.set_selected_level_actors(selection)
    (src/'lights.json').write_text(json.dumps(dict(rows=rows,solid=sorted(solid)),indent=2))
    print('W05_LAMPS',len(rows),len(solid),list(dirty()-before)[:5])
    importlib.reload(interaction)
    interaction.check()
if __name__=='__main__':apply()
