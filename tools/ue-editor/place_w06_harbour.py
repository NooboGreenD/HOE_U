"""Launch with -ExecCmds=py ... on Province_West. Apply only new W06 objects."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).parent))
from place_violet_detail import *
def work():
    for _ in range(35):yield
    until=time.monotonic()+210
    while not (src/'harbourlife.json').is_file():
        assert time.monotonic()<until,'Harbour assets not available'
        yield
    before=dirty();sel=actors.get_selected_level_actors()
    def load(f):return read(src/(f+'.json'))
    records=load('harbourlife')
    if 'W06_BasinMaster' in current({'W06_BasinMaster'}):
        records={k:v for k,v in records.items() if not k.startswith('W06_Coaster')}
    key='W06_PCG_StationHeather'
    town={k for k in load('actors') if k.startswith('L1_')}
    station={k for k in load('rail_before_pass') if k.startswith('H3_')}
    cur=current({key,'Station_harbour','RailNetwork_West','H3_VokzalHarbour_01'}|set(records)|town|station)
    from place_et20 import equal,data
    from math import dist
    live=list(data(cur['RailNetwork_West'].get_editor_property('lines')))
    from place_et20 import distance,xyz
    dock=xyz(cur['Station_harbour'].get_actor_transform().transform_location(u.Vector(-2000,1185,0)))
    assert equal(live,load('verified_wide')) or equal(live,load('west20_pass'))
    print('VIOLET_CURRENT_TRACK',distance(dock,live[13]),distance(dock,live[14]))
    assert (cur['H3_VokzalHarbour_01'].get_actor_location()-u.Vector(*records['W06_Portico'][1])).length()<1
    assert all(k.startswith('W06_')for k in records)
    print('VIOLET_PORT_START',len(records),len(before))
    try:
        yield from apply_meshes(cur,before,records,'harbourlife')
        yield from banks(cur,before,key,'stationbeds','PCG_W06_StationBeds',2,'heather_saved')
    finally:actors.set_selected_level_actors(sel)
    print('VIOLET_PORT_COMPLETE',len(records),list(dirty()-before))
    ed=u.get_editor_subsystem(u.UnrealEditorSubsystem)
    if not dirty() and not editor.is_in_play_in_editor():
        from finish_w06_pass import Validate
        class Check(Validate):
            done=False
            def restore(self):
                super().restore()
                self.done=True
        audit=Check()
        while not audit.done:yield
        print('VIOLET_REBUILT_TEST',len(getattr(audit,'result',[])))
    for name,p,r in [('terminus',[-511400,943170,3210],[-29,-50]),('arcades',[-487900,969800,-2610],[-10,-102]),('wharf',[-497000,984300,-2960],[-9,-114])]:
        ed.set_level_viewport_camera_info(u.Vector(*p),u.Rotator(pitch=r[0],yaw=r[1]))
        start=time.monotonic()
        while time.monotonic()-start<5:yield
        u.SystemLibrary.execute_console_command(world,'HighResShot 1 filename='+str(src/(name+'_live.png')).replace(chr(92),'/'))
        start=time.monotonic()
        while time.monotonic()-start<3:yield
    print('VIOLET_PORT_VIEWS')
if __name__=='__main__':install(work)
