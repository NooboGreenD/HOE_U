'''Run independent measured standard turnout art import then isolated map fixture in one editor session.'''
from pathlib import Path
root=Path(r'E:\HOE_5\HOE_U\tools\ue-editor')
for name in ('import_forgebox_standard_turnout.py','prepare_forgebox_standard_turnout_play.py'):
    p=root/name
    exec(compile(p.read_text(encoding='utf-8-sig'),str(p),'exec'),{'__name__':'__standard_turnout_stage__'})
