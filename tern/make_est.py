"""the eastern steel, on ground read from both terrain files"""
from tern import *
import tern, time
from tern import mouths
E=read_terrain(os.path.join(HERE,'ground_e.txt')); tern.WATER|=frozenset(E.blocking())|frozenset(E.cliffs)
T=frozenset(E.trees); R=frozenset(c for v in E.rocks.values() for c in v)
force(research="none")
W=load_world('b13e'); L=load_world('b10'); H=load_world('b13h')
keep=set()
for n,l in L.parts.items():
    if n in ('b_ncu','b_efe','b_guns','b_coal3','b_rib','b_ecir'): continue
    keep|={c for k,e in l.entities.items() if not k.startswith('+st') for c in l.cells(CAT,e)}
for n in ('b_heavy',): keep|={c for k,e in H.parts[n].entities.items() if not k.startswith('+st') for c in H.parts[n].cells(CAT,e)}
t=time.time()
W.part('b_est','b_est.fk',pole='small-electric-pole',free=W.reserved,keep=keep|mouths(W),effort=Effort(ground=True))
print('seconds',round(time.time()-t)); save_world(W,'b14')
