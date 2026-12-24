"""the landing pad for what the platforms make, and its belt to the laboratories"""
from tern import *
from tern import mouths
import time
force(research="none")
W=load_world('b18'); t=time.time()
W.part('b_pad','b_pad.fk',pole='small-electric-pole',free=W.reserved,keep=mouths(W)|W.pipeguard(),over=[(78,-6)],effort=Effort(ground=True))
print('seconds',round(time.time()-t)); save_world(W,'b19')
