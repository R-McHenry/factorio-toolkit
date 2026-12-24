"""the home copper's last ground for the south-western smelter"""
from tern import *
from tern import mouths
force(research="none")
W=load_world('b25')
# (the first patch's drills were redrawn after the world's record of them)
own=set(cells(read_layout('out/b_cu2m.fkp')))
W.part('b_cuh','b_cuh.fk',pole='small-electric-pole',free=W.reserved,keep=mouths(W)|own,effort=Effort(ground=True))
save_world(W,'b26'); l=read_layout('out/b_cuh.fkp')
print([(e.name,l.xy(e)) for k,e in l.entities.items() if not k.startswith('+st')])
