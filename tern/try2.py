import sys,time,re
from tern import *
force(research="none")
L=load_world('b10'); W=load_world('b7'); gone=set()
for n in ('b_ncu','b_guns'):
    for k,e in L.parts[n].entities.items():
        if not k.startswith('+st'): gone|=set(L.parts[n].cells(CAT,e))
W.cells-=gone; cab={(x,9) for x in range(-36,-21)}
src=open('b_try2.fk').read()
for n in sys.argv[1].split(','):
    if n: src=re.sub(rf'^net {n}:.*$','',src,flags=re.M)
for a in sys.argv[2:]:
    o,n=a.split('=>'); assert o in src,o; src=src.replace(o,n)
open('b_try.fk','w').write(src); t=time.time()
l=W.part('b_try','b_try.fk',pole='small-electric-pole',over=cab,free=W.reserved,keep=(set(L.cells)-gone)-cab,effort=Effort(ground=True,lanes=True),poles=False)
print('seconds',round(time.time()-t)); own={k:e for k,e in l.entities.items() if k.startswith('~')}
pts=sorted({l.xy(e) for e in own.values()}); print(len(pts),pts[:3],pts[-3:])
