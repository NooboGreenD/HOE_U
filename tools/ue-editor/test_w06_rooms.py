"""Only run on Province_West. PIE uses disposable profile snapshots."""
from pathlib import Path
import sys,time,importlib,traceback
sys.path.insert(0,str(Path(__file__).parent))
from place_w06_basin import *
class Voyage(Trial):
    def tick(self,dt):
        if self.status=='exit':return super().tick(dt)
        try:
            assert time.monotonic()-self.began<360
            w=test_et20.ws.get_game_world()
            if not w:return
            self.frame+=1
            if self.frame<25:return
            a,=u.GameplayStatics.get_all_actors_of_class(w,u.HoeHarbour)
            result=a.call_method('TestWestPassage')
            print('ROOM_VOYAGE',result)
            assert result==8402,result
        except Exception:u.log_error(traceback.format_exc())
        self.status='exit';editor.editor_request_end_play()
def run(mode):
    if mode.startswith('road'):
        import w06_clear_roads
        yield from importlib.reload(w06_clear_roads).run(mode)
    elif mode.startswith('skiff'):
        import skiff_trial
        yield from importlib.reload(skiff_trial).run(mode)
    elif mode.startswith('ocean'):
        import ocean_pass
        yield from importlib.reload(ocean_pass).run(mode)
    elif mode.startswith('salt'):
        import w06_salt
        yield from importlib.reload(w06_salt).work(mode)
    elif mode.startswith('town'):
        import w06_oldtown
        yield from importlib.reload(w06_oldtown).run(mode)
    elif mode.startswith('furn'):
        import w06_furniture
        yield from importlib.reload(w06_furniture).run(mode)
    elif mode in ('voyage','test'):
        assert not dirty()
        t=Voyage() if mode=='voyage' else Access()
        while not t.done:yield
    else:
        import build_w06_rooms
        yield from importlib.reload(build_w06_rooms).stage(mode)
    print('ROOM_DONE',mode,dirty())

class Access(Trial):
    def tick(self,dt):
        if self.status=='exit':return super().tick(dt)
        try:
            w=test_et20.ws.get_game_world()
            if not w:return
            self.frame+=1
            if self.frame<25:return
            from build_w06_rooms import buildings
            import json
            rows=buildings()
            cur={a.get_actor_label():a for a in u.GameplayStatics.get_all_actors_of_class(w,u.StaticMeshActor) if a.get_actor_label()in rows}
            hero=u.GameplayStatics.get_player_character(w,0)
            r,h=hero.get_component_by_class(u.CapsuleComponent).get_scaled_capsule_size()
            args=[u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[hero],u.DrawDebugTrace.NONE,False]
            fail=[];steps=0;flights=0
            for k,(_,name,width,d,n,rise)in rows.items():
                a=cur[k]
                assert a.static_mesh_component.static_mesh.get_name()=='SM_W06_'+name
                tr=a.get_actor_transform()
                def point(p):return tr.transform_location(u.Vector(*p))
                def check(label,p,q,foot=False):
                    hit=u.SystemLibrary.line_trace_single(w,point(p),point(q),*args) if foot else u.SystemLibrary.capsule_trace_single(w,point(p),point(q),r,h,*args)
                    if isinstance(hit,tuple):hit=hit[1]
                    obj=next((x for x in hit.to_tuple() if isinstance(x,u.PrimitiveComponent)),None) if hit else None
                    if (obj is None or obj.get_owner()!=a) if foot else obj is not None:
                        fail.append((k,j,label,obj.get_owner().get_actor_label() if obj else None))
                x=122-width
                for j in range(n):
                    z=rise*j+h+34
                    if not j:check('door',(0,d+70,z),(0,270,z))
                    if j:
                        check('rear',(x,-270,z),(0,-270,z))
                        check('hall',(0,-270,z),(0,270,z))
                    if j==1 and name in ('LivedHouse0','LivedHouse3','LivedHouse5'):
                        check('balcony',(0,270,z+4),(0,d+82,z+4))
                    if j==n-1:continue
                    flights+=1
                    check('front',(0,270,z),(x,270,z))
                    check('start',(x,270,z),(x,209,z))
                    check('rise',(x,209,z),(x,-209,z+rise))
                    check('end',(x,-209,z+rise),(x,-270,z+rise))
                    for i in range(19):
                        y=198-i*22;v=j*rise+(i+1)*rise/19
                        check('foot'+str(i),(x,y,v+26),(x,y,v-10),True)
                        steps+=1
            (src/'room_audit.json').write_text(json.dumps([len(rows),flights,steps,r,h,fail]))
            print('ROOM_ACCESS',len(rows),flights,steps,r,h,len(fail),fail[:4])
        except Exception:u.log_error(traceback.format_exc())
        self.status='exit';editor.editor_request_end_play()





