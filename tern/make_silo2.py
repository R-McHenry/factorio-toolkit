from tern import *
from tern import mouths
force(research="none")
W=load_world('b32')
H=set(W.hidden); W.hidden|={i for i,p in enumerate(W.poles) if not 60<p[1]<160}
W.part('b_silo2','b_silo2.fk',pole='medium-electric-pole',free=W.reserved,keep=mouths(W))
W.hidden=H; save_world(W,'b33')
