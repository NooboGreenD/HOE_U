import sys,time,traceback
from pathlib import Path
sys.path.insert(0,'E:/HOE_5/HOE_U/tools/ue-editor')
from sculpt_w05_basin import install
from place_w05_detail import editor,actors,world,dirty,root,u,save,json
def vegb04_run():
    d=root/'Saved/Vegetation/W04/B04/live'
    d.mkdir(exist_ok=True)
    import hashlib
    src=root/'Content/HOE/World/West/Zasevye/PCG_W04_CrownLand.uasset'
    baseline=json.loads((d.parent/'yard.json').read_text())['graph']['sha']
    assert __debug__ and not (d/'request').exists()
    assert hashlib.sha256((d.parent/'yard.json').read_bytes()).hexdigest()=='b8b72acbc9c82b2df5b8aacc41cd97c0ea35d16847a4fc608b5c1e547dcd1a39'
    data=src.read_bytes()
    assert hashlib.sha256(data).hexdigest()==baseline
    with (d/'before.uasset').open('xb') as f0:f0.write(data)
    assert hashlib.sha256((d/'before.uasset').read_bytes()).hexdigest()==baseline
    end=time.monotonic()+1800
    req=d/'request'
    print('VEG_READY',dirty())
    while time.monotonic()<end:
        if req.exists():
            yield
            task=req.read_text(encoding='utf-8-sig').strip()
            req.unlink()
            if task=='end':return
            try:
                assert not editor.is_in_play_in_editor()
                ns=dict(globals(),d=d,task=task)
                exec((root.parent/'tools/vegetation/b04_live.py').read_text(encoding='utf-8-sig'),ns)
                yield from ns['job']()
                print('VEG_DONE',task,dirty())
            except Exception:u.log_error(traceback.format_exc())
        yield
install(vegb04_run)

