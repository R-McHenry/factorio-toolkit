"""the heavy oil's tank and the cracker behind it (tries the free ground beside it, nearest first)"""
from tern import *
from tern import mouths
force(research="none")
W=load_world('b24'); over={(121,62)}|{(x,y) for x in (116,117,118) for y in (65,66,67)}
W.part('b_hcc','b_hcc.fk',pole='small-electric-pole',poles=False,free=W.reserved,over=over,keep=((set(W.cells)|mouths(W)|W.pipeguard())-over)-{(122,62),(123,62),(122,63),(123,63),(122,64),(123,64)},effort=Effort(ground=True))
save_world(W,'b25'); l=read_layout('out/b_hcc.fkp')
print({k:(e.name,l.xy(e)) for k,e in l.entities.items()}); print(l.wires)
