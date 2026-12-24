"""the heavy yard, on the eastern steel's net and poles (its first poles hung on eastern works that are not built)"""
from tern import *
import time
from doubles import doubles
force(research="none")
W=load_world('b14r'); t=time.time()
W.part('b_heavy','b_heavy.fk',pole='small-electric-pole',free=W.reserved,effort=Effort(ground=True))
for q,v in doubles(W,('b_heavy',)): print('  DOUBLE',q,v)
old=set(cells(W.parts['b_rkt'])); W.gone({(116,38),(124,39)})
W.part('b_rkt','b_rkt.fk',pole='small-electric-pole',free=W.reserved,over=old,overlap_ok=True)
print('seconds',round(time.time()-t)); save_world(W,'b14h')
