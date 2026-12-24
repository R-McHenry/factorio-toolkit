"""the landing's own makers"""
from tern import *
from tern import mouths
import time
force(research="none")
W=load_world('b21'); t=time.time()
W.part('b_goods','b_goods.fk',pole='small-electric-pole',free=W.reserved,keep=mouths(W)|W.pipeguard(),effort=Effort(ground=True))
print('seconds',round(time.time()-t)); save_world(W,'b22')
