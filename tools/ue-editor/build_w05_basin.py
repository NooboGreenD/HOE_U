"""Cook only new W05 surfaces and its revised PCG riverbank asset."""
import json,sys
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import build_west_watershed as ws
import build_west_banks as banks
from build_w05_floor import dest,src,models,prefix,mesh_entry,setprops,eal
data=json.loads((src/'basin.json').read_text())
ws.dest=dest
banks.dest=dest
m=u.load_asset(dest+'/M_W05_River')
assert m
for row in data['rows']:
    if eal.does_asset_exist(dest+'/SM_'+row['name']):continue
    ws.bake(row,m)
banks.graph('W05_Flood',data['plants'])
g=u.load_asset(dest+'/PCG_W05_Flood_Riverbanks')
for n in g.get_editor_property('nodes'):
    b=n.get_settings()
    if not isinstance(b,u.PCGStaticMeshSpawnerSettings):continue
    label=str(n.get_editor_property('node_title')).split(' -')[0]
    end=dict(Grove=2150,Reeds=614,Rushes=381,Shrubs=620)[label]
    entries=[mesh_entry(prefix+m,w,end,label=='Grove') for m,w in models(label)]
    setprops(b.get_editor_property('mesh_selector_parameters'),mesh_entries=entries)
    setprops(b,seed=78659+end)
g.force_notification_for_editor()
assert eal.save_loaded_asset(g,False)
print('W05_BASIN_READY',len(data['rows']))
