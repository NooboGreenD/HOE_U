"""Refresh the editor preview, verify the relief, then run one isolated departure test."""
import sys,json,importlib
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,current,dirty,actors,read,commit,out
from sculpt_w05_basin import install
import fit_et20,check_et20,test_et20
for module in (fit_et20,check_et20,test_et20):
    importlib.reload(module)
def check_relief():
    new=u.load_asset(out+'BM_W05Summits')
    old=u.load_asset(out+'BM_W05Drainage')
    graph=u.load_asset(out+'PCG_West_W05Summits')
    assert new and old and graph
    nodes=graph.get_editor_property('nodes')
    assert len(nodes)==105
    labels={'Trees','Trunks','MidForest','FarForest','Edge','Undergrowth','Grass'}
    for node in nodes:
        key=str(node.get_editor_property('node_title'))
        if key in labels:
            assert node.get_settings().get_editor_property('map')==new
            labels.remove(key)
    assert not labels,labels
    rows=[[x,y,z,old.get_ground_z(x,y),new.get_ground_z(x,y)] for x,y,z in read(src/'summits.json')]
    (src/'summitcheck.json').write_text(json.dumps(rows,indent=2))
    changes=[a-b for x,y,z,b,a in rows]
    print('W05_HEIGHT_CHECK',len(rows),sum(d>1 for d in changes),max(changes),min(a-z for x,y,z,b,a in rows))
    assert min(a-z for x,y,z,b,a in rows)>-.5 and max(changes)>100
    v=current({'Nature_West'})['Nature_West']
    runtime=v.get_editor_property('pcg_component')
    if runtime.get_graph()!=graph:
        assert runtime.get_graph().get_name()=='PCG_West_W05Drainage',runtime.get_graph()
        before=dirty()
        assert v.get_package().get_path_name() not in before
        v.modify()
        runtime.modify()
        runtime.set_graph(graph)
        commit([v],before)
    assert runtime.get_graph()==graph
    print('W05_PCG_ACTIVE',runtime.get_graph().get_name())
def work():
    selected=actors.get_selected_level_actors()
    if selected and all(a.get_actor_label()=='W05_Ridges' or 'PCG' in a.get_class().get_name() for a in selected):
        actors.set_selected_level_actors([])
    fit_et20.run(True)
    yield
    check_relief()
    for _ in range(25):yield
    test_et20.run()
    u.et20_test=test_et20.Test()
if __name__=='__main__':install(work)
