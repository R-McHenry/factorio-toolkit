"""the eastern port as early as 42m, on a pole line of its own: the wire it was drawn for comes with blue science, half an hour later, and
until then it stood dark. (World: everything that comes later, so that the line stays off it; visible: only what stands at 42m)"""
from tern import *
import time
force(research="none")
open('b_p8.fk','w').write('# the port between the engines and the yard, first, and its own line of poles\nimport Dock from "early.fk"\nr8 = Dock @(125, 20)\n')
W=load_world('b22')
for x in range(123,127):
    for y in range(18,22): W.cells.pop((x,y),None) if isinstance(W.cells,dict) else W.cells.discard((x,y))
own={tuple(W.parts[n].xy(e)) for n in ('b_port','b_sci','b_ug') if n in W.parts for k,e in W.parts[n].entities.items() if 'pole' in e.name and not k.startswith('+st')}
W.hidden={i for i,p in enumerate(W.poles) if tuple(p[1:3]) not in own}
t=time.time(); W.part('b_p8','b_p8.fk',pole='small-electric-pole',free=W.reserved,keep=planned(('b_port2','port8','b_reach','b_goods','p1')),effort=Effort(ground=True)); print('seconds',round(time.time()-t))
l=read_layout('out/b_p8.fkp')
gone={k for k,e in l.entities.items() if k.startswith('+stands') and tuple(l.xy(e)) not in own}
write_exact(l._replace(entities={k:e for k,e in l.entities.items() if k not in gone},wires=tuple(w for w in l.wires if w.a.rsplit('.',1)[0] not in gone and w.b.rsplit('.',1)[0] not in gone)),'out/b_p8.fkp')
print('left out',len(gone),[ (e.name,l.xy(e)) for k,e in l.entities.items()])
