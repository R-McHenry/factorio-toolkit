"""the second field's circuits on to the network's makers of advanced circuits, and half of what they make back to the second row of processing units"""
from tern import *
from tern import mouths
import time
force(research="none")
W=load_world('b35'); t=time.time()
H=set(W.hidden); W.hidden={i for i,p in enumerate(W.poles) if not (135<p[1]<175 and 38<p[2]<112)}
W.part('b_red3','b_red3.fk',pole='small-electric-pole',free=W.reserved,keep=(mouths(W)|W.pipeguard()|planned(('m_','b_red3','b_red2','ec2_','vstw_')))-{(156,47),(142,79),(160,43)},effort=Effort(ground=True))
W.hidden=H; l=W.parts['b_red3']; print('ties',[(l.xy(l.entities[w.a]),l.xy(l.entities[w.b])) for w in l.wires if w.a.startswith('+stands')!=w.b.startswith('+stands')])
print('seconds',round(time.time()-t)); save_world(W,'b36')
