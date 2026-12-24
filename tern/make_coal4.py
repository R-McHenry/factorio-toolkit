"""eight more drills on the yard's coal"""
from tern import *
from tern import mouths
import time
force(research="none")
W=load_world('b18'); t=time.time()
W.part('b_coal4','b_coal4.fk',pole='small-electric-pole',free=W.reserved,keep=mouths(W)|W.pipeguard(),effort=Effort(ground=True))
print('seconds',round(time.time()-t)); save_world(W,'b18')
