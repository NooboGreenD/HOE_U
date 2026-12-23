"""Refresh only the non-playing, editor-only display. Reuse its external packages."""
import sys,json
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
from place_w05_travel import src,read,dirty,commit,actors
from place_w05_detail import save
from et20_roles import roles
s=src.parent/'ET40'
path='/Game/HOE/Art/ET20/SM_ET20_'
def run(full):
    preview=[a for a in actors.get_all_level_actors() if a.actor_has_tag('ET20_Preview')]
    assert len(preview) in (148,149,150)
    cur={int(a.get_actor_label().split('_')[2]):a for a in preview}
    before=dirty()
    targets={0:'Arc_HL01_Hull',1:'DriveDisplay'}
    if full:
        targets.update({3*i-1:'Arc_'+role+'_Hull' for i,role in enumerate(['Tender']+roles,1)})
        targets.update({3:'TenderInspect'})
        targets.update({4+i*3:'FlexDisplay' for i in range(19)})
        targets.update({6+i*3:'CoachInspect' for i in range(18)})
    meshes={i:u.load_asset(path+p) for i,p in targets.items()}
    assert all(meshes.values())
    changes=[]
    rows=read(s/'preview.json')
    for i,mesh in meshes.items():
        a=cur[i]
        assert a.get_editor_property('is_editor_only_actor')
        c=a.static_mesh_component
        rows[i][0]=mesh.get_name()
        if c.static_mesh==mesh:continue
        assert a.get_package().get_path_name() not in before
        a.modify()
        c.modify()
        if targets[i]=='FlexDisplay' and c.static_mesh.get_name()=='SM_ET20_Gangway':
            rows[i][3]=a.get_actor_scale3d().x/8.
            a.set_actor_scale3d(u.Vector(rows[i][3],1,1))
        c.set_static_mesh(mesh)
        c.set_collision_profile_name('NoCollision')
        a.set_actor_label('ET20_Preview_%03d_%s'%(i,targets[i]))
        changes.append(a)
    commit(changes,before)
    (s/'preview.json').write_text(json.dumps(rows))
    folders=[p for p in list(save.get_dirty_map_packages())+list(save.get_dirty_content_packages()) if p.get_path_name() in ('/Game/__ExternalObjects__/HOE/Maps/Province_West/3/MG/A5UF6ED87W3ICE2ZJWP8YL','/Game/__ExternalObjects__/HOE/Maps/Province_West/C/80/MSP4TQ3CJO9VXY1OJELNYQ')]
    if folders:assert save.save_packages(folders,False)
    print('ET20_FITTED',len(changes),'folders',len(folders),'dirty',list(dirty())[:6])
if __name__=='__main__':run((s/'districts.json').exists() and (s/'grilles.json').exists())
