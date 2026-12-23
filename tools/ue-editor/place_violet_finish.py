"""Final alignment, quay finish and saved engine usage flags for only the new local materials."""
import sys,time,traceback,importlib
from pathlib import Path
import unreal as u
sys.path.insert(0,str(Path(__file__).parent))
import place_violet_detail as detail
importlib.reload(detail)
from place_violet_detail import current,dirty,read,src,tag,dest,commit,actors,world,editor,install,banks,apply_meshes,groups
def run():
    assert not editor.is_in_play_in_editor() and world.get_name()=='Province_West'
    before=dirty();sel=actors.get_selected_level_actors()
    spec=read(src/'guild.json');records=read(src/'finish.json')
    key='W06_PCG_TideLine'
    own={k:u.load_asset(path)for k,path in spec['materials'].items()if path.startswith(dest+'/M_W06_')}
    assert len(own)==11 and all(own.values())
    cur=current({key,'L1_Quay','L1_Mole','W06_Shoals','W06_PCG_TidalMargins',*records})
    try:
        a=cur['W06_Shoals'];c=a.static_mesh_component
        sm=u.load_asset(dest+'/SM_W06_RecedingWater')
        assert sm and (a.get_actor_location()-u.Vector(*read(src/'oldbank.json')['center'])).length()<1
        if c.static_mesh!=sm:
            assert c.static_mesh.get_name()=='SM_W06_Shoals' and a.get_package().get_path_name() not in before
            a.modify();c.modify();c.set_static_mesh(sm);c.set_collision_profile_name('BlockAll')
            commit([a],before)
        print('VIOLET_GROUND',c.static_mesh.get_name(),c.get_material(0).get_name())
        yield
        try:yield from banks(cur,before,key,'under','PCG_W06_TideLine',2,'tide_saved')
        except Exception:u.log_error(traceback.format_exc())
        yield from apply_meshes(cur,before,records,'finish')
        for label in ('L1_Quay','L1_Mole'):
            a=cur[label]
            if a.get_package().get_path_name() in before:continue
            count=0
            for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
                if not c.static_mesh or c.static_mesh.get_name()!='SM_West_'+label[3:]:continue
                for j in range(c.get_num_materials()):
                    old=c.get_material(j)
                    change={'MI_West_WetStone':'Bluestone','MI_Dress_Fieldstone':'Reef','MI_Dress_TarredTimber':'SaltOak'}.get(old.get_name())
                    if change:
                        a.modify();c.modify();c.set_material(j,own[change]);count+=1
                print('VIOLET_QUAY',label,count,[m.get_name() for m in c.get_materials()])
            if count:commit([a],before)
        for _ in range(7):yield
        saved=[]
        for name,mat in own.items():
            if mat.get_package().get_path_name() in dirty():
                assert u.EditorAssetLibrary.save_loaded_asset(mat,False),name
                saved.append(name)
        print('VIOLET_NANITE_SAVED',saved)
        print('VIOLET_PCG_TOTAL',sum(groups(cur['W06_PCG_TidalMargins']).values())+sum(groups(cur.get(key) or current({key})[key]).values()))
    finally:
        actors.set_selected_level_actors(sel)
    print('VIOLET_FINISH_SAVED',list(dirty()-before)[:7],[k for k in dirty() if k.startswith(dest)])
if __name__=='__main__':install(run)
