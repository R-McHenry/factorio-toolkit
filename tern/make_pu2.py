"""six more processing units"""
from tern import *
from tern import mouths
import time
force(research="none")
W=load_world('b31'); t=time.time()
H=set(W.hidden); W.hidden|={i for i,p in enumerate(W.poles) if p[1]>200}
W.part('b_pu2','b_pu2.fk',pole='medium-electric-pole',free=W.reserved,keep=(mouths(W)|planned(('m_','b_pu2','ec2_','vstw_','b_eci2','b_st2','b_found2')))-{(202,2),(179,31)},effort=Effort(ground=True))
W.hidden=H; print('seconds',round(time.time()-t)); save_world(W,'b32')
