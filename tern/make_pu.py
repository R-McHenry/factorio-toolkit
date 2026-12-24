"""processing units in the heavy yard"""
from tern import *
import time
from tern import mouths
from doubles import doubles
force(research="none")
W=load_world('b14h'); t=time.time()
W.part('b_cab3','b_cab3.fk',pole='small-electric-pole',free=W.reserved,effort=Effort(ground=True))
W.part('b_pu','b_pu.fk',pole='small-electric-pole',free=W.reserved,keep=mouths(W,but={(121,34),(171,11)}),effort=Effort(ground=True))
for q,v in doubles(W,('b_pu',)): print('  DOUBLE',q,v)
print('seconds',round(time.time()-t)); save_world(W,'b16')
