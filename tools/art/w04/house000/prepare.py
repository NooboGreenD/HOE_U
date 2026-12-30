import math,ast,random,json,sys,types,inspect
from math import *
from pathlib import Path
v=Path('HOE/Saved/Zasevye/C1Review')
B=json.load(open(v.parent/'blocks.json'))
for file,keys in [('dress_borpassazh_level','Mesh'),('violet_core','beam'),('w06_watch','turn'),('w06_cliffkit','local cm box line stick facet at'),('w04_hold','cube'),('w04_craft','lamp counter'),('w04_manor','lowerhouse')]:
 path='tools/ue-editor/'+file+'.py'
 tree=ast.parse(open(path,encoding='utf-8-sig').read())
 tree.body=[a for a in tree.body if getattr(a,'name',None) in keys.split()]
 exec(compile(tree,path,'exec'))
mod=types.ModuleType('w04_manor')
vars(mod).update(globals());sys.modules['w04_manor']=mod

import gzip
out=Path(__file__).parent
K=B[0][3]
for k in ('g3','r3','s3'):
 src=(v/('H03_'+k+'.py')).read_text(encoding='utf-8-sig')
 if k=='r3':
    def cut(a,b):
        global src
        src=src[:src.index(a)]+src[src.index(b,src.index(a)):]
    cut("    quilt('Flax',x-.384","    b('Wool',x,-4.624")
    cut("    for X in (1.939","    for side in (-1,1):")
    cut('    # Checked linen','    move(diningStart')
    cut("    b('Oak',-2.84,2.151","    for X in (-3.26")
    cut("    for j in range(82):","    levels(m)")
    src=src.replace('    ns=dict(globals(),Mesh=Grain)',"""    src=src[:src.index('        b(o,-2.19,1.59')]+src[src.index('        wheel(-3.12'):]
    ns=dict(globals(),Mesh=Grain)""")
 exec(src)
data={}
for key,m in [('Shell',shell()),('Room',room())]:
 data[key]={k:[pts,nrm,sh,tr,m.uv[k]] for k,(pts,nrm,sh,tr) in m.parts.items()}
data['pads']=[[x,y,pad(x,y)] for x in (-7.552,-5.888) for y in (6.824,4.35,1.875,-.846,-2.946)]
with gzip.GzipFile(out/'source.json.gz','wb',mtime=0) as g:g.write(json.dumps(data,separators=(',',':')).encode())

