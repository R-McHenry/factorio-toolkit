"""the east's iron, smelted at home"""
from tern import *
import tern, time
from tern import mouths
E=read_terrain(os.path.join(HERE,'ground_e.txt')); tern.WATER|=frozenset(E.blocking())|frozenset(E.cliffs)
force(research="none")
# (before the heavy yard: tied to one of its poles, the mines stood dark till the yard should come)
W=load_world('b13'); L=load_world('b10'); H=load_world('b13h')
keep=set()
for n,l in L.parts.items():
    if n in ('b_ncu','b_efe','b_guns','b_coal3','b_rib','b_ecir'): continue
    keep|={c for k,e in l.entities.items() if not k.startswith('+st') for c in l.cells(CAT,e)}
for n in ('b_heavy','b_rkt'): keep|={c for k,e in H.parts[n].entities.items() if not k.startswith('+st') for c in H.parts[n].cells(CAT,e)}
keep|=rect(186,-65,214,-6)   # the steel lines' ground
keep|=rect(73,84,120,115)   # past the reach of the base's robots
t=time.time()
W.part('b_efe','b_efe.fk',pole='small-electric-pole',free=W.reserved,keep=keep|mouths(W),effort=Effort(ground=True))
print('seconds',round(time.time()-t)); save_world(W,'b13e')
