"""One temporary listener for W04 tools on the open west map."""
import sys,time,traceback,importlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from sculpt_w05_basin import install
from place_w05_detail import editor,world,dirty,u,root
def session():
    vault=root/'Saved/Zasevye'
    vault.mkdir(exist_ok=True)
    f=vault/'action.go'
    assert world.get_name()=='Province_West' and not editor.is_in_play_in_editor()
    print('Z04_READY',dirty())
    end=time.monotonic()+2400
    while time.monotonic()<end:
        if f.exists():
            task=f.read_text(encoding='utf-8-sig').strip()
            f.unlink()
            if task=='end':return
            try:
                import w04_field
                yield from importlib.reload(w04_field).run(task)
                print('Z04_DONE',task,dirty())
            except Exception:u.log_error(traceback.format_exc())
        yield
if __name__ not in ('w04_start',):
    install(session)
