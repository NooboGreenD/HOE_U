from pathlib import Path
root=Path(r'E:\HOE_5\HOE_U\tools\ue-editor')
for name in ('fix_forgebox_standard_track_usage.py','capture_forgebox_standard_turnout_views.py'):
    p=root/name
    exec(compile(p.read_text(encoding='utf-8-sig'),str(p),'exec'),{'__name__':'__standard_turnout_visual__'})
