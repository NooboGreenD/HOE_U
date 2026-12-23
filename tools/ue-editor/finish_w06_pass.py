from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from place_w06_pass import *
from test_west_motion import loops,fields,test_et20
class Validate(test_et20.Test):
    def tick(self,dt):
        if self.status=='exit':
            if not editor.is_in_play_in_editor():self.restore()
            return
        try:
            assert time.monotonic()-self.began<360
            w=test_et20.ws.get_game_world()
            if not w:return
            self.frame+=1
            if self.frame<12:return
            if self.status=='start':
                self.train=u.GameplayStatics.get_all_actors_of_class(w,u.load_class(None,'/Script/HOE.HoeTrainSegment'))[0]
                self.paths=[p for p in loops(load('west20_pass')) if 14 in p]
                assert self.paths
                self.result=[]
                self.status='audit'
            if self.paths:
                path=self.paths.pop()
                record=list(self.train.audit_western_loop(path)) if hasattr(self.train,'audit_western_loop') else list(self.train.call_method('AuditWesternLoop',(path,)))
                assert len(record)==len(fields)
                summary=dict(zip(fields,record),lines=path)
                self.result.append(summary)
                (src/'pass_audit.json').write_text(json.dumps(self.result,indent=2))
                print('VIOLET_RUN',path,summary['samples'],summary['suspect_frames'],summary['component_failures'])
                return
            print('VIOLET_VERIFIED',len(self.result),sum(r['samples']for r in self.result),sum(r['suspect_frames']+r['component_failures']for r in self.result))
        except Exception:u.log_error(traceback.format_exc())
        self.status='exit'
        editor.editor_request_end_play()
def finish():
    before=dirty();sel=actors.get_selected_level_actors()
    names={'W06_CrownCrags','W06_PCG_Cliffs'}|set(extras)|stops|{net}
    cur=current(names)
    try:
        pending=[]
        for i,v in enumerate([295,205,118,118]):
            a=cur['W06_SeekersLight%d'%i]
            c=a.get_component_by_class(u.PointLightComponent)
            assert a.actor_has_tag(tag)
            a.modify();c.modify();c.set_intensity(float(v));pending.append(a)
        a=cur['W06_CrownCrags'];c=a.static_mesh_component
        r=load('spurs')[0];m=u.load_asset(dest+'/SM_'+r['name'])
        assert m and a.actor_has_tag(tag) and math.dist(pos(a),r['center'])<1
        a.modify();c.modify();c.set_static_mesh(m);pending.append(a)
        commit(pending,before)
        print('VIOLET_SPURS',len(pending))
        yield from banks(cur,before,'W06_PCG_Cliffs','foothill','PCG_W06_Cliffs',2,'cliffs_saved')
        assert equal(list(data(cur[net].get_editor_property('lines'))),load('west20_pass'))
        for k in ('H3_LampPost','H3_Stall','H3_NetRack'):
            for c in cur[k].get_components_by_class(u.InstancedStaticMeshComponent):
                pts=[xyz(c.get_instance_transform(j,True).translation) for j in range(c.get_instance_count())]
                if pts:print('VIOLET_STATION_PROP',k,len(pts),max(math.dist(p,plan['station'])for p in pts))
    finally:actors.set_selected_level_actors(sel)
    print('VIOLET_PASS_FINAL',list(dirty()-before))
    for _ in range(12):yield
    if not editor.is_in_play_in_editor() and not dirty():u.pass_test=Validate()
if __name__=='__main__':install(finish)
