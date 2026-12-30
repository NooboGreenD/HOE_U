'''Single guarded editor session: independent raw art and four new fixtures; protected accepted maps never saved.'''
import unreal as u,hashlib
from pathlib import Path
root=Path(r'E:\HOE_5\HOE_U');scripts=root/'tools/ue-editor';level=u.get_editor_subsystem(u.LevelEditorSubsystem)
assert not level.is_in_play_in_editor()
protected=[root/'HOE/Content/HOE/Maps'/f'{n}.umap' for n in ('Forgebox_NarrowRailDriveTest','Forgebox_NarrowRailCouplingTest','Forgebox_NarrowRailPlayTest','Forgebox_StandardSteamPlayTest','Forgebox_StandardTurnoutPlayTest')]
protected += [root/'HOE/Config/DefaultEngine.ini',root/'HOE/Config/DefaultGame.ini']
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
before={p:sha(p) for p in protected}
def run(name):
    p=scripts/name;exec(compile(p.read_text(encoding='utf-8'),str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
run('import_forgebox_manualqa_narrow_art.py')
assert level.load_level('/Game/HOE/Maps/Forgebox_StandardSteamPlayTest')
run('import_forgebox_standard_manualqa_art.py')
run('prepare_forgebox_consist_sweep_fixture.py')
run('prepare_forgebox_passenger_access_fixture.py')
assert all(sha(p)==h for p,h in before.items()),'Protected source map/config changed'
print('HOE MANUAL QA STAGE3 ART AND FIXTURES PASS protected hashes',len(before))