"""more rocket fuel, south of the first three makers"""
from tern import *
from tern import mouths
import time
force(research="none")
W=load_world('b17'); t=time.time()
W.part('b_rf2','b_rf2.fk',pole='small-electric-pole',free=W.reserved,keep=mouths(W)|W.pipeguard(),effort=Effort(ground=True))
print('seconds',round(time.time()-t)); save_world(W,'b18')
