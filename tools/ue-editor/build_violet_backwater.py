"""Only the W06 riverbank graph uses this copy. Keep the existing point sources."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from violet_sites import dest
from build_west_banks import mesh_entry,setprops,eal
import unreal as u
ash='/Game/HOE/World/West/Ashwood/'
def build():
    path=dest+'/PCG_W06_Backwater'
    if eal.does_asset_exist(path):return
    g=eal.duplicate_asset('/Game/HOE/World/West/Watershed/PCG_W06_Riverbanks',path)
    assert g
    changed=[]
    for n in g.get_editor_property('nodes'):
        b=n.get_settings()
        if not isinstance(b,u.PCGStaticMeshSpawnerSettings):continue
        k=str(n.get_editor_property('node_title')).split(' -')[0]
        species={'Grove':[('West_Range_Oak_A',3),('West_Range_Oak_B',4),('West_Range_Oak_C',3)],
                 'Reeds':[('W05_Cattails',8),('W05_Sedge',2)],'Rushes':[('W05_Sedge',6),('W05_Wildflower',1)],
                 'Shrubs':[('W05_Heather',6),('W05_Sapling',3),('W05_Sedge',2)]}[k]
        end={'Grove':1850,'Reeds':423,'Rushes':237,'Shrubs':481}[k]
        setprops(b.get_editor_property('mesh_selector_parameters'),mesh_entries=[mesh_entry(ash+'SM_'+id,w,end,k=='Grove')for id,w in species])
        changed.append(k)
    assert len(changed)==4
    g.force_notification_for_editor();assert eal.save_loaded_asset(g,False)
    print('VIOLET_BACKWATER',changed)
if __name__=='__main__':build()
