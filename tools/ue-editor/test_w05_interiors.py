"""Call native gameplay functions on temporary editor-world stand-ins. Never consume a saved item."""
import sys,json,math
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,actors,read,dirty,current
def check():
    saved=dirty()
    selection=actors.get_selected_level_actors()
    life=read(src/'life.json')
    real=current(set(life))
    tra=[]
    def spawn(cls,p,yaw,tags=()):
        a=actors.spawn_actor_from_class(cls,u.Vector(*p),u.Rotator(yaw=yaw),transient=True)
        assert a
        tra.append(a)
        if tags:a.set_editor_property('tags',list(tags))
        return a
    try:
        pawn=spawn(u.HoeCharacter,[600,5000,35000],0)
        inventory=pawn.get_component_by_class(u.HoeInventoryComponent)
        assert inventory
        for n in ('BP_VokzalHome_01_Seat2','BP_Tavern_01_Seat0','BP_Tavern_01_Salvage'):
            key='W05_Life_'+n
            cls,p,yaw,tags,_=life[key]
            x,y,z=p
            a=spawn(getattr(u,cls),p,yaw,tags)
            pawn.set_actor_location(u.Vector(600,5000,35000),False,True)
            assert not a.can_interact(pawn)
            t=math.radians(yaw)
            for dx,dy in [(-104,0),(-94,56),(-101,-51),(88,0),(0,-102),(0,106)]:
                q=[x+dx*math.cos(t)-dy*math.sin(t),y+dx*math.sin(t)+dy*math.cos(t),z+(19 if cls=='HoeResourceNode' else 96)]
                pawn.set_actor_location(u.Vector(*q),False,True)
                if real[key].can_interact(pawn) and a.can_interact(pawn):break
            print('W05_CHECK',key,a.get_actor_location(),real[key].get_actor_location(),pawn.get_actor_location(),a.can_interact(pawn),real[key].can_interact(pawn),pawn.get_attach_parent_actor())
            if not (a.can_interact(pawn) and real[key].can_interact(pawn)):
                for angle in range(0,360,45):
                    target=real[key].get_actor_location()
                    aim=target+u.Vector(0,0,98 if cls=='HoeBench' else 12)
                    eye=target+u.Vector(97*math.cos(math.radians(angle)),97*math.sin(math.radians(angle)),146 if cls=='HoeBench' else 69)
                    hit=u.SystemLibrary.line_trace_single(pawn,eye,aim,u.TraceTypeQuery.TRACE_TYPE_QUERY1,True,[a,real[key]],u.DrawDebugTrace.NONE,False)
                    h=hit.to_tuple() if hit else []
                    print('W05_HIT',angle,[(obj.get_actor_label() if isinstance(obj,u.Actor) else obj.get_name()) for obj in h if isinstance(obj,(u.Actor,u.PrimitiveComponent))],h[:4])
                raise AssertionError('No accessible point for '+key)
            if cls=='HoeBench':
                a.interact(pawn)
                assert pawn.get_attach_parent_actor()==a
                a.interact(pawn)
                assert not pawn.get_attach_parent_actor()
                print('W05_SEAT_OK',n)
            else:
                start=inventory.count_of('BrassScrap')
                a.interact(pawn)
                assert inventory.count_of('BrassScrap')==start+1
                print('W05_SCRAP_OK',n)
    finally:
        for a in reversed(tra):
            if u.SystemLibrary.is_valid(a):actors.destroy_actor(a)
        actors.set_selected_level_actors(selection)
        print('W05_TEST_CLEAN',list(dirty()-saved)[:4])
if __name__=='__main__':check()
