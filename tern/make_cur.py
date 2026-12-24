"""the copper road from the western smelters to the rocket's parts, along the north"""
from tern import *
from tern import mouths
import time
from doubles import doubles
force(research="none")
W=load_world('b28'); t=time.time()
W.part('b_cur','b_cur.fk',pole='small-electric-pole',poles=False,free=W.reserved,over={(-55,19)},keep=(mouths(W)|W.pipeguard()|planned(('b_cur','b_rparts','b_red2','b_rfuel','m_')))-{(-56,20),(136,34),(135,34),(145,78),(144,78),(-55,19),(-56,19)},effort=Effort(ground=True))
for q,v in doubles(W,('b_cur',)): print('  DOUBLE',q,v)
print('seconds',round(time.time()-t)); save_world(W,'b29')
