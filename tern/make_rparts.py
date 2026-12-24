"""the first plastics plant's gas, and the rocket's parts by the belt"""
from tern import *
from tern import mouths
import time
from doubles import doubles
force(research="none")
W=load_world('b27'); t=time.time()
W.part('b_gas2','b_gas2.fk',pole='small-electric-pole',poles=False,free=W.reserved,keep=W.pipeguard()-{(91,40),(88,30),(91,39),(89,30)},effort=Effort(ground=True))
# (the world's record of the yard is older than the yard: its row 41 is free ground beyond the coal's end)
W.cells-={(x,41) for x in range(113,124)}
W.part('b_rparts','b_rparts.fk',pole='small-electric-pole',free=W.reserved,keep=mouths(W)-{(112,41),(129,35),(113,41),(129,36),(138,32)},effort=Effort(ground=True))
W.part('b_rfuel','b_rfuel.fk',pole='small-electric-pole',free=W.reserved,keep=(mouths(W)|W.pipeguard())-{(116,69),(116,70)},effort=Effort(ground=True))
W.part('b_red2','b_red2.fk',pole='small-electric-pole',free=W.reserved,keep=(mouths(W)|W.pipeguard())-{(141,71),(147,71)},effort=Effort(ground=True))
for q,v in doubles(W,('b_rparts','b_rfuel','b_red2')): print('  DOUBLE',q,v)
print('seconds',round(time.time()-t)); save_world(W,'b28')
