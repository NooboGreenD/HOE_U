"""Only W06 station yard, with gameplay seats tied to the six sheltered benches."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from place_w06_pass import *
from test_et20 import Test,ws
def view():
    ws.set_level_viewport_camera_info(u.Vector(-511400,943170,3210),u.Rotator(pitch=-29,yaw=-50))
def floor_z(x,y):
    h=load('../WestSurface/platform_heights')['Station_harbour']['heights']
    i,j=(x+11500)/250,(y+9500)/250
    a,b=int(i),int(j)
    def line(k):return h[k*47+b]*(1-j+b)+h[k*47+b+1]*(j-b)
    return line(a)*(1-i+a)+line(a+1)*(i-a)-3
names=['W06_DepotSeat%d'%i for i in range(6)]
bench=u.load_class(None,'/Script/HOE.HoeBench')
class Seats(Test):
    def restore(self):
        super().restore();view()
    def tick(self,dt):
        if self.status=='exit':
            if not editor.is_in_play_in_editor():self.restore()
            return
        try:
            assert time.monotonic()-self.began<145
            w=ws.get_game_world()
            if not w:return
            self.frame+=1
            if self.frame<24:return
            chairs=[a for a in u.GameplayStatics.get_all_actors_of_class(w,bench)if a.actor_has_tag('W06_DepotSeat')]
            assert len(chairs)==6,len(chairs)
            hero=u.GameplayStatics.get_player_pawn(w,0)
            parent=hero.get_attach_parent_actor()
            if parent and parent.get_name().startswith('HoeSickbed_')and parent.can_interact(hero):parent.interact(hero)
            assert not hero.get_attach_parent_actor()
            start=hero.get_actor_transform()
            count=0
            try:
                for a in chairs:
                    for side in (-62,0,62):
                        t=a.get_actor_transform()
                        p=t.transform_location(u.Vector(111,side,96))
                        hero.set_actor_location(p,False,True)
                        assert a.can_interact(hero)
                        a.interact(hero)
                        assert hero.get_attach_parent_actor()==a
                        a.interact(hero)
                        assert not hero.get_attach_parent_actor()
                        count+=1
                print('VIOLET_SEATS_TESTED',count)
            finally:
                parent=hero.get_attach_parent_actor()
                if parent in chairs:parent.interact(hero)
                if not hero.get_attach_parent_actor():hero.set_actor_transform(start,False,True)
        except Exception:u.log_error(traceback.format_exc())
        self.status='exit';editor.editor_request_end_play()
def apply():
    before=dirty();sel=actors.get_selected_level_actors()
    records=load('depot')
    cur=current({hub}|set(records)|set(names))
    station=cur[hub]
    assert math.dist(pos(station),plan['station'])<1
    try:
        yield from apply_meshes(cur,before,records,'depot')
        changed=[]
        for i,k in enumerate(names):
            x=-40+i*476;y=-4700
            p=xyz(station.get_actor_transform().transform_location(u.Vector(x,y,floor_z(x,y))))
            if k not in cur:
                a=spawn(bench,k,p,station.get_actor_rotation().yaw+90)
                a.set_editor_property('tags',[tag,'W06','W06_DepotSeat'])
                changed.append(a)
            else:assert math.dist(pos(cur[k]),p)<1
        commit(changed,before)
    finally:actors.set_selected_level_actors(sel)
    print('VIOLET_DEPOT_DONE',len(changed),list(dirty()-before))
    view()
    for _ in range(15):yield
    if not editor.is_in_play_in_editor() and not dirty():u.depot_seating=Seats()
if __name__=='__main__':install(apply)
