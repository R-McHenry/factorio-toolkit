"""the depot road, by nets, round everything the plan has pasted or will"""
from tern import *
import tern, time
from tern import mouths
force(research="none")
W=load_world('b14'); keep=set(); 
for w in ('b17','b10'):
    for n,l in load_world(w).parts.items():
        if n in ('b_road','b_ncu','b_guns','b_coal3','b_rib','b_ecir','b_roadin','b_depot','b_mid') or w=='b10' and n=='b_efe': continue
        keep|={c for k,e in l.entities.items() if not k.startswith('+st') for c in l.cells(CAT,e)}
t=time.time()
W.part('b_road','b_road.fk',pole='small-electric-pole',poles=False,free=W.reserved,keep=(keep|mouths(W))-set(W.cells),effort=Effort(ground=True))
W.part('b_depot','b_depot.fk',pole='small-electric-pole',free=W.reserved,keep=(keep|mouths(W))-set(W.cells))
print('seconds',round(time.time()-t)); save_world(W,'b14r')
