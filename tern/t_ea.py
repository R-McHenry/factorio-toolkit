"""the east's iron, smelted at home"""
from tern import *
import tern, time
from tern import mouths
E=read_terrain(os.path.join(HERE,'ground_e.txt')); tern.WATER|=frozenset(E.blocking())|frozenset(E.cliffs)
force(research="none")
W=load_world('b13h'); L=load_world('b10')
keep=set()
for n,l in L.parts.items():
    if n in ('b_ncu','t_a','b_guns','b_coal3','b_rib','b_ecir'): continue
    keep|={c for k,e in l.entities.items() if not k.startswith('+st') for c in l.cells(CAT,e)}
keep|=rect(186,-65,214,-6)   # the steel lines' ground
t=time.time()
W.part('t_a','t_a.fk',pole='small-electric-pole',free=W.reserved,keep=keep|mouths(W),effort=Effort(ground=True))
